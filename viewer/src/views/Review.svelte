<script>
  import { S, attrName, loadIndex, problemCount } from '../lib/state.svelte.js';
  import { NF, UNSURE, api, num, textLink } from '../lib/util.js';
  import { entryLink } from '../lib/entries.js';
  import { route } from '../lib/router.svelte.js';
  import { getText } from '../lib/texts.js';
  import Problems from './Problems.svelte';

  let limits = $state({ [NF]: 20, [UNSURE]: 20 });
  let report = $state(null);
  let error = $state('');
  loadIndex();
  api('review').then(r => report = r, e => error = e.message);

  const signals = $derived.by(() => {
    const result = { nothing_fits: [], unsure: [] };
    function collect(id, answers, where, mid, type, reason) {
      if (type === NF || type === UNSURE) result[type].push({ id, where, mid, reason });
      for (const [a, ans] of Object.entries(answers)) {
        const kind = ans.nf ? NF : UNSURE in ans ? UNSURE : null;
        if (kind) result[kind].push({ id, where, mid, a, reason: ans.unsure });
      }
    }
    for (const r of S.idx.texts) {
      if (!r.a) continue;
      collect(r.id, r.a, 'Text');
      for (const m of r.m) collect(r.id, m.a, 'Mention ' + m.id, m.id, m.t, m.why);
      for (const rel of r.relations || []) collect(r.id, rel.answers, 'Relation ' + rel.from + ' → ' + rel.to, rel.from, rel.type, rel.type_reason);
    }
    return result;
  });
  const unusedKey = ([kind, id, attr]) => kind === 'category' ? attr + ':' + id : id;
</script>

<div class="reader mx-auto space-y-4">
  <h1>Review</h1>
  {#each [[NF, 'Nothing fits'], [UNSURE, 'Unsure']] as [kind, title]}
    <details class="paper" open={signals[kind].length > 0 && route.view !== 'problems'}>
      <summary>{title}<span>{num(signals[kind].length)}</span></summary>
      {#each signals[kind].slice(0, limits[kind]) as s}
        <div class="finding">
          <a class="text-link" href={textLink(s.id, s.mid)}>{s.id} ↗</a>
          <span class="muted">{s.where}</span>
          {#if s.a}<a class="anchor" href={entryLink(s.a)}>{attrName(s.a)}</a>{/if}
          {#if s.mid}
            {#await getText(s.id) then d}
              {const mention = $derived(d.annotation?.mentions?.find(m => m.id === s.mid))}
              {#if mention}<a class="font-serif text-base w-full hover:underline line-clamp-3" href={textLink(s.id, s.mid)}>“{mention.quote}”</a>{/if}
            {:catch}
              <span>Could not load the quote.</span>
            {/await}
          {/if}
          {#if s.reason}<p class="w-full">{s.reason}</p>{/if}
        </div>
      {:else}<p>No cases.</p>{/each}
      {#if signals[kind].length > limits[kind]}
        <button class="tool" onclick={() => limits[kind] += 20}>Show more</button>
      {/if}
    </details>
  {/each}
  {#if error}<p>Could not check the folder. {error}</p>
  {:else if !report}<p class="muted">Checking usage and texts to recheck…</p>
  {:else if report.unavailable || report.problems}
    <p class="muted">{report.unavailable || 'Resolve the problems below to check unused entries and texts to recheck.'}</p>
  {:else}
    <details class="paper">
      <summary>Unused entries<span>{num(report.unused.length)}</span></summary>
      {#each report.unused as item}
        <a class="finding anchor" href={entryLink(unusedKey(item.key))}>{item.name} ↗</a>
      {:else}<p>No unused entries among those available to annotators.</p>{/each}
    </details>
    <details class="paper" open={report.recheck.length > 0}>
      <summary>Texts to recheck<span>{num(report.recheck.length)}</span></summary>
      {#each report.recheck as item}
        <div class="finding">
          <a class="text-link" href={textLink(item.id)}>{item.id} ↗</a>
          {#each item.changes as change}<p class="w-full">{change}</p>{/each}
        </div>
      {:else}<p>No texts to recheck.</p>{/each}
    </details>
  {/if}
  <details class="paper" open={route.view === 'problems' || !!report?.problems}>
    <summary>Problems<span>{report?.problems?.length ?? problemCount()}</span></summary>
    {#each report?.problems || [] as problem}<p class="finding">{problem}</p>{/each}
    <Problems />
  </details>
</div>

<style>
  details { padding-inline: 18px; }
  details[open] { padding-bottom: 14px; }
  summary { padding-block: 16px; cursor: pointer; font-weight: 600; }
  summary span { float: right; background: var(--tint); color: var(--teal); padding: 2px 9px; font-size: 13px; border-radius: 8px; }
  .finding { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px; border-top: 1px solid var(--rule); padding: 12px 0; font-size: 14px; overflow-wrap: anywhere; }
</style>
