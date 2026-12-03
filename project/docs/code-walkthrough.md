# 中文代码导读

## 1. 注册和登录

- [AuthController.java](../user-service/src/main/java/com/p5auction/user/controller/AuthController.java) 接收注册和登录的请求。`@RequestBody` 读取 JSON，`@Valid` 检查 [AuthDtos.java](../user-service/src/main/java/com/p5auction/user/dto/AuthDtos.java) 里写的约束，比如邮箱格式或密码长度。
- [AuthService.java](../user-service/src/main/java/com/p5auction/user/service/AuthService.java) 注册时用 BCrypt 算出密码哈希，再通过 `UserRepository` 保存账号。登录时先按邮箱查账号，再用 `passwords.matches(...)` 检查输入的密码。登录成功就把 JWT 返回给浏览器。
- 请求 `GET /api/users/me` 时，前端把 JWT 放在 `Authorization` 请求头里。Spring Security 验证它，Controller 用 `jwt.getSubject()` 取到用户 ID。Service 用 ID 查数据库，返回 `UserView`，里面只有 ID、邮箱和显示名称。

## 2. 发布商品和创建拍卖

1. [ItemController.java](../item-service/src/main/java/com/p5auction/item/controller/ItemController.java) 收到发布商品的请求，从 JWT 取出卖家 ID。[ItemService.java](../item-service/src/main/java/com/p5auction/item/service/ItemService.java) 检查并保存商品。
2. 前端拿到商品 ID 后请求创建拍卖。[AuctionService.java](../auction-service/src/main/java/com/p5auction/auction/service/AuctionService.java) 先保存一条待确认的拍卖，再通过 HTTP 请求 Item 冻结商品。
3. Item 确认后，Auction 保存商品详情并启动拍卖。请求超时时，Auction 用同一个拍卖 ID 再试，Item 可以确认上一次已经做过的冻结。

## 3. 提交出价

[AuctionController.java](../auction-service/src/main/java/com/p5auction/auction/controller/AuctionController.java) 从 URL 取拍卖 ID，从 JWT 取买家 ID，从请求体取金额，再把这三个值和 `Idempotency-Key` 一起传给 [AuctionTransactions.bid()](../auction-service/src/main/java/com/p5auction/auction/service/AuctionTransactions.java#L50)。

1. Auction 先锁住这场拍卖的数据库行。同一场拍卖有两个人同时出价时，后拿到锁的人会看到前一笔提交后的价格。
2. 如果同一个买家用同一个键重试相同金额，就返回之前的出价。新出价要检查结束时间、买家是否为卖家，以及金额够不够。
3. 检查通过后，在同一笔数据库事务里保存出价、更新价格，并把待发送的事件加到 outbox 表。

## 4. 另一个浏览器怎样收到更新

1. [OutboxDispatcher.java](../auction-service/src/main/java/com/p5auction/auction/service/OutboxDispatcher.java) 读取待发送的事件，通过 HTTP 发给 Notification。发送失败可以稍后再试，数据库里已提交的出价仍然有效。
2. [SubscriptionHub.java](../notification-service/src/main/java/com/p5auction/notification/service/SubscriptionHub.java) 根据拍卖 ID 找到正在看这场拍卖的连接，通过 WebSocket 告诉这些浏览器有更新。
3. [client/live.js](../client/live.js) 收到消息后，用 HTTP 重新读取价格和出价记录。网络断开再连上时，浏览器会重新订阅，也会再读一次拍卖详情。

[服务架构图](architecture.md) · [HTTP 和 WebSocket 消息](communication.md)
