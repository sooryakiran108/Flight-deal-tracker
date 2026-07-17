"""Local dashboard for managing routes and viewing price history.

Usage: streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import os
from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# On Streamlit Community Cloud, secrets are only exposed via st.secrets, not
# os.environ. Bridge them across so the rest of the codebase (which reads
# via python-dotenv/os.environ) works unchanged locally and in the cloud.
# Locally there's usually no secrets.toml at all, which st.secrets treats as
# an error rather than "empty" — so this whole lookup is best-effort.
try:
    for _key in ("TRAVELPAYOUTS_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "ADMIN_MODE"):
        if _key in st.secrets:
            os.environ[_key] = str(st.secrets[_key])
except Exception:
    pass

from src import db
from src.config import ROUTES_PATH, get_env, load_routes, save_routes
from src.travelpayouts_client import TravelpayoutsError
from dashboard.style import (
    CSS, ACCENT, MUTED_BAR, TEXT_SECONDARY,
    fmt_price, fmt_date, fmt_duration, fmt_stops, stat_tiles_html,
)

st.set_page_config(page_title="Flight Deal Tracker", page_icon="✈️", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

# routes.yaml is gitignored (it holds real travel dates) — on a deployed copy
# with no local file, materialize it privately from a Secrets entry instead.
if not ROUTES_PATH.exists():
    try:
        routes_yaml_secret = st.secrets.get("ROUTES_YAML")
    except Exception:
        routes_yaml_secret = None
    if routes_yaml_secret:
        ROUTES_PATH.parent.mkdir(parents=True, exist_ok=True)
        ROUTES_PATH.write_text(routes_yaml_secret)

ADMIN_MODE = get_env()["admin_mode"]
STALE_AFTER = timedelta(hours=6)

db.init_db()
routes = load_routes()

# Public (non-admin) view has no manual "fetch" button to avoid exposing the
# API token to abuse — instead it quietly refreshes itself if the data is old.
if not ADMIN_MODE and routes:
    last_checked_str = db.most_recent_checked_at()
    is_stale = True
    if last_checked_str:
        try:
            is_stale = datetime.now() - datetime.fromisoformat(last_checked_str) > STALE_AFTER
        except ValueError:
            is_stale = True
    if is_stale:
        from src.fetch_prices import run as fetch_run
        with st.spinner("Getting the latest fares..."):
            try:
                fetch_run()
            except TravelpayoutsError:
                pass  # show whatever data we have rather than blocking the page


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def _bar_chart(cal_df: pd.DataFrame, currency: str, key: str):
    cheapest_price = cal_df["price"].min()
    colors = [ACCENT if p == cheapest_price else MUTED_BAR for p in cal_df["price"]]
    fig = go.Figure(go.Bar(
        x=cal_df["departure_date"], y=cal_df["price"],
        marker_color=colors, marker_line_width=0,
        hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        height=200, margin=dict(l=0, r=0, t=8, b=0),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="system-ui, -apple-system, Segoe UI", color=TEXT_SECONDARY, size=11),
        xaxis=dict(showgrid=False, tickfont=dict(size=10)),
        yaxis=dict(showgrid=True, gridcolor="#eeece5", zeroline=False, tickfont=dict(size=10)),
        bargap=0.35,
    )
    st.plotly_chart(fig, use_container_width=True, key=key, config={"displayModeBar": False})


def _trend_chart(trend_df: pd.DataFrame, key: str):
    fig = go.Figure(go.Scatter(
        x=trend_df["checked_at"], y=trend_df["price"],
        mode="lines+markers", line=dict(color=ACCENT, width=2.5),
        marker=dict(size=5, color=ACCENT),
        hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        height=150, margin=dict(l=0, r=0, t=8, b=0),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="system-ui, -apple-system, Segoe UI", color=TEXT_SECONDARY, size=10),
        xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="#eeece5", zeroline=False),
    )
    st.plotly_chart(fig, use_container_width=True, key=key, config={"displayModeBar": False})


def _fare_list_html(cal_df: pd.DataFrame, currency: str) -> str:
    cheapest_price = cal_df["price"].min()
    rows = []
    for _, r in cal_df.iterrows():
        is_best = r["price"] == cheapest_price
        meta_bits = [fmt_stops(r.get("stops"))]
        dur = fmt_duration(r.get("duration_minutes"))
        if dur != "—":
            meta_bits.append(dur)
        if r.get("gate"):
            meta_bits.append(str(r["gate"]))
        rows.append(f"""
            <div class="fare-row {'best' if is_best else ''}">
                <div class="fare-date">{fmt_date(r['departure_date'])}{'<span class="best-tag">BEST</span>' if is_best else ''}</div>
                <div class="fare-meta">{' · '.join(meta_bits)}</div>
                <div class="fare-price">{fmt_price(r['price'], currency)}</div>
            </div>""")
    return f'<div class="fare-list">{"".join(rows)}</div>'


# ---------------------------------------------------------------------------
# Route add/edit dialog (replaces the old sidebar spreadsheet editor)
# ---------------------------------------------------------------------------

@st.dialog("Route")
def route_dialog(existing: dict | None, index: int | None):
    with st.form(key="route_form"):
        name = st.text_input("Name", value=(existing or {}).get("name", ""))
        c1, c2 = st.columns(2)
        origin = c1.text_input("From (IATA)", value=(existing or {}).get("origin", ""))
        destination = c2.text_input("To (IATA)", value=(existing or {}).get("destination", ""))
        c3, c4 = st.columns(2)
        date_from = c3.text_input("Depart window start", value=(existing or {}).get("date_from", ""), placeholder="YYYY-MM-DD")
        date_to = c4.text_input("Depart window end", value=(existing or {}).get("date_to", ""), placeholder="YYYY-MM-DD")
        c5, c6 = st.columns(2)
        return_from = c5.text_input("Return window start (optional)", value=(existing or {}).get("return_date_from") or "", placeholder="YYYY-MM-DD")
        return_to = c6.text_input("Return window end (optional)", value=(existing or {}).get("return_date_to") or "", placeholder="YYYY-MM-DD")
        c7, c8 = st.columns(2)
        currency = c7.text_input("Currency", value=(existing or {}).get("currency", "INR"))
        non_stop = c8.checkbox("Non-stop only", value=bool((existing or {}).get("non_stop", False)))

        save_col, delete_col = st.columns(2)
        saved = save_col.form_submit_button("Save", use_container_width=True, type="primary")
        deleted = delete_col.form_submit_button("Delete", use_container_width=True) if existing else False

    if saved:
        if not (name and origin and destination and date_from and date_to):
            st.error("Name, From, To, and the depart window are required.")
            return
        new_route = {
            "name": name.strip(), "origin": origin.strip().upper(), "destination": destination.strip().upper(),
            "date_from": date_from.strip(), "date_to": date_to.strip(),
            "return_date_from": return_from.strip() or None, "return_date_to": return_to.strip() or None,
            "currency": currency.strip().upper() or "INR", "non_stop": non_stop,
        }
        if index is not None:
            routes[index] = new_route
        else:
            routes.append(new_route)
        save_routes(routes)
        st.rerun()

    if deleted:
        routes.pop(index)
        save_routes(routes)
        st.rerun()


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
last_checked = db.most_recent_checked_at()
fetched_line = f"Last checked {last_checked}" if last_checked else "No checks yet"

st.markdown(
    f"""<div class="top-header">
        <div>
            <h1>Flight Deal Tracker</h1>
            <div class="subtitle">Daily lowest-fare monitoring for your saved routes.</div>
        </div>
        <div class="header-right">
            <div class="live-badge"><span class="dot"></span>Auto-checks daily</div>
            <div class="fetched">{fetched_line}</div>
        </div>
    </div>""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Controls row: route chips + add + actions — admin-only (local machine).
# Hidden on public deployments so strangers can't trigger API calls or spam
# your Telegram — the public view just reads whatever data is in the DB,
# refreshed automatically above if it's stale.
# ---------------------------------------------------------------------------
if ADMIN_MODE:
    n_chips = len(routes) + 1
    control_cols = st.columns(n_chips + 2, gap="small")

    for i, route in enumerate(routes):
        if control_cols[i].button(route["name"], key=f"chip_{i}", use_container_width=True):
            route_dialog(existing=route, index=i)

    if control_cols[len(routes)].button("+ Add route", key="chip_add", use_container_width=True):
        route_dialog(existing=None, index=None)

    if control_cols[-2].button("Fetch prices now", type="primary", use_container_width=True):
        from src.fetch_prices import run as fetch_run
        with st.spinner("Querying Travelpayouts for current fares..."):
            try:
                statuses = fetch_run()
            except TravelpayoutsError as e:
                st.error(str(e))
                statuses = []
            ok = [s for s in statuses if s["error"] is None]
            failed = [s for s in statuses if s["error"] is not None]
            if ok:
                st.success(f"Updated {len(ok)} leg(s).")
            for s in failed:
                st.error(f"{s['route']['name']} ({s['leg']}): {s['error']}")
        st.rerun()

    if control_cols[-1].button("Send test digest", use_container_width=True):
        from src.telegram_bot import run as telegram_run
        try:
            telegram_run()
            st.success("Digest sent to Telegram.")
        except Exception as e:
            st.error(str(e))

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Main: price calendar + trend per route
# ---------------------------------------------------------------------------

def render_leg(route: dict, leg: str, label: str, window_from: str, window_to: str):
    calendar = db.latest_calendar(route["name"], leg=leg)
    if not calendar:
        st.markdown(f'<div class="leg-label">{label}</div>', unsafe_allow_html=True)
        st.caption("No price checks yet for this leg. Click **Fetch prices now**.")
        return None

    cal_df = pd.DataFrame(calendar).sort_values("departure_date")
    cheapest = min(calendar, key=lambda r: r["price"])
    most_expensive = max(calendar, key=lambda r: r["price"])
    in_window = any(window_from <= c["departure_date"] <= window_to for c in calendar)
    currency = route["currency"]

    st.markdown(f'<div class="leg-label">{label}</div>', unsafe_allow_html=True)
    if not in_window:
        st.markdown(
            f'<div class="soft-note">No fares within your requested window '
            f'({fmt_date(window_from)} – {fmt_date(window_to)}) — showing the nearest available dates.</div>',
            unsafe_allow_html=True,
        )

    st.markdown(stat_tiles_html([
        {"label": "Cheapest", "value": fmt_price(cheapest["price"], currency)},
        {"label": "Priciest", "value": fmt_price(most_expensive["price"], currency)},
        {"label": "Dates found", "value": str(len(calendar))},
    ]), unsafe_allow_html=True)

    _bar_chart(cal_df, currency, key=f"calendar_{route['name']}_{leg}")
    st.markdown(_fare_list_html(cal_df, currency), unsafe_allow_html=True)

    trend = db.daily_cheapest_trend(route["name"], leg=leg)
    if len(trend) > 1:
        trend_df = pd.DataFrame(trend)
        trend_df["checked_at"] = pd.to_datetime(trend_df["checked_at"])
        st.caption("Cheapest price by day checked")
        _trend_chart(trend_df, key=f"trend_{route['name']}_{leg}")

    return cheapest


if not routes:
    st.info("No routes configured yet. Click **+ Add route** above.")
else:
    st.caption(
        "Stop count, duration and booking platform come from Travelpayouts' cached fare data. "
        "Airline name and exact departure/arrival times aren't available from this source — "
        "verify those on the linked booking platform before you book."
    )
    for route in routes:
        with st.container(border=True):
            st.markdown(f'<div class="route-title">{route["name"]}</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="route-path">{route["origin"]} → {route["destination"]}</div>',
                unsafe_allow_html=True,
            )
            has_return = bool(route.get("return_date_from") and route.get("return_date_to"))

            if has_return:
                cheapest_out = render_leg(
                    route, "outbound", f"{route['origin']} → {route['destination']}",
                    route["date_from"], route["date_to"],
                )
                st.markdown("<hr/>", unsafe_allow_html=True)
                cheapest_ret = render_leg(
                    route, "return", f"{route['destination']} → {route['origin']}",
                    route["return_date_from"], route["return_date_to"],
                )

                if cheapest_out and cheapest_ret:
                    total = cheapest_out["price"] + cheapest_ret["price"]
                    st.markdown(
                        f"""<div class="combo-banner">
                            <div class="combo-label">Best round-trip combo</div>
                            <div class="combo-price">{fmt_price(total, route['currency'])}</div>
                            <div class="combo-dates">Depart {fmt_date(cheapest_out['departure_date'])} ·
                                Return {fmt_date(cheapest_ret['departure_date'])}
                                (two separately-priced fares, not a single combined ticket)</div>
                        </div>""",
                        unsafe_allow_html=True,
                    )
            else:
                render_leg(
                    route, "outbound", f"{route['origin']} → {route['destination']}",
                    route["date_from"], route["date_to"],
                )
