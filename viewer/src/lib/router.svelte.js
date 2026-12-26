// Pages are addressed by the part of the link after #, such as #/text/t1?m=3.

function parse() {
  const [path, query = ''] = location.hash.replace(/^#/, '').split('?');
  const parts = path.split('/').filter(Boolean).map(decodeURIComponent);
  return { view: parts[0] || 'read', parts, q: Object.fromEntries(new URLSearchParams(query)) };
}

export const route = $state(parse());

window.addEventListener('hashchange', () => Object.assign(route, parse()));

export function go(hash) {
  location.hash = hash;
}

/** Change the link without adding a step to the browser's history. */
export function replace(hash) {
  history.replaceState(null, '', hash);
  Object.assign(route, parse());
}
