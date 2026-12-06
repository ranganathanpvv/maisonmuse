
/* MAISON MUSE - Live product search */

(() => {
  function init() {
    const input = document.getElementById('searchInput');
    const bar = document.getElementById('headerSearchBar');
    const form = input?.form;

    if (!input || !bar || !form || document.getElementById('mm-search-results')) return;

    const searchURL = new URL(form.action, location.href);
    const root = searchURL.pathname.replace(/\/search\/?$/, '');

    const script = document.querySelector('script[src*="/js/search.js"]');

    const staticRoot = script
      ? new URL('../', script.src)
      : new URL('/static/', location.origin);

    // ==============================================
    // CREATE SEARCH SUGGESTION PANEL
    // ==============================================

    const panel = document.createElement('div');

    panel.id = 'mm-search-results';
    panel.className = 'container';
    panel.hidden = true;

    panel.style.cssText = `
      padding-top: 8px;
      max-height: min(48vh, 360px);
      overflow-y: auto;
      overscroll-behavior: contain;
    `;

    const status = document.createElement('div');

    status.setAttribute('role', 'status');

    status.style.cssText = `
      font-size: .85rem;
      padding: 8px 0;
      color: var(--text-secondary);
    `;

    const results = document.createElement('div');

    panel.append(status, results);
    bar.append(panel);

    input.setAttribute('aria-controls', panel.id);

    let timer;
    let controller;
    let version = 0;
    let active = -1;
    let links = [];

    // ==============================================
    // CANCEL PREVIOUS REQUEST
    // ==============================================

    function cancel() {
      clearTimeout(timer);
      controller?.abort();
      version++;
    }

    function clear() {
      results.replaceChildren();
      links = [];
      active = -1;
    }

    function hide() {
      cancel();
      clear();
      panel.hidden = true;
      status.textContent = '';
    }

    // ==============================================
    // KEYBOARD HIGHLIGHTING
    // ==============================================

    function highlight(index) {
      active = index;

      links.forEach((link, i) => {
        link.style.background = i === index
          ? 'var(--blush, #fbe3e6)'
          : 'transparent';
      });

      links[index]?.scrollIntoView({
        block: 'nearest'
      });
    }

    // ==============================================
    // RENDER PRODUCT SUGGESTIONS
    // ==============================================

    function render(products, query) {

      clear();

      status.textContent = products.length
        ? 'Matching products'
        : 'No matching products found.';

      for (const product of products) {

        if (!product.slug || !product.name) continue;

        const link = document.createElement('a');

        link.href = `${root}/product/${encodeURIComponent(product.slug)}`;

        link.style.cssText = `
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 9px 6px;
          border-bottom: 1px solid var(--border-soft);
          text-decoration: none;
          color: var(--text-primary);
          border-radius: 4px;
        `;

        // Product thumbnail

        if (product.image_path) {

          const img = document.createElement('img');

          img.src = new URL(
            String(product.image_path)
              .split('/')
              .map(encodeURIComponent)
              .join('/'),
            staticRoot
          ).href;

          img.alt = '';

          img.style.cssText = `
            width: 48px;
            height: 48px;
            object-fit: cover;
            border-radius: 6px;
            flex-shrink: 0;
          `;

          img.addEventListener(
            'error',
            () => img.remove(),
            { once: true }
          );

          link.append(img);
        }

        // Product information

        const info = document.createElement('div');

        info.style.cssText = `
          flex: 1;
          min-width: 0;
          overflow-wrap: anywhere;
        `;

        const name = document.createElement('div');

        name.textContent = product.name;

        const meta = document.createElement('div');

        meta.style.cssText = `
          font-size: .78rem;
          color: var(--text-secondary);
        `;

        meta.textContent = [
          product.category,
          product.in_stock === false
            ? 'Out of stock'
            : ''
        ].filter(Boolean).join(' · ');

        info.append(name, meta);

        // Product price

        const price = document.createElement('span');
        const amount = Number(product.price);

        price.textContent =
          product.price != null && Number.isFinite(amount)
            ? new Intl.NumberFormat('en-IN', {
                style: 'currency',
                currency: 'INR',
                maximumFractionDigits: 2
              }).format(amount)
            : '';

        price.style.cssText = `
          color: var(--rose-brown);
          white-space: nowrap;
          font-size: .9rem;
        `;

        link.append(info, price);

        results.append(link);
        links.push(link);
      }

      // View all search results

      const all = document.createElement('a');

      const url = new URL(searchURL);

      url.searchParams.set('q', query);

      all.href = url.href;
      all.textContent = 'View all search results →';

      all.style.cssText = `
        display: block;
        padding: 12px 6px;
        color: var(--rose-brown);
        font-size: .85rem;
      `;

      results.append(all);
      links.push(all);
    }

    // ==============================================
    // FETCH SEARCH RESULTS FROM API
    // ==============================================

    async function fetchResults(query, token) {

      controller = new AbortController();

      try {

        const url = new URL(
          `${root}/api/search`,
          location.origin
        );

        url.searchParams.set('q', query);
        url.searchParams.set('limit', '6');

        const response = await fetch(url, {
          signal: controller.signal,
          headers: {
            Accept: 'application/json'
          }
        });

        if (!response.ok) {
          throw new Error('Search unavailable');
        }

        const data = await response.json();

        if (
          token !== version ||
          !bar.classList.contains('active')
        ) return;

        if (
          !data.success ||
          !Array.isArray(data.products)
        ) {
          throw new Error('Invalid search response');
        }

        render(data.products, query);

      } catch (error) {

        if (
          error.name === 'AbortError' ||
          token !== version
        ) return;

        status.textContent =
          'Suggestions unavailable. Press Enter to search.';
      }
    }

    // ==============================================
    // DEBOUNCED SEARCH
    // ==============================================

    function schedule() {

      hide();

      const query = input.value.trim();

      if (
        query.length < 2 ||
        !bar.classList.contains('active')
      ) return;

      panel.hidden = false;

      status.textContent = 'Searching…';

      const token = version;

      timer = setTimeout(
        () => fetchResults(query, token),
        300
      );
    }

    // ==============================================
    // INPUT EVENT LISTENERS
    // ==============================================

    input.addEventListener('input', event => {
      if (!event.isComposing) schedule();
    });

    input.addEventListener(
      'compositionend',
      schedule
    );

    input.addEventListener(
      'focus',
      schedule
    );

    // ==============================================
    // KEYBOARD NAVIGATION
    // ==============================================

    input.addEventListener('keydown', event => {

      if (
        event.isComposing ||
        panel.hidden ||
        !links.length
      ) return;

      if (
        event.key === 'ArrowDown' ||
        event.key === 'ArrowUp'
      ) {

        event.preventDefault();

        highlight(
          event.key === 'ArrowDown'
            ? (active + 1) % links.length
            : (
                active <= 0
                  ? links.length - 1
                  : active - 1
              )
        );

      } else if (
        event.key === 'Enter' &&
        active >= 0
      ) {

        event.preventDefault();

        location.assign(links[active].href);
      }
    });

    // ==============================================
    // FORM SUBMISSION
    // ==============================================

    form.addEventListener('submit', hide);

    // ==============================================
    // HANDLE SEARCH BAR CLOSING
    // ==============================================

    new MutationObserver(() => {

      if (!bar.classList.contains('active')) {
        hide();
      }

    }).observe(bar, {
      attributes: true,
      attributeFilter: ['class']
    });

    // ==============================================
    // CLOSE SUGGESTIONS ON OUTSIDE CLICK
    // ==============================================

    document.addEventListener('click', event => {

      if (
        !bar.contains(event.target) &&
        !event.target.closest('#searchToggleBtn')
      ) {
        hide();
      }

    });
  }

  // ================================================
  // INITIALIZE SEARCH CONTROLLER
  // ================================================

  if (document.readyState === 'loading') {

    document.addEventListener(
      'DOMContentLoaded',
      init,
      { once: true }
    );

  } else {

    init();

  }

})();
