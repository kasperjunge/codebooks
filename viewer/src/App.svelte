<script>
  import { Dialog, Portal } from '@skeletonlabs/skeleton-svelte';
  import { S, start } from './lib/state.svelte.js';
  import { route, go } from './lib/router.svelte.js';
  import { hideTip } from './lib/tip.svelte.js';
  import Tip from './components/Tip.svelte';
  import Read from './views/Read.svelte';
  import Codebook from './views/Codebook.svelte';
  import Texts from './views/Texts.svelte';
  import Mentions from './views/Mentions.svelte';
  import Review from './views/Review.svelte';

  import { Keyboard } from '@lucide/svelte';
  import tabby from '../../assets/tabby/reading.png';

  start();


  const tabs = [
    { view: 'read', label: 'Read', key: 'v' },
    { view: 'codebook', label: 'Codebook', key: 'c' },
    { view: 'review', label: 'Review', key: 'r' },
  ];
  const section = $derived(({ text: 'read', texts: 'read', mentions: 'codebook', open: 'review', problems: 'review' })[route.view] || route.view);
  let help = $state(false);

  $effect(() => {
    route.view;
    window.scrollTo(0, 0);
    hideTip();
  });

  function keydown(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const el = document.activeElement;
    if (/INPUT|SELECT|TEXTAREA/.test(el?.tagName || '')) {
      if (e.key === 'Escape') el.blur();
      return;
    }
    if (e.key === 'Escape') { hideTip(); }
    if (e.key === '?') return (help = !help);
    const tab = tabs.find((t) => t.key === e.key);
    if (tab) return go('#/' + tab.view);
    if (e.key === '/') {
      e.preventDefault();
      if (route.view !== 'texts') go('#/texts');
      setTimeout(() => document.getElementById('search')?.focus(), 50);
      return;
    }
    const shortcuts = { l: 'texts', b: 'texts', m: 'mentions', o: 'open', p: 'problems' };
    if (Object.hasOwn(shortcuts, e.key)) go('#/' + shortcuts[e.key]);
  }
</script>

<svelte:window onkeydown={keydown} />

<div class="min-h-screen flex flex-col">
  <header class="masthead">
    <div class="mx-auto max-w-[1400px] px-4 md:px-6 flex items-center gap-4">
      <a href="#/read" class="brand">
        <img src={tabby} alt="" width="48" height="48" />codebooks
      </a>
      {#if S.meta}
        <span class="folder truncate" title={S.meta.folder}>{S.meta.name}</span>
      {/if}
      <nav class="pages" aria-label="Main">
        {#each tabs as t}
          <a href="#/{t.view}" title="{t.label} ({t.key})" aria-current={section === t.view ? 'page' : undefined}>
            {t.label}
          </a>
        {/each}
        <button class="tool" aria-label="Keyboard shortcuts" title="Keyboard shortcuts (?)" onclick={() => { help = true; }}>
          <Keyboard size={18} />
        </button>
      </nav>
    </div>
  </header>

  <main class="flex-1 mx-auto w-full max-w-[1400px] px-3 md:px-5 py-4 md:py-6">
    {#if S.error}
      <div class="card preset-tonal-error p-4">Could not read the folder: {S.error}</div>
    {:else if !S.idx}
      <div class="opacity-60 p-8 text-center">Reading the folder…</div>
    {:else if route.view === 'read' || route.view === 'text'}
      <Read />
    {:else if route.view === 'codebook'}
      <Codebook />
    {:else if route.view === 'texts'}
      <Texts />
    {:else if route.view === 'mentions'}
      <Mentions />
    {:else if section === 'review'}
      <Review />
    {:else}
      <p>There is no such page.</p>
    {/if}
  </main>
</div>

<Tip />

<Dialog open={help} onOpenChange={(e) => (help = e.open)}>
  <Portal>
    <Dialog.Backdrop class="fixed inset-0 z-50 bg-surface-50-950/60 backdrop-blur-sm" />
    <Dialog.Positioner class="fixed inset-0 z-50 flex justify-center items-center p-4">
      <Dialog.Content class="card preset-filled-surface-50-950 border border-surface-200-800 shadow-xl p-5 w-full max-w-md space-y-3">
        <Dialog.Title class="h5">Keys</Dialog.Title>
        <table class="w-full text-sm">
          <tbody>
            {#each tabs as t}
              <tr><td class="py-0.5 w-16"><kbd class="kbd">{t.key}</kbd></td><td>{t.label}</td></tr>
            {/each}
            <tr><td class="py-0.5"><kbd class="kbd">/</kbd></td><td>Search the texts</td></tr>
            <tr><td class="py-0.5"><kbd class="kbd">←</kbd> <kbd class="kbd">→</kbd></td><td>Previous and next text in the list</td></tr>
            <tr><td class="py-0.5"><kbd class="kbd">b</kbd></td><td>Back to the list</td></tr>
            <tr><td class="py-0.5"><kbd class="kbd">?</kbd></td><td>This help</td></tr>
          </tbody>
        </table>
        <Dialog.CloseTrigger class="btn btn-sm preset-tonal w-full">Close</Dialog.CloseTrigger>
      </Dialog.Content>
    </Dialog.Positioner>
  </Portal>
</Dialog>

<style>
  .masthead {
    position: sticky;
    top: 0;
    z-index: 40;
    background: var(--paper);
    border-bottom: 1px solid var(--rule);
  }
  .masthead > div { height: 68px; }
  .brand {
    display: flex;
    align-items: center;
    gap: 7px;
    font: 800 24px/1 "Arial Rounded MT Bold", system-ui, sans-serif;
    letter-spacing: -.055em;
  }
  .brand img { border-radius: 50%; background: #fff4dc; }
  .folder { border-left: 1px solid var(--rule); padding-left: 16px; font-size: 14px; color: var(--muted); }
  .pages { margin-left: auto; display: flex; gap: 3px; align-items: center; }
  .pages a { display: flex; align-items: center; gap: 6px; white-space: nowrap; padding: 9px 13px; font-size: 14px; font-weight: 550; color: var(--muted); border-radius: 9px; }
  .pages a:hover, .pages a[aria-current] { color: var(--teal); background: var(--tint); }
  @media (max-width: 760px) {
    .masthead > div { height: auto; gap: 4px 12px; flex-wrap: wrap; padding-block: 6px; }
    .brand { font-size: 19px; }
    .brand img { width: 34px; }
    .folder { padding-left: 10px; flex: 1; }
    .pages { width: 100%; }
    .pages a { flex: 1; justify-content: center; padding: 8px; }
    .pages .tool { display: none; }
  }
</style>
