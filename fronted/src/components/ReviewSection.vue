<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApp } from '../stores/app'

const store = useApp()
const draft = ref('')
const submitted = ref(false)

const list = computed(() => store.visibleReviews)
const stars = (n: number) => '★★★★★'.slice(0, n) + '☆☆☆☆☆'.slice(0, 5 - n)

function submit() {
  if (!draft.value.trim()) return
  const content = draft.value.trim()
  // 已接后端时落库并刷新，未接后端时插到本地列表头部，两种情况下界面表现一致
  store.addReview({ spot: '情侣路', content, rating: 5 })
  submitted.value = true
  draft.value = ''
  window.setTimeout(() => { submitted.value = false }, 2600)
}
</script>

<template>
  <section class="review-card">
    <header class="r-head">
      <div>
        <p class="t-lg">游客评价</p>
        <p class="t-cap">
          {{ store.reviewsOpen ? `共 ${list.length} 条评价 · 按时间倒序` : '评论区已由管理员关闭，游客暂不可见' }}
        </p>
      </div>
      <span class="r-stat num">{{ store.reviewsOpen ? list.length : 0 }} 条</span>
    </header>

    <div v-if="store.reviewsOpen" class="thread">
      <article v-for="r in list" :key="r.id" class="rev">
        <div class="avatar" :class="`a${r.avatarTone % 6}`">{{ r.user.slice(0, 1) }}</div>
        <div class="rev-body">
          <div class="rev-top">
            <span class="rev-user t-sm">{{ r.user }}</span>
            <span class="rev-spot">{{ r.spot }}</span>
            <span class="rev-time t-cap">{{ r.time }}</span>
          </div>
          <p class="rev-stars" :class="{ low: r.rating <= 2 }">{{ stars(r.rating) }}</p>
          <p class="rev-text">{{ r.content }}</p>
          <div class="rev-acts">
            <button class="mini" type="button">赞同 <span class="num">{{ r.likes }}</span></button>
            <button class="mini" type="button">回复</button>
            <template v-if="store.isAdmin">
              <span class="admin-divider" />
              <button class="mini danger" type="button" @click="store.hideReview(r.id)">隐藏</button>
              <button class="mini danger" type="button" @click="store.deleteReview(r.id)">删除</button>
            </template>
          </div>
        </div>
      </article>
    </div>
    <div v-else class="closed">
      <p class="t-body">评论区当前处于关闭状态。管理员可在控制台重新开放，或筛选并删除不当评价。</p>
    </div>

    <footer v-if="store.reviewsOpen" class="composer">
      <div class="avatar small a0">我</div>
      <input
        v-model="draft"
        class="input"
        type="text"
        placeholder="写下你在珠海的体验…"
        @keyup.enter="submit"
      />
      <button class="send" type="button" :disabled="!draft.trim()" @click="submit">发布</button>
    </footer>
    <p v-if="submitted" class="t-cap ok-note">评价已发布{{ store.dataSource === 'api' ? '' : '（本地演示，未接后端）' }}</p>
  </section>
</template>

<style scoped>
.review-card {
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}
.r-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 16px 18px 10px;
}
.r-head p { margin: 0; }
.r-head .t-cap { margin-top: 3px; }
.r-stat { font-size: 12px; color: var(--ink-400); padding-top: 6px; }

.thread { flex: 1; min-height: 0; overflow-y: auto; padding: 2px 18px 6px; }
.rev { display: flex; gap: 11px; padding: 13px 0; border-top: 1px solid var(--line-soft); }
.rev:first-child { border-top: 0; }
.avatar {
  width: 32px; height: 32px; flex: 0 0 32px;
  border-radius: 10px;
  display: grid; place-items: center;
  font-size: 12.5px; font-weight: 600;
  color: #5d5850;
  background: #eeece7;
}
.avatar.a1 { background: #e9e7e1; }
.avatar.a2 { background: #ece9e3; }
.avatar.a3 { background: #e6e5e0; }
.avatar.a4 { background: #edeae4; }
.avatar.a5 { background: #e8e6df; }
.avatar.small { width: 28px; height: 28px; flex: 0 0 28px; font-size: 11.5px; }

.rev-body { flex: 1; min-width: 0; }
.rev-top { display: flex; align-items: baseline; gap: 8px; }
.rev-user { color: var(--ink-900); }
.rev-spot { font-size: 11.5px; color: var(--ink-500); background: var(--surface-sunken); padding: 1px 7px; border-radius: 999px; }
.rev-time { margin-left: auto; }
.rev-stars { margin: 4px 0 3px; font-size: 12px; letter-spacing: 2px; color: #b8a985; }
.rev-stars.low { color: var(--state-danger); }
.rev-text { margin: 0; font-size: 12.8px; line-height: 1.72; color: var(--ink-700); }
.rev-acts { display: flex; align-items: center; gap: 4px; margin-top: 6px; }
.mini {
  border: 0; background: transparent; cursor: pointer;
  font-size: 11.5px; color: var(--ink-400);
  padding: 3px 6px; border-radius: 7px;
}
.mini:hover { background: var(--surface-sunken); color: var(--ink-700); }
.mini.danger:hover { background: var(--state-danger-soft); color: var(--state-danger); }
.admin-divider { width: 1px; height: 11px; background: var(--line-strong); margin: 0 4px; }

.closed { flex: 1; display: grid; place-items: center; padding: 24px; text-align: center; }

.composer {
  display: flex; align-items: center; gap: 9px;
  padding: 12px 18px 14px;
  border-top: 1px solid var(--line-soft);
  background: #fdfcfb;
}
.input {
  flex: 1; min-width: 0;
  height: 34px;
  border: 1px solid var(--line-strong);
  border-radius: 10px;
  background: #fff;
  padding: 0 12px;
  font-family: inherit;
  font-size: 12.5px;
  color: var(--ink-900);
  outline: none;
}
.input::placeholder { color: var(--ink-300); }
.input:focus { border-color: #cfc9c0; box-shadow: 0 0 0 3px rgba(47, 107, 95, 0.07); }
.send {
  height: 34px; padding: 0 16px;
  border: 0; border-radius: 10px;
  background: #3a3733;
  color: #fff; font-size: 12.5px; cursor: pointer;
}
.send:disabled { background: #e3dfd8; cursor: not-allowed; box-shadow: none; }
.ok-note { padding: 0 18px 10px; color: var(--state-ok); }
</style>
