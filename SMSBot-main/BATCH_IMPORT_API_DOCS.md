# 批量导入API文档

本文档描述了网络请求和代理池的批量导入功能API接口。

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

## 网络请求批量导入

### 1. 下载模板

**接口:** `GET /api/network-requests/template`

**描述:** 下载网络请求批量导入模板文件

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/network-requests/template \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -o network_request_template.xlsx
```

**响应:**
- 成功时返回Excel文件下载
- 失败时返回JSON错误信息

**错误响应示例:**
```json
{
  "success": false,
  "error": "Failed to generate template: Internal server error",
  "error_type": "server_error"
}
```

### 2. 批量导入网络请求

**接口:** `POST /api/network-requests/batch-import`

**描述:** 批量导入网络请求数据

**请求参数:**
- `file`: Excel文件 (multipart/form-data)

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/network-requests/batch-import \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@network_requests.xlsx"
```

**成功响应示例:**
```json
{
  "success": true,
  "message": "Successfully imported 3 network requests",
  "imported_count": 3,
  "total_requests": 4,
  "parse_errors": [],
  "import_errors": [
    "请求 '测试API' 已存在，跳过"
  ]
}
```

**错误响应示例:**
```json
{
  "success": false,
  "error": "File parsing failed",
  "error_type": "parsing_error",
  "parse_errors": [
    "第3行：名称不能为空",
    "第4行：请求数据不能为空"
  ]
}
```

**模板格式:**

| 列名 | 说明 | 必填 | 示例 |
|------|------|------|------|
| 名称 | 网络请求的名称 | 是 | 示例API请求 |
| 请求数据 | 完整的HTTP请求数据 | 是 | POST /api/example HTTP/1.1<br>Host: example.com<br>Content-Type: application/json<br><br>{"phone": "{{txt}}", "message": "Hello"} |

**特殊说明:**
- 支持 `{{txt}}` 占位符，会在实际请求时被替换
- 请求数据应包含完整的HTTP头部和请求体
- 重复名称的请求会被跳过

## 代理池批量导入

### 1. 下载模板

**接口:** `GET /api/proxy-pools/template`

**描述:** 下载代理池批量导入模板文件

**请求示例:**
```bash
curl -X GET http://localhost:5000/api/proxy-pools/template \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -o proxy_pool_template.xlsx
```

**响应:**
- 成功时返回Excel文件下载
- 失败时返回JSON错误信息

### 2. 批量导入代理池

**接口:** `POST /api/proxy-pools/batch-import`

**描述:** 批量导入代理池数据

**请求参数:**
- `file`: Excel文件 (multipart/form-data)

**请求示例:**
```bash
curl -X POST http://localhost:5000/api/proxy-pools/batch-import \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@proxy_pools.xlsx"
```

**成功响应示例:**
```json
{
  "success": true,
  "message": "Successfully imported 4 proxy pools",
  "imported_count": 4,
  "total_proxies": 5,
  "parse_errors": [],
  "import_errors": [
    "代理 192.168.1.100:8080 已存在，跳过"
  ]
}
```

**错误响应示例:**
```json
{
  "success": false,
  "error": "File parsing failed",
  "error_type": "parsing_error",
  "parse_errors": [
    "第2行：类型必须是HTTP/HTTPS/SOCKS4/SOCKS5之一",
    "第3行：端口必须是1-65535之间的数字"
  ]
}
```

**模板格式:**

| 列名 | 说明 | 必填 | 取值范围 | 示例 |
|------|------|------|----------|------|
| 名称 | 代理的名称 | 是 | - | 代理1 |
| 类型 | 代理类型 | 是 | HTTP/HTTPS/SOCKS4/SOCKS5 | HTTP |
| 主机 | 代理服务器地址 | 是 | - | 192.168.1.100 |
| 端口 | 代理服务器端口 | 是 | 1-65535 | 8080 |
| 用户名 | 认证用户名 | 否 | - | user1 |
| 密码 | 认证密码 | 否 | - | pass1 |
| 是否启用 | 启用状态 | 否 | TRUE/FALSE/1/0/YES/NO/Y/N | TRUE |

**特殊说明:**
- SOCKS4 代理不支持认证，用户名和密码会被忽略
- 重复名称或相同host:port组合的代理会被跳过
- 是否启用字段支持多种格式：TRUE/FALSE、1/0、YES/NO、Y/N（不区分大小写）

## 错误类型说明

| 错误类型 | 说明 |
|----------|------|
| validation_error | 请求参数验证错误 |
| parsing_error | 文件解析错误 |
| database_error | 数据库操作错误 |
| server_error | 服务器内部错误 |

## 完整使用流程

### 网络请求导入流程

```bash
# 1. 获取JWT Token
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

# 2. 下载模板
curl -X GET http://localhost:5000/api/network-requests/template \
  -H "Authorization: Bearer $TOKEN" \
  -o network_request_template.xlsx

# 3. 编辑模板文件（使用Excel编辑器）

# 4. 导入数据
curl -X POST http://localhost:5000/api/network-requests/batch-import \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@network_requests.xlsx"
```

### 代理池导入流程

```bash
# 1. 获取JWT Token
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

# 2. 下载模板
curl -X GET http://localhost:5000/api/proxy-pools/template \
  -H "Authorization: Bearer $TOKEN" \
  -o proxy_pool_template.xlsx

# 3. 编辑模板文件（使用Excel编辑器）

# 4. 导入数据
curl -X POST http://localhost:5000/api/proxy-pools/batch-import \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@proxy_pools.xlsx"
```

## 注意事项

1. **文件格式支持**: 仅支持 .xlsx 和 .xls 格式的Excel文件
2. **文件大小限制**: 建议单次导入不超过1000条记录
3. **数据验证**: 所有必填字段都会进行验证，格式错误的数据会被跳过
4. **重复数据处理**: 系统会自动检测并跳过重复数据
5. **事务安全**: 导入过程中如果发生错误会自动回滚，确保数据一致性
6. **错误报告**: 详细的错误信息会在响应中返回，便于问题定位