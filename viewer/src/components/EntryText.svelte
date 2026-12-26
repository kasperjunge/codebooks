<script>
  // An entry's definition, when to use it, when not, its examples, and why it was retired.
  import { textLink } from '../lib/util.js';

  let { e } = $props();
</script>

<div class="text-sm space-y-1 leading-relaxed">
  {#if e.definition}<div>{e.definition}</div>{/if}
  {#if e.use_when}<div><span class="font-semibold opacity-70">Use when</span> {e.use_when}</div>{/if}
  {#if e.not_when}<div><span class="font-semibold opacity-70">Not when</span> {e.not_when}</div>{/if}
  {#if e.examples?.length}
    <div>
      <span class="font-semibold opacity-70">Examples</span>
      {#each e.examples as x, i}{i ? '; ' : ' '}<a class="anchor" href={textLink(x.text)}>{x.text}</a> <span class="font-serif">“{x.quote}”</span>{/each}
    </div>
  {/if}
  {#if e.retired}
    <div class="text-warning-700-300">
      <span class="font-semibold">Retired</span> {e.retired.reason}{#if e.retired.replaced_by.length} → {e.retired.replaced_by.join(', ')}{/if}
    </div>
  {/if}
</div>
