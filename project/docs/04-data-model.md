# 04 Data model

User, Item and Auction each own a PostgreSQL database. The local setup runs all three on the same PostgreSQL instance, with a separate database and login for each service. Notification keeps WebSocket subscriptions in memory.

| Service | Database | Table | What it stores |
| --- | --- | --- | --- |
| User | `p5_user` | `users` | Account ID, unique email, display name and BCrypt password hash. |
| Item | `p5_item` | `items` | Listing details, seller ID, the auction ID that froze the listing and the optional creation key. |
| Auction | `p5_auction` | `auctions` | Item and seller IDs, a copy of the frozen listing, prices, end time, status and current leading bidder. |
| Auction | `p5_auction` | `bids` | Auction and bidder IDs, amount, time, bid version and idempotency key. |
| Auction | `p5_auction` | `outbox` | Event ID, JSON payload, delivery status and when to retry. |

## How the records are linked

- `bids.auction_id` is a foreign key within the Auction database. User and item IDs stored across services are UUID references. The databases have no foreign keys between them.
- Auction copies the frozen item name, description and image URL. It can show the auction details from its own database later.
- Item and Auction use a unique seller and creation key to identify retried creates. A bid is unique for its auction, bidder and idempotency key. The auction and bid version must also be unique.
- When Auction accepts a bid, it updates the auction row, inserts the bid and writes an outbox event in one transaction. See the [bid sequence](03-communication.md#place-a-bid-and-update-the-page).

The dashed arrows below show stored UUID references across databases. The solid arrow is the foreign key inside the Auction database.

```mermaid
flowchart TD
    U["p5_user · users"]
    I["p5_item · items"]
    subgraph A["p5_auction"]
        AU["auctions"]
        BI["bids"]
        O["outbox"]
    end
    AU -. "seller and leading bidder IDs" .-> U
    BI -. "bidder ID" .-> U
    AU -. "item ID" .-> I
    BI -->|"auction_id foreign key"| AU
    O -. "auction ID inside JSON payload" .-> AU
```

## SQL migrations

- [User tables](../user-service/src/main/resources/db/migration/V1__users.sql)
- [Item tables](../item-service/src/main/resources/db/migration/V1__items.sql) and [item creation keys](../item-service/src/main/resources/db/migration/V2__item_creation_idempotency.sql)
- [Auctions, bids and outbox](../auction-service/src/main/resources/db/migration/V1__auctions.sql)
