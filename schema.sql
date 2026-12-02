-- Run this script in MySQL Workbench or phpMyAdmin.
CREATE DATABASE IF NOT EXISTS polylingo CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE polylingo;

CREATE TABLE IF NOT EXISTS conversations (
    conversation_id VARCHAR(64) PRIMARY KEY,
    language_code VARCHAR(12) NOT NULL DEFAULT 'auto',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS messages (
    message_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    conversation_id VARCHAR(64) NOT NULL,
    role ENUM('user','assistant') NOT NULL,
    message_text MEDIUMTEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_messages_conversation (conversation_id, message_id),
    CONSTRAINT fk_messages_conversation FOREIGN KEY (conversation_id)
        REFERENCES conversations(conversation_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS evaluation_runs (
    evaluation_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    dataset_name VARCHAR(160) NOT NULL,
    algorithm VARCHAR(160) NOT NULL,
    accuracy DECIMAL(7,4) NOT NULL,
    precision_score DECIMAL(7,4) NOT NULL,
    recall_score DECIMAL(7,4) NOT NULL,
    f1_score DECIMAL(7,4) NOT NULL,
    train_samples INT NOT NULL,
    test_samples INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
