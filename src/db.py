import sqlite3
from datetime import datetime, timedelta

from src.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS price_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_name TEXT NOT NULL,
    leg TEXT NOT NULL DEFAULT 'outbound',
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    departure_date TEXT,
    price REAL,
    currency TEXT,
    gate TEXT,
    stops INTEGER,
    duration_minutes INTEGER,
    checked_at TEXT NOT NULL
);
"""

_NEW_COLUMNS = {
    "leg": "TEXT NOT NULL DEFAULT 'outbound'",
    "gate": "TEXT",
    "stops": "INTEGER",
    "duration_minutes": "INTEGER",
}


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute(SCHEMA)
    existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(price_checks)")}
    if "departure_date" not in existing_cols and "best_departure_date" in existing_cols:
        conn.execute("ALTER TABLE price_checks RENAME COLUMN best_departure_date TO departure_date")
        existing_cols.discard("best_departure_date")
        existing_cols.add("departure_date")
    for col, decl in _NEW_COLUMNS.items():
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE price_checks ADD COLUMN {col} {decl}")
    conn.commit()
    conn.close()


def insert_price_checks(route: dict, options: list[dict], leg: str = "outbound"):
    """Stores the full price calendar found for this fetch (one row per
    departure date in the search window) for one leg (outbound/return) of a
    route, all sharing the same checked_at timestamp so they can be grouped
    back into a single "batch" later."""
    conn = get_conn()
    checked_at = datetime.now().isoformat(timespec="seconds")
    conn.executemany(
        """INSERT INTO price_checks
           (route_name, leg, origin, destination, departure_date, price, currency,
            gate, stops, duration_minutes, checked_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            (
                route["name"],
                leg,
                opt.get("origin", route["origin"] if leg == "outbound" else route["destination"]),
                opt.get("destination", route["destination"] if leg == "outbound" else route["origin"]),
                opt["departure_date"],
                opt["price"],
                route["currency"],
                opt.get("gate"),
                opt.get("stops"),
                opt.get("duration_minutes"),
                checked_at,
            )
            for opt in options
        ],
    )
    conn.commit()
    conn.close()


def _latest_checked_at(conn, route_name: str, leg: str = "outbound"):
    row = conn.execute(
        "SELECT MAX(checked_at) as latest FROM price_checks WHERE route_name = ? AND leg = ?",
        (route_name, leg),
    ).fetchone()
    return row["latest"] if row else None


def latest_calendar(route_name: str, leg: str = "outbound"):
    """Every fare from the most recent fetch for this route/leg, sorted by
    departure date — this is the full price-per-day picture for the period.
    Deduplicated by departure_date (cheapest wins) in case two fetches ever
    land in the same checked_at second, e.g. concurrent page loads racing
    the auto-refresh."""
    conn = get_conn()
    latest = _latest_checked_at(conn, route_name, leg)
    if not latest:
        conn.close()
        return []
    rows = conn.execute(
        """SELECT * FROM price_checks
           WHERE route_name = ? AND leg = ? AND checked_at = ?
           ORDER BY departure_date ASC, price ASC""",
        (route_name, leg, latest),
    ).fetchall()
    conn.close()
    rows = list({r["departure_date"]: r for r in reversed(rows)}.values())
    rows.sort(key=lambda r: r["departure_date"])
    return [dict(r) for r in rows]


def daily_cheapest_trend(route_name: str, leg: str = "outbound", days: int = 90):
    """One point per fetch day: the cheapest price found anywhere in that
    day's search window. Useful for seeing whether prices are trending up
    or down across the days you've been checking."""
    conn = get_conn()
    since = (datetime.now() - timedelta(days=days)).isoformat()
    rows = conn.execute(
        """SELECT checked_at, MIN(price) as price FROM price_checks
           WHERE route_name = ? AND leg = ? AND checked_at >= ?
           GROUP BY checked_at
           ORDER BY checked_at ASC""",
        (route_name, leg, since),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def historical_min(route_name: str, leg: str = "outbound", days: int = 90):
    """Cheapest price seen across all fetches strictly before the most
    recent one (i.e. excluding today's batch) — used to detect new lows."""
    conn = get_conn()
    latest = _latest_checked_at(conn, route_name, leg)
    if not latest:
        conn.close()
        return None
    since = (datetime.now() - timedelta(days=days)).isoformat()
    row = conn.execute(
        """SELECT MIN(price) as min_price FROM price_checks
           WHERE route_name = ? AND leg = ? AND checked_at >= ? AND checked_at < ?""",
        (route_name, leg, since, latest),
    ).fetchone()
    conn.close()
    return row["min_price"] if row and row["min_price"] is not None else None


def all_route_names():
    conn = get_conn()
    rows = conn.execute("SELECT DISTINCT route_name FROM price_checks").fetchall()
    conn.close()
    return [r["route_name"] for r in rows]


def most_recent_checked_at():
    conn = get_conn()
    row = conn.execute("SELECT MAX(checked_at) as latest FROM price_checks").fetchone()
    conn.close()
    return row["latest"] if row else None
