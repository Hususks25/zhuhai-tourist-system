# 珠海文旅服务与游客评价数据系统

> 数据库系统综合实践 · B 类实验项目
> 技术栈：FastAPI + SQLAlchemy + MySQL 8.0 / Vue 3 + TypeScript + Vite + ECharts

一个面向珠海市文旅场景的「资源—预约—评价—统计—系统管理」一体化示范系统，
覆盖数据库设计（E-R、视图、索引、触发器、存储过程、角色授权）、后端 REST API、
前端数据看板与并发压测，可直接用于课程验收与答辩演示。

---

## 1. 目录结构

```plaintext
zhuhai_tourism_system/
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── common/          # 数据库连接、鉴权、统一响应、日志、权限、密码策略
│   │   ├── config/          # settings.py（环境变量 / .env 读取）
│   │   └── modules/
│   │       ├── base/        # 基础字典（区域、资源类别）
│   │       ├── resource/    # 文旅资源、开放时段
│   │       ├── reservation/ # 预约游览（创建 / 取消 / 核销）
│   │       ├── review/      # 评价与投诉
│   │       ├── stat/        # 统计分析
│   │       ├── system/      # 登录、用户、角色、审计日志、密码策略
│   │       └── compat/      # 前端兼容层（spots / reviews / tickets / notices / settings）
│   ├── .env.example         # 配置模板（复制为 .env 后填写）
│   ├── requirements.txt
│   └── stress_test_reservation.py
├── fronted/                 # Vue 3 前端（注意目录名沿用原项目拼写）
│   ├── src/
│   └── .env.example
├── sql/                     # 建库建表 → 视图 → 索引 → 测试数据 → 授权 → 增量补丁
├── scripts/                 # backup / restore（.sh 与 .bat 双版本）、接口冒烟测试
├── docs/                    # 需求、数据库设计、安全设计、压测/备份演练记录等
└── backups/                 # 备份输出目录（.sql 不入库，仅保留空目录占位）
```

> 课程提交用的 Word 版《操作手册》与《综合实践报告》为二进制大文件，仓库内只保留 Markdown 文档，故未纳入版本库。

---

## 2. 快速开始

### 2.1 环境要求

| 组件 | 版本 |
| --- | --- |
| Python | 3.10+（开发验证 3.13） |
| MySQL | 8.0（需支持 `utf8mb4`、窗口函数、CTE） |
| Node.js | 18+（开发验证 20/22） |

### 2.2 初始化数据库

按顺序在 MySQL 中执行 `sql/` 下的脚本（`--default-character-set=utf8mb4` 建议显式指定）：

```bash
cd zhuhai_tourism_system/sql
mysql -uroot -p --default-character-set=utf8mb4 < 01_create_database.sql
mysql -uroot -p --default-character-set=utf8mb4 < 02_create_tables.sql
mysql -uroot -p --default-character-set=utf8mb4 < 03_create_views.sql
mysql -uroot -p --default-character-set=utf8mb4 < 04_create_indexes.sql
mysql -uroot -p --default-character-set=utf8mb4 < 05_insert_test_data.sql
mysql -uroot -p --default-character-set=utf8mb4 < 06_security_grants.sql   # 可选：数据库级四角色账号
mysql -uroot -p --default-character-set=utf8mb4 < 07_member2_alter.sql
mysql -uroot -p --default-character-set=utf8mb4 < 08_fix_login_password.sql # 修正 10 个测试账号口令哈希
mysql -uroot -p --default-character-set=utf8mb4 < 09_seed_bulk_data.sql    # 批量数据（统计图表更好看）
```

> `08` 必须在 `05` 之后执行，否则演示账号无法登录（`05` 里是占位哈希）。

### 2.3 配置后端

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
```

编辑 `backend/.env`，至少填 `DB_PASSWORD`；`JWT_SECRET_KEY` 建议换成随机串：

```bash
python -c "import secrets;print(secrets.token_urlsafe(48))"
```

### 2.4 启动后端

```bash
uvicorn app.main:app --reload --port 8000
```

- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>（同时探库，返回 `database` 与 `table_count`）

### 2.5 启动前端

```bash
cd fronted
npm install
cp .env.example .env.local   # 默认 VITE_API_BASE=http://localhost:8000/api
npm run dev                  # 默认 http://localhost:5180
```

生产构建：`npm run build`（含 `vue-tsc` 类型检查），产物在 `fronted/dist`。

### 2.6 演示账号

| 账号 | 角色 | 密码 |
| --- | --- | --- |
| admin01 | 系统管理员 | `123456` |
| staff01 / staff02 | 景区工作人员 | `123456` |
| merchant01 / merchant02 | 文旅商户 | `123456` |
| visitor01 | 游客 | `123456` |

---

## 3. 接口一览（47 个端点）

| 模块 | 代表接口 |
| --- | --- |
| 运维自检 | `GET /api/health` |
| 基础字典 | `GET /api/base/region/list`、`/api/base/category/list`、`/api/base/visitor/list` |
| 文旅资源 | `GET /api/resource/list`、`/api/resource/search`、`/api/resource/activity/list`、`/api/resource/slot/list` |
| 预约游览 | `POST /api/reservation/create`、`/api/reservation/cancel`、`/api/reservation/verify`、`GET /api/reservation/list` |
| 评价投诉 | `POST /api/review/submit`、`/api/review/reply`、`GET /api/review/list`、`POST /api/review/complaint/submit`、`/api/review/complaint/handle` |
| 统计分析 | `GET /api/stat/hot_resource_top`、`/api/stat/region_visitor`、`/api/stat/reserve_trend`、`/api/stat/satisfaction_overview`、`/api/stat/score_satisfaction` |
| 系统管理 | `POST /api/system/login`、`GET /api/system/me`、`/api/system/user/list`、`/api/system/role/list`、`/api/system/log/list`、`/api/system/password-policy`、`POST /api/system/change-password` |
| 前端兼容层 | `/api/spots`、`/api/reviews`、`/api/tickets`、`/api/notices`、`/api/settings`、`/api/stats/*` |
| 后台代码校验 | `PUT /api/admin/code` |

### 统一响应结构

所有接口（含错误）均返回 `{ code, message, data }`：

- `code = 200` 表示业务成功，HTTP 状态码同样为 200；
- 业务失败（如密码错误、名额不足）返回 `code = 400`，HTTP 仍为 200，**前端以 `code` 判定**；
- 参数校验失败返回 HTTP 422 + `code = 422`，`data.errors` 给出逐字段原因；
- 未捕获异常返回 HTTP 500 + `code = 500`，堆栈只进日志不出响应。

---

## 4. 安全与配置

1. **配置外置**：`backend/app/config/settings.py` 按「进程环境变量 > `backend/.env` > 内置默认值」读取配置，仓库内不含任何真实口令。
2. **不进版本库的文件**：`backend/.env`、`fronted/.env.local`、`backend/.venv`、`fronted/node_modules`、`fronted/dist`、`backups/*.sql` 及两份历史导出 SQL，均已写入 `.gitignore`。
3. **可选强鉴权**：默认 `AUTH_ENFORCE=0`、`MAC_ENFORCE=0`，保证答辩演示与既有脚本不受影响；置为 `1` 后 `/api/system/*` 需携带 `Authorization: Bearer <token>`，并按角色安全级别做强制存取控制。
4. **口令存储**：用户口令以 `PBKDF2-SHA256(salt)` 存储，改密接口带复杂度校验（见 `docs/安全设计文档.md`）。
5. **备份恢复**：`bash scripts/backup.sh` / `restore.sh`（Windows 下双击 `.bat` 亦可），会做完整性自检、恢复前自动兜底备份与行数对比。

---

## 5. 自检与压测

```bash
# 接口冒烟（健康检查 → 登录 → 资源 → 预约 → 评价 → 统计）
python scripts/api_smoke_test.py
# 强制鉴权 / MAC 模式
python scripts/api_smoke_test.py http://127.0.0.1:8001 --with-auth --with-mac

# 预约并发压测（验证名额不超卖）
python backend/stress_test_reservation.py
```

---

## 6. 文档索引

| 文档 | 说明 |
| --- | --- |
| `docs/需求规格说明书.md` | 功能与非功能需求 |
| `docs/数据库设计文档.md` | E-R、表结构、视图、索引、触发器 |
| `docs/安全设计文档.md` | 四类数据库角色、口令策略、审计 |
| `docs/角色权限与登录对接说明.md` | 登录链路与权限矩阵对接细节 |
| `docs/并发测试报告.md` | 预约抢名额压测结论 |
| `docs/备份恢复演练记录.md` | 备份/恢复完整演练 |
| `docs/项目验收清单.md` | 验收项逐条对照 |
| `docs/本次改动文件清单.md` | 迭代改动记录 |
