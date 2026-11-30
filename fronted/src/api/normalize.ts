/**
 * 接口数据归一化
 *
 * 现实情况：既有后端的字段命名很少刚好和前端一致（`user_name` / `avatarTone` / `lng+lat` 分列 /
 * `closed = 0|1`）。与其让用户去改后端，不如在前端收口做一次映射：
 * 后端照自己的习惯返回，前端负责转成组件要的形状。
 *
 * 所有函数都是「尽力而为」：拿不到就退回默认值，绝不抛错导致整页白屏。
 */
import type { CategoryShare, Notice, Review, Slot, Spot, Ticket, TicketStage, TrendPoint } from '../stores/app'

type Any = Record<string, any>

const arr = <T>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : [])
const num = (v: unknown, d = 0): number => {
  const n = typeof v === 'string' ? Number(v) : (v as number)
  return Number.isFinite(n) ? n : d
}
const str = (v: unknown, d = ''): string => (v === null || v === undefined ? d : String(v))
const bool = (v: unknown): boolean => v === true || v === 1 || v === '1' || v === 'true'

/** 兼容 { coord:[lng,lat] } / { lng, lat } / { longitude, latitude } 三种写法 */
function toCoord(o: Any): [number, number] {
  if (Array.isArray(o.coord) && o.coord.length >= 2) {
    return [num(o.coord[0]), num(o.coord[1])]
  }
  const lng = o.lng ?? o.lon ?? o.longitude ?? o.x
  const lat = o.lat ?? o.latitude ?? o.y
  return [num(lng), num(lat)]
}

const SLOT_STATUS = ['可预约', '余位紧张', '已满', '未开放'] as const
const STAGES: TicketStage[] = ['待受理', '处理中', '待回访', '已办结']

export function normalizeSpots(raw: unknown): Spot[] {
  return arr<Any>(raw)
    .filter((o) => o && (o.name || o.id))
    .map((o, i) => {
      const coord = toCoord(o)
      return {
        id: str(o.id, `s-api-${i}`),
        name: str(o.name),
        district: str(o.district, '香洲区') as Spot['district'],
        category: str(o.category, '人文') as Spot['category'],
        coord,
        address: str(o.address),
        coordSource: str(o.coordSource ?? o.coord_source, '待补录') as Spot['coordSource'],
        intro: str(o.intro),
        rating: num(o.rating),
        visitors: num(o.visitors),
        closed: bool(o.closed),
        closedReason: o.closedReason ?? o.closed_reason ?? undefined,
      }
    })
}

export function normalizeSlots(raw: unknown): Slot[] {
  return arr<Any>(raw)
    .filter((o) => o && (o.time || o.time_label))
    .map((o) => {
      const s = str(o.status)
      return {
        time: str(o.time ?? o.time_label),
        status: (SLOT_STATUS as readonly string[]).includes(s) ? (s as Slot['status']) : '未开放',
      }
    })
}

export function normalizeReviews(raw: unknown): Review[] {
  return arr<Any>(raw)
    .filter((o) => o && (o.content || o.id))
    .map((o, i) => ({
      id: str(o.id, `r-api-${i}`),
      spot: str(o.spot ?? o.spot_name),
      user: str(o.user ?? o.user_name, '匿名游客'),
      avatarTone: num(o.avatarTone ?? o.avatar_tone, i % 6),
      rating: num(o.rating),
      content: str(o.content),
      time: str(o.time ?? o.created_label),
      likes: num(o.likes),
      hidden: bool(o.hidden),
    }))
}

export function normalizeTickets(raw: unknown): Ticket[] {
  return arr<Any>(raw)
    .filter((o) => o && (o.id || o.title))
    .map((o, i) => {
      const stage = str(o.stage)
      return {
        id: str(o.id, `T-api-${i}`),
        title: str(o.title),
        spot: str(o.spot ?? o.spot_name),
        level: (['高', '中', '低'].includes(str(o.level)) ? str(o.level) : '低') as Ticket['level'],
        stage: (STAGES as string[]).includes(stage) ? (stage as TicketStage) : '待受理',
        reporter: str(o.reporter),
        createdAt: str(o.createdAt ?? o.created_label),
        logs: arr<Any>(o.logs).map((l) => ({
          at: str(l.at ?? l.at_label),
          action: str(l.action),
          by: str(l.by ?? l.by_user),
        })),
      }
    })
}

export function normalizeNotices(raw: unknown): Notice[] {
  return arr<Any>(raw)
    .filter((o) => o && (o.title || o.id))
    .map((o, i) => ({
      id: str(o.id, `n-api-${i}`),
      title: str(o.title),
      body: str(o.body),
      date: str(o.date ?? o.date_label),
    }))
}

export function normalizeTrend(raw: unknown): TrendPoint[] {
  return arr<Any>(raw)
    .filter((o) => o && (o.time || o.hour_label))
    .map((o) => ({
      time: str(o.time ?? o.hour_label),
      flow: num(o.flow),
      baseline: num(o.baseline),
    }))
}

export function normalizeCategories(raw: unknown): CategoryShare[] {
  const list = arr<Any>(raw)
    .filter((o) => o && o.name !== undefined)
    .map((o) => ({ name: str(o.name), value: num(o.value) }))

  // 饼图 tooltip 与图例都按百分比渲染（`{{ value }}%`）。
  // 后端如果返回的是「条数」（旧版本就是返回条数，22 条资源显示成 22%），
  // 这里按总和换算成百分比，保证不管后端给哪种口径，页面显示都是占比。
  const total = list.reduce((n, x) => n + x.value, 0)
  if (total > 0 && Math.abs(total - 100) > 0.5) {
    return list.map((x) => ({ name: x.name, value: Math.round((x.value / total) * 1000) / 10 }))
  }
  return list
}
