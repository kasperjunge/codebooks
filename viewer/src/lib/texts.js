// Whole texts, fetched once each.
import { api } from './util.js';

const cache = new Map();

export function getText(id) {
  if (!cache.has(id)) cache.set(id, api('text/' + encodeURIComponent(id)).catch((e) => (cache.delete(id), Promise.reject(e))));
  return cache.get(id);
}

/** Forget what was fetched, when the files may have changed. */
export function forgetTexts() {
  cache.clear();
}
