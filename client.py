"""
MCP Gateway CLI-Client
Interaktiver Chat der das Gateway unter http://localhost:8000/chat anspricht.
"""
import json
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()

GATEWAY_HOST = os.getenv("GATEWAY_HOST", "127.0.0.1")
GATEWAY_PORT = os.getenv("GATEWAY_PORT", "8000")
GATEWAY_URL = f"http://{GATEWAY_HOST}:{GATEWAY_PORT}"


def print_health(client: httpx.Client) -> None:
    try:
        resp = client.get(f"{GATEWAY_URL}/health", timeout=5)
        data = resp.json()
        print(f"✅ Gateway erreichbar | Modell: {data['model']}")
        print(f"   Verfügbare Tools: {', '.join(data['tools'])}\n")
    except httpx.ConnectError:
        print(f"❌ Gateway nicht erreichbar unter {GATEWAY_URL}")
        print("   Starte zuerst: python main.py")
        sys.exit(1)


def chat(client: httpx.Client, message: str) -> None:
    try:
        resp = client.post(
            f"{GATEWAY_URL}/chat",
            json={"message": message},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("tool_calls"):
            print("\n🔧 Tool-Aufrufe:")
            for tc in data["tool_calls"]:
                args = json.dumps(tc["arguments"], ensure_ascii=False)
                print(f"   {tc['tool']}({args}) → {tc['result']}")

        print(f"\n🤖 {data['response']}\n")

    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP-Fehler {e.response.status_code}: {e.response.text}")
    except Exception as e:
        print(f"❌ Fehler: {e}")


def main() -> None:
    print("╔══════════════════════════════════╗")
    print("║      MCP Gateway Chat-Client     ║")
    print("║  Eingabe 'exit' zum Beenden      ║")
    print("╚══════════════════════════════════╝\n")

    with httpx.Client() as client:
        print_health(client)

        while True:
            try:
                user_input = input("Du: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nTschüss!")
                break

            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                print("Tschüss!")
                break

            chat(client, user_input)


if __name__ == "__main__":
    main()
