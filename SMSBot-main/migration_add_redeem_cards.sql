-- 创建兑换卡表
CREATE TABLE IF NOT EXISTS redeem_cards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    card_code VARCHAR(32) NOT NULL UNIQUE,
    quota_amount INT NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    is_used BOOLEAN DEFAULT FALSE NOT NULL,
    used_by_user_id INT,
    used_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (used_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_card_code (card_code),
    INDEX idx_expires_at (expires_at),
    INDEX idx_is_used (is_used),
    INDEX idx_used_by_user_id (used_by_user_id)
);