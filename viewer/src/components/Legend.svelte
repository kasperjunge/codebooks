<script>
  // What each colour means in a set of mentions, with counts.
  import { hue, hueOf, keyLabel, tally } from '../lib/state.svelte.js';

  let { mentions } = $props();
</script>

<div class="flex flex-wrap gap-x-3 gap-y-1 text-xs">
  {#each tally(mentions) as [key, n]}
    <span class="inline-flex items-center gap-1.5">
      <i class="hue-dot inline-block size-3 rounded-sm" style={hue(hueOf(key))}></i>{keyLabel(key)} <b class="opacity-70">{n}</b>
    </span>
  {/each}
</div>
