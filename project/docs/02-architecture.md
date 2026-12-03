# 02 Architecture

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

The local setup starts four separate Spring Boot processes and serves the browser client on port 8080. The three databases run on the same PostgreSQL instance and use separate accounts. See the [data model](04-data-model.md). User issues a JWT at login. Item and Auction check the token and read the user ID from it. Auction uses a separate internal credential when it asks Item to freeze a listing.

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

A background job sends unsent events from the outbox to Notification. Notification pushes each event to the browsers watching that auction. The browsers then fetch the current price and bid history over HTTP. They also fetch it after reconnecting to catch up on any missed bids. See the [request flows](03-communication.md) and [design notes](07-design-decisions.md).

## Code layout

Each service has its own Maven project under `project/`. Java packages start with `com.p5auction.<service>`.

| Package | What goes in it |
| --- | --- |
| `controller` and `dto` | HTTP handlers and the records sent to or received from the browser. The controller passes the user ID from the verified JWT. |
| `service` | Rules for things like editing an item, accepting a bid and closing an auction. |
| `repository` and `entity` | The service's own database queries and stored records. |
| `config` and `exception` | Authentication, connection settings and error responses. |

Use a UUID for IDs, an `Instant` for deadlines and a `long` for whole HUF. Add schema changes as new Flyway migrations. Keep database passwords and signing keys in the local environment.

On the client, `app.js` handles the pages and forms and `live.js` keeps the auction details in sync. Put user-provided text into the DOM with `textContent`.

## Code walkthrough

### 1. Register and log in

- [AuthController.java](../user-service/src/main/java/com/p5auction/user/controller/AuthController.java) receives the requests. `@RequestBody` reads the JSON, and `@Valid` checks the rules in [AuthDtos.java](../user-service/src/main/java/com/p5auction/user/dto/AuthDtos.java), such as the email format and password length.
- [AuthService.java](../user-service/src/main/java/com/p5auction/user/service/AuthService.java) hashes the password with BCrypt and saves the account through `UserRepository`. To log in, it looks up the account by email and checks the password with `passwords.matches(...)`. A successful login returns a JWT to the browser.
- For `GET /api/users/me`, the browser sends the JWT in the `Authorization` header. Spring Security checks the token, and the controller reads the user ID with `jwt.getSubject()`. The service looks up that ID and returns a `UserView` with the ID, email and display name.

### 2. List an item and start an auction

1. [ItemController.java](../item-service/src/main/java/com/p5auction/item/controller/ItemController.java) takes the seller ID from the JWT. [ItemService.java](../item-service/src/main/java/com/p5auction/item/service/ItemService.java) checks and saves the listing.
2. The browser sends the item ID to Auction. [AuctionService.java](../auction-service/src/main/java/com/p5auction/auction/service/AuctionService.java) saves a pending auction, then asks Item over HTTP to freeze the listing.
3. When Item confirms, Auction saves a copy of the listing details and makes the auction active. If the HTTP call times out, Auction retries with the same auction ID. Item can confirm the freeze if it already processed it.

### 3. Place a bid

[AuctionController.java](../auction-service/src/main/java/com/p5auction/auction/controller/AuctionController.java) gets the auction ID from the URL, the buyer ID from the JWT and the amount from the request body. It passes those values and the `Idempotency-Key` to [AuctionTransactions.bid()](../auction-service/src/main/java/com/p5auction/auction/service/AuctionTransactions.java#L50).

1. Auction locks the database row for that auction. If two people bid at the same time, the second request checks the price after the first one finishes.
2. If the same buyer retries with the same key and amount, Auction returns the saved bid. For a new bid, Auction checks the deadline, whether the buyer is the seller, and whether the amount is high enough.
3. In one transaction, Auction saves the bid, updates the price and adds an event to the outbox table.

### 4. Update the other browser

1. [OutboxDispatcher.java](../auction-service/src/main/java/com/p5auction/auction/service/OutboxDispatcher.java) sends pending events to Notification over HTTP. If a send fails, Auction can retry later. The bid is already saved.
2. [SubscriptionHub.java](../notification-service/src/main/java/com/p5auction/notification/service/SubscriptionHub.java) reads the auction ID and sends a WebSocket message to the browsers watching that auction.
3. [client/live.js](../client/live.js) uses HTTP to fetch the latest price and bid history after receiving the message. If the connection drops, the browser subscribes again and fetches the latest auction details once it reconnects.
