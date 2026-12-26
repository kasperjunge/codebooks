<script>
  import { Dialog, Portal } from '@skeletonlabs/skeleton-svelte';
  import { S, start, getFiltered, openCount, problemCount } from './lib/state.svelte.js';
  import { route, go } from './lib/router.svelte.js';
  import { hideTip } from './lib/tip.svelte.js';
  import { num } from './lib/util.js';
  import Tip from './components/Tip.svelte';
  import Read from './views/Read.svelte';
  import Codebook from './views/Codebook.svelte';
  import Texts from './views/Texts.svelte';
  import Text from './views/Text.svelte';
  import Mentions from './views/Mentions.svelte';
  import LeftOpen from './views/LeftOpen.svelte';
  import Problems from './views/Problems.svelte';

  start();

  const tabs = [
    { view: 'read', label: 'Read', key: 'v' },
    { view: 'codebook', label: 'Codebook', key: 'c' },
    { view: 'texts', label: 'Texts', key: 'l' },
    { view: 'mentions', label: 'Mentions', key: 'm' },
    { view: 'open', label: 'Left open', key: 'o' },
    { view: 'problems', label: 'Problems', key: 'p' },
  ];

  let help = $state(false);

  const active = (view) => route.view === view || (route.view === 'text' && view === 'texts');
  const badge = (view) => (view === 'open' ? openCount() : view === 'problems' ? problemCount() : 0);

  $effect(() => {
    route.view;
    hideTip();
  });

  function keydown(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const el = document.activeElement;
    if (/INPUT|SELECT|TEXTAREA/.test(el?.tagName || '')) {
      if (e.key === 'Escape') el.blur();
      return;
    }
    if (e.key === '?') return (help = !help);
    const tab = tabs.find((t) => t.key === e.key);
    if (tab) return go('#/' + tab.view);
    if (e.key === '/') {
      e.preventDefault();
      if (route.view !== 'texts') go('#/texts');
      setTimeout(() => document.getElementById('search')?.focus(), 50);
      return;
    }
    if (route.view === 'text') {
      const list = getFiltered().texts;
      const i = list.findIndex((r) => r.id === route.parts[1]);
      const step = (d) => list[i + d] && go('#/text/' + encodeURIComponent(list[i + d].id));
      if (e.key === 'ArrowRight' || e.key === 'j') step(1);
      else if (e.key === 'ArrowLeft' || e.key === 'k') step(-1);
      else if (e.key === 'b') go('#/texts');
    }
  }
</script>

<svelte:window onkeydown={keydown} />

<div class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-40 border-b border-surface-200-800 bg-surface-50-950/90 backdrop-blur">
    <div class="mx-auto max-w-[1400px] px-3 md:px-5 flex items-center gap-3 md:gap-6 h-14">
      <a href="#/read" class="flex items-baseline gap-2 min-w-0 shrink">
        <span class="font-bold tracking-tight">codebooks</span>
        {#if S.meta}
          <span class="truncate text-sm opacity-70" title={S.meta.folder}>{S.meta.name}</span>
        {/if}
      </a>
      <nav class="flex gap-1 overflow-x-auto no-scrollbar -mx-1 px-1 flex-1">
        {#each tabs as t}
          <a
            href="#/{t.view}"
            title="{t.label} ({t.key})"
            class="btn btn-sm whitespace-nowrap {active(t.view) ? 'preset-filled-primary-500' : 'hover:preset-tonal'}"
          >
            {t.label}
            {#if badge(t.view)}
              <span class="badge text-[10px] px-1.5 py-0 {t.view === 'problems' ? 'preset-filled-error-500' : 'preset-filled-warning-500'}">{num(badge(t.view))}</span>
            {/if}
          </a>
        {/each}
      </nav>
      <button class="btn-icon btn-icon-sm hover:preset-tonal hidden md:inline-flex" title="Keys (?)" onclick={() => (help = true)}>?</button>
    </div>
  </header>

  <main class="flex-1 mx-auto w-full max-w-[1400px] px-3 md:px-5 py-4 md:py-6">
    {#if S.error}
      <div class="card preset-tonal-error p-4">Could not read the folder: {S.error}</div>
    {:else if !S.idx}
      <div class="opacity-60 p-8 text-center">Reading the folder…</div>
    {:else if route.view === 'read'}
      <Read />
    {:else if route.view === 'codebook'}
      <Codebook />
    {:else if route.view === 'texts'}
      <Texts />
    {:else if route.view === 'text'}
      {#key route.parts[1]}<Text id={route.parts[1]} />{/key}
    {:else if route.view === 'mentions'}
      <Mentions />
    {:else if route.view === 'open'}
      <LeftOpen />
    {:else if route.view === 'problems'}
      <Problems />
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
  .no-scrollbar {
    scrollbar-width: none;
  }
</style>
