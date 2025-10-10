USE shengdi;

-- 检查并添加新字段
SET @exist_updated_at := (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'shengdi' AND TABLE_NAME = 'classic_novels' AND COLUMN_NAME = 'updated_at');
SET @exist_chapters_analyzed := (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'shengdi' AND TABLE_NAME = 'classic_novels' AND COLUMN_NAME = 'chapters_analyzed');
SET @exist_last_analyzed_at := (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'shengdi' AND TABLE_NAME = 'classic_novels' AND COLUMN_NAME = 'last_analyzed_at');

-- 添加 updated_at 字段
SET @sql_updated_at = IF(@exist_updated_at = 0,
    'ALTER TABLE classic_novels ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP',
    'SELECT "updated_at already exists" AS message');
PREPARE stmt FROM @sql_updated_at;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 添加 chapters_analyzed 字段
SET @sql_chapters_analyzed = IF(@exist_chapters_analyzed = 0,
    'ALTER TABLE classic_novels ADD COLUMN chapters_analyzed INT DEFAULT 0',
    'SELECT "chapters_analyzed already exists" AS message');
PREPARE stmt FROM @sql_chapters_analyzed;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 添加 last_analyzed_at 字段
SET @sql_last_analyzed_at = IF(@exist_last_analyzed_at = 0,
    'ALTER TABLE classic_novels ADD COLUMN last_analyzed_at DATETIME',
    'SELECT "last_analyzed_at already exists" AS message');
PREPARE stmt FROM @sql_last_analyzed_at;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 检查并删除旧字段
SET @exist_is_analyzed := (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'shengdi' AND TABLE_NAME = 'classic_novels' AND COLUMN_NAME = 'is_analyzed');
SET @exist_analyzed_at := (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'shengdi' AND TABLE_NAME = 'classic_novels' AND COLUMN_NAME = 'analyzed_at');

-- 删除 is_analyzed 字段
SET @sql_drop_is_analyzed = IF(@exist_is_analyzed > 0,
    'ALTER TABLE classic_novels DROP COLUMN is_analyzed',
    'SELECT "is_analyzed does not exist" AS message');
PREPARE stmt FROM @sql_drop_is_analyzed;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 删除 analyzed_at 字段
SET @sql_drop_analyzed_at = IF(@exist_analyzed_at > 0,
    'ALTER TABLE classic_novels DROP COLUMN analyzed_at',
    'SELECT "analyzed_at does not exist" AS message');
PREPARE stmt FROM @sql_drop_analyzed_at;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SELECT '✅ Database migration completed!' AS message;