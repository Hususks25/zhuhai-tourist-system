# 珠海文旅服务与游客评价数据系统 · 前端

Vue 3.5 + TypeScript 5.7 + Vite 6 + Pinia 2 + ECharts 5.6。

数据来源两种模式，**同一套代码**：

| 模式 | 触发条件 | 说明 |
|---|---|---|
| 本地演示 | 未配置 `VITE_API_BASE`（默认） | 数据在 `src/stores/app.ts`，不发任何网络请求，可离线/双击运行 |
| 后端接口 | `.env.local` 填了 `VITE_API_BASE` | 启动时并发拉 7 个接口，每个独立降级；见第 7 节 |

---

## 0. 三种运行方式（从最省事到最标准）

### 方式一 · 双击即用（不需要 Node，不需要装任何东西）

打开 `一键运行/珠海文旅大屏.html`，双击它，浏览器直接跑起来。

- 单文件 1.2MB，HTML + CSS + JS 已全部内联，**没有任何外部依赖**
- 用 Chrome / Edge / Firefox 打开都可以
- 缺点：改代码不会自动生效（要重新构建单文件）

重新生成这个单文件：

```bash
npm install
npm run build:single     # 产出 dist-single/珠海文旅大屏.html
```

### 方式二 · Windows 一键启动（推荐日常开发用）

双击 `一键运行/启动.bat`：

1. 自动检测是否装了 Node.js（没装会提示去 nodejs.org 下）
2. 首次运行自动 `npm install`
3. 启动开发服务器并自动打开浏览器 → `http://localhost:5180`

Mac / Linux 双击 `一键运行/启动.sh`（首次需 `chmod +x 启动.sh`，或在终端里 `bash 启动.sh`）。

需要 Node.js **18 以上**（推荐 20 LTS）。

### 方式三 · 标准命令行

```bash
cd fronted
npm install
npm run dev        # → http://localhost:5180
```

---

## 1. 入口在哪

只有一条链路，没有路由：

```
index.html                 ← 浏览器加载的第一个文件（挂载点 #app）
└─ /src/main.ts            ← 唯一 JS 入口：创建 app、装 Pinia、引全局样式
   ├─ /src/styles/tokens.css   设计令牌（颜色、阴影、字号、圆角）
   ├─ /src/styles/ui.css       主按钮样式
   └─ /src/App.vue         壳层：浮动侧边栏 + 顶栏 + 五个业务视图 + 弹层
      ├─ components/ResourceMap.vue    珠海地图打点
      ├─ components/BookingModal.vue   预约时段弹层
      ├─ components/ReviewSection.vue  评论区
      ├─ components/TicketBoard.vue    投诉工单看板
      ├─ components/StatsPanel.vue     折线磁吸 + 码表 + 饼图
      ├─ components/AdminPanel.vue     管理控制台
      └─ components/HelpPopover.vue    帮助弹层 + 虚空输入
```

页面切换靠 `App.vue` 里的 `view` 变量（`resources / booking / review / ticket / stats`），**不是路由**，所以刷新不会 404。

## 2. 访问地址

启动后控制台会打印地址，默认：

| 场景 | 地址 |
|---|---|
| 开发服务器 | **http://localhost:5180** |
| 端口被占用时 | Vite 自动顺延，看控制台实际打印的 5181 / 5182… |
| 生产构建预览 | `npm run build && npm run preview` → **http://localhost:4173** |
| 单文件直开 | 双击 `一键运行/珠海文旅大屏.html`，地址栏是 `file:///...` |

其它命令：

```bash
npm run build        # 类型检查 + 构建，产物在 dist/
npm run typecheck    # 只做 vue-tsc 类型检查
npm run verify:coords# 校验景点经纬度是否落在所属行政区（见第 4 节）
```

## 3. 管理员入口（隐藏键盘输入）

页面上**没有任何输入框、没有提示文字**，看不到入口。三步：

1. 点主页右上角 **24px 的圆圈「?」** → 弹出「帮助与反馈」。
2. **在弹窗内点一下**（任意位置）→ 弹窗周边背景变暗，进入监听状态。
3. 直接敲键盘输入 **`admin123`**（英文字符）→ 弹层自动关闭，直接进入管理控制台。

技术说明（`src/components/HelpPopover.vue`）：

- 监听挂在 `window` 的 `keydown` 上，**只在弹窗打开且已被点击（`armed`）后才生效**
- 只接受 `a-z 0-9` 单字符，**中文、符号、输入法组合态（`isComposing`）一律忽略**
- 大小写不敏感（`ADMIN123` 同样有效）
- 焦点在 `input` / `textarea` / `contenteditable` 内时不累积，**不会干扰「问题反馈」文本框**
- 用滑动窗口匹配：先打了别的内容，最后打出 `admin123` 也能命中
- 点弹窗外区域关闭弹层时，监听自动移除

口令存在 `src/stores/app.ts` 的 `adminCode`，可在控制台「虚空输入权限」里改，
**只能设为 4–12 位英文或数字**（否则键盘输入打不出来）。

> ⚠️ 这是纯前端演示方案，口令写在代码里，任何人查看源码都能拿到。上线前必须换成后端鉴权。

## 4. 地图与坐标数据

### 4.1 底图从哪来

`src/data/zh.json` —— 珠海市三区（香洲 / 斗门 / 金湾）GeoJSON，坐标系为 **WGS-84 / CGCS2000**（与 DataV 阿里地理、ESRI 一致）。ECharts 通过 `registerMap('zhuhai-pale', ...)` 直接注册，**不做 GCJ-02 纠偏**。

### 4.2 景点坐标写在哪

`src/stores/app.ts` → `spots` 数组。每条结构：

```ts
{
  id: 's2',
  name: '长隆海洋王国',
  district: '香洲区',                 // 必须与 zh.json 的区名完全一致
  category: '乐园',
  coord: [113.5332, 22.1010],        // [经度, 纬度]
  address: '香洲区横琴镇富祥湾长隆国际海洋度假区',
  coordSource: '维基百科',            // 腾讯地图POI / 维基百科 / 管理员校准 / 待补录
  intro: '...',
  rating: 4.7, visitors: 16890, closed: false,
}
```

**坐标顺序是 `[经度, 纬度]`**，写反会跑到南极附近，这是最常见的错。

### 4.3 怎么验证坐标对不对

```bash
npm run verify:coords
```

脚本会把每个景点丢进三区多边形做点在多边形内判断，输出「声称区 / 实际命中区 / 距区界」。命中不一致的就是坐标写错了。

### 4.4 怎么修

两条路，推荐第二条：

- **改数据**：直接改 `spots[i].coord`，再跑 `npm run verify:coords` 复核。
- **地图点选**（不用手敲经纬度）：进入管理员模式 → 管理控制台 → **坐标校准** → 左栏点选景点 → 右栏地图上点一下正确位置 → 点「应用坐标」。坐标会写成 `coordSource: '管理员校准'`。

### 4.5 视野（本岛 / 全域）

地图右上角有两个小按钮：

- **本岛**（默认）：视野框 `[[113.05, 22.47], [113.78, 21.94]]`，三区主体居中铺满
- **全域**：视野框 `[[113.05, 22.48], [114.37, 21.78]]`，含外伶仃岛（114.03）等东部列岛

实现用的是 `geo.boundingCoords` + `series[0].boundingCoords` **两处都要设**：

```ts
geo:   { boundingCoords: SCOPE[scope] }   // 给 scatter / effectScatter 的坐标系
series:[{ type: 'map', boundingCoords: SCOPE[scope] }]  // 给多边形本身
```

只设其中一个，点和区块会各走一套坐标系、整体错开（本项目踩过这个坑，表现为所有景点一起偏移十几公里）。

### 4.6 坐标系陷阱

如果从**高德**或**腾讯**地图抄坐标，那是 **GCJ-02**，与底图（WGS-84）有 **约 500m 偏移**。两种解法：

1. 用 WGS-84 来源（维基百科 / OSM / 天地图 / DataV）。
2. 保留 GCJ-02 但做纠偏：`wgs = gcj - delta(lng, lat)`，在 `ResourceMap.vue` 渲染前统一减一次。

本项目当前只在 `verify:coords` 里验证「是否落对行政区」，500m 级偏移肉眼看不出，但接真实 POI 库时必须处理。

## 5. 目录结构

```
fronted/
├─ 一键运行/                  ★ 不装环境也能跑
│  ├─ 珠海文旅大屏.html       单文件版，双击即开
│  ├─ 启动.bat               Windows 一键启动（自动装依赖 + 开浏览器）
│  └─ 启动.sh                Mac / Linux 一键启动
├─ index.html                 源码入口 HTML
├─ package.json               依赖与脚本
├─ vite.config.ts             构建配置（base: './'，端口 5180）
├─ tsconfig.json              TS 配置
├─ .env.example               环境变量示例（接口地址 / 默认口令）
├─ .gitignore
├─ scripts/
│  ├─ verify-coords.mjs       坐标校验脚本
│  └─ build-single.mjs        打包成单文件 HTML
├─ src/
│  ├─ main.ts                 应用入口
│  ├─ App.vue                 壳层与五个视图
│  ├─ components/             7 个业务组件 + EChart 封装
│  ├─ stores/app.ts           ★ 全部数据与动作（接后端只改这里）
│  ├─ lib/
│  │  ├─ spring.ts            弹簧积分器（唯一动效来源）
│  │  ├─ useSpring.ts         交错入场
│  │  └─ squircle.ts          连续曲率圆角
│  ├─ styles/
│  │  ├─ tokens.css           设计令牌
│  │  └─ ui.css               主按钮
│  ├─ data/zh.json            珠海三区 GeoJSON
│  ├─ echarts.d.ts            ECharts 类型补丁
│  └─ vite-env.d.ts
└─ docs/
   ├─ 珠海文旅-需求确认清单.md
   ├─ 景点坐标核对表.csv       待你填写/核对的坐标表
   └─ preview/                11 张实机截图
```

## 6. 部署到云端 / 放进 `fronted` 目录的注意事项

### 6.1 不要上传的东西

- `node_modules/` —— 平台相关，Windows / Linux 不通用，云端重新 `npm install`
- `dist/` —— 构建产物，重新 `npm run build` 生成
- `.env`、`.env.local` —— 含密钥，只上传 `.env.example`

### 6.2 静态托管（推荐，最简单）

```bash
npm install
npm run build        # 产出 dist/
```

把 **`dist/` 里的内容**（不是 `dist` 文件夹本身）上传到云存储 / Nginx 站点根目录即可。

`vite.config.ts` 里已设 `base: './'`，所以：

- 放在域名根目录 → 直接可访问
- 放在 `https://xxx.com/zhuhai/` 这样的二级路径 → **也能用**，不用改配置
- 甚至直接双击打开 `dist/index.html`（file://）也能跑

### 6.3 若云端要跑 `npm run dev` 或 Node 服务

- 改 `vite.config.ts` 的 `server.host` 为 `'0.0.0.0'`（已经是）
- 端口按平台要求改（如 8080），或读环境变量：`port: Number(process.env.PORT) || 5180`
- 生产环境**不要**用 `vite dev` 对外，用 `npm run build` + 静态服务

### 6.4 常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| 页面白屏，控制台报 `Failed to resolve module specifier` | 直接打开 `index.html` 源码而非 `dist` | 先 `npm run build`，或 `npm run dev` |
| 地图不显示、只有文字 | `zh.json` 没被打包进去 / 编辑了 `registerMap` 名称不一致 | `ResourceMap.vue` 里 `registerMap('zhuhai-pale', ...)` 与 `geo.map` 必须同名 |
| 部署到子目录后资源 404 | `base` 被改成绝对路径 | 保持 `base: './'` |
| 端口冲突 | 5180 被占 | Vite 自动 +1，或改 `server.port` |
| Windows 上 `npm run build` 报 `vue-tsc` 不是命令 | 依赖没装全 | 删 `node_modules` 重装；**不要**把 macOS/Linux 的 `node_modules` 拷到 Windows |

### 6.5 关于文件夹名 `fronted`

你给的路径是 `...\zhuhai_tourism_system\fronted`，按此命名交付。若这是 `frontend` 的笔误，改名不影响任何代码（项目内没有任何地方硬编码 `fronted` 这个目录名），但**后端如果按路径代理静态资源，需要同步改**。

## 7. 接后端 / 接数据库

**接口层已经接好了**，不需要改组件代码：

```
src/api/client.ts       fetch 封装（超时 / 错误 / JSON / 可选 Cookie）
src/api/normalize.ts    字段映射（snake_case、lng+lat 分列、0/1 布尔 都能吃）
src/stores/app.ts       hydrate()    启动时并发拉 6 个接口，每个独立降级
                        loadSlots()  打开预约弹层时按需拉时段
                        actions.*    写操作（自动落库，接口缺失时本地兜底）
```

启用只需一步：在 `fronted/` 下新建 `.env.local`

```bash
VITE_API_BASE=http://localhost:8000/api
```

- 留空 → 走本地演示数据，不发任何请求（默认，双击单文件也用这个）
- 填了 → 启动后自动拉数据；**每个接口独立降级**，某个 404 只影响对应模块，不会白屏
- 侧边栏左下角显示「数据源：后端接口 / 本地演示」，接口异常时旁边出现红字，点开是接口自检面板（列出根地址 + 每个失败接口的具体错误）

后端用 Cookie 鉴权时再加一行 `VITE_API_CREDENTIALS=include`（默认不带 Cookie，避免 CORS 预检被 `*` 拦掉）。

⚠️ **浏览器不能直连数据库**，必须由后端提供 HTTP 接口。
7 个读接口的契约、12 个写接口的对应关系、字段映射表、表结构 SQL、最小 Express 示例、
排查步骤与安全清单，全部写在 **`docs/接入数据库说明.md`**。
