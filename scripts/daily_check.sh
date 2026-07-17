#!/bin/bash
# Runs the daily fetch + Telegram digest. Designed to be called from cron,
# so it uses only absolute paths and never relies on an interactive shell env.
set -uo pipefail

PROJECT_DIR="/Users/sooryakiran/flight-deal-tracker"
VENV_PYTHON="$PROJECT_DIR/venv/bin/python"
LOG_DIR="$PROJECT_DIR/logs"
LOG_FILE="$LOG_DIR/cron.log"
MAX_LOG_LINES=2000

mkdir -p "$LOG_DIR"

# Keep the log from growing unbounded — trim to the last N lines before each run.
if [ -f "$LOG_FILE" ]; then
    tail -n "$MAX_LOG_LINES" "$LOG_FILE" > "$LOG_FILE.tmp" 2>/dev/null && mv "$LOG_FILE.tmp" "$LOG_FILE"
fi

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $1" >> "$LOG_FILE"; }

log "===== Starting daily check ====="

if [ ! -x "$VENV_PYTHON" ]; then
    log "FATAL: venv python not found at $VENV_PYTHON — is the venv set up?"
    exit 1
fi

cd "$PROJECT_DIR" || { log "FATAL: could not cd to $PROJECT_DIR"; exit 1; }

if "$VENV_PYTHON" -m src.fetch_prices >> "$LOG_FILE" 2>&1; then
    log "fetch_prices: OK"
else
    log "fetch_prices: FAILED (exit $?) — see output above"
fi

if "$VENV_PYTHON" -m src.telegram_bot >> "$LOG_FILE" 2>&1; then
    log "telegram_bot: OK"
else
    log "telegram_bot: FAILED (exit $?) — see output above"
fi

log "===== Finished daily check ====="
echo "" >> "$LOG_FILE"
