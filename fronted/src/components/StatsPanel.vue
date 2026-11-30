<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import EChart from './EChart.vue'
import { useApp } from '../stores/app'
import { spring, ZETA_LOCKED, type SpringHandle } from '../lib/spring'

const store = useApp()

const C = {
  ink: '#23211e',
  dim: '#9a938b',
  line: '#eae7e1',
  accent: '#2f6b5f',
  accentSoft: 'rgba(47,107,95,.12)',
  grey: '#c3bcb2',
  grid: '#f0ede8',
}

/** 空数据兜底点：trend 为空时也不能让 current.time 取到 undefined */
const EMPTY_POINT = { time: '--:--', flow: 0, baseline: 0 }

/** 磁吸游标：当前吸附的数据点下标 */
const active = ref(0)
const hovering = ref(false)
const chartRef = ref<{ chart: import('echarts').EChartsType | null } | null>(null)

/**
 * 合法下标：trend 的长度是会变的（本地演示 13 个点、真实后端 14 个点、
 * 接口降级时可能只剩 1 个点）。原先这里写死 ref(9)，
 * 接上真实后端只有 3 个点时 trend[9] 是 undefined → 整个统计页白屏。
 * 所有取值统一走 safeActive，越界自动夹到最后一个点。
 */
const safeActive = computed(() => {
  const last = Math.max(0, store.trend.length - 1)
  return Math.min(Math.max(active.value, 0), last)
})

/** 当前吸附的数据点（永远有值） */
const current = computed(() => store.trend[safeActive.value] ?? EMPTY_POINT)

/** 码表当前显示值（整数） */
const dialValue = ref(0)
let dialSpring: SpringHandle | null = null

function spinTo(next: number) {
  dialSpring?.stop()
  dialSpring = spring(dialValue.value, Number.isFinite(next) ? next : 0, (v) => { dialValue.value = v }, {
    stiffness: 120,
    zeta: ZETA_LOCKED, // 阻尼比 1：不残留抖动，机械码表式到位
    precision: 0.4,
  })
}

// 游标移动或数据源切换（trend 长度变化）都重新上表，不会读到 undefined
watch(current, (c) => spinTo(c.flow), { immediate: true })
onBeforeUnmount(() => dialSpring?.stop())

const delta = computed(() => {
  const v = Math.round(dialValue.value)
  const b = current.value.baseline
  return b ? ((v - b) / b) * 100 : 0
})

/** 码表数字：逐位拆分，用于机械翻滚 */
const digits = computed(() => Math.round(dialValue.value).toLocaleString('en-US').split(''))

const option = computed(() => ({
  backgroundColor: 'transparent',
  animationDuration: 420,
  animationEasing: 'cubicOut' as const,
  grid: { left: 8, right: 14, top: 18, bottom: 4, containLabel: true },
  tooltip: { show: false },
  xAxis: {
    type: 'category',
    data: store.trend.map((t) => t.time),
    boundaryGap: false,
    axisLine: { lineStyle: { color: C.line } },
    axisTick: { show: false },
    axisLabel: { color: C.dim, fontSize: 10.5, fontFamily: 'inherit', margin: 10 },
  },
  yAxis: {
    type: 'value',
    splitNumber: 4,
    splitLine: { lineStyle: { color: C.grid, type: 'solid' } },
    axisLabel: { color: C.dim, fontSize: 10.5, fontFamily: 'inherit', formatter: (v: number) => (v >= 10000 ? `${v / 1000}k` : v) },
  },
  series: [
    {
      name: '昨日同期',
      type: 'line',
      smooth: 0.35,
      symbol: 'none',
      data: store.trend.map((t) => t.baseline),
      lineStyle: { color: C.grey, width: 1.2, type: [4, 4] },
      z: 2,
    },
    {
      name: '今日预约',
      type: 'line',
      smooth: 0.35,
      symbol: 'circle',
      symbolSize: 0,
      data: store.trend.map((t) => t.flow),
      lineStyle: { color: C.accent, width: 2.2 },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(47,107,95,.16)' },
            { offset: 1, color: 'rgba(47,107,95,0)' },
          ],
        },
      },
      z: 3,
      markPoint: {
        symbol: 'circle',
        symbolSize: 11,
        itemStyle: { color: '#fff', borderColor: C.accent, borderWidth: 2.4, shadowColor: 'rgba(47,107,95,.28)', shadowBlur: 10 },
        label: { show: false },
        data: [{ coord: [current.value.time, current.value.flow] }],
        silent: true,
      },
      markLine: {
        silent: true,
        symbol: 'none',
        lineStyle: { color: C.accentSoft, width: 1, type: 'solid' },
        label: { show: false },
        data: [{ xAxis: current.value.time }],
      },
    },
  ],
}))

/** 指针移动 → 磁吸最近数据点 */
function onMove(e: MouseEvent) {
  const chart = chartRef.value?.chart
  if (!chart || !store.trend.length) return
  const point = [e.clientX, e.clientY]
  if (!chart.containPixel({ gridIndex: 0 }, point)) return
  const pos = chart.convertFromPixel({ gridIndex: 0 }, point)
  if (!pos) return
  const idx = Math.round(pos[0] as number)
  const clamped = Math.min(store.trend.length - 1, Math.max(0, idx))
  if (clamped !== active.value) active.value = clamped
}

const pieOption = computed(() => ({
  backgroundColor: 'transparent',
  animationDuration: 480,
  tooltip: {
    trigger: 'item',
    backgroundColor: '#fff',
    borderColor: '#e6e2db',
    borderWidth: 1,
    padding: [7, 10],
    extraCssText: 'box-shadow:0 8px 24px rgba(45,40,35,.10);border-radius:10px;',
    textStyle: { color: C.ink, fontSize: 12, fontFamily: 'inherit' },
    formatter: (p: any) => `${p.name}<br/><b>${p.value}%</b>`,
  },
  series: [
    {
      type: 'pie',
      radius: ['62%', '86%'],
      center: ['50%', '52%'],
      avoidLabelOverlap: true,
      padAngle: 2,
      itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
      label: { show: false },
      labelLine: { show: false },
      emphasis: { scale: true, scaleSize: 6 },
      data: store.categories.map((c, i) => ({
        name: c.name,
        value: c.value,
        itemStyle: { color: ['#2f6b5f', '#7f8f84', '#b6b1a8', '#d3cdc4', '#e6e1d9'][i] },
      })),
    },
  ],
}))

const peak = computed(() => store.trend.reduce((m, t) => (t.flow > m.flow ? t : m), store.trend[0] ?? EMPTY_POINT))
/** 最后一个数据点（用于「截至 xx:xx」文案），trend 为空时兜底 */
const lastPoint = computed(() => store.trend[store.trend.length - 1] ?? EMPTY_POINT)
const overallDelta = computed(() => {
  const cur = store.trend.reduce((n, t) => n + t.flow, 0)
  const base = store.trend.reduce((n, t) => n + t.baseline, 0)
  return base ? ((cur - base) / base) * 100 : 0
})
</script>

<template>
  <div class="stats">
    <div class="kpi-band">
      <div class="kpi">
        <span class="t-cap">今日预约总数</span>
        <b class="num">{{ store.totalVisitors.toLocaleString() }}</b>
        <em class="t-cap">截至 {{ lastPoint.time }}</em>
      </div>
      <div class="kpi">
        <span class="t-cap">峰值时段</span>
        <b class="num">{{ peak.time }}</b>
        <em class="t-cap">{{ peak.flow.toLocaleString() }} 人</em>
      </div>
      <div class="kpi">
        <span class="t-cap">较昨日同期</span>
        <b class="num">{{ overallDelta > 0 ? '+' : '' }}{{ overallDelta.toFixed(1) }}%</b>
        <em class="t-cap">全天累计对比</em>
      </div>
      <div class="kpi">
        <span class="t-cap">关闭资源</span>
        <b class="num">{{ store.closedSpots.length }}</b>
        <em class="t-cap">共收录 {{ store.spots.length }} 处</em>
      </div>
    </div>

    <div class="trend-card">
      <header class="s-head">
        <div>
          <p class="t-sm">预约人数趋势（今日 vs 昨日同期）</p>
          <p class="t-cap">鼠标在图上滑动，游标自动磁吸最近的数据点，顶部数值像机械码表一样翻滚到位</p>
        </div>
        <div class="dial" :class="{ live: hovering }">
          <span class="dial-cap">{{ current.time }} 预约人数</span>
          <span class="dial-num num">
            <i v-for="(d, i) in digits" :key="i" :class="{ sep: d === ',' }">{{ d }}</i>
          </span>
          <span class="dial-meta num">较昨日同期 {{ delta >= 0 ? '+' : '' }}{{ delta.toFixed(1) }}%</span>
        </div>
      </header>
      <div
        class="chart-hit"
        @mousemove="onMove"
        @mouseenter="hovering = true"
        @mouseleave="hovering = false"
      >
        <EChart ref="chartRef" :option="option" />
      </div>
      <ul class="tick-row">
        <li v-for="(t, i) in store.trend" :key="t.time" :class="{ on: i === safeActive }">
          <span class="num">{{ t.time.slice(0, 2) }}</span>
        </li>
      </ul>
    </div>

    <div class="pie-card">
      <header class="s-head">
        <div>
          <p class="t-sm">资源类型构成</p>
          <p class="t-cap">按收录资源条数占比</p>
        </div>
      </header>
      <div class="pie-wrap"><EChart :option="pieOption" /></div>
      <ul class="legend">
        <li v-for="(c, i) in store.categories" :key="c.name">
          <i :style="{ background: ['#2f6b5f', '#7f8f84', '#b6b1a8', '#d3cdc4', '#e6e1d9'][i] }" />
          <span>{{ c.name }}</span>
          <b class="num">{{ c.value }}%</b>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.stats {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 12px;
  min-height: 0;
}
.kpi-band {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
  padding: 14px 4px;
}
.kpi {
  display: flex; flex-direction: column; gap: 1px;
  padding: 0 18px;
  border-right: 1px solid var(--line-soft);
}
.kpi:last-child { border-right: 0; }
.kpi b { font-size: 24px; font-weight: 600; color: var(--ink-900); line-height: 1.25; }
.kpi em { font-size: 10.5px; color: var(--ink-300); }
.trend-card, .pie-card {
  background: var(--surface-card);
  border-radius: var(--r-card);
  padding: 16px 18px;
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.s-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.s-head p { margin: 0; }
.s-head .t-cap { margin-top: 2px; }

/* 滚动码表 */
.dial { text-align: right; display: flex; flex-direction: column; align-items: flex-end; gap: 1px; }
.dial-cap { font-size: 11px; color: var(--ink-400); }
.dial-num {
  display: inline-flex;
  font-size: 30px;
  font-weight: 600;
  color: var(--ink-900);
  line-height: 1.1;
}
.dial-num i {
  display: inline-block;
  width: 0.62em;
  text-align: center;
  overflow: hidden;
  font-style: normal;
}
.dial-num i.sep { width: 0.28em; }
.dial-meta { font-size: 11px; color: var(--ink-400); }
.dial.live .dial-num { color: var(--ink-900); }
.dial.live .dial-meta { color: var(--ink-500); }

.chart-hit { flex: 1; min-height: 168px; margin: 6px -6px 0; }

.tick-row {
  display: flex;
  justify-content: space-between;
  list-style: none;
  margin: 0;
  padding: 6px 14px 0 34px;
  border-top: 1px solid var(--line-soft);
  display: none;
}
.tick-row li { font-size: 10.5px; color: var(--ink-300); }
.tick-row li.on { color: var(--accent); font-weight: 600; }

.pie-wrap { height: 190px; margin-top: 4px; }
.legend {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.legend li { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--ink-500); }
.legend li i { width: 8px; height: 8px; border-radius: 2px; flex: 0 0 8px; }
.legend li b { margin-left: auto; font-weight: 600; color: var(--ink-700); }
</style>
