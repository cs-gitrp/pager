import { defineConfig } from 'vite'
import fs from 'fs'
const worlds = ['fit', 'water', 'balance'].filter(w => fs.existsSync(`${w}/index.html`))
export default defineConfig({
  server: { port: 5199, strictPort: true, host: '127.0.0.1', watch: { ignored: ['**/*.jpg', '**/shots/**'] } },
  cacheDir: 'E:/chandan/.cache/vite-pager',
  build: { rollupOptions: { input: Object.fromEntries([['index', 'index.html'], ...worlds.map(w => [w, `${w}/index.html`])]) } },
})
