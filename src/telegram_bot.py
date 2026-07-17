"""Sends a morning digest of the latest checked prices to Telegram.

Usage: python -m src.telegram_bot
"""
from src import db
from src.config import get_env, load_routes
from src.http_utils import request_with_retry

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def _leg_lines(route: dict, leg: str, label: str, top_n: int, window_from: str, window_to: str) -> list[str]:
    calendar = db.latest_calendar(route["name"], leg=leg)
    if not calendar:
        return [f"   {label}: no data yet"]

    calendar_sorted = sorted(calendar, key=lambda r: r["price"])
    cheapest = calendar_sorted[0]
    prev_min = db.historical_min(route["name"], leg=leg)

    in_window = any(window_from <= e["departure_date"] <= window_to for e in calendar)

    header = f"   {label} ({len(calendar)} date(s)):"
    if not in_window:
        header += f" ⚠️ none within your requested {window_from}..{window_to} — showing nearest available"
    if prev_min is not None:
        if cheapest["price"] < prev_min:
            pct = (prev_min - cheapest["price"]) / prev_min * 100
            header += f" 🔥 new low, {pct:.0f}% below previous best"
        elif cheapest["price"] > prev_min:
            pct = (cheapest["price"] - prev_min) / prev_min * 100
            header += f" ({pct:.0f}% above best seen: {prev_min:.0f})"

    lines = [header]
    for entry in calendar_sorted[:top_n]:
        stops = "direct" if entry.get("stops") == 0 else f"{entry.get('stops')} stop(s)"
        gate = f", via {entry['gate']}" if entry.get("gate") else ""
        lines.append(
            f"      {entry['departure_date']}: {entry['price']:.0f} {entry['currency']} "
            f"({stops}{gate})"
        )
    return lines


def build_digest(top_n: int = 3) -> str:
    routes = load_routes()
    if not routes:
        return "No routes configured."

    lines = ["*Flight Price Digest*", ""]
    for route in routes:
        has_return = bool(route.get("return_date_from") and route.get("return_date_to"))
        lines.append(f"• *{route['name']}*")
        lines.extend(_leg_lines(
            route, "outbound", f"{route['origin']}→{route['destination']}", top_n,
            route["date_from"], route["date_to"],
        ))
        if has_return:
            lines.extend(_leg_lines(
                route, "return", f"{route['destination']}→{route['origin']}", top_n,
                route["return_date_from"], route["return_date_to"],
            ))
        lines.append("")

    return "\n".join(lines).rstrip()


def send_message(text: str):
    env = get_env()
    token = env["telegram_bot_token"]
    chat_id = env["telegram_chat_id"]
    if not token or not chat_id:
        raise RuntimeError(
            "Missing TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID in .env"
        )

    try:
        resp = request_with_retry(
            "post",
            TELEGRAM_API.format(token=token),
            data={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            timeout=30,
        )
    except Exception as e:
        raise RuntimeError(f"Could not reach Telegram after retries: {e}") from e

    if resp.status_code != 200:
        raise RuntimeError(f"Telegram send failed ({resp.status_code}): {resp.text}")


def run():
    text = build_digest()
    send_message(text)
    print("Digest sent.")


if __name__ == "__main__":
    run()
