import { createPinia, defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, apiBase, apiEnabled, getToken, setToken } from '../api/client'
import {
  normalizeCategories,
  normalizeNotices,
  normalizeReviews,
  normalizeSlots,
  normalizeSpots,
  normalizeTickets,
  normalizeTrend,
} from '../api/normalize'

export interface Spot {
  id: string
  name: string
  district: '香洲区' | '斗门区' | '金湾区' | '金湾区和香洲区交界'
  category: '海岛' | '乐园' | '人文' | '街区' | '口岸'
  /** [经度, 纬度]，WGS-84 / GCJ-02 混用会偏移约 500m，见 coordSys */
  coord: [number, number]
  /** 详细地址，用于人工核对（地图打点不读它，只做校验依据） */
  address: string
  /** 坐标来源，方便判断可信度 */
  coordSource: '腾讯地图POI' | '维基百科' | '管理员校准' | '待补录'
  intro: string
  rating: number
  visitors: number
  closed: boolean
  closedReason?: string
}

export interface Slot {
  time: string
  status: '可预约' | '余位紧张' | '已满' | '未开放'
}

export interface Review {
  id: string
  spot: string
  user: string
  avatarTone: number
  rating: number
  content: string
  time: string
  likes: number
  hidden: boolean
}

export type TicketStage = '待受理' | '处理中' | '待回访' | '已办结'

export interface Ticket {
  id: string
  title: string
  spot: string
  level: '高' | '中' | '低'
  stage: TicketStage
  reporter: string
  createdAt: string
  logs: { at: string; action: string; by: string }[]
}

export interface TrendPoint {
  time: string
  flow: number
  baseline: number
}

export interface CategoryShare {
  name: string
  value: number
}

export interface Notice {
  id: string
  title: string
  body: string
  date: string
}

export const useApp = defineStore('app', () => {
  /* ── 身份 ── */
  // 演示态：虚空输入 admin123 进入的两态切换（保留，不破坏现有演示）
  const role = ref<'visitor' | 'admin'>('visitor')

  /** 真实登录用户（对接 /api/system/login）；未登录为 null */
  interface AuthUser {
    token: string
    username: string
    real_name: string
    user_id: number
    role_code: 'visitor' | 'merchant' | 'staff' | 'admin'
    permissions: string[]
    security_level: number
    password_expired?: boolean
    password_used_days?: number
  }
  const authUser = ref<AuthUser | null>(null)

  /**
   * 管理员态：演示态进入 或 真实登录为 admin。
   * 其余三类角色（merchant/staff/visitor）登录后仍按各自权限渲染，不进管理员控制台。
   */
  const isAdmin = computed(() => role.value === 'admin' || authUser.value?.role_code === 'admin')
  const roleCode = computed(() => authUser.value?.role_code ?? role.value)
  const roleLabel = computed(() => ({
    visitor: '游客', merchant: '文旅商户', staff: '景区工作人员', admin: '系统管理员',
  }[roleCode.value] ?? '系统'))
  /** 当前用户权限码集合；演示态 admin 视为全权限 */
  const permissions = computed<string[]>(() =>
    role.value === 'admin' ? ['*'] : (authUser.value?.permissions ?? []))
  function can(perm: string): boolean {
    return permissions.value.includes('*') || permissions.value.includes(perm)
  }

  /** 管理员口令（可被管理员修改，"虚空输入"字符权限） */
  const adminCode = ref('admin123')

  /* ── 数据源：未配置 VITE_API_BASE 时全部走本地演示数据 ── */
  const dataSource = ref<'mock' | 'api'>('mock')
  const apiError = ref('')

  /* ── 业务数据 ── */
  const spots = ref<Spot[]>([
  {
    id: 's1', name: '情侣路', district: '香洲区', category: '街区',
    coord: [113.5991, 22.2455], address: '香洲区吉大街道情侣中路（九洲港—海滨泳场段，临海岸线）',
    coordSource: '管理员校准', intro: '全长约 17 公里的滨海景观道，串联珠海渔女至海天驿站。',
    rating: 4.8, visitors: 18420, closed: false,
  },
  {
    id: 's2', name: '长隆海洋王国', district: '金湾区和香洲区交界', category: '乐园',
    coord: [113.4600, 22.0600], address: '金湾区与香洲区交界处（斗门以南，金湾侧）',
    coordSource: '管理员校准', intro: '横琴大型海洋主题乐园，含鲸鲨馆与烟花表演。',
    rating: 4.7, visitors: 16890, closed: false,
  },
  {
    id: 's3', name: '珠海渔女', district: '香洲区', category: '人文',
    coord: [113.5884, 22.2615], address: '香洲区吉大街道情侣中路香炉湾畔',
    coordSource: '腾讯地图POI', intro: '城市地标雕塑，临海观景平台与香炉湾步道相连。',
    rating: 4.5, visitors: 9270, closed: false,
  },
  {
    id: 's4', name: '日月贝大剧院', district: '香洲区', category: '人文',
    coord: [113.5892, 22.2834], address: '香洲区香湾街道渔湾路 129 号（野狸岛）',
    coordSource: '腾讯地图POI', intro: '野狸岛上的双贝壳造型剧院，夜间灯光秀固定场次。',
    rating: 4.4, visitors: 6180, closed: false,
  },
  {
    id: 's5', name: '唐家古镇', district: '香洲区', category: '人文',
    coord: [113.5931, 22.3591], address: '香洲区唐家湾镇山房路（共乐园在侧）',
    coordSource: '腾讯地图POI', intro: '岭南骑楼与近代名人故居聚集区，共乐园在侧。',
    rating: 4.3, visitors: 5240, closed: false,
  },
  {
    id: 's6', name: '东澳岛', district: '香洲区', category: '海岛',
    coord: [113.7051, 22.0184], address: '香洲区万山镇东澳岛南沙湾',
    coordSource: '腾讯地图POI', intro: '南沙湾与大小竹湾沙滩，需乘船前往。',
    rating: 4.6, visitors: 3860, closed: false,
  },
  {
    id: 's7', name: '横琴口岸', district: '金湾区和香洲区交界', category: '口岸',
    coord: [113.4850, 22.0720], address: '金湾区与香洲区交界处（斗门以南，香洲侧）',
    coordSource: '管理员校准', intro: '连接澳门的陆路口岸，配套文旅商业区。',
    rating: 4.1, visitors: 7120, closed: false,
  },
  {
    id: 's8', name: '外伶仃岛', district: '香洲区', category: '海岛',
    coord: [114.0311, 22.1004], address: '香洲区担杆镇外伶仃岛（伶仃峰 / 石景公园）',
    coordSource: '腾讯地图POI', intro: '外海离岛，石景与环岛步道为主要看点。',
    rating: 4.9, visitors: 1240, closed: true,
    closedReason: '受台风外围环流影响，渡轮停航，临时关闭',
  },
  {
    id: 's9', name: '斗门旧街', district: '斗门区', category: '街区',
    coord: [113.1995, 22.2340], address: '斗门区斗门镇大马路 24 号（民主街至风流桥头）',
    coordSource: '腾讯地图POI', intro: '清末民初骑楼商业街，非遗小食集中。',
    rating: 4.2, visitors: 4310, closed: false,
  },
  {
    id: 's10', name: '御温泉', district: '斗门区', category: '人文',
    coord: [113.1950, 22.2469], address: '斗门区斗门镇斗门大道 333 号',
    coordSource: '腾讯地图POI', intro: '日式汤泉与黄杨山脚生态度假区。',
    rating: 4.4, visitors: 2980, closed: false,
  },
])

  const slots = ref<Record<string, Slot[]>>({
    s1: [
      { time: '09:00 – 10:30', status: '可预约' },
      { time: '10:30 – 12:00', status: '余位紧张' },
      { time: '13:30 – 15:00', status: '已满' },
      { time: '15:00 – 16:30', status: '可预约' },
      { time: '16:30 – 18:00', status: '可预约' },
      { time: '19:00 – 20:30', status: '未开放' },
    ],
    s2: [
      { time: '09:30 – 11:00', status: '余位紧张' },
      { time: '11:00 – 12:30', status: '已满' },
      { time: '13:00 – 14:30', status: '可预约' },
      { time: '14:30 – 16:00', status: '已满' },
      { time: '16:00 – 17:30', status: '可预约' },
      { time: '18:30 – 21:00', status: '余位紧张' },
    ],
    s3: [
      { time: '08:00 – 10:00', status: '可预约' },
      { time: '10:00 – 12:00', status: '可预约' },
      { time: '14:00 – 16:00', status: '余位紧张' },
      { time: '17:00 – 19:00', status: '可预约' },
    ],
    s4: [
      { time: '10:00 – 11:30', status: '可预约' },
      { time: '14:00 – 15:30', status: '可预约' },
      { time: '19:30 – 21:00', status: '已满' },
    ],
    s5: [
      { time: '09:00 – 11:00', status: '可预约' },
      { time: '13:00 – 15:00', status: '可预约' },
      { time: '15:00 – 17:00', status: '余位紧张' },
    ],
    s6: [
      { time: '08:30 – 12:00', status: '余位紧张' },
      { time: '13:00 – 17:00', status: '可预约' },
    ],
    s7: [
      { time: '07:00 – 10:00', status: '可预约' },
      { time: '10:00 – 13:00', status: '余位紧张' },
      { time: '13:00 – 16:00', status: '可预约' },
      { time: '16:00 – 19:00', status: '已满' },
      { time: '19:00 – 22:00', status: '可预约' },
    ],
    s8: [
      { time: '08:00 – 12:00', status: '未开放' },
      { time: '13:00 – 17:00', status: '未开放' },
    ],
    s9: [
      { time: '09:00 – 12:00', status: '可预约' },
      { time: '14:00 – 17:00', status: '可预约' },
    ],
    s10: [
      { time: '10:00 – 14:00', status: '可预约' },
      { time: '15:00 – 21:00', status: '余位紧张' },
    ],
  })

  const reviewsOpen = ref(true)
  const reviews = ref<Review[]>([
    { id: 'r1', spot: '情侣路', user: '林一舟', avatarTone: 0, rating: 5, content: '傍晚上海风很舒服，从渔女一路走到海天驿站，全程无障碍通道做得不错。', time: '今天 10:24', likes: 42, hidden: false },
    { id: 'r2', spot: '长隆海洋王国', user: '陈小满', avatarTone: 1, rating: 4, content: '鲸鲨馆值得看，但 11 点的场次人太多，建议提前在小程序上看排队时长。', time: '今天 09:51', likes: 28, hidden: false },
    { id: 'r3', spot: '外伶仃岛', user: '周屿', avatarTone: 2, rating: 5, content: '环岛步道视野极好，海水能看到三个层次的蓝。船票要提前三天抢。', time: '昨天 18:32', likes: 61, hidden: false },
    { id: 'r4', spot: '横琴口岸', user: '匿名游客', avatarTone: 3, rating: 2, content: '指引牌太少，第一次过来找不到文旅巴士的上车点，绕了二十分钟。', time: '昨天 15:08', likes: 9, hidden: false },
    { id: 'r5', spot: '日月贝大剧院', user: '苏晚', avatarTone: 4, rating: 5, content: '夜里的灯光秀比白天好看，野狸岛步道走一圈刚好消食。', time: '昨天 11:47', likes: 33, hidden: false },
    { id: 'r6', spot: '斗门旧街', user: '阿德', avatarTone: 5, rating: 4, content: '骑楼保存得很好，小食价格实在。停车位偏少，周末建议坐公交来。', time: '11 月 26 日', likes: 17, hidden: false },
  ])

  const tickets = ref<Ticket[]>([
    {
      id: 'T-2411-018', title: '返程船班次不足，码头滞留', spot: '外伶仃岛', level: '高', stage: '处理中', reporter: '游客 · 周女士', createdAt: '11-28 11:42',
      logs: [
        { at: '11:42', action: '游客提交工单', by: '系统' },
        { at: '11:50', action: '分派至香洲区文旅局', by: '管理员' },
        { at: '12:10', action: '已联系船务公司增开班次', by: '香洲区文旅局' },
      ],
    },
    {
      id: 'T-2411-017', title: '停车场饱和，缺少分流指引', spot: '情侣路', level: '高', stage: '待受理', reporter: '游客 · 李先生', createdAt: '11-28 11:28',
      logs: [{ at: '11:28', action: '游客提交工单', by: '系统' }],
    },
    {
      id: 'T-2411-016', title: '高峰排队 90 分钟，预约提醒缺失', spot: '长隆海洋王国', level: '中', stage: '待回访', reporter: '游客 · 匿名', createdAt: '11-28 11:05',
      logs: [
        { at: '11:05', action: '游客提交工单', by: '系统' },
        { at: '11:15', action: '转派景区运营方', by: '管理员' },
        { at: '11:48', action: '景区已加开 2 条通道', by: '景区运营方' },
      ],
    },
    {
      id: 'T-2411-015', title: '口岸文旅巴士上车点标识不清', spot: '横琴口岸', level: '中', stage: '待受理', reporter: '游客 · 何先生', createdAt: '11-28 10:47',
      logs: [{ at: '10:47', action: '游客提交工单', by: '系统' }],
    },
    {
      id: 'T-2411-014', title: '卫生间指引缺失', spot: '唐家古镇', level: '低', stage: '已办结', reporter: '游客 · 张女士', createdAt: '11-28 10:20',
      logs: [
        { at: '10:20', action: '游客提交工单', by: '系统' },
        { at: '10:35', action: '现场核查确认', by: '斗门区文旅局' },
        { at: '11:02', action: '已补设指引牌 4 处', by: '斗门区文旅局' },
      ],
    },
  ])

  const notices = ref<Notice[]>([
    { id: 'n1', title: '外伶仃岛渡轮停航公告', body: '受台风外围环流影响，11 月 28 日全天往返外伶仃岛渡轮停航，景区临时关闭，已预约游客可全额退订。', date: '11-28 08:15' },
    { id: 'n2', title: '情侣路周末交通管制提示', body: '11 月 29 日 15:00–21:00 情侣路部分路段实施单向通行，建议游客选择旅游专线。', date: '11-27 17:40' },
  ])

  /* ── 趋势与结构数据（统计模块） ── */
  const trend = ref([
    { time: '08:00', flow: 3200, baseline: 2800 },
    { time: '09:00', flow: 7800, baseline: 6200 },
    { time: '10:00', flow: 14200, baseline: 9800 },
    { time: '11:00', flow: 21600, baseline: 15200 },
    { time: '12:00', flow: 25800, baseline: 18400 },
    { time: '13:00', flow: 24100, baseline: 17900 },
    { time: '14:00', flow: 28700, baseline: 19600 },
    { time: '15:00', flow: 26400, baseline: 18800 },
    { time: '16:00', flow: 23200, baseline: 17100 },
    { time: '17:00', flow: 19800, baseline: 15400 },
    { time: '18:00', flow: 16400, baseline: 13200 },
    { time: '19:00', flow: 12100, baseline: 10500 },
  ])

  const categories = ref([
    { name: '滨海观光', value: 38 },
    { name: '主题乐园', value: 26 },
    { name: '人文古迹', value: 16 },
    { name: '海岛度假', value: 12 },
    { name: '其他', value: 8 },
  ])

  /* ── 从后端拉取（配置了 VITE_API_BASE 时生效） ── */
  /**
   * 逐个接口独立容错：
   * 某个接口 404 / 字段不合规时，只让那部分停留在本地演示数据，
   * 其余接口照常生效，不会因为一个接口挂掉就整页退回 mock。
   */
  async function hydrate() {
    if (!apiEnabled) return
    const fails: string[] = []

    const pull = async <T>(path: string, apply: (data: unknown) => boolean) => {
      try {
        const data = await api.get<T>(path)
        if (!apply(data)) fails.push(path)
      } catch (e) {
        fails.push(`${path}${e instanceof Error ? `（${e.message}）` : ''}`)
      }
    }

    await Promise.all([
      pull<unknown>('/spots', (d) => {
        const list = normalizeSpots(d)
        if (!list.length) return false
        spots.value = list
        return true
      }),
      pull<unknown>('/reviews', (d) => {
        reviews.value = normalizeReviews(d)
        return true
      }),
      pull<unknown>('/tickets', (d) => {
        tickets.value = normalizeTickets(d)
        return true
      }),
      pull<unknown>('/notices', (d) => {
        notices.value = normalizeNotices(d)
        return true
      }),
      pull<unknown>('/stats/trend', (d) => {
        const list = normalizeTrend(d)
        if (!list.length) return false
        trend.value = list
        return true
      }),
      pull<unknown>('/stats/categories', (d) => {
        const list = normalizeCategories(d)
        if (!list.length) return false
        categories.value = list
        return true
      }),
      pull<unknown>('/settings', (d) => {
        // 后端持久化的系统设置：评价区开关 / 管理口令
        const o = d as { reviewsOpen?: unknown; adminCode?: unknown } | null
        if (!o || typeof o !== 'object') return false
        if (typeof o.reviewsOpen === 'boolean') reviewsOpen.value = o.reviewsOpen
        if (typeof o.adminCode === 'string' && o.adminCode) adminCode.value = o.adminCode
        return true
      }),
    ])

    apiError.value = fails.join('; ')
    // 只有景点列表成功才算真正接上后端（其余模块允许单独缺失）
    dataSource.value = fails.some((f) => f.startsWith('/spots')) ? 'mock' : 'api'
    if (import.meta.env.DEV) {
      console.info(`[zhuhai] API base = ${apiBase}，失败接口：${fails.length ? fails.join(' | ') : '无'}`)
    }
  }

  /** 预约时段改为按需加载，避免首屏拉全部景点的时段 */
  async function loadSlots(spotId: string) {
    if (!apiEnabled) return
    try {
      const list = normalizeSlots(await api.get<unknown>(`/spots/${encodeURIComponent(spotId)}/slots`))
      if (list.length) slots.value = { ...slots.value, [spotId]: list }
    } catch (e) {
      apiError.value = e instanceof Error ? e.message : String(e)
    }
  }

  /**
   * 写操作：已配置后端时先落库、再刷新；
   * 未配置（本地演示）或接口未实现时只改内存，界面行为保持一致。
   */
  async function persist(path: string, body: unknown, fallback: () => void, method: 'post' | 'put' | 'del' = 'put') {
    if (!apiEnabled) {
      fallback()
      return
    }
    try {
      if (method === 'del') await api.del(path)
      else if (method === 'post') await api.post(path, body)
      else await api.put(path, body)
      await hydrate()
    } catch (e) {
      apiError.value = e instanceof Error ? e.message : String(e)
      // 后端暂未实现该写接口时，仍让界面本地生效，便于演示
      fallback()
    }
  }

  /* ── 计算 ── */
  const openSpots = computed(() => spots.value.filter((s) => !s.closed))
  const visibleReviews = computed(() => (reviewsOpen.value ? reviews.value.filter((r) => !r.hidden) : []))
  const totalVisitors = computed(() => openSpots.value.reduce((n, s) => n + s.visitors, 0))
  const avgRating = computed(() => {
    const list = openSpots.value
    return list.length ? list.reduce((n, s) => n + s.rating, 0) / list.length : 0
  })
  const openTickets = computed(() => tickets.value.filter((t) => t.stage !== '已办结').length)
  const closedSpots = computed(() => spots.value.filter((s) => s.closed))

  /* ── 动作 ── */
  function moveTicket(id: string, stage: TicketStage) {
    const t = tickets.value.find((x) => x.id === id)
    if (!t) return
    t.stage = stage
    t.logs.push({ at: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }), action: `状态流转至「${stage}」`, by: '管理员' })
  }

  function addSpot(input: Omit<Spot, 'id' | 'rating' | 'visitors' | 'closed'>) {
    spots.value.unshift({ ...input, id: `s${Date.now()}`, rating: 0, visitors: 0, closed: false })
  }

  /** 管理员在地图上点选校准坐标 */
  function setSpotCoord(id: string, coord: [number, number]) {
    const s = spots.value.find((x) => x.id === id)
    if (!s) return
    s.coord = coord
    s.coordSource = '管理员校准'
  }

  function removeSpot(id: string) {
    spots.value = spots.value.filter((s) => s.id !== id)
    const next = { ...slots.value }
    delete next[id]
    slots.value = next
  }

  function toggleSpotClosed(id: string, reason?: string) {
    const s = spots.value.find((x) => x.id === id)
    if (!s) return
    s.closed = !s.closed
    s.closedReason = s.closed ? reason || '因不可抗力临时关闭' : undefined
    if (s.closed && slots.value[s.id]) slots.value[s.id] = slots.value[s.id].map((sl) => ({ ...sl, status: '未开放' }))
  }

  function setSlotStatus(spotId: string, index: number, status: Slot['status']) {
    const list = slots.value[spotId]
    if (list && list[index]) list[index].status = status
  }

  function hideReview(id: string) {
    const r = reviews.value.find((x) => x.id === id)
    if (r) r.hidden = true
  }
  function deleteReview(id: string) {
    reviews.value = reviews.value.filter((r) => r.id !== id)
  }

  function publishNotice(n: Omit<Notice, 'id' | 'date'>) {
    notices.value.unshift({ ...n, id: `n${Date.now()}`, date: new Date().toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }) })
  }

  /* ── 带落库的对外动作（组件只调这些） ── */
  const actions = {
    /**
     * 新增资源：返回「真实资源 id」。
     *
     * 原实现只发请求不返回任何东西，组件只能自己猜 id（`s${Date.now()}`），
     * 而后端 auto_increment 出来的 id 是另一套值，于是新资源的档期被挂到了
     * 不相干的资源上，新资源自身永远「暂未开放预约时段」。
     * 现在后端返回 {ok, id}，这里把 id 透出去，组件用它挂档期。
     */
    async addSpot(input: Omit<Spot, 'id' | 'rating' | 'visitors' | 'closed'>): Promise<string | undefined> {
      if (!apiEnabled) {
        addSpot(input)
        return spots.value[0]?.id
      }
      try {
        const res = await api.post<{ ok?: boolean; id?: string | number } | null>('/spots', input)
        await hydrate()
        const id = res && res.id !== undefined && res.id !== null ? String(res.id) : undefined
        return id ?? spots.value[0]?.id
      } catch (e) {
        apiError.value = e instanceof Error ? e.message : String(e)
        // 后端不可用时仍让界面本地生效，便于离线演示
        addSpot(input)
        return spots.value[0]?.id
      }
    },
    removeSpot(id: string) {
      return persist(`/spots/${encodeURIComponent(id)}`, null, () => removeSpot(id), 'del')
    },
    toggleSpotClosed(id: string, reason?: string) {
      const s = spots.value.find((x) => x.id === id)
      const next = !s?.closed
      return persist(`/spots/${encodeURIComponent(id)}/closed`, { closed: next, reason }, () => toggleSpotClosed(id, reason))
    },
    setSpotCoord(id: string, coord: [number, number]) {
      return persist(`/spots/${encodeURIComponent(id)}/coord`, { coord }, () => setSpotCoord(id, coord))
    },
    moveTicket(id: string, stage: TicketStage) {
      return persist(`/tickets/${encodeURIComponent(id)}/stage`, { stage }, () => moveTicket(id, stage))
    },
    addTicket(t: { title: string; spot: string; level: '高' | '中' | '低'; reporter: string }) {
      const item: Ticket = {
        id: `T-${Date.now().toString().slice(-8)}`,
        title: t.title,
        spot: t.spot,
        level: t.level,
        stage: '待受理',
        reporter: t.reporter,
        createdAt: new Date().toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }),
        logs: [{ at: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }), action: '游客提交工单', by: '系统' }],
      }
      return persist('/tickets', item, () => { tickets.value.unshift(item) }, 'post')
    },
    hideReview(id: string) {
      return persist(`/reviews/${encodeURIComponent(id)}/hidden`, { hidden: true }, () => hideReview(id))
    },
    deleteReview(id: string) {
      return persist(`/reviews/${encodeURIComponent(id)}`, null, () => deleteReview(id), 'del')
    },
    setReviewsOpen(open: boolean) {
      return persist('/settings/reviews-open', { open }, () => { reviewsOpen.value = open })
    },
    publishNotice(n: Omit<Notice, 'id' | 'date'>) {
      return persist('/notices', n, () => publishNotice(n), 'post')
    },
    /** 游客发布评价：后端存在时落库，否则插到本地列表头部 */
    addReview(input: { spot: string; content: string; rating: number }) {
      const r: Review = {
        id: `r${Date.now()}`,
        spot: input.spot,
        user: '我（游客）',
        avatarTone: Math.floor(Math.random() * 6),
        rating: input.rating,
        content: input.content,
        time: '刚刚',
        likes: 0,
        hidden: false,
      }
      return persist('/reviews', r, () => { reviews.value.unshift(r) }, 'post')
    },
    setAdminCode(code: string) {
      return persist('/admin/code', { code }, () => { adminCode.value = code })
    },

    /**
     * 真实登录：POST /api/system/login（form-data）。
     * 后端返回 {code,message,data:{token,role_code,permissions,...}}。
     * 成功写 token 到本地并覆盖身份；失败抛出 message 供弹窗展示，不落本地兜底。
     */
    async login(username: string, password: string): Promise<void> {
      if (!apiEnabled) throw new Error('未配置后端接口地址，无法登录（本地演示请用管理员入口）')
      const res = await api.postForm<{ code: number; message: string; data: AuthUser | null }>(
        '/system/login', { username, password })
      if (!res || res.code !== 200 || !res.data?.token) {
        throw new Error(res?.message || '登录失败')
      }
      authUser.value = res.data
      setToken(res.data.token)
      role.value = 'visitor' // 真实登录时以服务端角色为准，退出演示态
      apiError.value = ''
    },

    /** 退出登录：清 token 与身份，回到游客态 */
    logout() {
      authUser.value = null
      role.value = 'visitor'
      setToken('')
    },

    /** 修改密码：form-data，带 token；成功后提示重新登录 */
    async changePassword(oldPassword: string, newPassword: string): Promise<void> {
      if (!apiEnabled) throw new Error('未配置后端接口地址，无法修改密码')
      const res = await api.postForm<{ code: number; message: string }>(
        '/system/change-password', { old_password: oldPassword, new_password: newPassword })
      if (!res || res.code !== 200) throw new Error(res?.message || '修改密码失败')
    },

    /** 启动时用本地 token 恢复登录态；token 失效则静默回到游客态 */
    async restoreAuth(): Promise<void> {
      if (!apiEnabled || !getToken()) return
      try {
        const res = await api.get<{ code: number; data: AuthUser | null }>('/system/me')
        if (res?.code === 200 && res.data) authUser.value = { ...res.data, token: getToken() }
        else { authUser.value = null; setToken('') }
      } catch {
        authUser.value = null
        setToken('')
      }
    },
  }

  function enterAdmin() { role.value = 'admin' }
  function exitAdmin() { role.value = 'visitor'; authUser.value = null; setToken('') }

  return {
    role, isAdmin, authUser, roleCode, roleLabel, permissions, can,
    adminCode, dataSource, apiError, hydrate, loadSlots,
    spots, openSpots, closedSpots, slots,
    reviews, reviewsOpen, visibleReviews,
    tickets, openTickets, notices, trend, categories,
    totalVisitors, avgRating,
    ...actions,
    enterAdmin, exitAdmin,
  }
})

export const pinia = createPinia()
