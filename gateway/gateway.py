"""
MCP Gateway – Kernkomponente

Startet die konfigurierten MCP-Server als Subprozesse (stdio-Transport),
aggregiert ihre Tools und leitet Chat-Anfragen über Ollama mit Tool-Calling weiter.
"""
import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import ollama
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

SERVERS_DIR = Path(__file__).parent.parent / "servers"

# Konfiguration der MCP-Server: Name → Skriptpfad
MCP_SERVERS: dict[str, Path] = {
    "calculator": SERVERS_DIR / "calculator_server.py",
    "datetime":   SERVERS_DIR / "datetime_server.py",
}


# ---------------------------------------------------------------------------
# Tool-Registry: hält alle Tools aller verbundenen Server
# ---------------------------------------------------------------------------
class ToolRegistry:
    def __init__(self) -> None:
        # tool_name → (session, original_tool_definition)
        self._tools: dict[str, tuple[ClientSession, Any]] = {}

    def register(self, session: ClientSession, tools: list[Any]) -> None:
        for tool in tools:
            if tool.name in self._tools:
                log.warning("Tool '%s' wird überschrieben.", tool.name)
            self._tools[tool.name] = (session, tool)
            log.info("  ✓ Tool registriert: %s – %s", tool.name, tool.description)

    def as_ollama_tools(self) -> list[dict]:
        """Konvertiert alle Tools ins Ollama-Format."""
        result = []
        for name, (_, tool) in self._tools.items():
            schema = tool.inputSchema if tool.inputSchema else {"type": "object", "properties": {}}
            result.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.description or "",
                    "parameters": schema,
                },
            })
        return result

    async def call(self, tool_name: str, arguments: dict) -> str:
        """Ruft ein Tool auf dem zuständigen MCP-Server auf."""
        if tool_name not in self._tools:
            raise ValueError(f"Unbekanntes Tool: {tool_name}")
        session, _ = self._tools[tool_name]
        result = await session.call_tool(tool_name, arguments)
        # Ergebnis als String zurückgeben
        if result.content:
            parts = [c.text if hasattr(c, "text") else str(c) for c in result.content]
            return "\n".join(parts)
        return "(kein Ergebnis)"


# ---------------------------------------------------------------------------
# Globaler Zustand (wird beim Start befüllt)
# ---------------------------------------------------------------------------
registry = ToolRegistry()
_sessions: list[tuple[Any, Any, ClientSession]] = []   # (read, write, session)
_exit_stacks: list[Any] = []


async def start_mcp_servers() -> None:
    """Startet alle konfigurierten MCP-Server und registriert ihre Tools."""
    python = Path(__file__).parent.parent / ".venv" / "bin" / "python"
    if not python.exists():
        python = Path("python")

    for server_name, script_path in MCP_SERVERS.items():
        log.info("Verbinde MCP-Server: %s (%s)", server_name, script_path)
        params = StdioServerParameters(
            command=str(python),
            args=[str(script_path)],
        )
        # Kontext manuell öffnen und offen halten
        cm = stdio_client(params)
        read, write = await cm.__aenter__()
        _exit_stacks.append((cm, read, write))

        session = ClientSession(read, write)
        await session.__aenter__()
        await session.initialize()

        tools_result = await session.list_tools()
        log.info("Server '%s': %d Tools gefunden.", server_name, len(tools_result.tools))
        registry.register(session, tools_result.tools)
        _sessions.append((read, write, session))


async def stop_mcp_servers() -> None:
    """Beendet alle MCP-Server-Sessions."""
    for _, _, session in _sessions:
        try:
            await session.__aexit__(None, None, None)
        except Exception:
            pass
    for cm, _, _ in _exit_stacks:
        try:
            await cm.__aexit__(None, None, None)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    await start_mcp_servers()
    log.info("Gateway bereit – %d Tools verfügbar.", len(registry._tools))
    yield
    await stop_mcp_servers()
    log.info("Gateway gestoppt.")


app = FastAPI(title="MCP Gateway", version="0.1.0", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str
    stream: bool = False


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[dict] = []


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "tools": list(registry._tools.keys()), "model": OLLAMA_MODEL}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """
    Sendet eine Nachricht an Ollama.
    Ollama kann dabei beliebige der registrierten MCP-Tools aufrufen.
    """
    ollama_tools = registry.as_ollama_tools()
    messages: list[dict] = [{"role": "user", "content": req.message}]
    executed_calls: list[dict] = []

    client = ollama.AsyncClient(host=OLLAMA_BASE_URL)

    # Agentic Loop: Ollama darf mehrfach Tools aufrufen
    for _ in range(10):
        response = await client.chat(
            model=OLLAMA_MODEL,
            messages=messages,
            tools=ollama_tools if ollama_tools else None,
        )
        msg = response.message
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": msg.tool_calls or []})

        if not msg.tool_calls:
            # Keine weiteren Tool-Aufrufe → fertig
            return ChatResponse(response=msg.content or "", tool_calls=executed_calls)

        # Tool-Aufrufe ausführen
        for tc in msg.tool_calls:
            fn = tc.function
            tool_name = fn.name
            arguments = fn.arguments if isinstance(fn.arguments, dict) else json.loads(fn.arguments)
            log.info("Tool-Aufruf: %s(%s)", tool_name, arguments)
            try:
                result = await registry.call(tool_name, arguments)
            except Exception as exc:
                result = f"Fehler: {exc}"
            log.info("  → Ergebnis: %s", result)
            executed_calls.append({"tool": tool_name, "arguments": arguments, "result": result})
            messages.append({"role": "tool", "content": result})

    raise HTTPException(status_code=500, detail="Maximale Anzahl an Tool-Iterationen erreicht.")
