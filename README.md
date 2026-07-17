# Flight Deal Tracker

Monitors the cheapest fare on your chosen routes daily, keeps a price history,
sends you a morning digest on Telegram, and gives you a local dashboard to
manage routes and see price trends.

## 1. Get API credentials

**Travelpayouts (flight prices)** — free, self-service, no approval queue:
1. Sign up at https://www.travelpayouts.com (free account)
2. Go to your account's API section (https://www.travelpayouts.com/developers/api)
   and grab your **token**
3. This uses the `month-matrix` endpoint (cheapest fare per day for a
   route/month) — rate limit is 10 requests/second, far more than a personal
   daily-check bot needs.

> Note: this project originally targeted the Amadeus self-service API, but
> Amadeus fully decommissioned that portal (including existing keys) on
> July 17, 2026. Travelpayouts is the replacement used here.

**Telegram bot**:
1. Message [@BotFather](https://t.me/BotFather) on Telegram → `/newbot` → copy the token
2. Message your new bot once (anything), then visit
   `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser to find your
   `chat.id` in the JSON response
3. Put both values in `.env`

### Route config: one-way vs. round trip

Each entry in `config/routes.yaml` always does a flexible one-way search for
the outbound leg (`date_from`/`date_to` window — every date in range gets
priced, not just the cheapest one). To also track a return leg with its own
independent flexible window, add `return_date_from`/`return_date_to`:

```yaml
- name: Parents Dubai
  origin: TRV
  destination: SHJ
  date_from: '2026-10-28'          # flexible outbound window
  date_to: '2026-11-03'
  return_date_from: '2026-11-14'   # flexible return window (its own period)
  return_date_to: '2026-11-22'
  currency: INR
  non_stop: false
```

With both `return_date_from`/`return_date_to` set, the fetcher runs two
independent flexible searches — outbound (`origin`→`destination`) and return
(`destination`→`origin`) — and stores a full price calendar for each. The
dashboard shows both calendars side by side plus the cheapest outbound-price +
cheapest return-price combo (this is two separately-priced one-way fares
added together, not a single combined round-trip fare — Travelpayouts'
free tier doesn't have reliable combined round-trip data for less-searched
routes). Leave both return fields blank for a pure one-way search.

Each fare in the calendar also comes with **stops**, **flight duration**, and
**booking platform** (the OTA/"gate" that price was found on), shown in a
table under each chart in the dashboard. Note: Travelpayouts is cached
pricing data, not a live booking search — it does **not** include airline
name or departure/arrival clock times. For that level of detail you'd click
through to the named booking platform around your target date, or use a live
flight-search API instead (a heavier integration than this project currently
does).

## 2. Install

```bash
cd ~/flight-deal-tracker
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env with your Travelpayouts + Telegram credentials
```

## 3. Configure routes

Edit `config/routes.yaml` — add as many origin/destination pairs and date
windows as you like. You can also manage routes from the dashboard (below).

## 4. Try it manually

```bash
python -m src.fetch_prices   # fetches + stores today's cheapest fares
python -m src.telegram_bot   # sends the digest to Telegram
```

## 5. Dashboard

```bash
streamlit run dashboard/app.py
```

Opens at `http://localhost:8501`. From there you can:
- Add/edit/remove routes (airports, date windows, one-way/non-stop, currency)
- Trigger a manual price fetch
- Send a test Telegram digest
- View price-history charts per route

## 6. Automate the daily check + morning digest

This is already set up: `scripts/daily_check.sh` runs the fetch + Telegram
digest back-to-back, and is installed in your crontab to run **daily at
10:30 AM**:

```
30 10 * * * /Users/sooryakiran/flight-deal-tracker/scripts/daily_check.sh
```

View/edit it with `crontab -e` (or `crontab -l` to just view). The script:
- Uses only absolute paths (the venv's `python` directly, no reliance on
  `$PATH` or shell rc files — cron's environment is minimal)
- Logs every run to `logs/cron.log`, trimmed to the last 2000 lines so it
  never grows unbounded
- Runs `fetch_prices` and `telegram_bot` independently — one failing
  doesn't block the other, and both outcomes are logged
- Retries transient network failures (timeouts, connection errors) up to
  3 times with backoff, for both the Travelpayouts and Telegram requests

**To verify it's working**, check `logs/cron.log` the next morning — you
should see a `===== Starting daily check =====` block with `fetch_prices: OK`
and `telegram_bot: OK` lines.

**macOS gotcha**: cron sometimes needs "Full Disk Access" granted to
`/usr/sbin/cron` in System Settings → Privacy & Security to run reliably,
and it won't fire at all while the Mac is asleep (it doesn't catch up missed
runs on wake, unlike `launchd`). If the log doesn't show a run at 10:30 the
next day, that's the first thing to check — ask if you want a `launchd`
agent set up instead, which handles both of those better on macOS.

## Notes / limits

- Travelpayouts prices are aggregated/cached (not a live GDS query) — good
  for trend/deal detection, not for booking. Always verify on the airline
  or OTA site before buying.
- The `month-matrix` endpoint returns the cheapest fare per day for a whole
  month in one call; the client fetches one call per month covered by your
  route's `date_from`/`date_to` window and filters down to that range.
- SQLite database lives at `data/flights.db` — delete it anytime to reset history.
