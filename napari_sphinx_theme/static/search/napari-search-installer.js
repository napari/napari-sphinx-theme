// Opens the unified napari.org search from a host page's own search button.
//
// Load it from <site>/_static/search/, next to napari-sites.json, with:
//   data-site:        this site's name in napari-sites.json (required)
//   data-hook-button: selector for the host's search button or field
//   data-host-search: the host's search page, relative to the site's root, to
//                     open with ?q= if this search can't load (optional)
//
// Any page opens the search by itself when its address has ?search=, so other
// sites can link to a search: https://napari.org/stable/?search=points
//
// The search only loads when first opened, so ordinary page views don't fetch
// every sibling's index. If it can't load, the host's own search takes over.

(function () {
  const PROBE_TIMEOUT_MS = 4000;
  // Short enough to notice, long enough not to flash on a fast connection.
  const LOADING_DELAY_MS = 200;

  // A site searches its own current version, so it must not merge itself. It
  // is matched by name because docs is served from /stable/, /dev/ and version
  // folders such as /0.11.0/.
  function siblingsOf(sites, siteName) {
    return sites.filter((site) => site.name !== siteName);
  }

  async function isBundleReachable(site, baseUrl, fetchFn, timeoutMs) {
    const entryUrl = new URL(`${site.bundlePath}pagefind-entry.json`, baseUrl);
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      // Revalidate, so a cached entry doesn't vouch for a bundle that is gone.
      const response = await fetchFn(entryUrl.href, {
        cache: 'no-cache',
        signal: controller.signal,
      });
      if (!response.ok) return false;
      const entry = JSON.parse(await response.text());
      return Boolean(entry) && typeof entry === 'object';
    } catch {
      return false;
    } finally {
      clearTimeout(timer);
    }
  }

  // Pagefind hangs on "Searching for..." if a merged bundle is missing, so only
  // the bundles that respond are handed to it. Sites can therefore be listed
  // before they opt in, and local builds simply search themselves.
  async function reachableSites(
    sites,
    baseUrl,
    fetchFn = fetch,
    timeoutMs = PROBE_TIMEOUT_MS,
  ) {
    const reachable = await Promise.all(
      sites.map((site) => isBundleReachable(site, baseUrl, fetchFn, timeoutMs)),
    );
    return sites.filter((_, index) => reachable[index]);
  }

  // What results from this site are called in the labels and the filter.
  function labelOf(site) {
    return site.label ?? site.name;
  }

  // The current site's results count for ownSiteBoost (napari-sites.json),
  // so they tend to rank first there. A site's own entry can override the
  // shared value. Siblings keep Pagefind's default of 1.
  function instanceOptions(bundleUrl, config, siteName, siblings) {
    const self = config.sites.find((site) => site.name === siteName);
    return {
      bundlePath: bundleUrl,
      indexWeight: self?.ownSiteBoost ?? config.ownSiteBoost ?? 1,
      mergeFilter: { site: self ? labelOf(self) : siteName },
      mergeIndex: siblings.map((site) => ({
        bundlePath: site.bundlePath,
        mergeFilter: { site: labelOf(site) },
      })),
      excerptLength: 15,
    };
  }

  // Pagefind doesn't expose a result's merged filter values to its templates, so
  // labels come from the result's URL. Doing it in CSS keeps Pagefind's own
  // result markup. Anything not under a sibling's path belongs to this site,
  // whichever version folder it is served from.
  function labelRules(sites, siteName) {
    const link = '.pf-result-title .pf-result-link';
    const self = sites.find((site) => site.name === siteName);
    const rules = [
      `${link}::before { content: ${JSON.stringify(self ? labelOf(self) : siteName)}; }`,
    ];
    for (const site of siblingsOf(sites, siteName)) {
      const root = site.bundlePath.replace(/pagefind\/$/, '');
      const label = JSON.stringify(labelOf(site));
      rules.push(`${link}[href^="${root}"]::before { content: ${label}; }`);
    }
    return rules.join('\n');
  }

  // Plugins aren't merged in: they are community content, and there are more
  // of them than docs pages. The hub's search takes the reader's words instead.
  function pluginSearchUrl(pluginSearch, term) {
    return pluginSearch.url + encodeURIComponent(term);
  }

  function modalContents(hasSiblings, pluginSearch) {
    const filter = hasSiblings
      ? '<pagefind-filter-dropdown filter="site" label="Site"></pagefind-filter-dropdown>'
      : '';
    const plugins = pluginSearch
      ? `<a class="napari-plugin-search" href="${pluginSearchUrl(pluginSearch, '')}">${pluginSearch.label}</a>`
      : '';
    return `
      <pagefind-modal-header>
        <pagefind-input></pagefind-input>
        ${filter}
      </pagefind-modal-header>
      <pagefind-modal-body>
        <pagefind-summary></pagefind-summary>
        <pagefind-results></pagefind-results>
      </pagefind-modal-body>
      <pagefind-modal-footer>
        ${plugins}
        <pagefind-keyboard-hints></pagefind-keyboard-hints>
      </pagefind-modal-footer>`;
  }

  function isSearchShortcut(event) {
    return (
      (event.metaKey || event.ctrlKey) &&
      !event.shiftKey &&
      !event.altKey &&
      event.key?.toLowerCase() === 'k'
    );
  }

  function loadStylesheet(href) {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href;
    document.head.appendChild(link);
  }

  function loadModule(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.type = 'module';
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error(`Failed to load ${src}`));
      document.head.appendChild(script);
    });
  }

  // Checking every sibling can take a few seconds, and the search can't open
  // before that, because Pagefind can't merge more indexes once it has loaded.
  // Styled here because the search's stylesheets aren't loaded yet.
  async function showLoadingDuring(promise) {
    const message = document.createElement('div');
    message.setAttribute('role', 'status');
    message.textContent = 'Loading search…';
    message.style.cssText =
      'position: fixed; top: 10dvh; left: 50%; transform: translateX(-50%);' +
      'z-index: 2000; padding: 0.5em 1em; border: 1px solid; border-radius: 6px;' +
      'background: Canvas; color: CanvasText;';
    const timer = setTimeout(
      () => document.body.appendChild(message),
      LOADING_DELAY_MS,
    );
    try {
      return await promise;
    } finally {
      clearTimeout(timer);
      message.remove();
    }
  }

  async function loadSearch(assetsUrl, bundleUrl, siteName) {
    // Our own bundle can be missing too, and Pagefind hangs on that as well,
    // so the host's search takes over instead.
    const [[own], config] = await Promise.all([
      reachableSites([{ bundlePath: bundleUrl }], window.location.href),
      fetch(`${assetsUrl}napari-sites.json`).then((response) =>
        response.json(),
      ),
    ]);
    if (!own) throw new Error(`No search index at ${bundleUrl}`);

    const siblings = await reachableSites(
      siblingsOf(config.sites, siteName),
      window.location.href,
    );

    // Pagefind declares its defaults on :root too, so our stylesheet has to
    // come second for its --pf-* values to win.
    loadStylesheet(`${bundleUrl}pagefind-component-ui.css`);
    loadStylesheet(`${assetsUrl}napari-search.css`);
    await loadModule(`${bundleUrl}pagefind-component-ui.js`);

    window.PagefindComponents.configureInstance(
      'default',
      instanceOptions(bundleUrl, config, siteName, siblings),
    );
    const labels = document.createElement('style');
    labels.textContent = labelRules(config.sites, siteName);
    document.head.appendChild(labels);

    const modal = document.createElement('pagefind-modal');
    modal.innerHTML = modalContents(siblings.length > 0, config.pluginSearch);
    document.body.appendChild(modal);

    const instance =
      window.PagefindComponents.getInstanceManager().getInstance('default');
    const plugins = modal.querySelector('.napari-plugin-search');
    if (plugins) {
      instance.on('search', (term) => {
        plugins.href = pluginSearchUrl(config.pluginSearch, term ?? '');
      });
    }
    return function open(term) {
      // Before opening: the box ignores a search that arrives while it has focus.
      if (term) instance.triggerSearch(term);
      modal.open();
    };
  }

  function start(script) {
    const { site: siteName, hookButton, hostSearch } = script.dataset;
    if (!siteName) {
      console.error('napari-search-installer: data-site is required');
      return;
    }
    const assetsUrl = new URL('.', script.src).href;
    const siteUrl = new URL('../../', assetsUrl).href;
    const bundleUrl = `${siteUrl}pagefind/`;

    let openPromise = null;
    let failed = false;

    // Without a search page to go to (MyST has none), the host's search needs
    // the reader's own click or shortcut. Nothing intercepts it once ours has
    // failed, so doing it again gets there.
    function replay(event) {
      if (event.type === 'click') {
        event.target.focus?.();
        event.target.click();
        return;
      }
      const { key, code, ctrlKey, metaKey, shiftKey, altKey } = event;
      event.target.dispatchEvent(
        new KeyboardEvent('keydown', {
          key,
          code,
          ctrlKey,
          metaKey,
          shiftKey,
          altKey,
          bubbles: true,
          cancelable: true,
        }),
      );
    }

    function openHostSearch(event, term) {
      if (hostSearch) {
        const query = term ? `?q=${encodeURIComponent(term)}` : '';
        window.location.assign(`${siteUrl}${hostSearch}${query}`);
      } else if (event) {
        replay(event);
      }
    }

    async function openSearch(event, term = '') {
      openPromise ??= showLoadingDuring(
        loadSearch(assetsUrl, bundleUrl, siteName),
      );
      try {
        (await openPromise)(term);
      } catch (error) {
        console.error('napari-search-installer: using host search', error);
        // A search page can be opened again, also after coming back from it:
        // the browser may bring this page back as it was left.
        failed = !hostSearch;
        openHostSearch(event, term);
      }
    }

    function intercept(event, term) {
      // Capture phase, and this script is not deferred so its listeners register
      // first. The host's own handlers (React's included) then never see
      // the event and can't open a second search.
      event.preventDefault();
      event.stopImmediatePropagation();
      openSearch(event, term);
    }

    if (hookButton) {
      document.addEventListener(
        'click',
        (event) => {
          if (!failed && event.target.closest?.(hookButton)) intercept(event);
        },
        true,
      );
      // A reader who tabs to a search field types in it and presses Enter.
      document.addEventListener(
        'submit',
        (event) => {
          if (failed || !event.target.matches?.(hookButton)) return;
          intercept(event, new FormData(event.target).get('q') ?? '');
        },
        true,
      );
    }
    window.addEventListener(
      'keydown',
      (event) => {
        if (!failed && isSearchShortcut(event)) intercept(event);
      },
      true,
    );

    // Not ?q=, which Sphinx's own search script reads on every page.
    const term = new URLSearchParams(window.location.search).get('search');
    if (term) {
      // The script runs in the page's head, before there is a body to add to.
      document.addEventListener('DOMContentLoaded', () =>
        openSearch(null, term),
      );
    }
  }

  if (typeof module === 'object' && module.exports) {
    module.exports = {
      instanceOptions,
      isSearchShortcut,
      labelRules,
      modalContents,
      pluginSearchUrl,
      reachableSites,
      siblingsOf,
    };
  } else {
    start(document.currentScript);
  }
})();
