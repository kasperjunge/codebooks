<script>
  import { api, num } from '../lib/util.js';
  import { S, buildModel, entryName, loadIndex } from '../lib/state.svelte.js';
  import { route, go } from '../lib/router.svelte.js';
  import { entriesOf, entryLink, nameOf } from '../lib/entries.js';
  import EntryPanel from '../components/EntryPanel.svelte';

  loadIndex();
  const version = $derived(route.q.version || '');
  const versions = $derived(S.meta.versions.slice().reverse());
  let book = $state(null);
  let error = $state('');
  let retired = $state(false);
  let search = $state('');
  let tree = $state();
  let detail = $state();
  $effect(() => {
    let current = true;
    book = null;
    error = '';
    api('codebook' + (version ? '?version=' + encodeURIComponent(version) : '')).then(b => {
      if (current) { book = b; if (!b) error = "Run codebooks status."; }
    }, e => { if (current) error = e.message; });
    return () => current = false;
  });
  const entries = $derived(book ? entriesOf(book, buildModel(book), S.idx.texts) : []);
  const key = $derived(route.q.entry || route.q.type || route.q.attr);
  const visible = $derived(entries.filter(x => retired || !(x.e.retired || x.owner?.retired || x.attr?.retired) || x.key === key));
  const selected = $derived(entries.find(x => x.key === key) || (!key && (visible.find(x => x.uses.length) || visible[0])));
  const compared = $derived(entries.find(x => x.key === route.q.compare && x !== selected));
  const matches = $derived(visible.filter(x => nameOf(x).toLowerCase().includes(search.toLowerCase())));
  const sections = [['mention', 'Mention types'], ['text', 'Text attributes'], ['relation', 'Relation types']];
  $effect(() => {
    if (key && selected && detail) {
      tree?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: 'nearest' });
      detail.scrollIntoView({ block: 'start' });
    }
  });

  function select(entry) {
    go(entryLink(entry.key, compared?.key, version));
    detail?.scrollIntoView();
  }
</script>

<div class="space-y-4 max-w-7xl mx-auto">
  <header class="flex items-center gap-3 flex-wrap">
    <h1 class="h3 mr-auto">Codebook</h1>
    <select aria-label="Version" class="select w-auto max-w-full text-sm" value={version} onchange={e => go(entryLink(null, null, e.currentTarget.value))}>
      <option value="">Draft</option>
      {#each versions as v}<option value={v.number}>Version {v.number} · {v.saved_at.slice(0,10)}</option>{/each}
    </select>
    {#if entries.some(x => x.e.retired)}<label class="text-sm"><input type="checkbox" bind:checked={retired} /> Retired entries</label>{/if}
  </header>
  {#if error}<p>Could not read the codebook. {error}</p>
  {:else if book}
    <details class="text-sm muted">
      <summary class="cursor-pointer">Purpose and versions · Counts across all {num(S.meta.annotated)} annotation files, including subtypes</summary>
      <p class="py-2">{book.purpose}</p>
      {#each versions as v}
        <details><summary>v{v.number} · {v.reason}</summary>
          {#each v.changes as c}<p class="ml-4">{c}</p>{/each}
        </details>
      {/each}
    </details>
    <div class="explore">
      <aside class="paper p-3" bind:this={tree}>
        <input class="input" type="search" placeholder="Find an entry" aria-label="Find an entry" bind:value={search}/>
        {#each sections as [scope, title]}
          {const rows = $derived(matches.filter(x => x.scope === scope))}
          {#if rows.length}
            <h2 class="muted text-xs font-semibold mt-5 mb-2 px-2">{title}</h2>
            {#each rows as row}
              <button aria-current={row === selected ? "true" : undefined} class={['branch', {chosen: row === selected || row === compared}]}
                style:padding-left={8 + row.depth * 14 + 'px'} onclick={() => select(row)}>
                <span class={row.attr ? '' : 'font-semibold'}>{row.depth ? '└ ' : ''}{entryName(row.e)}</span>
                <span class="muted text-xs tabular-nums">{num(row.uses.length)}</span>
              </button>
            {/each}
          {/if}
        {/each}
        {#if !matches.length}<p class="muted p-2">No entries found.</p>{/if}
      </aside>
      <div bind:this={detail} class="min-w-0 space-y-3">
        {#if selected}
          <div class="flex gap-2 items-center">
            <button class="tool back" onclick={() => tree.scrollIntoView()}>↑ Entries</button>
            <select class="select min-w-0 text-sm" aria-label="Compare with" value={compared?.key || ''} onchange={e => go(entryLink(selected.key, e.currentTarget.value, version))}>
              <option value="">Compare with…</option>
              {#each visible.filter(x => x !== selected) as x}<option value={x.key}>{nameOf(x)}</option>{/each}
            </select>
            {#if compared}<button class="tool" onclick={() => go(entryLink(selected.key, null, version))}>Close</button>{/if}
          </div>
          {#if compared}
            <div class="md:hidden flex gap-2 text-sm">
              {#each [selected, compared] as target, i}
                <button class="tool min-w-0 flex-1 bg-surface-100-900" onclick={() => detail.querySelectorAll('section')[i].scrollIntoView()}>
                  <span class="truncate">{entryName(target.e)}</span> ↓
                </button>
              {/each}
            </div>
          {/if}
          <div class={['grid gap-3 items-start', compared && 'md:grid-cols-2']}>
            {#each [selected, compared].filter(Boolean) as entry (entry.key)}
              {#key entry}<EntryPanel {entry} />{/key}
            {/each}
          </div>
        {:else if key}<p>That entry isn’t in this version. Select an entry to continue.</p>{/if}
      </div>
    </div>
  {:else}<p>Reading the codebook…</p>{/if}
</div>

<style>
  .explore > *, .explore :global(section) { scroll-margin-top: 100px; }
  .explore { display: grid; grid-template-columns: minmax(240px, 28%) minmax(0,1fr); gap: 20px; align-items: start; }
  aside { position: sticky; top: 84px; max-height: calc(100dvh - 105px); overflow: auto; }
  .branch { display: flex; justify-content: space-between; gap: 6px; width: 100%; padding: 8px; border-radius: 7px; cursor: pointer; font-size: 14px; text-align: left; overflow-wrap: anywhere; }
  .branch.chosen, .branch:hover { background: var(--tint); color: var(--teal); }
  .back { display: none; }
  @media(max-width: 800px) {
    .explore { display: block; }
    .explore > * { scroll-margin-top: 100px; }
    aside { position: static; max-height: 38dvh; margin-bottom: 14px; }
    .back { display: inline-flex; white-space: nowrap; }
  }
</style>
