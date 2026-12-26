// One floating card at a time, showing the mentions under a mark.

export const tip = $state({ mentions: [], x: 0, y: 0, below: true, open: false });

export function showTip(el, mentions) {
  const r = el.getBoundingClientRect();
  tip.mentions = mentions;
  tip.x = Math.max(8, Math.min(r.left, window.innerWidth - Math.min(420, window.innerWidth - 16) - 8));
  tip.below = r.bottom < window.innerHeight * 0.6;
  tip.y = tip.below ? r.bottom + 6 : window.innerHeight - r.top + 6;
  tip.open = mentions.length > 0;
}

export function hideTip() {
  tip.open = false;
}
