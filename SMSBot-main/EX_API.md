# EX_API.md - 网络请求发送API扩展文档

本文档描述了SMSBot项目中新增的网络请求发送功能API。

## 新增API概述

新增了两个用于发送网络请求的API端点，可以根据存储在数据库中的请求配置发送HTTP请求，并将响应保存到数据库中。

**重要特性**:
- 无论`is_alive`状态如何，所有请求都可以被发送（允许重试失败的请求）
- 请求成功时，`is_alive`字段会被自动设置为`true`
- 请求失败时（包括网络错误、超时、解析错误等），`is_alive`字段会被自动设置为`false`
- `is_alive`字段仅用于标记请求的健康状态，不影响请求的发送
- **支持占位符替换**: 可传入字符串参数，自动替换请求中的`{{txt}}`占位符

---

## 发送单个网络请求 API

### 接口信息

**接口地址**: `POST /api/network-requests/{id}/send`

**描述**: 根据指定ID从数据库获取网络请求配置，可选择性传入占位符文本，发送HTTP请求并保存响应到数据库

### 路径参数

- `id` (integer, 必需): 网络请求的数据库ID

### 请求参数

```json
{
  "placeholder_text": "要替换{{txt}}占位符的文本"
}
```

**字段说明**:
- `placeholder_text` (string, 可选): 用于替换请求中`{{txt}}`占位符的文本，如果不提供则不进行替换

### 请求示例

**不使用占位符替换:**
```bash
curl -X POST http://localhost:5000/api/network-requests/1/send
```

**使用占位符替换:**
```bash
curl -X POST http://localhost:5000/api/network-requests/1/send \
  -H "Content-Type: application/json" \
  -d '{"placeholder_text": "test_value"}'
```

### 成功响应示例

**无占位符替换:**
```json
{
  "success": true,
  "message": "Request 1 sent successfully",
  "result": {
    "status_code": 200,
    "headers": {
      "content-type": "application/json"
    },
    "content": "{\"message\": \"Hello World\"}",
    "success": true,
    "url": "https://api.example.com/test",
    "method": "GET",
    "request_id": 1,
    "request_name": "测试API请求",
    "placeholder_replaced": false,
    "placeholder_text": null
  }
}
```

**有占位符替换:**
```json
{
  "success": true,
  "message": "Request 1 sent successfully",
  "result": {
    "status_code": 200,
    "headers": {
      "content-type": "application/json"
    },
    "content": "{\"result\": \"test_value processed\"}",
    "success": true,
    "url": "https://api.example.com/search",
    "method": "POST",
    "request_id": 1,
    "request_name": "搜索API请求",
    "placeholder_replaced": true,
    "placeholder_text": "test_value"
  }
}
```

### 错误响应示例

**请求不存在 (404):**
```json
{
  "success": false,
  "error": "Network request with ID 999 not found",
  "error_type": "not_found",
  "result": {
    "success": false,
    "error": "Network request with ID 999 not found",
    "error_type": "not_found"
  }
}
```

**请求格式错误 (400):**
```json
{
  "success": false,
  "error": "Invalid raw data format: Failed to parse request line",
  "error_type": "parse_error",
  "result": {
    "success": false,
    "error": "Invalid raw data format: Failed to parse request line",
    "error_type": "parse_error",
    "request_id": 1,
    "request_name": "测试API请求"
  }
}
```

---

## 发送所有网络请求 API

### 接口信息

**接口地址**: `POST /api/network-requests/send-all`

**描述**: 发送数据库中所有的网络请求（包括is_alive为false的请求），支持占位符替换，并保存响应到数据库

### 请求参数

```json
{
  "placeholder_text": "要替换{{txt}}占位符的文本"
}
```

**字段说明**:
- `placeholder_text` (string, 可选): 用于替换所有请求中`{{txt}}`占位符的文本，如果不提供则不进行替换

### 请求示例

**不使用占位符替换:**
```bash
curl -X POST http://localhost:5000/api/network-requests/send-all
```

**使用占位符替换:**
```bash
curl -X POST http://localhost:5000/api/network-requests/send-all \
  -H "Content-Type: application/json" \
  -d '{"placeholder_text": "batch_test"}'
```

### 成功响应示例

**无占位符替换:**
```json
{
  "success": true,
  "message": "Sent 3 requests: 2 successful, 1 failed",
  "summary": {
    "total": 3,
    "successful": 2,
    "failed": 1,
    "placeholder_replaced": 0
  },
  "placeholder_text": null,
  "results": [
    {
      "status_code": 200,
      "headers": {
        "content-type": "application/json"
      },
      "content": "{\"status\": \"ok\"}",
      "success": true,
      "url": "https://api.example.com/status",
      "method": "GET",
      "request_id": 1,
      "request_name": "状态检查",
      "batch_index": 1,
      "batch_total": 3,
      "placeholder_replaced": false,
      "placeholder_text": null
    }
  ]
}
```

**有占位符替换:**
```json
{
  "success": true,
  "message": "Sent 3 requests: 2 successful, 1 failed, 2 with placeholder replacement",
  "summary": {
    "total": 3,
    "successful": 2,
    "failed": 1,
    "placeholder_replaced": 2
  },
  "placeholder_text": "batch_test",
  "results": [
    {
      "status_code": 201,
      "headers": {
        "content-type": "application/json"
      },
      "content": "{\"keyword\": \"batch_test\", \"message\": \"Created\"}",
      "success": true,
      "url": "https://api.example.com/search",
      "method": "POST",
      "request_id": 2,
      "request_name": "搜索创建",
      "batch_index": 2,
      "batch_total": 3,
      "placeholder_replaced": true,
      "placeholder_text": "batch_test"
    }
  ]
}
```

### 错误响应示例

**无请求数据 (400):**
```json
{
  "success": false,
  "message": "All 0 requests failed",
  "summary": {
    "total": 0,
    "successful": 0,
    "failed": 0
  },
  "results": [
    {
      "success": false,
      "error": "No network requests found in database",
      "error_type": "no_data"
    }
  ]
}
```

**全部请求失败 (400):**
```json
{
  "success": false,
  "message": "All 2 requests failed",
  "summary": {
    "total": 2,
    "successful": 0,
    "failed": 2
  },
  "results": [
    {
      "success": false,
      "error": "Connection error: GET https://nonexistent.com",
      "error_type": "connection",
      "url": "https://nonexistent.com",
      "method": "GET",
      "request_id": 1,
      "request_name": "失败请求1",
      "batch_index": 1,
      "batch_total": 2
    },
    {
      "success": false,
      "error": "Request timeout: GET https://slow-api.com",
      "error_type": "timeout",
      "url": "https://slow-api.com",
      "method": "GET",
      "request_id": 2,
      "request_name": "失败请求2",
      "batch_index": 2,
      "batch_total": 2
    }
  ]
}
```

---

## 响应数据存储

### 数据库字段

所有发送的网络请求的响应都会保存到 `network_requests` 表的 `last_response` 字段中，该字段存储JSON格式的响应数据。

### 响应数据格式

**成功请求的响应数据:**
```json
{
  "status_code": 200,
  "headers": {
    "content-type": "application/json",
    "content-length": "157"
  },
  "content": "{\"message\": \"Hello World\"}",
  "success": true,
  "url": "https://api.example.com/test",
  "method": "GET",
  "request_id": 1,
  "request_name": "测试API请求"
}
```

**失败请求的响应数据:**
```json
{
  "success": false,
  "error": "Connection error: GET https://invalid.com",
  "error_type": "connection",
  "url": "https://invalid.com",
  "method": "GET",
  "request_id": 1,
  "request_name": "失败的请求"
}
```

### is_alive 字段自动更新

每次发送请求后，系统会根据请求结果自动更新对应网络请求记录的`is_alive`字段：

- **成功请求** (`success: true`): `is_alive`设置为`true`
- **失败请求** (`success: false`): `is_alive`设置为`false`

这包括以下失败情况：
- 网络连接错误
- 请求超时
- HTTP错误状态码（如4xx, 5xx）
- 原始请求数据解析错误
- 其他未知错误

---

## HTTP状态码说明

- `200`: 请求成功发送并得到响应
- `400`: 请求参数错误（如请求不存在、未激活、格式错误等）
- `500`: 服务器内部错误

---

## 错误类型说明

| 错误类型 | 说明 |
|---------|------|
| `not_found` | 指定ID的网络请求不存在 |
| `parse_error` | 原始请求数据格式错误，无法解析 |
| `timeout` | 网络请求超时（30秒） |
| `connection` | 网络连接错误 |
| `database` | 数据库操作错误 |
| `server_error` | 服务器内部错误 |
| `no_data` | 数据库中没有请求数据 |
| `unknown` | 未知错误 |

---

## 使用场景

### 1. 定期健康检查
```bash
# 发送所有配置的健康检查请求
curl -X POST http://localhost:5000/api/network-requests/send-all
```

### 2. 单个API测试
```bash
# 测试特定的API端点
curl -X POST http://localhost:5000/api/network-requests/5/send
```

### 3. 批量数据同步
通过配置多个数据同步请求，然后使用发送所有请求的API进行批量同步。

---

## 注意事项

1. **超时设置**: 所有HTTP请求的超时时间为30秒
2. **并发限制**: 当前版本按顺序发送请求，不支持并发
3. **响应大小**: 响应数据会完整保存在数据库中，请注意响应体的大小
4. **错误处理**: 即使单个请求失败，也不会影响其他请求的执行
5. **数据库事务**: 响应保存失败不会影响请求的发送结果
6. **状态管理**: `is_alive`字段会根据请求结果自动更新，但不会阻止请求的发送
7. **重试机制**: 失败的请求（`is_alive=false`）可以随时重新发送

---

## 数据库迁移

如果你有现有的数据库，请运行以下SQL来添加新字段：

```sql
USE smsbot;
ALTER TABLE network_requests
ADD COLUMN last_response TEXT AFTER raw_data;
```

或者使用提供的迁移文件：
```bash
mysql -u root -p smsbot < migration_add_last_response.sql
```