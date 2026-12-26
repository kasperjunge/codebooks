// Small helpers with no state.

export const NF = 'nothing_fits';
export const UNSURE = 'unsure';

export async function api(path) {
  const r = await fetch('/api/' + path, { cache: 'no-store' });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

export function qs(obj) {
  return Object.entries(obj)
    .filter(([, v]) => v !== '' && v != null && v !== false)
    .map(([k, v]) => encodeURIComponent(k) + '=' + encodeURIComponent(v))
    .join('&');
}

export function load(key, fallback) {
  try {
    const v = JSON.parse(sessionStorage.getItem('codebooks-view.' + key));
    return v ?? fallback;
  } catch {
    return fallback;
  }
}

export function keep(key, value) {
  sessionStorage.setItem('codebooks-view.' + key, JSON.stringify(value));
}

/** An entry and its parents, nearest first. */
export function lineOf(id, up) {
  const out = [];
  while (id && !out.includes(id)) {
    out.push(id);
    id = (up && up[id]) || '';
  }
  return out;
}

export const uniq = (a) => [...new Set(a)];
export const num = (n) => (n ?? 0).toLocaleString('en');
export const plural = (n, word) => `${num(n)} ${word}${n === 1 ? '' : 's'}`;

/** The same order for the same seed. */
export function shuffled(list, seed) {
  const r = list.slice();
  let s = (seed * 2654435761) % 4294967296;
  const rnd = () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;
  for (let i = r.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [r[i], r[j]] = [r[j], r[i]];
  }
  return r;
}

export const byId = (a, b) => a.localeCompare(b, undefined, { numeric: true });

export function textLink(id, mention) {
  return `#/text/${encodeURIComponent(id)}${mention != null ? '?m=' + encodeURIComponent(mention) : ''}`;
}
