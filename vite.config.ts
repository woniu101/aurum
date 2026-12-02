import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()], base: process.env.VITE_BASE_PATH || './',
  build: { outDir: mode === 'web' ? 'dist-web' : 'dist' },
  server: { port: 1420, strictPort: true, watch: { ignored: ['**/.qa/**', '**/releases/**', '**/.runtime-auth/**', '**/src-tauri/target/**', '**/dist/**', '**/dist-web/**'] } }
}))
