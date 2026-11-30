import { onBeforeUnmount, onMounted, reactive, type Ref } from 'vue'

/**
 * 连续曲率圆角（squircle）
 * 原生 CSS border-radius 是四分之一圆弧，曲率在切点处突变。
 * 这里用超椭圆 |x/rx|^n + |y/ry|^n = 1（n ≈ 4.2）生成 clip-path，
 * 得到 iOS 风格连续曲率轮廓。
 */
export function superellipseClip(w: number, h: number, radius: number, n = 4.2): string {
  const r = Math.min(radius, w / 2 - 0.01, h / 2 - 0.01)
  if (r <= 0.5) return 'none'
  const steps = 14
  const arc = (cx: number, cy: number, sx: number, sy: number) => {
    const out: string[] = []
    for (let i = 0; i <= steps; i++) {
      const t = (i / steps) * (Math.PI / 2)
      const x = Math.pow(Math.cos(t), 2 / n)
      const y = Math.pow(Math.sin(t), 2 / n)
      out.push(`${(cx + sx * x * r).toFixed(2)}px ${(cy + sy * y * r).toFixed(2)}px`)
    }
    return out
  }
  const tr = arc(w - r, r, 1, -1)
  const br = arc(w - r, h - r, 1, 1)
  const bl = arc(r, h - r, -1, 1)
  const tl = arc(r, r, -1, -1)
  const points = [
    `${(w - r).toFixed(2)}px 0px`,
    ...tr.slice(1, -1),
    `${w.toFixed(2)}px ${r.toFixed(2)}px`,
    ...br.slice(1, -1),
    `${(w - r).toFixed(2)}px ${h.toFixed(2)}px`,
    ...bl.slice(1, -1),
    `0px ${(h - r).toFixed(2)}px`,
    ...tl.slice(1, -1),
  ]
  return `polygon(${points.join(', ')})`
}

/** 给任意元素挂上随尺寸自适应的连续曲率裁切 */
export function useSquircle(el: Ref<HTMLElement | null | undefined>, radius: () => number) {
  const state = reactive({ clip: 'none' })
  let ro: ResizeObserver | null = null

  function apply() {
    const node = el.value
    if (!node) return
    const { width, height } = node.getBoundingClientRect()
    if (!width || !height) return
    state.clip = superellipseClip(width, height, radius())
  }

  onMounted(() => {
    apply()
    if (el.value) {
      ro = new ResizeObserver(apply)
      ro.observe(el.value)
    }
  })
  onBeforeUnmount(() => ro?.disconnect())

  return { state, apply }
}
