# 04 Data Model

User, Item and Auction each own a PostgreSQL database. They run on the same local PostgreSQL instance with separate database accounts. Notification keeps its active WebSocket subscriptions in memory.

## Tables by service

| Service and database | Table | Primary key | What it stores |
| --- | --- | --- | --- |
| User · `p5_user` | `users` | `id` (UUID) | `email`, `display_name` and `password_hash`. The email is unique. |
| Item · `p5_item` | `items` | `id` (UUID) | `name`, `description` and `image_url`, plus `seller_id`. `frozen_by` records which auction froze the item. `creation_key` identifies a retry of the same listing request. |
| Auction · `p5_auction` | `auctions` | `id` (UUID) | `item_id`, `seller_id` and a copy of the frozen listing. The row also stores the starting price, minimum raise, current price, leading bidder, deadline, status and version. |
| Auction · `p5_auction` | `bids` | `id` (UUID) | `auction_id`, `bidder_id`, bid `amount`, `created_at`, `version` and `idempotency_key`. |
| Auction · `p5_auction` | `outbox` | `id` (UUID) | The event `payload` as JSON text, plus `created_at`, `next_attempt`, `delivered` and `attempts`. The primary key is the event ID. |

## How the records are linked

### IDs stored across services

Each arrow shows a UUID stored by one service that points to a record owned by another service. These references are handled by the application.

```mermaid
flowchart TD
    U["User database · users.id"]
    I["Item database · items.id"]
    A["Auction database · auctions.id"]
    B["Auction database · bids"]

    I -. "seller_id" .-> U
    A -. "seller_id and leading_bidder" .-> U
    B -. "bidder_id" .-> U
    A -. "item_id" .-> I
    I -. "frozen_by" .-> A
```

For example, `auctions.item_id` identifies the original item. Auction also saves the frozen item name, description and image URL in its own row, so it can display the auction details from its own database.

### Inside the Auction database

```mermaid
erDiagram
    AUCTIONS ||--o{ BIDS : "has"

    AUCTIONS {
        uuid id PK
        bigint current_price
        uuid leading_bidder
        string status
        bigint version
    }

    BIDS {
        uuid id PK
        uuid auction_id FK
        uuid bidder_id
        bigint amount
        bigint version
    }

    OUTBOX {
        uuid id PK
        text payload
        boolean delivered
        timestamp next_attempt
        int attempts
    }
```

`bids.auction_id` is a PostgreSQL foreign key to `auctions.id`. One auction can have zero or more bids. An outbox event carries its auction ID inside `payload`, so the diagram shows `outbox` as a separate table.

When Auction accepts a bid, it updates the auction row, inserts the bid and writes the outbox event in one transaction. See the [bid sequence](03-communication.md#place-a-bid-and-update-the-page).

## Rules enforced by the database

| Rule | Database constraint |
| --- | --- |
| One account per email | `users.email` is unique. |
| Identify a repeated creation request | `(seller_id, creation_key)` is unique in `items` and in `auctions`. The item creation key is optional. |
| Keep one non-failed auction per item | `auctions.item_id` is unique for rows whose status is different from `FAILED`. |
| Save one bid per retry key | `(auction_id, bidder_id, idempotency_key)` is unique in `bids`. |
| Keep bid versions unique within an auction | `(auction_id, version)` is unique in `bids`. |

## SQL migrations

- [User tables](../user-service/src/main/resources/db/migration/V1__users.sql)
- [Item tables](../item-service/src/main/resources/db/migration/V1__items.sql) and [item creation keys](../item-service/src/main/resources/db/migration/V2__item_creation_idempotency.sql)
- [Auctions, bids and outbox](../auction-service/src/main/resources/db/migration/V1__auctions.sql)
