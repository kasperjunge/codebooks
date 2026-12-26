<script>
  import { entryName, filterTo, hue, hueOfMention } from '../lib/state.svelte.js';
  import { num, qs, textLink } from '../lib/util.js';
  import { getText } from '../lib/texts.js';
  import EntryText from './EntryText.svelte';
  import Answer from './Answer.svelte';

  let { entry } = $props();
  const { e, attr, scope, uses, owner } = $derived(entry);
  const a = $derived(attr || (e.answer ? e : null));
  let offset = $state(0);
  const group = $derived(a ? scope[0] + 'a:' + a.id : scope[0] + 't');
  const query = $derived(a ? { attr: a.id, value: attr ? e.id : '' } : { type: e.id });

  async function excerpt(use) {
    const d = await getText(use.row.id);
    const ms = d.annotation?.mentions || [];
    const m = ms.find(m => m.id === use.mid);
    const to = ms.find(m => m.id === use.to);
    if (!m || m.start == null) return { quote: m?.quote, to };
    return {
      m, to, quote: d.text.slice(m.start, m.end),
      before: (m.start > 75 ? '…' : '') + d.text.slice(Math.max(0, m.start - 75), m.start),
      after: d.text.slice(m.end, m.end + 75) + (m.end + 75 < d.text.length ? '…' : ''),
    };
  }
</script>

<section class="paper p-4 md:p-5 space-y-3 min-w-0 wrap-anywhere">
  <header>
    <div class="muted text-xs">{owner ? entryName(owner) : scope === 'text' ? 'Text attribute' : scope === 'mention' ? 'Mention type' : 'Relation type'} {attr ? ' / ' + entryName(attr) : ''}</div>
    <h2 class="h4">{entryName(e)}</h2>
    {#if e.name}<code class="muted text-xs">{e.id}</code>{/if}
    {#if e.answer}<div class="muted text-xs">{e.answer} · {e.min}–{e.max ?? '∞'}</div>{/if}
    {#if e.from}<div class="muted text-xs">{e.from.join(', ')} {e.directed ? '→' : '↔'} {e.to.join(', ')}</div>{/if}
  </header>
  <EntryText {e} />
  <div class="flex items-center flex-wrap gap-3 text-sm border-t border-surface-200-800 pt-3">
    <strong>In use · {num(uses.length)}</strong>
    {#if uses.length}
      {#if scope === 'mention'}<a class="anchor" href="#/mentions?{qs(query)}">All mentions</a>{/if}
      {#if !e.answer}<button class="anchor" onclick={() => filterTo(group, [e.id])}>Filter texts</button>{/if}
    {/if}
  </div>
  {#each uses.slice(offset, offset + 4) as use}
    <a class="block border-t border-surface-200-800 pt-2 hover:underline" href={textLink(use.row.id, use.mid)}>
      <span class="text-link text-xs">{use.row.id} ↗</span>
      {#if a}<Answer attr={a.id} ans={use.answers[a.id]} />{/if}
      <div class="font-serif leading-relaxed">
        {#if use.mid != null}
          {#await excerpt(use)}
            …
          {:then x}
            {x.before || ''}<span class="hl" style={hue(x.m ? hueOfMention(x.m) : null)}>{x.quote || use.mid}</span>{x.after || ''}
            {#if use.to}<div>→ {x.to?.quote || use.to}</div>{/if}
          {:catch}
            Could not load this text.
          {/await}
        {:else}
          {use.row.snip}
        {/if}
      </div>
    </a>
  {:else}
    <p class="muted text-sm">No uses in the annotation files.</p>
  {/each}
  {#if uses.length > 4}
    <div class="flex items-center justify-between">
      <button class="tool disabled:opacity-40" disabled={!offset} onclick={() => offset -= 4}>Previous</button>
      <span class="muted text-xs">{offset + 1}–{Math.min(offset + 4, uses.length)}</span>
      <button class="tool disabled:opacity-40" disabled={offset + 4 >= uses.length} onclick={() => offset += 4}>Next</button>
    </div>
  {/if}
</section>
