#!/bin/bash
# Double-click in Finder. Resolve paths independently of Terminal's working directory.
set -euo pipefail
cd -- "$(dirname -- "$0")"
export PATH="/Library/Frameworks/Python.framework/Versions/Current/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
fail() {
    local result=$?
    printf '\nStartup failed. See the message above. Your database and local settings are still in place.\n'
    if [ -t 0 ]; then read -r -p 'Press Enter to close this window...' ignored || true; fi
    exit "$result"
}
trap fail ERR
if ! command -v python3 >/dev/null 2>&1; then
    printf 'Python 3 was not found. Install Python 3 and try again.\n'
    false
fi
if selected_jdk=$(/usr/libexec/java_home -v 21 2>/dev/null); then
    export JAVA_HOME="$selected_jdk"
    export PATH="$JAVA_HOME/bin:$PATH"
fi
python3 scripts/launch.py "$@"
