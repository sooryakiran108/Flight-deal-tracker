"""Run daily: checks the cheapest fare for every route in config/routes.yaml
and stores the result in the local SQLite database.

Usage: python -m src.fetch_prices
"""
from src import db
from src.travelpayouts_client import TravelpayoutsClient, TravelpayoutsError
from src.config import get_env, load_routes


def _fetch_leg(client, route, leg, origin, destination, date_from, date_to):
    """Fetches and stores one leg (outbound/return) of a route.
    Returns a status dict: {route, leg, price, error, count}.
    """
    try:
        options = client.cheapest_dates(
            origin=origin,
            destination=destination,
            date_from=date_from,
            date_to=date_to,
            currency=route["currency"],
            non_stop=route["non_stop"],
        )
    except TravelpayoutsError as e:
        print(f"[ERROR] {route['name']} ({leg}): {e}")
        return {"route": route, "leg": leg, "price": None, "error": str(e), "count": 0}

    if not options:
        msg = f"no fares found for this date range ({date_from}..{date_to})"
        print(f"[WARN] {route['name']} ({leg}): {msg}")
        return {"route": route, "leg": leg, "price": None, "error": msg, "count": 0}

    db.insert_price_checks(route, options, leg=leg)
    best = options[0]
    print(
        f"{route['name']} ({leg}): cheapest {best['price']} {route['currency']} "
        f"on {best['departure_date']} ({len(options)} date(s) found in window)"
    )
    return {"route": route, "leg": leg, "price": best, "error": None, "count": len(options)}


def run():
    """Returns one status dict per route/leg:
    {"route": route, "leg": "outbound"|"return", "price": best_or_None,
     "error": message_or_None, "count": n}
    """
    env = get_env()
    db.init_db()
    client = TravelpayoutsClient(env["travelpayouts_token"])

    routes = load_routes()
    if not routes:
        print("No routes configured in config/routes.yaml")
        return []

    statuses = []
    for route in routes:
        statuses.append(_fetch_leg(
            client, route, "outbound",
            route["origin"], route["destination"],
            route["date_from"], route["date_to"],
        ))

        if route.get("return_date_from") and route.get("return_date_to"):
            statuses.append(_fetch_leg(
                client, route, "return",
                route["destination"], route["origin"],
                route["return_date_from"], route["return_date_to"],
            ))

    return statuses


if __name__ == "__main__":
    run()
