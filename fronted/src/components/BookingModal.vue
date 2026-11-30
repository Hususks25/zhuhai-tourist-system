<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useSpringStagger } from '../lib/useSpring'
import { useApp, type Slot } from '../stores/app'
import { apiEnabled } from '../api/client'
import { spring, ZETA_RELEASE, type SpringHandle } from '../lib/spring'

const props = defineProps<{ spotId: string }>()
const emit = defineEmits<{ (e: 'close'): void }>()
const store = useApp()

const spot = computed(() => store.spots.find((s) => s.id === props.spotId))
const rows = computed<Slot[]>(() => {
  const s = spot.value
  if (!s) return []
  if (s.closed) return (store.slots[s.id] ?? []).map((r) => ({ ...r, status: '未开放' as Slot['status'] }))
  return store.slots[s.id] ?? []
})

/**
 * 时段拉取状态。
 * 接了后端时，弹层打开的那一刻 slots 里还没有这个景点的数据（首屏不预拉全部时段），
 * 直接渲染会先闪一下「暂未开放预约时段」。这里区分「加载中」和「确实没有档期」。
 */
const loading = ref(apiEnabled)

/* ── 物理弹簧交错流：每项 45ms 时间差，从下方弹入 ── */
const { items, play } = useSpringStagger(computed(() => true), () => rows.value.length)

/**
 * 关键：档期是异步到的，items 在挂载时长度是 0。
 * 不监听长度变化的话，列表数据到了也没有任何一项被「放出来」，
 * 页面表现为「弹层里空空的」——这正是之前「新增资源打开预约时段一片空白」的第二个原因。
 */
watch(
  () => rows.value.length,
  (n) => { if (n > 0) play() },
)

/** 弹层本体：同样走弹簧（无 CSS 过渡），从 0.94 缩放弹入 1 */
const shell = ref<HTMLElement | null>(null)
let shellSpring: SpringHandle | null = null
onMounted(async () => {
  const el = shell.value
  if (el) {
    shellSpring = spring(0, 1, (v) => {
      el.style.transform = `scale(${(0.94 + v * 0.06).toFixed(4)})`
    }, { stiffness: 210, zeta: ZETA_RELEASE, v0: 2.2, precision: 0.0012 })
  }
  // 由弹层自己负责拉取，避免父组件和弹层各拉一次
  await store.loadSlots(props.spotId)
  loading.value = false
})
onBeforeUnmount(() => shellSpring?.stop())

function tone(status: Slot['status']) {
  if (status === '可预约') return 'ok'
  if (status === '余位紧张') return 'warn'
  if (status === '已满') return 'danger'
  return 'mute'
}
</script>

<template>
  <div class="mask" @click.self="emit('close')">
    <section ref="shell" class="sheet" role="dialog" aria-modal="true">
      <header class="sheet-head">
        <div>
          <p class="t-lg">{{ spot?.name }} · 预约时段</p>
          <p class="t-cap">{{ spot?.district }} / {{ spot?.category }} · 仅展示时间段与预约状态</p>
          <p class="t-cap addr">{{ spot?.address }}</p>
          <p class="t-cap coord num" v-if="spot">WGS-84 {{ spot.coord[0].toFixed(4) }}, {{ spot.coord[1].toFixed(4) }}</p>
        </div>
        <button class="close" aria-label="关闭" @click="emit('close')">
          <svg width="14" height="14" viewBox="0 0 14 14"><path d="M2 2l10 10M12 2L2 12" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" /></svg>
        </button>
      </header>

      <ul v-if="rows.length" class="slot-list">
        <li
          v-for="(row, i) in rows"
          :key="row.time"
          class="slot"
          :style="{
            opacity: items[i]?.opacity ?? 0,
            transform: `translate3d(0, ${items[i]?.y ?? 26}px, 0)`,
          }"
        >
          <span class="slot-time num">{{ row.time }}</span>
          <span class="slot-status" :class="tone(row.status)">{{ row.status }}</span>
        </li>
      </ul>
      <p v-else-if="loading" class="empty t-body">正在加载可预约时段…</p>
      <p v-else class="empty t-body">该资源暂未开放预约时段。</p>

      <footer class="sheet-foot">
        <span class="t-cap">时段状态由景区实时同步，关闭景区的全部时段显示为「未开放」</span>
      </footer>
    </section>
  </div>
</template>

<style scoped>
.mask {
  position: fixed;
  inset: 0;
  z-index: 120;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(38, 34, 30, 0.22);
  backdrop-filter: blur(3px);
}
.sheet {
  width: 420px;
  max-height: 78vh;
  display: flex;
  flex-direction: column;
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-lift), inset 0 0 0 1px var(--hairline-light);
  overflow: hidden;
  will-change: transform;
}
.sheet-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 18px 20px 12px;
}
.sheet-head p { margin: 0; }
.sheet-head .t-cap { margin-top: 3px; }
.sheet-head .addr { color: var(--ink-500); }
.sheet-head .coord { color: var(--ink-300); font-size: 10.5px; }
.close {
  width: 26px; height: 26px;
  flex: 0 0 26px;
  display: grid; place-items: center;
  border: 0;
  border-radius: 8px;
  background: var(--surface-sunken);
  color: var(--ink-500);
  cursor: pointer;
}
.close:hover { background: var(--line-soft); color: var(--ink-900); }

.slot-list {
  list-style: none;
  margin: 0;
  padding: 0 12px 4px;
  overflow-y: auto;
  flex: 1;
}
.slot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 12px;
  margin-bottom: 6px;
  background: var(--surface-sunken);
  border-radius: 12px;
  border: 1px solid transparent;
  will-change: transform, opacity;
}
.slot-time { font-size: 13px; color: var(--ink-900); font-weight: 500; }
.slot-status {
  font-size: 11.5px;
  padding: 3px 9px;
  border-radius: 999px;
  white-space: nowrap;
}
.slot-status.ok { color: var(--state-ok); background: var(--state-ok-soft); }
.slot-status.warn { color: var(--state-warn); background: var(--state-warn-soft); }
.slot-status.danger { color: var(--state-danger); background: var(--state-danger-soft); }
.slot-status.mute { color: var(--ink-400); background: #f1efeb; }

.empty { padding: 20px; }
.sheet-foot { padding: 12px 20px 16px; border-top: 1px solid var(--line-soft); }
</style>
