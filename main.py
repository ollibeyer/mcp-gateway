"""
Einstiegspunkt des MCP Gateways.
Startet den Uvicorn-Server mit der FastAPI-App.
"""
import os
import uvicorn
from dotenv import load_dotenv

load_dotenv()


def main() -> None:
    host = os.getenv("GATEWAY_HOST", "127.0.0.1")
    port = int(os.getenv("GATEWAY_PORT", "8000"))
    uvicorn.run("gateway.gateway:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
