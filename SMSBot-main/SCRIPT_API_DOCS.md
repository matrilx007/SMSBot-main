# 脚本管理API文档

本文档描述了Python脚本管理系统的所有API接口，包含脚本的创建、查看、修改、删除和执行功能。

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

## 脚本管理接口

### 1. 获取脚本列表

**接口:** `GET /api/scripts`

**描述:** 分页获取脚本列表，支持过滤条件

**查询参数:**
- `enabled` (可选): 过滤启用/禁用的脚本 (true/false)
- `is_available` (可选): 过滤可用/不可用的脚本 (true/false)
- `page` (可选): 页码，默认为1
- `per_page` (可选): 每页数量，默认为20，最大100

**请求示例:**
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:5000/api/scripts?enabled=true&page=1&per_page=10"
```

**响应格式:**
```json
{
  "success": true,
  "scripts": [
    {
      "id": 1,
      "name": "测试脚本",
      "content": "print('Hello World')",
      "is_available": true,
      "enabled": true,
      "last_output": "Hello World\n",
      "created_at": "2024-01-21T10:00:00",
      "updated_at": "2024-01-21T10:30:00"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 10,
    "total": 1,
    "pages": 1,
    "has_prev": false,
    "has_next": false
  }
}
```

### 2. 获取单个脚本详情

**接口:** `GET /api/scripts/{script_id}`

**描述:** 获取指定脚本的详细信息

**路径参数:**
- `script_id`: 脚本ID（整数）

**请求示例:**
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/scripts/1
```

**响应格式:**
```json
{
  "success": true,
  "script": {
    "id": 1,
    "name": "测试脚本",
    "content": "print('Hello World')",
    "is_available": true,
    "enabled": true,
    "last_output": "Hello World\n",
    "created_at": "2024-01-21T10:00:00",
    "updated_at": "2024-01-21T10:30:00"
  }
}
```

### 3. 创建新脚本

**接口:** `POST /api/scripts`

**描述:** 创建一个新的Python脚本

**请求参数:**
```json
{
  "name": "脚本名称",           // 必需，字符串，唯一
  "content": "Python脚本内容",  // 必需，字符串
  "is_available": true,        // 可选，布尔值，默认true
  "enabled": true              // 可选，布尔值，默认true
}
```

**请求示例:**
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "测试脚本",
    "content": "print(\"Hello World\")",
    "is_available": true,
    "enabled": true
  }' \
  http://localhost:5000/api/scripts
```

**响应格式:**
```json
{
  "success": true,
  "message": "脚本创建成功",
  "script": {
    "id": 1,
    "name": "测试脚本",
    "content": "print('Hello World')",
    "is_available": true,
    "enabled": true,
    "last_output": null,
    "created_at": "2024-01-21T10:00:00",
    "updated_at": "2024-01-21T10:00:00"
  }
}
```

### 4. 更新脚本

**接口:** `PUT /api/scripts/{script_id}`

**描述:** 更新指定脚本的信息

**路径参数:**
- `script_id`: 脚本ID（整数）

**请求参数:**
```json
{
  "name": "新的脚本名称",       // 可选，字符串
  "content": "新的脚本内容",    // 可选，字符串
  "is_available": false,       // 可选，布尔值
  "enabled": false            // 可选，布尔值
}
```

**请求示例:**
```bash
curl -X PUT -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "更新后的脚本",
    "content": "print(\"Updated script\")",
    "enabled": false
  }' \
  http://localhost:5000/api/scripts/1
```

**响应格式:**
```json
{
  "success": true,
  "message": "脚本更新成功",
  "script": {
    "id": 1,
    "name": "更新后的脚本",
    "content": "print('Updated script')",
    "is_available": true,
    "enabled": false,
    "last_output": "Hello World\n",
    "created_at": "2024-01-21T10:00:00",
    "updated_at": "2024-01-21T11:00:00"
  }
}
```

### 5. 删除脚本

**接口:** `DELETE /api/scripts/{script_id}`

**描述:** 删除指定的脚本

**路径参数:**
- `script_id`: 脚本ID（整数）

**请求示例:**
```bash
curl -X DELETE -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/scripts/1
```

**响应格式:**
```json
{
  "success": true,
  "message": "脚本删除成功"
}
```

## 脚本执行接口

### 6. 执行单个脚本

**接口:** `POST /api/scripts/{script_id}/execute`

**描述:** 执行指定的Python脚本，需要提供txt参数

**路径参数:**
- `script_id`: 脚本ID（整数）

**请求参数:**
```json
{
  "txt": "要替换{{txt}}占位符的参数"  // 必需，字符串
}
```

**请求示例:**
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"txt": "18118181111"}' \
  http://localhost:5000/api/scripts/1/execute
```

**成功响应格式:**
```json
{
  "success": true,
  "message": "脚本执行成功",
  "output": "Hello World\n",
  "txt_param": "18118181111",
  "script": {
    "id": 1,
    "name": "测试脚本",
    "last_output": "Hello World\n"
  }
}
```

**失败响应格式:**
```json
{
  "success": false,
  "error": "execution_failed",
  "message": "脚本执行失败",
  "error_detail": "NameError: name 'undefined_var' is not defined",
  "txt_param": "18118181111"
}
```

### 7. 批量执行所有脚本

**接口:** `POST /api/scripts/execute-all`

**描述:** 执行所有可用且启用的脚本，需要提供txt参数

**请求参数:**
```json
{
  "txt": "要替换{{txt}}占位符的参数"  // 必需，字符串
}
```

**请求示例:**
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"txt": "18118181111"}' \
  http://localhost:5000/api/scripts/execute-all
```

**响应格式:**
```json
{
  "success": true,
  "message": "批量执行完成，共执行 2 个脚本",
  "txt_param": "18118181111",
  "results": [
    {
      "script": {
        "id": 1,
        "name": "脚本1",
        "enabled": true,
        "is_available": true
      },
      "execution": {
        "success": true,
        "output": "Script 1 output with 18118181111\n",
        "error": "",
        "txt_param": "18118181111",
        "executed_at": "2024-01-21T12:00:00"
      }
    },
    {
      "script": {
        "id": 2,
        "name": "脚本2",
        "enabled": true,
        "is_available": true
      },
      "execution": {
        "success": false,
        "output": "",
        "error": "SyntaxError: invalid syntax",
        "txt_param": "18118181111",
        "executed_at": "2024-01-21T12:00:01"
      }
    }
  ]
}
```

## 错误响应格式

### 常见错误类型

- **script_not_found** (404): 脚本不存在
- **invalid_data** (400): 请求数据无效
- **missing_name** (400): 脚本名称不能为空
- **missing_content** (400): 脚本内容不能为空
- **missing_txt_param** (400): txt参数为必需参数
- **name_exists** (400): 脚本名称已存在
- **script_not_executable** (400): 脚本不可执行
- **execution_failed** (400): 脚本执行失败
- **database_error** (500): 数据库操作失败
- **internal_error** (500): 内部服务器错误

### 错误响应示例

```json
{
  "success": false,
  "error": "script_not_found",
  "message": "脚本未找到"
}
```

## 脚本执行安全性

### {{txt}}占位符替换

所有脚本执行都需要提供txt参数，脚本中的`{{txt}}`占位符会被替换为提供的txt参数值。

**示例:**
- 脚本内容: `print("Phone number: {{txt}}")`
- txt参数: `"18118181111"`
- 执行前替换: `print("Phone number: 18118181111")`

### 执行环境限制

脚本执行在受限的Python环境中运行，具有以下安全措施：

1. **允许的内置函数**: print, len, str, int, float, bool, list, dict, tuple, set, range, enumerate, zip, map, filter, sorted, sum, min, max, abs, round, isinstance, hasattr, getattr, setattr, type

2. **允许的模块**: datetime, json, math, random, re, urllib, requests

3. **执行超时**: 5分钟

4. **输出捕获**: 自动捕获标准输出和标准错误

### 语法验证

创建和更新脚本时会进行语法检查，确保Python代码语法正确。

## 使用示例

### 完整的脚本管理流程

```bash
# 1. 获取JWT Token
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

# 2. 创建脚本（包含{{txt}}占位符）
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "数据处理脚本",
    "content": "import datetime\nprint(f\"\u5f53\u524d\u65f6\u95f4: {datetime.datetime.now()}\")\nprint(f\"\u63a5\u6536\u5230\u7684txt\u53c2\u6570: {{txt}}\")\nprint(f\"\u53c2\u6570\u957f\u5ea6: {len(\"{{txt}}\")}\")"
  }' \
  http://localhost:5000/api/scripts

# 3. 获取脚本列表
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/scripts

# 4. 执行脚本（提供txt参数）
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"txt": "18118181111"}' \
  http://localhost:5000/api/scripts/1/execute

# 5. 批量执行所有脚本（提供txt参数）
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"txt": "18118181111"}' \
  http://localhost:5000/api/scripts/execute-all
```

## Telegram Bot 集成

在Telegram Bot中，用户可以使用`/run`命令来执行所有脚本：

```
/run 18118181111
```

这会执行所有启用的脚本，并将`18118181111`作为txt参数替换脚本中的`{{txt}}`占位符。