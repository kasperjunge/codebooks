<script>
  // The codebook: first at a glance, as how often each answer and type is used, then in full.
  import { Switch } from '@skeletonlabs/skeleton-svelte';
  import { NF, UNSURE, api, num, plural, qs } from '../lib/util.js';
  import { S, buildModel, entryName, filterTo, hue, hueOf, kindAttr, loadIndex, typeName } from '../lib/state.svelte.js';
  import AttributeBlock from '../components/AttributeBlock.svelte';
  import Bar from '../components/Bar.svelte';
  import EntryText from '../components/EntryText.svelte';

  loadIndex();

  let version = $state('');
  let defs = $state(false);
  let showRetired = $state(false);
  let book = $state(S.book);

  $effect(() => {
    const v = version;
    if (!v) book = S.book;
    else api('codebook?version=' + v).then((b) => (book = b));
  });

  const M = $derived(buildModel(book));
  const C = $derived(S.idx.counts);
  const show = (e) => showRetired || !e.retired;
  const kidsOf = (id) => (M.typeKids[id] || []).filter(show);

  const retiredCount = $derived.by(() => {
    if (!book) return 0;
    const all = [...book.mention_types, ...book.relation_types, ...book.attributes, ...book.mention_types.flatMap((t) => t.attributes)];
    return all.reduce((n, e) => n + (e.retired ? 1 : 0) + (e.categories || []).filter((c) => c.retired).length, 0);
  });

  // Ids used in annotation files that this codebook does not have
  const strays = $derived.by(() => {
    if (!book) return [];
    const types = new Set(book.mention_types.map((t) => t.id));
    const attrs = new Set([...book.attributes, ...book.mention_types.flatMap((t) => t.attributes)].map((a) => a.id));
    return [
      ...Object.keys(C.mention_types).filter((t) => !types.has(t) && t !== NF && t !== UNSURE).map((t) => `mention type ${t}`),
      ...Object.keys(C.text_attributes).filter((a) => !attrs.has(a)).map((a) => `attribute ${a}`),
      ...Object.keys(C.mention_attributes).filter((a) => !attrs.has(a)).map((a) => `attribute ${a}`),
    ];
  });

  const versions = $derived(S.meta.versions.slice().reverse());
  const typeLink = (id) => '#/mentions?' + qs({ type: id });
</script>

{#snippet glanceType(t)}
  {const c = $derived(C.mention_types[t.id] || { mentions: 0, texts: 0 })}
  {const k = $derived(kindAttr(t.id))}
  <li class="space-y-2">
    <div class="flex flex-wrap items-center gap-2">
      <i class="hue-dot inline-block size-3 rounded-sm" style={hue(hueOf(t.id))}></i>
      <a class="font-semibold hover:underline" href={typeLink(t.id)}>{entryName(t)}</a>
      <span class="text-xs opacity-60">{num(c.mentions)} marked · {plural(c.texts, 'text')}</span>
    </div>
    {#each t.attributes.filter(show) as a (a.id)}
      <div class="pl-5">
        <div class="text-xs font-semibold opacity-80 mb-1">{entryName(a)} {#if a.answer !== 'categories'}<span class="font-normal opacity-60">{a.answer}</span>{/if}</div>
        {#if a.answer === 'categories'}
          <Bar {a} scope="mention" {showRetired} hueOf={a.id === k ? (cat) => hueOf(`${t.id}:${cat.id}`) : undefined} />
        {/if}
      </div>
    {/each}
    {#if kidsOf(t.id).length}
      <ul class="pl-5 border-l-2 border-surface-200-800 ml-1.5 space-y-4">
        {#each kidsOf(t.id) as kid (kid.id)}{@render glanceType(kid)}{/each}
      </ul>
    {/if}
  </li>
{/snippet}

{#snippet fullType(t, depth)}
  {const c = $derived(C.mention_types[t.id] || { mentions: 0, texts: 0 })}
  <div class={['space-y-3 border-l-2 pl-3', { 'opacity-60': t.retired }]} style="margin-left: {depth * 1.1}rem; border-color: hsl({hueOf(t.id) ?? 0} 60% 55%)">
    <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1">
      <a class="font-semibold text-base hover:underline" href={typeLink(t.id)}>{entryName(t)}</a>
      {#if t.name}<code class="code text-xs">{t.id}</code>{/if}
      <a class="text-xs anchor" href={typeLink(t.id)}>{plural(c.mentions, 'mention')}</a>
      <span class="text-xs opacity-60">in {plural(c.texts, 'text')}</span>
      {#if c.mentions}<button class="text-xs anchor" onclick={() => filterTo('mt', [t.id])}>list the texts</button>{/if}
    </div>
    <EntryText e={t} />
    {#each t.attributes.filter(show) as a (a.id)}
      <div class="card preset-filled-surface-100-900 p-3"><AttributeBlock {a} scope="mention" {showRetired} {defs} /></div>
    {/each}
  </div>
  {#each kidsOf(t.id) as kid (kid.id)}{@render fullType(kid, depth + 1)}{/each}
{/snippet}

<div class="space-y-5">
  <div class="card preset-filled-surface-100-900 p-3 flex flex-wrap items-center gap-x-5 gap-y-3">
    <select class="select text-sm w-auto" bind:value={version}>
      <option value="">codebook.yaml (draft)</option>
      {#each versions as v}<option value={String(v.number)}>version {v.number} · {v.saved_at.slice(0, 10)}</option>{/each}
    </select>
    <Switch checked={defs} onCheckedChange={(e) => (defs = e.checked)}>
      <Switch.Control><Switch.Thumb /></Switch.Control>
      <Switch.Label class="text-sm">Open all categories</Switch.Label>
      <Switch.HiddenInput />
    </Switch>
    <Switch checked={showRetired} onCheckedChange={(e) => (showRetired = e.checked)}>
      <Switch.Control><Switch.Thumb /></Switch.Control>
      <Switch.Label class="text-sm">Retired entries ({retiredCount})</Switch.Label>
      <Switch.HiddenInput />
    </Switch>
    <span class="text-xs opacity-60 md:ml-auto max-w-md">
      Counts are over all {num(S.meta.annotated)} annotation files, whatever version they follow. A category counts its subcategories too.
    </span>
  </div>

  {#if !book}
    <div class="card preset-tonal-error p-4">This codebook cannot be read. Run <code class="code">codebooks check</code>.</div>
  {:else}
    <div class="card preset-tonal-primary p-4">
      <span class="text-xs uppercase tracking-wider opacity-70">Purpose</span>
      <p class="mt-1">{book.purpose}</p>
    </div>

    {#if strays.length}
      <div class="card preset-tonal-warning p-3 text-sm">Used in annotation files but not in this codebook: {strays.join(', ')}</div>
    {/if}

    <div class="grid gap-4 lg:grid-cols-2">
      {#if book.attributes.length}
        <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-4">
          <h2 class="h5">About each text <span class="text-sm font-normal opacity-60">share of {num(S.meta.annotated)} texts</span></h2>
          {#each book.attributes.filter(show) as a (a.id)}
            <div>
              <div class="text-sm font-semibold mb-1">{entryName(a)} {#if a.answer !== 'categories'}<span class="font-normal opacity-60">{a.answer}</span>{/if}</div>
              {#if a.answer === 'categories'}<Bar {a} scope="text" {showRetired} />{/if}
            </div>
          {/each}
        </section>
      {/if}
      {#if book.mention_types.length}
        <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-4">
          <h2 class="h5">Marked in the texts <span class="text-sm font-normal opacity-60">share of mentions</span></h2>
          <ul class="space-y-4">
            {#each kidsOf('') as t (t.id)}{@render glanceType(t)}{/each}
          </ul>
          {#each [NF, UNSURE].filter((t) => C.mention_types[t]) as t}
            <a class="badge preset-filled-warning-500" href={typeLink(t)}>type left {typeName(t)}: {C.mention_types[t].mentions}</a>
          {/each}
        </section>
      {/if}
    </div>

    <h2 class="h4 pt-4">In full</h2>
    <div class="grid gap-4 lg:grid-cols-2 items-start">
      {#if book.attributes.length}
        <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-4">
          <h3 class="h5">Attributes of the text</h3>
          {#each book.attributes.filter(show) as a (a.id)}
            <div class="card preset-filled-surface-100-900 p-3"><AttributeBlock {a} scope="text" {showRetired} {defs} /></div>
          {/each}
        </section>
      {/if}
      {#if book.mention_types.length}
        <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-5">
          <h3 class="h5">Mention types</h3>
          {#each kidsOf('') as t (t.id)}{@render fullType(t, 0)}{/each}
        </section>
      {/if}
      {#if book.relation_types.length}
        <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-4">
          <h3 class="h5">Relation types</h3>
          {#each book.relation_types.filter(show) as r (r.id)}
            <div class={['space-y-2', { 'opacity-60': r.retired }]}>
              <div class="font-semibold">{entryName(r)} <span class="text-xs font-normal opacity-60">{r.from.join(', ')} {r.directed ? '→' : '↔'} {r.to.join(', ')}</span></div>
              <EntryText e={r} />
              {#each r.attributes.filter(show) as a (a.id)}
                <div class="card preset-filled-surface-100-900 p-3"><AttributeBlock {a} scope="relation" {showRetired} {defs} /></div>
              {/each}
            </div>
          {/each}
        </section>
      {/if}
    </div>

    <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-3">
      <h3 class="h5">Saved versions <span class="text-sm font-normal opacity-60">{S.meta.versions.length}</span></h3>
      {#each versions as v}
        <details class="text-sm">
          <summary class="cursor-pointer"><b>{v.number}</b> <span class="opacity-60">{v.saved_at}</span> {v.reason}</summary>
          {#if v.changes.length}<ul class="list-disc pl-8 py-1 opacity-80">{#each v.changes as c}<li>{c}</li>{/each}</ul>{/if}
        </details>
      {:else}
        <p class="text-sm opacity-60">None yet. Run <code class="code">codebooks save</code>.</p>
      {/each}
    </section>
  {/if}
</div>
