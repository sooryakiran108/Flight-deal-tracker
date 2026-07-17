from datetime import date as date_cls

# Palette matches ~/content-agent/dashboard/style.css so both dashboards feel
# like the same product family.
PAGE = "#f9f9f7"
SURFACE = "#ffffff"
TEXT = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
MUTED = "#898781"
BORDER = "rgba(11, 11, 11, 0.10)"
ACCENT = "#2a78d6"
ACCENT_SOFT = "#cde2fb"
ACCENT_DARK = "#184f95"
GOOD = "#0ca30c"
MUTED_BAR = "#dedcd5"

CURRENCY_SYMBOLS = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "AED": "AED "}

CSS = f"""
<style>
html, body, [class*="css"] {{
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
}}

[data-testid="stAppViewContainer"], .stApp {{
    background-color: {PAGE} !important;
    color: {TEXT} !important;
}}
[data-testid="stHeader"] {{ background-color: {PAGE} !important; }}
[data-testid="stToolbar"] {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
p, span, div, label, li {{ color: {TEXT}; }}
[data-testid="stCaptionContainer"] {{ color: {MUTED} !important; }}

.main .block-container {{
    max-width: 1320px;
    padding: 40px 32px 90px;
}}

/* ---- Header ---- */
.top-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 28px;
}}
.top-header h1 {{
    font-size: 26px;
    font-weight: 700;
    margin: 0;
    letter-spacing: -0.01em;
    color: {TEXT};
}}
.top-header .subtitle {{
    color: {TEXT_SECONDARY};
    font-size: 15px;
    margin-top: 2px;
}}
.header-right {{ text-align: right; }}
.live-badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    font-weight: 600;
    color: {GOOD};
}}
.live-badge .dot {{
    width: 7px; height: 7px; border-radius: 50%;
    background: {GOOD};
    animation: pulse 1.8s infinite;
}}
@keyframes pulse {{
    0% {{ box-shadow: 0 0 0 0 rgba(12,163,12,0.45); }}
    70% {{ box-shadow: 0 0 0 7px rgba(12,163,12,0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(12,163,12,0); }}
}}
.fetched {{ font-size: 11.5px; color: {MUTED}; margin-top: 3px; }}

/* ---- Stat tiles ---- */
.stat-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin: 14px 0 20px; }}
.stat-tile {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 16px;
    box-shadow: 0 1px 2px rgba(11,11,11,0.04), 0 8px 24px rgba(11,11,11,0.06);
    padding: 18px 20px;
}}
.stat-tile .label {{
    font-size: 12px; color: {MUTED}; text-transform: uppercase;
    letter-spacing: 0.04em; margin-bottom: 6px; font-weight: 600;
}}
.stat-tile .value {{
    font-size: 26px; font-weight: 700; letter-spacing: -0.01em;
    font-variant-numeric: tabular-nums; color: {TEXT};
}}

/* ---- Panels (route cards) ---- */
[data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 18px !important;
    border: 1px solid {BORDER} !important;
    background: {SURFACE} !important;
    box-shadow: 0 1px 2px rgba(11,11,11,0.04), 0 8px 24px rgba(11,11,11,0.06);
}}
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {{
    margin-bottom: 22px;
}}

.route-title {{ font-size: 19px; font-weight: 700; letter-spacing: -0.01em; color: {TEXT}; }}
.route-path {{
    font-size: 12.5px; color: {MUTED}; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px;
}}
.leg-label {{
    font-size: 12.5px; font-weight: 700; color: {ACCENT};
    text-transform: uppercase; letter-spacing: 0.05em; margin: 6px 0 4px 0;
}}
.section-title {{ font-size: 15px; font-weight: 700; color: {TEXT}; letter-spacing: -0.01em; margin: 0 0 4px; }}

/* ---- Fare list ---- */
.fare-list {{ margin: 0.4rem 0 0.1rem 0; }}
.fare-row {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 0.75rem 0.1rem; border-bottom: 1px solid {BORDER}; gap: 1rem;
}}
.fare-row:last-child {{ border-bottom: none; }}
.fare-row.best {{
    background: {ACCENT_SOFT};
    border-radius: 12px;
    padding: 0.75rem 0.9rem;
    margin: 0.1rem 0;
    border-bottom: none;
}}
.fare-date {{ font-size: 0.92rem; font-weight: 600; color: {TEXT}; min-width: 132px; }}
.fare-date .best-tag {{
    display: inline-block; font-size: 0.65rem; font-weight: 700; color: {ACCENT};
    background: #fff; border-radius: 6px; padding: 1px 6px; margin-left: 6px;
    letter-spacing: 0.03em; vertical-align: middle;
}}
.fare-meta {{ font-size: 0.82rem; color: {TEXT_SECONDARY}; flex: 1; text-align: center; }}
.fare-price {{ font-size: 1rem; font-weight: 700; color: {TEXT}; min-width: 90px; text-align: right; font-variant-numeric: tabular-nums; }}

/* ---- Combo banner (flat, no gradient, matches content-agent's flatter style) ---- */
.combo-banner {{
    background: {ACCENT};
    border-radius: 16px;
    padding: 1.2rem 1.5rem;
    color: white;
    margin-top: 0.6rem;
}}
.combo-banner .combo-label {{
    font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.06em;
    opacity: 0.85; font-weight: 700; margin-bottom: 4px;
}}
.combo-banner .combo-price {{ font-size: 1.7rem; font-weight: 700; letter-spacing: -0.01em; }}
.combo-banner .combo-dates {{ font-size: 0.82rem; opacity: 0.9; margin-top: 3px; }}

.soft-note {{
    font-size: 0.82rem; color: {TEXT_SECONDARY}; background: {ACCENT_SOFT};
    border-radius: 10px; padding: 0.55rem 0.85rem; margin: 0.4rem 0 0.7rem 0;
}}

/* ---- Buttons: pill / chip style ---- */
.stButton > button {{
    border-radius: 980px;
    font-weight: 600;
    font-size: 13.5px;
    border: 1px solid {BORDER};
    background-color: {SURFACE};
    color: {TEXT};
}}
.stButton > button:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
.stButton > button[kind="primary"] {{
    background: {ACCENT}; border-color: {ACCENT}; color: #ffffff;
}}
.stButton > button[kind="primary"]:hover {{ background: {ACCENT_DARK}; }}
.stButton > button[kind="primary"] p {{ color: #ffffff; }}

/* ---- Dialog / form inputs (Streamlit 1.5x uses testid selectors, not stable classes) ---- */
[data-testid="stDialog"] {{
    background-color: {SURFACE} !important;
}}
div[role="dialog"][aria-modal="true"] {{
    background-color: {SURFACE} !important;
    color: {TEXT} !important;
}}
div[role="dialog"][aria-modal="true"] * {{
    color: {TEXT};
}}
[data-testid="stTextInputRootElement"] {{
    background-color: {SURFACE} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 8px !important;
}}
[data-testid="stTextInputRootElement"] input {{
    background-color: {SURFACE} !important;
    color: {TEXT} !important;
}}
[data-testid="stWidgetLabel"] p {{
    color: {TEXT_SECONDARY} !important;
    font-size: 0.8rem !important;
}}
[data-testid="stFormSubmitButton"] button, [data-testid="stBaseButton-secondaryFormSubmit"] {{
    border-radius: 980px !important;
    font-weight: 600 !important;
    border: 1px solid {BORDER} !important;
    background-color: {SURFACE} !important;
    color: {TEXT} !important;
}}
[data-testid="stFormSubmitButton"] button[data-testid="stBaseButton-primaryFormSubmit"] {{
    background: {ACCENT} !important;
    border-color: {ACCENT} !important;
    color: #ffffff !important;
}}
[data-testid="stBaseButton-primaryFormSubmit"] p {{ color: #ffffff !important; }}

hr {{ margin: 0.4rem 0; border-color: {BORDER}; }}

@media (max-width: 900px) {{
    .stat-row {{ grid-template-columns: repeat(1, 1fr); }}
}}
</style>
"""


def fmt_price(price: float, currency: str) -> str:
    symbol = CURRENCY_SYMBOLS.get((currency or "").upper(), f"{(currency or '').upper()} ")
    return f"{symbol}{price:,.0f}"


def fmt_date(iso_str: str) -> str:
    try:
        d = date_cls.fromisoformat(iso_str)
        return d.strftime("%b %d, %Y")
    except (ValueError, TypeError):
        return iso_str or "—"


def fmt_duration(minutes) -> str:
    if not minutes:
        return "—"
    h, m = divmod(int(minutes), 60)
    return f"{h}h {m}m" if h else f"{m}m"


def fmt_stops(stops) -> str:
    if stops is None:
        return "—"
    return "Direct" if stops == 0 else f"{stops} stop{'s' if stops > 1 else ''}"


def stat_tiles_html(tiles: list[dict]) -> str:
    cells = "".join(
        f'<div class="stat-tile"><div class="label">{t["label"]}</div>'
        f'<div class="value">{t["value"]}</div></div>'
        for t in tiles
    )
    return f'<div class="stat-row">{cells}</div>'
