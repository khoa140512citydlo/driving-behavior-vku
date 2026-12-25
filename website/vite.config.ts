import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Data is published independently of the program, without duplicating the entire run.
  build: { copyPublicDir: false, chunkSizeWarningLimit: 900,
    rollupOptions: {output: {manualChunks(id) {
      if (/[\\/](echarts|zrender)[\\/]/.test(id)) return 'charts'
    }}}
  },
  server: {host: '127.0.0.1'}
})
