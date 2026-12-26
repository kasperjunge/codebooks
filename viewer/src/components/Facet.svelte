<script>
  // One filter group: chips with how many texts each would give.
  import { untrack } from 'svelte';
  import { NF, UNSURE, keep, load, num, byId } from '../lib/util.js';
  import { S, FLAG_ORDER, catTree, flagLabel, getFiltered, isSpecial, toggleValue, typeName, valueLabel } from '../lib/state.svelte.js';

  let { g } = $props();

  const counts = $derived(getFiltered().counts[g.key] || {});
  const sel = $derived(S.filters.sel[g.key] || []);
  const attr = $derived(g.key.startsWith('ta:') || g.key.startsWith('ma:') || g.key.startsWith('ra:') ? g.key.slice(3) : null);

  const values = $derived.by(() => {
    const c = counts;
    if (g.key === 'flags') return FLAG_ORDER.map((v) => [v, 0]);
    if (attr) {
      const a = S.M.attrs[attr];
      const out = a?.answer === 'categories'
        ? catTree(attr).filter(([cat]) => !cat.retired || c[cat.id] || sel.includes(cat.id)).map(([cat, d]) => [cat.id, d])
        : [];
      for (const v of Object.keys(c)) if (!out.some(([x]) => x === v) && !isSpecial(v)) out.push([v, 0]);
      for (const v of ['answered', 'empty', NF, UNSURE, 'unanswered']) if (c[v] || sel.includes(v)) out.push([v, 0]);
      return out;
    }
    if (g.key === 'mt') {
      const out = [];
      const walk = (p, d) => {
        for (const t of S.M.typeKids[p] || []) {
          if (!t.retired || c[t.id]) out.push([t.id, d]);
          walk(t.id, d + 1);
        }
      };
      walk('', 0);
      for (const v of Object.keys(c)) if (!out.some(([x]) => x === v)) out.push([v, 0]);
      return out;
    }
    const out = Object.keys(c).sort(byId).map((v) => [v, 0]);
    for (const v of sel) if (!(v in c)) out.push([v, 0]);
    return out;
  });

  const total = $derived(values.reduce((n, [v]) => n + (counts[v] || 0), 0));
  const visible = $derived(values.length && (total || sel.length || g.key === 'flags'));

  const closedByDefault = $derived(['by', 'v'].includes(g.key) || (attr && S.M.attrs[attr]?.answer !== 'categories' && !sel.length));
  const closed = load('closed', {});
  let open = $state(untrack(() => !(closed[g.key] ?? closedByDefault)));

  function fold(e) {
    open = e.currentTarget.open;
    keep('closed', { ...load('closed', {}), [g.key]: !open });
  }

  function label(v) {
    if (g.key === 'flags') return flagLabel(v);
    if (g.key === 'mt') return typeName(v);
    return attr ? valueLabel(attr, v) : v;
  }
  function title(v) {
    if (attr) return S.M.cats[attr]?.[v]?.definition || '';
    if (g.key === 'mt') return S.M.types[v]?.definition || '';
    return '';
  }
  const tone = (v) => (v === NF ? 'error' : v === UNSURE ? 'warning' : 'primary');
</script>

{#if visible}
  <details {open} ontoggle={fold} class="group border-b border-surface-200-800 py-2">
    <summary class="flex items-center gap-2 cursor-pointer select-none text-sm font-semibold list-none">
      <span class="transition-transform group-open:rotate-90 opacity-50 text-xs">▶</span>
      <span class="truncate">{g.label}</span>
      {#if g.owner}<span class="font-normal opacity-60 truncate">on {typeName(g.owner)}</span>{/if}
      {#if sel.length}<span class="badge preset-filled-primary-500 text-[10px] px-1.5 py-0 ml-auto">{sel.length}</span>{/if}
    </summary>
    <div class="flex flex-col gap-0.5 mt-2">
      {#each values as [v, depth]}
        {const n = $derived(counts[v] || 0)}
        {const on = $derived(sel.includes(v))}
        <button
          class="flex items-center gap-2 text-left text-sm rounded px-2 py-1 transition-colors
            {on ? `preset-filled-${tone(v)}-500` : 'hover:preset-tonal'} {n || on ? '' : 'opacity-40'}"
          style="padding-left: calc(0.5rem + {depth} * 0.9rem)"
          title={title(v)}
          onclick={() => toggleValue(g.key, v)}
        >
          <span class="flex-1 truncate">{label(v)}</span>
          <span class="tabular-nums text-xs {on ? '' : 'opacity-60'}">{num(n)}</span>
        </button>
      {/each}
    </div>
  </details>
{/if}
