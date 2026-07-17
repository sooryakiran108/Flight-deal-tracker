import os
from pathlib import Path
from datetime import date, timedelta

import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
ROUTES_PATH = ROOT_DIR / "config" / "routes.yaml"
DB_PATH = ROOT_DIR / "data" / "flights.db"

load_dotenv(ROOT_DIR / ".env")


def get_env():
    return {
        "travelpayouts_token": os.environ.get("TRAVELPAYOUTS_TOKEN", ""),
        "telegram_bot_token": os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        "telegram_chat_id": os.environ.get("TELEGRAM_CHAT_ID", ""),
        "admin_mode": os.environ.get("ADMIN_MODE", "false").strip().lower() == "true",
    }


def load_routes(path: Path = ROUTES_PATH) -> list[dict]:
    if not path.exists():
        return []
    with open(path) as f:
        routes = yaml.safe_load(f) or []

    today = date.today()
    date_fields = ["date_from", "date_to", "return_date_from", "return_date_to"]
    for r in routes:
        r.setdefault("date_from", (today + timedelta(days=14)).isoformat())
        r.setdefault("date_to", (today + timedelta(days=90)).isoformat())
        r.setdefault("currency", "INR")
        r.setdefault("non_stop", False)
        r.setdefault("return_date_from", None)
        r.setdefault("return_date_to", None)
        # YAML auto-parses unquoted YYYY-MM-DD as a date object; normalize to str
        for field in date_fields:
            if isinstance(r[field], date):
                r[field] = r[field].isoformat()
    return routes


def save_routes(routes: list[dict], path: Path = ROUTES_PATH):
    with open(path, "w") as f:
        yaml.safe_dump(routes, f, sort_keys=False, default_flow_style=False)
