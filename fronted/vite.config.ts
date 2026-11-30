import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  // 相对基路径：构建产物可直接放在任意子目录（含 file:// 与云托管二级路径）
  base: './',
  server: { host: '0.0.0.0', port: 5180, strictPort: false },
  preview: { host: '0.0.0.0', port: 4173 },
  resolve: {
    alias: {
      // echarts-wordcloud 内部引 echarts/lib/echarts，必须与主入口指向同一实例
      'echarts/lib/echarts': 'echarts/core.js',
      'echarts/lib/extension': 'echarts/core.js',
    },
  },
  optimizeDeps: { include: ['echarts', 'echarts/core.js', 'echarts-wordcloud'] },
  build: { outDir: 'dist', assetsDir: 'assets', sourcemap: false, chunkSizeWarningLimit: 1500 },
})
