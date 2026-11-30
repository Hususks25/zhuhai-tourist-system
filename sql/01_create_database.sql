-- =============================================
-- 01 创建数据库
-- 数据库名：zhuhai_tourism_db
-- 字符集 utf8mb4，排序规则 utf8mb4_unicode_ci
-- =============================================
DROP DATABASE IF EXISTS zhuhai_tourism_db;
CREATE DATABASE zhuhai_tourism_db
DEFAULT CHARACTER SET utf8mb4
DEFAULT COLLATE utf8mb4_unicode_ci;

USE zhuhai_tourism_db;
-- 提示：执行完本脚本，继续执行02_create_tables.sql
