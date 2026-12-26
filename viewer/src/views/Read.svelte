<script>
  // Whole texts one after another, every mention marked: for reading the annotations.
  import { untrack } from 'svelte';
  import { SegmentedControl, Switch } from '@skeletonlabs/skeleton-svelte';
  import { keep, load, num, shuffled } from '../lib/util.js';
  import { S, clearFilters, filtersOn, getFiltered } from '../lib/state.svelte.js';
  import { route, replace } from '../lib/router.svelte.js';
  import { getText } from '../lib/texts.js';
  import MarkControls from '../components/MarkControls.svelte';
  import TextCard from '../components/TextCard.svelte';

  const R = $state(load('read', { order: 'random', marked: true, seed: 1 }));
  $effect(() => keep('read', $state.snapshot(R)));

  // Choices can come in the link, e.g. #/read?colour=type&above=kind
  if (route.q.colour != null) S.colourBy = route.q.colour;
  if (route.q.above != null) S.above = route.q.above;
  if (route.q.colour != null || route.q.above != null) replace('#/read');

  const ids = $derived.by(() => {
    let r = getFiltered().texts.filter((x) => !x.missing && !x.err);
    if (R.marked) r = r.filter((x) => x.m?.length);
    if (R.order === 'random') r = shuffled(r, R.seed);
    else if (R.order === 'most') r = r.slice().sort((a, b) => (b.m?.length || 0) - (a.m?.length || 0));
    return r.map((x) => x.id);
  });

  let shown = $state([]);
  let busy = false;
  let gen = 0;
  let end = $state();

  $effect(() => {
    ids;
    untrack(() => {
      gen++;
      busy = false;
      shown = [];
      more();
    });
  });

  async function more() {
    if (busy) return;
    const g = gen;
    const next = ids.slice(shown.length, shown.length + 8);
    if (!next.length) return;
    busy = true;
    try {
      const ds = await Promise.all(next.map(getText));
      if (g === gen) shown = [...shown, ...ds];
    } finally {
      if (g === gen) {
        busy = false;
        // the end may still be in sight
        requestAnimationFrame(() => end && end.getBoundingClientRect().top < innerHeight + 1000 && more());
      }
    }
  }

  $effect(() => {
    if (!end) return;
    const obs = new IntersectionObserver((es) => es.some((x) => x.isIntersecting) && more(), { rootMargin: '1000px' });
    obs.observe(end);
    return () => obs.disconnect();
  });
</script>

<div class="max-w-4xl mx-auto space-y-4">
  <div class="card preset-filled-surface-100-900 p-3 flex flex-wrap items-center gap-x-5 gap-y-3">
    <SegmentedControl value={R.order} onValueChange={(e) => (R.order = e.value)}>
      <SegmentedControl.Control class="p-1">
        <SegmentedControl.Indicator />
        {#each [['random', 'Random'], ['id', 'By id'], ['most', 'Most mentions']] as [v, l]}
          <SegmentedControl.Item value={v} class="btn-sm">
            <SegmentedControl.ItemText>{l}</SegmentedControl.ItemText>
            <SegmentedControl.ItemHiddenInput />
          </SegmentedControl.Item>
        {/each}
      </SegmentedControl.Control>
    </SegmentedControl>
    {#if R.order === 'random'}
      <button class="btn btn-sm preset-tonal" onclick={() => R.seed++}>↻ Shuffle</button>
    {/if}
    <Switch checked={R.marked} onCheckedChange={(e) => (R.marked = e.checked)}>
      <Switch.Control><Switch.Thumb /></Switch.Control>
      <Switch.Label class="text-sm">Only texts with mentions</Switch.Label>
      <Switch.HiddenInput />
    </Switch>
    <MarkControls />
    <span class="text-sm opacity-70 ml-auto">
      {num(ids.length)} texts
      {#if filtersOn()}
        · <a class="anchor" href="#/texts">filtered</a>
        <button class="btn btn-sm preset-tonal py-0" onclick={clearFilters}>Clear</button>
      {:else}
        · <a class="anchor" href="#/texts">filter</a>
      {/if}
    </span>
  </div>

  {#each shown as d (d.id)}
    <TextCard {d} />
  {/each}
  <div bind:this={end} class="py-6 text-center text-sm opacity-60">
    {#if !ids.length}No texts to show.{:else if shown.length >= ids.length}All {num(ids.length)} texts shown.{/if}
  </div>
</div>
