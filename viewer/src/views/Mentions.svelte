<script>
  // Mentions of one type, or with one answer, each in a line of context.
  import { Switch } from '@skeletonlabs/skeleton-svelte';
  import { NF, UNSURE, api, keep, load, num, qs, textLink, uniq } from '../lib/util.js';
  import {
    S, attrName, catTree, filtersOn, getFiltered, hue, hueOfMention, isCategorical, isOpen,
    loadIndex, typeName, valueLabel,
  } from '../lib/state.svelte.js';
  import { route, go } from '../lib/router.svelte.js';
  import Answer from '../components/Answer.svelte';

  loadIndex();

  const X = $state(load('mentions', { ctx: 8, sample: true, sort: 'text', limit: 100, inList: false }));
  $effect(() => keep('mentions', $state.snapshot(X)));
  let seed = $state(1);

  // What can be shown, as groups of choices with counts.
  const choices = $derived.by(() => {
    const out = [];
    const C = S.idx.counts;
    for (const t of S.book?.mention_types || []) {
      const n = C.mention_types[t.id]?.mentions || 0;
      if (t.retired && !n) continue;
      out.push({ group: 'Mention types', label: `${typeName(t.id)} (${num(n)})`, q: { type: t.id } });
    }
    for (const t of [NF, UNSURE]) {
      if (C.mention_types[t]) out.push({ group: 'Mention types', label: `type left ${typeName(t)} (${num(C.mention_types[t].mentions)})`, q: { type: t } });
    }
    for (const a of S.M.mention) {
      const c = C.mention_attributes[a];
      if (!c) continue;
      const group = `${attrName(a)} (on ${typeName(S.M.attrs[a].owner)})`;
      for (const [cat, d] of catTree(a)) {
        if (c.cats[cat.id]) out.push({ group, label: `${'  '.repeat(d)}${cat.name || cat.id} (${num(c.cats[cat.id].mentions)})`, q: { attr: a, value: cat.id } });
      }
      const given = c.answered - c.nf - c.unsure - c.empty;
      if (!isCategorical(a) && given) out.push({ group, label: `any answer (${num(given)})`, q: { attr: a, value: 'answered' } });
      if (c.empty) out.push({ group, label: `none (${num(c.empty)})`, q: { attr: a, value: 'empty' } });
      if (c.nf) out.push({ group, label: `nothing fits (${num(c.nf)})`, q: { attr: a, value: NF } });
      if (c.unsure) out.push({ group, label: `unsure (${num(c.unsure)})`, q: { attr: a, value: UNSURE } });
    }
    return out;
  });

  const key = (q) => JSON.stringify({ type: q.type || '', attr: q.attr || '', value: q.value || '' });
  const current = $derived.by(() => {
    const q = { type: route.q.type || '', attr: route.q.attr || '', value: route.q.value || '' };
    if (!q.type && !q.attr && choices.length) return { type: '', attr: '', value: '', ...choices[0].q };
    return q;
  });
  const entry = $derived(current.attr ? S.M.cats[current.attr]?.[current.value] || S.M.attrs[current.attr] : S.M.types[current.type]);
  const title = $derived.by(() => {
    const parts = [];
    if (current.type) parts.push(typeName(current.type));
    if (current.attr) parts.push(`${attrName(current.attr)}: ${valueLabel(current.attr, current.value || 'any')}`);
    return parts.join(', ') || 'Mentions';
  });

  let res = $state(null);
  let error = $state('');
  $effect(() => {
    const ids = X.inList && filtersOn() ? getFiltered().texts.map((r) => r.id).join(',') : '';
    const params = { ...current, ctx: X.ctx, limit: X.limit, sort: X.sort, sample: X.sample ? '1' : '', seed: X.sample ? seed : '', ids };
    api('mentions?' + qs(params)).then((r) => ((res = r), (error = '')), (e) => (error = e.message));
  });

  const groupsOf = $derived(uniq(choices.map((c) => c.group)));
  // Answers worth showing beside the quote: not the one already chosen, unless it says more.
  const others = (r) => Object.entries(r.answers).filter(([a]) => a !== current.attr || isOpen(r.answers[a]) || S.M.attrs[a]?.max !== 1);
</script>

<div class="space-y-4">
  <a class="text-link" href={entry ? '#/codebook?entry=' + encodeURIComponent(current.attr && current.value && S.M.cats[current.attr]?.[current.value] ? current.attr + ':' + current.value : entry.id) : '#/codebook'}>← Codebook</a>
  <div class="card preset-filled-surface-100-900 p-3 flex flex-wrap items-center gap-x-5 gap-y-3">
    <select class="select text-sm w-full md:w-auto md:max-w-md" value={key(current)} onchange={(e) => go('#/mentions?' + qs(JSON.parse(e.currentTarget.value)))}>
      {#each groupsOf as group}
        <optgroup label={group}>
          {#each choices.filter((c) => c.group === group) as c}<option value={key(c.q)}>{c.label}</option>{/each}
        </optgroup>
      {/each}
    </select>
    <label class="text-sm flex items-center gap-2">
      <span class="opacity-70">Context</span>
      <select class="select text-sm py-1 w-auto" value={String(X.ctx)} onchange={(e) => (X.ctx = +e.currentTarget.value)}>
        {#each [4, 8, 12, 20, 40] as n}<option value={String(n)}>{n} words</option>{/each}
      </select>
    </label>
    <Switch checked={X.sample} onCheckedChange={(e) => (X.sample = e.checked)}>
      <Switch.Control><Switch.Thumb /></Switch.Control>
      <Switch.Label class="text-sm">Random sample</Switch.Label>
      <Switch.HiddenInput />
    </Switch>
    {#if X.sample}
      <button class="btn btn-sm preset-tonal" onclick={() => seed++}>↻ New sample</button>
    {:else}
      <label class="text-sm flex items-center gap-2">
        <span class="opacity-70">Sort</span>
        <select class="select text-sm py-1 w-auto" value={X.sort} onchange={(e) => (X.sort = e.currentTarget.value)}>
          <option value="text">by text</option>
          <option value="hit">by quote</option>
          <option value="left">by words before</option>
          <option value="right">by words after</option>
        </select>
      </label>
    {/if}
    <label class="text-sm flex items-center gap-2">
      <span class="opacity-70">Show</span>
      <select class="select text-sm py-1 w-auto" value={String(X.limit)} onchange={(e) => (X.limit = +e.currentTarget.value)}>
        {#each [25, 50, 100, 250, 1000] as n}<option value={String(n)}>{n}</option>{/each}
      </select>
    </label>
    <Switch checked={X.inList} disabled={!filtersOn()} onCheckedChange={(e) => (X.inList = e.checked)}>
      <Switch.Control><Switch.Thumb /></Switch.Control>
      <Switch.Label class="text-sm">Only the {filtersOn() ? num(getFiltered().texts.length) + ' ' : ''}filtered texts</Switch.Label>
      <Switch.HiddenInput />
    </Switch>
  </div>

  <div>
    <h1 class="h4">{title} {#if res}<span class="opacity-60 text-base font-normal">{num(res.total)}{res.rows.length < res.total ? `, showing ${num(res.rows.length)}` : ''}</span>{/if}</h1>
    {#if entry?.definition}
      <div class="text-sm mt-1 space-y-0.5 max-w-3xl">
        <div>{entry.definition}</div>
        {#if entry.use_when}<div><span class="opacity-60">Use when</span> {entry.use_when}</div>{/if}
        {#if entry.not_when}<div><span class="opacity-60">Not when</span> {entry.not_when}</div>{/if}
      </div>
    {/if}
  </div>

  {#if error}
    <div class="card preset-tonal-error p-3">{error}</div>
  {:else if res}
    <div class="card preset-filled-surface-50-950 border border-surface-200-800 divide-y divide-surface-200-800">
      {#each res.rows as r (r.text + '#' + r.mention)}
        {const m = $derived({ type: r.type, answers: r.answers })}
        <a href={textLink(r.text, r.mention)} class="block md:grid md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] md:gap-2 px-3 py-2 hover:preset-tonal text-sm">
          <span class="text-xs opacity-60 md:col-span-3 block">{r.text}</span>
          <span class="font-serif opacity-80 md:text-right md:truncate md:[direction:rtl]"><bdi>{r.left}</bdi></span>
          <span class="font-serif hl px-0.5 md:max-w-[56ch] {r.state !== 'located' ? 'unlocated' : ''}" style={hue(hueOfMention(m))}>{r.hit}</span>
          <span class="font-serif opacity-80 md:truncate">{r.right}</span>
          {#if others(r).length || r.type_reason}
            <span class="md:col-span-3 flex flex-wrap gap-x-3 gap-y-1 mt-1 text-xs">
              {#if current.type === NF || current.type === UNSURE}
                <span class="badge preset-filled-warning-500">type {typeName(r.type)}</span>
                {#if r.type_reason}<span class="reason">{r.type_reason}</span>{/if}
              {/if}
              {#each others(r) as [a, ans]}<span><span class="opacity-60">{attrName(a)}</span> <Answer attr={a} {ans} /></span>{/each}
            </span>
          {/if}
        </a>
      {:else}
        <p class="p-4 opacity-60">None.</p>
      {/each}
    </div>
  {/if}
</div>
