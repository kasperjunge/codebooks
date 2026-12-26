// What the page knows: the folder, the codebook as lookup tables, the choices made, and
// the filtered list of texts. Views read from `S`; functions here read from it too, so a
// template that calls them updates when it changes.

import { NF, UNSURE, api, byId, keep, lineOf, load, qs, shuffled, uniq } from './util.js';

export const S = $state({
  meta: null,
  book: null,
  M: null,
  idx: null,
  error: '',
  // How marks look
  colourBy: load('colourBy', 'kind'),
  above: load('above', ''),
  // Texts
  filters: load('filters', { sel: {}, q: '', scope: 'all' }),
  searchIds: null,
  listSort: load('listSort', 'id'),
  seed: 1,
});

// The codebook as lookup tables

export function buildModel(book) {
  const M = { types: {}, typeParent: {}, attrs: {}, catParent: {}, cats: {}, text: [], mention: [], relation: [], typeKids: {} };
  if (!book) return M;
  for (const t of book.mention_types) {
    M.types[t.id] = t;
    M.typeParent[t.id] = t.parent || '';
    (M.typeKids[t.parent || ''] ||= []).push(t);
  }
  const add = (a, scope, owner) => {
    M.attrs[a.id] = { ...a, scope, owner };
    M[scope].push(a.id);
    M.catParent[a.id] = {};
    M.cats[a.id] = {};
    for (const c of a.categories) {
      M.catParent[a.id][c.id] = c.parent || '';
      M.cats[a.id][c.id] = c;
    }
  };
  for (const a of book.attributes) add(a, 'text', null);
  for (const t of book.mention_types) for (const a of t.attributes) add(a, 'mention', t.id);
  for (const r of book.relation_types) for (const a of r.attributes) add(a, 'relation', r.id);
  return M;
}

export const typeLine = (t) => (S.M?.types[t] ? lineOf(t, S.M.typeParent) : [t]);

/** The attributes a mention of this type answers: its own and its parents'. */
export function attrsOfType(t) {
  return typeLine(t)
    .slice()
    .reverse()
    .flatMap((id) => (S.M.types[id]?.attributes || []).map((a) => S.M.attrs[a.id]));
}

export function typeName(t) {
  if (t === NF) return 'nothing fits';
  if (t === UNSURE) return 'unsure';
  return S.M?.types[t]?.name || t;
}
export const attrName = (a) => S.M?.attrs[a]?.name || a;
export const catName = (a, c) => S.M?.cats[a]?.[c]?.name || c;
export const entryName = (e) => e.name || e.id;

const SPECIAL = {
  nothing_fits: 'nothing fits',
  unsure: 'unsure',
  empty: 'none',
  answered: 'answered',
  unanswered: 'not looked at',
};
export const isSpecial = (v) => v in SPECIAL;
export const valueLabel = (attr, v) => SPECIAL[v] ?? catName(attr, v);

/** The categories of an attribute in tree order: [category, depth]. */
export function catTree(attr) {
  const a = S.M?.attrs[attr];
  if (!a) return [];
  const kids = {};
  for (const c of a.categories) (kids[c.parent || ''] ||= []).push(c);
  const out = [];
  const walk = (p, d) => {
    for (const c of kids[p] || []) {
      out.push([c, d]);
      walk(c.id, d + 1);
    }
  };
  walk('', 0);
  for (const c of a.categories) if (!out.some(([x]) => x === c)) out.push([c, 0]);
  return out;
}

// Answers. The server sends each as {v: [...]}, {nf: true} or {unsure: reason}.

export const isOpen = (ans) => !!ans && (ans.nf || UNSURE in ans);

/** What an answer counts as in filters: its categories and their parents, or a special. */
export function ansValues(ans, attr) {
  if (ans === undefined) return ['unanswered'];
  if (ans.nf) return [NF];
  if (UNSURE in ans) return [UNSURE];
  if (!ans.v.length) return ['empty'];
  const a = S.M.attrs[attr];
  if (a && a.answer !== 'categories') return ['answered'];
  return uniq(ans.v.flatMap((v) => (typeof v === 'string' ? lineOf(v, S.M.catParent[attr]) : [String(v)])));
}

export const isCategorical = (attr) => S.M?.attrs[attr]?.answer === 'categories';

// Colours. A hue in degrees, or null for grey.

/** A type's first own attribute with categories, in codebook order. */
export function kindAttr(t) {
  const own = (S.M?.types[t]?.attributes || []).filter((a) => a.answer === 'categories');
  return own.length ? own[0].id : null;
}

const BASE = [8, 212, 130, 280, 40, 330, 175, 95];

/** Hues for each mention type, and for each category of its first attribute. */
const palette = $derived.by(() => {
  const P = {};
  if (!S.M || !S.book) return P;
  const used = S.idx?.counts.mention_types || {};
  const usedCats = S.idx?.counts.mention_attributes || {};
  const types = S.book.mention_types.filter((t) => !t.retired || used[t.id]?.mentions);
  const keyed = [];
  for (const t of types) {
    const k = kindAttr(t.id);
    const n = used[t.id]?.mentions || 0;
    const hasKids = types.some((x) => x.parent === t.id);
    if (!n && hasKids && !k) continue; // used only through its subtypes
    const keys = k
      ? catTree(k)
          .filter(([c]) => !c.retired || usedCats[k]?.cats[c.id])
          .map(([c]) => `${t.id}:${c.id}`)
      : [];
    keyed.push([t.id, keys]);
  }
  const span = 360 / Math.max(1, keyed.length);
  keyed.forEach(([t, keys], i) => {
    const h0 = keyed.length <= BASE.length ? BASE[i] : i * span;
    const one = keyed.length === 1;
    const width = one ? 330 : Math.min(span, 70) * 0.9;
    P[t] = h0;
    keys.forEach((key, j) => {
      const off = keys.length > 1 ? (j / (keys.length - (one ? 0 : 1))) * width - (one ? 0 : width / 2) : 0;
      P[key] = (h0 + off + 360) % 360;
    });
  });
  return P;
});

/** Which colour a mention gets, as a key: a type, "type:category", or "attr:value". */
export function colourKey(m) {
  if (m.type === NF || m.type === UNSURE || !S.M.types[m.type]) return null;
  if (S.colourBy === 'type') return m.type;
  if (S.colourBy !== 'kind') {
    const ans = m.answers[S.colourBy];
    if (!ans) return null;
    return 'attr:' + ansValues(ans, S.colourBy)[0];
  }
  for (const t of typeLine(m.type)) {
    const k = kindAttr(t);
    if (k) {
      const ans = m.answers[k];
      if (ans && ans.v && ans.v.length) return `${t}:${ans.v[0]}`;
      return t;
    }
  }
  return m.type;
}

export function hueOf(key) {
  if (key == null) return null;
  if (key.startsWith('attr:')) {
    const v = key.slice(5);
    if (v === UNSURE || v === NF) return null;
    const cats = catTree(S.colourBy).map(([c]) => c.id);
    const i = Math.max(0, cats.indexOf(v));
    return (8 + (i * 360) / Math.max(1, cats.length)) % 360;
  }
  if (key in palette) return palette[key];
  const t = key.split(':')[0];
  if (t in palette) return palette[t];
  let h = 0;
  for (const ch of key) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return h;
}

export function keyLabel(key) {
  if (key == null) return 'no colour';
  if (key.startsWith('attr:')) return valueLabel(S.colourBy, key.slice(5));
  const [t, c] = key.split(':');
  if (!c) return typeName(t);
  return `${typeName(t)} · ${catName(kindAttr(t), c)}`;
}

/** Inline style for an element coloured by a hue. */
export const hue = (h) => (h == null ? '--h:0;--s:0%' : `--h:${Math.round(h)}`);
export const hueOfMention = (m) => hueOf(colourKey(m));

/** The colour of a category in bars and badges: by its top category's place. */
export function catHue(attr, cat) {
  const a = S.M?.attrs[attr];
  if (!a) return null;
  let c = cat;
  while (S.M.catParent[attr]?.[c]) c = S.M.catParent[attr][c];
  const roots = a.categories.filter((x) => !x.retired && (!x.parent || !a.categories.some((y) => y.id === x.parent)));
  const i = roots.findIndex((x) => x.id === c);
  if (i < 0) return null;
  return (210 + (i * 360) / Math.max(roots.length, 1) + (i % 2) * 18) % 360;
}

/** Legend for a set of mentions: [key, count], most first. */
export function tally(mentions) {
  const t = new Map();
  for (const m of mentions) {
    const k = colourKey(m);
    t.set(k, (t.get(k) || 0) + 1);
  }
  return [...t.entries()].sort((a, b) => b[1] - a[1]);
}

/** What to write above a mark: its type, or its answer to the chosen attribute. */
export function aboveOf(m) {
  if (!S.above) return '';
  if (S.above === 'type') return typeName(m.type);
  const ans = m.answers[S.above];
  if (!ans) return '';
  if (ans.nf) return 'nothing fits';
  if (UNSURE in ans) return '?';
  return ans.v.map((v) => (isCategorical(S.above) ? catName(S.above, v) : String(v))).join(', ');
}

export function setColourBy(v) {
  S.colourBy = v;
  keep('colourBy', v);
}
export function setAbove(v) {
  S.above = v;
  keep('above', v);
}

// Loading

export async function start() {
  try {
    const [meta, book] = await Promise.all([api('meta'), api('codebook')]);
    S.meta = meta;
    S.book = book;
    S.M = buildModel(book);
    document.title = `${meta.name} · codebooks view`;
    await loadIndex();
  } catch (e) {
    S.error = e.message;
  }
}

/** Read the texts again: the files may have changed. */
export async function loadIndex() {
  const [meta, idx] = await Promise.all([api('meta'), api('index')]);
  S.meta = meta;
  S.idx = idx;
  if (S.filters.q) await runSearch(S.filters.q);
}

// Filters on the list of texts. A group is one set of chips: values a text (or one of its
// mentions) can have. Mention groups must all hold for the same mention.

const FLAGS = {
  unsure: 'has unsure',
  nothing_fits: 'has nothing fits',
  unlocated: 'quote not located',
  problems: 'has problems',
  missing: 'not annotated',
  no_mentions: 'no mentions',
  not_looked: 'mentions not looked at',
};
export const flagLabel = (v) => FLAGS[v] || v;
export const FLAG_ORDER = Object.keys(FLAGS);

function flagsOf(r) {
  const out = [];
  if (r.missing) out.push('missing');
  if (r.err || r.pr) out.push('problems');
  if (r.bad) out.push('unlocated');
  if (r.a) {
    const relations = r.relations || [];
    const all = [...Object.values(r.a), ...relations.flatMap(x => Object.values(x.answers)), ...r.m.flatMap((m) => Object.values(m.a))];
    if (all.some((a) => UNSURE in a) || relations.some(x => x.type === UNSURE) || r.m.some((m) => m.t === UNSURE)) out.push(UNSURE);
    if (all.some((a) => a.nf) || relations.some(x => x.type === NF) || r.m.some((m) => m.t === NF)) out.push(NF);
    if (!r.looked) out.push('not_looked');
    else if (!r.m.length) out.push('no_mentions');
  }
  return out;
}

const groups = $derived.by(() => {
  if (!S.M || !S.idx) return [];
  const G = [];
  const row = (key, label, vals, section) => G.push({ key, label, vals, section, mention: false });
  row('flags', 'Flags', flagsOf, 'flags');
  const counts = S.idx.counts;
  for (const a of uniq([...S.M.text, ...Object.keys(counts.text_attributes)])) {
    const label = S.M.attrs[a] ? attrName(a) : `${a} (not in codebook.yaml)`;
    row('ta:' + a, label, (r) => (r.a ? ansValues(r.a[a], a) : []), 'text');
  }
  G.push({ key: 'mt', label: 'Mention type', mention: true, section: 'mention', mvals: (m) => typeLine(m.t) });
  for (const a of uniq([...S.M.mention, ...Object.keys(counts.mention_attributes)])) {
    const owner = S.M.attrs[a]?.owner;
    G.push({
      key: 'ma:' + a,
      label: attrName(a),
      owner,
      mention: true,
      section: 'mention',
      mvals: (m) => (!owner || typeLine(m.t).includes(owner) ? (m.a[a] === undefined && !owner ? [] : ansValues(m.a[a], a)) : []),
    });
  }
  if (S.book?.relation_types.length) {
    row('rt', 'Relation type', r => uniq((r.relations || []).map(x => x.type)), 'relation');
    for (const a of S.M.relation) {
      row('ra:' + a, attrName(a), r => uniq((r.relations || [])
        .filter(x => x.type === S.M.attrs[a].owner).flatMap(x => ansValues(x.answers[a], a))), 'relation');
    }
  }
  row('by', 'Annotator', (r) => (r.by ? [r.by] : []), 'other');
  row('v', 'Codebook version', (r) => (r.v != null ? ['v' + r.v] : []), 'other');
  return G;
});

/** Every text's values for every group, worked out once per load. */
const rows = $derived.by(() => {
  if (!S.idx) return [];
  return S.idx.texts.map((r) => {
    const v = {};
    for (const g of groups) if (!g.mention) v[g.key] = g.vals(r);
    const m = (r.m || []).map((x) => {
      const o = {};
      for (const g of groups) if (g.mention) o[g.key] = g.mvals(x);
      return o;
    });
    return { r, v, m };
  });
});

const hits = (vals, sel) => vals.some((v) => sel.includes(v));

/** The texts that pass the filters, and per group how many would pass with each value. */
const filteredState = $derived.by(() => {
  const sel = S.filters.sel;
  const active = groups.filter((g) => sel[g.key]?.length);
  const rowG = active.filter((g) => !g.mention);
  const mG = active.filter((g) => g.mention);
  const counts = {};
  for (const g of groups) counts[g.key] = {};
  const inc = (k, v) => (counts[k][v] = (counts[k][v] || 0) + 1);
  const out = [];
  for (const { r, v, m } of rows) {
    if (S.searchIds && !S.searchIds.has(r.id)) continue;
    const fails = rowG.filter((g) => !hits(v[g.key], sel[g.key]));
    const mOk = !mG.length || m.some((mv) => mG.every((g) => hits(mv[g.key], sel[g.key])));
    if (!fails.length && mOk) out.push(r);
    // Counts show what a click would give: every other filter applied.
    for (const g of groups) {
      if (!g.mention) {
        const others = fails.length - (fails.includes(g) ? 1 : 0) + (mOk ? 0 : 1);
        if (!others) for (const x of v[g.key]) inc(g.key, x);
      } else if (!fails.length) {
        const seen = new Set();
        for (const mv of m) if (mG.every((o) => o === g || hits(mv[o.key], sel[o.key]))) for (const x of mv[g.key]) seen.add(x);
        for (const x of seen) inc(g.key, x);
      }
    }
  }
  return { texts: sortRows(out), counts };
});

function sortRows(list) {
  const by = S.listSort;
  const r = list.slice();
  if (by === 'length') r.sort((a, b) => b.len - a.len);
  else if (by === 'mentions') r.sort((a, b) => (b.m?.length || 0) - (a.m?.length || 0));
  else if (by === 'random') return shuffled(r, S.seed);
  else r.sort((a, b) => byId(a.id, b.id));
  return r;
}

export const filtersOn = () => Object.keys(S.filters.sel).length > 0 || !!S.searchIds;

function saveFilters() {
  keep('filters', $state.snapshot(S.filters));
}

export function toggleValue(key, v) {
  const cur = S.filters.sel[key] || [];
  const next = cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v];
  if (next.length) S.filters.sel[key] = next;
  else delete S.filters.sel[key];
  saveFilters();
}

export function clearFilters() {
  searchSeq++;
  S.filters.sel = {};
  S.filters.q = '';
  S.searchIds = null;
  saveFilters();
}

/** Go to the list with only these values chosen. */
export function filterTo(key, values) {
  searchSeq++;
  S.filters.sel = { [key]: values };
  S.filters.q = '';
  S.searchIds = null;
  saveFilters();
  location.hash = '#/texts';
}

let searchSeq = 0;
export async function runSearch(q) {
  const seq = ++searchSeq;
  S.filters.q = q;
  saveFilters();
  if (!q.trim()) {
    S.searchIds = null;
    return;
  }
  const res = await api('search?' + qs({ q, scope: S.filters.scope }));
  if (seq === searchSeq) S.searchIds = new Set(res.ids);
}

export function setSort(v) {
  S.listSort = v;
  keep('listSort', v);
}

export function problemCount() {
  if (!S.meta) return 0;
  const L = S.meta.located;
  return S.meta.problems.length + S.meta.files_with_problems + (L.total - L.located);
}

// Derived state cannot be exported from a module, so it is read through functions.
export const getGroups = () => groups;
export const getFiltered = () => filteredState;
