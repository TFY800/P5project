# 06 Running and testing

## Start from Finder

Install JDK 21 and Python 3. Open `project/` in Finder and double-click [Start.command](../Start.command). It starts PostgreSQL, builds the four services if needed and opens [localhost:8080](http://localhost:8080). Install the Apple Command Line Tools if the script needs to build PostgreSQL from source.

Double-click [Stop.command](../Stop.command) to stop the website and the four services. PostgreSQL keeps running. If the old project layout is still running, stop it before starting the new version.

Keep `.local/`, `.env` and `.build-cache/` in the repository root when updating. The database is in `.local/postgres`, and `.env` holds local settings such as database passwords. Accounts and auctions are still there the next time you start the project.

## Run from the terminal

From the repository root:

```sh
cd project
java -version
python3 --version
```

If PostgreSQL is already installed, set `PG_BIN` to its bin directory. Otherwise, run `./scripts/bootstrap-postgres.sh` to install PostgreSQL 17.6 in `.build-cache/postgres/` in the repository root.

```sh
python3 scripts/dev.py db-init
python3 scripts/dev.py build
python3 scripts/dev.py start
python3 scripts/dev.py status
```

On the first run, `db-init` creates a local `.env` and sets up three databases for User, Item and Auction. It keeps existing data and passwords. When the services start, Flyway runs the database migrations and JPA checks the mappings. The website uses port 8080, the services use 8081–8084, and PostgreSQL uses 55432.

```sh
python3 scripts/dev.py stop
python3 scripts/dev.py db-stop
```

To test reconnection, run `python3 scripts/dev.py stop notification`, then `python3 scripts/dev.py start notification`. The scripts manage the processes they started.

## Open in IntelliJ IDEA

1. Use **File → Open** to open `project/` and select JDK 21.
2. In the Maven tool window, link the four service `pom.xml` files and select Maven Wrapper.
3. Run `python3 scripts/dev.py db-init` in the terminal. If you start a service in IDEA, stop the script-managed process on the same port first and add the environment variables to the run configuration. You can also use the project scripts in the IDEA terminal.
4. Open [localhost:8080](http://localhost:8080). If you start the backend in IDEA, run `python3 scripts/dev.py start client` to serve the website.

## Configuration and troubleshooting

- [`.env.example`](../.env.example) lists the available settings. The scripts read `.env` from the repository root. If you start Spring Boot directly, supply those settings through environment variables. Keep your real `.env` on your computer.
- `JWT_SECRET` is used for login tokens, and `INTERNAL_SECRET` is used for internal HTTP calls. User, Item and Auction have separate database settings.
- If a service fails to start, check the logs in `.local/` and check its port. The build stops any Java services started by the project scripts. Start them again after the build.
- If the page says it is offline, check whether it reconnects after restarting Notification. Compare the price on the page with the current price from the Auction HTTP API.

## Run the tests

Start the app using the steps above. From `project/`, run:

```sh
python3 tests/integration.py -v
node tests/live.test.mjs
```

The Python suite exercises the running services with HTTP, WebSocket and PostgreSQL. It creates test listings and accounts and restarts services during the recovery checks. Start the app using the scripts for this suite. The JavaScript test needs Node and has no npm dependencies. Maven `verify` builds the services separately.

## Recorded results

The earlier local run on macOS with JDK 21 and PostgreSQL 17.6 passed eight integration tests. The suite covered registration and login, item ownership, auction creation after a restart, bid rules, concurrent bids, auction expiry, notification recovery and a bid held by a database lock until after the deadline.

The JavaScript test checks what happens when a message arrives during an HTTP read, when messages arrive twice or out of order, and when the WebSocket reconnects. The price on the page should stay at the newest version it has read.

In the two-tab browser test, a buyer bid 2,500 and then 3,000 HUF. The seller's tab showed 3,000 HUF and two bids without a refresh. With Notification stopped, a 3,500 HUF bid was still accepted. After Notification restarted, the seller's tab reconnected and showed 3,500 HUF and three bids. The price and bid history were still there after the local database and services restarted.

The earlier browser test used a 662 px-wide viewport. A separate phone or Safari/Firefox run remains to be checked.

## Repeat the demo

Follow [Try live bidding](../README.md#try-live-bidding). For the reconnect case, stop Notification with `python3 scripts/dev.py stop notification`, place a bid and start it again with `python3 scripts/dev.py start notification`. Watch the seller's tab reconnect and show the accepted bid. For expiry, let one auction end with a bid and another end without any bids.
