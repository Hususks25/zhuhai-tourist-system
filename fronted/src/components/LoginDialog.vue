<script setup lang="ts">
/**
 * 四类角色登录弹窗
 * - 对接 POST /api/system/login（form-data），成功后 store 保存 token 与角色权限；
 * - 附改密入口：POST /api/system/change-password，复杂度规则由后端 /password-policy 提供；
 * - 与原有「虚空输入 admin123」演示入口并存，互不干扰。
 */
import { computed, onMounted, ref } from 'vue'
import { useApp } from '../stores/app'
import { api } from '../api/client'

const emit = defineEmits<{ (e: 'close'): void; (e: 'change-password'): void }>()
const store = useApp()

const username = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
const tab = ref<'login' | 'pwd'>('login')

// 改密表单
const oldPwd = ref('')
const newPwd = ref('')
const confirmPwd = ref('')
const policyHint = ref('')
const pwdOk = ref('')

onMounted(async () => {
  try {
    const res = await api.get<{ code: number; data: { hint: string } }>('/system/password-policy')
    if (res?.code === 200) policyHint.value = res.data?.hint || ''
  } catch { /* 后端未实现时隐藏提示，不影响登录 */ }
})

const demoAccounts = computed(() => [
  ['admin01', '系统管理员', 'admin'],
  ['staff01', '景区工作人员', 'staff'],
  ['merchant01', '文旅商户', 'merchant'],
  ['visitor01', '游客', 'visitor'],
])

async function submitLogin() {
  error.value = ''
  if (!username.value.trim() || !password.value) { error.value = '请输入账号和密码'; return }
  busy.value = true
  try {
    await store.login(username.value.trim(), password.value)
    emit('close')
  } catch (e) {
    error.value = e instanceof Error ? e.message : '登录失败'
  } finally {
    busy.value = false
  }
}

async function submitPwd() {
  error.value = ''
  pwdOk.value = ''
  if (newPwd.value !== confirmPwd.value) { error.value = '两次输入的新密码不一致'; return }
  busy.value = true
  try {
    await store.changePassword(oldPwd.value, newPwd.value)
    pwdOk.value = '密码修改成功，请使用新密码重新登录'
    oldPwd.value = newPwd.value = confirmPwd.value = ''
    store.logout()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '修改密码失败'
  } finally {
    busy.value = false
  }
}

function useDemo(u: string) { username.value = u; password.value = '123456' }
</script>

<template>
  <div class="login-mask" @click.self="emit('close')">
    <section class="login-dialog" role="dialog" aria-label="账号登录">
      <header>
        <b>系统登录</b>
        <button type="button" class="close" @click="emit('close')" aria-label="关闭">×</button>
      </header>

      <div class="tabs">
        <button type="button" :class="{ on: tab === 'login' }" @click="tab = 'login'; error = ''">账号登录</button>
        <button type="button" :class="{ on: tab === 'pwd' }" @click="tab = 'pwd'; error = ''">修改密码</button>
      </div>

      <template v-if="tab === 'login'">
        <form @submit.prevent="submitLogin">
          <label>账号<input v-model="username" autocomplete="username" placeholder="如 admin01" /></label>
          <label>密码<input v-model="password" type="password" autocomplete="current-password" placeholder="请输入密码" /></label>
          <p v-if="error" class="err">{{ error }}</p>
          <button class="primary" type="submit" :disabled="busy">{{ busy ? '登录中…' : '登录' }}</button>
        </form>
        <div class="demo">
          <p class="demo-title">演示账号（密码统一 123456，点击填入）</p>
          <div class="demo-grid">
            <button v-for="[u, label, code] in demoAccounts" :key="u" type="button" @click="useDemo(u)">
              <b>{{ u }}</b><span>{{ label }}</span><i>{{ code }}</i>
            </button>
          </div>
        </div>
      </template>

      <template v-else>
        <form @submit.prevent="submitPwd">
          <label>原密码<input v-model="oldPwd" type="password" autocomplete="current-password" /></label>
          <label>新密码<input v-model="newPwd" type="password" autocomplete="new-password" /></label>
          <label>确认新密码<input v-model="confirmPwd" type="password" autocomplete="new-password" /></label>
          <p v-if="policyHint" class="hint">策略：{{ policyHint }}</p>
          <p v-if="error" class="err">{{ error }}</p>
          <p v-if="pwdOk" class="ok">{{ pwdOk }}</p>
          <button class="primary" type="submit" :disabled="busy">{{ busy ? '提交中…' : '确认修改' }}</button>
        </form>
      </template>
    </section>
  </div>
</template>

<style scoped>
.login-mask {
  position: fixed; inset: 0; z-index: 95;
  display: grid; place-items: center;
  background: rgba(38, 34, 30, 0.38);
}
.login-dialog {
  width: min(420px, calc(100vw - 40px));
  padding: 20px 22px 22px;
  border-radius: var(--r-card);
  background: var(--surface-card);
  box-shadow: var(--shadow-lift);
  border: 1px solid var(--hairline-light);
}
.login-dialog header { display: flex; align-items: center; justify-content: space-between; }
.login-dialog header b { font-size: 16px; color: var(--ink-900); font-weight: 600; }
.close {
  border: 0; background: var(--surface-sunken); color: var(--ink-500);
  width: 24px; height: 24px; border-radius: 999px; cursor: pointer; font-size: 15px; line-height: 1;
}
.tabs { display: flex; gap: 8px; margin: 16px 0 14px; }
.tabs button {
  flex: 1; padding: 7px 0; border: 1px solid var(--line-soft); border-radius: 999px;
  background: var(--surface-sunken); color: var(--ink-500); font-size: 12px; cursor: pointer;
}
.tabs button.on { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }
label { display: block; margin: 10px 0; font-size: 12px; color: var(--ink-500); }
label input {
  display: block; width: 100%; margin-top: 5px; padding: 9px 11px;
  border: 1px solid var(--line-strong); border-radius: var(--r-ctrl);
  background: var(--surface-card); color: var(--ink-900); font-size: 13px; outline: none;
}
label input:focus { border-color: var(--accent); }
.err { color: var(--state-danger); font-size: 12px; margin: 8px 0 0; }
.ok { color: var(--state-ok); font-size: 12px; margin: 8px 0 0; }
.hint { color: var(--ink-400); font-size: 11.5px; margin: 8px 0 0; }
.primary {
  width: 100%; margin-top: 14px; padding: 10px; border: 0; border-radius: var(--r-ctrl);
  background: var(--accent); color: var(--accent-ink); font-size: 13px; cursor: pointer;
}
.primary:disabled { opacity: .6; cursor: default; }
.demo { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--line-soft); }
.demo-title { font-size: 11.5px; color: var(--ink-400); margin: 0 0 8px; }
.demo-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
.demo-grid button {
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
  padding: 7px 9px; border: 1px solid var(--line-soft); border-radius: 10px;
  background: var(--surface-sunken); cursor: pointer; text-align: left;
}
.demo-grid button:hover { border-color: var(--accent); }
.demo-grid b { font-size: 12px; color: var(--ink-900); }
.demo-grid span { font-size: 11px; color: var(--ink-500); }
.demo-grid i { font-size: 10px; color: var(--accent); font-style: normal; margin-left: auto; }
</style>
