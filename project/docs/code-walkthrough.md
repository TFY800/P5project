# Code walkthrough

## 1. Register and log in

- [AuthController.java](../user-service/src/main/java/com/p5auction/user/controller/AuthController.java) receives the requests. `@RequestBody` reads the JSON, and `@Valid` checks the rules in [AuthDtos.java](../user-service/src/main/java/com/p5auction/user/dto/AuthDtos.java), such as the email format and password length.
- [AuthService.java](../user-service/src/main/java/com/p5auction/user/service/AuthService.java) hashes the password with BCrypt and saves the account through `UserRepository`. To log in, it looks up the account by email and checks the password with `passwords.matches(...)`. A successful login returns a JWT to the browser.
- For `GET /api/users/me`, the browser sends the JWT in the `Authorization` header. Spring Security checks the token, and the controller reads the user ID with `jwt.getSubject()`. The service looks up that ID and returns a `UserView` with the ID, email and display name.

## 2. List an item and start an auction

1. [ItemController.java](../item-service/src/main/java/com/p5auction/item/controller/ItemController.java) takes the seller ID from the JWT. [ItemService.java](../item-service/src/main/java/com/p5auction/item/service/ItemService.java) checks and saves the listing.
2. The browser sends the item ID to Auction. [AuctionService.java](../auction-service/src/main/java/com/p5auction/auction/service/AuctionService.java) saves a pending auction, then asks Item over HTTP to freeze the listing.
3. When Item confirms, Auction saves a copy of the listing details and makes the auction active. If the HTTP call times out, Auction retries with the same auction ID. Item can confirm the freeze if it already processed it.

## 3. Place a bid

[AuctionController.java](../auction-service/src/main/java/com/p5auction/auction/controller/AuctionController.java) gets the auction ID from the URL, the buyer ID from the JWT and the amount from the request body. It passes those values and the `Idempotency-Key` to [AuctionTransactions.bid()](../auction-service/src/main/java/com/p5auction/auction/service/AuctionTransactions.java#L50).

1. Auction locks the database row for that auction. If two people bid at the same time, the second request checks the price after the first one finishes.
2. If the same buyer retries with the same key and amount, Auction returns the saved bid. For a new bid, Auction checks the deadline, whether the buyer is the seller, and whether the amount is high enough.
3. In one transaction, Auction saves the bid, updates the price and adds an event to the outbox table.

## 4. Update the other browser

1. [OutboxDispatcher.java](../auction-service/src/main/java/com/p5auction/auction/service/OutboxDispatcher.java) sends pending events to Notification over HTTP. If a send fails, Auction can retry later. The bid is already saved.
2. [SubscriptionHub.java](../notification-service/src/main/java/com/p5auction/notification/service/SubscriptionHub.java) reads the auction ID and sends a WebSocket message to the browsers watching that auction.
3. [client/live.js](../client/live.js) uses HTTP to fetch the latest price and bid history after receiving the message. If the connection drops, the browser subscribes again and fetches the latest auction details once it reconnects.

[Architecture diagram](architecture.md) · [HTTP and WebSocket messages](communication.md)
