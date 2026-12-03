# 02 Architecture

The auction page reads the current price and bid history from Auction over HTTP. It also opens a WebSocket connection to Notification to hear when they change.

## Component view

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

## Local deployment

The browser opens the static client on port 8080. The Python server serves the front-end files. The JavaScript in the browser calls the Spring Boot services directly on ports 8081–8084. Each backend is a separate Java process. A single PostgreSQL instance on port 55432 hosts three databases with separate roles.

```mermaid
flowchart TB
    B["Browser on the local machine"]
    subgraph Local["Process layout on the same machine"]
        W["Python static server · 8080"]
        J["Four Spring Boot processes · 8081–8084"]
        P["PostgreSQL process · 55432"]
        F["Static files in project/client"]
        D["Database files in .local/postgres"]
        W --> F
        J -->|"Three services connect by JDBC"| P
        P --> D
    end
    B -->|"Load the page"| W
    B -->|"HTTP and WebSocket"| J
```

See the [startup steps](06-running-and-testing.md) and [database relationships](04-data-model.md#how-the-records-are-linked).

## Authentication and internal calls

User issues a JWT valid for one hour. The browser keeps it in the current tab and sends it with protected HTTP requests. Item and Auction verify the token locally. Auction sends a separate internal key when it calls Item to freeze a listing or Notification to deliver an event.

```mermaid
flowchart TD
    R["Protected HTTP request"] --> V{"Valid bearer token?"}
    V -->|"Missing, expired or invalid"| U["401 Unauthorized"]
    V -->|"Valid"| I["Read user ID from token subject"]
    I --> A{"Action allowed for this user?"}
    A -->|"No"| F["403 Forbidden"]
    A -->|"Yes"| H["Handle the request"]
```

See the [login sequence](03-communication.md#log-in) for how the browser gets the token.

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
