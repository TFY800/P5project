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

## Quick start on macOS

1. Install JDK 21 and Python 3.
2. Open `project/` in Finder and double-click [Start.command](project/Start.command).
3. Open [localhost:8080](http://localhost:8080).

The script starts PostgreSQL, the four services and the website. The first run
can take a few minutes. If PostgreSQL needs to be built from source, install
the Apple Command Line Tools first. Double-click [Stop.command](project/Stop.command)
to stop the website and services.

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
