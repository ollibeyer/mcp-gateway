"""
MCP Server 2: DateTime
Stellt Zeit- und Datums-Tools bereit.
"""
from datetime import datetime, timezone, timedelta
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("DateTime")

TIMEZONES = {
    "UTC": 0,
    "CET": 1,   # Central European Time
    "CEST": 2,  # Central European Summer Time
    "EST": -5,  # Eastern Standard Time
    "PST": -8,  # Pacific Standard Time
}


@mcp.tool()
def get_current_time(tz_name: str = "UTC") -> str:
    """
    Gibt die aktuelle Uhrzeit zurück.
    tz_name: Zeitzone (UTC, CET, CEST, EST, PST). Standard: UTC.
    """
    offset_hours = TIMEZONES.get(tz_name.upper(), 0)
    tz = timezone(timedelta(hours=offset_hours))
    now = datetime.now(tz)
    return now.strftime(f"%Y-%m-%d %H:%M:%S {tz_name.upper()}")


@mcp.tool()
def get_day_of_week(date_str: str) -> str:
    """
    Gibt den Wochentag für ein Datum zurück.
    date_str: Datum im Format YYYY-MM-DD.
    """
    DAYS = {
        0: "Montag", 1: "Dienstag", 2: "Mittwoch",
        3: "Donnerstag", 4: "Freitag", 5: "Samstag", 6: "Sonntag"
    }
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return DAYS[dt.weekday()]


@mcp.tool()
def days_between(date1: str, date2: str) -> int:
    """
    Berechnet die Anzahl der Tage zwischen zwei Daten.
    date1, date2: Datum im Format YYYY-MM-DD.
    """
    dt1 = datetime.strptime(date1, "%Y-%m-%d")
    dt2 = datetime.strptime(date2, "%Y-%m-%d")
    return abs((dt2 - dt1).days)


@mcp.tool()
def add_days(date_str: str, days: int) -> str:
    """
    Addiert eine Anzahl von Tagen zu einem Datum.
    date_str: Datum im Format YYYY-MM-DD.
    days: Anzahl der Tage (kann negativ sein).
    """
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    result = dt + timedelta(days=days)
    return result.strftime("%Y-%m-%d")


if __name__ == "__main__":
    mcp.run()
