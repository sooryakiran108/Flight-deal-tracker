from __future__ import annotations

from datetime import date, timedelta

import requests

from src.http_utils import request_with_retry

MONTH_MATRIX_URL = "https://api.travelpayouts.com/v2/prices/month-matrix"


class TravelpayoutsError(RuntimeError):
    pass


def _month_starts(date_from: str, date_to: str) -> list[date]:
    """First-of-month dates covering [date_from, date_to] inclusive."""
    start = date.fromisoformat(date_from)
    end = date.fromisoformat(date_to)

    months = []
    cursor = date(start.year, start.month, 1)
    while cursor <= end:
        months.append(cursor)
        cursor = date(cursor.year + 1, 1, 1) if cursor.month == 12 else date(cursor.year, cursor.month + 1, 1)
    return months


class TravelpayoutsClient:
    """Wrapper around the Travelpayouts Data API 'month-matrix' endpoint,
    which returns the cheapest cached fare per departure date for a route/month,
    including the booking platform, stop count and flight duration for that fare.

    Free, self-service: sign up at travelpayouts.com and grab a token from
    your account's API section — no OAuth, no approval queue.

    Note: this is aggregated/cached pricing data, not a live GDS search — it
    does not include airline name or departure/arrival clock times.
    """

    def __init__(self, token: str):
        if not token:
            raise TravelpayoutsError(
                "Missing Travelpayouts token. Set TRAVELPAYOUTS_TOKEN in .env"
            )
        self.token = token

    def _fetch_month(self, origin: str, destination: str, month_start: date, currency: str) -> list[dict]:
        try:
            resp = request_with_retry(
                "get",
                MONTH_MATRIX_URL,
                params={
                    "origin": origin.upper(),
                    "destination": destination.upper(),
                    "month": month_start.isoformat(),
                    "currency": currency.lower(),
                    "show_to_affiliates": "false",
                    "token": self.token,
                },
                timeout=30,
            )
        except requests.exceptions.RequestException as e:
            raise TravelpayoutsError(f"Could not reach Travelpayouts API after retries: {e}") from e

        if resp.status_code != 200:
            raise TravelpayoutsError(
                f"Month-matrix request failed for {origin}->{destination} "
                f"({resp.status_code}): {resp.text}"
            )

        payload = resp.json()
        if not payload.get("success", True):
            raise TravelpayoutsError(f"Travelpayouts API returned an error: {payload}")

        data = payload.get("data", [])
        return list(data.values()) if isinstance(data, dict) else data

    def _search_window(
        self, origin: str, destination: str, date_from: str, date_to: str, currency: str, non_stop: bool
    ) -> list[dict]:
        """One search pass, no widening. Returns fares within [date_from, date_to]."""
        entries = []
        for month_start in _month_starts(date_from, date_to):
            entries.extend(self._fetch_month(origin, destination, month_start, currency))

        results = []
        for entry in entries:
            depart_date = entry.get("depart_date") or entry.get("date")
            price = entry.get("value")
            if price is None:
                price = entry.get("price")
            if depart_date is None or price is None:
                continue
            if not (date_from <= depart_date <= date_to):
                continue
            stops = entry.get("number_of_changes")
            if non_stop and stops not in (0, None):
                continue
            results.append({
                "departure_date": depart_date,
                "price": float(price),
                "gate": entry.get("gate"),
                "stops": stops,
                "duration_minutes": entry.get("duration"),
            })

        results.sort(key=lambda x: x["price"])
        return results

    def cheapest_dates(
        self,
        origin: str,
        destination: str,
        date_from: str,
        date_to: str,
        currency: str = "inr",
        non_stop: bool = False,
        auto_widen: bool = True,
        max_widen_days: int = 45,
        widen_step_days: int = 7,
    ) -> list[dict]:
        """Returns [{departure_date, price, gate, stops, duration_minutes}, ...]
        sorted by price ascending, restricted to the [date_from, date_to] window.

        If the window comes up empty and auto_widen is True, the search window
        is symmetrically expanded (in widen_step_days increments, up to
        max_widen_days total on each side) until fares are found or the cap is
        hit — this corridor's cached data can be sparse, so an exact narrow
        window may simply have nothing in it even though nearby dates do.
        """
        original_from, original_to = date_from, date_to
        widened_by = 0
        today = date.today()

        while True:
            results = self._search_window(origin, destination, date_from, date_to, currency, non_stop)
            if results or not auto_widen or widened_by >= max_widen_days:
                break

            widened_by += widen_step_days
            new_from = date.fromisoformat(original_from) - timedelta(days=widened_by)
            new_to = date.fromisoformat(original_to) + timedelta(days=widened_by)
            date_from = max(new_from, today).isoformat()
            date_to = new_to.isoformat()

        if not results:
            print(
                f"[debug] {origin}->{destination}: no fares found even after widening "
                f"{original_from}..{original_to} out to {date_from}..{date_to} "
                f"(non_stop={non_stop})"
            )
        elif (date_from, date_to) != (original_from, original_to):
            print(
                f"[info] {origin}->{destination}: no fares in requested window "
                f"{original_from}..{original_to} — widened search to {date_from}..{date_to} "
                f"and found {len(results)} fare(s)"
            )

        return results
