# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Setup

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Run the application:**
```bash
python app.py
```

**Initialize database (first time setup):**
```bash
# Either use the SQL script directly with MySQL:
mysql -u root -p < init_database.sql

# Or use the API endpoint after starting the app (requires authentication):
curl -X POST http://localhost:5000/api/init-db \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Authentication:**
```bash
# Get JWT token for API access:
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}'

# Use token in subsequent API calls:
curl -X GET http://localhost:5000/api/bots \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Database migrations:**
```bash
# Apply database schema changes:
mysql -u root -p smsbot < migration_add_last_response.sql
mysql -u root -p smsbot < migration_add_enabled_field.sql
mysql -u root -p smsbot < migration_add_user_quota.sql
mysql -u root -p smsbot < migration_add_redeem_cards.sql
mysql -u root -p smsbot < migration_add_scripts.sql
```

**Test API endpoints:**
```bash
# Get JWT token first
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "caixukun", "password": "caixukunbieganmao"}' \
  | jq -r '.token')

# Get all bots
curl -H "Authorization: Bearer $TOKEN" http://localhost:5000/api/bots

# Start a bot
curl -X POST -H "Authorization: Bearer $TOKEN" http://localhost:5000/api/bot-management/start/1

# Send test network requests
curl -X POST -H "Authorization: Bearer $TOKEN" http://localhost:5000/api/network-requests/send-all

# Test redeem card system
curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  http://localhost:5000/api/redeem-cards/batch-generate \
  -d '{"count": 5, "quota_amount": 100, "expires_days": 30}'

# Test user quota management
curl -H "Authorization: Bearer $TOKEN" http://localhost:5000/api/users/quota-stats

# Test script management with txt parameter
curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  http://localhost:5000/api/scripts \
  -d '{"name": "测试脚本", "content": "print(\"Hello {{txt}}\")"}'

curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  http://localhost:5000/api/scripts/1/execute \
  -d '{"txt": "18118181111"}'

curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  http://localhost:5000/api/scripts/execute-all \
  -d '{"txt": "18118181111"}'
```

## Architecture Overview

This is a Flask-based REST API application for managing Telegram bots and automated network request processing with proxy support.

### Core Components

**Flask Application (`app.py`):**
- Main entry point with database configuration
- MySQL database connection (smsbot database)
- API blueprint registration
- Runs on http://localhost:5000 with debug mode

**Database Models (`models/models.py`):**
- **NetworkRequest**: Stores HTTP request data with raw request format and response tracking
- **TGBot**: Telegram bot configurations (token, name, description, active status)
- **User**: Telegram user information (telegram_id, username, profile data, quota)
- **ChatRecord**: Chat history between users and bots with foreign key relationships
- **ProxyPool**: Proxy configuration with performance metrics and connection tracking
- **RedeemCard**: Redeemable cards for quota top-ups with expiration and usage tracking
- **Script**: Python scripts with content, availability, enablement status, and execution output tracking

**API Modules (`api/`):**
- Modular blueprint structure for different resource types
- `auth.py`: JWT-based authentication with hardcoded credentials (caixukun/caixukunbieganmao)
- `network_requests.py`: HTTP request management and batch execution
- `bots.py`: Bot CRUD operations and configuration management
- `users.py`: User management, Telegram user data, and quota operations
- `chat_records.py`: Chat history with filtering by user/bot
- `bot_management.py`: Bot runtime control (start/stop operations)
- `proxy_pools.py`: Proxy configuration and performance tracking
- `redeem_cards.py`: Redeemable card generation, validation, and redemption system
- `scripts.py`: Python script management, CRUD operations, and execution control

**Bot Management SDK (`sdk/`):**
- `bot_manager.py`: Core Telegram bot lifecycle management with async message handling
- `request_sender.py`: HTTP request processing with placeholder replacement and proxy support
- `script_executor.py`: Secure Python script execution with restricted environment and output capture

### Key Architecture Patterns

**Database Relations:**
- Users and TGBots have one-to-many relationship with ChatRecords
- Foreign key constraints ensure data integrity with CASCADE deletes
- All models include created_at/updated_at timestamps for audit trails
- ProxyPool tracks performance metrics (success_count, failure_count, response_time)

**Bot Runtime Management:**
- Bots run in separate daemon threads using python-telegram-bot library
- Each bot instance stored in global `running_bots` dictionary with thread management
- Async message handling with database operations in thread executor
- Automatic user registration and chat record persistence on first interaction
- Special handling for 11-digit phone numbers triggering network request batches
- User quota system: each bot-triggered phone number request consumes 1 user quota
- Bot commands: `/start` (greeting), `/send` (manual trigger), `/quota` (check remaining quota), `/run` (execute all scripts)

**Request Processing Pipeline:**
- Raw HTTP request storage with placeholder support (`{{txt}}`)
- Placeholder replacement for phone numbers and dynamic data
- Batch execution with success/failure tracking
- Response persistence and is_alive status updates
- Proxy rotation and performance monitoring

**API Design:**
- RESTful endpoints with consistent JSON responses
- All API endpoints (except auth) require JWT authentication via Authorization header
- Structured error handling with error types and rollback support
- Support for filtering (chat records by user_id/bot_id, proxies by type/status)
- Bulk operations for network requests and bot management

## Database Configuration

Default MySQL connection: `mysql://root:root@localhost/smsbot`
Database schema includes indexes for performance optimization on frequently queried fields.
Ensure MySQL server is running and accessible before starting the application.

**Authentication Credentials:**
- Username: `caixukun`
- Password: `caixukunbieganmao`
- JWT tokens expire after 24 hours

**Important Security Note:**
The application uses hardcoded credentials and JWT secret key in production code. In a production environment, these should be moved to environment variables or secure configuration management.

## Special Features

**Network Request Processing:**
- HTTP request templates stored as raw data with placeholder support
- Three execution modes: by ID with placeholder, random batch, or all requests
- Automatic success/failure tracking and response storage
- Integration with Telegram bots for user-triggered request execution

**Proxy Management:**
- Support for HTTP, HTTPS, SOCKS4, SOCKS5 proxy types
- Performance tracking with success rates and response times
- Connection validation and health monitoring

**Telegram Bot Integration:**
- Multi-bot support with individual thread management
- Phone number detection for automated network request triggers
- Chat history persistence with user and bot message tracking
- Command handling for `/start`, `/send`, `/quota`, and `/run` operations
- User quota enforcement: Web API requests unlimited, bot requests consume quota
- Script execution via `/run txt_param` command with placeholder replacement

**Redeem Card System:**
- Generate redeemable cards with custom quota amounts and expiration dates
- Secure card code generation with uniqueness constraints
- Batch generation and management through admin API
- Telegram bot integration for user card redemption
- Automatic quota top-up upon successful redemption

**Script Management System:**
- Python script storage and version control with content tracking
- Dual-layer availability control: is_available (system-level) and enabled (user-level)
- Secure script execution in restricted Python environment with limited builtins
- Output capture and persistence for execution history
- Single script execution and batch execution of all enabled scripts
- Syntax validation before script storage and execution timeout protection
- {{txt}} placeholder replacement system: all script executions require txt parameter
- Telegram bot integration: `/run txt_param` executes all enabled scripts with placeholder replacement