import { appendFileSync, readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';

// `npm run build` writes the page into the Python package, where `codebooks view` serves it.
// `npm run dev` serves it with live reload; run `codebooks view FOLDER` alongside for /api.
export default defineConfig({
  plugins: [
    tailwindcss(), svelte(),
    {
      // Vite collects JavaScript licenses. CSS imports also ship with the page.
      name: 'css-licenses',
      writeBundle({ dir }) {
        for (const name of ['tailwindcss', '@skeletonlabs/skeleton']) {
          const license = readFileSync(`node_modules/${name}/LICENSE`, 'utf8').trim();
          appendFileSync(`${dir}/THIRD-PARTY.md`, `\n## ${name}\n\n${license}\n`);
        }
      },
    },
  ],
  build: {
    license: { fileName: 'THIRD-PARTY.md' },
    outDir: '../src/codebooks/viewer/app',
    emptyOutDir: true,
  },
  server: { proxy: { '/api': 'http://127.0.0.1:8765' } },
});
