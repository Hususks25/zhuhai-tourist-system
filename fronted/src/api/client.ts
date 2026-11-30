/**
 * 后端接口封装
 *
 * 约定：
 * - BASE 取 `VITE_API_BASE`（末尾斜杠自动去掉）；留空则前端走 src/stores/app.ts 的本地演示数据，
 *   **不发起任何网络请求**，双击单文件也能跑。
 * - 所有接口统一返回 JSON；非 2xx 抛 ApiError，由 store 决定是回退本地数据还是提示。
 * - 浏览器不能直连 MySQL / SQL Server / Oracle，必须由后端提供 HTTP 层，详见 docs/接入数据库说明.md。
 */

const RAW = String(import.meta.env.VITE_API_BASE ?? '').trim()
/** 末尾不留斜杠，避免出现 `//spots` 这种地址 */
const BASE = RAW.replace(/\/+$/, '')

/** 是否启用了远端接口 */
export const apiEnabled = BASE.length > 0

/**
 * 是否携带 Cookie。默认不携带（'same-origin'）：
 * 跨域时 `credentials: 'include'` 要求后端把 Access-Control-Allow-Origin 回写成具体域名且
 * 不能是 `*`，很多既有后端只配了 `*`，带上 include 会直接 Failed to fetch。
 * 只有后端用 Cookie/Session 鉴权时才在 .env.local 里设 VITE_API_CREDENTIALS=include 打开。
 */
const CRED: RequestCredentials =
  String(import.meta.env.VITE_API_CREDENTIALS ?? '').toLowerCase() === 'include' ? 'include' : 'same-origin'

/** 实际生效的接口根地址，便于在控制台 / 页面上排查 */
export const apiBase = BASE

/* ── JWT 登录态：存 localStorage，刷新后仍在 ── */
const TOKEN_KEY = 'zhuhai_token'
export function getToken(): string {
  try { return localStorage.getItem(TOKEN_KEY) || '' } catch { return '' }
}
export function setToken(token: string): void {
  try { token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY) } catch { /* 隐私模式忽略 */ }
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public path: string,
  ) {
    super(message)
    this.name = 'ApiError'
    // 让 instanceof 在编译到 ES5 时依然可靠
    Object.setPrototypeOf(this, ApiError.prototype)
  }
}

/** 统一带超时的请求：网络错误、超时、非 JSON 都归一成 ApiError */
async function request<T>(path: string, init: RequestInit = {}, timeout = 8000): Promise<T> {
  const url = `${BASE}${path.startsWith('/') ? path : `/${path}`}`
  const ctrl = new AbortController()
  let timer: ReturnType<typeof setTimeout> | undefined
  const timeouted = new Promise<never>((_, reject) => {
    timer = setTimeout(() => {
      ctrl.abort()
      reject(new ApiError(`请求超时（${timeout}ms）`, 0, path))
    }, timeout)
  })

  const run = (async () => {
    let res: Response
    try {
      res = await fetch(url, {
        ...init,
        credentials: CRED,
        signal: ctrl.signal,
        headers: {
          Accept: 'application/json',
          ...(init.body ? { 'Content-Type': 'application/json' } : {}),
          // 有 token 就带上；后端 AUTH_ENFORCE 关闭时会忽略，不影响既有接口
          ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}),
          ...(init.headers ?? {}),
        },
      })
    } catch (e) {
      if (e instanceof ApiError) throw e
      throw new ApiError(`无法连接后端（${url}）`, 0, path)
    }

    if (!res.ok) {
      // 尽量把后端的错误信息带出来，方便定位是 404 路径写错还是 500
      let detail = ''
      try {
        detail = (await res.text()).slice(0, 200)
      } catch {
        detail = ''
      }
      throw new ApiError(`接口 ${path} 返回 ${res.status}${detail ? `：${detail}` : ''}`, res.status, path)
    }

    const text = await res.text()
    if (!text) return null as T
    try {
      return JSON.parse(text) as T
    } catch {
      throw new ApiError(`接口 ${path} 返回的不是合法 JSON`, res.status, path)
    }
  })()

  try {
    return await Promise.race([run, timeouted])
  } finally {
    if (timer) clearTimeout(timer)
  }
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body: unknown) => request<T>(path, { method: 'POST', body: JSON.stringify(body) }),
  put: <T>(path: string, body: unknown) => request<T>(path, { method: 'PUT', body: JSON.stringify(body) }),
  patch: <T>(path: string, body: unknown) => request<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
  del: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
  /**
   * form-data 提交：后端 /api/system/login、change-password 用 Form(...) 接收，
   * 不能发 JSON。这里显式去掉 Content-Type，让浏览器自动带 multipart 边界。
   */
  postForm: <T>(path: string, fields: Record<string, string>) => {
    const body = new URLSearchParams()
    Object.entries(fields).forEach(([k, v]) => body.append(k, v))
    return request<T>(path, {
      method: 'POST',
      body,
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
  },
}
