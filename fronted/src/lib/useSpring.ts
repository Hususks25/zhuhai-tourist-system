import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import { spring, ZETA_RELEASE, type SpringHandle } from './spring'

const STAGGER = 45 // ms，逐项微小时间差

/**
 * 弹层列表的「物理弹簧交错流」
 * - 每项独立弹簧：damping ζ≈0.86，带初始负速度，从下方弹入到 0
 * - 每项之间 45ms 时间差
 * - 不写任何 CSS keyframes / ease
 */
export function useSpringStagger(open: Ref<boolean>, count: () => number) {
  const items = ref<{ y: number; opacity: number }[]>([])
  let handles: SpringHandle[] = []
  let timers: number[] = []

  function kill() {
    handles.forEach((h) => h.stop())
    handles = []
    timers.forEach((t) => clearTimeout(t))
    timers = []
  }

  function play() {
    kill()
    const n = count()
    items.value = Array.from({ length: n }, () => ({ y: 26, opacity: 0 }))
    for (let i = 0; i < n; i++) {
      const t = window.setTimeout(() => {
        if (!open.value) return
        const item = items.value[i]
        if (!item) return
        item.opacity = 1
        // 从 y=26 弹到 0，初速朝上，配合 ζ<1 产生轻微过冲回弹
        handles.push(
          spring(26, 0, (v) => { item.y = v }, {
            stiffness: 210,
            zeta: ZETA_RELEASE,
            v0: -1.6,
            precision: 0.06,
          }),
        )
      }, i * STAGGER)
      timers.push(t)
    }
  }

  onMounted(() => { if (open.value) play() })
  onBeforeUnmount(kill)

  return { items, play, kill }
}

/**
 * 弹簧折叠/展开高度，用于弹层与抽屉（替代 CSS transition）
 */
export function useSpringOpen(open: Ref<boolean>, cfg = { stiffness: 190 }) {
  const scale = ref(0)
  let h: SpringHandle | null = null

  function run(to: number, v0 = 0) {
    h?.stop()
    h = spring(scale.value, to, (v) => { scale.value = v }, {
      stiffness: cfg.stiffness,
      zeta: ZETA_RELEASE,
      v0,
      precision: 0.0015,
    })
  }

  onMounted(() => run(open.value ? 1 : 0))
  onBeforeUnmount(() => h?.stop())

  return { scale, run }
}
