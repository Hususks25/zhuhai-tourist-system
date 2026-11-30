-- ============================================================
-- 文件：06_security_grants.sql
-- 功能：数据库DAC自主访问控制，创建四类业务数据库账号，最小权限原则
-- 执行前置：02建表、03创建视图、04索引、05测试数据全部执行完毕
-- ============================================================
-- 1. 创建4个业务数据库用户
CREATE USER IF NOT EXISTS 'visitor_user'@'localhost'  IDENTIFIED BY 'V1sitor@2026';
CREATE USER IF NOT EXISTS 'merchant_user'@'localhost' IDENTIFIED BY 'M1rchant@2026';
CREATE USER IF NOT EXISTS 'staff_user'@'localhost'   IDENTIFIED BY 'St@ffUser2026';
CREATE USER IF NOT EXISTS 'admin_user'@'localhost'   IDENTIFIED BY 'Adm1n@Super2026';

-- ------------------------------
-- 角色1：visitor_user 游客账号
-- ------------------------------
GRANT SELECT ON zhuhai_tourism_db.v_resource_public TO 'visitor_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_review_public TO 'visitor_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_visitor_public TO 'visitor_user'@'localhost';

GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.reservation TO 'visitor_user'@'localhost';
GRANT SELECT,INSERT ON zhuhai_tourism_db.review TO 'visitor_user'@'localhost';
GRANT SELECT,INSERT ON zhuhai_tourism_db.review_image TO 'visitor_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.complaint TO 'visitor_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.open_slot TO 'visitor_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.visit_record TO 'visitor_user'@'localhost';

-- ✅已删除多余REVOKE：没有GRANT过的权限不需要回收

-- ------------------------------
-- 角色2：merchant_user 文旅商户
-- ------------------------------
GRANT SELECT ON zhuhai_tourism_db.v_merchant_visible TO 'merchant_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_resource_public TO 'merchant_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_review_public TO 'merchant_user'@'localhost';

GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.review_reply TO 'merchant_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.complaint TO 'merchant_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.tourism_resource TO 'merchant_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.review TO 'merchant_user'@'localhost';

-- ✅已删除多余REVOKE

-- ------------------------------
-- 角色3：staff_user 景区工作人员
-- ------------------------------
GRANT SELECT ON zhuhai_tourism_db.v_resource_public TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_review_public TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_merchant_visible TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_region_flow TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_hot_spot TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_reservation TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_satisfaction TO 'staff_user'@'localhost';

GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.verification_record TO 'staff_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.visit_record TO 'staff_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.review_reply TO 'staff_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.complaint TO 'staff_user'@'localhost';
GRANT SELECT,INSERT,UPDATE ON zhuhai_tourism_db.open_slot TO 'staff_user'@'localhost';
GRANT SELECT,UPDATE ON zhuhai_tourism_db.tourism_resource TO 'staff_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.reservation TO 'staff_user'@'localhost';

-- ✅已删除多余REVOKE

-- ------------------------------
-- 角色4：admin_user 系统管理员（最高权限）
-- ------------------------------
GRANT ALL PRIVILEGES ON zhuhai_tourism_db.sys_user TO 'admin_user'@'localhost';
GRANT ALL PRIVILEGES ON zhuhai_tourism_db.sys_role_permission TO 'admin_user'@'localhost';
GRANT ALL PRIVILEGES ON zhuhai_tourism_db.sys_operation_log TO 'admin_user'@'localhost';

GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.tourism_resource TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.open_slot TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.tourism_activity TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.reservation TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.verification_record TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.visit_record TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.review TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.review_image TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.review_reply TO 'admin_user'@'localhost';
GRANT SELECT,INSERT,UPDATE,DELETE ON zhuhai_tourism_db.complaint TO 'admin_user'@'localhost';

GRANT SELECT ON zhuhai_tourism_db.v_sys_audit_log TO 'admin_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_sys_user_manage TO 'admin_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_satisfaction_overview TO 'admin_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_region_flow TO 'admin_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_hot_spot TO 'admin_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_reservation TO 'admin_user'@'localhost';
GRANT SELECT ON zhuhai_tourism_db.v_stat_satisfaction TO 'admin_user'@'localhost';

-- ✅ 这里原来 REVOKE UPDATE ON review，admin被授予ALL PRIVILEGES包含UPDATE，这条可以保留
REVOKE UPDATE ON zhuhai_tourism_db.review FROM 'admin_user'@'localhost';

-- 备份恢复权限
GRANT RELOAD, PROCESS ON *.* TO 'admin_user'@'localhost';
GRANT LOCK TABLES ON zhuhai_tourism_db.* TO 'admin_user'@'localhost';

-- 密码过期策略 MySQL8.0语法
ALTER USER 'visitor_user'@'localhost' PASSWORD EXPIRE INTERVAL 90 DAY;
ALTER USER 'merchant_user'@'localhost' PASSWORD EXPIRE INTERVAL 90 DAY;
ALTER USER 'staff_user'@'localhost' PASSWORD EXPIRE INTERVAL 90 DAY;
ALTER USER 'admin_user'@'localhost' PASSWORD EXPIRE INTERVAL 60 DAY;

-- 校验语句，测试时取消注释执行
-- SHOW GRANTS FOR 'visitor_user'@'localhost';
-- SHOW GRANTS FOR 'merchant_user'@'localhost';
-- SHOW GRANTS FOR 'staff_user'@'localhost';
-- SHOW GRANTS FOR 'admin_user'@'localhost';
