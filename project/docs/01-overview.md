# 01 Overview

SecondRound is for people who want to sell used items through a timed auction. A seller creates an account, adds a name, description and image URL, then chooses a starting price, a minimum raise and an end time. An item can be edited before it is attached to an auction.

Visitors can search auctions and watch bids without an account. A buyer signs in to bid and can see the auctions they bid on or won. The seller can check their listings and results under **My auctions**.

The first bid must reach the starting price. Each later bid must reach the current price plus the minimum raise. Prices are whole HUF, and sellers cannot bid on their own auctions. An auction that closes with zero bids is marked unsold.

## Course requirements

| Requirement | Where it is shown |
| --- | --- |
| At least four services | User handles accounts, Item handles listings, Auction handles bids, and Notification sends updates. Each service runs on its own port. |
| One client | The browser client lists auctions and lets people publish items and place bids. |
| Real-time communication | Notification pushes a WebSocket message when the auction changes. The page then reads the latest price and history. |
| Markdown descriptions and Mermaid diagrams | The [documentation index](../../README.md#documentation) lists every chapter. See the [service diagram](02-architecture.md) and [request flows](03-communication.md). |

## What is outside the project

The auction ends with a winner or an unsold item. Payment, shipping and chat are outside the project. Listings use an image URL, and a seller who wants to auction the same item again must create a new listing. The app is set up to run locally for the course.

See the [service diagram](02-architecture.md), [demo steps](../README.md#try-live-bidding) and [test results](06-running-and-testing.md#recorded-results).
