# 07 Design decisions

## Choices and trade-offs

| Question | What SecondRound does | Alternative | Reason and trade-off |
| --- | --- | --- | --- |
| Who owns the listing and the bids? | Item owns the listing. Auction owns the price, bids and deadline. | Keep listings and auctions in one service. | Each service owns a different part of the work. Publishing takes an extra HTTP call. Auction keeps a copy of the frozen listing so its detail page can still load when Item is offline. |
| Where does each service store its data? | User, Item and Auction have separate databases and roles on one local PostgreSQL instance. | Share one database schema. | Separate databases give each service control over its tables and migrations. Cross-service actions need HTTP calls and retry rules. |
| How does the browser reach the backend? | It calls each service on its local port. | Put an API gateway in front of the services. | This keeps the local setup small and makes the service calls visible in the demo. The browser needs the service URLs and each service needs the right CORS settings. |
| How is the buyer identified? | The receiving service verifies the JWT locally. | Ask User on each protected request. | The bid can be checked while User is offline. Services share a signing secret, and the token is valid for one hour. |
| When can a listing be published? | Auction asks Item to freeze the listing over HTTP. It saves a pending auction first and retries with the same auction ID. | Ask Item through an event and wait for a later confirmation. | Auction can usually show the result in the create response. A slow or unreachable Item service leaves the auction pending until the next successful retry. |
| How do simultaneous bids get checked? | Each bid locks the auction row, then checks the price and server time. | Use an optimistic version check and retry after a conflict. | Each request sees the latest committed price when it gets the lock. Bids on one busy auction can wait behind each other. |
| How does a saved bid reach Notification? | Auction saves an outbox event with the bid. A background job sends it over HTTP. | Call Notification directly from the bid handler. | A Notification outage does not block the bid. Updates can arrive later, and a retry can deliver an event twice. |
| How does the page stay current? | A WebSocket message triggers an HTTP read. The browser also checks every ten seconds and reads again after reconnecting. | Poll for every update. | Push usually shows a change sooner than polling alone. The extra HTTP read keeps the page tied to Auction's current state and adds a request after a push. |

## When two buyers bid at the same time

Suppose the first bid must be at least 1,000 HUF and the minimum raise is 100 HUF. Two buyers submit 1,000 HUF with different keys. The request that gets the row lock first can commit the bid. The other then sees a minimum of 1,100 HUF and gets `409`.

```mermaid
sequenceDiagram
    participant A as Buyer A
    participant B as Buyer B
    participant S as Auction
    participant D as Auction database
    A->>S: Bid 1000 HUF
    S->>D: Lock auction row for A
    B->>S: Bid 1000 HUF
    S->>D: Request the same lock for B
    Note over S,D: B waits while A holds the row lock
    S->>D: Commit A's bid and release the lock
    S-->>A: 201 Accepted bid
    D-->>S: B gets the lock and reads the new price
    S-->>B: 409 Bid must reach 1100 HUF
```

The auction closing job uses the same lock. Auction checks the current time **after** it gets the lock. A request can arrive before the deadline and still get `409` if the deadline has already passed when it gets the lock.

The lock is declared with `@Lock(LockModeType.PESSIMISTIC_WRITE)` in [AuctionRepository.java](../auction-service/src/main/java/com/p5auction/auction/repository/AuctionRepository.java#L12). The rules are in [AuctionTransactions.bid()](../auction-service/src/main/java/com/p5auction/auction/service/AuctionTransactions.java#L50).

## What one database transaction covers

The bid, updated price and outbox event commit together in Auction's database. Once they are committed, a background job can send the event to Notification. If Notification handled the event but the confirmation was lost, Auction can send the same event again. The event keeps the same ID, and the browser ignores repeated IDs and old versions.

Publishing spans two databases. The pending auction is saved first, before Auction calls Item over HTTP. If that request times out after Item froze the listing, the retry uses the same auction ID. Item can confirm the freeze it already made. See the [failure sequences](03-communication.md#what-happens-when-something-goes-wrong).

## What the tests check

| Case | Expected result | Test |
| --- | --- | --- |
| Twelve bids race on one auction. | The accepted bid prices rise in version order, and the visible price reaches 2,100 HUF. | [Concurrent bids](../tests/integration.py#L242) |
| Eight identical requests reuse one bid key. | All receive the same bid ID, and Auction adds one bid. | [Concurrent retry](../tests/integration.py#L242) |
| A bid waits for the auction row until the deadline passes. | Auction returns 409 and the bid count stays at zero. | [Deadline after lock wait](../tests/integration.py#L318) |
| Item is stopped while the seller creates an auction for an existing listing. | Auction returns PREPARING. After Item restarts, the same auction becomes ACTIVE. | [Recover publication](../tests/integration.py#L201) |
| Notification is stopped during bidding. | The bid is accepted, the event stays pending, and delivery resumes after restart. | [Recover delivery](../tests/integration.py#L279) |

## Limits of this version

| Limit | Effect |
| --- | --- |
| The local services and databases run on one machine. | The services run as separate processes. Losing the local PostgreSQL instance affects User, Item and Auction together. |
| The browser holds its token in session storage. | Reloading the same tab can keep the session. A script running in that tab can read the token, so client-side script safety matters. |
| WebSocket subscriptions live in Notification's memory. | Restarting Notification clears the connections. The browser subscribes again and reads the current auction state over HTTP. |
| Delivery can repeat an event. | The listener uses an event ID and version to ignore repeats and older updates. |
| The sale ends with a winner or an unsold item. | The project stops at the auction result. Payment, shipping and chat are outside its scope. |
