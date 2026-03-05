-- 数据库迁移脚本：添加 last_response 字段到 network_requests 表
-- 运行前请确保已连接到 smsbot 数据库

USE smsbot;

-- 添加 last_response 字段
ALTER TABLE network_requests
ADD COLUMN last_response TEXT AFTER raw_data;

-- 验证字段添加成功
DESCRIBE network_requests;