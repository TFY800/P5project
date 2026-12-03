<!--@slide SecondRound-->
# SecondRound

A second-hand auction website

TAOFUYUAN · Programming 5

A seller lists an item and sets an end time. Buyers bid in HUF. I'll show how one bid updates the page in another browser.

---

<!--@slide Architecture-->
# One client, four services

| Service | What it does |
| --- | --- |
| User · 8081 | Registers users and gives them a JWT when they log in. |
| Item · 8082 | Saves the seller's item and freezes it when an auction starts. |
| Auction · 8083 | Accepts bids and decides who wins. |
| Notification · 8084 | Tells browsers when an auction changes. |

The browser runs on port 8080. The services run as separate Spring Boot apps. User, Item and Auction each use their own PostgreSQL database.

[Architecture diagram](../../project/docs/02-architecture.md)

---

<!--@slide Publishing-->
# Publish an item

1. The browser sends the item to Item and gets back an item ID.
2. It sends that ID to Auction. Auction saves a pending record and asks Item to freeze the listing.
3. When Item confirms, Auction saves a copy of the item details and opens the auction.

If the call times out, Auction retries with the same auction ID. Item can confirm the freeze it already did for that ID.

---

<!--@slide Controller-->
# Receive a bid

`POST /api/auctions/{id}/bids`

```java
AuctionService.key(key);
return tx.bid(id, UUID.fromString(jwt.getSubject()), key, request.amount());
```

- The URL gives the auction ID. The JSON body gives the amount.
- Spring Security checks the JWT. Its subject is the buyer's ID.
- The browser sends the same `Idempotency-Key` when it retries that bid.

[AuctionController.java](../../project/auction-service/src/main/java/com/p5auction/auction/controller/AuctionController.java#L21)

---

<!--@slide Transaction-->
# Save a bid

Inside `AuctionTransactions.bid()`:

1. Lock the auction row so bids on this auction check the price one at a time.
2. For a retry, return the saved bid if the buyer, key and amount match. For a new bid, check the deadline, buyer and minimum price.
3. Update the price, save the bid and add an outbox event in one database transaction.

```java
Bid bid = bids.save(new Bid(a, bidder, amount, key));
event(a, "price_updated");
```

[AuctionTransactions.java](../../project/auction-service/src/main/java/com/p5auction/auction/service/AuctionTransactions.java#L50)

---

<!--@slide Realtime-->
# Update the other browser

```mermaid
sequenceDiagram
    participant A as Auction
    participant N as Notification
    participant V as Watching browser
    Note over A: Bid and outbox event saved
    A->>N: Send event over HTTP
    N-->>V: Push update over WebSocket
    V->>A: GET latest auction details
    A-->>V: Return price and bids
```

The browser reads the current price again after reconnecting, in case it missed a bid.

---

<!--@slide Programming 5-->
# Programming 5 in this project

| Topic | Example |
| --- | --- |
| Microservices | Each of the four services can start as its own process. |
| HTTP | POST sends a bid. GET reads the current price and bids. |
| Retries and idempotency | Retrying with the same key can return the bid already saved. |
| Transactions and outbox | Auction saves the bid and event together, then sends the event later. |
| WebSocket and polling | Notification pushes updates. The browser also checks the auction every ten seconds. |

[Programming 5 course material](https://pte-mik.github.io/info/programming-5-en/)

---

<!--@slide Demo-->
# Demo

1. Open a published auction as the seller.
2. Open it in a private window as the buyer and place a bid.
3. Watch the price and bid history change in the seller's window.

[Try live bidding](../../project/README.md#try-live-bidding)
