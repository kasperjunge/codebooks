<script>
  // What `codebooks check` would report, and quotes that could not be found in their text.
  import { api, num, plural, textLink } from '../lib/util.js';
  import { S, loadIndex } from '../lib/state.svelte.js';

  let unlocated = $state([]);
  loadIndex();
  api('unlocated').then((u) => (unlocated = u));

  const L = $derived(S.meta.located);
  const files = $derived(S.idx.texts.filter((r) => r.pr || r.err));
</script>

<div class="max-w-4xl mx-auto space-y-4">
  <h1 class="h3">Problems</h1>

  <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-3">
    <h2 class="h6">Quotes</h2>
    <p class="text-sm">
      <b>{num(L.total)}</b> mentions: {num(L.located)} found, {num(L.missing)} not found, {num(L.ambiguous)} found in several
      places without an <code class="code">occurrence</code>, {num(L.bad_occurrence)} with an <code class="code">occurrence</code> out of range.
    </p>
    {#if unlocated.length}
      <div class="table-wrap">
        <table class="table text-sm">
          <thead><tr><th>Text</th><th>#</th><th>Quote</th><th>Why</th></tr></thead>
          <tbody>
            {#each unlocated as u}
              <tr>
                <td><a class="anchor" href={textLink(u.text, u.mention)}>{u.text}</a></td>
                <td>{u.mention}</td>
                <td class="font-serif">{u.quote}</td>
                <td>{u.state.replace('_', ' ')}{u.places ? ` (${u.places} places)` : ''}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {/if}
  </section>

  <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-2">
    <h2 class="h6">The folder</h2>
    {#if S.meta.problems.length}
      <ul class="list-disc pl-5 text-sm">{#each S.meta.problems as p}<li>{p}</li>{/each}</ul>
    {:else}
      <p class="text-sm opacity-60">Nothing.</p>
    {/if}
  </section>

  <section class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-2">
    <h2 class="h6">
      Annotation files
      <span class="text-xs font-normal opacity-60">
        {S.meta.checked ? 'by the rules of codebooks check, file by file' : 'started with --no-check: only files that cannot be read'}
      </span>
    </h2>
    {#if files.length}
      <ul class="text-sm space-y-0.5">
        {#each files as r}<li><a class="anchor" href={textLink(r.id)}>{r.id}</a> {r.err ? r.err : plural(r.pr, 'problem')}</li>{/each}
      </ul>
    {:else}
      <p class="text-sm opacity-60">None.</p>
    {/if}
  </section>
</div>
