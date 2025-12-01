-- ============================================
-- 用户认证和AI配置隔离 - 数据库迁移脚本
-- ============================================
-- 执行时间: 2025-11-28
-- 说明: 添加用户密码字段和AI配置表，支持用户权限隔离

-- ============================================
-- 1. 修改users表，添加认证相关字段
-- ============================================

-- 添加密码哈希字段
ALTER TABLE users 
ADD COLUMN password_hash VARCHAR(255) NOT NULL DEFAULT '' 
COMMENT '加密后的密码';

-- 添加账号状态字段
ALTER TABLE users 
ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE 
COMMENT '账号状态';

-- ============================================
-- 2. 创建用户AI配置表
-- ============================================

CREATE TABLE IF NOT EXISTS user_ai_configs (
    config_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '配置ID',
    user_id INT NOT NULL COMMENT '用户ID',
    provider VARCHAR(50) NOT NULL COMMENT 'AI提供商: openai, dashscope, wenxin',
    api_key VARCHAR(500) NOT NULL COMMENT 'API密钥（加密存储）',
    api_base_url VARCHAR(255) DEFAULT NULL COMMENT '自定义API地址',
    model_name VARCHAR(100) NOT NULL COMMENT '使用的模型名称',
    is_active BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否为当前使用的配置',
    config_name VARCHAR(100) DEFAULT NULL COMMENT '配置名称（用户自定义）',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    -- 外键约束
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    
    -- 索引
    INDEX idx_user_id (user_id),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci 
COMMENT='用户AI配置表';

-- ============================================
-- 3. 数据迁移和初始化（可选）
-- ============================================

-- 如果现有用户需要设置默认密码，可以执行以下语句
-- 注意：这里的密码哈希是 'password123' 的bcrypt哈希值
-- 生产环境请让用户自己设置密码或通过注册流程创建账号
-- UPDATE users 
-- SET password_hash = '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5jtRq/d7.uo5i'
-- WHERE password_hash = '';

-- ============================================
-- 4. 验证迁移结果
-- ============================================

-- 查看users表结构
-- DESCRIBE users;

-- 查看user_ai_configs表结构
-- DESCRIBE user_ai_configs;

-- 查看现有用户数据
-- SELECT user_id, username, email, is_active, created_at FROM users;

-- ============================================
-- 回滚脚本（如需回滚，请谨慎执行）
-- ============================================

-- -- 删除user_ai_configs表
-- DROP TABLE IF EXISTS user_ai_configs;
-- 
-- -- 删除users表新增的字段
-- ALTER TABLE users DROP COLUMN password_hash;
-- ALTER TABLE users DROP COLUMN is_active;

-- ============================================
-- 注意事项
-- ============================================
-- 1. 执行前请备份数据库
-- 2. password_hash字段设置了DEFAULT ''，确保兼容性
-- 3. 现有用户需要通过管理后台或API设置密码
-- 4. 用户需要在用户中心配置AI模型才能使用AI功能
-- 5. 生产环境建议使用更安全的密钥存储方式

