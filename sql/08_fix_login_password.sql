-- ============================================================
-- 08_fix_login_password.sql —— 修复 10 个测试账号的登录密码
--
-- 问题：05_insert_test_data.sql 里 sys_user.password_hash 全部是占位字符串
--       （'7c4a8d09f1e2...' 这种），用 README 写的 123456 登录一律「密码错误」。
--
-- 修复：按项目统一的算法重算 —— sha256(salt + 明文密码)，小写十六进制。
--       每个账号的 salt 保持库中原值不变，只替换 hash，因此：
--       ① 不影响任何人已建好的库；② 可重复执行（幂等）；③ 不改动 status 等其他字段。
--
-- 执行：mysql -uroot -p < 08_fix_login_password.sql
-- 验证：SELECT username, LEFT(password_hash,16) FROM sys_user ORDER BY user_id;
--       然后用 admin01 / 123456 调 POST /api/system/login 应返回 token。
-- ============================================================
USE zhuhai_tourism_db;

-- 10 个账号明文密码统一为 123456（与 README / 答辩演示一致）
UPDATE sys_user SET password_hash = '968fa45f2f83b811e11ec13350d31b30f68219ead381442367b1534a1b26320c' WHERE username = 'admin01';      -- salt a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6
UPDATE sys_user SET password_hash = 'cc0da446cb68cbf20aaeaff65c189dab12059ad44c5d702e2f8e4bec07e072f0' WHERE username = 'staff01';      -- salt b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7
UPDATE sys_user SET password_hash = '82bdb21dc23a3f37e6ea03f72d8461c70c97dc50681871673b2dfb2ce95f6629' WHERE username = 'staff02';      -- salt c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8
UPDATE sys_user SET password_hash = '406c515d9aa44775de104b33a1f9b88952ba407032798713da6cf4681f341953' WHERE username = 'merchant01';   -- salt d4e5f6a7b8c9d0e1f2a3b4c5d6e7f809
UPDATE sys_user SET password_hash = '95ceb123cacd548137a4f6f7ed636bc34ce636b467abb1833b3ab3f22586a52d' WHERE username = 'merchant02';   -- salt e5f6a7b8c9d0e1f2a3b4c5d6e7f80912
UPDATE sys_user SET password_hash = 'c9a9142fe8dc98fed874dfb4cab6e73203011ef6229f1bd6252352deb274fa82' WHERE username = 'visitor01';    -- salt f6a7b8c9d0e1f2a3b4c5d6e7f8091a2
UPDATE sys_user SET password_hash = '8988c6bed2d1011414ffa69b8e0b30d5a34bb848aae18f7db0553b5288617d2b' WHERE username = 'visitor02';    -- salt a7b8c9d0e1f2a3b4c5d6e7f8091a2b3
UPDATE sys_user SET password_hash = '84825785959682af2b699fc99dd1519a30c8c1096f07edca1e51e5c259f542a1' WHERE username = 'visitor03';    -- salt b8c9d0e1f2a3b4c5d6e7f8091a2b3c4
UPDATE sys_user SET password_hash = '85b3103f6d6a37ec42b69968faf43083b763c4201dd2bca3ce08e087adc01a98' WHERE username = 'visitor04';    -- salt c9d0e1f2a3b4c5d6e7f8091a2b3c4d5（该账号 status=0，仍按禁用处理）
UPDATE sys_user SET password_hash = 'ce81757f9735335c3f5129beae950e5a97a8b728b51d41ad9f4a7df752916755' WHERE username = 'visitor05';    -- salt d0e1f2a3b4c5d6e7f8091a2b3c4d5e6（该账号 status=2，锁定态，用于演示登录拦截）

-- 自查：确认 10 个账号的 hash 长度都是 64 且不再是占位串
SELECT user_id, username, real_name, status,
       CHAR_LENGTH(password_hash) AS hash_len,
       IF(password_hash LIKE '7c4a8d09%', '仍是占位值', '已重算') AS check_result
FROM sys_user
WHERE is_deleted = 0
ORDER BY user_id;
