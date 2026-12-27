# The page behind `codebooks view`

A Svelte 5 single-page app styled with [Skeleton](https://skeleton.dev) on Tailwind 4. The
Python server in `src/codebooks/viewer/server.py` serves the built page and the folder as
JSON under `/api/`.

```bash
cd viewer
npm ci
npm run check
npm run build        # writes ../src/codebooks/viewer/app/, which is committed
npm run dev          # live reload on :5173; run `codebooks view FOLDER` alongside for /api
```

The build writes third-party notices to `app/THIRD-PARTY.md`.
Rebuild and commit `app/` after every change here, so installs need no Node.

- `src/lib/state.svelte.js`: the folder, the codebook as lookup tables, colours and filters.
- `src/lib/passage.js`: cuts a text at mention boundaries.
- `src/views/`: one file per page. `src/components/`: the pieces they share.

The page knows only the concepts of the codebook format, never a particular codebook. How
mentions look can be changed under **Display** on Read.
Both choices can go in the link, for example `#/read?colour=type&above=kind`:

- **Colour by**: the type, then its first attribute with categories; the type alone; or
  any one attribute with categories.
- **Above mentions**: nothing (the default), the mention type, or the answer to any one attribute. A short mention
  gets it above its words; a long one gets it as a small label where it starts.

Run `npx playwright install chromium` once, then `npm test` to build and check the
three views at phone width. The test uses its own texts.
