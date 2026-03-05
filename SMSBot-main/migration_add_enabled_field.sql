-- 为代理池表添加enabled字段
-- Migration: Add enabled field to proxy_pools table
-- Date: 2026-01-08

USE smsbot;

-- 添加enabled字段，默认值为TRUE
ALTER TABLE proxy_pools ADD COLUMN enabled BOOLEAN DEFAULT TRUE AFTER password;

-- 更新现有记录，将enabled字段设置为TRUE
UPDATE proxy_pools SET enabled = TRUE WHERE enabled IS NULL;

-- 添加索引以提高查询性能
CREATE INDEX idx_proxy_pools_enabled ON proxy_pools(enabled);

-- 添加复合索引，优化启用且活跃的代理查询
CREATE INDEX idx_proxy_pools_enabled_active ON proxy_pools(enabled, is_active);

-- 显示当前表结构
DESCRIBE proxy_pools;