#!/bin/bash
# Stop only application processes recorded and verified by dev.py; keep PostgreSQL/data intact.
set -euo pipefail
cd -- "$(dirname -- "$0")"
export PATH="/Library/Frameworks/Python.framework/Versions/Current/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
fail() {
    local result=$?
    printf '\nThe app did not stop completely. See the message above.\n'
    if [ -t 0 ]; then read -r -p 'Press Enter to close this window...' ignored || true; fi
    exit "$result"
}
trap fail ERR
python3 scripts/dev.py stop
printf '\nThe app has stopped. PostgreSQL is still running. Double-click Start.command to open the app again.\n'
