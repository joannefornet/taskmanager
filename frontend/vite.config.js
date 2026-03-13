import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    vue(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    // 開発サーバーの設定
    proxy: {
      // APIリクエストを転送
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        secure: false
      },
      // 【追加】アップロード画像のパスもバックエンドへ転送
      '/uploads': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        secure: false
      }
    }
  },
  build: {
    // ビルド成果物の出力先 (Apacheの設定と合わせる)
    outDir: 'dist',
    assetsDir: 'assets',
    // ソースマップが必要な場合は true に
    sourcemap: false
  }
})
