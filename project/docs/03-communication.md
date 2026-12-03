# 03 Communication

| Communication | Example in SecondRound |
| --- | --- |
| HTTP request and response | The browser sends a bid and waits for Auction to check it. Auction calls Item over HTTP to freeze a listing before making the auction active. |
| Background event delivery | Auction saves an event in its outbox with the bid. A background job sends it to Notification over HTTP after the bid commits. |
| WebSocket push | Notification tells the browsers watching that auction that it changed. Each browser reads the latest price and bids from Auction. |

## Log in

The browser sends an email and password to User with `POST /api/auth/login`. User checks the password and returns a JWT. The browser sends that token with protected requests, such as publishing a listing or placing a bid. The receiving service checks the token locally.

```mermaid
sequenceDiagram
    participant B as Browser
    participant U as User service
    participant D as User database
    B->>U: POST /api/auth/login
    U->>D: Look up the account by email
    D-->>U: Account and password hash, if found
    U->>U: Check the password
    alt Credentials accepted
        U-->>B: 200 with a JWT
        B->>B: Save token in this tab
    else Credentials rejected
        U-->>B: 401 Unauthorized
    end
```

See the [API reference](05-api-reference.md) for the exact paths, headers and message payloads.

## Publish an auction

The browser first posts the listing to Item. Then it sends the returned item ID to Auction.

```mermaid
sequenceDiagram
    participant B as Seller browser
    participant A as Auction
    participant I as Item
    B->>A: POST /api/auctions
    A->>A: Save PREPARING auction
    A->>I: POST /internal/items/{id}/freeze
    I-->>A: Confirm freeze and return item details
    A->>A: Save item details and activate auction
    A-->>B: 202 with auction details
```

If the freeze call times out, the auction stays `PREPARING`. Item may already have frozen the listing, so Auction retries with the same auction ID. See [the auction states](#auction-lifecycle).

## Place a bid and update the page

The watching browser subscribes before the bid in this example. Auction locks the auction row before checking the bid. It saves the bid, updates the price and writes the outbox event in one database transaction.

```mermaid
sequenceDiagram
    participant B as Buyer browser
    participant A as Auction
    participant N as Notification
    participant V as Watching browser
    V->>N: Subscribe to the auction
    N-->>V: Confirm subscription
    V->>A: GET current auction details
    A-->>V: Return current price and bids
    B->>A: POST /api/auctions/{id}/bids
    A->>A: Commit bid, price and outbox event
    A-->>B: 201 with the accepted bid
    Note over A,N: A background job sends the committed event
    A->>N: POST /internal/events
    N-->>V: Send WebSocket update
    V->>A: GET latest auction details
    A-->>V: Return current price and bids
```

## Auction lifecycle

```mermaid
stateDiagram-v2
    [*] --> PREPARING: Save request and reserve item
    PREPARING --> PREPARING: Retry with the same auction ID
    PREPARING --> FAILED: Item rejects freeze
    PREPARING --> ACTIVE: Store frozen listing details
    ACTIVE --> ENDED: Server deadline reached
    ENDED --> [*]
    FAILED --> [*]
```

Auction saves the request as `PREPARING` before it calls Item. If the call times out, a background job tries again every three seconds with the same auction ID. Item can confirm an earlier freeze for that ID. Once Item confirms, Auction copies the listing details into its own database and can serve them while Item is offline.

One item can have one non-failed auction. If the deadline passes while setup is pending, the recovered auction ends unsold.

## What happens when something goes wrong?

| What happened | How the app handles it |
| --- | --- |
| The browser timed out while posting a bid. | It can retry with the same key and amount. If Auction already saved that bid, it returns the saved result. |
| Notification was offline when a bid was saved. | The bid still succeeds. The outbox job keeps the event pending and tries again later. If Auction loses the response after Notification received the event, a retry can send the event again. |
| A viewer lost the WebSocket connection. | The browser subscribes again and reads the latest auction details over HTTP. It ignores old or repeated events and also checks over HTTP every ten seconds. |

### Item is unavailable during publication

```mermaid
sequenceDiagram
    participant B as Seller browser
    participant A as Auction
    participant I as Item
    B->>A: Create auction for an existing listing
    A->>A: Save auction as PREPARING
    A->>I: Freeze listing with auction ID
    Note over A,I: Item is unavailable or the request times out
    A-->>B: 202 with PREPARING status
    A->>I: Background job retries with the same auction ID
    I-->>A: Confirm the freeze
    A->>A: Store frozen details and open auction
```

If Item reports that the listing is missing, owned by someone else, or frozen for a different auction, Auction marks the record `FAILED`. If the end time has passed by the time the freeze is confirmed, it ends unsold.

### Notification is offline during bidding

```mermaid
sequenceDiagram
    participant B as Buyer browser
    participant A as Auction
    participant O as Auction database
    participant N as Notification
    B->>A: Submit a valid bid
    A->>O: Commit bid, price and pending event in one transaction
    A-->>B: 201 with the accepted bid
    A->>N: Background job tries to send the event
    Note over A,N: Notification is offline
    A->>O: Keep the event pending and schedule a retry
    Note over N: Notification restarts
    A->>N: Retry the event
    N-->>A: 204 No Content
    A->>O: Mark delivered
```

### A viewer reconnects

```mermaid
sequenceDiagram
    participant V as Watching browser
    participant N as Notification
    participant A as Auction
    Note over V,N: Connection drops and a bid may be missed
    V->>N: Open new WebSocket and subscribe
    N-->>V: Confirm subscription
    V->>A: GET latest auction details
    A-->>V: Current price, bids and version
    V->>V: Apply latest state
```

See the [reconnect and delivery tests](06-running-and-testing.md#repeat-the-demo).
