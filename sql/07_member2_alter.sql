-- ============================================================
-- 07_member2_alter.sql —— 成员2 文旅资源域增量升级脚本
-- 用途：对「已建库、已有数据」的环境做增量升级，不重建表、不丢数据
-- 生成时间：2026-11-28（2026-11-28 二次修订：全脚本改为可重复执行）
--
-- ⚠️ 本脚本为什么改成「带守卫」的写法
--    02_create_tables.sql 已经把 status / lng / lat / coord_source / notice /
--    sys_setting 全部包含进去了。于是「空库按 01→07 顺序执行」会在第 1 条 ALTER 上
--    直接报 `Duplicate check constraint name 'chk_resource_status'`，
--    一键跑全部 sql 的人会被卡住，误以为脚本坏了。
--    现在每一条 ALTER 前都用 information_schema 判断「这一列/索引/约束是不是已经存在」，
--    存在就跳过、不存在才执行 —— 无论空库还是旧库，从头到尾跑一遍都不会报错。
--
-- 本次升级内容（对应「兼容并轨」方案 A）：
--    1. 三张表新增 status 状态机字段
--    2. 名额/时间 CHECK 约束（从数据库层杜绝脏数据）
--    3. (resource_name, region_id) 唯一键
--    4. 补 3 个索引
--    5. 公开视图升级 + 新增活动公开视图
--    6. 资源坐标 / 评价点赞 / 公告表 / 系统配置表
--
-- 执行前建议备份：
--    mysqldump -uroot -p --default-character-set=utf8mb4 \
--      --single-transaction zhuhai_tourism_db > backup_before_member2.sql
-- ============================================================

USE zhuhai_tourism_db;

-- ------------------------------------------------------------
-- 1. tourism_resource：新增 status + 唯一键 + 状态 CHECK
-- ------------------------------------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tourism_resource' AND COLUMN_NAME = 'status');
SET @sql := IF(@c = 0,
    'ALTER TABLE tourism_resource
        ADD COLUMN status TINYINT NOT NULL DEFAULT 1 COMMENT ''资源状态：0下架 1正常开放 2维护中'' AFTER review_count,
        ADD CONSTRAINT chk_resource_status CHECK (status IN (0,1,2)),
        ADD KEY idx_resource_status (status)',
    'SELECT ''skip: tourism_resource.status 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 唯一键：执行前先查重，有重复会失败（下面这条 SELECT 可手工确认）
-- SELECT resource_name, region_id, COUNT(*) c FROM tourism_resource
--  WHERE is_deleted=0 GROUP BY resource_name, region_id HAVING c>1;
SET @c := (SELECT COUNT(*) FROM information_schema.STATISTICS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tourism_resource'
             AND INDEX_NAME = 'uk_resource_name_region');
SET @sql := IF(@c = 0,
    'ALTER TABLE tourism_resource ADD UNIQUE KEY uk_resource_name_region (resource_name, region_id)',
    'SELECT ''skip: uk_resource_name_region 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ------------------------------------------------------------
-- 2. open_slot：新增 status + 名额 CHECK
-- ------------------------------------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'open_slot' AND COLUMN_NAME = 'status');
SET @sql := IF(@c = 0,
    'ALTER TABLE open_slot
        ADD COLUMN status TINYINT NOT NULL DEFAULT 1 COMMENT ''时段状态：0关闭 1开放'' AFTER remaining_quota,
        ADD CONSTRAINT chk_slot_status CHECK (status IN (0,1)),
        ADD CONSTRAINT chk_slot_quota  CHECK (remaining_quota >= 0 AND remaining_quota <= total_quota)',
    'SELECT ''skip: open_slot.status 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ------------------------------------------------------------
-- 3. tourism_activity：新增 status + 时间 CHECK
-- ------------------------------------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tourism_activity' AND COLUMN_NAME = 'status');
SET @sql := IF(@c = 0,
    'ALTER TABLE tourism_activity
        ADD COLUMN status TINYINT NOT NULL DEFAULT 1 COMMENT ''活动状态：0草稿 1已发布 2已结束 3已取消'' AFTER remaining_quota,
        ADD CONSTRAINT chk_activity_status CHECK (status IN (0,1,2,3)),
        ADD CONSTRAINT chk_activity_time   CHECK (end_time > start_time),
        ADD KEY idx_activity_status (status)',
    'SELECT ''skip: tourism_activity.status 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ------------------------------------------------------------
-- 4. 索引补充
-- ------------------------------------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.STATISTICS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'open_slot'
             AND INDEX_NAME = 'idx_open_slot_visit_date');
SET @sql := IF(@c = 0,
    'CREATE INDEX idx_open_slot_visit_date ON open_slot(visit_date)',
    'SELECT ''skip: idx_open_slot_visit_date 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ------------------------------------------------------------
-- 5. 视图升级
--    v_resource_public：补 description / cover_image / review_count / status，
--    并只暴露 status=1（正常开放）的资源；保留 ticket_price 供游客端展示票价。
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_resource_public AS
SELECT
    resource_id, resource_name, category_id, region_id, address,
    description, cover_image, avg_score, review_count, ticket_price, status
FROM tourism_resource
WHERE is_deleted = 0
  AND status = 1;

-- 新增：活动公开视图，隔离草稿(0)与已取消(3)
CREATE OR REPLACE VIEW v_activity_public AS
SELECT
    activity_id, activity_name, resource_id, activity_desc,
    start_time, end_time, total_quota, remaining_quota, status
FROM tourism_activity
WHERE is_deleted = 0
  AND status = 1;

-- ------------------------------------------------------------
-- 6. 数据扩充
--    直接复用 05_insert_test_data.sql 的语句，此处不重复，避免两处维护。
-- ------------------------------------------------------------

-- ------------------------------------------------------------
-- 7. 升级后自查
-- ------------------------------------------------------------
-- 三张表结构确认
-- SHOW CREATE TABLE tourism_resource;
-- SHOW CREATE TABLE open_slot;
-- SHOW CREATE TABLE tourism_activity;
--
-- 状态列与默认值
-- SELECT TABLE_NAME, COLUMN_NAME, COLUMN_DEFAULT
--   FROM information_schema.COLUMNS
--  WHERE TABLE_SCHEMA='zhuhai_tourism_db'
--    AND COLUMN_NAME='status';
--
-- 约束生效验证（下面两条应报 3819 CHECK 约束错误）
-- UPDATE open_slot SET remaining_quota = total_quota + 1 WHERE slot_id = 1;
-- UPDATE tourism_resource SET status = 9 WHERE resource_id = 1;
--
-- 依赖表数据未受影响（应与升级前一致）
-- SELECT (SELECT COUNT(*) FROM reservation)          AS reservation_cnt,
--        (SELECT COUNT(*) FROM visit_record)         AS visit_cnt,
--        (SELECT COUNT(*) FROM review)               AS review_cnt,
--        (SELECT COUNT(*) FROM verification_record)  AS verify_cnt;

-- ============================================================
-- 8. 收尾补充（2026-11-28）：坐标 / 点赞 / 公告 / 系统配置
--    目的：把前端适配层里「仅前端生效」的几项改为真正落库
-- ============================================================

-- 8.1 资源坐标：前端地图打点需要真实经纬度
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'tourism_resource' AND COLUMN_NAME = 'lng');
SET @sql := IF(@c = 0,
    'ALTER TABLE tourism_resource
        ADD COLUMN lng DECIMAL(10,6) DEFAULT NULL COMMENT ''经度WGS-84'' AFTER address,
        ADD COLUMN lat DECIMAL(10,6) DEFAULT NULL COMMENT ''纬度WGS-84'' AFTER lng,
        ADD COLUMN coord_source VARCHAR(20) DEFAULT NULL COMMENT ''坐标来源：腾讯地图POI/维基百科/管理员校准/待补录'' AFTER lat',
    'SELECT ''skip: tourism_resource.lng 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 8.2 评价点赞数
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'review' AND COLUMN_NAME = 'like_count');
SET @sql := IF(@c = 0,
    'ALTER TABLE review ADD COLUMN like_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT ''点赞数'' AFTER content',
    'SELECT ''skip: review.like_count 已存在'' AS note');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 8.3 系统公告表
CREATE TABLE IF NOT EXISTS notice (
    notice_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '公告ID',
    title VARCHAR(100) NOT NULL COMMENT '公告标题',
    body TEXT DEFAULT NULL COMMENT '公告正文',
    publish_date DATE NOT NULL COMMENT '发布日期',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1发布 0下架',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(notice_id),
    KEY idx_notice_publish_date(publish_date),
    CONSTRAINT chk_notice_status CHECK (status IN (0,1))
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统公告表';

-- 8.4 系统配置表（键值对）
CREATE TABLE IF NOT EXISTS sys_setting (
    setting_key VARCHAR(50) NOT NULL COMMENT '配置键',
    setting_value VARCHAR(255) NOT NULL COMMENT '配置值',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY(setting_key)
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统配置表（键值对）';

-- 8.5 数据填充见 05_insert_test_data.sql，此处不重复。
--
-- 自查：
-- SELECT COUNT(*) FROM tourism_resource WHERE lng IS NOT NULL;
-- SELECT notice_id,title,publish_date FROM notice;
-- SELECT * FROM sys_setting;
