<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApp, type TicketStage } from '../stores/app'

const store = useApp()
const stages: TicketStage[] = ['待受理', '处理中', '待回访', '已办结']
const focus = ref<string>('待受理')
const selected = ref<string | null>(null)

const columns = computed(() =>
  stages.map((s) => ({ stage: s, items: store.tickets.filter((t) => t.stage === s) })),
)

const active = computed(() => store.tickets.find((t) => t.id === selected.value) ?? null)

function nextStage(s: TicketStage): TicketStage | null {
  const i = stages.indexOf(s)
  return i < stages.length - 1 ? stages[i + 1] : null
}

function advance(id: string, s: TicketStage) {
  const next = nextStage(s)
  if (next) store.moveTicket(id, next)
}

function tone(level: '高' | '中' | '低') {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'mute'
}

function colTone(s: TicketStage) {
  return s === '待受理' ? 'danger' : s === '处理中' ? 'warn' : s === '待回访' ? 'info' : 'ok'
}
</script>

<template>
  <section class="ticket-card">
    <header class="t-head">
      <div>
        <p class="t-lg">投诉处理 · 工单流转</p>
        <p class="t-cap">共 {{ store.tickets.length }} 件工单，{{ store.openTickets }} 件未办结；点击工单查看流转记录</p>
      </div>
      <div class="legend">
        <span v-for="s in stages" :key="s" class="lg" :class="colTone(s)"><i />{{ s }}</span>
      </div>
    </header>

    <div class="board">
      <div
        v-for="col in columns"
        :key="col.stage"
        class="col"
        :class="{ focus: focus === col.stage }"
        @click="focus = col.stage"
      >
        <div class="col-head">
          <span class="col-dot" :class="colTone(col.stage)" />
          <span class="col-name">{{ col.stage }}</span>
          <span class="col-count num">{{ col.items.length }}</span>
        </div>
        <div class="col-body">
          <article
            v-for="tk in col.items"
            :key="tk.id"
            class="tk"
            :class="{ sel: selected === tk.id }"
            @click.stop="selected = selected === tk.id ? null : tk.id"
          >
            <div class="tk-top">
              <span class="lvl" :class="tone(tk.level)">{{ tk.level }}</span>
              <span class="tk-id num">{{ tk.id }}</span>
            </div>
            <p class="tk-title">{{ tk.title }}</p>
            <div class="tk-meta">
              <span>{{ tk.spot }}</span>
              <span class="num">{{ tk.createdAt }}</span>
            </div>
            <button
              v-if="store.isAdmin && nextStage(tk.stage)"
              class="adv"
              type="button"
              @click.stop="advance(tk.id, tk.stage)"
            >
              流转至 {{ nextStage(tk.stage) }}
            </button>
          </article>
          <p v-if="!col.items.length" class="col-empty">暂无工单</p>
        </div>
      </div>
    </div>

    <div v-if="active" class="detail">
        <div class="detail-head">
          <p class="t-sm">{{ active.id }} · {{ active.title }}</p>
          <button class="x" type="button" @click="selected = null">收起</button>
        </div>
        <ol class="logs">
          <li v-for="(l, i) in active.logs" :key="i">
            <span class="log-dot" :class="{ last: i === active.logs.length - 1 }" />
            <span class="log-at num">{{ l.at }}</span>
            <span class="log-action">{{ l.action }}</span>
            <span class="log-by">{{ l.by }}</span>
          </li>
        </ol>
    </div>
  </section>
</template>

<style scoped>
.ticket-card {
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
  padding: 16px 18px 14px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.t-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; }
.t-head p { margin: 0; }
.t-head .t-cap { margin-top: 3px; }
.legend { display: flex; gap: 12px; flex-wrap: wrap; padding-top: 4px; }
.lg { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; color: var(--ink-400); }
.lg i { width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.lg.danger { color: var(--state-danger); }
.lg.warn { color: var(--state-warn); }
.lg.info { color: #6d7f8c; }
.lg.ok { color: var(--state-ok); }

.board {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}
.col {
  background: var(--surface-sunken);
  border-radius: 13px;
  padding: 9px 9px 10px;
  display: flex;
  flex-direction: column;
  min-height: 0;
  outline: 1px solid transparent;
  cursor: default;
}
.col.focus { outline-color: #e2ddd5; }
.col-head { display: flex; align-items: center; gap: 6px; padding: 1px 4px 8px; }
.col-dot { width: 6px; height: 6px; border-radius: 50%; }
.col-dot.danger { background: var(--state-danger); }
.col-dot.warn { background: var(--state-warn); }
.col-dot.info { background: #8b9aa4; }
.col-dot.ok { background: var(--state-ok); }
.col-name { font-size: 12px; font-weight: 600; color: var(--ink-700); }
.col-count { margin-left: auto; font-size: 11px; color: var(--ink-400); }

.col-body { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 7px; }
.tk {
  background: #fff;
  border-radius: 10px;
  padding: 9px 10px;
  box-shadow: 0 1px 2px rgba(45, 40, 35, 0.05), inset 0 0 0 1px #f0ece6;
  cursor: pointer;
}
.tk:hover { box-shadow: 0 4px 12px rgba(45, 40, 35, 0.08), inset 0 0 0 1px #e6e1d9; }
.tk.sel { box-shadow: 0 6px 18px rgba(45, 40, 35, 0.1), inset 0 0 0 1.5px #cbc4ba; }
.tk-top { display: flex; align-items: center; gap: 6px; }
.lvl {
  font-size: 10px; padding: 0 6px; border-radius: 4px; line-height: 16px;
}
.lvl.danger { color: var(--state-danger); background: var(--state-danger-soft); }
.lvl.warn { color: var(--state-warn); background: var(--state-warn-soft); }
.lvl.mute { color: var(--ink-400); background: #f1efeb; }
.tk-id { margin-left: auto; font-size: 10px; color: var(--ink-300); }
.tk-title { margin: 5px 0 6px; font-size: 12px; line-height: 1.5; color: var(--ink-900); }
.tk-meta { display: flex; justify-content: space-between; font-size: 10.5px; color: var(--ink-400); }
.adv {
  width: 100%; margin-top: 7px;
  border: 0; border-radius: 7px;
  background: #f3f1ed; color: var(--ink-700);
  font-size: 11px; line-height: 24px; cursor: pointer;
}
.adv:hover { background: #ebe8e2; }
.col-empty { margin: 8px 4px; font-size: 11px; color: var(--ink-300); }

.detail { margin-top: 10px; border-top: 1px solid var(--line-soft); padding-top: 10px; }
.detail-head { display: flex; align-items: center; justify-content: space-between; }
.detail-head p { margin: 0; }
.x { border: 0; background: transparent; font-size: 11.5px; color: var(--ink-400); cursor: pointer; }
.logs { list-style: none; margin: 8px 0 0; padding: 0 0 0 2px; display: flex; flex-direction: column; gap: 0; }
.logs li { display: grid; grid-template-columns: 12px 44px 1fr auto; align-items: center; gap: 8px; padding: 4px 0; }
.log-dot { width: 6px; height: 6px; border-radius: 50%; background: #d5cfc6; margin-left: 3px; }
.log-dot.last { background: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.log-at { font-size: 11px; color: var(--ink-400); }
.log-action { font-size: 12px; color: var(--ink-700); }
.log-by { font-size: 11px; color: var(--ink-400); }
</style>
