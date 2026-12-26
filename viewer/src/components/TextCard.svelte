<script>
  // A whole text on the Read page: its answers, a legend, and the marked passage.
  import { uniq, plural, textLink } from '../lib/util.js';
  import { S, attrName } from '../lib/state.svelte.js';
  import { showTip } from '../lib/tip.svelte.js';
  import Answer from './Answer.svelte';
  import Legend from './Legend.svelte';
  import Passage from './Passage.svelte';

  let { d } = $props();

  const ann = $derived(d.annotation && !d.annotation.error ? d.annotation : null);
  const ms = $derived(ann?.mentions || []);
  const asked = $derived(ann ? uniq([...S.M.text, ...Object.keys(ann.answers)]).filter((a) => ann.answers[a] !== undefined) : []);
</script>

<article class="card preset-filled-surface-50-950 border border-surface-200-800 p-4 md:p-6 space-y-3">
  <header class="flex flex-wrap items-baseline gap-x-3 gap-y-1">
    <a href={textLink(d.id)} class="font-semibold anchor">{d.id}</a>
    <span class="text-xs opacity-60">{ms.length ? plural(ms.length, 'mention') : 'no mentions'}</span>
    {#if ann?.by}<span class="text-xs opacity-60">by {ann.by}, version {ann.version ?? '?'}</span>{/if}
  </header>
  {#if asked.length}
    <div class="flex flex-wrap gap-x-4 gap-y-1.5">
      {#each asked as a}
        <span class="text-sm"><span class="opacity-60">{attrName(a)}</span> <Answer attr={a} ans={ann.answers[a]} /></span>
      {/each}
    </div>
  {/if}
  {#if ms.length}<Legend mentions={ms} />{/if}
  <Passage text={d.text} mentions={ms} onpick={(found, el, kind) => kind === 'click' || matchMedia('(hover: hover)').matches ? showTip(el, found) : null} />
</article>
