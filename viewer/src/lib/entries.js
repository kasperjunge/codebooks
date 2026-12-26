import { entryName } from './state.svelte.js';
import { qs, lineOf } from './util.js';

export function entryLink(key, compare, version) {
  return '#/codebook?' + qs({ entry: key, compare, version });
}

// Keep each use attached to the text and, where possible, the exact mention.
export function entriesOf(book, model, texts) {
  const entries = [];
  function add(scope, e, depth, uses, attr, owner) {
    const key = attr ? attr.id + ':' + e.id : e.id;
    entries.push({ scope, key, e, depth, uses, attr, owner });
  }
  function attributes(scope, attrs, depth, rows, owner) {
    for (const a of attrs) {
      const uses = rows.filter(r => r.answers[a.id] != null);
      add(scope, a, depth, uses, null, owner);
      function categories(parent, d) {
        for (const c of a.categories.filter(c => (c.parent || '') === parent)) {
          const hits = uses.filter(r => r.answers[a.id].v?.some(v => lineOf(v, model.catParent[a.id]).includes(c.id)));
          add(scope, c, d, hits, a, owner);
          categories(c.id, d + 1);
        }
      }
      categories('', depth + 1);
    }
  }
  const mentions = texts.flatMap(r => (r.m || []).map(m => ({
    row: r, mid: m.id, answers: m.a, types: lineOf(m.t, model.typeParent),
  })));
  function types(parent, depth) {
    for (const t of model.typeKids[parent] || []) {
      const uses = mentions.filter(m => m.types.includes(t.id));
      add('mention', t, depth, uses);
      attributes('mention', t.attributes, depth + 1, uses, t);
      types(t.id, depth + 1);
    }
  }
  types('', 0);
  attributes('text', book.attributes, 0, texts.filter(r => r.a).map(row => ({ row, answers: row.a })));
  for (const t of book.relation_types) {
    const uses = texts.flatMap(row => (row.relations || []).filter(r => r.type === t.id)
      .map(r => ({ row, mid: r.from, to: r.to, answers: r.answers })));
    add('relation', t, 0, uses);
    attributes('relation', t.attributes, 1, uses, t);
  }
  return entries;
}

export function nameOf(entry) {
  return [entry.owner, entry.attr, entry.e].filter(Boolean).map(entryName).join(' / ');
}
