import { fileURLToPath, URL } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  return {
    plugins: [vue(), tailwindcss()],
    resolve: {
      alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
    },
    build: {
      // Two chunks pass Vite's 500 KB default, both lazy-loaded where needed:
      // three.js (~543 KB, 134 KB gzip — landing planet and sign-in robot) and
      // the code workspace (~572 KB, 198 KB gzip — CodeMirror with Python and
      // JavaScript grammars, loaded only on coding problems). Anything else
      // growing this large still warns.
      chunkSizeWarningLimit: 600,
    },
    server: {
      port: 5174,
      strictPort: true,
      // Forward API calls to Django so the browser sees one origin.
      proxy: {
        '/api': {
          target: env.VITE_DEV_API_TARGET || 'http://127.0.0.1:8000',
          changeOrigin: false,
        },
      },
    },
  }
})
