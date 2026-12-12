import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    port: 5173,
    // Mode biasa: semua panggilan /api diteruskan ke backend FastAPI lokal.
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
    },
    // Mode contoh (npm run dev:mock) membaca CSV langsung dari ../data/final.
    fs: { allow: ['.', '../data/final'] },
  },
})
