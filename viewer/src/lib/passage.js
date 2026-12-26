// Cut a text into pieces at every mention's start and end, so each piece is covered by
// the same mentions throughout.

/** Pieces of the text: {text, start, end, cover} with the covering mentions, shortest first. */
export function pieces(text, mentions) {
  const ms = mentions.filter((m) => m.start != null);
  if (!ms.length) return [{ text, start: 0, end: text.length, cover: [] }];
  const cuts = new Set([0, text.length]);
  for (const m of ms) {
    cuts.add(m.start);
    cuts.add(m.end);
  }
  const pts = [...cuts].sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i];
    const b = pts[i + 1];
    const cover = ms.filter((m) => m.start <= a && m.end >= b).sort((x, y) => x.end - x.start - (y.end - y.start));
    out.push({
      text: text.slice(a, b),
      start: a,
      end: b,
      cover,
      // mentions that start here, longest first, for labels
      starting: ms.filter((m) => m.start === a).sort((x, y) => y.end - y.start - (x.end - x.start)),
    });
  }
  return out;
}

/** A short mention that is one whole piece gets its label above its words. */
export function isWhole(p) {
  const m = p.cover[0];
  return p.cover.length === 1 && m.start === p.start && m.end === p.end && p.end - p.start <= 40 && !p.text.includes('\n');
}
