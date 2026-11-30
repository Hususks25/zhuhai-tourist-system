USE zhuhai_tourism_db;

DROP VIEW IF EXISTS v_visitor_public;
CREATE VIEW v_visitor_public AS
SELECT
    visitor_id    AS visitor_id,
    nickname      AS nickname,
    gender        AS gender,
    register_time AS register_time
FROM visitor
WHERE is_deleted = 0;

DROP VIEW IF EXISTS v_merchant_visible;
CREATE VIEW v_merchant_visible AS
SELECT
    visitor_id    AS visitor_id,
    nickname      AS nickname,
    gender        AS gender,
    register_time AS register_time
FROM visitor
WHERE is_deleted = 0;

DROP VIEW IF EXISTS v_resource_public;
CREATE VIEW v_resource_public AS
SELECT
    resource_id   AS resource_id,
    resource_name AS resource_name,
    category_id   AS category_id,
    region_id     AS region_id,
    address       AS address,
    description   AS description,
    cover_image   AS cover_image,
    avg_score     AS avg_score,
    review_count  AS review_count,
    ticket_price  AS ticket_price,
    status        AS status
FROM tourism_resource
WHERE is_deleted = 0
  AND status = 1;

DROP VIEW IF EXISTS v_activity_public;
CREATE VIEW v_activity_public AS
SELECT
    activity_id   AS activity_id,
    activity_name AS activity_name,
    resource_id   AS resource_id,
    activity_desc AS activity_desc,
    start_time    AS start_time,
    end_time      AS end_time,
    total_quota   AS total_quota,
    remaining_quota AS remaining_quota,
    status        AS status
FROM tourism_activity
WHERE is_deleted = 0
  AND status = 1;

DROP VIEW IF EXISTS v_review_public;
CREATE VIEW v_review_public AS 
SELECT 
    r.review_id   AS review_id,
    r.visitor_id  AS visitor_id,
    v.nickname    AS nickname,
    r.resource_id AS resource_id,
    r.rating      AS rating,
    r.content     AS content,
    r.review_time AS review_time 
FROM review r
LEFT JOIN visitor v ON r.visitor_id = v.visitor_id
WHERE r.is_deleted = 0;

DROP VIEW IF EXISTS v_stat_region_flow;
CREATE VIEW v_stat_region_flow AS SELECT
    r.region_id        AS region_id,
    r.region_name      AS region_name,
    COUNT(vr.visit_id) AS visit_count,
    COUNT(DISTINCT vr.reservation_id) AS visitor_count
FROM region r
LEFT JOIN tourism_resource tr
    ON tr.region_id = r.region_id AND tr.is_deleted = 0
LEFT JOIN reservation res
    ON res.resource_id = tr.resource_id AND res.is_deleted = 0
LEFT JOIN visit_record vr
    ON vr.reservation_id = res.reservation_id AND vr.is_deleted = 0
WHERE r.is_deleted = 0
GROUP BY r.region_id, r.region_name;

DROP VIEW IF EXISTS v_stat_hot_spot;
CREATE VIEW v_stat_hot_spot AS
SELECT
    tr.resource_id   AS resource_id,
    tr.resource_name AS resource_name,
    r.region_name    AS region_name,
    COUNT(vr.visit_id) AS visit_count,
    tr.avg_score     AS avg_score
FROM tourism_resource tr
LEFT JOIN reservation rs ON rs.resource_id = tr.resource_id AND rs.is_deleted=0
LEFT JOIN visit_record vr ON vr.reservation_id = rs.reservation_id AND vr.is_deleted=0
LEFT JOIN region r ON r.region_id = tr.region_id
WHERE tr.is_deleted = 0
GROUP BY tr.resource_id, tr.resource_name, r.region_name, tr.avg_score;

DROP VIEW IF EXISTS v_stat_reservation;
CREATE VIEW v_stat_reservation AS
SELECT
    rs.resource_id   AS resource_id,
    tr.resource_name AS resource_name,
    rs.status        AS reservation_status,
    COUNT(rs.reservation_id) AS reservation_count
FROM reservation rs
LEFT JOIN tourism_resource tr ON tr.resource_id = rs.resource_id
WHERE rs.is_deleted = 0
GROUP BY rs.resource_id, tr.resource_name, rs.status;

DROP VIEW IF EXISTS v_stat_satisfaction;
CREATE VIEW v_stat_satisfaction AS
SELECT
    rv.resource_id   AS resource_id,
    tr.resource_name AS resource_name,
    COUNT(rv.review_id) AS review_count,
    ROUND(AVG(rv.rating), 2) AS avg_rating,
    SUM(CASE WHEN rv.rating = 5 THEN 1 ELSE 0 END) AS rating_5,
    SUM(CASE WHEN rv.rating = 4 THEN 1 ELSE 0 END) AS rating_4,
    SUM(CASE WHEN rv.rating = 3 THEN 1 ELSE 0 END) AS rating_3,
    SUM(CASE WHEN rv.rating = 2 THEN 1 ELSE 0 END) AS rating_2,
    SUM(CASE WHEN rv.rating = 1 THEN 1 ELSE 0 END) AS rating_1
FROM review rv
LEFT JOIN tourism_resource tr ON tr.resource_id = rv.resource_id
WHERE rv.is_deleted = 0
GROUP BY rv.resource_id, tr.resource_name;

DROP VIEW IF EXISTS v_stat_satisfaction_overview;
CREATE VIEW v_stat_satisfaction_overview AS
SELECT
    COUNT(review_id)  AS total_review,
    ROUND(AVG(rating), 2) AS overall_avg_rating,
    SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END) AS satisfied_count,
    SUM(CASE WHEN rating <= 2 THEN 1 ELSE 0 END) AS dissatisfied_count
FROM review
WHERE is_deleted = 0;

DROP VIEW IF EXISTS v_sys_user_manage;
CREATE VIEW v_sys_user_manage AS
SELECT
    u.user_id         AS user_id,
    u.username        AS username,
    u.real_name       AS real_name,
    u.user_type       AS user_type,
    u.role_id         AS role_id,
    rp.role_code      AS role_code,
    rp.role_name      AS role_name,
    u.status          AS status,
    u.pwd_update_time AS pwd_update_time,
    u.last_login_time AS last_login_time,
    u.login_fail_count AS login_fail_count,
    u.create_time     AS create_time
FROM sys_user u
LEFT JOIN sys_role_permission rp ON rp.role_id = u.role_id
WHERE u.is_deleted = 0;

DROP VIEW IF EXISTS v_sys_audit_log;
CREATE VIEW v_sys_audit_log AS
SELECT
    log_id           AS log_id,
    username         AS username,
    operation_type   AS operation_type,
    target_table     AS target_table,
    target_id        AS target_id,
    operation_detail AS operation_detail,
    ip_address       AS ip_address,
    result           AS result,
    create_time      AS create_time
FROM sys_operation_log
WHERE is_deleted = 0;
