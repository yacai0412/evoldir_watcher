#!/bin/bash
# Wrapper for evoldir_watcher.py — loads env from ~/.evoldir_watcher.env
# Called by cron daily

set -e

ENV_FILE="$HOME/.evoldir_watcher.env"
LOG_FILE="$HOME/.cache/evoldir_watcher/cron.log"

if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

echo "=== $(date) ===" >> "$LOG_FILE"
python3 "$HOME/evoldir_watcher.py" >> "$LOG_FILE" 2>&1
