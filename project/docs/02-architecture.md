# 02 Architecture

SecondRound runs as a browser client and four Spring Boot services. The client calls the services directly over HTTP and uses a WebSocket connection to Notification.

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

## Responsibilities by layer

| Layer | Responsibility |
| --- | --- |
| Browser | Shows the auction pages and sends requests to the services. |
| HTTP and WebSocket entry points | Accept requests and messages and pass them to the service that handles them. |
| Service logic | Applies the rules for accounts, listings, bids and notifications. |
| Persistence | Stores and reads each service's own records in PostgreSQL. |

See [Communication](03-communication.md) for user flows and [Design decisions](07-design-decisions.md) for retries and concurrent bids.
