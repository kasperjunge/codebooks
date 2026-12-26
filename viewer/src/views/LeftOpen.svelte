<script>
  // Every answer, mention type and relation type left open: where the codebook may need work.
  import { NF, UNSURE, num, plural, qs, textLink, uniq } from '../lib/util.js';
  import { S, attrName, filterTo, isOpen, loadIndex, typeName } from '../lib/state.svelte.js';

  loadIndex();

  const C = $derived(S.idx.counts);
  const rows = $derived(S.idx.texts);

  const textBlocks = $derived(
    uniq([...S.M.text, ...Object.keys(C.text_attributes)])
      .filter((a) => C.text_attributes[a] && (C.text_attributes[a].nf || C.text_attributes[a].unsure))
      .map((a) => ({ a, c: C.text_attributes[a], items: rows.filter((r) => r.a && isOpen(r.a[a])).map((r) => [r.id, r.a[a]]) })),
  );
  const mentionBlocks = $derived(
    uniq([...S.M.mention, ...Object.keys(C.mention_attributes)])
      .filter((a) => C.mention_attributes[a] && (C.mention_attributes[a].nf || C.mention_attributes[a].unsure))
      .map((a) => {
        const items = [];
        for (const r of rows) for (const m of r.m || []) if (isOpen(m.a[a])) items.push([r.id, m.a[a]]);
        return { a, c: C.mention_attributes[a], items };
      }),
  );
  const types = $derived([NF, UNSURE].filter((t) => C.mention_types[t]));
  const mentionsLink = (q) => '#/mentions?' + qs(q);
</script>

{#snippet reasons(items, max)}
  <ul class="text-sm space-y-1">
    {#each items.slice(0, max) as [id, ans]}
      <li class="flex gap-2 items-baseline">
        <a class="anchor shrink-0" href={textLink(id)}>{id}</a>
        {#if ans.nf}<span class="badge preset-filled-error-500 text-xs">nothing fits</span>{:else}<span class="reason">{ans.unsure || 'no reason given'}</span>{/if}
      </li>
    {/each}
  </ul>
  {#if items.length > max}<p class="text-xs opacity-60">and {num(items.length - max)} more.</p>{/if}
{/snippet}

<div class="max-w-4xl mx-auto space-y-4">
  <div>
    <h1 class="h3">Left open</h1>
    <p class="opacity-70 mt-1">
      Where annotators found nothing fits, or were unsure and said why. These are the signals for revising the codebook.
    </p>
  </div>

  {#each textBlocks as { a, c, items } (a)}
    <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-2">
      <div class="flex flex-wrap items-center gap-2">
        <h2 class="h6">{attrName(a)}</h2>
        <span class="text-xs opacity-60">about the text</span>
        {#if c.nf}<span class="badge preset-filled-error-500">nothing fits {c.nf}</span>{/if}
        {#if c.unsure}<span class="badge preset-filled-warning-500">unsure {c.unsure}</span>{/if}
        <button class="btn btn-sm preset-tonal ml-auto" onclick={() => filterTo('ta:' + a, [NF, UNSURE])}>List these texts</button>
      </div>
      {#if S.M.attrs[a]?.definition}<p class="text-xs opacity-60">{S.M.attrs[a].definition}</p>{/if}
      {@render reasons(items, 60)}
    </section>
  {/each}

  {#each mentionBlocks as { a, c, items } (a)}
    <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-2">
      <div class="flex flex-wrap items-center gap-2">
        <h2 class="h6">{attrName(a)}</h2>
        <span class="text-xs opacity-60">about {typeName(S.M.attrs[a]?.owner || '?')}</span>
        {#if c.nf}<a class="badge preset-filled-error-500" href={mentionsLink({ attr: a, value: NF })}>nothing fits {c.nf}</a>{/if}
        {#if c.unsure}<a class="badge preset-filled-warning-500" href={mentionsLink({ attr: a, value: UNSURE })}>unsure {c.unsure}</a>{/if}
        <a class="btn btn-sm preset-tonal ml-auto" href={mentionsLink({ attr: a, value: UNSURE })}>See in context</a>
      </div>
      {#if S.M.attrs[a]?.definition}<p class="text-xs opacity-60">{S.M.attrs[a].definition}</p>{/if}
      {@render reasons(items, 40)}
    </section>
  {/each}

  {#each types as t}
    <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 flex flex-wrap items-center gap-2">
      <h2 class="h6">Mention type left {typeName(t)}</h2>
      <span class="text-sm opacity-70">{plural(C.mention_types[t].mentions, 'mention')} in {plural(C.mention_types[t].texts, 'text')}</span>
      <a class="btn btn-sm preset-tonal ml-auto" href={mentionsLink({ type: t })}>See in context</a>
    </section>
  {/each}

  {#if !textBlocks.length && !mentionBlocks.length && !types.length}
    <div class="card preset-tonal-success p-4">Nothing is left open.</div>
  {/if}
</div>
