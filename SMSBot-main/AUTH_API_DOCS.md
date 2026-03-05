# 认证 API 文档

本文档描述了 SMSBot 项目的认证系统，包括登录、token验证和API访问控制。

## 系统概述

SMSBot 采用基于 JWT (JSON Web Token) 的认证机制，所有 API 接口都需要有效的 JWT token 才能访问。

### 认证流程

1. 使用用户名和密码登录获取 JWT token
2. 在后续的 API 请求中携带 JWT token
3. 服务器验证 token 的有效性
4. Token 过期后需要重新登录

---

## 用户凭据

系统目前使用硬编码的管理员账户：

- **用户名**: `admin`
- **密码**: `admin123`

---

## API 接口详情

### 1. 用户登录

**接口地址**: `POST /api/auth/login`

**描述**: 使用用户名和密码登录，获取访问 token

**请求头**:
```
Content-Type: application/json
```

**请求参数**:
```json
{
  "username": "admin",
  "password": "admin123"
}
```

**字段说明**:
- `username` (string, 必填): 用户名
- `password` (string, 必填): 密码

**成功响应示例** (HTTP 200):
```json
{
  "success": true,
  "message": "Login successful",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VybmFtZSI6ImFkbWluIiwiZXhwIjoxNzY3OTE4NzEzLCJpYXQiOjE3Njc4MzIzMTN9.9MNHCa-67QN2vLyE52Is-2h7mTv_w_jkP7Bh01XxJp8",
  "expires_in": 86400,
  "user": {
    "username": "admin"
  }
}
```

**响应字段说明**:
- `success`: 操作是否成功
- `message`: 操作结果消息
- `token`: JWT 访问令牌（24小时有效期）
- `expires_in`: token 过期时间（秒）
- `user`: 用户信息

**失败响应示例** (HTTP 401):
```json
{
  "success": false,
  "error": "Invalid username or password",
  "error_type": "invalid_credentials"
}
```

**请求示例**:
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin123"
  }'
```

---

### 2. Token 验证

**接口地址**: `GET /api/auth/verify`

**描述**: 验证当前 token 是否有效

**请求头**:
```
Authorization: Bearer YOUR_JWT_TOKEN
```

**请求参数**: 无

**成功响应示例** (HTTP 200):
```json
{
  "success": true,
  "message": "Token is valid",
  "user": {
    "username": "admin"
  }
}
```

**失败响应示例** (HTTP 401):
```json
{
  "success": false,
  "error": "Token is invalid or expired",
  "error_type": "invalid_token"
}
```

**请求示例**:
```bash
curl -X GET http://localhost:5000/api/auth/verify \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

### 3. 用户登出

**接口地址**: `POST /api/auth/logout`

**描述**: 用户登出（JWT 无法真正注销，只能等待过期）

**请求头**:
```
Authorization: Bearer YOUR_JWT_TOKEN
```

**请求参数**: 无

**成功响应示例** (HTTP 200):
```json
{
  "success": true,
  "message": "Logout successful. Token will expire after 24 hours.",
  "user": {
    "username": "admin"
  }
}
```

**请求示例**:
```bash
curl -X POST http://localhost:5000/api/auth/logout \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## JWT Token 使用指南

### Token 格式

JWT token 采用标准的三段式结构：
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VybmFtZSI6ImFkbWluIiwiZXhwIjoxNzY3OTE4NzEzLCJpYXQiOjE3Njc4MzIzMTN9.9MNHCa-67QN2vLyE52Is-2h7mTv_w_jkP7Bh01XxJp8
```

### Token 载荷信息

解码后的 token 包含以下信息：
```json
{
  "username": "admin",
  "exp": 1767918713,
  "iat": 1767832313
}
```

字段说明：
- `username`: 用户名
- `exp`: 过期时间戳
- `iat`: 签发时间戳

### 在 API 请求中使用 Token

**方法 1: Authorization 请求头（推荐）**
```bash
curl -X GET http://localhost:5000/api/bots \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**方法 2: 使用环境变量**
```bash
# 设置环境变量
export TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

# 使用环境变量
curl -X GET http://localhost:5000/api/bots \
  -H "Authorization: Bearer $TOKEN"
```

**方法 3: 在代码中使用（JavaScript 示例）**
```javascript
const token = localStorage.getItem('jwt_token');
const response = await fetch('http://localhost:5000/api/bots', {
  method: 'GET',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  }
});
```

**方法 4: 在代码中使用（Python 示例）**
```python
import requests

token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

response = requests.get('http://localhost:5000/api/bots', headers=headers)
```

---

## 完整工作流程示例

### 1. 登录获取 Token

```bash
# 1. 登录获取 token
LOGIN_RESPONSE=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin123"
  }')

echo "登录响应: $LOGIN_RESPONSE"

# 2. 提取 token（使用 jq 工具）
TOKEN=$(echo $LOGIN_RESPONSE | jq -r '.token')
echo "获取到的 Token: $TOKEN"
```

### 2. 使用 Token 访问 API

```bash
# 3. 使用 token 访问受保护的 API
echo "=== 获取所有 Bot ==="
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/bots

echo -e "\n=== 获取网络请求 ==="
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/network-requests

echo -e "\n=== 创建新的网络请求 ==="
curl -X POST http://localhost:5000/api/network-requests \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "测试请求",
    "raw_data": "GET /api/test HTTP/1.1\nHost: example.com\n\n",
    "is_alive": true
  }'
```

### 3. 验证 Token 有效性

```bash
# 4. 验证 token 是否有效
echo -e "\n=== 验证 Token ==="
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/auth/verify
```

---

## 错误处理

### 常见错误类型

| 错误类型 | HTTP状态码 | 说明 |
|---------|-----------|------|
| `missing_token` | 401 | 请求中缺少 Authorization 头 |
| `invalid_token` | 401 | Token 格式错误、无效或已过期 |
| `invalid_credentials` | 401 | 用户名或密码错误 |
| `missing_parameter` | 400 | 缺少必需的请求参数 |
| `missing_data` | 400 | 请求体为空或格式错误 |
| `server_error` | 500 | 服务器内部错误 |

### 错误响应格式

所有错误都遵循统一的响应格式：
```json
{
  "success": false,
  "error": "错误描述信息",
  "error_type": "错误类型代码"
}
```

### 常见错误示例

**1. 缺少 Token**
```bash
curl -X GET http://localhost:5000/api/bots
# 响应:
{
  "success": false,
  "error": "Token is missing",
  "error_type": "missing_token"
}
```

**2. 无效的 Token 格式**
```bash
curl -X GET http://localhost:5000/api/bots \
  -H "Authorization: Invalid-Token-Format"
# 响应:
{
  "success": false,
  "error": "Invalid authorization header format",
  "error_type": "invalid_token"
}
```

**3. Token 已过期**
```bash
curl -X GET http://localhost:5000/api/bots \
  -H "Authorization: Bearer expired_token_here"
# 响应:
{
  "success": false,
  "error": "Token is invalid or expired",
  "error_type": "invalid_token"
}
```

---

## 安全注意事项

1. **Token 保护**: JWT token 包含敏感信息，应安全存储，避免在日志中记录
2. **HTTPS 使用**: 生产环境中应使用 HTTPS 协议传输 token
3. **Token 有效期**: Token 有效期为 24 小时，过期后需要重新登录
4. **密钥安全**: 生产环境中应更换默认的 JWT 密钥
5. **凭据安全**: 应修改默认的用户名和密码

---

## 测试工具和调试

### 使用 Postman 测试

1. **设置环境变量**:
   - `base_url`: `http://localhost:5000`
   - `token`: 登录后获取的 JWT token

2. **登录请求**:
   - Method: POST
   - URL: `{{base_url}}/api/auth/login`
   - Body (JSON):
     ```json
     {
       "username": "admin",
       "password": "admin123"
     }
     ```

3. **设置 Token**:
   - 从登录响应中复制 token 值
   - 设置到环境变量 `token` 中

4. **后续请求**:
   - 在 Headers 中添加: `Authorization: Bearer {{token}}`

### JWT Token 在线解码

可以使用 [jwt.io](https://jwt.io) 网站解码和验证 JWT token 的内容。

---

## 附录：完整的 Shell 脚本示例

```bash
#!/bin/bash

# SMSBot API 认证测试脚本

BASE_URL="http://localhost:5000"
USERNAME="admin"
PASSWORD="admin123"

echo "=== SMSBot 认证测试 ==="

# 1. 登录
echo "1. 登录中..."
LOGIN_RESPONSE=$(curl -s -X POST "$BASE_URL/api/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\": \"$USERNAME\", \"password\": \"$PASSWORD\"}")

echo "登录响应: $LOGIN_RESPONSE"

# 检查登录是否成功
if echo "$LOGIN_RESPONSE" | grep -q '"success": true'; then
    echo "✓ 登录成功"
    TOKEN=$(echo "$LOGIN_RESPONSE" | grep -o '"token": "[^"]*"' | cut -d'"' -f4)
    echo "Token: ${TOKEN:0:50}..."
else
    echo "✗ 登录失败"
    exit 1
fi

# 2. 验证 token
echo -e "\n2. 验证 Token..."
VERIFY_RESPONSE=$(curl -s -X GET "$BASE_URL/api/auth/verify" \
  -H "Authorization: Bearer $TOKEN")

echo "验证响应: $VERIFY_RESPONSE"

# 3. 测试受保护的 API
echo -e "\n3. 测试受保护的 API..."
API_RESPONSE=$(curl -s -X GET "$BASE_URL/api/bots" \
  -H "Authorization: Bearer $TOKEN")

echo "API 响应: $API_RESPONSE"

# 4. 测试未授权访问
echo -e "\n4. 测试未授权访问..."
UNAUTH_RESPONSE=$(curl -s -X GET "$BASE_URL/api/bots")

echo "未授权响应: $UNAUTH_RESPONSE"

echo -e "\n=== 测试完成 ==="
```

这份文档提供了完整的认证系统使用指南，包括所有必要的示例和错误处理说明。