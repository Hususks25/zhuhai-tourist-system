<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import ResourceMap from './components/ResourceMap.vue'
import BookingModal from './components/BookingModal.vue'
import StatsPanel from './components/StatsPanel.vue'
import ReviewSection from './components/ReviewSection.vue'
import TicketBoard from './components/TicketBoard.vue'
import AdminPanel from './components/AdminPanel.vue'
import HelpPopover from './components/HelpPopover.vue'
import LoginDialog from './components/LoginDialog.vue'
import { useApp } from './stores/app'
import { apiBase } from './api/client'
import { spring, type SpringHandle } from './lib/spring'
import { superellipseClip } from './lib/squircle'

const store = useApp()

type View = 'resources' | 'booking' | 'review' | 'ticket' | 'stats'
const view = ref<View>('resources')
const views: { k: View; n: string; d: string; icon: string }[] = [
  { k: 'resources', n: '文旅资源展示', d: '地图打点 · 资源名录', icon: 'M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11Z' },
  { k: 'booking', n: '预约服务', d: '时段查询 · 状态同步', icon: 'M7 3v3m10-3v3M4 9h16M5 6h14a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Z' },
  { k: 'review', n: '游客评价', d: '评论区 · 好评差评', icon: 'M4 5h16v11H9l-4 4V5Z' },
  { k: 'ticket', n: '投诉处理', d: '工单流转 · 四态闭环', icon: 'M6 3h9l4 4v14H6V3Zm3 7h7M9 14h7' },
  { k: 'stats', n: '数据统计分析', d: '趋势 · 构成 · 磁吸码表', icon: 'M4 20V9m5 11V4m5 16v-7m5 7V7' },
]

/**
 * 四类角色可见菜单 —— 对应 sys_role_permission.menu_permission 的前端落地。
 * 游客：资源浏览 / 预约 / 评价 / 投诉提交，不含统计；
 * 商户：资源 / 评价回复 / 投诉处理，不含预约与统计；
 * 工作人员：预约核销 / 游览记录 / 评价回复 / 投诉 / 资源时段 / 本地统计（全部业务）；
 * 管理员：全部业务 + 独立的管理控制台。
 * 演示态（`store.roleCode` 为 'visitor'/'admin'）同样按此映射，保证登录前后体验一致。
 */
const ROLE_VIEWS: Record<string, View[]> = {
  visitor: ['resources', 'booking', 'review', 'ticket'],
  merchant: ['resources', 'review', 'ticket'],
  staff: ['resources', 'booking', 'review', 'ticket', 'stats'],
  admin: ['resources', 'booking', 'review', 'ticket', 'stats'],
}

/** 当前角色可见的业务菜单 */
const accessibleViews = computed(() => {
  const allow = ROLE_VIEWS[store.roleCode] ?? ROLE_VIEWS.visitor
  return views.filter((v) => allow.includes(v.k))
})

/** 当前角色在「系统」区的专属入口：管理员进控制台，工作人员进核销台，商户进商户台，游客无 */
const roleEntry = computed(() => {
  switch (store.roleCode) {
    case 'admin':
      return null // 管理员使用已有「管理控制台」
    case 'staff':
      return { label: '核销工作台', desc: '时段 / 核销 / 游览记录', icon: 'M7 3v3m10-3v3M4 9h16M5 6h14a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Z', to: 'booking' as View }
    case 'merchant':
      return { label: '商户工作台', desc: '资源 / 回复 / 投诉', icon: 'M4 20V9m5 11V4m5 16v-7m5 7V7', to: 'review' as View }
    default:
      return null
  }
})

/** 角色切换后，若当前视图不在可见范围，自动落到第一个可见视图（避免越权停留） */
watch(accessibleViews, (list) => {
  if (!list.some((v) => v.k === view.value)) view.value = list[0]?.k ?? 'resources'
}, { immediate: true })

/* ── 浮动侧边栏：连续曲率裁切 ── */
const sideEl = ref<HTMLElement | null>(null)
const sideClip = ref('none')
let ro: ResizeObserver | null = null

function applyClip() {
  const el = sideEl.value
  if (!el) return
  const r = el.getBoundingClientRect()
  if (!r.width || !r.height) return
  sideClip.value = superellipseClip(r.width, r.height, 20, 4.2)
}

onMounted(() => {
  store.hydrate()
  store.restoreAuth()
  applyClip()
  if (sideEl.value) {
    ro = new ResizeObserver(applyClip)
    ro.observe(sideEl.value)
  }
})
onBeforeUnmount(() => ro?.disconnect())

/* ── 内容区弹簧入场：切换视图时整体从下方弹入 ── */
const cardY = ref(16)
const cardO = ref(0)
let cardSpring: SpringHandle | null = null
function playCards() {
  cardSpring?.stop()
  cardY.value = 16
  cardO.value = 0
  cardSpring = spring(16, 0, (v) => {
    cardY.value = v
    cardO.value = Math.min(1, Math.max(0, 1 - v / 16))
  }, { stiffness: 200, zeta: 0.92, v0: -1.2, precision: 0.05 })
}
watch(view, playCards)
onMounted(playCards)
onBeforeUnmount(() => cardSpring?.stop())

/* ── 弹层 ── */
const bookingSpot = ref<string | null>(null)
/** 接口自检面板（仅接口异常时可从侧边栏点开） */
const showApiDiag = ref(false)
const helpOpen = ref(false)
const adminOpen = ref(false)
/** 真实登录弹窗（四类角色） */
const loginOpen = ref(false)

/** 预约卡片点击：直接打开时段弹层（游客 / 管理员一致） */
function openBooking(id: string) {
  // 时段由 BookingModal 自己拉（它需要 loading 状态），这里不再重复请求
  bookingSpot.value = id
}

/** 管理员模式：点右上角身份徽标或侧边栏"进入控制台"打开 */
function openAdmin() {
  adminOpen.value = true
}

/* 进入管理员：自动回主页（资源展示）并直接打开管理控制台 */
watch(() => store.isAdmin, (on) => {
  if (on) {
    view.value = 'resources'
    adminOpen.value = true
    playCards()
  }
})

const headerDate = computed(() =>
  new Date().toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' }),
)

const sortedSpots = computed(() => [...store.spots].sort((a, b) => b.visitors - a.visitors))
const activeNotice = computed(() => store.notices[0])

const ratingCount = (n: number) => store.reviews.filter((r) => r.rating === n && !r.hidden).length
const ratingDist = (n: number) => {
  const total = store.reviews.filter((r) => !r.hidden).length || 1
  return Math.round((ratingCount(n) / total) * 100)
}

const titles: Record<View, string> = {
  resources: '文旅资源展示',
  booking: '预约服务',
  review: '游客评价',
  ticket: '投诉处理',
  stats: '数据统计分析',
}
</script>

<template>
  <div class="shell">
    <div class="bg" aria-hidden="true">
      <div class="bg-grid" />
      <div class="bg-glow" />
    </div>

    <!-- 浮动侧边栏：16px 外边距 / 20px 连续曲率圆角 / 毛玻璃 / 亮白描边 -->
    <aside ref="sideEl" class="sidebar" :style="{ clipPath: sideClip }">
      <div class="side-inner">
        <div class="brand">
          <div class="logo">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M2 11.4c2.2-4.2 3.6-6.3 6-6.3s3.8 2.1 6 6.3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
              <circle cx="8" cy="4" r="1.4" fill="currentColor" />
            </svg>
          </div>
          <div class="brand-txt">
            <strong>珠海文旅</strong>
            <span>服务与游客评价数据系统</span>
          </div>
        </div>

        <p class="side-cap">业务模块</p>
        <nav class="nav">
          <button
            v-for="v in accessibleViews"
            :key="v.k"
            type="button"
            class="nav-item"
            :class="{ on: view === v.k }"
            @click="view = v.k"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
              <path :d="v.icon" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="nav-txt"><b>{{ v.n }}</b><em>{{ v.d }}</em></span>
            <i v-if="v.k === 'ticket' && store.openTickets" class="badge num">{{ store.openTickets }}</i>
          </button>
        </nav>

        <p class="side-cap">{{ store.roleLabel }}</p>
        <nav class="nav">
          <button v-if="store.isAdmin" type="button" class="nav-item" :class="{ on: adminOpen }" @click="openAdmin">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
              <path d="M12 3 4 6.5v5.2c0 4.4 3.3 8.3 8 9.3 4.7-1 8-4.9 8-9.3V6.5L12 3Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" />
            </svg>
            <span class="nav-txt"><b>管理控制台</b><em>景点 / 工单 / 评价 / 口令</em></span>
          </button>
          <!-- 工作人员 / 商户的专属入口：不同角色不同入口 -->
          <button
            v-else-if="roleEntry"
            type="button"
            class="nav-item"
            :class="{ on: view === roleEntry.to }"
            @click="view = roleEntry.to"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
              <path :d="roleEntry.icon" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="nav-txt"><b>{{ roleEntry.label }}</b><em>{{ roleEntry.desc }}</em></span>
          </button>
          <button type="button" class="nav-item" @click="helpOpen = true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.6" />
              <path d="M9.6 9.2a2.5 2.5 0 1 1 3.4 2.3c-.7.3-1 .9-1 1.7v.3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
              <circle cx="12" cy="17" r=".9" fill="currentColor" />
            </svg>
            <span class="nav-txt"><b>帮助与反馈</b><em>常见问题 · 问题反馈</em></span>
          </button>
        </nav>

        <div class="side-foot">
          <p class="cap-line">数据来源</p>
          <p class="t-cap">珠海市文化广电旅游体育局 · 景区实时同步</p>
          <p class="src-line">
            数据源：{{ store.dataSource === 'api' ? '后端接口' : '本地演示' }}
            <a v-if="store.apiError" class="src-err" :href="'#api'" @click.prevent="showApiDiag = true" title="查看接口自检">· {{ store.apiError.split(';').length }} 个接口异常</a>
          </p>
          <div class="who">
            <span class="avatar-dot">{{
              store.isAdmin ? '管' :
              store.roleCode === 'staff' ? '工' :
              store.roleCode === 'merchant' ? '商' : '游'
            }}</span>
            <span>{{ store.authUser ? `${store.authUser.real_name || store.authUser.username} · ${store.roleLabel}` : (store.isAdmin ? '管理员模式' : '游客视图') }}</span>
            <button v-if="store.isAdmin || store.authUser" class="exit" type="button" @click="store.logout(); store.exitAdmin(); adminOpen = false">退出</button>
            <button v-else-if="store.dataSource === 'api'" class="exit" type="button" @click="loginOpen = true" title="四类角色登录">登录</button>
          </div>
        </div>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div class="tb-left">
          <p class="crumb">{{ headerDate }} · 珠海市 · 全域监测</p>
          <h1 class="page-title">{{ titles[view] }}</h1>
        </div>
        <div class="tb-right">
          <div v-if="activeNotice" class="notice-chip" :title="activeNotice.body">
            <span class="pill">公告</span>
            <span class="notice-txt">{{ activeNotice.title }}</span>
          </div>
          <button v-if="store.isAdmin" class="admin-badge" type="button" @click="openAdmin">管理控制台</button>
          <!-- 很小的圆圈问号按钮：管理员入口的"虚空"起点 -->
          <button class="help-btn" type="button" aria-label="帮助" @click="helpOpen = true">?</button>
        </div>
      </header>

      <!-- 默认进入游客页面 -->
      <section class="content" :style="{ opacity: cardO, transform: `translate3d(0, ${cardY}px, 0)` }">
        <div v-if="view === 'resources'" class="grid-res">
          <div class="map-card">
            <header class="card-head">
              <div>
                <p class="t-lg">珠海全域文旅资源</p>
                <p class="t-cap">收录 {{ store.spots.length }} 处资源，{{ store.closedSpots.length }} 处因不可抗力关闭 · 点击光点查看预约时段</p>
              </div>
              <div class="kpi-mini">
                <div><span class="t-cap">今日预约</span><b class="num">{{ store.totalVisitors.toLocaleString() }}</b></div>
                <div><span class="t-cap">平均评分</span><b class="num">{{ store.avgRating.toFixed(1) }}</b></div>
                <div><span class="t-cap">未办结工单</span><b class="num">{{ store.openTickets }}</b></div>
              </div>
            </header>
            <div class="map-stage"><ResourceMap @pick="openBooking" /></div>
          </div>

          <aside class="res-list">
            <div class="list-head">
              <p class="t-sm">资源名录</p>
              <span class="t-cap">按今日预约量</span>
            </div>
            <ul>
              <li
                v-for="s in sortedSpots"
                :key="s.id"
                class="res-row"
                :class="{ closed: s.closed }"
                @click="s.closed ? null : openBooking(s.id)"
              >
                <span class="res-dot" :class="{ off: s.closed }" />
                <div class="res-main">
                  <p class="t-sm">{{ s.name }}<span v-if="s.closed" class="closed-tag">已关闭</span></p>
                  <p class="t-cap res-addr">{{ s.address }}</p>
                </div>
                <div class="res-num">
                  <b class="num">{{ s.visitors.toLocaleString() }}</b>
                  <span class="t-cap">人预约</span>
                </div>
              </li>
            </ul>
          </aside>
        </div>

        <div v-else-if="view === 'booking'" class="grid-book">
          <div class="section-head">
            <p class="t-lg">选择景区，查看今日可预约时段</p>
            <p class="t-cap">点击卡片打开时段列表，列表逐项以弹簧交错动画从下方弹入</p>
          </div>
          <div class="book-grid">
            <button
              v-for="s in store.spots"
              :key="s.id"
              type="button"
              class="book-card"
              :class="{ closed: s.closed }"
              @click="s.closed ? null : openBooking(s.id)"
            >
              <div class="bc-top">
                <span class="bc-tag">{{ s.category }}</span>
                <span :class="s.closed ? 'bc-off' : 'bc-open'">{{ s.closed ? '不可抗力关闭' : '开放中' }}</span>
              </div>
              <p class="t-md">{{ s.name }}</p>
              <p class="t-body bc-intro">{{ s.closed && s.closedReason ? s.closedReason : s.intro }}</p>
              <div class="bc-foot">
                <span class="t-cap">{{ s.district }}</span>
                <span class="bc-cta">{{ s.closed ? '暂不可预约' : '查看时段 →' }}</span>
              </div>
            </button>
          </div>
        </div>

        <div v-else-if="view === 'review'" class="grid-review">
          <ReviewSection />
          <aside class="rev-side">
            <div class="side-card">
              <p class="t-sm">评分分布</p>
              <ul class="dist">
                <li v-for="n in [5, 4, 3, 2, 1]" :key="n">
                  <span class="num">{{ n }} 星</span>
                  <div class="bar"><i :style="{ width: `${ratingDist(n)}%` }" /></div>
                  <span class="num cnt">{{ ratingCount(n) }}</span>
                </li>
              </ul>
            </div>
            <div class="side-card">
              <p class="t-sm">差评关键词</p>
              <div class="kw">
                <span v-for="(w, i) in ['排队', '指引缺失', '停车', '拥挤', '班次']" :key="w" :class="{ hot: i < 2 }">{{ w }}</span>
              </div>
              <p class="t-cap">来自 {{ store.reviews.length }} 条评价的文本抽取</p>
            </div>
          </aside>
        </div>

        <div v-else-if="view === 'ticket'" class="grid-ticket"><TicketBoard /></div>

        <div v-else class="grid-stats"><StatsPanel /></div>
      </section>

      <!-- 管理控制台覆盖层 -->
      <div v-if="store.isAdmin && adminOpen" class="admin-layer">
        <div class="admin-sheet">
          <button class="admin-close" type="button" aria-label="收起控制台" @click="adminOpen = false">
            <svg width="14" height="14" viewBox="0 0 14 14"><path d="M2 2l10 10M12 2L2 12" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" /></svg>
          </button>
          <AdminPanel />
        </div>
      </div>
    </main>

    <BookingModal v-if="bookingSpot" :spot-id="bookingSpot" @close="bookingSpot = null" />
    <HelpPopover v-if="helpOpen" @close="helpOpen = false" />
    <LoginDialog
      v-if="loginOpen"
      @close="loginOpen = false"
      @change-password="loginOpen = false; helpOpen = false"
    />

    <!-- 接口自检：只在有接口失败时出现，说明哪个地址、哪个接口、什么错误 -->
    <div v-if="showApiDiag" class="diag-mask" @click.self="showApiDiag = false">
      <div class="diag">
        <header>
          <b>接口自检</b>
          <button type="button" @click="showApiDiag = false">关闭</button>
        </header>
        <p class="diag-line">接口根地址：<code>{{ apiBase || '（未配置，使用本地演示数据）' }}</code></p>
        <p class="diag-line">数据源状态：<b>{{ store.dataSource === 'api' ? '已连接后端' : '本地演示' }}</b></p>
        <p class="diag-line">失败接口：</p>
        <ul>
          <li v-for="(m, i) in store.apiError.split(';').filter(Boolean)" :key="i"><code>{{ m.trim() }}</code></li>
        </ul>
        <p class="diag-tip">
          排查顺序：① `.env.local` 里的 <code>VITE_API_BASE</code> 是否是后端真实前缀（含 <code>/api</code>）；
          ② 后端是否允许跨域（CORS）；③ 改完环境变量必须重启 dev server。
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.shell {
  position: relative;
  height: 100%;
  display: flex;
  /* 四周 16px 外边距：侧边栏与内容都不贴窗口边缘 */
  padding: 16px;
  gap: 16px;
  overflow: hidden;
}

.bg { position: fixed; inset: 0; z-index: 0; pointer-events: none; }
.bg-grid {
  position: absolute; inset: 0;
  background-image:
    linear-gradient(rgba(120, 112, 102, 0.04) 1px, transparent 1px),
    linear-gradient(90deg, rgba(120, 112, 102, 0.04) 1px, transparent 1px);
  background-size: 56px 56px;
  mask-image: radial-gradient(ellipse 80% 70% at 50% 0%, #000 40%, transparent 100%);
  -webkit-mask-image: radial-gradient(ellipse 80% 70% at 50% 0%, #000 40%, transparent 100%);
}
.bg-glow {
  position: absolute; left: 38%; top: -200px;
  width: 800px; height: 540px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.85), rgba(255, 255, 255, 0) 68%);
}

/* ── 侧边栏浮动面板 ── */
.sidebar {
  position: relative;
  z-index: 10;
  width: 248px;
  flex: 0 0 248px;
  background: rgba(255, 255, 255, 0.55);
  -webkit-backdrop-filter: blur(24px) saturate(1.6);
  backdrop-filter: blur(24px) saturate(1.6);
  border-radius: 20px;
  box-shadow:
    0 8px 32px rgba(45, 40, 35, 0.06),
    0 1px 3px rgba(45, 40, 35, 0.04),
    inset 0 0 0 1px rgba(255, 255, 255, 0.92);
  overflow: hidden;
}
.side-inner {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 18px 13px 13px;
  overflow-y: auto;
}
.brand { display: flex; align-items: center; gap: 10px; padding: 0 5px 16px; }
.logo {
  width: 32px; height: 32px; flex: 0 0 32px;
  border-radius: 10px;
  display: grid; place-items: center;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.95), 0 1px 3px rgba(45, 40, 35, 0.06);
  color: var(--ink-700);
}
.brand-txt { display: flex; flex-direction: column; line-height: 1.3; min-width: 0; }
.brand-txt strong { font-size: 14px; font-weight: 600; color: var(--ink-900); }
.brand-txt span { font-size: 10px; color: var(--ink-400); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.side-cap { margin: 8px 0 5px; padding: 0 7px; font-size: 10.5px; color: var(--ink-300); }
.nav { display: flex; flex-direction: column; gap: 2px; }
.nav-item {
  display: flex; align-items: center; gap: 9px;
  padding: 8px 9px;
  border: 0;
  border-radius: 11px;
  background: transparent;
  color: var(--ink-500);
  cursor: pointer;
  text-align: left;
  width: 100%;
}
.nav-item:hover { background: rgba(255, 255, 255, 0.65); color: var(--ink-700); }
.nav-item.on {
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 1px 2px rgba(45, 40, 35, 0.05), inset 0 0 0 1px rgba(255, 255, 255, 0.95);
  color: var(--ink-900);
}
.nav-txt { display: flex; flex-direction: column; min-width: 0; flex: 1; }
.nav-txt b { font-size: 12.5px; font-weight: 500; white-space: nowrap; }
.nav-txt em { font-size: 10px; color: var(--ink-300); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.nav-item.on .nav-txt b { font-weight: 600; }
.badge {
  font-size: 10px; line-height: 16px; padding: 0 6px;
  border-radius: 999px;
  background: var(--state-danger-soft); color: var(--state-danger);
}

.side-foot { margin-top: auto; padding: 12px 7px 2px; border-top: 1px solid rgba(255, 255, 255, 0.8); }
.cap-line { margin: 0; font-size: 10.5px; color: var(--ink-300); }
.src-line { margin: 0 0 8px; font-size: 10.5px; color: var(--ink-300); }
.side-foot .t-cap { margin: 2px 0 10px; line-height: 1.55; font-size: 10.5px; }
.who { display: flex; align-items: center; gap: 7px; font-size: 11.5px; color: var(--ink-500); }
.avatar-dot {
  width: 20px; height: 20px; border-radius: 7px;
  display: grid; place-items: center;
  background: rgba(255, 255, 255, 0.95); font-size: 10.5px; color: var(--ink-700);
  box-shadow: 0 1px 2px rgba(45, 40, 35, 0.05);
}
.exit { margin-left: auto; border: 0; background: transparent; font-size: 11px; color: var(--ink-400); cursor: pointer; }
.exit:hover { color: var(--state-danger); }

/* ── 主内容 ── */
.main {
  position: relative;
  z-index: 5;
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}
.topbar { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; padding: 2px 4px 0; }
.crumb { margin: 0 0 2px; font-size: 11.5px; color: var(--ink-400); }
.page-title { margin: 0; font-size: 23px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-900); line-height: 1.3; }
.tb-right { display: flex; align-items: center; gap: 9px; padding-bottom: 5px; }
.notice-chip {
  display: flex; align-items: center; gap: 8px;
  height: 28px;
  padding: 0 12px 0 5px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.9), 0 1px 3px rgba(45, 40, 35, 0.04);
  font-size: 11.5px;
  color: var(--ink-500);
  max-width: 340px;
}
.pill { font-size: 10px; padding: 1px 7px; border-radius: 999px; background: rgba(255, 255, 255, 0.95); color: var(--ink-500); }
.notice-txt { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.admin-badge {
  height: 24px; padding: 0 10px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.9);
  background: var(--ink-900);
  color: #fff; font-size: 11px; cursor: pointer;
}
.help-btn {
  width: 24px; height: 24px;
  flex: 0 0 24px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.95);
  background: rgba(255, 255, 255, 0.72);
  color: var(--ink-400);
  font-size: 11.5px;
  line-height: 1;
  cursor: pointer;
  box-shadow: 0 1px 3px rgba(45, 40, 35, 0.05);
}
.help-btn:hover { color: var(--ink-700); background: #fff; }

.content { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 12px; will-change: transform, opacity; }

/* 资源展示 */
.grid-res { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) 292px; gap: 12px; }
.map-card, .res-list, .side-card, .section-head {
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
}
.map-card { display: flex; flex-direction: column; min-height: 0; padding: 16px 18px 8px; }
.card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.card-head p { margin: 0; }
.card-head .t-cap { margin-top: 3px; }
.kpi-mini { display: flex; gap: 22px; }
.kpi-mini div { display: flex; flex-direction: column; align-items: flex-end; gap: 1px; }
.kpi-mini b { font-size: 18px; font-weight: 600; color: var(--ink-900); line-height: 1.2; }
.map-stage { flex: 1; min-height: 0; margin-top: 2px; }

.res-list { display: flex; flex-direction: column; min-height: 0; padding: 14px 6px 8px 14px; }
.list-head { display: flex; align-items: baseline; justify-content: space-between; padding-right: 8px; }
.list-head p { margin: 0; }
.res-list ul { list-style: none; margin: 8px 0 0; padding: 0 4px 0 0; overflow-y: auto; flex: 1; min-height: 0; }
.res-row { display: flex; align-items: center; gap: 9px; padding: 9px 8px; border-radius: 10px; cursor: pointer; }
.res-row:hover { background: var(--surface-sunken); }
.res-row.closed { cursor: default; }
.res-row.closed:hover { background: transparent; }
.res-row.closed .res-main .t-sm { color: var(--ink-400); }
.res-dot { width: 7px; height: 7px; border-radius: 50%; background: #8f9d92; flex: 0 0 7px; }
.res-dot.off { background: #fff; box-shadow: inset 0 0 0 1.4px var(--ink-300); }
.res-main { flex: 1; min-width: 0; }
.res-main p { margin: 0; }
.res-main .t-sm { display: flex; align-items: center; gap: 6px; font-weight: 500; color: var(--ink-900); }
.res-main .t-cap { font-size: 10.5px; }
.res-main .res-addr { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.closed-tag { font-size: 9.5px; padding: 0 5px; border-radius: 4px; background: #f1efeb; color: var(--ink-400); font-weight: 400; }
.res-num { display: flex; flex-direction: column; align-items: flex-end; }
.res-num b { font-size: 13px; color: var(--ink-900); font-weight: 500; }
.res-num .t-cap { font-size: 10px; }

/* 预约 */
.grid-book { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; padding-right: 2px; }
.section-head { padding: 16px 18px; display: flex; flex-direction: column; gap: 3px; }
.section-head p { margin: 0; }
.book-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(228px, 1fr)); gap: 12px; }
.book-card {
  text-align: left; border: 0;
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
  padding: 14px 15px 12px;
  cursor: pointer;
  display: flex; flex-direction: column; gap: 6px;
  min-height: 146px;
}
.book-card:hover { box-shadow: var(--shadow-float), inset 0 0 0 1px #fff; }
.book-card.closed { cursor: default; background: #fbfaf8; }
.book-card.closed:hover { box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light); }
.book-card p { margin: 0; }
.bc-top { display: flex; align-items: center; justify-content: space-between; }
.bc-tag { font-size: 10.5px; color: var(--ink-400); background: var(--surface-sunken); padding: 1px 7px; border-radius: 999px; }
.bc-open { font-size: 10.5px; color: var(--state-ok); }
.bc-off { font-size: 10.5px; color: var(--state-danger); }
.bc-intro { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; font-size: 12px; min-height: 34px; }
.bc-foot { margin-top: auto; display: flex; align-items: center; justify-content: space-between; padding-top: 8px; }
.bc-cta { font-size: 11.5px; color: var(--ink-500); }

/* 评价 */
.grid-review { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) 264px; gap: 12px; }
.rev-side { display: flex; flex-direction: column; gap: 12px; min-height: 0; }
.side-card { padding: 14px 16px; }
.side-card p { margin: 0; }
.dist { list-style: none; margin: 10px 0 0; padding: 0; display: flex; flex-direction: column; gap: 7px; }
.dist li { display: grid; grid-template-columns: 34px 1fr 20px; align-items: center; gap: 8px; font-size: 11px; color: var(--ink-400); }
.bar { height: 5px; border-radius: 3px; background: var(--surface-sunken); overflow: hidden; }
.bar i { display: block; height: 100%; background: #b9b2a7; border-radius: 3px; }
.cnt { text-align: right; }
.kw { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 9px; }
.kw span { font-size: 11.5px; padding: 3px 9px; border-radius: 999px; background: var(--surface-sunken); color: var(--ink-500); }
.kw span.hot { background: var(--state-danger-soft); color: var(--state-danger); }
.side-card .t-cap { margin-top: 9px; }

/* 工单 / 统计 */
.grid-ticket, .grid-stats { flex: 1; min-height: 0; display: flex; }
.grid-ticket > *, .grid-stats > * { flex: 1; min-height: 0; }

/* 管理控制台覆盖层 */
.admin-layer {
  position: absolute;
  inset: 52px 0 0;
  z-index: 60;
  display: flex;
}
.admin-sheet {
  position: relative;
  flex: 1;
  min-height: 0;
  display: flex;
}
.admin-sheet > :deep(*) { flex: 1; min-height: 0; }
.admin-close {
  position: absolute;
  right: 12px; top: 12px;
  z-index: 5;
  width: 26px; height: 26px;
  display: grid; place-items: center;
  border: 0; border-radius: 8px;
  background: var(--surface-sunken); color: var(--ink-500);
  cursor: pointer;
}
.admin-close:hover { background: var(--line-soft); color: var(--ink-900); }

/* 接口自检面板：只在接口异常时出现，样式从简 */
.src-err { color: var(--state-danger); text-decoration: none; }
.src-err:hover { text-decoration: underline; }
.diag-mask {
  position: fixed; inset: 0; z-index: 90;
  display: grid; place-items: center;
  background: rgba(38, 34, 30, 0.32);
}
.diag {
  width: min(560px, calc(100vw - 48px));
  max-height: 70vh;
  overflow: auto;
  padding: 18px 20px;
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 24px 60px rgba(45, 40, 35, 0.18);
}
.diag header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.diag header b { font-size: 15px; color: var(--ink-900); }
.diag header button {
  border: 0; background: var(--surface-sunken); color: var(--ink-500);
  font-size: 11px; padding: 4px 10px; border-radius: 999px; cursor: pointer;
}
.diag-line { margin: 6px 0; font-size: 12px; color: var(--ink-500); }
.diag code { font-family: var(--font-mono, ui-monospace, monospace); font-size: 11.5px; color: var(--ink-900); }
.diag ul { margin: 4px 0 10px; padding-left: 18px; }
.diag li { font-size: 12px; color: var(--state-danger); margin: 3px 0; }
.diag-tip { margin: 10px 0 0; font-size: 11.5px; line-height: 1.7; color: var(--ink-400); }
</style>
