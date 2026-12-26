import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';

// `npm run build` writes the page into the Python package, where `codebooks view` serves it.
// `npm run dev` serves it with live reload; run `codebooks view FOLDER` alongside for /api.
export default defineConfig({
  plugins: [tailwindcss(), svelte()],
  build: { outDir: '../src/codebooks/viewer/app', emptyOutDir: true },
  server: { proxy: { '/api': 'http://127.0.0.1:8765' } },
});
