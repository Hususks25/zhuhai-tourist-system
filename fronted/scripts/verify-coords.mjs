/**
 * 坐标校验脚本
 * 用法：node scripts/verify-coords.mjs
 *
 * 作用：把 spots 的经纬度逐个丢进珠海三区多边形里做点在多边形内判断，
 * 输出「声称所属区 / 实际命中区 / 与声称区边界最近距离」，
 * 用来发现坐标写错（掉进海里、跑到隔壁区、整条数据是别的城市的）。
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const geo = JSON.parse(fs.readFileSync(path.join(root, 'src/data/zh.json'), 'utf8'))

/* 从 stores/app.ts 里把 spots 数组抠出来解析（避免引入构建链） */
const src = fs.readFileSync(path.join(root, 'src/stores/app.ts'), 'utf8')
const startIdx = src.indexOf('const spots = ref<Spot[]>([')
const block = src.slice(startIdx, src.indexOf('\n])', startIdx))
const rows = block
  .split(/\n  \{\n/)
  .slice(1)
  .map((chunk) => {
    const g = (re) => (chunk.match(re) || [])[1]
    return {
      id: g(/id: '([^']+)'/),
      name: g(/name: '([^']+)'/),
      district: g(/district: '([^']+)'/),
      category: g(/category: '([^']+)'/),
      lng: +g(/coord: \[([\d.]+),/),
      lat: +g(/coord: \[[\d.]+, ([\d.]+)\]/),
      address: g(/address: '([^']+)'/),
      source: g(/coordSource: '([^']+)'/),
    }
  })
  .filter((r) => r.name)

/* ── 几何工具 ── */
function toPolys(feature) {
  const g = feature.geometry
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates
  return polys.map((rings) => rings[0]) // 只取外环，珠海三区无飞地内环影响
}

function inRing(pt, ring) {
  const [x, y] = pt
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i]
    const [xj, yj] = ring[j]
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside
  }
  return inside
}

function inFeature(pt, feature) {
  return toPolys(feature).some((ring) => inRing(pt, ring))
}

/** 点到线段的球面距离（米） */
function distToSegment(pt, a, b) {
  const R = 6371000
  const rad = Math.PI / 180
  const toXY = (p) => [p[0] * rad * Math.cos(22.2 * rad) * R, p[1] * rad * R]
  const P = toXY(pt), A = toXY(a), B = toXY(b)
  const dx = B[0] - A[0], dy = B[1] - A[1]
  const len2 = dx * dx + dy * dy
  let t = len2 ? ((P[0] - A[0]) * dx + (P[1] - A[1]) * dy) / len2 : 0
  t = Math.max(0, Math.min(1, t))
  const cx = A[0] + t * dx, cy = A[1] + t * dy
  return Math.hypot(P[0] - cx, P[1] - cy)
}

function distToFeature(pt, feature) {
  let best = Infinity
  for (const ring of toPolys(feature)) {
    for (let i = 1; i < ring.length; i++) best = Math.min(best, distToSegment(pt, ring[i - 1], ring[i]))
  }
  return best
}

/* ── 逐个判定 ── */
const FEATURES = geo.features
const results = rows.map((r) => {
  const pt = [r.lng, r.lat]
  const hit = FEATURES.filter((f) => inFeature(pt, f)).map((f) => f.properties.name)
  const nearest = FEATURES
    .map((f) => ({ name: f.properties.name, d: distToFeature(pt, f) }))
    .sort((a, b) => a.d - b.d)[0]
  // 允许 "A区和B区交界" 这类多区归属：命中其中任一区即算通过
  // 支持 "金湾区和香洲区交界" 这类多区归属：只要 district 文本里出现了区名就算声称
  const claimedNames = FEATURES.map((f) => f.properties.name).filter((n) => r.district.includes(n))
  const claimedFeats = FEATURES.filter((f) => claimedNames.includes(f.properties.name))
  const dClaimed = claimedFeats.length
    ? Math.min(...claimedFeats.map((f) => distToFeature(pt, f)))
    : Infinity
  return { ...r, claimedNames, hit: hit.join('/') || '（不在任何区，落海或市界外）', nearest: nearest.name, dNearest: nearest.d, dClaimed }
})

const pad = (s, n) => String(s).padEnd(n, ' ')
const padL = (s, n) => String(s).padStart(n, ' ')

console.log('')
console.log(pad('景点', 14) + pad('声称', 20) + pad('实际命中', 12) + padL('距区界', 10) + padL('最近区', 8) + '  来源')
console.log('-'.repeat(78))
let bad = 0
for (const r of results) {
  const ok = r.claimedNames.length ? r.claimedNames.some((n) => r.hit.includes(n)) : r.hit === r.district
  if (!ok) bad++
  console.log(
    pad(r.name, 14) +
      pad(r.district, 20) +
      pad(r.hit, 12) +
      padL(r.dClaimed === Infinity ? '-' : `${Math.round(r.dClaimed)} m`, 10) +
      padL(r.nearest, 8) +
      '  ' + (r.source || '-') +
      (ok ? '' : '  ← 需修正'),
  )
}
console.log('-'.repeat(78))
console.log(`共 ${results.length} 处，命中 ${results.length - bad} 处，异常 ${bad} 处`)
