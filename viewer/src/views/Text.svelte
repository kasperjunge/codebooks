<script>
  // One text: the passage with its mentions, the answers about the text, and a table of
  // every mention. Click a mark to pin its mention.
  import { untrack } from 'svelte';
  import { NF, UNSURE, plural, textLink, uniq } from '../lib/util.js';
  import { S, attrName, hue, hueOfMention, isOpen, typeName } from '../lib/state.svelte.js';
  import { route, replace } from '../lib/router.svelte.js';
  import { getText, forgetTexts } from '../lib/texts.js';
  import { hideTip, showTip } from '../lib/tip.svelte.js';
  import Answer from '../components/Answer.svelte';
  import Legend from '../components/Legend.svelte';
  import MentionCard from '../components/MentionCard.svelte';
  import Passage from '../components/Passage.svelte';

  let { id } = $props();

  let d = $state(null);
  let error = $state('');
  // Fresh from the files each time a text is opened.
  forgetTexts();
  window.scrollTo(0, 0);
  untrack(() => getText(id)).then((x) => (d = x), (e) => (error = e.message));

  const pinned = $derived(route.q.m ?? null);
  const ann = $derived(d?.annotation && !d.annotation.error ? d.annotation : null);
  const ms = $derived(ann?.mentions || []);
  const sorted = $derived(ms.slice().sort((a, b) => (a.start ?? 1e9) - (b.start ?? 1e9)));
  const pinnedMentions = $derived(ms.filter((m) => m.id === pinned));
  const unlocated = $derived(ms.filter((m) => m.state !== 'located'));
  const asked = $derived(ann ? uniq([...S.M.text, ...Object.keys(ann.answers)]) : []);

  function pin(mid) {
    hideTip();
    replace(textLink(id, pinned === mid ? null : mid));
  }

  function pick(found, el, kind) {
    if (kind === 'click') {
      // several mentions under one mark: step through them
      const ids = found.map((m) => m.id);
      const i = ids.indexOf(pinned);
      if (el.getBoundingClientRect().bottom > innerHeight * .6) el.scrollIntoView({ block: 'center' });
      pin(i >= 0 && ids.length > 1 ? ids[(i + 1) % ids.length] : ids[0]);
    } else if (!pinned && matchMedia('(hover: hover)').matches) showTip(el, found);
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

<article class="paper sheet space-y-3">
  <header class="flex flex-wrap gap-x-2 gap-y-1 items-center">
    <h1 class="text-link">{id}</h1>
    <span class="muted text-xs">{plural(ms.length, 'mention')}</span>
    {#if ann}<span class="ml-auto muted text-xs">{ann.by} · v{ann.version}
      {#if ann.version < S.meta.latest} · latest v{S.meta.latest}{/if}
    </span>{/if}
  </header>
  {#if error}
    <div class="preset-tonal-error p-4">{error}</div>
  {:else if !d}
    <p>Loading…</p>
  {:else}
    {#if d.annotation?.error}<p>{d.path} {d.annotation.error}</p>
    {:else if !ann}<p class="muted text-sm">Not annotated yet</p>{/if}
    {#if ann?.problems?.length || unlocated.length}
      <div class="card preset-tonal-error p-3 text-sm space-y-1">
        {#if ann?.problems?.length}
          <div class="font-semibold">{plural(ann.problems.length, 'problem')} <code class="code">codebooks status</code> would report</div>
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

    {#if ms.length}<Legend mentions={ms} />{/if}
    <Passage text={d.text} mentions={ms} {pinned} onpick={pick} />
    {#if ann && ann.mentions == null}<p class="muted text-sm">Mentions were not looked at.</p>{/if}
    {#if pinnedMentions.length}
      <aside class="paper inspector">
        <button class="tool float-right" onclick={() => pin(pinned)} aria-label="Close mention">✕</button>
        {#each pinnedMentions as m}<MentionCard {m} />{/each}
      </aside>
    {/if}
    {#if asked.length}
      <footer>
        {#each asked as a}
          <div>
            <a class="muted text-xs hover:underline" href="#/codebook?attr={encodeURIComponent(a)}">{attrName(a)}</a>
            <div><Answer link attr={a} ans={ann.answers[a]} /></div>
          </div>
        {/each}
      </footer>
    {/if}
    {#if ms.length}
      <details>
        <summary class="tool">All mentions ({ms.length})</summary>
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
                        <div><span class="opacity-60">{attrName(a)}</span> <Answer link attr={a} {ans} /></div>
                      {/each}
                    </td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
      </details>
    {/if}

        {#if ann?.relations?.length}
          <div class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 space-y-2">
            <h2 class="h6">Relations</h2>
            <ul class="text-sm space-y-1">
              {#each ann.relations as r}
                <li>
                  <a class="text-link" href="#/codebook?entry={encodeURIComponent(r.type)}">{r.type}</a> {r.from} → {r.to}
                  {#each Object.entries(r.answers) as [a, ans]}<span class="ml-2"><span class="opacity-60">{attrName(a)}</span> <Answer link attr={a} {ans} /></span>{/each}
                </li>
              {/each}
            </ul>
          </div>
        {/if}
    {#if d.version}<p class="muted text-xs">Version {d.version.number} · {d.version.reason}</p>{/if}
  {/if}
</article>

<style>
  .inspector {
    position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
    width: min(94vw, 44rem); max-height: 36dvh; overflow: auto; z-index: 20;
    padding: 16px; border-top: 3px solid var(--teal); box-shadow: 0 6px 32px #0002;
  }
</style>
