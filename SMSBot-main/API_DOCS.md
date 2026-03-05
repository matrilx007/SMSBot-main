# SMSBot API 文档

本文档包含 SMSBot 项目的所有 REST API 接口，提供完整的参数说明和响应示例。

## 目录

1. [网络请求管理 API](#网络请求管理-api)
2. [TG Bot 数据管理 API](#tg-bot-数据管理-api)
3. [用户管理 API](#用户管理-api)
4. [聊天记录管理 API](#聊天记录管理-api)
5. [Bot 运行管理 API](#bot-运行管理-api)
6. [代理池管理 API](#代理池管理-api)
7. [系统管理 API](#系统管理-api)

---

## 网络请求管理 API

### 1. 获取所有网络请求

**接口地址**: `GET /api/network-requests`

**描述**: 获取数据库中所有网络请求记录

**请求参数**: 无

**响应示例**:
```json
[
  {
    "id": 1,
    "name": "测试API请求",
    "raw_data": "GET /api/test HTTP/1.1\nHost: example.com\nUser-Agent: Mozilla/5.0\n\n",
    "is_alive": true,
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  },
  {
    "id": 2,
    "name": "POST登录请求",
    "raw_data": "POST /api/login HTTP/1.1\nHost: example.com\nContent-Type: application/json\n\n{\"username\":\"user\",\"password\":\"pass\"}",
    "is_alive": true,
    "created_at": "2024-01-01T12:30:00",
    "updated_at": "2024-01-01T12:30:00"
  }
]
```

### 2. 创建网络请求

**接口地址**: `POST /api/network-requests`

**描述**: 创建新的网络请求记录

**请求参数**:
```json
{
  "name": "新的API请求",
  "raw_data": "GET /api/users HTTP/1.1\nHost: api.example.com\nAuthorization: Bearer token123\n\n",
  "is_alive": true
}
```

**字段说明**:
- `name` (string, 必填): 请求名称
- `raw_data` (string, 必填): HTTP原始请求数据
- `is_alive` (boolean, 可选): 是否激活，默认true

**响应示例**:
```json
{
  "id": 3,
  "name": "新的API请求",
  "raw_data": "GET /api/users HTTP/1.1\nHost: api.example.com\nAuthorization: Bearer token123\n\n",
  "is_alive": true,
  "created_at": "2024-01-01T13:00:00",
  "updated_at": "2024-01-01T13:00:00"
}
```

### 3. 获取单个网络请求

**接口地址**: `GET /api/network-requests/{id}`

**描述**: 根据ID获取特定的网络请求

**路径参数**:
- `id` (integer): 请求ID

**响应示例**:
```json
{
  "id": 1,
  "name": "测试API请求",
  "raw_data": "GET /api/test HTTP/1.1\nHost: example.com\nUser-Agent: Mozilla/5.0\n\n",
  "is_alive": true,
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

### 4. 更新网络请求

**接口地址**: `PUT /api/network-requests/{id}`

**描述**: 更新指定ID的网络请求

**路径参数**:
- `id` (integer): 请求ID

**请求参数**:
```json
{
  "name": "更新后的请求名称",
  "raw_data": "PUT /api/update HTTP/1.1\nHost: api.example.com\n\n{\"data\":\"updated\"}",
  "is_alive": false
}
```

**响应示例**:
```json
{
  "id": 1,
  "name": "更新后的请求名称",
  "raw_data": "PUT /api/update HTTP/1.1\nHost: api.example.com\n\n{\"data\":\"updated\"}",
  "is_alive": false,
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T14:00:00"
}
```

### 5. 删除网络请求

**接口地址**: `DELETE /api/network-requests/{id}`

**描述**: 删除指定ID的网络请求

**路径参数**:
- `id` (integer): 请求ID

**响应示例**:
```json
{
  "message": "Network request deleted successfully"
}
```

---

## TG Bot 数据管理 API

### 1. 获取所有Bot

**接口地址**: `GET /api/bots`

**描述**: 获取数据库中所有Bot记录

**请求参数**: 无

**响应示例**:
```json
[
  {
    "id": 1,
    "name": "客服Bot",
    "token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
    "username": "customer_service_bot",
    "description": "处理客服咨询的Bot",
    "is_active": true,
    "created_at": "2024-01-01T10:00:00",
    "updated_at": "2024-01-01T10:00:00"
  }
]
```

### 2. 创建Bot

**接口地址**: `POST /api/bots`

**描述**: 创建新的Bot记录

**请求参数**:
```json
{
  "name": "新Bot",
  "token": "987654321:XYZabcDEFghiJKLmnoPQRstuvw",
  "username": "my_new_bot",
  "description": "这是一个新的测试Bot",
  "is_active": true
}
```

**字段说明**:
- `name` (string, 必填): Bot名称
- `token` (string, 必填): Bot Token
- `username` (string, 可选): Bot用户名
- `description` (string, 可选): Bot描述
- `is_active` (boolean, 可选): 是否激活，默认true

**响应示例**:
```json
{
  "id": 2,
  "name": "新Bot",
  "token": "987654321:XYZabcDEFghiJKLmnoPQRstuvw",
  "username": "my_new_bot",
  "description": "这是一个新的测试Bot",
  "is_active": true,
  "created_at": "2024-01-01T15:00:00",
  "updated_at": "2024-01-01T15:00:00"
}
```

### 3. 获取单个Bot

**接口地址**: `GET /api/bots/{id}`

**描述**: 根据ID获取特定的Bot

**路径参数**:
- `id` (integer): Bot ID

**响应示例**:
```json
{
  "id": 1,
  "name": "客服Bot",
  "token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
  "username": "customer_service_bot",
  "description": "处理客服咨询的Bot",
  "is_active": true,
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-01T10:00:00"
}
```

### 4. 更新Bot

**接口地址**: `PUT /api/bots/{id}`

**描述**: 更新指定ID的Bot

**路径参数**:
- `id` (integer): Bot ID

**请求参数**:
```json
{
  "name": "更新后的Bot名称",
  "description": "更新后的描述",
  "is_active": false
}
```

**响应示例**:
```json
{
  "id": 1,
  "name": "更新后的Bot名称",
  "token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
  "username": "customer_service_bot",
  "description": "更新后的描述",
  "is_active": false,
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-01T16:00:00"
}
```

### 5. 删除Bot

**接口地址**: `DELETE /api/bots/{id}`

**描述**: 删除指定ID的Bot

**路径参数**:
- `id` (integer): Bot ID

**响应示例**:
```json
{
  "message": "Bot deleted successfully"
}
```

---

## 用户管理 API

### 1. 获取所有用户

**接口地址**: `GET /api/users`

**描述**: 获取数据库中所有用户记录

**请求参数**: 无

**响应示例**:
```json
[
  {
    "id": 1,
    "telegram_id": 123456789,
    "username": "john_doe",
    "first_name": "John",
    "last_name": "Doe",
    "language_code": "en",
    "is_bot": false,
    "is_active": true,
    "created_at": "2024-01-01T11:00:00",
    "updated_at": "2024-01-01T11:00:00"
  }
]
```

### 2. 创建用户

**接口地址**: `POST /api/users`

**描述**: 创建新的用户记录

**请求参数**:
```json
{
  "telegram_id": 987654321,
  "username": "jane_smith",
  "first_name": "Jane",
  "last_name": "Smith",
  "language_code": "zh-cn",
  "is_bot": false,
  "is_active": true
}
```

**字段说明**:
- `telegram_id` (integer, 必填): Telegram用户ID
- `username` (string, 可选): 用户名
- `first_name` (string, 可选): 名字
- `last_name` (string, 可选): 姓氏
- `language_code` (string, 可选): 语言代码
- `is_bot` (boolean, 可选): 是否为Bot，默认false
- `is_active` (boolean, 可选): 是否激活，默认true

**响应示例**:
```json
{
  "id": 2,
  "telegram_id": 987654321,
  "username": "jane_smith",
  "first_name": "Jane",
  "last_name": "Smith",
  "language_code": "zh-cn",
  "is_bot": false,
  "is_active": true,
  "created_at": "2024-01-01T17:00:00",
  "updated_at": "2024-01-01T17:00:00"
}
```

### 3. 获取单个用户

**接口地址**: `GET /api/users/{id}`

**描述**: 根据ID获取特定的用户

**路径参数**:
- `id` (integer): 用户ID

**响应示例**:
```json
{
  "id": 1,
  "telegram_id": 123456789,
  "username": "john_doe",
  "first_name": "John",
  "last_name": "Doe",
  "language_code": "en",
  "is_bot": false,
  "is_active": true,
  "created_at": "2024-01-01T11:00:00",
  "updated_at": "2024-01-01T11:00:00"
}
```

### 4. 更新用户

**接口地址**: `PUT /api/users/{id}`

**描述**: 更新指定ID的用户

**路径参数**:
- `id` (integer): 用户ID

**请求参数**:
```json
{
  "username": "john_updated",
  "first_name": "John Updated",
  "is_active": false
}
```

**响应示例**:
```json
{
  "id": 1,
  "telegram_id": 123456789,
  "username": "john_updated",
  "first_name": "John Updated",
  "last_name": "Doe",
  "language_code": "en",
  "is_bot": false,
  "is_active": false,
  "created_at": "2024-01-01T11:00:00",
  "updated_at": "2024-01-01T18:00:00"
}
```

### 5. 删除用户

**接口地址**: `DELETE /api/users/{id}`

**描述**: 删除指定ID的用户

**路径参数**:
- `id` (integer): 用户ID

**响应示例**:
```json
{
  "message": "User deleted successfully"
}
```

---

## 聊天记录管理 API

### 1. 获取聊天记录

**接口地址**: `GET /api/chat-records`

**描述**: 获取聊天记录，支持按用户或Bot筛选

**查询参数**:
- `user_id` (integer, 可选): 用户ID筛选
- `bot_id` (integer, 可选): Bot ID筛选

**请求示例**:
- `GET /api/chat-records` - 获取所有聊天记录
- `GET /api/chat-records?user_id=1` - 获取用户1的聊天记录
- `GET /api/chat-records?bot_id=1` - 获取Bot1的聊天记录
- `GET /api/chat-records?user_id=1&bot_id=1` - 获取用户1与Bot1的聊天记录

**响应示例**:
```json
[
  {
    "id": 1,
    "user_id": 1,
    "bot_id": 1,
    "message_id": 123,
    "message_type": "text",
    "content": "/start",
    "is_from_user": true,
    "created_at": "2024-01-01T12:00:00"
  },
  {
    "id": 2,
    "user_id": 1,
    "bot_id": 1,
    "message_id": 124,
    "message_type": "text",
    "content": "你好！欢迎使用我们的Bot！",
    "is_from_user": false,
    "created_at": "2024-01-01T12:00:01"
  }
]
```

### 2. 创建聊天记录

**接口地址**: `POST /api/chat-records`

**描述**: 创建新的聊天记录

**请求参数**:
```json
{
  "user_id": 1,
  "bot_id": 1,
  "message_id": 125,
  "message_type": "text",
  "content": "这是一条测试消息",
  "is_from_user": true
}
```

**字段说明**:
- `user_id` (integer, 必填): 用户ID
- `bot_id` (integer, 必填): Bot ID
- `message_id` (integer, 可选): Telegram消息ID
- `message_type` (string, 必填): 消息类型 (text, photo, voice等)
- `content` (string, 必填): 消息内容
- `is_from_user` (boolean, 必填): 是否来自用户

**响应示例**:
```json
{
  "id": 3,
  "user_id": 1,
  "bot_id": 1,
  "message_id": 125,
  "message_type": "text",
  "content": "这是一条测试消息",
  "is_from_user": true,
  "created_at": "2024-01-01T19:00:00"
}
```

### 3. 获取单个聊天记录

**接口地址**: `GET /api/chat-records/{id}`

**描述**: 根据ID获取特定的聊天记录

**路径参数**:
- `id` (integer): 聊天记录ID

**响应示例**:
```json
{
  "id": 1,
  "user_id": 1,
  "bot_id": 1,
  "message_id": 123,
  "message_type": "text",
  "content": "/start",
  "is_from_user": true,
  "created_at": "2024-01-01T12:00:00"
}
```

### 4. 更新聊天记录

**接口地址**: `PUT /api/chat-records/{id}`

**描述**: 更新指定ID的聊天记录

**路径参数**:
- `id` (integer): 聊天记录ID

**请求参数**:
```json
{
  "message_type": "text",
  "content": "更新后的消息内容",
  "is_from_user": true
}
```

**响应示例**:
```json
{
  "id": 1,
  "user_id": 1,
  "bot_id": 1,
  "message_id": 123,
  "message_type": "text",
  "content": "更新后的消息内容",
  "is_from_user": true,
  "created_at": "2024-01-01T12:00:00"
}
```

### 5. 删除聊天记录

**接口地址**: `DELETE /api/chat-records/{id}`

**描述**: 删除指定ID的聊天记录

**路径参数**:
- `id` (integer): 聊天记录ID

**响应示例**:
```json
{
  "message": "Chat record deleted successfully"
}
```

---

## Bot 运行管理 API

### 1. 启动Bot

**接口地址**: `POST /api/bots/start`

**描述**: 启动指定的Telegram Bot

**请求参数**:
```json
{
  "bot_id": 1
}
```

**字段说明**:
- `bot_id` (integer, 必填): Bot的数据库ID

**成功响应示例**:
```json
{
  "success": true,
  "message": "Bot 客服Bot (ID: 1) started successfully",
  "bot_id": 1,
  "bot_name": "客服Bot",
  "bot_username": "customer_service_bot"
}
```

**失败响应示例**:
```json
{
  "success": false,
  "error": "Bot 1 is already running",
  "error_type": "already_running"
}
```

### 2. 获取运行中的Bot列表

**接口地址**: `GET /api/bots/running`

**描述**: 获取当前所有运行中的Bot状态

**请求参数**: 无

**响应示例**:
```json
{
  "success": true,
  "running_bots": [
    {
      "bot_id": 1,
      "bot_name": "客服Bot",
      "bot_username": "customer_service_bot",
      "status": "running",
      "start_time": 1704110400.123,
      "thread_alive": true
    },
    {
      "bot_id": 2,
      "bot_name": "测试Bot",
      "bot_username": "test_bot",
      "status": "error",
      "start_time": 1704110500.456,
      "error": "Invalid bot token",
      "thread_alive": false
    }
  ],
  "total_count": 2
}
```

### 3. 停止Bot

**接口地址**: `POST /api/bots/stop`

**描述**: 停止指定的Telegram Bot

**请求参数**:
```json
{
  "bot_id": 1
}
```

**字段说明**:
- `bot_id` (integer, 必填): Bot的数据库ID

**成功响应示例**:
```json
{
  "success": true,
  "message": "Bot 客服Bot (ID: 1) stopped successfully",
  "bot_id": 1,
  "bot_name": "客服Bot"
}
```

**失败响应示例**:
```json
{
  "success": false,
  "error": "Bot 1 is not running",
  "error_type": "not_running"
}
```

### 4. 停止所有Bot

**接口地址**: `POST /api/bots/stop-all`

**描述**: 停止所有运行中的Bot

**请求参数**: 无

**响应示例**:
```json
{
  "success": true,
  "message": "Stopped 2 bots",
  "stopped_bots": [
    {
      "bot_id": 1,
      "bot_name": "客服Bot"
    },
    {
      "bot_id": 2,
      "bot_name": "测试Bot"
    }
  ],
  "failed_bots": [],
  "stopped_count": 2,
  "failed_count": 0
}
```

### 5. 获取Bot状态

**接口地址**: `GET /api/bots/status/{bot_id}`

**描述**: 获取特定Bot的运行状态

**路径参数**:
- `bot_id` (integer): Bot的数据库ID

**成功响应示例**:
```json
{
  "success": true,
  "bot_status": {
    "bot_id": 1,
    "bot_name": "客服Bot",
    "bot_username": "customer_service_bot",
    "status": "running",
    "start_time": 1704110400.123,
    "thread_alive": true
  }
}
```

**失败响应示例**:
```json
{
  "success": false,
  "error": "Bot 1 is not running",
  "error_type": "not_running"
}
```

---

## 代理池管理 API

### 1. 获取所有代理池

**接口地址**: `GET /api/proxy-pools`

**描述**: 获取数据库中所有代理池记录，支持按状态和类型筛选

**查询参数**:
- `is_active` (boolean, 可选): 筛选激活状态 (true/false)
- `proxy_type` (string, 可选): 筛选代理类型 (http, https, socks4, socks5)

**请求示例**:
- `GET /api/proxy-pools` - 获取所有代理池
- `GET /api/proxy-pools?is_active=true` - 获取激活的代理池
- `GET /api/proxy-pools?proxy_type=http` - 获取HTTP代理
- `GET /api/proxy-pools?is_active=true&proxy_type=socks5` - 获取激活的SOCKS5代理

**响应示例**:
```json
[
  {
    "id": 1,
    "name": "高速HTTP代理",
    "proxy_type": "http",
    "host": "proxy1.example.com",
    "port": 8080,
    "username": "user1",
    "password": "pass1",
    "is_active": true,
    "last_used": "2024-01-01T15:30:00",
    "success_count": 150,
    "failure_count": 5,
    "response_time": 0.25,
    "created_at": "2024-01-01T10:00:00",
    "updated_at": "2024-01-01T15:30:00"
  },
  {
    "id": 2,
    "name": "SOCKS5代理服务器",
    "proxy_type": "socks5",
    "host": "192.168.1.100",
    "port": 1080,
    "username": null,
    "password": null,
    "is_active": true,
    "last_used": null,
    "success_count": 0,
    "failure_count": 0,
    "response_time": null,
    "created_at": "2024-01-01T14:00:00",
    "updated_at": "2024-01-01T14:00:00"
  }
]
```

### 2. 获取单个代理池

**接口地址**: `GET /api/proxy-pools/{id}`

**描述**: 根据ID获取特定的代理池

**路径参数**:
- `id` (integer): 代理池ID

**响应示例**:
```json
{
  "id": 1,
  "name": "高速HTTP代理",
  "proxy_type": "http",
  "host": "proxy1.example.com",
  "port": 8080,
  "username": "user1",
  "password": "pass1",
  "is_active": true,
  "last_used": "2024-01-01T15:30:00",
  "success_count": 150,
  "failure_count": 5,
  "response_time": 0.25,
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-01T15:30:00"
}
```

### 3. 创建代理池

**接口地址**: `POST /api/proxy-pools`

**描述**: 创建新的代理池记录

**请求参数**:
```json
{
  "name": "新HTTP代理",
  "proxy_type": "http",
  "host": "proxy2.example.com",
  "port": 3128,
  "username": "proxyuser",
  "password": "proxypass",
  "is_active": true
}
```

**字段说明**:
- `name` (string, 必填): 代理池名称
- `proxy_type` (string, 必填): 代理类型 (http, https, socks4, socks5)
- `host` (string, 必填): 代理服务器地址
- `port` (integer, 必填): 端口号 (1-65535)
- `username` (string, 可选): 认证用户名
- `password` (string, 可选): 认证密码
- `is_active` (boolean, 可选): 是否激活，默认true

**响应示例**:
```json
{
  "id": 3,
  "name": "新HTTP代理",
  "proxy_type": "http",
  "host": "proxy2.example.com",
  "port": 3128,
  "username": "proxyuser",
  "password": "proxypass",
  "is_active": true,
  "last_used": null,
  "success_count": 0,
  "failure_count": 0,
  "response_time": null,
  "created_at": "2024-01-01T16:00:00",
  "updated_at": "2024-01-01T16:00:00"
}
```

### 4. 更新代理池

**接口地址**: `PUT /api/proxy-pools/{id}`

**描述**: 更新指定ID的代理池

**路径参数**:
- `id` (integer): 代理池ID

**请求参数**:
```json
{
  "name": "更新后的代理名称",
  "is_active": false,
  "response_time": 0.35
}
```

### 5. 删除代理池

**接口地址**: `DELETE /api/proxy-pools/{id}`

**描述**: 删除指定ID的代理池

**路径参数**:
- `id` (integer): 代理池ID

**响应示例**:
```json
{
  "message": "Proxy pool deleted successfully"
}
```

---

## 系统管理 API

### 1. 初始化数据库

**接口地址**: `POST /api/init-db`

**描述**: 初始化数据库表结构

**请求参数**: 无

**成功响应示例**:
```json
{
  "message": "Database initialized successfully"
}
```

**失败响应示例**:
```json
{
  "error": "Database connection failed: Access denied for user 'root'@'localhost'"
}
```

---

## 错误处理

所有API接口都遵循统一的错误处理格式：

### 常见HTTP状态码

- `200`: 请求成功
- `201`: 资源创建成功
- `400`: 请求参数错误
- `404`: 资源不存在
- `500`: 服务器内部错误

### 错误响应格式

```json
{
  "success": false,
  "error": "错误描述信息",
  "error_type": "错误类型代码"
}
```

### 常见错误类型

- `missing_parameter`: 缺少必需参数
- `invalid_parameter`: 参数格式或值无效
- `not_found`: 资源不存在
- `already_running`: Bot已在运行
- `not_running`: Bot未运行
- `database`: 数据库操作错误
- `server_error`: 服务器内部错误
- `unknown`: 未知错误

---

## 使用说明

1. **服务器地址**: 默认运行在 `http://localhost:5000`
2. **请求头**: 所有POST/PUT请求需要设置 `Content-Type: application/json`
3. **字符编码**: 支持UTF-8编码
4. **时间格式**: 所有时间字段使用ISO 8601格式 (YYYY-MM-DDTHH:mm:ss)

## 完整工作流程示例

### 1. 设置Bot并启动

```bash
# 1. 创建Bot记录
curl -X POST http://localhost:5000/api/bots \
  -H "Content-Type: application/json" \
  -d '{
    "name": "我的Bot",
    "token": "YOUR_BOT_TOKEN",
    "username": "my_bot",
    "description": "测试Bot"
  }'

# 2. 启动Bot
curl -X POST http://localhost:5000/api/bots/start \
  -H "Content-Type: application/json" \
  -d '{"bot_id": 1}'

# 3. 检查运行状态
curl http://localhost:5000/api/bots/running
```

### 2. 管理网络请求

```bash
# 1. 创建网络请求
curl -X POST http://localhost:5000/api/network-requests \
  -H "Content-Type: application/json" \
  -d '{
    "name": "API测试",
    "raw_data": "GET /api/test HTTP/1.1\nHost: example.com\n\n"
  }'

# 2. 查看所有请求
curl http://localhost:5000/api/network-requests
```

这份API文档提供了完整的接口说明，便于开发和集成使用。