# Communication

| Communication | Example in SecondRound |
| --- | --- |
| HTTP request and response | The browser sends a bid and waits for Auction to check it. Auction calls Item over HTTP to freeze a listing before making the auction active. |
| Background event delivery | Auction saves an event in its outbox with the bid. A background job sends it to Notification over HTTP after the bid commits. |
| WebSocket push | Notification tells the browsers watching that auction that it changed. Each browser reads the latest price and bids from Auction. |

HTTP bodies and WebSocket messages use JSON. IDs are UUIDs, timestamps use UTC ISO 8601, and bids are whole HUF from 1 to 10¹². Requests that require login send `Authorization: Bearer <token>`.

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

If the freeze call times out, the auction stays `PREPARING`. Item may already have frozen the listing, so Auction retries with the same auction ID. See [the auction states](architecture.md#creation-workflow).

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

## What happens when something goes wrong?

| What happened | How the app handles it |
| --- | --- |
| The browser timed out while posting a bid. | It can retry with the same key and amount. If Auction already saved that bid, it returns the saved result. |
| Notification was offline when a bid was saved. | The bid still succeeds. The outbox job keeps the event pending and tries again later. If Auction loses the response after Notification received the event, a retry can send the event again. |
| A viewer lost the WebSocket connection. | The browser subscribes again and reads the latest auction details over HTTP. It ignores old or repeated events and also checks over HTTP every ten seconds. |

See the [reconnect and delivery tests](verification.md).

## HTTP API

| Service | Method / path | Access and behavior |
| --- | --- | --- |
| All | `GET /api/health` | Public. Returns `{service,status}` when the process responds. |
| User 8081 | `POST /api/auth/register` | `{email,password,displayName}` → 201 user DTO |
| User | `POST /api/auth/login` | `{email,password}` → accessToken, tokenType, expiresIn=3600, user |
| User | `GET /api/users/me` | Login → id, email, displayName |
| Item 8082 | `POST /api/items` | Login and optional Idempotency-Key. `{name,description,imageUrl}` → 201 item |
| Item | `GET /api/items?page=0&size=20` | Public, bounded page (max 50) |
| Item | `GET /api/items/{id}` | Public details |
| Item | `GET /api/items/mine` | Login, paginated owned items |
| Item | `PUT /api/items/{id}` | Seller only. A frozen item returns 409. |
| Auction 8083 | `POST /api/auctions` | Login + Idempotency-Key; `{itemId,startingPrice,minimumIncrement,endsAt}` → 202 state DTO |
| Auction | `GET /api/auctions?q=chair&page=0&size=20` | Public searchable ACTIVE/ENDED list (max 50) |
| Auction | `GET /api/auctions/{id}` | Public `{auction,bids,bidCount}` consistent snapshot, latest 50 bids |
| Auction | `GET /api/auctions/{id}/bids?page=0&size=50` | Public history, max 100 per page, newest version first |
| Auction | `POST /api/auctions/{id}/bids` | Login + Idempotency-Key; `{amount}` → 201 accepted/original bid DTO |
| Auction | `GET /api/auctions/mine` | Login, paginated selling states including PREPARING/FAILED |
| Auction | `GET /api/auctions/participated` | Login, paginated auctions with this user's accepted bids |
| Auction | `GET /api/auctions/won` | Login, paginated ENDED auctions won by this user |
| Item | `POST /internal/items/{id}/freeze` | Internal key only, `{auctionId,sellerId}` → confirmed item snapshot |
| Notification 8084 | `POST /internal/events` | Internal key only, confirmed event → 204 |

An `Idempotency-Key` contains 8–100 ASCII letters, digits, hyphens or underscores. A UUID works. Auction and item creation keys are scoped to the seller. Bid keys are scoped to the auction and buyer. The browser keeps the same key when it retries the same action after a network error. Reusing the key with different values returns 409. If two item creation requests with the same key race, one can receive 409 and retry to get the saved item.

Auction state includes id, itemId, sellerId, name, description, imageUrl, startingPrice, minimumIncrement, currentPrice, nextMinimum, leadingBidder, status, failure, endsAt, version and serverTime. Without any bid, currentPrice displays the starting price and nextMinimum is still the starting price. PREPARING has no item snapshot yet; FAILED carries a safe explanation. ENDED plus null leadingBidder means unsold.

Page responses contain `content`, `totalElements`, `page`, `size`. Bid DTOs contain id, bidderId, amount, createdAt and version. No password/hash is serialized.

Errors use `application/problem+json` (type/status/detail plus standard Spring fields). 400 malformed/invalid data, 401 login/token, 403 ownership, 404 missing resource, 409 auction/idempotency/business conflict. Unknown internal failures return a generic 500. SQL, stack traces and configuration secrets are never sent to clients.

Internal requests send `X-Internal-Key`. Auction waits up to 2 seconds to connect and 3 seconds to read the response.

## WebSocket protocol

Connect to `ws://localhost:8084/ws` with browser origin `http://localhost:8080`. Viewing auctions is public, so subscriptions do not require a token. The server permits at most 32 auction subscriptions per connection and bounds message size and output buffering.

The browser subscribes with this message.

```json
{"action":"subscribe","auctionId":"a-valid-auction-uuid"}
```

Notification confirms the subscription.

```json
{"type":"subscribed","auctionId":"a-valid-auction-uuid"}
```

Unsubscribe uses `action: "unsubscribe"`. Invalid messages close the connection. Server WebSocket ping frames run every 20 seconds; missing pongs for 60 seconds remove the connection. Browsers answer protocol pings automatically.

Example of a price update

```json
{
  "eventId":"d5e60cba-7013-4e17-a873-5bdac41f3336",
  "auctionId":"dc4c5875-2b64-44e3-af0c-608a0e23dbb3",
  "version":2,
  "type":"price_updated",
  "price":1200,
  "status":"ACTIVE",
  "winnerId":null
}
```

`auction_ended` has status ENDED and an optional winnerId. UUID event IDs remain stable through retries. Version increases for every accepted bid and once for finalization. Events are sent only to that auction's subscribers. Client messages cannot create price/end events.
