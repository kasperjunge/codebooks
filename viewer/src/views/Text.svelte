<script>
  // One text: the passage with its mentions, the answers about the text, and a table of
  // every mention. Click a mark to pin its mention.
  import { untrack } from 'svelte';
  import { NF, UNSURE, num, plural, textLink, uniq } from '../lib/util.js';
  import { S, attrName, getFiltered, hue, hueOfMention, isOpen, loadIndex, typeName } from '../lib/state.svelte.js';
  import { route, replace } from '../lib/router.svelte.js';
  import { getText, forgetTexts } from '../lib/texts.js';
  import { showTip } from '../lib/tip.svelte.js';
  import Answer from '../components/Answer.svelte';
  import Legend from '../components/Legend.svelte';
  import MarkControls from '../components/MarkControls.svelte';
  import MentionCard from '../components/MentionCard.svelte';
  import Passage from '../components/Passage.svelte';

  let { id } = $props();

  let d = $state(null);
  let error = $state('');
  // Fresh from the files each time a text is opened.
  forgetTexts();
  loadIndex();
  untrack(() => getText(id)).then((x) => (d = x), (e) => (error = e.message));

  const pinned = $derived(route.q.m ?? null);
  const ann = $derived(d?.annotation && !d.annotation.error ? d.annotation : null);
  const ms = $derived(ann?.mentions || []);
  const sorted = $derived(ms.slice().sort((a, b) => (a.start ?? 1e9) - (b.start ?? 1e9)));
  const pinnedMentions = $derived(ms.filter((m) => m.id === pinned));
  const unlocated = $derived(ms.filter((m) => m.state !== 'located'));
  const asked = $derived(ann ? uniq([...S.M.text, ...Object.keys(ann.answers)]) : []);

  const list = $derived(getFiltered().texts);
  const pos = $derived(list.findIndex((r) => r.id === id));
  const prev = $derived(list[pos - 1]?.id);
  const next = $derived(list[pos + 1]?.id);

  function pin(mid) {
    replace(textLink(id, pinned === mid ? null : mid));
  }

  function pick(found, el, kind) {
    if (kind === 'click') {
      // several mentions under one mark: step through them
      const ids = found.map((m) => m.id);
      const i = ids.indexOf(pinned);
      pin(i >= 0 && ids.length > 1 ? ids[(i + 1) % ids.length] : ids[0]);
    } else if (matchMedia('(hover: hover)').matches) showTip(el, found);
  }

  // A link to a mention opens the text at it.
  let scrolled = false;
  $effect(() => {
    if (!d || scrolled) return;
    scrolled = true;
    const m = untrack(() => pinned);
    if (m != null) requestAnimationFrame(() => document.querySelector(`.hl[data-m~="${CSS.escape(m)}"]`)?.scrollIntoView({ block: 'center' }));
  });

  const openRow = (m) => m.type === NF || m.type === UNSURE || Object.values(m.answers).some(isOpen);
</script>

<div class="space-y-4">
  <div class="flex flex-wrap items-center gap-2">
    <a class="btn btn-sm preset-tonal" href="#/texts" title="b">← List</a>
    <a class={['btn btn-sm preset-tonal', { 'pointer-events-none': !prev, 'opacity-40': !prev }]} href={prev ? textLink(prev) : null} title="← or k">‹</a>
    <span class="text-sm opacity-70 tabular-nums">{pos >= 0 ? `${num(pos + 1)} / ${num(list.length)}` : 'not in the list'}</span>
    <a class={['btn btn-sm preset-tonal', { 'pointer-events-none': !next, 'opacity-40': !next }]} href={next ? textLink(next) : null} title="→ or j">›</a>
    <h1 class="h4 ml-2 break-all">{id}</h1>
  </div>

  {#if error}
    <div class="card preset-tonal-error p-4">{error}</div>
  {:else if !d}
    <div class="opacity-60">Loading…</div>
  {:else}
    <div class="text-sm opacity-80">
      {#if ann}
        by <b>{ann.by}</b> · codebook version <b title={d.version?.reason || ''}>{ann.version ?? '?'}</b>
        {#if ann.version != null && S.meta.latest != null && ann.version < S.meta.latest}
          <span class="badge preset-filled-warning-500 ml-1">latest is {S.meta.latest}</span>
        {/if}
        {#if d.version}<span class="opacity-60"> · saved {d.version.saved_at}</span>{/if}
      {:else if d.annotation?.error}
        <span class="badge preset-filled-error-500">{d.path} {d.annotation.error}</span>
      {:else}
        <span class="badge preset-tonal-surface">not annotated yet</span>
      {/if}
    </div>

    {#if ann?.problems?.length || unlocated.length}
      <div class="card preset-tonal-error p-3 text-sm space-y-1">
        {#if ann?.problems?.length}
          <div class="font-semibold">{plural(ann.problems.length, 'problem')} <code class="code">codebooks check</code> would report</div>
          <ul class="list-disc pl-5">{#each ann.problems as p}<li>{p}</li>{/each}</ul>
        {/if}
        {#if unlocated.length}
          <div class="font-semibold">{plural(unlocated.length, 'quote')} not found exactly</div>
          <ul class="list-disc pl-5">
            {#each unlocated as m}<li>mention {m.id} “{m.quote}” ({m.state.replace('_', ' ')}{m.places > 1 ? `, ${m.places} places` : ''})</li>{/each}
          </ul>
        {/if}
      </div>
    {/if}

    <div class="grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
      <div class="space-y-4 min-w-0">
        <div class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 md:p-6 space-y-3">
          <div class="flex flex-wrap gap-x-5 gap-y-2"><MarkControls /></div>
          {#if ms.length}<Legend mentions={ms} />{/if}
          <Passage text={d.text} mentions={ms} {pinned} onpick={pick} />
          {#if ann && ann.mentions == null}
            <p class="text-sm opacity-60">Mentions were not looked at.</p>
          {:else if ann && !ms.length}
            <p class="text-sm opacity-60">No mentions.</p>
          {/if}
        </div>

        {#if ms.length}
          <div class="table-wrap card border border-surface-200-800">
            <table class="table text-sm">
              <thead><tr><th>#</th><th>Type</th><th>Quote</th><th>Answers</th></tr></thead>
              <tbody>
                {#each sorted as m (m.id)}
                  <tr
                    class="cursor-pointer {pinned === m.id ? 'preset-tonal-primary' : ''} {openRow(m) ? 'bg-warning-500/5' : ''}"
                    onclick={() => pin(m.id)}
                  >
                    <td class="opacity-60">{m.id}</td>
                    <td>
                      <span class="badge hue-chip" style={hue(hueOfMention(m))}>{typeName(m.type)}</span>
                      {#if m.type_reason}<div class="reason text-xs mt-1">{m.type_reason}</div>{/if}
                    </td>
                    <td class="font-serif">
                      {m.quote}
                      {#if m.state !== 'located'}<span class="badge preset-filled-error-500 text-xs">{m.state.replace('_', ' ')}</span>{/if}
                      {#if m.occurrence != null}<span class="text-xs opacity-60">occurrence {m.occurrence}</span>{/if}
                    </td>
                    <td class="space-y-0.5">
                      {#each Object.entries(m.answers) as [a, ans]}
                        <div><span class="opacity-60">{attrName(a)}</span> <Answer attr={a} {ans} /></div>
                      {/each}
                    </td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        {/if}

        {#if ann?.relations?.length}
          <div class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-2">
            <h2 class="h6">Relations</h2>
            <ul class="text-sm space-y-1">
              {#each ann.relations as r}
                <li>
                  <b>{r.type}</b> {r.from} → {r.to}
                  {#each Object.entries(r.answers) as [a, ans]}<span class="ml-2"><span class="opacity-60">{attrName(a)}</span> <Answer attr={a} {ans} /></span>{/each}
                </li>
              {/each}
            </ul>
          </div>
        {/if}
      </div>

      <aside class="space-y-4 lg:sticky lg:top-20 self-start">
        <div class="card preset-filled-surface-100-900 p-4 space-y-3">
          <h2 class="h6">About the text</h2>
          {#if ann}
            {#each asked as a}
              <div class={['text-sm', { 'text-warning-700-300': isOpen(ann.answers[a]) }]}>
                <div class="opacity-60 text-xs" title={S.M.attrs[a]?.definition || 'Not in codebook.yaml'}>{attrName(a)}</div>
                <Answer attr={a} ans={ann.answers[a]} />
              </div>
            {:else}
              <p class="text-sm opacity-60">The codebook asks nothing about whole texts.</p>
            {/each}
          {/if}
        </div>
        <div class="card preset-filled-surface-100-900 p-4">
          {#if pinnedMentions.length}
            <div class="space-y-3">{#each pinnedMentions as m (m.id)}<MentionCard {m} />{/each}</div>
          {:else}
            <p class="text-sm opacity-60">Click a mark or a row to pin its mention here.</p>
          {/if}
        </div>
      </aside>
    </div>
  {/if}
</div>
