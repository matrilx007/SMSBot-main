# Telegram Bot 卡密兑换功能文档

本文档描述了Telegram Bot中卡密兑换功能的使用方法和技术实现。

## 用户使用指南

### 1. 兑换卡密命令

**命令格式:** `/redeem 卡密`

**使用示例:**
```
/redeem A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9
```

### 2. 用户交互流程

#### 2.1 获取帮助
当用户只发送 `/redeem` 不带参数时，Bot会显示帮助信息：

```
💳 兑换卡密使用方法：

请使用以下格式兑换卡密：
/redeem 您的卡密

示例：
/redeem A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9

💡 卡密通常为32位字符组成
如需购买卡密，请联系管理员
```

#### 2.2 成功兑换
当卡密有效且兑换成功时：

```
🎉 兑换成功！

💰 获得额度：100
📊 原有额度：50
💳 当前额度：150

✨ 您现在可以发送手机号使用服务了！
```

#### 2.3 兑换错误处理

**格式错误：**
```
❌ 卡密格式不正确

卡密应为32位字母数字组合
请检查后重新输入
```

**卡密不存在：**
```
❌ 卡密不存在或无效

请检查卡密是否输入正确
如有疑问请联系管理员
```

**卡密已使用：**
```
❌ 此卡密已被使用

使用时间：2024-01-09 14:25:30
```

**卡密过期：**
```
❌ 此卡密已过期

过期时间：2024-01-08 23:59:59
```

### 3. 更新的Bot命令列表

#### 3.1 /start 命令
现在包含兑换功能介绍：

```
你好 张三！欢迎使用我们的Bot！

💰 当前额度：50

可用命令：
/start - 开始使用
/send - 发送测试请求
/quota - 查看额度信息
/redeem - 兑换卡密获得额度

💡 发送11位数字手机号将自动执行网络请求（消耗1额度）
🎯 使用 /redeem 卡密 来充值额度
```

#### 3.2 新增 /redeem 命令
- **功能**: 兑换卡密获得额度
- **格式**: `/redeem 32位卡密`
- **验证**: 自动验证卡密格式、有效性和使用状态

## 技术实现

### 1. 命令处理器注册

在 `bot_manager.py` 的 `_run_bot_thread` 函数中注册处理器：

```python
# 添加/redeem命令处理器
redeem_handler = CommandHandler(
    'redeem',
    lambda update, context: bot_manager.redeem_command(update, context, bot_data['id'])
)
application.add_handler(redeem_handler)
```

### 2. 核心实现逻辑

#### 2.1 输入验证
```python
# 解析命令参数
parts = command_text.split(maxsplit=1)
if len(parts) < 2:
    # 显示帮助信息
    return

card_code = parts[1].strip().upper()

# 验证卡密格式
if len(card_code) != 32 or not card_code.isalnum():
    # 显示格式错误
    return
```

#### 2.2 数据库操作
```python
with self.app.app_context():
    # 查找用户记录
    user_record = User.query.filter_by(telegram_id=user.id).first()

    # 查找卡密
    card = RedeemCard.query.filter_by(card_code=card_code).first()

    # 执行兑换
    success, message = card.redeem(user_record)

    if success:
        db.session.commit()
```

#### 2.3 错误处理
```python
try:
    # 兑换逻辑
    pass
except Exception as db_error:
    logger.error(f"Database error during redemption for user {user.id}: {db_error}")
    db.session.rollback()
    # 发送错误消息
```

### 3. 安全特性

#### 3.1 输入安全
- 卡密自动转为大写统一格式
- 严格验证32位字母数字格式
- 防止SQL注入通过ORM查询

#### 3.2 业务逻辑安全
- 检查用户是否存在
- 验证卡密存在性、使用状态和有效期
- 原子性事务确保数据一致性

#### 3.3 信息安全
- 成功兑换后记录详细日志
- 卡密在日志中部分脱敏显示
- 完整的聊天记录追踪

### 4. 日志记录

#### 4.1 成功兑换日志
```
User 987654321 successfully redeemed card A2B3C4D5**** for 100 quota
```

#### 4.2 错误日志
```
Database error during redemption for user 987654321: [详细错误信息]
Error processing /redeem command for bot 1: [错误详情]
```

### 5. 聊天记录

所有兑换相关的消息都会记录到 `chat_records` 表：
- 用户发送的兑换命令
- Bot的回复消息
- 包含完整的对话历史

## 管理员配套功能

### 1. 生成卡密
通过Web API批量生成卡密：

```bash
curl -X POST http://localhost:5000/api/redeem-cards \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"quota_amount": 100, "expires_in_days": 30, "count": 10}'
```

### 2. 监控兑换
通过Web API查看兑换统计：

```bash
curl -X GET http://localhost:5000/api/redeem-cards/stats \
  -H "Authorization: Bearer $TOKEN"
```

### 3. 用户额度管理
通过Web API管理用户额度：

```bash
# 查看用户额度
curl -X GET http://localhost:5000/api/users/telegram/987654321/quota \
  -H "Authorization: Bearer $TOKEN"
```

## 完整使用流程

### 1. 管理员准备
```bash
# 1. 生成卡密
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

curl -X POST http://localhost:5000/api/redeem-cards \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"quota_amount": 100, "expires_in_days": 30, "count": 5}'

# 2. 分发卡密给用户
```

### 2. 用户使用
```
用户: /start
Bot: [显示欢迎信息和当前额度]

用户: /redeem A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9
Bot: 🎉 兑换成功！获得额度：100...

用户: /quota
Bot: [显示最新额度信息]

用户: 13800138000
Bot: [消耗1额度执行网络请求]
```

## 错误处理机制

### 1. 网络错误
- 自动重试机制
- 友好的错误提示
- 完整的错误日志

### 2. 数据库错误
- 事务回滚保证数据一致性
- 详细错误记录便于调试
- 用户友好的错误消息

### 3. 业务逻辑错误
- 完整的输入验证
- 清晰的错误分类和提示
- 防止重复兑换同一卡密

## 注意事项

1. **卡密安全**: 用户需要妥善保管卡密，避免泄露
2. **有效期限**: 注意卡密的过期时间，过期后无法使用
3. **一次使用**: 每张卡密只能使用一次
4. **用户验证**: 用户必须先发送 `/start` 初始化账户才能兑换
5. **格式要求**: 卡密必须是32位字母数字组合

## 性能考虑

1. **数据库索引**: 卡密字段有唯一索引，查询性能优化
2. **事务优化**: 兑换操作使用最小事务范围
3. **异步处理**: 聊天记录保存使用异步任务，不阻塞主流程
4. **错误恢复**: 网络或数据库错误时优雅降级