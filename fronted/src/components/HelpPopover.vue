<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useApp } from '../stores/app'
import { spring, type SpringHandle } from '../lib/spring'

const store = useApp()
const tab = ref<'faq' | 'feedback'>('faq')
const emit = defineEmits<{ (e: 'close'): void }>()

/* ─────────────────────────────────────────────
   隐藏入口（虚空输入）
   1. 点右上角「?」打开本弹窗
   2. 点击弹窗任意位置 → 周边背景变暗，进入监听状态
   3. 直接敲键盘输入 admin123（英文字符），命中即进入管理员页面
   页面上没有任何输入框、没有提示文字，看不到入口。
   ───────────────────────────────────────────── */
const armed = ref(false)
const dimT = ref(0)
let dimSpring: SpringHandle | null = null
let buffer = ''

/** 只要点到弹窗内部就算激活，不要求点到某个特定元素 */
function arm() {
  armed.value = true
}

const maskStyle = computed(() => ({
  background: `rgba(38, 34, 30, ${(0.02 + dimT.value * 0.3).toFixed(3)})`,
}))

const helpShadow = computed(() => {
  const t = dimT.value
  return `0 ${(16 + t * 6).toFixed(1)}px ${(48 + t * 22).toFixed(0)}px rgba(45,40,35,${(0.12 + t * 0.16).toFixed(3)}), 0 2px 8px rgba(45,40,35,${(0.04 + t * 0.05).toFixed(3)}), inset 0 0 0 1px rgba(255,255,255,0.92)`
})

watch(armed, (on) => {
  dimSpring?.stop()
  dimSpring = spring(dimT.value, on ? 1 : 0, (v) => { dimT.value = v }, {
    stiffness: 200,
    zeta: 1,          // 阻尼比 1：变暗是一次干脆的过渡，不回弹
    precision: 0.002,
  })
})

/** 只认英文字母与数字，中文/符号/输入法组合态一律忽略 */
const ALNUM = /^[a-zA-Z0-9]$/

function onKeydown(e: KeyboardEvent) {
  if (!armed.value) return
  if (e.ctrlKey || e.metaKey || e.altKey) return
  if (e.isComposing) return
  if (e.key.length !== 1 || !ALNUM.test(e.key)) return

  // 不动页面其他输入区域（例如「问题反馈」里的文本框）
  const t = e.target as HTMLElement | null
  const tag = t?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || t?.isContentEditable) return

  buffer = (buffer + e.key.toLowerCase()).slice(-32)

  // 口令为空时 endsWith('') 恒为 true，会把「随便按一个键」当成输对了，
  // 直接进管理员模式。这里先挡掉空口令。
  const code = (store.adminCode || '').toLowerCase()
  if (!code) return
  if (buffer.endsWith(code)) {
    buffer = ''
    store.enterAdmin()
    emit('close')
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  dimSpring?.stop()
})

/* ── 常见问题 / 问题反馈 ── */
const faqs = [
  { q: '预约成功后会收到通知吗？', a: '会。预约成功后系统通过短信与小程序推送提醒，并在出行前 2 小时再次提醒。' },
  { q: '景区临时关闭，已预约的时段怎么办？', a: '因不可抗力关闭的景区，全部时段会同步标记为「未开放」，已预约订单自动全额退订。' },
  { q: '评价和投诉有什么区别？', a: '评价面向公开评论区，游客之间可见；投诉生成工单并在「待受理 → 处理中 → 待回访 → 已办结」间流转。' },
  { q: '提交的投诉多久会有回复？', a: '高等级工单 2 小时内响应，其余 24 小时内响应，办结后会有回访记录。' },
]

const feedback = ref('')
const sent = ref(false)
function send() {
  if (!feedback.value.trim()) return
  sent.value = true
  feedback.value = ''
  window.setTimeout(() => { sent.value = false }, 2400)
}
</script>

<template>
  <div class="mask" :style="maskStyle" @click.self="emit('close')">
    <section class="help" role="dialog" aria-modal="true" :class="{ armed }" :style="{ boxShadow: helpShadow }" @click="arm">
      <header class="help-head">
        <div>
          <p class="t-lg">帮助与反馈</p>
          <p class="t-cap">珠海文旅服务与游客评价数据系统</p>
        </div>
        <button class="close" aria-label="关闭" @click="emit('close')">
          <svg width="14" height="14" viewBox="0 0 14 14"><path d="M2 2l10 10M12 2L2 12" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" /></svg>
        </button>
      </header>

      <nav class="tabs">
        <button :class="{ on: tab === 'faq' }" @click="tab = 'faq'">常见问题</button>
        <button :class="{ on: tab === 'feedback' }" @click="tab = 'feedback'">问题反馈</button>
      </nav>

      <div v-if="tab === 'faq'" class="pane">
        <dl class="faq">
          <div v-for="f in faqs" :key="f.q" class="faq-item">
            <dt class="t-sm">{{ f.q }}</dt>
            <dd class="t-body">{{ f.a }}</dd>
          </div>
        </dl>
      </div>

      <div v-else class="pane">
        <p class="t-body">描述你遇到的问题或建议，提交后由文旅局服务台跟进。</p>
        <textarea v-model="feedback" class="ta" rows="4" placeholder="例如：情侣路 16:00 时段显示余位紧张，但现场通道空置…" />
        <div class="fb-foot">
          <span class="t-cap">{{ sent ? '已提交，我们会在 24 小时内反馈' : '演示环境不会真实提交' }}</span>
          <button class="primary sm" :disabled="!feedback.trim()" @click="send">提交反馈</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.mask {
  position: fixed;
  inset: 0;
  z-index: 130;
  display: flex;
  align-items: flex-start;
  justify-content: flex-end;
  padding: 66px 22px 0 0;
  will-change: background-color;
}
.help {
  width: 432px;
  max-height: calc(100vh - 100px);
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(24px) saturate(1.4);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-lift), inset 0 0 0 1px var(--hairline-light);
  overflow: hidden;
  cursor: default;
}
.help-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; padding: 18px 20px 12px; }
.help-head p { margin: 0; }
.help-head .t-cap { margin-top: 3px; }
.close {
  width: 26px; height: 26px; flex: 0 0 26px;
  display: grid; place-items: center;
  border: 0; border-radius: 8px;
  background: var(--surface-sunken); color: var(--ink-500); cursor: pointer;
}
.close:hover { background: var(--line-soft); color: var(--ink-900); }

.tabs { display: flex; gap: 4px; padding: 0 20px; }
.tabs button {
  border: 0; background: transparent; cursor: pointer;
  font-size: 12.5px; color: var(--ink-400);
  padding: 7px 10px; border-radius: 8px;
}
.tabs button.on { color: var(--ink-900); font-weight: 600; background: var(--surface-sunken); }

.pane { padding: 10px 20px 18px; overflow-y: auto; }

.faq { margin: 0; }
.faq-item { padding: 11px 0; border-bottom: 1px solid var(--line-soft); }
.faq-item:last-child { border-bottom: 0; }
.faq-item dt { margin: 0 0 3px; color: var(--ink-900); }
.faq-item dd { margin: 0; }

.ta {
  width: 100%;
  margin-top: 10px;
  border: 1px solid var(--line-strong);
  border-radius: 10px;
  padding: 10px 12px;
  font-family: inherit; font-size: 12.5px; color: var(--ink-900);
  resize: vertical; outline: none; background: #fff;
}
.ta:focus { border-color: #cfc9c0; }
.fb-foot { display: flex; align-items: center; justify-content: space-between; margin-top: 10px; }
.primary.sm { height: 32px; padding: 0 16px; font-size: 12.5px; }
.primary.sm:disabled { background: #d8d3cb; cursor: not-allowed; }
</style>
