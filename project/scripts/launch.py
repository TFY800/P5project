#!/usr/bin/env python3
"""One-click macOS startup, reusing the reviewed local lifecycle tools."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import dev


def needs_build():
    for name in dev.SERVICES:
        jar = dev.ROOT / (name + '-service') / 'target' / (name + '-service-0.0.1-SNAPSHOT.jar')
        stamp = dev.LOCAL / (name + '.build.json')
        try:
            record = json.loads(stamp.read_text())
            if record.get('source') != dev.fingerprint(name):
                return True
            if record.get('jar') != hashlib.sha256(jar.read_bytes()).hexdigest():
                return True
        except (OSError, ValueError):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description='Start the local P5 auction project.')
    parser.add_argument('--no-browser', action='store_true', help='Start without opening the browser.')
    args = parser.parse_args()
    os.chdir(dev.ROOT)
    print('Starting SecondRound (Programming 5)', flush=True)
    print('Project folder: ' + str(dev.ROOT), flush=True)
    java = shutil.which('java')
    if not java:
        raise SystemExit('Java was not found. Install JDK 21 and try again.')
    version = subprocess.run([java, '-version'], capture_output=True, text=True)
    if version.returncode or not re.search(r'version "21(?:\.|\")', version.stdout + version.stderr):
        raise SystemExit('Select or install JDK 21 and try again.')

    try:
        dev.pg_bin()
    except SystemExit:
        if dev.environment().get('PG_BIN'):
            raise SystemExit('PostgreSQL was not found at PG_BIN. Check the path in your local .env file.')
        for tool in ['cc', 'make', 'curl', 'shasum']:
            if not shutil.which(tool):
                raise SystemExit('To set up PostgreSQL, install ' + tool + '. See docs/06-running-and-testing.md.')
        print('First run: downloading and building PostgreSQL in this checkout. This may take a few minutes.', flush=True)
        subprocess.run([str(dev.ROOT / 'scripts/bootstrap-postgres.sh')], check=True)

    print('\n[1/3] Starting PostgreSQL with your existing data and passwords...', flush=True)
    dev.db_init()
    if needs_build():
        print('\n[2/3] Building the four services. Maven downloads dependencies on the first build.', flush=True)
        dev.build()
    else:
        print('\n[2/3] Using the existing build.', flush=True)
    print('\n[3/3] Starting the four services and the website...', flush=True)
    for name in dev.SERVICES + ['client']:
        dev.start(name)
    print('\nSecondRound is ready at http://localhost:8080', flush=True)
    print('The services keep running when you close this window.', flush=True)
    print('Double-click Stop.command to stop the app. Logs are in .local/.', flush=True)
    if not args.no_browser:
        if subprocess.run(['/usr/bin/open', 'http://localhost:8080']).returncode:
            print('The browser did not open. Visit the address above to open SecondRound.', flush=True)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nStartup was interrupted. Use Stop.command to stop any services that started.', file=sys.stderr)
        sys.exit(130)
    except subprocess.CalledProcessError:
        sys.exit('Startup did not finish. Check the error above and the logs in .local/. Your database and settings are still in place.')
