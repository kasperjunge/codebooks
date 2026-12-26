<script>
  // A mention with its type and every answer.
  import { NF, UNSURE, uniq } from '../lib/util.js';
  import { S, attrName, attrsOfType, hue, hueOfMention, typeName } from '../lib/state.svelte.js';
  import Answer from './Answer.svelte';

  let { m, definition = true } = $props();

  const ids = $derived(uniq([...attrsOfType(m.type).map((a) => a.id), ...Object.keys(m.answers)]));
  const leftOpen = $derived(m.type === NF || m.type === UNSURE);
</script>

<div class="space-y-1.5">
  <div class="flex items-center gap-2">
    <span class={['badge hue-chip', { 'preset-filled-warning-500': leftOpen }]} style={hue(hueOfMention(m))}>{typeName(m.type)}</span>
    <span class="text-xs opacity-60">mention {m.id}</span>
    {#if m.state !== 'located'}<span class="badge preset-filled-error-500 text-xs">{m.state.replace('_', ' ')}</span>{/if}
  </div>
  {#if m.type_reason}<div class="reason text-sm">{m.type_reason}</div>{/if}
  <div class="font-serif">“{m.quote}”</div>
  {#each ids.filter((a) => m.answers[a] !== undefined) as a}
    <div class="text-sm"><a class="anchor" href="#/codebook?attr={encodeURIComponent(a)}">{attrName(a)}</a> <Answer link attr={a} ans={m.answers[a]} /></div>
  {/each}
  {#if definition && S.M.types[m.type]?.definition}
    <div class="text-xs opacity-60 border-t border-surface-200-800 pt-1.5">{S.M.types[m.type].definition}</div>
    <a class="text-link text-sm" href="#/codebook?type={encodeURIComponent(m.type)}">Explore in Codebook →</a>
  {/if}
</div>
