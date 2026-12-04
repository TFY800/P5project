# 06 Running and testing

## Start and check the app

For the Finder setup on macOS, follow the [Quick start](../../README.md#quick-start-on-macos). To start from a terminal, install JDK 21 and Python 3 and open `project/`.

If PostgreSQL is already installed, set `PG_BIN` to its `bin` directory. Otherwise, run `./scripts/bootstrap-postgres.sh` to install the local copy. Then run:

```sh
python3 scripts/dev.py db-init
python3 scripts/dev.py build
python3 scripts/dev.py start
python3 scripts/dev.py status
```

Open [localhost:8080](http://localhost:8080). `status` lists the processes managed by the script. Each Java service also exposes `/api/health`. For example, check Auction with `curl -fsS http://localhost:8083/api/health`.

`Stop.command` or `python3 scripts/dev.py stop` stops the website and the four services. To stop the local PostgreSQL instance as well, run `python3 scripts/dev.py db-stop`. Keep `.local/` and `.env` in the repository root to retain local data and settings.

## Open in IntelliJ IDEA

Open `project/`, select JDK 21 and link the four service `pom.xml` files with Maven Wrapper. Initialize the database with `python3 scripts/dev.py db-init`. If you start a service in IDEA, stop the script-managed instance on the same port first and supply the environment variables from `.env` in the run configuration. Start the website with `python3 scripts/dev.py start client`. [Environment variable reference](../.env.example)

## Troubleshooting

| Symptom | What to check | What to do |
| --- | --- | --- |
| The script reports that `8080` is occupied | Run `lsof -nP -iTCP:8080 -sTCP:LISTEN` on macOS to identify the process. Use the reported port for service or database conflicts. | If an earlier SecondRound instance is using the port, stop it from that checkout and try again. |
| A Java service exits during startup | Check `.local/user.log`, `.local/item.log`, `.local/auction.log` or `.local/notification.log` in the repository root. | Check the first error in the log. If it reports a database connection problem, confirm that `db-init` succeeded and the service has the settings from `.env`. |
| PostgreSQL fails to initialize or start | Check `.local/initdb.log` or `.local/postgres.log`. The project database uses port `55432`. | Check `PG_BIN` and whether another process is already listening on `55432`. |
| The page loads but live updates show as offline | Check `python3 scripts/dev.py status` and `.local/notification.log`. Notification uses port `8084`. | If Notification has stopped, run `python3 scripts/dev.py start notification`. Keep the auction page open and watch it reconnect. |

## Run the tests

Start the app with the project scripts before running the integration suite. It creates test accounts and listings and restarts services during recovery checks. The JavaScript test needs Node and has no npm dependencies.

```sh
python3 tests/integration.py -v
node tests/live.test.mjs
```

| Test | What should happen |
| --- | --- |
| [Authentication and database isolation](../tests/integration.py#L144) | Duplicate emails and invalid tokens are rejected. Service database credentials only grant access to their own database. |
| [Item ownership and freezing](../tests/integration.py#L178) | The seller can edit an item before publication. Once it is frozen for an auction, editing is rejected. |
| [Auction creation and recovery](../tests/integration.py#L201) | An auction saved while Item is offline becomes active after Item returns. |
| [Bid rules and retries](../tests/integration.py#L220) | Invalid bids are rejected. Retrying the same valid bid returns the original bid ID. |
| [Concurrent bids](../tests/integration.py#L242) | Accepted prices rise in version order. Concurrent retries with the same key save one bid. |
| [Auction expiry and restart](../tests/integration.py#L262) | After Auction restarts, expired auctions close with a winner or as unsold. |
| [WebSocket delivery and recovery](../tests/integration.py#L279) | Subscribers receive events for their auction. If a bid is accepted during an outage, its event is delivered after Notification restarts. |
| [Bid waiting past the deadline](../tests/integration.py#L318) | A new bid that acquires the database lock after the deadline is rejected. |
| [Browser reconnect and duplicate events](../tests/live.test.mjs) | The browser catches up after reconnecting and keeps the latest state when old or duplicate events arrive. |

## Recorded results

The recorded macOS run used JDK 21 and PostgreSQL 17.6 and passed all eight integration tests.

## Repeat the demo

### Recover from a Notification outage

Follow the [live bidding demo](../../README.md#try-live-bidding) to open the same active auction in a seller window and a buyer window. Keep both windows open.

1. From `project/`, run `python3 scripts/dev.py stop notification`.
2. Place a valid bid in the buyer window. The bid should be accepted.
3. Run `python3 scripts/dev.py start notification`. The seller window should reconnect and show the latest price and bid history. It may show the price sooner through its periodic HTTP check.

```mermaid
sequenceDiagram
    participant B as Buyer window
    participant A as Auction service
    participant N as Notification service
    participant S as Seller window

    Note over A,N: Notification is offline
    B->>A: Place a valid bid
    A->>A: Save the bid and pending event
    A-->>B: Bid accepted
    opt Periodic HTTP check runs during the outage
        S->>A: Request latest auction state
        A-->>S: Return the current price
    end
    Note over N: Notification restarts
    S->>N: Reconnect and subscribe
    N-->>S: Confirm subscription
    S->>A: Request latest auction state
    A-->>S: Return current price and bid history
```

In the recorded two-window demo, the seller saw bids of 2,500 and 3,000 HUF. A bid of 3,500 HUF was accepted while Notification was stopped. After it restarted, the seller window reconnected and showed 3,500 HUF and all three bids.
