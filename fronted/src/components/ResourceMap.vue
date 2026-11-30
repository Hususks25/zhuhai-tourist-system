<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/lib/echarts'
import EChart from './EChart.vue'
import { useApp } from '../stores/app'
import zhGeo from '../data/zh.json'

const props = withDefaults(
  defineProps<{
    /** 校准模式：点击地图任意位置返回经纬度，用于给景点重新定位 */
    calibrate?: boolean
    /** 校准模式下高亮的目标景点 */
    focusId?: string | null
  }>(),
  { calibrate: false, focusId: null },
)

const store = useApp()
const geoJson = zhGeo as unknown as Parameters<typeof echarts.registerMap>[1]

if (!echarts.getMap('zhuhai-pale')) {
  echarts.registerMap('zhuhai-pale', geoJson as never)
}

const emit = defineEmits<{
  (e: 'pick', id: string): void
  (e: 'pickCoord', lng: number, lat: number): void
}>()

/** 视野两档：本岛（含近海岛） / 全域（含外伶仃、担杆等东部列岛） */
const SCOPE = {
  main: [[113.05, 22.47], [113.78, 21.94]] as [[number, number], [number, number]],
  all: [[113.05, 22.48], [114.37, 21.78]] as [[number, number], [number, number]],
}
const scope = ref<'main' | 'all'>('main')

const C = {
  land: '#ffffff',
  landAlt: '#fbfaf8',
  border: '#dcd7cf',
  soft: '#ece8e1',
  ink: '#23211e',
  inkDim: '#7a746d',
  accent: '#2f6b5f',
  dim: '#bdb6ad',
  danger: '#b4544a',
}

const option = computed<echarts.EChartsCoreOption>(() => {
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: '#fff',
      borderColor: '#e6e2db',
      borderWidth: 1,
      padding: [8, 11],
      extraCssText: 'box-shadow:0 8px 24px rgba(45,40,35,.10);border-radius:10px;',
      textStyle: { color: C.ink, fontSize: 12, fontFamily: 'inherit' },
      formatter: (p: any) => {
        if (p.seriesType === 'effectScatter' || p.seriesType === 'scatter') {
          const s = store.spots.find((x) => x.name === p.name)
          if (!s) return p.name
          const state = s.closed ? '<span style="color:#b4544a">已关闭</span>' : '开放中'
          return (
            `<b>${s.name}</b><br/>` +
            `<span style="color:#7a746d">${s.address}</span><br/>` +
            `今日预约 ${Number(s.visitors).toLocaleString()} 人 · 评分 ${s.rating || '—'}<br/>` +
            `<span style="color:#9a938b">${s.coord[0].toFixed(4)}, ${s.coord[1].toFixed(4)} · ${state}</span>`
          )
        }
        const d = store.spots.filter((s) => s.district === p.name)
        return `<b>${p.name}</b><br/><span style="color:#7a746d">收录资源 ${d.length} 处</span>`
      },
    },
    geo: {
      map: 'zhuhai-pale',
      // 锁定层：不缩放、不平移，视窗完全由 boundingCoords 决定
      roam: false,
      zoom: 1,
      boundingCoords: SCOPE[scope.value],
      itemStyle: { areaColor: 'transparent', borderColor: 'transparent' },
      emphasis: { itemStyle: { areaColor: 'transparent' }, label: { show: false } },
      silent: true,
    },
    series: [
      {
        type: 'map',
        map: 'zhuhai-pale',
        // 必须与 geo 组件用同一套 boundingCoords，否则 map 与 scatter 两套坐标系会错位
        boundingCoords: SCOPE[scope.value],
        data: [
          { name: '香洲区', value: 1 },
          { name: '斗门区', value: 2 },
          { name: '金湾区', value: 3 },
        ],
        itemStyle: {
          areaColor: C.land,
          borderColor: C.border,
          borderWidth: 1.1,
          shadowColor: 'rgba(45,40,35,.07)',
          shadowBlur: 18,
          shadowOffsetY: 6,
        },
        label: {
          show: true,
          position: 'inside',
          color: C.dim,
          fontSize: 10.5,
          fontFamily: 'inherit',
          formatter: (p: any) => p.name,
        },
        emphasis: {
          itemStyle: { areaColor: C.landAlt, borderColor: '#c9c2b8' },
          label: { color: C.inkDim },
        },
        select: { disabled: true },
      },
      {
        // ── 唯一地点图层：开放中 + 已关闭 全部点位同系列、同坐标系、同 zlevel ──
        // 合并前提：两者都锚在 geo 经纬度上，位置语义完全一致，拆两个系列只是历史上分开写
        type: 'effectScatter',
        coordinateSystem: 'geo',
        zlevel: 3,
        // 点位本体不参与任何位移/缩放交互
        draggable: false,
        symbolOffset: [0, 0],
        rippleEffect: { brushType: 'stroke', scale: 2.6, period: 4 },
        // 尺寸可按单项覆盖：开放态按客流放大，关闭态固定 9px 且不呼吸
        symbolSize: 9,
        data: [
          ...store.openSpots.map((s) => ({
            name: s.name,
            value: [...s.coord, s.visitors],
            symbolSize: Math.max(8, Math.min(16, 8 + (Number(s.visitors) / 18420) * 8)),
            itemStyle: {
              color: s.id === props.focusId ? C.danger : s.rating >= 4.6 ? C.accent : '#8f9d92',
            },
            // 标签避让：按「资源名」判断而不是按 id。
            // 本地演示数据的 id 是 s1/s2/s7，后端返回的是 "1"/"2"/"7"，
            // 原先按 id 判断在接后端时一条都不命中，密集区标签就会互相压住。
            label:
              /情侣路|珠海渔女/.test(s.name)
                ? { position: 'bottom', distance: 7 }
                : /长隆|海洋王国/.test(s.name)
                  ? { position: 'left', distance: 7 }
                  : /口岸/.test(s.name)
                    ? { position: 'right', distance: 7 }
                    : undefined,
          })),
          ...store.closedSpots.map((s) => ({
            name: s.name,
            value: [...s.coord, s.visitors],
            // 关闭态不呼吸：rippleEffect 置 0，仍在同一图层里
            rippleEffect: { scale: 0 },
            itemStyle: { color: '#fff', borderColor: C.dim, borderWidth: 1.4, borderType: 'dashed' as const },
            label: { formatter: `${s.name}（关闭）`, color: C.dim },
          })),
        ],
        label: {
          show: true,
          position: 'right',
          distance: 6,
          // 逐项覆盖优先，未覆盖的走这里
          formatter: (p: any) => p.name,
          color: C.inkDim,
          fontSize: 10.5,
          fontFamily: 'inherit',
        },
        // 悬停只做轻微放大反馈，锚点不动；关闭态在数据项里逐个禁用
        emphasis: { scale: 1.3, label: { color: C.ink, fontWeight: 600 } },
        labelLayout: { hideOverlap: true },
      },
    ],
  }
})

type ChartInst = NonNullable<NonNullable<typeof chartRef>['value']>['chart'] extends infer T ? NonNullable<T> : never
const chartRef = ref<{ chart: echarts.EChartsType | null } | null>(null)

/**
 * 固定位置保险：
 * roam:false 后 ECharts 已不再响应滚轮/拖拽，但下面两种情况仍可能让视窗漂移
 * 1) 切换「本岛/全域」后 boundingCoords 重算，上一档的 zoom/center 残留
 * 2) 触控板 pinch 被浏览器转成 wheel，或图形被误拖，触发 georoam / dragend
 * 统一做法：收到这些事件就把 zoom 归 1、center 清空，且不改动坐标数据，
 * 于是标记永远落在原始经纬度上——视觉上等于「拖了会弹回原位」。
 */
function resetViewport(chart: ChartInst) {
  chart.setOption({
    geo: { id: 'fixed-geo', zoom: 1, center: null, boundingCoords: SCOPE[scope.value] },
  })
}

function bindChart(chart: ChartInst | null) {
  if (!chart) return
  chart.off('georoam')
  chart.off('dragend')
  chart.off('zoom')
  chart.on('georoam', () => resetViewport(chart))
  chart.on('dragend', () => resetViewport(chart))
  chart.on('zoom', () => resetViewport(chart))
}

onMounted(() => {
  // EChart 子组件 onMounted 早于父级，此处 chart 已就绪
  bindChart(chartRef.value?.chart ?? null)
})

onBeforeUnmount(() => {
  const chart = chartRef.value?.chart as ChartInst | undefined
  if (!chart) return
  chart.off('georoam')
  chart.off('dragend')
  chart.off('zoom')
})

watch(scope, () => {
  const chart = chartRef.value?.chart
  if (chart) requestAnimationFrame(() => resetViewport(chart))
})

function onClick(p: any) {
  if (props.calibrate) return
  const s = store.spots.find((x) => x.name === p.name)
  if (s) emit('pick', s.id)
}

/** 校准：任意像素 → 经纬度（GeoJSON 与底图同坐标系，不做 GCJ-02 偏移） */
const wrapEl = ref<HTMLElement | null>(null)
function onWrapClick(e: MouseEvent) {
  if (!props.calibrate) return
  const chart = chartRef.value?.chart
  const el = wrapEl.value
  if (!chart || !el) return
  const r = el.getBoundingClientRect()
  const pt = chart.convertFromPixel({ seriesIndex: 0 }, [e.clientX - r.left, e.clientY - r.top]) as number[]
  if (pt && Number.isFinite(pt[0]) && Number.isFinite(pt[1])) {
    emit('pickCoord', +pt[0].toFixed(5), +pt[1].toFixed(5))
  }
}
</script>

<template>
  <div ref="wrapEl" class="map-wrap" :class="{ calibrating: calibrate }" @click="onWrapClick">
    <EChart ref="chartRef" :option="option" @click="onClick" />
    <div v-if="!calibrate" class="scope-switch" @click.stop>
      <button type="button" :class="{ on: scope === 'main' }" @click="scope = 'main'">本岛</button>
      <button type="button" :class="{ on: scope === 'all' }" @click="scope = 'all'">全域</button>
    </div>
    <p v-if="calibrate" class="calib-tip">校准模式：在地图上点击目标位置即可取经纬度</p>
  </div>
</template>

<style scoped>
.map-wrap { position: relative; width: 100%; height: 100%; min-height: 0; }
/* 交互收口：滚轮/pinch 不再缩放，双指与鼠标拖动不再平移；仅保留点击 */
.map-wrap :deep(.chart-root),
.map-wrap :deep(.chart-root canvas) {
  touch-action: pan-y;
  -webkit-user-select: none;
  user-select: none;
  cursor: pointer;
}
.map-wrap.calibrating :deep(.chart-root) { cursor: crosshair; }
.scope-switch {
  position: absolute;
  right: 8px; top: 6px;
  display: flex;
  gap: 2px;
  padding: 2px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.88);
  box-shadow: inset 0 0 0 1px #eee9e2;
}
.scope-switch button {
  border: 0;
  background: transparent;
  color: var(--ink-400);
  font-size: 11px;
  line-height: 20px;
  padding: 0 9px;
  border-radius: 999px;
  cursor: pointer;
}
.scope-switch button:hover { color: var(--ink-700); }
.scope-switch button.on { background: #f1eee8; color: var(--ink-900); font-weight: 600; }
.map-wrap.calibrating { cursor: crosshair; }
.calib-tip {
  position: absolute;
  left: 10px; bottom: 8px;
  margin: 0;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: inset 0 0 0 1px #eee9e2;
  font-size: 11px;
  color: var(--ink-400);
  pointer-events: none;
}
</style>
