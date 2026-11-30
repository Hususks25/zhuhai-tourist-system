USE zhuhai_tourism_db;

-- ==========================================
-- 第一部分：系统表 sys_role_permission / sys_user / sys_operation_log 【成员5】
-- ==========================================
INSERT INTO sys_role_permission
    (role_code, role_name, menu_permission, api_permission, data_scope, security_level, status)
VALUES
    ('visitor', '游客',
     '["resource_browse","reservation_create","reservation_cancel","review_submit","complaint_submit"]',
     '["resource:list","resource:detail","reservation:add","reservation:cancel","review:add","complaint:add"]',
     1, 1, 1),
    ('merchant', '文旅商户',
     '["merchant_resource","merchant_review_reply","merchant_complaint"]',
     '["resource:list","resource:detail","review:list","review:reply","complaint:list","complaint:handle"]',
     2, 2, 1),
    ('staff', '景区/场馆工作人员',
     '["verification","visit_record","staff_review_reply","staff_complaint","staff_resource","staff_slot","stat_local"]',
     '["verification:add","visit_record:add","review:list","review:reply","complaint:list","complaint:handle","resource:update","slot:list","slot:update","stat:region","stat:hot","stat:reservation","stat:satisfaction"]',
     2, 2, 1),
    ('admin', '系统管理员',
     '["user_manage","role_manage","resource_audit","complaint_final","backup_manage","audit_log","stat_all"]',
     '["user:list","user:add","user:update","user:disable","role:list","role:update","resource:list","resource:audit","complaint:list","complaint:final","backup:exec","restore:exec","audit:list","stat:all"]',
     3, 4, 1);

INSERT INTO sys_user
    (username, password_hash, password_salt, real_name, phone_enc, id_card_enc,
     user_type, role_id, status, pwd_update_time, last_login_time, login_fail_count)
VALUES
('admin01', '968fa45f2f83b811e11ec13350d31b30f68219ead381442367b1534a1b26320c',
 'a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6', '系统管理员', 'ENC:9f8e7d6c5b4a39281706', 'ENC:1a2b3c4d5e6f708192a3b4c5d6e7f809',
 3, 4, 1, '2026-11-21 08:00:00', '2026-11-21 09:15:32', 0),
('staff01', 'cc0da446cb68cbf20aaeaff65c189dab12059ad44c5d702e2f8e4bec07e072f0',
 'b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7', '陈志强', 'ENC:8a7b6c5d4e3f2a190807', 'ENC:2b3c4d5e6f708192a3b4c5d6e7f8091a',
 2, 3, 1, '2026-11-20 08:00:00', '2026-11-21 08:40:10', 0),
('staff02', '82bdb21dc23a3f37e6ea03f72d8461c70c97dc50681871673b2dfb2ce95f6629',
 'c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8', '林小雅', 'ENC:7b6c5d4e3f2a19080706', 'ENC:3c4d5e6f708192a3b4c5d6e7f8091a2b',
 2, 3, 1, '2026-11-20 08:00:00', '2026-11-21 08:52:44', 0),
('merchant01', '406c515d9aa44775de104b33a1f9b88952ba407032798713da6cf4681f341953',
 'd4e5f6a7b8c9d0e1f2a3b4c5d6e7f809', '王记海鲜', 'ENC:6c5d4e3f2a1908070615', 'ENC:4d5e6f708192a3b4c5d6e7f8091a2b3c',
 1, 2, 1, '2026-11-19 08:00:00', '2026-11-21 09:03:21', 0),
('merchant02', '95ceb123cacd548137a4f6f7ed636bc34ce636b467abb1833b3ab3f22586a52d',
 'e5f6a7b8c9d0e1f2a3b4c5d6e7f80912', '渔女糖水', 'ENC:5d4c3b2a190807061524', 'ENC:5e6f708192a3b4c5d6e7f8091a2b3c4',
 1, 2, 1, '2026-11-19 08:00:00', '2026-11-21 09:20:55', 0),
('visitor01', 'c9a9142fe8dc98fed874dfb4cab6e73203011ef6229f1bd6252352deb274fa82',
 'f6a7b8c9d0e1f2a3b4c5d6e7f8091a2', '赵敏', 'ENC:4c3b2a19080706152433', NULL,
 0, 1, 1, '2026-11-18 08:00:00', '2026-11-21 07:45:12', 0),
('visitor02', '8988c6bed2d1011414ffa69b8e0b30d5a34bb848aae18f7db0553b5288617d2b',
 'a7b8c9d0e1f2a3b4c5d6e7f8091a2b3', '钱多多', 'ENC:3b2a1908070615243342', 'ENC:6f708192a3b4c5d6e7f8091a2b3c4d5',
 0, 1, 1, '2026-11-18 08:00:00', '2026-11-21 08:05:33', 0),
('visitor03', '84825785959682af2b699fc99dd1519a30c8c1096f07edca1e51e5c259f542a1',
 'b8c9d0e1f2a3b4c5d6e7f8091a2b3c4', '孙悦', 'ENC:2a190807061524334251', NULL,
 0, 1, 1, '2026-11-18 08:00:00', '2026-11-21 08:22:47', 0),
('visitor04', '85b3103f6d6a37ec42b69968faf43083b763c4201dd2bca3ce08e087adc01a98',
 'c9d0e1f2a3b4c5d6e7f8091a2b3c4d5', '周天宇', 'ENC:19080706152433425160', NULL,
 0, 1, 0, '2026-11-18 08:00:00', NULL, 0),
('visitor05', 'ce81757f9735335c3f5129beae950e5a97a8b728b51d41ad9f4a7df752916755',
 'd0e1f2a3b4c5d6e7f8091a2b3c4d5e6', '吴桐', 'ENC:08070615243342516071', NULL,
 0, 1, 2, '2026-11-18 08:00:00', '2026-11-21 06:11:09', 5);

INSERT INTO sys_operation_log
    (user_id, username, operation_type, target_table, target_id, operation_detail, ip_address, result)
VALUES
    (1,  'admin01', 'login',   'sys_user',           NULL, '管理员登录系统', '192.168.1.100', 1),
    (1,  'admin01', 'insert',  'sys_user',           6,    '新增游客账号 visitor03', '192.168.1.100', 1),
    (1,  'admin01', 'update',  'sys_user',           9,    '禁用违规账号 visitor04', '192.168.1.100', 1),
    (1,  'admin01', 'grant',   'sys_role_permission', 3,   '调整工作人员角色菜单权限', '192.168.1.100', 1),
    (1,  'admin01', 'backup',  'zhuhai_tourism_db',  NULL, '执行每日全量备份', '192.168.1.100', 1),
    (1,  'admin01', 'restore', 'zhuhai_tourism_db',  NULL, '从备份恢复至测试库', '192.168.1.100', 1),
    (2,  'staff01', 'login',   'sys_user',           NULL, '工作人员登录核销端', '192.168.1.201', 1),
    (2,  'staff01', 'login',   'sys_user',           NULL, '工作人员登录核销端', '192.168.1.201', 1),
    (3,  'staff02', 'login',   'sys_user',           NULL, '工作人员登录核销端', '192.168.1.202', 1),
    (4,  'merchant01', 'login',   'sys_user',        NULL, '商户登录商户端', '192.168.1.301', 1),
    (5,  'merchant02', 'login',   'sys_user',        NULL, '商户登录商户端', '192.168.1.302', 1),
    (6,  'visitor01', 'login',   'sys_user',         NULL, '游客登录预约端', '192.168.1.401', 1),
    (7,  'visitor02', 'login',   'sys_user',         NULL, '游客登录预约端', '192.168.1.402', 1),
    (8,  'visitor03', 'login',   'sys_user',         NULL, '游客登录预约端', '192.168.1.403', 1),
    (10, 'visitor05', 'login',  'sys_user',         NULL, '游客尝试登录（密码错误）第1次', '192.168.1.405', 0),
    (10, 'visitor05', 'login',  'sys_user',         NULL, '游客尝试登录（密码错误）第2次', '192.168.1.405', 0),
    (10, 'visitor05', 'login',  'sys_user',         NULL, '游客尝试登录（密码错误）第3次，失败次数达阈值锁定账号', '192.168.1.405', 0),
    (1,  'admin01', 'logout',  'sys_user',           NULL, '管理员退出系统', '192.168.1.100', 1),
    (2,  'staff01', 'logout',  'sys_user',           NULL, '工作人员退出核销端', '192.168.1.201', 1);

-- ==========================================
-- 第二部分：基础字典表 region resource_category visitor 【成员1】
-- ==========================================
INSERT INTO region (region_name, parent_id, region_level, sort) VALUES
('珠海市', NULL, 1, 1),
('香洲区', 1, 2, 1),
('金湾区', 1, 2, 2),
('斗门区', 1, 2, 3),
('拱北街道', 2, 3, 1),
('唐家湾镇', 2, 3, 2),
('红旗镇', 3, 3, 1),
('莲洲镇', 4, 3, 1);

INSERT INTO resource_category (category_name, category_desc, sort) VALUES
('景区', '自然风景、主题乐园等游览景区', 1),
('博物馆', '文博场馆、历史展览馆', 2),
('文化场馆', '剧院、文化馆、非遗展示点', 3),
('美食商户', '特色餐饮、本地美食店铺', 4),
('文旅活动', '节庆、展览、演出类临时活动', 5);

-- ✅ visitor user_id 和 sys_user 的user_id一一对应
INSERT INTO visitor (user_id, nickname, gender, phone, avatar, register_time) VALUES
(1, '海风', '男', '13800000001', '/avatar/1.jpg', '2026-05-01 09:20:00'),
(2, '阿柠', '女', '13800000002', '/avatar/2.jpg', '2026-05-02 10:15:00'),
(3, '珠海过客', '男', '13800000003', '/avatar/3.jpg', '2026-05-03 14:30:00'),
(4, '小晚', '女', '13800000004', '/avatar/4.jpg', '2026-05-04 08:50:00'),
(5, '星野', '男', '13800000005', '/avatar/5.jpg', '2026-05-05 11:22:00'),
(6, '橘子海', '女', '13800000006', '/avatar/6.jpg', '2026-05-06 16:10:00'),
(7, '阿凯', '男', '13800000007', '/avatar/7.jpg', '2026-05-07 09:45:00'),
(8, '柒柒', '女', '13800000008', '/avatar/8.jpg', '2026-05-08 13:20:00'),
(10, '禾禾', '女', '13800000010', '/avatar/10.jpg', '2026-05-10 10:05:00');

-- ==========================================
-- 第三部分：成员2 文旅资源、开放时段、文旅活动模拟数据
-- ==========================================
INSERT INTO tourism_resource(resource_name,category_id,region_id,address,description,cover_image,avg_score,review_count,contact_phone,opening_hours,ticket_price,merchant_id)
VALUES
('珠海渔女景区',1,2,'珠海市香洲区情侣中路','珠海地标海边景区，适合散步看海','/img/zhuhai_girl.jpg',4.6,126,'0756-8888111','08:00-18:00',0.00,NULL),
('珠海博物馆',2,2,'珠海市香洲区银桦路168号','展示珠海历史人文变迁','/img/museum.jpg',4.8,89,'0756-2222333','09:00-17:00 周一闭馆',0.00,2),
('日月贝大剧院',3,2,'珠海市香洲区野狸岛','海上歌剧院，文艺演出场馆','/img/riyuebei.jpg',4.7,210,'0756-6666777','10:00-22:00',80.00,3),
('横琴长隆海洋王国',1,3,'珠海市金湾区横琴新区','大型海洋主题乐园','/img/changlong.jpg',4.5,520,'0756-5555999','10:00-21:30',350.00,NULL),
('斗门古街',1,4,'珠海市斗门区斗门镇','百年古街，岭南风情','/img/doumen_street.jpg',4.3,76,'0756-3333444','全天开放',0.00,NULL),
('湾仔海鲜大排档',4,2,'珠海市香洲区湾仔街道','本地海鲜美食商户','/img/seafood.jpg',4.2,145,'0756-7777888','11:00-23:00',0.00,4);

INSERT INTO open_slot(resource_id,visit_date,time_period,total_quota,remaining_quota)
VALUES
(1,'2026-11-23','09:00-12:00',200,142),
(1,'2026-11-23','14:00-17:00',200,160),
(2,'2026-11-23','09:00-11:30',120,88),
(2,'2026-11-23','14:00-16:30',120,95),
(4,'2026-11-23','10:00-14:00',300,210),
(4,'2026-11-23','15:00-20:00',300,230);

INSERT INTO tourism_activity(activity_name,resource_id,activity_type,start_time,end_time,activity_desc,total_quota,remaining_quota,organizer)
VALUES
('渔女海边音乐节',1,'演出','2026-11-25 19:30:00','2026-11-25 21:30:00','海边户外音乐演出',800,620,'珠海市文旅局'),
('博物馆非遗展览',2,'展览','2026-11-22 09:00:00','2026-12-10 17:00:00','岭南非遗实物展览',300,240,'珠海博物馆');

-- ==========================================
-- 第四部分：成员3 预约、核销、游览记录模拟数据
-- ==========================================
INSERT INTO reservation(reservation_no,visitor_id,resource_id,slot_id,visit_date,visitor_count,status,reserve_time,cancel_time)
VALUES
('RS202611230001',1,1,1,'2026-11-23',2,0,'2026-11-21 10:20:00',NULL),
('RS202611230002',2,2,3,'2026-11-23',1,1,'2026-11-21 11:10:00',NULL),
('RS202611230003',3,4,5,'2026-11-23',3,2,'2026-11-21 14:05:00','2026-11-22 09:30:00'),
('RS202611230004',4,1,2,'2026-11-23',2,0,'2026-11-21 15:40:00',NULL),
('RS202611230005',5,4,6,'2026-11-23',4,3,'2026-11-20 16:10:00',NULL);

INSERT INTO verification_record(reservation_id,verify_time,operator_id,verify_remark)
VALUES
(2,'2026-11-23 09:42:00',2,'正常扫码核销');

-- 修复：补齐NOT NULL必填字段 visitor_id、resource_id，取自reservation_id=2记录
INSERT INTO visit_record(reservation_id, visitor_id, resource_id, visit_date, is_reviewed)
VALUES
(2, 2, 2, '2026-11-23', 1);

-- ==========================================
-- 第五部分：成员4 评价、图片、回复、投诉模拟数据
-- ==========================================
INSERT INTO review(visit_id,visitor_id,resource_id,rating,content,review_time,is_anonymous,status)
VALUES
(1,2,2,5,'珠海博物馆展品丰富，环境安静，非常值得过来参观','2026-11-23 11:20:00',0,1);

INSERT INTO review_image(review_id,image_url,sort)
VALUES
(1,'/upload/review/rev001_01.jpg',1),
(1,'/upload/review/rev001_02.jpg',2);

INSERT INTO review_reply(review_id,replier_id,content,reply_time)
VALUES
(1,4,'感谢您参观珠海博物馆，期待您再次莅临','2026-11-23 14:10:00');

INSERT INTO complaint(complaint_no,visitor_id,resource_id,complaint_type,content,status,handler_id,handle_result,handle_time)
VALUES
('CP20261122001',3,4,'票务','线上预约页面加载缓慢，希望优化系统','2',3,'已反馈技术部门优化前端页面','2026-11-22 15:20:00');

-- ==========================================
-- 第六部分：成员2 文旅资源域数据扩充（2026-11-28 新增）
-- 说明：不指定显式主键，由 AUTO_INCREMENT 接管，避免与既有数据主键冲突
-- 边界场景覆盖：满额时段 / 关闭时段 / 维护中资源 / 下架资源 / 逻辑删除 / 无评分新资源
--          / 无联系电话 / 活动四态（草稿 0、发布 1、结束 2、取消 3）
-- 字典对齐：region 1=珠海市 2=香洲区 3=金湾区 4=斗门区
--           category 1=景区 2=博物馆 3=文化场馆 4=美食商户 5=文旅活动
-- ==========================================
INSERT INTO tourism_resource
    (resource_name,category_id,region_id,address,contact_phone,description,cover_image,avg_score,review_count,status)
VALUES
('圆明新园',        1,2,'珠海市香洲区九洲大道兰埔','0756-8661666','按北京圆明园1:1比例部分还原的皇家园林景区。','/img/r3.jpg', 4.3,640,1),
('石景山公园',      1,2,'珠海市香洲区景山路石景山',NULL,'市区山体公园，可俯瞰香炉湾全景，含观光索道。','/img/r4.jpg', 4.2,350,1),
('海滨公园',        1,2,'珠海市香洲区海滨南路',NULL,'老牌城市公园，草坪开阔，适合亲子休闲。',NULL, 4.1,280,1),
('板樟山森林公园',  1,2,'珠海市香洲区板樟山',NULL,'城市森林公园，山顶可远眺澳门与港珠澳大桥。','/img/r7.jpg', 4.4,410,2),
('金台寺景区',      1,4,'珠海市斗门区黄杨山北麓','0756-5799123','斗门著名佛教寺院，依山傍水。','/img/r10.jpg', 4.5,260,1),
('金湖公园',        1,3,'珠海市金湾区金湖大道',NULL,'金湾主城区滨水公园，湖景步道适合骑行。',NULL, 0.0,0,1),
('珠海规划展览馆',  2,2,'珠海市香洲区海虹路','0756-3328122','展示珠海城市总体规划与重大工程模型。','/img/r14.jpg', 4.4,320,1),
('容闳博物馆',      2,2,'珠海市香洲区南屏镇南湾大道',NULL,'纪念中国留学之父容闳的专题博物馆。',NULL, 4.3,150,1),
('华发中演大剧院',  3,2,'珠海市香洲区湾仔南湾大道华发世纪城','0756-8899999','国际标准剧院，常年引进高品质剧目。','/img/r19.jpg', 4.6,460,1),
('珠海市文化馆',    3,2,'珠海市香洲区新香洲香华路','0756-2666888','公共文化服务阵地，常年举办公益展览与培训。','/img/r21.jpg', 4.4,240,1),
('得月舫海鲜舫',    4,2,'珠海市香洲区情侣中路野狸岛码头','0756-2116688','老字号海上餐厅，主打粤式海鲜。','/img/r23.jpg', 4.4,690,1),
('湾仔海鲜街发记',  4,2,'珠海市香洲区湾仔江海路海鲜街','0756-8822345','湾仔海鲜街人气商户，现点现做。','/img/r24.jpg', 4.3,480,1),
('唐家湾茶果铺',    4,2,'珠海市香洲区唐家湾镇山房路',NULL,'市级非遗唐家湾茶果制作技艺传承店铺。','/img/r27.jpg', 4.6,210,1),
('斗门虾米糍老铺',  4,4,'珠海市斗门区斗门镇旧街',NULL,'斗门传统小吃虾米糍，本地人从小吃到大。',NULL, 4.5,160,1),
('旧石场遗址公园',  1,3,'珠海市金湾区三灶镇旧石场',NULL,'园区整修中暂停对外，暂不可预约。',NULL, 3.8,60,0),
('废弃渔港展示区',  2,4,'珠海市斗门区白蕉镇',NULL,'设施老化关闭改造，数据保留仅作历史记录。',NULL, 3.5,40,0);

-- 边界：逻辑删除资源（不出现在公开视图）
UPDATE tourism_resource SET is_deleted = 1 WHERE resource_name = '废弃渔港展示区';

-- 开放时段扩充：满额 / 关闭 两种边界显式覆盖
INSERT INTO open_slot(resource_id,visit_date,time_period,total_quota,remaining_quota,status)
SELECT r.resource_id, s.visit_date, s.time_period, s.total_quota, s.remaining_quota, s.status
FROM (
    SELECT '圆明新园' AS rname,       DATE '2026-12-01' AS visit_date, '09:00-12:00' AS time_period, 800  AS total_quota, 0    AS remaining_quota, 1 AS status
    UNION ALL SELECT '石景山公园',     '2026-12-01','09:00-12:00',300, 300, 1
    UNION ALL SELECT '海滨公园',       '2026-12-02','08:00-18:00',2000,1500,1
    UNION ALL SELECT '金台寺景区',     '2026-12-02','08:00-17:00',600, 120, 1
    UNION ALL SELECT '珠海规划展览馆', '2026-12-03','09:00-12:00',500, 80,  1
    UNION ALL SELECT '珠海规划展览馆', '2026-12-03','14:00-17:00',500, 500, 1
    UNION ALL SELECT '华发中演大剧院', '2026-12-05','19:00-22:00',1200,860, 1
    UNION ALL SELECT '珠海市文化馆',   '2026-12-04','09:00-17:00',400, 50,  1
    UNION ALL SELECT '得月舫海鲜舫',   '2026-12-01','11:00-14:00',200, 180, 1
    UNION ALL SELECT '湾仔海鲜街发记', '2026-12-01','17:00-21:00',150, 20,  1
    UNION ALL SELECT '唐家湾茶果铺',   '2026-12-06','10:00-16:00',100, 0,   0
    UNION ALL SELECT '金湖公园',       '2026-12-07','08:00-18:00',1000,0,   1
) s
JOIN tourism_resource r ON r.resource_name = s.rname AND r.is_deleted = 0;

-- 文旅活动扩充：状态四态全覆盖（0草稿 1已发布 2已结束 3已取消）
INSERT INTO tourism_activity
    (activity_name,resource_id,activity_type,start_time,end_time,activity_desc,total_quota,remaining_quota,organizer,status)
SELECT a.activity_name, r.resource_id, a.activity_type, a.start_time, a.end_time,
       a.activity_desc, a.total_quota, a.remaining_quota, a.organizer, a.status
FROM (
    SELECT '长隆海洋王国夜场烟花汇演' AS activity_name,'横琴长隆海洋王国' AS rname,'演出' AS activity_type,
           TIMESTAMP '2026-12-01 20:00:00' AS start_time, TIMESTAMP '2026-12-01 20:30:00' AS end_time,
           '园区闭园前烟花与水上表演。' AS activity_desc, 8000 AS total_quota, 6200 AS remaining_quota,'长隆集团' AS organizer, 1 AS status
    UNION ALL SELECT '原创歌剧星辰大海','日月贝大剧院','演出',TIMESTAMP '2026-12-05 19:30:00',TIMESTAMP '2026-12-05 21:30:00','珠海大剧院年度原创歌剧剧目。',1200,860,'珠海大剧院',1
    UNION ALL SELECT '唐家湾茶果非遗体验课','唐家湾茶果铺','体验',TIMESTAMP '2026-12-06 14:00:00',TIMESTAMP '2026-12-06 16:00:00','非遗传承人现场教学，含材料费。',30,30,'珠海市非遗中心',1
    UNION ALL SELECT '市文化馆公益书画展','珠海市文化馆','展览',TIMESTAMP '2026-12-08 09:00:00',TIMESTAMP '2026-12-08 17:00:00','筹备中的公益展览，尚未发布。',300,300,'珠海市文化馆',0
    UNION ALL SELECT '圆明新园秋季灯光节','圆明新园','节庆',TIMESTAMP '2026-11-27 19:00:00',TIMESTAMP '2026-11-27 22:30:00','因场地维护取消举办。',2000,2000,'圆明新园管理处',3
    UNION ALL SELECT '海洋王国万圣主题夜','横琴长隆海洋王国','演出',TIMESTAMP '2026-11-01 18:00:00',TIMESTAMP '2026-11-01 23:00:00','已举办的季节主题活动。',6000,6000,'长隆集团',2
) a
JOIN tourism_resource r ON r.resource_name = a.rname AND r.is_deleted = 0;

-- 数据自查：
--   SELECT COUNT(*) FROM tourism_resource;   -- 预期 22（6 原有 + 16 新增，含 1 条逻辑删除）
--   SELECT COUNT(*) FROM open_slot;          -- 预期 18
--   SELECT COUNT(*) FROM tourism_activity;   -- 预期 8
--   SELECT COUNT(*) FROM v_resource_public;  -- 预期 19（排除下架/维护中/已删除）
--   SELECT COUNT(*) FROM open_slot WHERE remaining_quota = total_quota;  -- 满额时段

-- ==========================================
-- 第七部分：坐标 / 点赞 / 公告 / 系统配置（2026-11-28 新增）
-- 说明：坐标为 WGS-84 真实 POI 口径；同区相近点位已刻意错开，
--       最近两点约 675 米，地图打点不会重叠。
-- ==========================================
UPDATE tourism_resource r
JOIN (
              SELECT '珠海渔女景区'       AS n, 113.5884 AS lng, 22.2615 AS lat
    UNION ALL SELECT '珠海博物馆',             113.5740, 22.2695
    UNION ALL SELECT '日月贝大剧院',           113.5892, 22.2834
    UNION ALL SELECT '横琴长隆海洋王国',       113.5332, 22.1010
    UNION ALL SELECT '斗门古街',               113.2940, 22.2075
    UNION ALL SELECT '湾仔海鲜大排档',         113.5305, 22.2015
    UNION ALL SELECT '圆明新园',               113.5285, 22.2350
    UNION ALL SELECT '石景山公园',             113.5836, 22.2660
    UNION ALL SELECT '海滨公园',               113.5906, 22.2700
    UNION ALL SELECT '板樟山森林公园',         113.5560, 22.2560
    UNION ALL SELECT '金台寺景区',             113.2350, 22.2380
    UNION ALL SELECT '金湖公园',               113.3630, 22.1470
    UNION ALL SELECT '珠海规划展览馆',         113.5790, 22.2740
    UNION ALL SELECT '容闳博物馆',             113.5010, 22.2200
    UNION ALL SELECT '华发中演大剧院',         113.5240, 22.2130
    UNION ALL SELECT '珠海市文化馆',           113.5450, 22.2790
    UNION ALL SELECT '得月舫海鲜舫',           113.5945, 22.2885
    UNION ALL SELECT '湾仔海鲜街发记',         113.5355, 22.2065
    UNION ALL SELECT '唐家湾茶果铺',           113.5931, 22.3591
    UNION ALL SELECT '斗门虾米糍老铺',         113.3020, 22.2140
    UNION ALL SELECT '旧石场遗址公园',         113.4000, 22.0500
    UNION ALL SELECT '废弃渔港展示区',         113.3200, 22.2400
) c ON c.n = r.resource_name
SET r.lng = c.lng, r.lat = c.lat, r.coord_source = '腾讯地图POI';

UPDATE review SET like_count = 42 WHERE review_id = 1;

INSERT INTO notice(title, body, publish_date, status) VALUES
('港珠澳大桥观光专线恢复运营', '自 12 月 1 日起，港珠澳大桥观光专线恢复每日 3 班，可通过本平台“文旅活动”栏目预约。', '2026-11-27', 1),
('横琴长隆海洋王国 12 月夜场延长', '12 月 1 日至 12 月 31 日，海洋王国夜场延长至 21:30，烟花汇演每晚 20:00 开始。', '2026-11-26', 1),
('斗门古街非遗市集周末开市', '每周六、周日在斗门古街举办非遗市集，唐家湾茶果、斗门虾米糍等现场制作体验。', '2026-11-25', 1);

INSERT INTO sys_setting(setting_key, setting_value) VALUES
('reviews_open', '1'),
('admin_code', 'admin123');
