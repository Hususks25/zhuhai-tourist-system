<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useApp, type Spot } from '../stores/app'
import ResourceMap from './ResourceMap.vue'

const store = useApp()
const tab = ref<'spots' | 'calib' | 'notice' | 'tickets' | 'review' | 'db' | 'code'>('spots')

const tabs = [
  { k: 'spots', n: '景点增删', d: '新增 / 删除资源' },
  { k: 'calib', n: '坐标校准', d: '地图点选，修掉错位' },
  { k: 'notice', n: '关闭景区与公告', d: '不可抗力关闭、发布公告' },
  { k: 'tickets', n: '工单流转', d: '推进投诉工单状态' },
  { k: 'review', n: '评论区管理', d: '开关评论区、删不当评价' },
  { k: 'db', n: '数据库管理', d: '查看表结构、导出快照' },
  { k: 'code', n: '虚空输入权限', d: '修改管理员口令' },
] as const

/* 新增景点 */
const form = reactive({
  name: '',
  district: '香洲区' as '香洲区' | '斗门区' | '金湾区',
  category: '人文' as '海岛' | '乐园' | '人文' | '街区' | '口岸',
  lng: '113.55',
  lat: '22.26',
  address: '',
  intro: '',
})
const formError = ref('')

function submitSpot() {
  if (!form.name.trim()) { formError.value = '请填写景点名称'; return }
  const lng = Number(form.lng)
  const lat = Number(form.lat)
  if (!Number.isFinite(lng) || !Number.isFinite(lat) || lng < 112 || lng > 115 || lat < 21 || lat > 23) {
    formError.value = '经纬度需在珠海范围内（112–115E，21–23N）'
    return
  }
  formError.value = ''
  const created = {
    name: form.name.trim(),
    district: form.district,
    category: form.category,
    coord: [lng, lat] as [number, number],
    address: form.address.trim() || '待补录详细地址',
    coordSource: '管理员校准' as const,
    intro: form.intro.trim() || '暂无简介',
  }
  void createSpot(created)
}

/**
 * 新增资源后挂默认档期。
 *
 * 这里必须用 addSpot 返回的「真实 id」：早先的写法是 `store.spots[0]?.id`，
 * 但 addSpot 现在会先落库再 hydrate，sposts[0] 是列表第一条（id 最小的老资源），
 * 等于把新档期挂到了别的景点上，新增资源自己反而没有任何时段。
 */
async function createSpot(created: Omit<Spot, 'id' | 'rating' | 'visitors' | 'closed'>) {
  form.name = ''
  form.intro = ''
  const id = await store.addSpot(created)
  if (id) {
    store.slots[id] = [
      { time: '09:00 – 11:00', status: '可预约' },
      { time: '14:00 – 16:00', status: '余位紧张' },
      { time: '16:00 – 18:00', status: '可预约' },
    ]
  }
}

/* 坐标校准 */
const calibId = ref<string | null>(null)
const picked = ref<[number, number] | null>(null)
const calibMsg = ref('')
function onPickCoord(lng: number, lat: number) {
  picked.value = [lng, lat]
  calibMsg.value = ''
}
function applyCoord() {
  if (!calibId.value || !picked.value) return
  store.setSpotCoord(calibId.value, picked.value)
  calibMsg.value = `已更新为 ${picked.value[0]}, ${picked.value[1]}`
  picked.value = null
}
function pickRow(id: string) {
  calibId.value = id
  picked.value = null
  calibMsg.value = ''
}

/* 关闭景区 */
const closeReason = ref('受台风外围环流影响，临时关闭')
const closingId = ref<string | null>(null)

/* 公告 */
const notice = reactive({ title: '', body: '' })
const noticeOk = ref(false)
function publish() {
  if (!notice.title.trim() || !notice.body.trim()) return
  store.publishNotice({ title: notice.title.trim(), body: notice.body.trim() })
  notice.title = ''
  notice.body = ''
  noticeOk.value = true
  window.setTimeout(() => { noticeOk.value = false }, 2200)
}

/* 口令 */
const newCode = ref('')
const codeOk = ref(false)
const codeErr = ref('')
function saveCode() {
  const v = newCode.value.trim()
  if (!/^[a-zA-Z0-9]{4,12}$/.test(v)) {
    codeErr.value = '口令只能是 4–12 位英文字母或数字（隐藏入口只识别英文输入）'
    return
  }
  codeErr.value = ''
  store.setAdminCode(v)
  newCode.value = ''
  codeOk.value = true
  window.setTimeout(() => { codeOk.value = false }, 2200)
}

/* 数据库 */
const tables = computed(() => [
  { name: 't_spot', rows: store.spots.length, note: '景点资源主表' },
  { name: 't_spot_slot', rows: Object.values(store.slots).reduce((n, l) => n + l.length, 0), note: '预约时段表' },
  { name: 't_review', rows: store.reviews.length, note: '游客评价表' },
  { name: 't_ticket', rows: store.tickets.length, note: '投诉工单表' },
  { name: 't_ticket_log', rows: store.tickets.reduce((n, t) => n + t.logs.length, 0), note: '工单流转日志' },
  { name: 't_notice', rows: store.notices.length, note: '公告表' },
])
const dbMsg = ref('')
function snapshot() {
  dbMsg.value = `已生成快照 backup_${new Date().toISOString().slice(0, 10).replace(/-/g, '')}.sql（演示，未落盘）`
}
</script>

<template>
  <section class="admin">
    <header class="a-head">
      <div>
        <p class="t-lg">管理控制台</p>
        <p class="t-cap">当前身份：管理员 · 所有操作仅作用于本次前端会话</p>
      </div>
    </header>

    <div class="a-body">
      <nav class="a-tabs">
        <button
          v-for="t in tabs"
          :key="t.k"
          :class="{ on: tab === t.k }"
          type="button"
          @click="tab = t.k"
        >
          <span class="tn">{{ t.n }}</span>
          <span class="td">{{ t.d }}</span>
        </button>
      </nav>

      <div class="a-pane">
        <!-- 景点增删 -->
        <div v-if="tab === 'spots'" class="pane">
          <div class="pane-grid">
            <div class="form-card">
              <p class="t-sm">新增景点</p>
              <div class="field"><label>名称</label><input v-model="form.name" placeholder="如：淇澳岛红树林" /></div>
              <div class="field-row">
                <div class="field"><label>行政区</label>
                  <select v-model="form.district">
                    <option>香洲区</option><option>斗门区</option><option>金湾区</option>
                  </select>
                </div>
                <div class="field"><label>类型</label>
                  <select v-model="form.category">
                    <option>海岛</option><option>乐园</option><option>人文</option><option>街区</option><option>口岸</option>
                  </select>
                </div>
              </div>
              <div class="field-row">
                <div class="field"><label>经度</label><input v-model="form.lng" class="num" /></div>
                <div class="field"><label>纬度</label><input v-model="form.lat" class="num" /></div>
              </div>
              <div class="field"><label>详细地址</label><input v-model="form.address" placeholder="用于核对打点是否准确" /></div>
              <div class="field"><label>简介</label><input v-model="form.intro" placeholder="一句话描述" /></div>
              <p v-if="formError" class="err">{{ formError }}</p>
              <button class="mini-primary" type="button" @click="submitSpot">新增并在地图打点</button>
            </div>

            <div class="table-card">
              <div class="tc-head"><span class="t-sm">已收录资源</span><span class="t-cap num">{{ store.spots.length }} 条</span></div>
              <ul class="rows">
                <li v-for="s in store.spots" :key="s.id">
                  <span class="dot" :class="{ off: s.closed }" />
                  <span class="rname">{{ s.name }}</span>
                  <span class="rmeta">{{ s.district }} · {{ s.category }}</span>
                  <span v-if="s.closed" class="tag mute">已关闭</span>
                  <button class="link danger" type="button" @click="store.removeSpot(s.id)">删除</button>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <!-- 坐标校准 -->
        <div v-else-if="tab === 'calib'" class="pane calib">
          <div class="calib-left">
            <p class="t-sm">选择要校准的景点</p>
            <p class="t-cap">右侧地图已开启校准模式：点一下正确位置即取到经纬度，再点「应用坐标」</p>
            <ul class="rows calib-rows">
              <li v-for="s in store.spots" :key="s.id" :class="{ on: calibId === s.id }" @click="pickRow(s.id)">
                <span class="dot" :class="{ off: s.closed }" />
                <span class="rname">{{ s.name }}</span>
                <span class="num rmeta">{{ s.coord[0].toFixed(4) }}, {{ s.coord[1].toFixed(4) }}</span>
              </li>
            </ul>
            <div class="calib-out">
              <p class="t-cap">当前选中：<b>{{ store.spots.find((x) => x.id === calibId)?.name || '未选择' }}</b></p>
              <p class="t-cap">
                点选取值：
                <span class="num">{{ picked ? `${picked[0]}, ${picked[1]}` : '（在地图上点击）' }}</span>
              </p>
              <p class="t-cap ellip">
                地址：{{ store.spots.find((x) => x.id === calibId)?.address || '—' }}
              </p>
              <div class="inline">
                <button class="mini-primary" type="button" :disabled="!picked || !calibId" @click="applyCoord">应用坐标</button>
                <span v-if="calibMsg" class="ok">{{ calibMsg }}</span>
              </div>
            </div>
          </div>
          <div class="calib-map">
            <ResourceMap calibrate :focus-id="calibId" @pick-coord="onPickCoord" />
          </div>
        </div>

        <!-- 关闭景区 + 公告 -->
        <div v-else-if="tab === 'notice'" class="pane">
          <div class="form-card wide">
            <p class="t-sm">因不可抗力关闭 / 开放景区</p>
            <div class="field"><label>关闭原因</label><input v-model="closeReason" /></div>
            <ul class="rows short">
              <li v-for="s in store.spots" :key="s.id">
                <span class="dot" :class="{ off: s.closed }" />
                <span class="rname">{{ s.name }}</span>
                <span v-if="s.closed" class="rmeta ellip">{{ s.closedReason }}</span>
                <span v-else class="rmeta">开放中</span>
                <!-- 已关闭 → 一个按钮直接重新开放；开放中 → 两步确认，避免误关 -->
                <template v-if="s.closed">
                  <button class="link danger" type="button" @click="store.toggleSpotClosed(s.id)">重新开放</button>
                </template>
                <template v-else-if="closingId === s.id">
                  <button class="link danger" type="button" @click="store.toggleSpotClosed(s.id, closeReason); closingId = null">确认关闭</button>
                  <button class="link" type="button" @click="closingId = null">取消</button>
                </template>
                <button v-else class="link" type="button" @click="closingId = s.id">关闭景区</button>
              </li>
            </ul>
          </div>
          <div class="form-card wide">
            <p class="t-sm">发布公告</p>
            <div class="field"><label>标题</label><input v-model="notice.title" placeholder="如：东澳岛渡轮恢复通行" /></div>
            <div class="field"><label>正文</label><textarea v-model="notice.body" rows="3" /></div>
            <div class="inline">
              <button class="mini-primary" type="button" @click="publish">发布</button>
              <span v-if="noticeOk" class="ok">已发布，游客页横幅即时生效</span>
            </div>
            <ul class="notice-list">
              <li v-for="n in store.notices" :key="n.id">
                <span class="num">{{ n.date }}</span><b>{{ n.title }}</b>
              </li>
            </ul>
          </div>
        </div>

        <!-- 工单流转 -->
        <div v-else-if="tab === 'tickets'" class="pane">
          <p class="t-body">在下方列表中推进工单状态；游客端的投诉看板会同步更新。</p>
          <ul class="rows">
            <li v-for="t in store.tickets" :key="t.id">
              <span class="num tid">{{ t.id }}</span>
              <span class="rname">{{ t.title }}</span>
              <span class="tag" :class="t.stage === '已办结' ? 'ok' : 'warn'">{{ t.stage }}</span>
              <select :value="t.stage" class="mini-sel" @change="store.moveTicket(t.id, ($event.target as HTMLSelectElement).value as never)">
                <option>待受理</option><option>处理中</option><option>待回访</option><option>已办结</option>
              </select>
            </li>
          </ul>
        </div>

        <!-- 评论区 -->
        <div v-else-if="tab === 'review'" class="pane">
          <div class="switch-row">
            <div>
              <p class="t-sm">评论区状态</p>
              <p class="t-cap">关闭后游客端不再展示任何评价，输入框一并隐藏</p>
            </div>
            <button class="toggle" :class="{ on: store.reviewsOpen }" type="button" @click="store.setReviewsOpen(!store.reviewsOpen)">
              <i />
              <span>{{ store.reviewsOpen ? '开放中' : '已关闭' }}</span>
            </button>
          </div>
          <ul class="rows">
            <li v-for="r in store.reviews" :key="r.id">
              <span class="rname">{{ r.user }} · {{ r.spot }}</span>
              <span class="rmeta ellip">{{ r.content }}</span>
              <span v-if="r.hidden" class="tag mute">已隐藏</span>
              <button class="link" type="button" @click="store.hideReview(r.id)">隐藏</button>
              <button class="link danger" type="button" @click="store.deleteReview(r.id)">删除</button>
            </li>
          </ul>
        </div>

        <!-- 数据库 -->
        <div v-else-if="tab === 'db'" class="pane">
          <p class="t-body">演示环境的表结构与行数预览；真实环境由后端接口提供。</p>
          <ul class="rows mono">
            <li v-for="t in tables" :key="t.name">
              <span class="num rname">{{ t.name }}</span>
              <span class="rmeta">{{ t.note }}</span>
              <span class="num tag">{{ t.rows }} rows</span>
            </li>
          </ul>
          <div class="inline">
            <button class="mini-primary" type="button" @click="snapshot">生成备份快照</button>
            <span class="t-cap">{{ dbMsg || '上次备份：今天 02:00（自动）' }}</span>
          </div>
        </div>

        <!-- 虚空输入权限 -->
        <div v-else class="pane">
          <div class="form-card wide">
            <p class="t-sm">修改「虚空输入」口令</p>
            <p class="t-cap">当前口令：<span class="num">{{ store.adminCode }}</span>。修改后主页帮助弹层的隐藏输入立即使用新口令。</p>
            <div class="field"><label>新口令</label><input v-model="newCode" class="num" placeholder="至少 4 位" /></div>
            <p v-if="codeErr" class="err">{{ codeErr }}</p>
            <div class="inline">
              <button class="mini-primary" type="button" @click="saveCode">保存口令</button>
              <span v-if="codeOk" class="ok">已更新</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.admin {
  background: var(--surface-card);
  border-radius: var(--r-card);
  box-shadow: var(--shadow-card), inset 0 0 0 1px var(--hairline-light);
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}
.a-head { display: flex; align-items: flex-start; justify-content: space-between; padding: 16px 48px 10px 18px; }
.a-head p { margin: 0; }
.a-head .t-cap { margin-top: 3px; }
.ghost-btn {
  border: 1px solid var(--line-strong); background: #fff; color: var(--ink-500);
  font-size: 11.5px; padding: 5px 12px; border-radius: 9px; cursor: pointer;
}
.ghost-btn:hover { color: var(--ink-900); border-color: #d5cfc6; }

.a-body { flex: 1; min-height: 0; display: grid; grid-template-columns: 208px minmax(0, 1fr); }
.a-tabs {
  border-right: 1px solid var(--line-soft);
  padding: 4px 10px 12px;
  display: flex; flex-direction: column; gap: 2px;
  overflow-y: auto;
}
.a-tabs button {
  text-align: left; border: 0; background: transparent; cursor: pointer;
  padding: 7px 10px; border-radius: 9px;
  display: flex; flex-direction: column; gap: 1px;
}
.a-tabs button:hover { background: var(--surface-sunken); }
.a-tabs button.on { background: var(--surface-sunken); }
.a-tabs button.on .tn { color: var(--ink-900); }
.tn { font-size: 12.5px; color: var(--ink-700); }
.td { font-size: 10.5px; color: var(--ink-300); }

.a-pane { min-height: 0; overflow-y: auto; }
.pane { padding: 4px 18px 18px; }
.pane-grid { display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 14px; }

.calib { display: grid; grid-template-columns: 320px minmax(0, 1fr); gap: 14px; height: 100%; }
.calib-left { display: flex; flex-direction: column; min-height: 0; }
.calib-left p { margin: 0 0 6px; }
.calib-rows { flex: 1; min-height: 0; overflow-y: auto; border-top: 1px solid var(--line-soft); margin-top: 8px; }
.calib-rows li { cursor: pointer; border-radius: 8px; padding: 6px 6px; }
.calib-rows li:hover { background: var(--surface-sunken); }
.calib-rows li.on { background: var(--surface-sunken); box-shadow: inset 0 0 0 1px #e6e1d9; }
.calib-out { margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--line-soft); }
.calib-out p { margin: 0 0 4px; }
.calib-map { min-width: 0; min-height: 0; border-radius: 12px; background: var(--surface-sunken); padding: 4px; }

.form-card {
  background: var(--surface-sunken);
  border-radius: 12px;
  padding: 13px 14px;
}
.form-card.wide { margin-bottom: 12px; }
.form-card > p { margin: 0 0 9px; }
.field { margin-bottom: 8px; }
.field label { display: block; font-size: 11px; color: var(--ink-400); margin-bottom: 3px; }
.field input, .field select, .field textarea {
  width: 100%; height: 30px;
  border: 1px solid var(--line-strong); border-radius: 8px;
  background: #fff; padding: 0 9px;
  font-family: inherit; font-size: 12px; color: var(--ink-900);
  outline: none;
}
.field textarea { height: auto; padding: 7px 9px; resize: vertical; }
.field input:focus, .field select:focus, .field textarea:focus { border-color: #cfc9c0; }
.field-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.err { margin: 4px 0 8px; font-size: 11.5px; color: var(--state-danger); }
.ok { font-size: 11.5px; color: var(--state-ok); }
.inline { display: flex; align-items: center; gap: 10px; margin-top: 4px; }

/* 管理员面板内的操作为次要按钮：不用强调色，保持"强调色只给最核心按钮" */
.mini-primary {
  height: 30px; padding: 0 14px;
  border: 1px solid #dcd7cf;
  border-radius: 9px;
  background: #fff;
  color: var(--ink-700);
  font-size: 12px;
  cursor: pointer;
}
.mini-primary:hover { background: #f7f5f2; border-color: #d0cac0; }

.table-card { min-width: 0; }
.tc-head { display: flex; align-items: center; justify-content: space-between; padding-bottom: 6px; }

.rows { list-style: none; margin: 0; padding: 0; }
.rows li {
  display: flex; align-items: center; gap: 8px;
  padding: 7px 2px;
  border-bottom: 1px solid var(--line-soft);
  font-size: 12px;
}
.rows li:last-child { border-bottom: 0; }
.rows.short { max-height: 190px; overflow-y: auto; }
.dot { width: 6px; height: 6px; border-radius: 50%; background: var(--state-ok); flex: 0 0 6px; }
.dot.off { background: var(--ink-300); }
.rname { color: var(--ink-900); flex: 0 0 auto; }
.tid { color: var(--ink-300); font-size: 11px; }
.rmeta { color: var(--ink-400); font-size: 11.5px; }
.ellip { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }
.tag { font-size: 10.5px; padding: 1px 7px; border-radius: 999px; background: #f1efeb; color: var(--ink-400); margin-left: auto; }
.tag.warn { background: var(--state-warn-soft); color: var(--state-warn); }
.tag.ok { background: var(--state-ok-soft); color: var(--state-ok); }
.tag.mute { background: #f1efeb; color: var(--ink-400); }
.link { border: 0; background: transparent; color: var(--ink-500); font-size: 11.5px; cursor: pointer; padding: 2px 4px; border-radius: 6px; }
.link:hover { background: #f1efeb; color: var(--ink-900); }
.link.danger { color: var(--state-danger); }
.link.danger:hover { background: var(--state-danger-soft); }
.mini-sel { margin-left: auto; height: 24px; border-radius: 7px; border: 1px solid var(--line-strong); background: #fff; font-family: inherit; font-size: 11.5px; color: var(--ink-700); }

.notice-list { list-style: none; margin: 10px 0 0; padding: 8px 0 0; border-top: 1px solid var(--line-soft); }
.notice-list li { display: flex; gap: 8px; font-size: 11.5px; color: var(--ink-500); padding: 3px 0; }
.notice-list b { font-weight: 500; color: var(--ink-700); }

.switch-row {
  display: flex; align-items: center; justify-content: space-between;
  background: var(--surface-sunken); border-radius: 12px;
  padding: 11px 13px; margin-bottom: 10px;
}
.switch-row p { margin: 0; }
.toggle {
  display: inline-flex; align-items: center; gap: 7px;
  border: 0; background: #e7e3dd; color: var(--ink-500);
  border-radius: 999px; padding: 4px 11px 4px 5px; cursor: pointer; font-size: 11.5px;
}
.toggle i { width: 16px; height: 16px; border-radius: 50%; background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.1); }
.toggle.on { background: #dfe8e3; color: var(--state-ok); }
</style>
