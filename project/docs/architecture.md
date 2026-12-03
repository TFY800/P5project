# Architecture

The auction page reads the current price and bid history from Auction over HTTP. It also opens a WebSocket connection to Notification to hear when they change.

| Service | Owns | Storage |
| --- | --- | --- |
| User | Accounts and password hashes | `p5_user`, role `p5_user` |
| Item | Listings and which auction froze them | `p5_item`, role `p5_item` |
| Auction | Auctions, bids, winners and events waiting to be sent | `p5_auction`, role `p5_auction` |
| Notification | Open WebSocket connections and their subscriptions | In memory, no database |

```mermaid
flowchart TD
    C["Browser · localhost:8080"]
    U["User · 8081"]
    I["Item · 8082"]
    A["Auction · 8083"]
    N["Notification · 8084"]
    UD[(p5_user)]
    ID[(p5_item)]
    AD[(p5_auction)]
    C -->|"HTTP · register and log in"| U
    C -->|"HTTP · manage listings"| I
    C -->|"HTTP · read auctions and bid"| A
    C <-->|"WebSocket · subscribe and get updates"| N
    A -->|"HTTP · freeze listing"| I
    A -->|"HTTP · send auction event"| N
    U --> UD
    I --> ID
    A --> AD
```

The three databases run on the same local PostgreSQL instance and use separate accounts. User issues a JWT at login. Item and Auction check the token and read the user ID from it. Auction uses a separate internal credential when it asks Item to freeze a listing.

## Creation workflow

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

## Handling bids

Auction locks the auction row before checking the deadline and minimum bid. This means that two bids on the same auction check the price one at a time. Auction saves the bid, updates the price and adds an event to the outbox in one transaction. If the same buyer retries with the same key and amount, Auction returns the saved bid.

## Sending updates

A background job sends unsent events from the outbox to Notification. Notification pushes each event to the browsers watching that auction. The browsers then fetch the current price and bid history over HTTP. They also fetch it after reconnecting to catch up on any missed bids. See the [message formats](communication.md) and [design notes](decisions.md).
