<script>
  // The two choices for how marks look, shared by Read and a text's page.
  import { S, attrName, isCategorical, setAbove, setColourBy } from '../lib/state.svelte.js';

  const colours = $derived([
    ['kind', 'type, then its first attribute'],
    ['type', 'type'],
    ...S.M.mention.filter(isCategorical).map((a) => [a, attrName(a)]),
  ]);
  const aboves = $derived([['', 'nothing'], ['type', 'type'], ...S.M.mention.map((a) => [a, attrName(a)])]);
</script>

<label class="flex items-center gap-2 text-sm">
  <span class="opacity-70 whitespace-nowrap">Colour by</span>
  <select class="select select-sm w-auto py-1" value={S.colourBy} onchange={(e) => setColourBy(e.currentTarget.value)}>
    {#each colours as [v, l]}<option value={v}>{l}</option>{/each}
  </select>
</label>
<label class="flex items-center gap-2 text-sm">
  <span class="opacity-70 whitespace-nowrap">Above marks</span>
  <select class="select select-sm w-auto py-1" value={S.above} onchange={(e) => setAbove(e.currentTarget.value)}>
    {#each aboves as [v, l]}<option value={v}>{l}</option>{/each}
  </select>
</label>
