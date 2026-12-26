import assert from 'node:assert/strict';
import test from 'node:test';
import { chromium } from 'playwright';
import { preview } from 'vite';

const text = 'Wide words make a long marked passage.';
const kind = {
  id: 'setting', answer: 'categories', min: 1, max: 1,
  categories: [
    { id: 'outdoors', definition: 'In the open air.' },
    { id: 'hill', parent: 'outdoors', definition: 'Raised ground.' },
  ],
};
const mention = { id: '1', type: 'place', state: 'located', start: 0, end: text.length, quote: text, answers: { setting: { v: ['hill'] } } };
const data = {
  meta: { name: 'Reports', versions: [], annotated: 2, problems: [], files_with_problems: 0, located: { total: 1, located: 1 } },
  codebook: { attributes: [], relation_types: [], mention_types: [{ id: 'place', name: 'Place', definition: 'A location.', attributes: [kind] }, { id: 'object', definition: 'A find.', attributes: [] }] },
  index: {
    counts: { text_attributes: {}, mention_attributes: {}, mention_types: {} },
    texts: [{ id: 'r1', m: [{ id: '1', t: 'place', a: mention.answers }], a: {} }, { id: 'r2', m: [], a: {} }],
  },
  review: { unused: [{ key: ['mention type', 'object'], name: 'Object' }], recheck: [{ id: 'r2', changes: ['Definition changed'] }] },
  unlocated: [],
  'text/r1': { id: 'r1', text, annotation: { mentions: [mention], answers: {} } },
  'text/r2': { id: 'r2', text: 'Unmarked', annotation: { mentions: [], answers: {} } },
};

async function openViewer(t) {
  const server = await preview({ preview: { host: '127.0.0.1', port: 0 }, logLevel: 'error' });
  t.after(() => server.close());
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 320, height: 700 } });
  page.setDefaultTimeout(4000);
  await page.route('**/api/**', route => route.fulfill({ json: data[route.request().url().split('/api/')[1]] }));
  await page.goto(server.resolvedUrls.local[0]);
  await page.waitForSelector('.hl');
  return page;
}

test('A category links to the passage and its parent counts the same mention', async (t) => {
  const page = await openViewer(t);
  await page.locator('.hl').click();
  await page.locator('.inspector').getByRole('link', { name: 'hill' }).click();
  await page.getByText('Raised ground.').waitFor();
  await page.locator('.branch').filter({ hasText: 'outdoors' }).click();
  await page.getByText('In the open air.').waitFor();
  await page.getByText('In use · 1').waitFor();
  await page.getByText('Filter texts').click();
  await page.getByText('Read these →').click();
  await page.waitForSelector('.hl');
  assert.equal(await page.locator('.pager span.tabular-nums').innerText(), '1 / 1');
});

test('Read, compare entries and review unused entries at phone width', async (t) => {
  const page = await openViewer(t);
  assert.equal(await page.locator('article').count(), 1);
  assert.equal(await page.locator('.caption, .settings').count(), 0);
  await page.getByRole('button', { name: 'Display' }).click();
  await page.getByLabel('Above mentions').selectOption('type');
  assert.equal(await page.locator('.caption').innerText(), 'Place');
  assert.equal(await page.locator('.hl').innerText(), text);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 320);
  await page.getByText('Only texts with mentions').click();
  assert.equal(await page.locator('.pager span.tabular-nums').innerText(), '1 / 1');
  await page.getByText('Only texts with mentions').click();
  await page.getByRole('link', { name: 'Next text' }).click();
  await page.getByText('Unmarked').waitFor();
  await page.getByRole('button', { name: 'Random text' }).click();
  await page.locator('.hl').click();
  await page.locator('.inspector .text-link').click();
  await page.getByText('A location.').waitFor();
  await page.getByLabel('Compare with').selectOption('object');
  await page.getByText('A find.').waitFor();
  assert.equal(await page.locator('.explore section').count(), 2);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 320);
  await page.locator('.explore section .text-link').first().click();
  await page.waitForSelector('.hl.pinned');
  await page.getByRole('link', { name: 'Review' }).click();
  await page.getByText('Definition changed').waitFor();
  await page.getByText('Unused entries', { exact: false }).click();
  await page.getByText('Object ↗').click();
  await page.getByText('A find.').waitFor();
  assert.equal(await page.locator('nav a').count(), 3);
});
