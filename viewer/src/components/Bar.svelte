<script>
  // How an attribute was answered, as one stacked bar and a legend.
  import { NF, UNSURE, num, qs } from '../lib/util.js';
  import { S, catHue, entryName, filterTo, hue } from '../lib/state.svelte.js';

  let { a, scope, hueOf = (cat) => catHue(a.id, cat.id), showRetired = false } = $props();

  const C = $derived((scope === 'text' ? S.idx.counts.text_attributes : S.idx.counts.mention_attributes)[a.id] || { cats: {}, nf: 0, unsure: 0 });
  const unit = $derived(scope === 'text' ? 'n' : 'mentions');

  const parts = $derived.by(() => {
    const roots = a.categories.filter((c) => (showRetired || !c.retired) && (!c.parent || !a.categories.some((x) => x.id === c.parent)));
    const out = roots.map((c) => ({ id: c.id, label: entryName(c), n: C.cats[c.id]?.[unit] || 0, style: hue(hueOf(c)), title: c.definition }));
    if (C.nf) out.push({ id: NF, label: 'nothing fits', n: C.nf, cls: 'bg-error-500' });
    if (C.unsure) out.push({ id: UNSURE, label: 'unsure', n: C.unsure, cls: 'bg-warning-500' });
    return out;
  });
  const total = $derived(parts.reduce((x, p) => x + p.n, 0) || 1);

  function pct(n) {
    const v = (100 * n) / total;
    return v >= 10 || v === 0 ? Math.round(v) + '%' : v < 1 ? '<1%' : v.toFixed(1) + '%';
  }
  function open(id) {
    if (scope === 'text') filterTo('ta:' + a.id, [id]);
    else location.hash = '#/mentions?' + qs({ attr: a.id, value: id });
  }
</script>

<div class="flex h-3 rounded-full overflow-hidden bg-surface-200-800 gap-px">
  {#each parts.filter((p) => p.n) as p}
    <button class="bar-seg h-full {p.cls || ''}" style="flex-grow:{p.n};{p.style || ''}" title="{p.label}: {num(p.n)} ({pct(p.n)})" onclick={() => open(p.id)} aria-label={p.label}></button>
  {/each}
</div>
<div class="flex flex-wrap gap-x-3 gap-y-0.5 mt-1.5 text-xs">
  {#each parts as p}
    <button class="inline-flex items-center gap-1.5 hover:underline {p.n ? '' : 'opacity-40'}" title={p.title || ''} onclick={() => open(p.id)}>
      <i class="inline-block size-2.5 rounded-sm bar-seg {p.cls || ''}" style={p.style || ''}></i>
      {p.label} <b class="tabular-nums">{num(p.n)}</b> <span class="opacity-60">{pct(p.n)}</span>
    </button>
  {/each}
</div>

<style>
  .bar-seg:not([class*='bg-']) {
    background: hsl(var(--h) var(--s, 62%) 55%);
  }
</style>
