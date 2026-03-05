# 兑换卡管理API文档

本文档描述了兑换卡系统的所有API接口，包含卡密的生成、管理和兑换功能。

## 认证

所有API接口都需要JWT认证。在请求头中包含：
```
Authorization: Bearer YOUR_JWT_TOKEN
```

获取Token：
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}'
```

## 管理员接口

### 1. 获取兑换卡列表

**接口:** `GET /api/redeem-cards`

**描述:** 分页获取兑换卡列表，支持过滤条件

**查询参数:**
- `is_used` (可选): 过滤已使用/未使用的卡密 (true/false)
- `is_expired` (可选): 过滤过期/未过期的卡密 (true/false)
- `page` (可选): 页码，默认为1
- `per_page` (可选): 每页数量，默认为20，最大100

**请求示例:**
```bash
curl -X GET "http://localhost:5000/api/redeem-cards?is_used=false&page=1&per_page=10" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "success": true,
  "cards": [
    {
      "id": 1,
      "card_code_masked": "A2B3****7Z8X",
      "quota_amount": 100,
      "expires_at": "2024-02-08T10:30:25",
      "is_used": false,
      "used_by_user_id": null,
      "used_at": null,
      "created_at": "2024-01-08T10:30:25",
      "updated_at": "2024-01-08T10:30:25"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 10,
    "total": 25,
    "pages": 3,
    "has_prev": false,
    "has_next": true
  }
}
```

### 2. 批量生成兑换卡

**接口:** `POST /api/redeem-cards`

**描述:** 批量生成兑换卡

**请求参数:**
```json
{
  "quota_amount": 100,
  "expires_in_days": 30,
  "count": 5
}
```

**参数说明:**
- `quota_amount`: 每张卡的额度（必填，正整数）
- `expires_in_days`: 有效期天数（必填，正整数）
- `count`: 生成数量（可选，默认为1，最大100）

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/redeem-cards \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"quota_amount": 100, "expires_in_days": 30, "count": 5}'
```

**响应示例:**
```json
{
  "success": true,
  "message": "Successfully created 5 redeem cards",
  "created_count": 5,
  "cards": [
    {
      "id": 1,
      "card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9",
      "quota_amount": 100,
      "expires_at": "2024-02-08T10:30:25",
      "is_used": false,
      "used_by_user_id": null,
      "used_at": null,
      "created_at": "2024-01-08T10:30:25",
      "updated_at": "2024-01-08T10:30:25"
    }
  ]
}
```

### 3. 获取单个兑换卡详情

**接口:** `GET /api/redeem-cards/{card_id}`

**描述:** 获取指定兑换卡的详细信息（包含完整卡密）

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/redeem-cards/1 \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "success": true,
  "card": {
    "id": 1,
    "card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9",
    "quota_amount": 100,
    "expires_at": "2024-02-08T10:30:25",
    "is_used": false,
    "used_by_user_id": null,
    "used_at": null,
    "created_at": "2024-01-08T10:30:25",
    "updated_at": "2024-01-08T10:30:25"
  }
}
```

### 4. 删除兑换卡

**接口:** `DELETE /api/redeem-cards/{card_id}`

**描述:** 删除指定的兑换卡（不能删除已使用的卡密）

**请求示例:**
```bash
curl -X DELETE http://localhost:5000/api/redeem-cards/1 \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "success": true,
  "message": "Redeem card deleted successfully"
}
```

**错误响应示例:**
```json
{
  "error": "Cannot delete used redeem card"
}
```

### 5. 管理员代理兑换

**接口:** `POST /api/redeem-cards/redeem`

**描述:** 管理员代替指定用户兑换卡密

**请求参数:**
```json
{
  "card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9",
  "user_id": 123
}
```

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/redeem-cards/redeem \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9", "user_id": 123}'
```

**响应示例:**
```json
{
  "success": true,
  "message": "成功兑换 100 额度",
  "card": {
    "id": 1,
    "card_code_masked": "A2B3****S8T9",
    "quota_amount": 100,
    "expires_at": "2024-02-08T10:30:25",
    "is_used": true,
    "used_by_user_id": 123,
    "used_at": "2024-01-09T14:25:30",
    "created_at": "2024-01-08T10:30:25",
    "updated_at": "2024-01-09T14:25:30"
  },
  "user": {
    "id": 123,
    "telegram_id": 987654321,
    "username": "zhang_san",
    "current_quota": 150
  }
}
```

### 6. 获取统计信息

**接口:** `GET /api/redeem-cards/stats`

**描述:** 获取兑换卡系统的统计信息

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/redeem-cards/stats \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "success": true,
  "stats": {
    "total_cards": 100,
    "used_cards": 35,
    "expired_cards": 5,
    "valid_cards": 60,
    "usage_rate": 35.0,
    "quota_stats": {
      "total_quota_issued": 10000,
      "used_quota": 3500,
      "remaining_quota": 6000,
      "expired_quota": 500
    }
  }
}
```

### 7. 清理过期卡密

**接口:** `DELETE /api/redeem-cards/cleanup`

**描述:** 清理所有过期且未使用的卡密

**请求示例:**
```bash
curl -X DELETE http://localhost:5000/api/redeem-cards/cleanup \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "success": true,
  "message": "Successfully cleaned up 5 expired cards",
  "deleted_count": 5
}
```

## 用户接口

### 8. 用户兑换卡密

**接口:** `POST /api/users/redeem`

**描述:** 用户通过Telegram ID兑换卡密

**请求参数:**
```json
{
  "card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9",
  "telegram_id": 987654321
}
```

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/users/redeem \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9", "telegram_id": 987654321}'
```

**成功响应示例:**
```json
{
  "success": true,
  "message": "成功兑换 100 额度",
  "quota_added": 100,
  "new_quota": 150,
  "user": {
    "id": 123,
    "telegram_id": 987654321,
    "username": "zhang_san",
    "current_quota": 150
  }
}
```

**错误响应示例:**
```json
{
  "success": false,
  "error": "Invalid card code",
  "error_type": "invalid_card"
}
```

## 数据库设置

### 执行迁移

```bash
# 应用兑换卡表迁移
mysql -u root -p smsbot < migration_add_redeem_cards.sql
```

## 完整使用流程

### 管理员创建和管理卡密

```bash
# 获取JWT Token
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

# 批量生成10张100额度的卡密，有效期30天
curl -X POST http://localhost:5000/api/redeem-cards \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"quota_amount": 100, "expires_in_days": 30, "count": 10}'

# 查看兑换卡列表
curl -X GET http://localhost:5000/api/redeem-cards \
  -H "Authorization: Bearer $TOKEN"

# 查看统计信息
curl -X GET http://localhost:5000/api/redeem-cards/stats \
  -H "Authorization: Bearer $TOKEN"

# 清理过期卡密
curl -X DELETE http://localhost:5000/api/redeem-cards/cleanup \
  -H "Authorization: Bearer $TOKEN"
```

### 用户兑换卡密

```bash
# 用户兑换卡密
curl -X POST http://localhost:5000/api/users/redeem \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"card_code": "A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9", "telegram_id": 987654321}'
```

## 卡密格式说明

### 卡密生成规则
- **长度**: 32位字符
- **字符集**: 大写字母和数字
- **排除字符**: 0(零)、O(欧)、1(一)、I(艾)、L(艾尔) - 避免混淆
- **唯一性**: 每个卡密全局唯一

### 示例卡密
```
A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9
Z9Y8X7W6V5U4T3S2R9Q8P7N6M5K4H3G2
```

## 错误类型说明

| 错误类型 | 说明 | HTTP状态码 |
|----------|------|------------|
| not_found | 卡密不存在 | 404 |
| invalid_card | 卡密无效 | 400 |
| user_not_found | 用户不存在 | 404 |
| redeem_failed | 兑换失败（已使用或过期） | 400 |
| server_error | 服务器内部错误 | 500 |

## 安全特性

### 数据保护
- **卡密脱敏**: 列表接口只显示前4位和后4位
- **完整卡密**: 仅在生成时和详情接口返回
- **使用记录**: 完整的兑换历史追踪

### 权限控制
- **管理员权限**: 所有管理接口需要JWT认证
- **操作限制**: 已使用的卡密无法删除
- **批量限制**: 单次最多生成100张卡密

### 数据完整性
- **唯一约束**: 卡密全局唯一
- **外键约束**: 用户关联完整性
- **事务安全**: 兑换操作原子性

## 注意事项

1. **过期处理**: 过期的卡密无法兑换，但会保留记录，可通过清理接口删除
2. **使用限制**: 每张卡密只能使用一次
3. **用户验证**: 用户必须先与Bot交互，创建用户记录后才能兑换
4. **卡密安全**: 请妥善保管完整卡密，避免泄露
5. **批量操作**: 建议分批生成大量卡密，避免单次操作过多