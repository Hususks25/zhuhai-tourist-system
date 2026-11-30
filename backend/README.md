# 珠海文旅服务与游客评价数据系统 ——后端 FastAPI
> 数据库综合实践课程设计后端工程
Python版本：3.13，数据库：MySQL 8.0

## 目录结构
```plaintext
backend
├── app
│   ├── common          # 公共工具：数据库连接、密码工具、统一响应、日志
│   ├── config           # 项目配置 settings.py
│   └── modules         # 业务模块
│       ├── base         # 基础字典（区域、资源类别）
│       ├── reservation  # 预约游览模块
│       ├── review        # 评价投诉模块
│       ├── resource          # 文旅资源模块
│       ├── stat          # 统计分析模块
│       └── system        # 系统管理模块（登录、用户、角色、审计日志）
├── stress_test_reservation.py   # 预约并发压测脚本
├── requirements.txt             # Python 依赖列表
└── README.md  
```

## 环境部署步骤
### 1.安装依赖
```powershell
cd D:\Study\DataBaseBigHomeWork\zhuhai_tourism_system\backend
pip install -r requirements.txt
```

### 2. 数据库准备

执行 sql 目录脚本，顺序：
`01_create_database.sql` → `02_create_tables.sql` → `03_create_views.sql` → `04_create_indexes.sql` → `05_insert_test_data.sql` → `06_security_grants.sql`

修改 `app/config/settings.py`，填写自己 MySQL 连接账号密码。

### 3. 启动后端服务
uvicorn app.main:app --reload

启动成功后访问 Swagger 接口文档：

> 
> [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 测试账号（全部密码：`123456`）

| 账号 | 角色 | 用户类型 |
|------|----------|----------|
| admin01 | 系统管理员 | 3 |
| staff01 | 景区工作人员 | 2 |
| staff02 | 景区工作人员 | 2 |
| merchant01 | 文旅商户 | 1 |
| merchant02 | 文旅商户 | 1 |
| visitor01 | 游客 | 0 |


## 并发压测复现

1. MySQL 重置测试 slot_id=5 名额
```sql
USE zhuhai_tourism_db;
DELETE FROM reservation WHERE slot_id = 5;
UPDATE open_slot SET remaining_quota =5 WHERE slot_id=5;
```

2. PowerShell 执行压测脚本
```powershell
python stress_test_reservation.py
```

预期输出：成功 5 条，失败 4 条，无超卖。

## 重要业务说明
1. 预约下单使用 **InnoDB 事务 + SELECT ... FOR UPDATE 悲观行锁**，防止并发预约超卖。
2. 密码：SHA‑256 + 用户独立 salt 加盐哈希，拼接顺序为 **salt + 明文密码**。
3. 全部删除为逻辑删除 `is_deleted=1`，不物理删除数据。
4. 写操作同步写入审计表 sys_operation_log。

## 接口清单

- 基础字典：区域、资源类别、游客列表
- 文旅资源：资源列表、开放时段、文旅活动
- 预约游览：预约创建、核销、取消预约
- 评价投诉：提交评价、评价回复、提交投诉、处理投诉
- 统计模块：区域客流、热门资源 TOP、预约趋势、满意度统计
- 系统管理：登录 JWT、用户列表、角色权限、审计日志

## 常见问题

1. `ModuleNotFoundError: No module named 'jwt'`
```powershell
pip install pyjwt
```

2. mysqldump 不是内部命令：把 MySQL bin 目录加入系统 PATH 环境变量。
3. 登录报密码错误：核对 pwd_util.py 哈希拼接顺序 `salt + plain_pwd`。
