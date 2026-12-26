<script>
  // A text with its mentions marked. Short mentions get a label above their words; long
  // ones get a small label where they start.
  import { NF, UNSURE } from '../lib/util.js';
  import { S, aboveOf, hue, hueOfMention, isOpen } from '../lib/state.svelte.js';
  import { pieces, isWhole } from '../lib/passage.js';

  let { text, mentions = [], labels = true, pinned = null, onpick = null } = $props();

  const parts = $derived(pieces(text, mentions));

  function cls(p) {
    const c = ['hl'];
    if (p.cover.some((m) => m.start === p.start)) c.push('start');
    if (p.cover.some((m) => m.type === NF || m.type === UNSURE)) c.push('left-open');
    else if (p.cover.some((m) => Object.values(m.answers).some(isOpen))) c.push('answer-open');
    if (p.cover.some((m) => m.state !== 'located')) c.push('unlocated');
    if (pinned != null && p.cover.some((m) => m.id === pinned)) c.push('pinned');
    return c.join(' ');
  }

  // Marks inside marks show as lines under the text.
  function style(p) {
    const lines = p.cover
      .slice(1, 4)
      .map((m, k) => {
        const h = hueOfMention(m);
        return `0 ${3 + k * 3}px 0 ${h == null ? 'gray' : `hsl(${h} 65% 45%)`}`;
      });
    return hue(hueOfMention(p.cover[0])) + (lines.length ? `;box-shadow:${lines.join(',')}` : '');
  }

  function pick(e) {
    const el = e.target.closest('[data-m]');
    if (!el || !onpick) return;
    const ids = el.dataset.m.split(' ');
    onpick(mentions.filter((m) => ids.includes(m.id)), el, e.type);
  }
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions, a11y_mouse_events_have_key_events -->
<div class={['passage', { 'labelled': labels && S.above }]} onclick={pick} onmouseover={pick}>{#each parts as p}{#if !p.cover.length}{p.text}{:else if labels && S.above && isWhole(p) && aboveOf(p.cover[0])}<span class="above hue-fg" style={hue(hueOfMention(p.cover[0]))} data-m={p.cover[0].id}><span class="caption">{aboveOf(p.cover[0])}</span><span class={cls(p)} style={style(p)} data-m={p.cover[0].id}>{p.text}</span></span>{:else}{#if labels && S.above}{#each p.starting as m}{#if aboveOf(m)}<span class="above-label hue-fg" style={hue(hueOfMention(m))} data-m={m.id}>{aboveOf(m)}</span>{/if}{/each}{/if}<span class={cls(p)} style={style(p)} data-m={p.cover.map((m) => m.id).join(' ')}>{p.text}</span>{/if}{/each}</div>
