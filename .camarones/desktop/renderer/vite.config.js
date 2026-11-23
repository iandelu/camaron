import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { UI, camaronTheme, uiResolve } from '../../ui/vite.js'

// The shrimp inlines the portal's favicon (`?raw`), which lives outside this root: the dev server may serve its folder.
const FAVICON = fileURLToPath(new URL('../../portal/app/public', import.meta.url))

// The desktop app's UI: served by each project's own server at /desktop/ (same origin as its API, the app token as
// the key) and loaded from disk for the hub. The build is committed so users never need Node for it; relative base
// for both. Output goes to renderer-build/, not dist/: the kit installer skips dist folders. React gets a chunk of its
// own: it is a third of the app and only changes with its pinned version.
const REACT = { name: 'react', test: /[\\/]node_modules[\\/](react|react-dom|scheduler)[\\/]/ }

export default defineConfig({
  base: './',
  plugins: [react(), tailwindcss(), camaronTheme()],
  resolve: uiResolve,
  build: { outDir: '../renderer-build', emptyOutDir: true, sourcemap: false,
    rolldownOptions: { output: { codeSplitting: { groups: [REACT] } } } },
  server: { fs: { allow: ['.', UI, FAVICON] } },
  test: { environment: 'node', include: ['src/**/*.test.{js,jsx}'] },
})
