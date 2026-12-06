---
name: TAOFUYUAN
neptun: GF9EDC
---

# SecondRound

SecondRound is a second-hand auction website for Programming 5. Sellers list
items and set an end time. Buyers bid in HUF, and anyone watching the auction
can see the price change without refreshing the page.

## How it works

```mermaid
flowchart TD
    B["Browser"]
    U["User service"]
    I["Item service"]
    A["Auction service"]
    N["Notification service"]

    B -->|"HTTP · sign in"| U
    B -->|"HTTP · list items"| I
    B -->|"HTTP · read auctions and bid"| A
    B <-->|"WebSocket · subscribe and get updates"| N
    A -->|"HTTP · freeze the item"| I
    A -->|"HTTP · send the bid event"| N
```

## Quick start

Install JDK 21, Python 3 and the PostgreSQL server tools. Use a terminal on
macOS or Linux. On Windows, use a WSL terminal. If the PostgreSQL tools are
outside your `PATH`, set `PG_BIN` to their `bin` directory. See
[Running and testing](project/docs/06-running-and-testing.md) for database
setup and troubleshooting.

From the repository root, run:

```sh
cd project
python3 scripts/dev.py db-init
python3 scripts/dev.py build
python3 scripts/dev.py start
```

Open the browser application at [localhost:8080](http://localhost:8080/).
From `project/`, run `python3 scripts/dev.py stop` to stop the app.

On macOS, you can also open `project/` in Finder and double-click
[Start.command](project/Start.command) or [Stop.command](project/Stop.command).
If the launcher builds PostgreSQL from source, install the Apple Command Line Tools first.

## Local URLs

| URL | What it is |
| --- | --- |
| [localhost:8080](http://localhost:8080/) | Browser application |
| [localhost:8081/api/health](http://localhost:8081/api/health) | User service health check |
| [localhost:8082/api/health](http://localhost:8082/api/health) | Item service health check |
| [localhost:8083/api/health](http://localhost:8083/api/health) | Auction service health check |
| [localhost:8084/api/health](http://localhost:8084/api/health) | Notification service health check |

## Try live bidding

1. Create a seller account, publish an auction and leave its page open.
2. In a private window, create a buyer account. Open the same auction and place a bid.
3. Check the seller's window. The price and bid history update without a page refresh.

## Documentation

| # | Document | What you will find |
| --- | --- | --- |
| 01 | [Overview](project/docs/01-overview.md) | What buyers and sellers can do and how the project meets the course requirements. |
| 02 | [Architecture](project/docs/02-architecture.md) | How the services connect, run locally and check login tokens. |
| 03 | [Communication](project/docs/03-communication.md) | What happens on login, publication and bidding, including outages and reconnects. |
| 04 | [Data model](project/docs/04-data-model.md) | Which service owns each database and how the records are linked. |
| 05 | [API reference](project/docs/05-api-reference.md) | HTTP endpoints, authentication and WebSocket messages. |
| 06 | [Running and testing](project/docs/06-running-and-testing.md) | Terminal setup, troubleshooting and how to run the tests. |
| 07 | [Design decisions](project/docs/07-design-decisions.md) | Why the main design choices were made, their trade-offs and what the tests check. |
