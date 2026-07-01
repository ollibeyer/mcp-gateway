# MCP Gateway

Ein minimales aber vollständiges Beispiel eines **MCP-Gateways** das zwei MCP-Server mit [Ollama](https://ollama.com) verbindet.

```
┌──────────────┐        ┌─────────────────────────────────┐        ┌───────────────┐
│  client.py   │──HTTP──│           Gateway               │──────▶ │    Ollama     │
│  (CLI-Chat)  │        │       (FastAPI + MCP-Client)    │        │  (LLM lokal)  │
└──────────────┘        │                                 │        └───────────────┘
                        │  ┌──────────────────────────┐   │
                        │  │  calculator_server.py    │   │
                        │  │  (stdio MCP Server)      │   │
                        │  └──────────────────────────┘   │
                        │  ┌──────────────────────────┐   │
                        │  │  datetime_server.py      │   │
                        │  │  (stdio MCP Server)      │   │
                        │  └──────────────────────────┘   │
                        └─────────────────────────────────┘
```

## Struktur

```
mcp-gateway/
├── servers/
│   ├── calculator_server.py   # MCP-Server: Rechenoperationen
│   └── datetime_server.py     # MCP-Server: Datum & Zeit
├── gateway/
│   └── gateway.py             # FastAPI-App + MCP-Client + Ollama-Anbindung
├── main.py                    # Gateway-Einstiegspunkt (Uvicorn)
├── client.py                  # Interaktiver CLI-Chat-Client
├── pyproject.toml
└── .env.example
```

## Tools

| Server | Tool | Beschreibung |
|--------|------|--------------|
| Calculator | `add` | Addiert zwei Zahlen |
| Calculator | `subtract` | Subtrahiert b von a |
| Calculator | `multiply` | Multipliziert zwei Zahlen |
| Calculator | `divide` | Dividiert a durch b |
| Calculator | `power` | Berechnet base^exponent |
| DateTime | `get_current_time` | Aktuelle Zeit in einer Zeitzone |
| DateTime | `get_day_of_week` | Wochentag für ein Datum |
| DateTime | `days_between` | Tage zwischen zwei Daten |
| DateTime | `add_days` | Addiert Tage zu einem Datum |

## Setup

### 1. Abhängigkeiten installieren

```bash
pip install -e .
```

### 2. Ollama starten & Modell laden

```bash
ollama serve
ollama pull llama3.2
```

### 3. Konfiguration anpassen (optional)

```bash
cp .env.example .env
# .env bearbeiten: OLLAMA_MODEL, GATEWAY_PORT, etc.
```

### 4. Gateway starten

```bash
python main.py
```

### 5. Chat-Client starten (in neuem Terminal)

```bash
python client.py
```

## API

| Endpunkt | Methode | Beschreibung |
|----------|---------|--------------|
| `/health` | GET | Status & verfügbare Tools |
| `/chat` | POST | Chat-Nachricht senden |

### Beispiel `/chat`

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Was ist 42 mal 7? Und welcher Wochentag war der 1. Januar 2000?"}'
```

## Wie es funktioniert

1. Das Gateway startet beide MCP-Server als **Subprozesse** (stdio-Transport)
2. Es liest alle verfügbaren Tools ein und registriert sie in einer zentralen **Tool-Registry**
3. Bei einer Chat-Anfrage werden alle Tools als Ollama-kompatible Tool-Definitionen übergeben
4. Ollama entscheidet selbst, welche Tools es aufrufen möchte (**Agentic Loop**)
5. Das Gateway leitet die Tool-Aufrufe an den zuständigen MCP-Server weiter
6. Die Ergebnisse werden zurück an Ollama gegeben bis eine finale Antwort entsteht
