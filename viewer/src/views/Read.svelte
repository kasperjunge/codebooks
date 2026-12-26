<script>
  import { Switch } from '@skeletonlabs/skeleton-svelte';
  import { Shuffle, SlidersHorizontal, ListFilter, ChevronLeft, ChevronRight } from '@lucide/svelte';
  import { num, textLink } from '../lib/util.js';
  import { S, clearFilters, filtersOn, getFiltered } from '../lib/state.svelte.js';
  import { route, go, replace } from '../lib/router.svelte.js';
  import MarkControls from '../components/MarkControls.svelte';
  import Text from './Text.svelte';

  let marked = $state(false);
  let options = $state(false);
  const rows = $derived(getFiltered().texts.filter(r => !marked || r.m?.length));
  const id = $derived(route.parts[1] ?? rows[0]?.id);
  const pos = $derived(rows.findIndex(r => r.id === id));
  const prev = $derived(rows[pos - 1]);
  const next = $derived(rows[pos + 1]);

  $effect(() => {
    if (route.q.colour != null) S.colourBy = route.q.colour;
    if (route.q.above != null) S.above = route.q.above;
    if (route.view === 'read' && id && (!S.filters.q || S.searchIds)) replace(textLink(id));
  });

  function random() {
    const others = rows.filter(r => r.id !== id);
    if (others.length) go(textLink(others[Math.floor(Math.random() * others.length)].id));
  }

  function step(e) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest('input, select, textarea, [role=dialog]')) return;
    if (['ArrowLeft', 'k'].includes(e.key) && prev) go(textLink(prev.id));
    if (['ArrowRight', 'j'].includes(e.key) && next) go(textLink(next.id));
  }
</script>

<svelte:window onkeydown={step} />
<div class="reader mx-auto space-y-4">
  <div class="toolbar">
    <a class={["tool", {"filtered": filtersOn()}]} aria-label="Filter texts" href="#/texts" title="Search and filter texts">
      <ListFilter size={17} /><span class="hidden sm:inline">{filtersOn() ? 'Filtered texts' : 'Texts'}</span>
    </a>
    {#if filtersOn()}<button class="tool" onclick={clearFilters}>Clear</button>{/if}
    <div class="pager">
      <a class="tool" aria-label="Previous text" href={prev ? textLink(prev.id) : null}><ChevronLeft size={18}/><span class="hidden sm:inline">Previous</span></a>
      <span class="muted text-xs tabular-nums">{pos >= 0 ? num(pos + 1) : '–'} / {num(rows.length)}</span>
      <button class="tool" aria-label="Random text" title="Random text" disabled={!rows.some(r => r.id !== id)} onclick={random}>
        <Shuffle size={17}/><span class="hidden sm:inline">Random</span>
      </button>
      <a class="tool filled" aria-label="Next text" href={next ? textLink(next.id) : null}><span class="hidden sm:inline">Next</span><ChevronRight size={18}/></a>
    </div>
    <button aria-label="Display" class="tool" aria-expanded={options} onclick={() => options = !options}>
      <SlidersHorizontal size={16} /><span class="hidden sm:inline">Display</span>
    </button>
  </div>
  {#if options}
    <div class="settings paper">
      <MarkControls />
      <Switch checked={marked} onCheckedChange={(e) => {
        marked = e.checked;
        if (marked && pos < 0) go('#/read');
      }}>
        <Switch.Control><Switch.Thumb /></Switch.Control>
        <Switch.Label class="text-sm">Only texts with mentions</Switch.Label>
        <Switch.HiddenInput />
      </Switch>
    </div>
  {/if}
  {#if id}
    {#key id}<Text {id} />{/key}
  {:else}
    <p class="paper p-6">No texts to show.
      {#if marked}<button class="tool" onclick={() => marked = false}>Include texts without mentions</button>{/if}
    </p>
  {/if}

</div>

<style>
  .filtered { background: var(--tint); color: var(--teal); }
  .toolbar { position: sticky; top: 68px; z-index: 10; background: light-dark(#f7f6f0, #101820); display: flex; align-items: center; padding-block: 4px; }
  .pager { margin-inline: auto; display: flex; align-items: center; gap: clamp(2px, 1vw, 14px); }
  .pager a:not([href]), .pager button:disabled { opacity: .4; cursor: default; }
  @media (max-width: 760px) { .toolbar { top: 87px; } }
  @media (max-width: 700px) { .toolbar .tool { padding-inline: 6px; } }
</style>
