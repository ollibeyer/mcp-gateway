"""
MCP Server 1: Calculator
Stellt grundlegende Rechenoperationen als Tools bereit.
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Calculator")


@mcp.tool()
def add(a: float, b: float) -> float:
    """Addiert zwei Zahlen."""
    return a + b


@mcp.tool()
def subtract(a: float, b: float) -> float:
    """Subtrahiert b von a."""
    return a - b


@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multipliziert zwei Zahlen."""
    return a * b


@mcp.tool()
def divide(a: float, b: float) -> float:
    """Dividiert a durch b."""
    if b == 0:
        raise ValueError("Division durch Null ist nicht erlaubt.")
    return a / b


@mcp.tool()
def power(base: float, exponent: float) -> float:
    """Berechnet base hoch exponent."""
    return base ** exponent


if __name__ == "__main__":
    mcp.run()
