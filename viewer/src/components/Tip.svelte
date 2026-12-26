<script>
  import { tip, hideTip } from '../lib/tip.svelte.js';
  import MentionCard from './MentionCard.svelte';

  function outside(e) {
    if (tip.open && !e.target.closest('[data-m], .tip')) hideTip();
  }
</script>

<svelte:window onscrollcapture={hideTip} onmouseover={outside} onclick={outside} />

{#if tip.open}
  <div
    class="tip card preset-filled-surface-50-950 border border-surface-200-800 shadow-xl p-3 fixed z-50 max-w-[min(420px,calc(100vw-16px))] space-y-3"
    style="left:{tip.x}px;{tip.below ? `top:${tip.y}px` : `bottom:${tip.y}px`}"
  >
    {#each tip.mentions as m (m.id)}<MentionCard {m} />{/each}
  </div>
{/if}
