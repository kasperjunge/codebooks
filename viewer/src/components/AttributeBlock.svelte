<script>
  // An attribute in the full codebook: its categories as a tree, each with a count.
  import { NF, UNSURE, num, qs } from '../lib/util.js';
  import { S, entryName, filterTo } from '../lib/state.svelte.js';
  import EntryText from './EntryText.svelte';
  import Self from './AttributeBlock.svelte';

  let { a, scope, showRetired, defs, cat = null, depth = 0 } = $props();

  const C = $derived((scope === 'text' ? S.idx.counts.text_attributes : S.idx.counts.mention_attributes)[a.id] || { cats: {}, nf: 0, unsure: 0, empty: 0, answered: 0 });
  const unit = $derived(scope === 'text' ? 'n' : 'mentions');
  const kids = $derived(a.categories.filter((c) => (showRetired || !c.retired) && (cat ? c.parent === cat.id : !c.parent || !a.categories.some((x) => x.id === c.parent))));
  const max = $derived(Math.max(1, ...Object.values(C.cats).map((x) => x[unit])));

  function open(v) {
    if (scope === 'text') filterTo('ta:' + a.id, [v]);
    else location.hash = '#/mentions?' + qs({ attr: a.id, value: v });
  }
</script>

{#if !cat}
  <div class={['space-y-2', { 'opacity-60': a.retired }]}>
    <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1">
      <span class="font-semibold">{entryName(a)}</span>
      {#if a.name}<code class="code text-xs">{a.id}</code>{/if}
      <span class="text-xs opacity-60">{a.answer}, {a.min}–{a.max ?? '∞'} · {num(C.answered)} answered</span>
      {#if C.nf}<button class="badge preset-filled-error-500 text-xs" onclick={() => open(NF)}>nothing fits {C.nf}</button>{/if}
      {#if C.unsure}<button class="badge preset-filled-warning-500 text-xs" onclick={() => open(UNSURE)}>unsure {C.unsure}</button>{/if}
      {#if a.answer !== 'categories' && scope !== 'text'}<button class="anchor text-xs" onclick={() => open('answered')}>see them</button>{/if}
    </div>
    <EntryText e={a} />
    {#if kids.length}
      <div class="space-y-1">
        {#each kids as k (k.id)}<Self {a} {scope} {showRetired} {defs} cat={k} depth={0} />{/each}
      </div>
    {/if}
  </div>
{:else}
  {const n = $derived(C.cats[cat.id]?.[unit] || 0)}
  <details open={defs} style="padding-left: {depth * 1.1}rem" class={['group', { 'opacity-50': cat.retired || !n }]}>
    <summary class="grid grid-cols-[minmax(0,1fr)_minmax(60px,30%)_3.5rem] items-center gap-2 text-sm cursor-pointer list-none rounded hover:preset-tonal px-1 py-0.5">
      <span class="truncate" title={cat.definition}>
        <span class="inline-block text-[9px] opacity-40 transition-transform group-open:rotate-90 mr-1">▶</span>{entryName(cat)}{#if cat.name}<code class="code text-[10px] ml-1">{cat.id}</code>{/if}
      </span>
      <span class="h-1.5 rounded-full bg-surface-200-800 overflow-hidden"><span class="block h-full bg-primary-500" style="width:{(100 * n) / max}%"></span></span>
      <button class="text-right tabular-nums text-xs anchor" onclick={(e) => { e.preventDefault(); open(cat.id); }} title="Show them">{num(n)}</button>
    </summary>
    <div class="pl-5 pb-2 pt-1"><EntryText e={cat} /></div>
  </details>
  {#each a.categories.filter((c) => c.parent === cat.id && (showRetired || !c.retired)) as k (k.id)}
    <Self {a} {scope} {showRetired} {defs} cat={k} depth={depth + 1} />
  {/each}
{/if}
