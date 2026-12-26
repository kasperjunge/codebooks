<script>
  // Every text, with filters on answers, mention types and flags, and a search.
  import { NF, UNSURE, num, plural, textLink } from '../lib/util.js';
  import {
    S, attrName, clearFilters, flagLabel, getFiltered, getGroups, hue, hueOf, isOpen, keyLabel,
    loadIndex, runSearch, setSort, tally, toggleValue, typeName, valueLabel,
  } from '../lib/state.svelte.js';
  import { forgetTexts } from '../lib/texts.js';
  import Answer from '../components/Answer.svelte';
  import Facet from '../components/Facet.svelte';

  forgetTexts();
  loadIndex();

  let limit = $state(200);
  let sideOpen = $state(false);
  let timer;
  let query = $state(S.filters.q);

  const groups = $derived(getGroups());
  const list = $derived(getFiltered().texts);
  const sections = [
    ['flags', ''],
    ['text', 'Answers about the text'],
    ['mention', 'Mentions'],
    ['relation', 'Relations'],
    ['other', 'Annotation files'],
  ];

  const chips = $derived.by(() => {
    const out = [];
    for (const [k, vals] of Object.entries(S.filters.sel)) {
      const g = groups.find((x) => x.key === k);
      const attr = k.startsWith('ta:') || k.startsWith('ma:') || k.startsWith('ra:') ? k.slice(3) : null;
      for (const v of vals) {
        const label = k === 'flags' ? flagLabel(v) : k === 'mt' ? typeName(v) : attr ? valueLabel(attr, v) : v;
        out.push({ k, v, text: `${g?.label || k}: ${label}` });
      }
    }
    return out;
  });

  function search(e) {
    query = e.currentTarget.value;
    clearTimeout(timer);
    timer = setTimeout(() => runSearch(query), 250);
  }

  const mentionsOf = (r) => (r.m || []).map((m) => ({ type: m.t, answers: m.a }));
  const openMentions = (r) => (r.m || []).filter((m) => m.t === NF || m.t === UNSURE || Object.values(m.a).some(isOpen)).length;
</script>

<div class="flex items-center justify-between mb-4"><h1 class="h4">Texts</h1><a class="tool filled" href="#/read">Read these →</a></div>
<div class="grid gap-5 md:grid-cols-[290px_minmax(0,1fr)]">
  <button class="btn preset-tonal md:hidden" onclick={() => (sideOpen = !sideOpen)}>
    {sideOpen ? 'Hide filters' : 'Filters'}{chips.length ? ` (${chips.length})` : ''}
  </button>
  <aside class="{sideOpen ? 'block' : 'hidden'} md:block md:sticky md:top-20 md:self-start md:max-h-[calc(100vh-6rem)] md:overflow-y-auto pr-1">
    <div class="space-y-2 pb-2">
      <input
        id="search"
        class="input"
        type="search"
        placeholder="Search texts, quotes, answers… ( / )"
        value={query}
        oninput={search}
      />
      <select class="select text-sm" value={S.filters.scope} onchange={(e) => { S.filters.scope = e.currentTarget.value; runSearch(query); }}>
        <option value="all">everywhere</option>
        <option value="text">in the texts</option>
        <option value="annotations">in the annotations</option>
      </select>
    </div>
    {#each sections as [section, title]}
      {const gs = $derived(groups.filter((g) => g.section === section))}
      {#if gs.length}
        {#if title}
          <h3 class="text-xs uppercase tracking-wider opacity-60 mt-4 mb-1">
            {title}
            {#if section === 'mention'}<span class="normal-case tracking-normal" title="Every condition must hold for the same mention"> · same mention</span>{/if}
          </h3>
        {/if}
        {#each gs as g (g.key)}<Facet {g} />{/each}
      {/if}
    {/each}
  </aside>

  <section class="space-y-3 min-w-0">
    <div class="flex flex-wrap items-center gap-2">
      <div class="text-sm"><b>{num(list.length)}</b> of {num(S.idx.texts.length)} texts</div>
      <div class="ml-auto flex items-center gap-2">
        <label class="text-sm flex items-center gap-2">
          <span class="opacity-70">Sort</span>
          <select class="select text-sm py-1 w-auto" value={S.listSort} onchange={(e) => setSort(e.currentTarget.value)}>
            <option value="id">by id</option>
            <option value="length">longest first</option>
            <option value="mentions">most mentions</option>
            <option value="random">random</option>
          </select>
        </label>
        {#if S.listSort === 'random'}<button class="btn btn-sm preset-tonal" onclick={() => S.seed++}>↻</button>{/if}

      </div>
    </div>

    {#if chips.length || S.filters.q}
      <div class="flex flex-wrap gap-1.5">
        {#each chips as c}
          <button class="chip preset-filled-primary-500 text-xs" onclick={() => toggleValue(c.k, c.v)}>{c.text} ✕</button>
        {/each}
        {#if S.filters.q}
          <button class="chip preset-filled-primary-500 text-xs" onclick={() => { query = ''; runSearch(''); }}>“{S.filters.q}” ✕</button>
        {/if}
        <button class="chip preset-tonal text-xs" onclick={() => { query = ''; clearFilters(); }}>Clear all</button>
      </div>
    {/if}

    <div class="space-y-2">
      {#each list.slice(0, limit) as r (r.id)}
        <a href={textLink(r.id)} class="card block preset-filled-surface-50-950 border border-surface-200-800 hover:border-primary-500 p-3 space-y-1.5 transition-colors">
          <div class="flex flex-wrap items-baseline gap-x-2">
            <b class="break-all">{r.id}</b>
            {#if r.v != null}<span class="text-xs opacity-60">v{r.v}{r.v !== S.meta.latest ? ' (old)' : ''}</span>{/if}
            {#if r.m}<span class="text-xs opacity-60">{plural(r.m.length, 'mention')}</span>{/if}
          </div>
          {#if r.missing}
            <span class="badge preset-tonal-surface">not annotated</span>
          {:else if r.err}
            <span class="badge preset-filled-error-500">{r.err}</span>
          {:else}
            <div class="flex flex-wrap gap-x-3 gap-y-1 text-sm">
              {#each [...S.M.text, ...Object.keys(r.a).filter((k) => !S.M.attrs[k])].filter((k) => r.a[k] !== undefined) as a}
                <span><span class="opacity-60">{attrName(a)}</span> <Answer attr={a} ans={r.a[a]} reason={false} /></span>
              {/each}
            </div>
            {#if r.m.length}
              <div class="flex flex-wrap gap-1">
                {#each tally(mentionsOf(r)) as [key, n]}
                  <span class="badge hue-chip text-xs" style={hue(hueOf(key))}>{keyLabel(key)} {n}</span>
                {/each}
                {#if openMentions(r)}<span class="badge preset-filled-warning-500 text-xs">{openMentions(r)} left open</span>{/if}
              </div>
            {/if}
            {#if r.bad}<span class="badge preset-filled-error-500 text-xs">{plural(r.bad, 'quote')} not found</span>{/if}
            {#if r.pr}<span class="badge preset-filled-error-500 text-xs">{plural(r.pr, 'problem')}</span>{/if}
          {/if}
          <div class="text-sm opacity-70 font-serif line-clamp-2">{r.snip}</div>
        </a>
      {:else}
        <p class="opacity-60">No text matches.</p>
      {/each}
    </div>
    {#if list.length > limit}
      <button class="btn preset-tonal w-full" onclick={() => (limit += 200)}>Show more ({num(list.length - limit)} left)</button>
    {/if}
  </section>
</div>
