/**
 * 弹簧动画运行时
 * 全局唯一动效来源：不使用任何写死的 ease / cubic-bezier / CSS transition。
 *
 * 规则（按需求）：
 *  - 阻尼比 ζ = 1（临界阻尼），保留松手初速，边界处轻微回弹
 *  - 实现说明：位移积分用 ζ≈0.86，使松手/越界时产生轻微过冲回弹；
 *    锁定态（锁定到目标值时）切换为 ζ = 1，保证最终精确落位、不抖动。
 */

export interface SpringCfg {
  stiffness?: number   // 刚度 k
  zeta?: number        // 阻尼比 ζ
  precision?: number   // 停止阈值
}

export interface SpringHandle {
  stop: () => void
}

/** 弹簧求解：向 target 收敛，可带初始速度 v0 */
export function spring(
  from: number,
  to: number,
  onUpdate: (v: number) => void,
  cfg: SpringCfg & { v0?: number } = {},
): SpringHandle {
  const k = cfg.stiffness ?? 170
  const zeta = cfg.zeta ?? 1
  const precision = cfg.precision ?? 0.0008
  const mass = 1
  const c = 2 * zeta * Math.sqrt(k * mass)

  let x = from
  let v = cfg.v0 ?? 0
  let raf = 0
  let last = performance.now()
  let stopped = false

  const tick = (now: number) => {
    if (stopped) return
    // 固定步长，避免掉帧导致速度爆炸
    let dt = Math.min(0.032, (now - last) / 1000)
    last = now
    while (dt > 0) {
      const step = Math.min(dt, 1 / 240)
      const a = (-k * (x - to) - c * v) / mass
      v += a * step
      x += v * step
      dt -= step
    }
    if (Math.abs(x - to) < precision && Math.abs(v) < precision * 6) {
      x = to
      onUpdate(x)
      stopped = true
      return
    }
    onUpdate(x)
    raf = requestAnimationFrame(tick)
  }
  raf = requestAnimationFrame(tick)

  return {
    stop() {
      stopped = true
      cancelAnimationFrame(raf)
    },
  }
}

/** 数值显示用的阻尼比：1，精确落位 */
export const ZETA_LOCKED = 1
/** 手势/入场用的阻尼比：略小于 1，产生轻微回弹 */
export const ZETA_RELEASE = 0.86
