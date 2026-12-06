
/* ==================================================
   MAISON MUSE - WISHLIST CONTROLLER
   ================================================== */

(() => {
  'use strict';

  function init() {

    const wishlistCount =
      document.getElementById('wishlistCount');

    const wishlistLink =
      wishlistCount?.closest('a');

    if (!wishlistLink) return;

    if (document.body.dataset.wishlistInitialized === 'true') {
      return;
    }

    document.body.dataset.wishlistInitialized = 'true';

    const wishlistRoot = new URL(wishlistLink.href)
      .pathname.replace(/\/$/, '');

    const API = `${wishlistRoot}/api`;

    const BUTTON_SELECTOR =
      '.wishlist-btn, [data-mm-wishlist-action]';

    let savedIds = new Set();
    let currentWishlist = null;
    let busy = false;
    let toastTimer;

    // ==============================================
    // SCOPED WISHLIST STYLES
    // ==============================================

    const style = document.createElement('style');

    style.id = 'mm-wishlist-styles';

    style.textContent = `
      .wishlist-btn svg,
      .mm-details-wishlist svg {
        transition: fill .2s ease, color .2s ease;
      }

      .wishlist-btn.mm-wishlisted {
        color: #B76E79;
      }

      .wishlist-btn.mm-wishlisted svg,
      .mm-details-wishlist.mm-wishlisted svg {
        fill: #B76E79;
        stroke: #B76E79;
      }

      .wishlist-btn:disabled,
      .mm-details-wishlist:disabled {
        opacity: .65;
        cursor: wait;
      }

      .mm-details-wishlist {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        width: 100%;
        padding: 14px 20px;
        margin-top: 12px;
        border: 1px solid #DCC5C5;
        border-radius: 8px;
        background: transparent;
        color: #684F4F;
        font: inherit;
        font-size: .85rem;
        cursor: pointer;
        transition: background .2s ease;
      }

      .mm-details-wishlist:hover {
        background: #FFF3F4;
      }

      .mm-details-wishlist.mm-wishlisted {
        background: #FFF3F4;
        border-color: #B76E79;
        color: #B76E79;
      }

      .mm-details-wishlist svg {
        width: 18px;
        height: 18px;
        flex-shrink: 0;
      }

      #mm-wishlist-toast {
        position: fixed;
        bottom: 24px;
        left: 50%;
        transform: translateX(-50%) translateY(12px);
        width: max-content;
        max-width: calc(100% - 32px);
        padding: 12px 20px;
        border-radius: 10px;
        background: #684F4F;
        color: #FFFFFF;
        font-size: .85rem;
        text-align: center;
        box-shadow: 0 6px 24px rgba(0,0,0,.15);
        z-index: 2001;
        opacity: 0;
        visibility: hidden;
        pointer-events: none;
        transition: opacity .2s, transform .2s;
      }

      #mm-wishlist-toast.visible {
        opacity: 1;
        visibility: visible;
        transform: translateX(-50%) translateY(0);
      }

      #mm-wishlist-toast.error {
        background: #943F3F;
      }
    `;

    document.head.append(style);

    // ==============================================
    // NOTIFICATION TOAST
    // ==============================================

    const toast = document.createElement('div');

    toast.id = 'mm-wishlist-toast';
    toast.setAttribute('role', 'status');
    toast.setAttribute('aria-live', 'polite');

    document.body.append(toast);

    function notify(message, isError = false) {

      clearTimeout(toastTimer);

      toast.textContent = message;

      toast.classList.toggle('error', isError);
      toast.classList.add('visible');

      toastTimer = setTimeout(() => {

        toast.classList.remove('visible');

      }, 3500);
    }

    // ==============================================
    // VALIDATE PRODUCT ID
    // ==============================================

    function getProductId(button) {

      const value =
        button.dataset.productId ||
        button.dataset.id ||
        button.closest('.product-card')?.dataset.productId;

      const productId = Number(value);

      if (
        !Number.isSafeInteger(productId) ||
        productId <= 0
      ) {
        return null;
      }

      return productId;
    }

    // ==============================================
    // CREATE HEART ICON
    // ==============================================

    function createHeart() {

      const ns = 'http://www.w3.org/2000/svg';

      const svg = document.createElementNS(ns, 'svg');

      svg.setAttribute('viewBox', '0 0 24 24');
      svg.setAttribute('width', '18');
      svg.setAttribute('height', '18');
      svg.setAttribute('fill', 'none');
      svg.setAttribute('stroke', 'currentColor');
      svg.setAttribute('stroke-width', '1.8');
      svg.setAttribute('stroke-linecap', 'round');
      svg.setAttribute('stroke-linejoin', 'round');
      svg.setAttribute('aria-hidden', 'true');

      const path = document.createElementNS(ns, 'path');

      path.setAttribute(
        'd',
        'M20.84 4.61a5.5 5.5 0 0 0-7.78 0' +
        'L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78' +
        'l1.06 1.06L12 21.23l7.78-7.78' +
        '1.06-1.06a5.5 5.5 0 0 0 0-7.78Z'
      );

      svg.append(path);

      return svg;
    }

    // ==============================================
    // PRODUCT DETAILS WISHLIST BUTTON
    // ==============================================

    function installDetailsButton() {

      const addToCart =
        document.getElementById('addToCartBtn');

      if (!addToCart) return;

      if (
        document.getElementById('mmDetailsWishlistBtn')
      ) {
        return;
      }

      const actions = addToCart.closest(
        '.product-actions-wrap'
      );

      if (!actions) return;

      const productId = getProductId(addToCart);

      if (!productId) return;

      const button = document.createElement('button');

      button.type = 'button';

      button.id = 'mmDetailsWishlistBtn';

      button.className = 'mm-details-wishlist';

      button.dataset.mmWishlistAction = 'toggle';

      button.dataset.productId = String(productId);

      button.setAttribute('aria-pressed', 'false');

      const label = document.createElement('span');

      label.className = 'mm-wishlist-label';

      label.textContent = 'Add to Wishlist';

      button.append(createHeart(), label);

      actions.insertAdjacentElement(
        'afterend',
        button
      );
    }

    // ==============================================
    // SYNCHRONIZE HEART BUTTONS
    // ==============================================

    function syncButtons() {

      document.querySelectorAll(BUTTON_SELECTOR)
        .forEach(button => {

          const productId = getProductId(button);

          if (!productId) return;

          const isSaved = savedIds.has(productId);

          button.classList.toggle(
            'mm-wishlisted',
            isSaved
          );

          button.setAttribute(
            'aria-pressed',
            String(isSaved)
          );

          const label = isSaved
            ? 'Remove from Wishlist'
            : 'Add to Wishlist';

          button.setAttribute('aria-label', label);

          button.setAttribute('title', label);

          const textLabel = button.querySelector(
            '.mm-wishlist-label'
          );

          if (textLabel) {

            textLabel.textContent = isSaved
              ? 'Saved to Wishlist'
              : 'Add to Wishlist';
          }

        });
    }

    // ==============================================
    // RENDER WISHLIST STATE
    // ==============================================

    function renderWishlist(wishlist) {

      if (!wishlist) return;

      currentWishlist = wishlist;

      const ids = Array.isArray(wishlist.product_ids)
        ? wishlist.product_ids
        : [];

      savedIds = new Set(
        ids.map(Number).filter(
          id => Number.isSafeInteger(id) && id > 0
        )
      );

      wishlistCount.textContent =
        wishlist.wishlist_count ?? savedIds.size;

      syncButtons();

      // Used by the future dynamic wishlist page.

      document.dispatchEvent(
        new CustomEvent('maisonmuse:wishlist-updated', {
          detail: wishlist
        })
      );

      // Synchronize any product cards created by
      // the wishlist page's event listener.

      syncButtons();
    }

    // ==============================================
    // WISHLIST API REQUEST
    // ==============================================

    async function requestWishlist(
      action = '',
      payload = null
    ) {

      const url = action
        ? `${API}/${action}`
        : API;

      const options = {
        method: payload === null ? 'GET' : 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: {
          Accept: 'application/json'
        }
      };

      if (payload !== null) {

        options.headers['Content-Type'] =
          'application/json';

        options.body = JSON.stringify(payload);
      }

      const response = await fetch(url, options);

      let data;

      try {

        data = await response.json();

      } catch {

        throw new Error(
          'Unable to connect to your wishlist.'
        );
      }

      if (data.wishlist) {

        renderWishlist(data.wishlist);
      }

      if (!response.ok || !data.success) {

        throw new Error(
          data.message ||
          'Unable to update your wishlist.'
        );
      }

      return data;
    }

    // ==============================================
    // REFRESH WISHLIST FROM SERVER
    // ==============================================

    async function refreshWishlist() {

      if (busy) return;

      busy = true;

      try {

        await requestWishlist();

      } catch (error) {

        notify(error.message, true);

      } finally {

        busy = false;
      }
    }

    // ==============================================
    // HANDLE WISHLIST PRODUCT ACTION
    // ==============================================

    async function handleAction(button) {

      if (busy || button.disabled) return;

      const action =
        button.dataset.mmWishlistAction || 'toggle';

      if (
        !['toggle', 'add', 'remove', 'clear']
          .includes(action)
      ) {
        return;
      }

      const productId = action === 'clear'
        ? null
        : getProductId(button);

      if (action !== 'clear' && !productId) {

        notify('Invalid product.', true);
        return;
      }

      busy = true;

      button.disabled = true;

      button.setAttribute('aria-busy', 'true');

      try {

        const payload = action === 'clear'
          ? {}
          : { product_id: productId };

        const data = await requestWishlist(
          action,
          payload
        );

        notify(
          data.message || 'Wishlist updated.'
        );

      } catch (error) {

        notify(error.message, true);

      } finally {

        button.disabled = false;

        button.removeAttribute('aria-busy');

        busy = false;

        syncButtons();
      }
    }

    // ==============================================
    // GLOBAL CLICK DELEGATION
    // ==============================================

    document.addEventListener('click', event => {

      const button = event.target.closest(
        BUTTON_SELECTOR
      );

      if (!button) return;

      event.preventDefault();

      handleAction(button);
    });

    // ==============================================
    // RESTORE WISHLIST AFTER BROWSER BACK
    // ==============================================

    window.addEventListener('pageshow', event => {

      if (event.persisted) {

        refreshWishlist();
      }
    });

    // Refresh after returning to this browser tab.

    document.addEventListener(
      'visibilitychange',
      () => {

        if (document.visibilityState === 'visible') {

          refreshWishlist();
        }
      }
    );

    // ==============================================
    // INITIALIZE WISHLIST
    // ==============================================

    installDetailsButton();

    refreshWishlist();
  }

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
