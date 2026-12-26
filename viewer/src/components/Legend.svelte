<script>
  // What each colour means in a set of mentions, with counts.
  import { S, typeName, hue, hueOf, keyLabel, tally } from '../lib/state.svelte.js';

  let { mentions } = $props();
  const counts = $derived(tally(mentions));
  const firstType = $derived(counts[0]?.[0]?.split(':')[0]);
  const common = $derived(S.colourBy === 'kind' && counts.length > 1 &&
    counts.every(([key]) => key?.startsWith(firstType + ':')) ? typeName(firstType) : '');
</script>

<div class="flex flex-wrap gap-x-3 gap-y-1 text-xs">
  {#if common}<strong>{common}</strong>{/if}
  {#each counts as [key, n]}
    <span class="inline-flex items-center gap-1.5">
      <i class="hue-dot inline-block size-3 rounded-sm" style={hue(hueOf(key))}></i>{common ? keyLabel(key).slice(common.length + 3) : keyLabel(key)} <b class="opacity-70">{n}</b>
    </span>
  {/each}
</div>
