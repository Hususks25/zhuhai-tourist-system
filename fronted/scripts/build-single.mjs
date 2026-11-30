/**
 * 把 dist 的 js / css 全部内联进一个 HTML 文件
 * 产物：dist-single/珠海文旅大屏.html —— 双击即可在浏览器打开，无需 Node、无需服务器
 *
 * 用法：npm run build && node scripts/build-single.mjs
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const dist = path.join(root, 'dist')
const outDir = path.join(root, 'dist-single')

if (!fs.existsSync(path.join(dist, 'index.html'))) {
  console.error('[build-single] 找不到 dist/index.html。请先执行 `npm run build`，或直接用 `npm run build:single`（构建 + 打包一步完成）。')
  process.exit(1)
}

let html = fs.readFileSync(path.join(dist, 'index.html'), 'utf8')

// 1) 内联 CSS
html = html.replace(/<link[^>]+rel="stylesheet"[^>]*href="([^"]+)"[^>]*>/g, (_m, href) => {
  const file = path.join(dist, href.replace(/^\.?\//, ''))
  const css = fs.readFileSync(file, 'utf8')
  return `<style>\n${css}\n</style>`
})

// 2) 内联 JS（保留 type="module"，inline module 在 file:// 下不受 CORS 限制）
html = html.replace(/<script[^>]*src="([^"]+)"[^>]*><\/script>/g, (_m, src) => {
  const file = path.join(dist, src.replace(/^\.?\//, ''))
  const js = fs.readFileSync(file, 'utf8').replace(/<\/script/gi, '<\\/script')
  return `<script type="module">\n${js}\n</script>`
})

// 3) 去掉 crossorigin（file:// 下带它会触发校验）
html = html.replace(/\s*crossorigin(="[^"]*")?/g, '')

fs.mkdirSync(outDir, { recursive: true })
const target = path.join(outDir, '珠海文旅大屏.html')
fs.writeFileSync(target, html, 'utf8')

const kb = (fs.statSync(target).size / 1024).toFixed(0)
console.log(`✓ 已生成单文件：dist-single/珠海文旅大屏.html（${kb} KB）`)
console.log('  双击即可用浏览器打开，不需要 Node、不需要本地服务器。')
