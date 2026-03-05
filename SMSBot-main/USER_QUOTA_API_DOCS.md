# 用户额度管理API文档

本文档描述了Telegram用户额度管理的相关功能和API接口。

## 功能概述

用户额度系统用于限制Telegram用户通过Bot发送网络请求的次数。每次用户通过Bot成功发送11位手机号码时，将消耗1个额度。Web API不受额度限制。

### 核心特性

- **额度消耗**: 用户通过TG Bot发送11位手机号时自动扣除1个额度
- **额度查询**: 用户可通过 `/quota` 命令查看当前额度
- **管理员充值**: 管理员可通过Web API为用户充值或设置额度
- **实时统计**: 提供全面的额度统计信息

## 认证

所有API接口都需要JWT认证。在请求头中包含：
```
Authorization: Bearer YOUR_JWT_TOKEN
```

## Bot命令

### /start
显示欢迎信息和当前用户额度

**用户体验:**
```
你好 张三！欢迎使用我们的Bot！

💰 当前额度：50

可用命令：
/start - 开始使用
/send - 发送测试请求
/quota - 查看额度信息

💡 发送11位数字手机号将自动执行网络请求（消耗1额度）
```

### /quota
查看详细的用户额度信息

**用户体验:**
```
💰 额度信息

当前额度：45
用户ID：123
Telegram ID：987654321
注册时间：2024-01-08 10:30:25

💡 发送11位手机号将消耗1个额度
如需充值请联系管理员
```

### 手机号处理
当用户发送11位数字手机号时：

**额度充足时:**
```
✅ 额度已扣除！检测到手机号，正在启动所有网络请求...

剩余额度：44
```

**额度不足时:**
```
❌ 您的额度不足（当前额度：0），请联系管理员充值后再使用。
```

## Web API接口

### 1. 获取用户额度信息

**接口:** `GET /api/users/{user_id}/quota`

**描述:** 获取指定用户的额度信息

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/users/123/quota \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "user_id": 123,
  "telegram_id": 987654321,
  "username": "zhang_san",
  "first_name": "张三",
  "quota": 45,
  "created_at": "2024-01-08T10:30:25",
  "updated_at": "2024-01-08T14:20:10"
}
```

### 2. 增加用户额度

**接口:** `POST /api/users/{user_id}/quota`

**描述:** 为指定用户增加额度

**请求参数:**
```json
{
  "amount": 100
}
```

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/users/123/quota \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount": 100}'
```

**响应示例:**
```json
{
  "success": true,
  "message": "Successfully added 100 quota to user zhang_san",
  "user_id": 123,
  "telegram_id": 987654321,
  "username": "zhang_san",
  "old_quota": 45,
  "new_quota": 145,
  "added_amount": 100
}
```

### 3. 设置用户额度

**接口:** `PUT /api/users/{user_id}/quota`

**描述:** 直接设置用户的额度值

**请求参数:**
```json
{
  "quota": 200
}
```

**请求示例:**
```bash
curl -X PUT http://localhost:5000/api/users/123/quota \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"quota": 200}'
```

**响应示例:**
```json
{
  "success": true,
  "message": "Successfully set quota for user zhang_san",
  "user_id": 123,
  "telegram_id": 987654321,
  "username": "zhang_san",
  "old_quota": 145,
  "new_quota": 200
}
```

### 4. 通过Telegram ID获取额度

**接口:** `GET /api/users/telegram/{telegram_id}/quota`

**描述:** 通过Telegram ID获取用户额度信息

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/users/telegram/987654321/quota \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "user_id": 123,
  "telegram_id": 987654321,
  "username": "zhang_san",
  "first_name": "张三",
  "quota": 200,
  "created_at": "2024-01-08T10:30:25",
  "updated_at": "2024-01-08T15:45:30"
}
```

### 5. 通过Telegram ID增加额度

**接口:** `POST /api/users/telegram/{telegram_id}/quota`

**描述:** 通过Telegram ID为用户增加额度

**请求参数:**
```json
{
  "amount": 50
}
```

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/users/telegram/987654321/quota \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount": 50}'
```

### 6. 获取额度统计信息

**接口:** `GET /api/users/quota/stats`

**描述:** 获取系统范围的额度统计信息

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/users/quota/stats \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**响应示例:**
```json
{
  "success": true,
  "stats": {
    "total_users": 150,
    "active_users": 142,
    "total_quota": 8500,
    "average_quota": 56.67,
    "quota_distribution": {
      "zero_quota": 15,
      "low_quota_1_10": 45,
      "medium_quota_11_100": 70,
      "high_quota_100_plus": 20
    }
  }
}
```

## 数据库迁移

为了使用额度功能，需要执行数据库迁移：

```bash
# 应用额度字段迁移
mysql -u root -p smsbot < migration_add_user_quota.sql
```

## 使用流程示例

### 管理员为用户充值

```bash
# 获取JWT Token
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

# 查看用户当前额度
curl -X GET http://localhost:5000/api/users/telegram/987654321/quota \
  -H "Authorization: Bearer $TOKEN"

# 为用户增加100额度
curl -X POST http://localhost:5000/api/users/telegram/987654321/quota \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount": 100}'

# 查看系统额度统计
curl -X GET http://localhost:5000/api/users/quota/stats \
  -H "Authorization: Bearer $TOKEN"
```

### 用户使用流程

1. 用户发送 `/start` 查看当前额度
2. 用户发送11位手机号
3. 系统检查额度，如果足够则扣除1额度并执行请求
4. 用户发送 `/quota` 查看剩余额度

## 重要说明

### 额度扣除时机
- 额度在检查成功后立即扣除，而不是在网络请求成功后扣除
- 这避免了网络请求失败时的复杂回滚逻辑
- 确保用户不能通过网络问题绕过额度限制

### 并发控制
- 使用数据库事务确保额度扣除的原子性
- 防止并发请求导致的额度错误扣除

### 错误处理
- 网络请求失败不会退回已扣除的额度
- 数据库错误时不扣除额度
- 用户未找到时不执行任何操作

### 安全考虑
- 所有API接口都需要管理员权限（JWT认证）
- Telegram Bot端仅能查询额度，不能修改额度
- 额度变更都有完整的日志记录