<script>
  // One answer: categories as badges, other values as text, or a left-open signal.
  import { UNSURE } from '../lib/util.js';
  import { S, catHue, catName, hue, isCategorical } from '../lib/state.svelte.js';

  let { attr, ans, reason = true, link = false } = $props();
</script>

{#if ans === undefined}
  <span class="badge preset-tonal-surface opacity-70">not looked at</span>
{:else if ans.nf}
  <span class="badge preset-filled-error-500">nothing fits</span>
{:else if UNSURE in ans}
  <span class="badge preset-filled-warning-500">unsure</span>
  {#if reason && ans.unsure}<span class="reason text-sm"> {ans.unsure}</span>{/if}
{:else if !ans.v.length}
  <span class="badge preset-tonal-surface">none</span>
{:else if isCategorical(attr)}
  {#each ans.v as v}
    <svelte:element this={link ? 'a' : 'span'} href={link ? '#/codebook?entry=' + encodeURIComponent(attr + ':' + v) : undefined} class="badge hue-chip" style={hue(catHue(attr, v))} title={S.M.cats[attr]?.[v]?.definition || ''}>{catName(attr, v)}</svelte:element>
    {' '}
  {/each}
{:else}
  <span class="font-mono text-sm">{ans.v.join(', ')}</span>
{/if}
