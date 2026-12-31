// Run with: node --test tests/
const assert = require('node:assert/strict');
const { test } = require('node:test');

const {
  instanceOptions,
  isSearchShortcut,
  labelRules,
  modalContents,
  pluginSearchUrl,
  reachableSites,
  siblingsOf,
} = require('../napari_sphinx_theme/static/search/napari-search-installer.js');
const config = require('../napari_sphinx_theme/static/search/napari-sites.json');
const { sites } = config;

const BASE_URL = 'https://napari.org/0.11.0/index.html';
const docs = { name: 'docs', bundlePath: '/stable/pagefind/' };
const workshops = { name: 'workshops', bundlePath: '/workshops/pagefind/' };
const missing = { name: 'missing', bundlePath: '/missing/pagefind/' };

function respond(body, ok = true) {
  return { ok, text: async () => body };
}

test('the merge list has unique names and absolute bundle paths', () => {
  const names = sites.map((site) => site.name);
  assert.equal(new Set(names).size, names.length);
  for (const site of sites) {
    assert.match(site.bundlePath, /^\/.+\/pagefind\/$/);
  }
});

test('a site does not merge itself, whichever URL it is served from', () => {
  assert.deepEqual(siblingsOf([docs, workshops], 'docs'), [workshops]);
});

test('only reachable bundles are kept', async () => {
  const fetchFn = async (url) =>
    url.includes('/workshops/')
      ? respond('{"version":"1.6.0"}')
      : respond('not found', false);
  assert.deepEqual(await reachableSites([workshops, missing], BASE_URL, fetchFn), [
    workshops,
  ]);
});

test('bundles are looked up at the site root', async () => {
  const urls = [];
  const fetchFn = async (url) => {
    urls.push(url);
    return respond('{}');
  };
  await reachableSites([workshops], BASE_URL, fetchFn);
  assert.deepEqual(urls, [
    'https://napari.org/workshops/pagefind/pagefind-entry.json',
  ]);
});

test('the check revalidates instead of trusting a cached entry', async () => {
  let options;
  const fetchFn = async (_, init) => {
    options = init;
    return respond('{}');
  };
  await reachableSites([workshops], BASE_URL, fetchFn);
  assert.equal(options.cache, 'no-cache');
});

test('a 200 HTML page does not count as a bundle', async () => {
  const fetchFn = async () => respond('<!DOCTYPE html>');
  assert.deepEqual(await reachableSites([workshops], BASE_URL, fetchFn), []);
});

test('a network error drops only that bundle', async () => {
  const fetchFn = async (url) => {
    if (url.includes('/missing/')) throw new TypeError('network down');
    return respond('{}');
  };
  assert.deepEqual(await reachableSites([missing, workshops], BASE_URL, fetchFn), [
    workshops,
  ]);
});

test('a bundle that never responds is dropped after the timeout', async () => {
  const fetchFn = (_, { signal }) =>
    new Promise((_resolve, reject) => {
      signal.addEventListener('abort', () => reject(new Error('aborted')));
    });
  assert.deepEqual(await reachableSites([workshops], BASE_URL, fetchFn, 5), []);
});

test('siblings reach Pagefind as merged indexes', () => {
  const options = instanceOptions(
    'https://napari.org/dev/pagefind/',
    { sites: [docs, workshops] },
    'docs',
    [workshops],
  );
  assert.deepEqual(options.mergeIndex, [
    {
      bundlePath: '/workshops/pagefind/',
      mergeFilter: { site: 'workshops' },
    },
  ]);
});

test('the current site gets the own-site boost', () => {
  const boosted = { ownSiteBoost: 1.5, sites: [docs] };
  assert.equal(instanceOptions('', boosted, 'docs', []).indexWeight, 1.5);
  assert.equal(instanceOptions('', { sites: [docs] }, 'docs', []).indexWeight, 1);
});

test('each site reaches Pagefind with a filter value', () => {
  const labelled = [
    { ...docs, label: 'Docs' },
    { ...workshops, label: 'Workshops' },
  ];
  const options = instanceOptions('', { sites: labelled }, 'docs', [labelled[1]]);
  assert.deepEqual(options.mergeFilter, { site: 'Docs' });
  assert.deepEqual(options.mergeIndex[0].mergeFilter, { site: 'Workshops' });
});

test('labels default to this site, with siblings matched by path', () => {
  const rules = labelRules(
    [
      { ...docs, label: 'Docs' },
      { ...workshops, label: 'Workshops' },
    ],
    'docs',
  ).split('\n');
  assert.equal(rules.length, 2);
  assert.match(rules[0], /\.pf-result-link::before \{ content: "Docs"; \}/);
  assert.match(
    rules[1],
    /\[href\^="\/workshops\/"\]::before \{ content: "Workshops"; \}/,
  );
});

test('the filter is only offered when there are siblings', () => {
  assert.match(modalContents(true), /pagefind-filter-dropdown filter="site"/);
  assert.doesNotMatch(modalContents(false), /pagefind-filter-dropdown/);
  assert.match(modalContents(false), /pagefind-results/);
});

test("the hub's search gets the reader's words", () => {
  const { pluginSearch } = config;
  assert.equal(
    pluginSearchUrl(pluginSearch, 'cell & nuclei'),
    'https://napari-hub.org/?q=cell%20%26%20nuclei',
  );
  assert.match(modalContents(false, pluginSearch), /napari-hub\.org/);
  assert.doesNotMatch(modalContents(false), /napari-hub\.org/);
});

test('every listed site has a label', () => {
  for (const site of sites) assert.ok(site.label, site.name);
});

test("a site's own boost overrides the shared one", () => {
  const lowered = {
    ownSiteBoost: 1.5,
    sites: [{ ...docs, ownSiteBoost: 0.8 }, workshops],
  };
  assert.equal(instanceOptions('', lowered, 'docs', []).indexWeight, 0.8);
  assert.equal(instanceOptions('', lowered, 'workshops', []).indexWeight, 1.5);
});

test('the shared own-site boost never lowers the current site', () => {
  assert.ok(config.ownSiteBoost >= 1);
});

test('Ctrl+K and Cmd+K open search, other combinations do not', () => {
  const key = (props) => ({
    metaKey: false,
    ctrlKey: false,
    shiftKey: false,
    altKey: false,
    key: 'k',
    ...props,
  });
  assert.ok(isSearchShortcut(key({ ctrlKey: true })));
  assert.ok(isSearchShortcut(key({ metaKey: true, key: 'K' })));
  assert.ok(!isSearchShortcut(key({})));
  assert.ok(!isSearchShortcut(key({ ctrlKey: true, shiftKey: true })));
  assert.ok(!isSearchShortcut(key({ ctrlKey: true, key: 'j' })));
  // Chrome's autofill sends keydown events with no key.
  assert.ok(!isSearchShortcut(key({ ctrlKey: true, key: undefined })));
});
