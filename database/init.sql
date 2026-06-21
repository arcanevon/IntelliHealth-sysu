-- ============================================================
-- AI个性化私人健康管理系统 — MySQL 建表脚本
-- 版本: v1.0
-- 日期: 2026-05-26
-- 说明: 生产环境使用 MySQL 8.0+，开发环境可用 SQLite（由 ORM 自动建表）
-- ============================================================

CREATE DATABASE IF NOT EXISTS health_manager
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE health_manager;

-- -----------------------------------------------------------
-- 1. 用户表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    email           VARCHAR(255)    NOT NULL UNIQUE,
    username        VARCHAR(64)     NOT NULL UNIQUE,
    hashed_password VARCHAR(255)    NOT NULL,
    full_name       VARCHAR(64)     DEFAULT NULL,
    gender          VARCHAR(16)     DEFAULT NULL,
    age             INT             DEFAULT NULL,
    height_cm       FLOAT           DEFAULT NULL,
    medical_notes   TEXT            DEFAULT NULL,
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_users_email    (email),
    INDEX idx_users_username (username)
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 2. 健康数据表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS health_data (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT             NOT NULL,
    data_type       VARCHAR(64)     NOT NULL,
    value           FLOAT           NOT NULL,
    unit            VARCHAR(32)     DEFAULT NULL,
    record_time     DATETIME        NOT NULL,
    source          VARCHAR(32)     NOT NULL DEFAULT 'manual',
    note            TEXT            DEFAULT NULL,
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_health_data_user_id   (user_id),
    INDEX idx_health_data_type      (data_type),
    INDEX idx_health_data_time      (record_time),

    CONSTRAINT fk_health_data_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 3. 健康洞察快照表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS health_insights (
    id                 INT AUTO_INCREMENT PRIMARY KEY,
    user_id            INT             NOT NULL,
    period_days        INT             NOT NULL DEFAULT 7,
    data_fingerprint   VARCHAR(64)     NOT NULL,
    summary            TEXT            NOT NULL,
    metrics_json       TEXT            NOT NULL,
    generation_source  VARCHAR(16)     NOT NULL DEFAULT 'unknown',
    model_name         VARCHAR(64)     DEFAULT NULL,
    degraded_reason    VARCHAR(32)     DEFAULT NULL,
    data_cutoff_at     DATETIME        NOT NULL,
    created_at         DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_health_insights_user_id (user_id),
    INDEX idx_health_insights_fingerprint (data_fingerprint),

    CONSTRAINT fk_health_insights_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 4. 健康计划表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS health_plans (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT             NOT NULL,
    title           VARCHAR(128)    NOT NULL DEFAULT '个性化健康计划',
    summary         VARCHAR(512)    DEFAULT NULL,
    plan_content    TEXT            NOT NULL,
    diet_advice     TEXT            DEFAULT NULL,
    exercise_plan   TEXT            DEFAULT NULL,
    sleep_plan      TEXT            DEFAULT NULL,
    generation_source VARCHAR(16)   NOT NULL DEFAULT 'unknown',
    model_name      VARCHAR(64)     DEFAULT NULL,
    degraded_reason VARCHAR(32)     DEFAULT NULL,
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_health_plans_user_id  (user_id),

    CONSTRAINT fk_health_plans_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 5. 健康任务表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS health_tasks (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    plan_id         INT             NOT NULL,
    task_name       VARCHAR(128)    NOT NULL,
    task_type       VARCHAR(32)     NOT NULL,
    description     VARCHAR(512)    DEFAULT NULL,
    status          VARCHAR(32)     NOT NULL DEFAULT 'pending',
    due_date        DATE            DEFAULT NULL,
    completed_at    DATETIME        DEFAULT NULL,

    INDEX idx_health_tasks_plan_id  (plan_id),

    CONSTRAINT fk_health_tasks_plan
        FOREIGN KEY (plan_id) REFERENCES health_plans(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 6. 问答会话表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_sessions (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT             NOT NULL,
    title           VARCHAR(128)    NOT NULL DEFAULT '健康咨询',
    status          VARCHAR(32)     NOT NULL DEFAULT 'active',
    start_time      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_chat_sessions_user_id (user_id),

    CONSTRAINT fk_chat_sessions_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 7. 问答消息表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_messages (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    session_id      INT             NOT NULL,
    role            VARCHAR(16)     NOT NULL,
    content         TEXT            NOT NULL,
    source          VARCHAR(16)     NOT NULL DEFAULT 'unknown',
    timestamp       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_chat_messages_session_id (session_id),

    CONSTRAINT fk_chat_messages_session
        FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------
-- 8. 报警记录表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS alert_records (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT             NOT NULL,
    health_data_id  INT             DEFAULT NULL,
    alert_type      VARCHAR(64)     NOT NULL,
    alert_level     VARCHAR(16)     NOT NULL DEFAULT 'warning',
    message         TEXT            NOT NULL,
    data_type       VARCHAR(64)     DEFAULT NULL,
    data_value      FLOAT           DEFAULT NULL,
    is_read         TINYINT(1)      NOT NULL DEFAULT 0,
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_alert_records_user_id  (user_id),
    UNIQUE INDEX uq_alert_records_health_data_id (health_data_id),
    INDEX idx_alert_records_type     (alert_type),
    INDEX idx_alert_records_is_read  (is_read),

    CONSTRAINT fk_alert_records_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_alert_records_health_data
        FOREIGN KEY (health_data_id) REFERENCES health_data(id) ON DELETE CASCADE
) ENGINE=InnoDB;
