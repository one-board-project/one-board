import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue(), tailwindcss(), vueDevTools()],
  server: {
    // Google's sign-in button needs the full address of a localhost page.
    headers: { 'Referrer-Policy': 'no-referrer-when-downgrade' },
    proxy: {
      // Keep the browser's Host header so Django's CSRF origin check passes.
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false },
    },
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
