USE zhuhai_tourism_db;
-- ==========================================================
-- 【第一组 系统表 sys_* 成员5】
-- ==========================================================
DROP TABLE IF EXISTS sys_operation_log;
DROP TABLE IF EXISTS sys_user;
DROP TABLE IF EXISTS sys_role_permission;

-- 1 sys_role_permission 角色权限表
DROP TABLE IF EXISTS sys_role_permission;
CREATE TABLE sys_role_permission (
    role_id          BIGINT UNSIGNED AUTO_INCREMENT                COMMENT '角色权限主键',
    role_code        VARCHAR(30)   NOT NULL                        COMMENT '角色编码：visitor游客 merchant商户 staff工作人员 admin管理员',
    role_name        VARCHAR(50)   NOT NULL                        COMMENT '角色名称',
    menu_permission  VARCHAR(500)  NOT NULL DEFAULT '[]'           COMMENT '菜单权限JSON数组：可见菜单标识列表',
    api_permission   VARCHAR(500)  NOT NULL DEFAULT '[]'           COMMENT '接口权限JSON数组：可调用接口标识列表',
    data_scope       TINYINT       NOT NULL DEFAULT 1              COMMENT '数据权限范围：1仅本人 2本主体 3全部',
    security_level   TINYINT       NOT NULL DEFAULT 1              COMMENT '安全级别标记：1公开 2内部 3敏感 4机密',
    status           TINYINT       NOT NULL DEFAULT 1              COMMENT '状态：1启用 0停用',
    create_time      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted       TINYINT       NOT NULL DEFAULT 0              COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY (role_id),
    UNIQUE KEY uk_sys_role_permission_role_code (role_code),
    KEY idx_sys_role_permission_status (status),
    CONSTRAINT ck_sys_role_permission_role_code CHECK (role_code IN ('visitor','merchant','staff','admin')),
    CONSTRAINT ck_sys_role_permission_data_scope CHECK (data_scope IN (1,2,3)),
    CONSTRAINT ck_sys_role_permission_security_level CHECK (security_level IN (1,2,3,4)),
    CONSTRAINT ck_sys_role_permission_status CHECK (status IN (0,1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统角色权限表';

-- 2 sys_user 用户账号表
DROP TABLE IF EXISTS sys_user;
CREATE TABLE sys_user (
    user_id           BIGINT UNSIGNED AUTO_INCREMENT                COMMENT '用户主键',
    username         VARCHAR(50)   NOT NULL                        COMMENT '登录账号',
    password_hash    VARCHAR(64)   NOT NULL                        COMMENT '密码哈希：SHA256(密码+盐值) 十六进制64位',
    password_salt    VARCHAR(64)   NOT NULL                        COMMENT '密码盐值：每用户独立随机生成',
    real_name        VARCHAR(50)   NOT NULL                        COMMENT '真实姓名',
    phone_enc        VARCHAR(128)  NULL                            COMMENT '手机号密文：AES加密存储，禁止明文',
    id_card_enc      VARCHAR(128)  NULL                            COMMENT '证件号密文：AES加密存储，禁止明文',
    user_type        TINYINT       NOT NULL DEFAULT 0              COMMENT '用户类型：0游客 1商户 2景区工作人员 3管理员',
    role_id          BIGINT UNSIGNED NOT NULL                       COMMENT '所属角色ID，关联sys_role_permission.role_id',
    status           TINYINT       NOT NULL DEFAULT 1              COMMENT '账号状态：1正常 0禁用 2锁定',
    pwd_update_time  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '密码最近更新时间，用于强制定期更换',
    last_login_time  DATETIME      NULL                            COMMENT '最后登录时间',
    login_fail_count INT           NOT NULL DEFAULT 0              COMMENT '连续登录失败次数，达阈值锁定账号',
    create_time      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted       TINYINT       NOT NULL DEFAULT 0              COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY (user_id),
    UNIQUE KEY uk_sys_user_username (username),
    KEY idx_sys_user_role_id (role_id),
    KEY idx_sys_user_user_type (user_type),
    CONSTRAINT fk_sys_user_role FOREIGN KEY (role_id) REFERENCES sys_role_permission (role_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_sys_user_user_type CHECK (user_type IN (0,1,2,3)),
    CONSTRAINT ck_sys_user_status CHECK (status IN (0,1,2)),
    CONSTRAINT ck_sys_user_login_fail_count CHECK (login_fail_count >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户账号表';

-- 3 sys_operation_log 操作日志审计表
DROP TABLE IF EXISTS sys_operation_log;
CREATE TABLE sys_operation_log (
    log_id           BIGINT UNSIGNED AUTO_INCREMENT                COMMENT '操作日志主键',
    user_id          BIGINT UNSIGNED NULL                       COMMENT '操作人ID，关联sys_user.user_id，游客操作填NULL',
    username         VARCHAR(50)   NOT NULL                        COMMENT '操作人账号快照：账号变更后仍可追溯',
    operation_type   VARCHAR(30)   NOT NULL                        COMMENT '操作类型：login登录 logout登出 insert新增 update修改 delete删除 grant授权 backup备份 restore恢复',
    target_table     VARCHAR(50)   NOT NULL                        COMMENT '操作对象表名',
    target_id        BIGINT UNSIGNED NULL                           COMMENT '操作对象主键ID，登录登出等无具体对象时为空',
    operation_detail VARCHAR(500)  NOT NULL                        COMMENT '操作内容描述',
    ip_address       VARCHAR(45)   NOT NULL                        COMMENT '客户端IP地址，兼容IPv6',
    result           TINYINT       NOT NULL DEFAULT 1              COMMENT '操作结果：1成功 0失败',
    create_time      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '操作时间',
    update_time      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间（审计表正常写入不更新）',
    is_deleted       TINYINT       NOT NULL DEFAULT 0              COMMENT '逻辑删除：0未删除 1已归档（审计表正常写入不改）',
    PRIMARY KEY (log_id),
    KEY idx_sys_operation_log_user_id (user_id),
    KEY idx_sys_operation_log_create_time (create_time),
    KEY idx_sys_operation_log_operation_type (operation_type),
    KEY idx_sys_operation_log_user_type_time (user_id, operation_type, create_time),
    CONSTRAINT fk_sys_operation_log_user FOREIGN KEY (user_id) REFERENCES sys_user (user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_sys_operation_log_operation_type CHECK (operation_type IN ('login','logout','insert','update','delete','grant','backup','restore')),
    CONSTRAINT ck_sys_operation_log_result CHECK (result IN (0,1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统操作日志审计表';

-- ==========================================================
-- 【第二组：基础字典表｜成员1】 region resource_category visitor
-- ==========================================================
DROP TABLE IF EXISTS visitor;
DROP TABLE IF EXISTS resource_category;
DROP TABLE IF EXISTS region;

-- 4 region 行政区域信息表
DROP TABLE IF EXISTS region;
CREATE TABLE region (
    region_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '区域ID',
    region_name VARCHAR(50) NOT NULL COMMENT '区域名称（香洲区、金湾区等）',
    parent_id BIGINT UNSIGNED DEFAULT NULL COMMENT '父级区域ID，多级区域用',
    region_level TINYINT NOT NULL COMMENT '区域级别：1市级 2区县 3镇街',
    sort INT DEFAULT 0 COMMENT '排序号',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(region_id),
    CONSTRAINT fk_region_parent FOREIGN KEY(parent_id) REFERENCES region(region_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='行政区域信息表';

-- 5 resource_category 文旅资源类别表
DROP TABLE IF EXISTS resource_category;
CREATE TABLE resource_category (
    category_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '类别ID',
    category_name VARCHAR(50) NOT NULL UNIQUE COMMENT '类别名称：景区、博物馆、美食商户等',
    category_desc VARCHAR(200) DEFAULT NULL COMMENT '类别描述',
    sort INT DEFAULT 0 COMMENT '排序号',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(category_id)
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文旅资源类别表';

-- 6 visitor 游客基本信息表
DROP TABLE IF EXISTS visitor;
CREATE TABLE visitor (
    visitor_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '游客ID',
    user_id BIGINT UNSIGNED NOT NULL UNIQUE COMMENT '关联系统用户账号ID',
    nickname VARCHAR(50) NOT NULL COMMENT '用户昵称',
    gender CHAR(2) DEFAULT '男' CHECK(gender IN ('男','女')) COMMENT '性别',
    phone CHAR(11) NOT NULL UNIQUE COMMENT '手机号',
    avatar VARCHAR(255) DEFAULT NULL COMMENT '头像地址',
    register_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(visitor_id),
    CONSTRAINT fk_visitor_user FOREIGN KEY(user_id) REFERENCES sys_user(user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='游客基本信息表';

-- ==========================================================
-- 【第三组：文旅资源｜成员2】 tourism_resource open_slot tourism_activity
-- ==========================================================
DROP TABLE IF EXISTS tourism_activity;
DROP TABLE IF EXISTS open_slot;
DROP TABLE IF EXISTS tourism_resource;

-- 7 tourism_resource 文旅资源信息表
DROP TABLE IF EXISTS tourism_resource;
CREATE TABLE tourism_resource (
    resource_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '资源ID',
    resource_name VARCHAR(100) NOT NULL COMMENT '资源名称',
    category_id BIGINT UNSIGNED NOT NULL COMMENT '资源类别ID',
    region_id BIGINT UNSIGNED NOT NULL COMMENT '所属区域ID',
    address VARCHAR(200) NOT NULL COMMENT '详细地址',
    lng DECIMAL(10,6) DEFAULT NULL COMMENT '经度WGS-84',
    lat DECIMAL(10,6) DEFAULT NULL COMMENT '纬度WGS-84',
    coord_source VARCHAR(20) DEFAULT NULL COMMENT '坐标来源：腾讯地图POI/维基百科/管理员校准/待补录',
    description TEXT DEFAULT NULL COMMENT '资源详情描述',
    cover_image VARCHAR(255) DEFAULT NULL COMMENT '封面图地址',
    avg_score DECIMAL(2,1) DEFAULT 0.0 CHECK(avg_score BETWEEN 0 AND 5) COMMENT '综合评分',
    review_count INT DEFAULT 0 COMMENT '评价总数',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '资源状态：0下架 1正常开放 2维护中',
    contact_phone VARCHAR(20) DEFAULT NULL COMMENT '联系电话',
    opening_hours VARCHAR(100) DEFAULT NULL COMMENT '常规开放时间',
    ticket_price DECIMAL(10,2) DEFAULT 0.00 COMMENT '门票价格',
    merchant_id BIGINT UNSIGNED DEFAULT NULL COMMENT '所属商户管理员ID',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(resource_id),
    UNIQUE KEY uk_resource_name_region (resource_name, region_id),
    CONSTRAINT fk_tr_category FOREIGN KEY(category_id) REFERENCES resource_category(category_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_tr_region FOREIGN KEY(region_id) REFERENCES region(region_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_tr_merchant FOREIGN KEY(merchant_id) REFERENCES sys_user(user_id) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_resource_status CHECK (status IN (0,1,2))
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文旅资源信息表';

-- 8 open_slot 开放时段及可预约数量表
DROP TABLE IF EXISTS open_slot;
CREATE TABLE open_slot (
    slot_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '时段ID',
    resource_id BIGINT UNSIGNED NOT NULL COMMENT '关联资源ID',
    visit_date DATE NOT NULL COMMENT '可预约日期',
    time_period VARCHAR(30) NOT NULL COMMENT '时段（如09:00-12:00）',
    total_quota INT NOT NULL CHECK(total_quota >=0) COMMENT '总预约名额',
    remaining_quota INT NOT NULL CHECK(remaining_quota >=0) COMMENT '剩余名额',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '时段状态：0关闭 1开放',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(slot_id),
    UNIQUE KEY uk_resource_date_period(resource_id,visit_date,time_period),
    CONSTRAINT fk_os_resource FOREIGN KEY(resource_id) REFERENCES tourism_resource(resource_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_slot_status CHECK (status IN (0,1)),
    CONSTRAINT chk_slot_quota CHECK (remaining_quota <= total_quota)
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='开放时段及可预约数量表';

-- 9 tourism_activity 文旅活动信息表
DROP TABLE IF EXISTS tourism_activity;
CREATE TABLE tourism_activity (
    activity_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '活动ID',
    activity_name VARCHAR(100) NOT NULL COMMENT '活动名称',
    resource_id BIGINT UNSIGNED DEFAULT NULL COMMENT '关联资源ID（空为全域活动）',
    activity_type VARCHAR(30) NOT NULL COMMENT '活动类型：展览、演出、节庆',
    start_time DATETIME NOT NULL COMMENT '活动开始时间',
    end_time DATETIME NOT NULL COMMENT '活动结束时间',
    activity_desc TEXT DEFAULT NULL COMMENT '活动详情',
    total_quota INT DEFAULT 0 COMMENT '活动总名额',
    remaining_quota INT DEFAULT 0 COMMENT '剩余名额',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '活动状态：0草稿 1已发布 2已结束 3已取消',
    organizer VARCHAR(100) DEFAULT NULL COMMENT '主办方',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(activity_id),
    CONSTRAINT fk_ta_resource FOREIGN KEY(resource_id) REFERENCES tourism_resource(resource_id) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_activity_status CHECK (status IN (0,1,2,3)),
    CONSTRAINT chk_activity_time CHECK (end_time > start_time)
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文旅活动信息表';

-- ==========================================================
-- 【第四组：预约游览｜成员3】reservation verification_record visit_record
-- ==========================================================
DROP TABLE IF EXISTS visit_record;
DROP TABLE IF EXISTS verification_record;
DROP TABLE IF EXISTS reservation;

-- 10 reservation 游客预约信息表
DROP TABLE IF EXISTS reservation;
CREATE TABLE reservation (
    reservation_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '预约ID',
    reservation_no VARCHAR(32) NOT NULL UNIQUE COMMENT '业务唯一预约编号',
    visitor_id BIGINT UNSIGNED NOT NULL COMMENT '游客ID',
    resource_id BIGINT UNSIGNED NOT NULL COMMENT '预约资源ID',
    slot_id BIGINT UNSIGNED NOT NULL COMMENT '预约时段ID',
    visit_date DATE NOT NULL COMMENT '游览日期',
    visitor_count INT NOT NULL DEFAULT 1 CHECK(visitor_count >= 1) COMMENT '预约人数',
    status TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0待核销 1已核销 2已取消 3已过期',
    reserve_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '预约时间',
    cancel_time DATETIME DEFAULT NULL COMMENT '取消时间',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(reservation_id),
    UNIQUE KEY uk_visitor_slot(visitor_id,slot_id),
    CONSTRAINT fk_r_visitor FOREIGN KEY(visitor_id) REFERENCES visitor(visitor_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_r_resource FOREIGN KEY(resource_id) REFERENCES tourism_resource(resource_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_r_slot FOREIGN KEY(slot_id) REFERENCES open_slot(slot_id) ON DELETE CASCADE ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='游客预约信息表';

-- 11 verification_record 预约核销记录表
DROP TABLE IF EXISTS verification_record;
CREATE TABLE verification_record (
    verify_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '核销记录ID',
    reservation_id BIGINT UNSIGNED NOT NULL UNIQUE COMMENT '关联预约ID',
    verify_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '核销时间',
    operator_id BIGINT UNSIGNED NOT NULL COMMENT '核销操作人ID',
    verify_remark VARCHAR(200) DEFAULT NULL COMMENT '核销备注',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(verify_id),
    CONSTRAINT fk_vr_reservation FOREIGN KEY(reservation_id) REFERENCES reservation(reservation_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_vr_operator FOREIGN KEY(operator_id) REFERENCES sys_user(user_id) ON DELETE RESTRICT ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预约核销记录表';

-- 12 visit_record 游览记录表
DROP TABLE IF EXISTS visit_record;
CREATE TABLE visit_record (
    visit_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '游览记录ID',
    reservation_id BIGINT UNSIGNED NOT NULL UNIQUE COMMENT '关联预约ID',
    visitor_id BIGINT UNSIGNED NOT NULL COMMENT '游客ID',
    resource_id BIGINT UNSIGNED NOT NULL COMMENT '游览资源ID',
    visit_date DATE NOT NULL COMMENT '实际游览日期',
    is_reviewed TINYINT DEFAULT 0 COMMENT '是否已评价：0否 1是',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(visit_id),
    CONSTRAINT fk_vv_reservation FOREIGN KEY(reservation_id) REFERENCES reservation(reservation_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_vv_visitor FOREIGN KEY(visitor_id) REFERENCES visitor(visitor_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_vv_resource FOREIGN KEY(resource_id) REFERENCES tourism_resource(resource_id) ON DELETE CASCADE ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='游览记录表';


-- ==========================================================
-- 【第五组：评价投诉｜成员4】 review review_image review_reply complaint
-- ==========================================================
DROP TABLE IF EXISTS complaint;
DROP TABLE IF EXISTS review_reply;
DROP TABLE IF EXISTS review_image;
DROP TABLE IF EXISTS review;

-- 13 review 游客评价表
DROP TABLE IF EXISTS review;
CREATE TABLE review (
    review_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '评价ID',
    visit_id BIGINT UNSIGNED NOT NULL UNIQUE COMMENT '关联游览记录ID',
    visitor_id BIGINT UNSIGNED NOT NULL COMMENT '评价游客ID',
    resource_id BIGINT UNSIGNED NOT NULL COMMENT '评价资源ID',
    rating TINYINT NOT NULL CHECK(rating BETWEEN 1 AND 5) COMMENT '评分1-5分',
    content TEXT DEFAULT NULL COMMENT '文字评价内容',
    like_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '点赞数',
    review_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '评价时间',
    is_anonymous TINYINT DEFAULT 0 COMMENT '是否匿名：0否 1是',
    status TINYINT DEFAULT 1 COMMENT '状态：0违规屏蔽 1正常显示',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(review_id),
    CONSTRAINT fk_re_visit FOREIGN KEY(visit_id) REFERENCES visit_record(visit_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_re_visitor FOREIGN KEY(visitor_id) REFERENCES visitor(visitor_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_re_resource FOREIGN KEY(resource_id) REFERENCES tourism_resource(resource_id) ON DELETE CASCADE ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='游客评价表';

-- 14 review_image 评价图片表
DROP TABLE IF EXISTS review_image;
CREATE TABLE review_image (
    image_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '图片ID',
    review_id BIGINT UNSIGNED NOT NULL COMMENT '关联评价ID',
    image_url VARCHAR(255) NOT NULL COMMENT '图片存储地址',
    sort INT DEFAULT 0 COMMENT '图片排序',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(image_id),
    CONSTRAINT fk_ri_review FOREIGN KEY(review_id) REFERENCES review(review_id) ON DELETE CASCADE ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评价图片表';

-- 15 review_reply 评价回复表
DROP TABLE IF EXISTS review_reply;
CREATE TABLE review_reply (
    reply_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '回复ID',
    review_id BIGINT UNSIGNED NOT NULL COMMENT '关联评价ID',
    replier_id BIGINT UNSIGNED NOT NULL COMMENT '回复人ID',
    content TEXT NOT NULL COMMENT '回复内容',
    reply_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '回复时间',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(reply_id),
    CONSTRAINT fk_rr_review FOREIGN KEY(review_id) REFERENCES review(review_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_rr_replier FOREIGN KEY(replier_id) REFERENCES sys_user(user_id) ON DELETE RESTRICT ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评价回复表';

-- 16 complaint 投诉及处理记录表
DROP TABLE IF EXISTS complaint;
CREATE TABLE complaint (
    complaint_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '投诉ID',
    complaint_no VARCHAR(32) NOT NULL UNIQUE COMMENT '投诉编号',
    visitor_id BIGINT UNSIGNED NOT NULL COMMENT '投诉人ID',
    resource_id BIGINT UNSIGNED DEFAULT NULL COMMENT '关联资源ID',
    complaint_type VARCHAR(30) NOT NULL COMMENT '投诉类型：服务、环境、票务',
    content TEXT NOT NULL COMMENT '投诉内容',
    status TINYINT DEFAULT 0 COMMENT '状态：0待处理 1处理中 2已处理 3已驳回',
    handler_id BIGINT UNSIGNED DEFAULT NULL COMMENT '处理人ID',
    handle_result TEXT DEFAULT NULL COMMENT '处理结果',
    handle_time DATETIME DEFAULT NULL COMMENT '处理时间',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0未删除 1已删除',
    PRIMARY KEY(complaint_id),
    CONSTRAINT fk_cp_visitor FOREIGN KEY(visitor_id) REFERENCES visitor(visitor_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_cp_resource FOREIGN KEY(resource_id) REFERENCES tourism_resource(resource_id) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_cp_handler FOREIGN KEY(handler_id) REFERENCES sys_user(user_id) ON DELETE SET NULL ON UPDATE CASCADE
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='投诉及处理记录表';

-- ==========================================
-- 系统公告表 notice（2026-11-28 新增，供前端大屏公告栏使用）
-- ==========================================
DROP TABLE IF EXISTS notice;
CREATE TABLE notice (
    notice_id BIGINT UNSIGNED AUTO_INCREMENT COMMENT '公告ID',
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

-- ==========================================
-- 系统配置表 sys_setting（2026-11-28 新增，键值对，存评价区开关/管理口令等）
-- ==========================================
DROP TABLE IF EXISTS sys_setting;
CREATE TABLE sys_setting (
    setting_key VARCHAR(50) NOT NULL COMMENT '配置键',
    setting_value VARCHAR(255) NOT NULL COMMENT '配置值',
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY(setting_key)
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统配置表（键值对）';
