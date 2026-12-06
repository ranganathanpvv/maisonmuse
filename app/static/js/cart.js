
/* ==================================================
   MAISON MUSE - SHOPPING CART CONTROLLER
   ================================================== */

(() => {
  'use strict';

  const script = document.currentScript;

  const staticRoot = script
    ? new URL('../', script.src)
    : new URL('/static/', location.origin);

  function init() {

    // ==============================================
    // DOM REFERENCES
    // ==============================================

    const drawer = document.getElementById('cartDrawer');
    const itemsList = document.getElementById('cartItemsList');
    const emptyState = document.getElementById('cartEmptyState');
    const footer = document.getElementById('cartDrawerFooter');
    const cartCount = document.getElementById('cartCount');
    const drawerCount = document.getElementById('drawerCartCount');
    const subtotal = document.getElementById('cartSubtotal');
    const toggleBtn = document.getElementById('cartToggleBtn');

    if (!drawer || !itemsList || !footer) return;

    if (drawer.dataset.cartInitialized === 'true') return;

    drawer.dataset.cartInitialized = 'true';

    const viewCartLink = footer.querySelector('a.btn-secondary');

    const cartRoot = viewCartLink
      ? new URL(viewCartLink.href).pathname.replace(/\/$/, '')
      : '/cart';

    const API = `${cartRoot}/api`;

    let currentCart = null;
    let busy = false;
    let toastTimer;

    const checkoutLink = footer.querySelector('a.btn-primary');

    const originalCheckoutHref =
      checkoutLink?.getAttribute('href');

    // ==============================================
    // PAGE-SPECIFIC STYLES
    // ==============================================

    const style = document.createElement('style');

    style.id = 'mm-cart-styles';

    style.textContent = `
      #cartItemsList {
        display: flex;
        flex-direction: column;
        gap: 16px;
      }

      #cartItemsList .mm-cart-item {
        display: grid;
        grid-template-columns: 78px minmax(0, 1fr);
        gap: 14px;
        padding-bottom: 16px;
        border-bottom: 1px solid var(--border-soft, #eadfda);
      }

      #cartItemsList .mm-cart-image {
        width: 78px;
        height: 94px;
        object-fit: cover;
        border-radius: 8px;
        background: var(--blush, #fbe3e6);
      }

      #cartItemsList .mm-cart-info {
        min-width: 0;
      }

      #cartItemsList .mm-cart-name {
        display: block;
        font-size: .9rem;
        font-weight: 500;
        color: var(--text-primary, #292020);
        overflow-wrap: anywhere;
        margin-bottom: 5px;
      }

      #cartItemsList .mm-cart-price {
        font-size: .85rem;
        color: var(--rose-brown, #684f4f);
      }

      #cartItemsList .mm-cart-controls {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 12px;
      }

      #cartItemsList .mm-cart-quantity {
        display: inline-flex;
        align-items: center;
        border: 1px solid var(--border-soft, #eadfda);
        border-radius: 24px;
        overflow: hidden;
      }

      #cartItemsList .mm-cart-quantity button {
        width: 30px;
        height: 30px;
        border: 0;
        background: transparent;
        color: var(--text-primary, #292020);
        cursor: pointer;
      }

      #cartItemsList .mm-cart-quantity span {
        min-width: 26px;
        text-align: center;
        font-size: .85rem;
      }

      #cartItemsList .mm-cart-remove {
        font-size: .75rem;
        color: var(--text-secondary, #746565);
        text-decoration: underline;
        background: transparent;
        border: 0;
        cursor: pointer;
      }

      #cartItemsList .mm-cart-total {
        margin-top: 8px;
        font-size: .9rem;
        font-weight: 600;
      }

      #cartItemsList .mm-cart-warning {
        color: #a33e3e;
        font-size: .75rem;
        margin-top: 8px;
      }

      #cartItemsList button:disabled {
        opacity: .35;
        cursor: not-allowed;
      }

      #cartDrawerFooter a[aria-disabled="true"] {
        opacity: .45;
        pointer-events: none;
      }

      #mm-cart-toast {
        position: fixed;
        bottom: 24px;
        left: 50%;
        transform: translateX(-50%) translateY(12px);
        width: max-content;
        max-width: calc(100% - 32px);
        padding: 12px 20px;
        border-radius: 10px;
        background: #684f4f;
        color: #fff;
        font-size: .85rem;
        text-align: center;
        box-shadow: 0 6px 24px rgba(0,0,0,.15);
        z-index: 2000;
        opacity: 0;
        visibility: hidden;
        transition: opacity .2s, transform .2s;
        pointer-events: none;
      }

      #mm-cart-toast.visible {
        opacity: 1;
        visibility: visible;
        transform: translateX(-50%) translateY(0);
      }

      #mm-cart-toast.error {
        background: #943f3f;
      }

      @media (max-width: 480px) {
        #cartItemsList .mm-cart-item {
          grid-template-columns: 64px minmax(0, 1fr);
          gap: 10px;
        }

        #cartItemsList .mm-cart-image {
          width: 64px;
          height: 80px;
        }
      }
    `;

    document.head.append(style);

    // ==============================================
    // NOTIFICATION TOAST
    // ==============================================

    const toast = document.createElement('div');

    toast.id = 'mm-cart-toast';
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
    // CURRENCY FORMATTER
    // ==============================================

    function money(value) {

      if (value == null) return '—';

      const amount = Number(value);

      if (!Number.isFinite(amount)) return '—';

      return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0,
        maximumFractionDigits: 2
      }).format(amount);
    }

    // ==============================================
    // DOM ELEMENT HELPER
    // ==============================================

    function element(tag, className, text) {

      const node = document.createElement(tag);

      if (className) node.className = className;

      if (text != null) node.textContent = text;

      return node;
    }

    // ==============================================
    // PRODUCT IMAGE URL
    // ==============================================

    function imageURL(item) {

      const path = item.image_path ||
        (item.image ? `images/products/${item.image}` : '');

      if (!path) return null;

      const cleanPath = String(path)
        .replace(/^\/+/, '')
        .replace(/^static\//, '');

      return new URL(
        cleanPath.split('/')
          .map(encodeURIComponent)
          .join('/'),
        staticRoot
      ).href;
    }

    // ==============================================
    // PRODUCT DETAILS URL
    // ==============================================

    function productURL(slug) {

      if (!slug) return null;

      const prefix = cartRoot.replace(/\/cart$/, '');

      return `${prefix}/products/product/${encodeURIComponent(slug)}`;
    }

    // ==============================================
    // API REQUEST HELPER
    // ==============================================

    async function requestCart(action = '', payload = null) {

      const url = action ? `${API}/${action}` : API;

      const options = {
        method: payload === null ? 'GET' : 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: {
          Accept: 'application/json'
        }
      };

      if (payload !== null) {

        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(payload);
      }

      const response = await fetch(url, options);

      let data;

      try {

        data = await response.json();

      } catch {

        throw new Error(
          'Unable to connect to your shopping bag.'
        );
      }

      // Even failed stock validations may return
      // the latest cart state.

      if (data.cart) {
        renderCart(data.cart);
      }

      if (!response.ok || !data.success) {

        throw new Error(
          data.message || 'Unable to update your shopping bag.'
        );
      }

      return data;
    }

    // ==============================================
    // CREATE CART CONTROL BUTTON
    // ==============================================

    function control(label, action, item, disabled = false) {

      const button = element('button', '', label);

      button.type = 'button';

      button.dataset.mmCartAction = action;
      button.dataset.productId = item.product_id ?? item.id;

      button.disabled = disabled;

      const labels = {
        increase: 'Increase quantity',
        decrease: 'Decrease quantity',
        remove: 'Remove product'
      };

      button.setAttribute(
        'aria-label',
        `${labels[action]}: ${item.name}`
      );

      return button;
    }

    // ==============================================
    // RENDER INDIVIDUAL CART ITEM
    // ==============================================

    function renderItem(item) {

      const row = element('div', 'mm-cart-item');

      const url = productURL(item.slug);
      const src = imageURL(item);

      const imageWrapper = element(url ? 'a' : 'div');

      if (url) imageWrapper.href = url;

      if (src) {

        const image = element('img', 'mm-cart-image');

        image.src = src;
        image.alt = item.name;
        image.loading = 'lazy';

        image.addEventListener('error', () => {

          image.remove();

          imageWrapper.append(
            element('div', 'mm-cart-image')
          );

        }, { once: true });

        imageWrapper.append(image);

      } else {

        imageWrapper.append(
          element('div', 'mm-cart-image')
        );
      }

      const info = element('div', 'mm-cart-info');

      const name = element(
        url ? 'a' : 'div',
        'mm-cart-name',
        item.name
      );

      if (url) name.href = url;

      const price = element(
        'div',
        'mm-cart-price',
        money(item.price)
      );

      const controls = element('div', 'mm-cart-controls');

      const quantityBox = element('div', 'mm-cart-quantity');

      const quantity = Number(item.quantity);
      const maxQuantity = Number(item.max_quantity || 0);

      const minus = control(
        '−',
        'decrease',
        item,
        quantity <= 1
      );

      const quantityLabel = element(
        'span',
        '',
        quantity
      );

      const plus = control(
        '+',
        'increase',
        item,
        quantity >= maxQuantity || !item.in_stock
      );

      quantityBox.append(minus, quantityLabel, plus);

      const remove = control('Remove', 'remove', item);

      remove.className = 'mm-cart-remove';

      controls.append(quantityBox, remove);

      const lineTotal = element(
        'div',
        'mm-cart-total',
        money(item.line_total)
      );

      info.append(name, price, controls, lineTotal);

      if (item.availability_message) {

        info.append(
          element(
            'div',
            'mm-cart-warning',
            item.availability_message
          )
        );
      }

      row.append(imageWrapper, info);

      return row;
    }

    // ==============================================
    // RENDER COMPLETE CART
    // ==============================================

    function renderCart(cart) {

      currentCart = cart;

      const count = Number(cart.cart_count || 0);

      if (cartCount) {
        cartCount.textContent = count;
      }

      if (drawerCount) {
        drawerCount.textContent = count;
      }

      if (subtotal) {
        subtotal.textContent = money(cart.subtotal);
      }

      itemsList.replaceChildren();

      const items = Array.isArray(cart.items)
        ? cart.items
        : [];

      for (const item of items) {

        itemsList.append(renderItem(item));
      }

      if (emptyState) {

        emptyState.style.display = items.length
          ? 'none'
          : 'flex';
      }

      footer.style.display = items.length
        ? 'flex'
        : 'none';

      // Prevent checkout for invalid carts.

      if (checkoutLink) {

        const valid = Boolean(cart.is_valid);

        checkoutLink.setAttribute(
          'aria-disabled',
          String(!valid)
        );

        if (valid && originalCheckoutHref) {

          checkoutLink.setAttribute(
            'href',
            originalCheckoutHref
          );

          checkoutLink.removeAttribute('tabindex');

        } else {

          checkoutLink.removeAttribute('href');
          checkoutLink.setAttribute('tabindex', '-1');
        }
      }

      // Available for future cart page integration.

      document.dispatchEvent(
        new CustomEvent('maisonmuse:cart-updated', {
          detail: cart
        })
      );
    }

    // ==============================================
    // OPEN CART USING EXISTING NAVIGATION
    // ==============================================

    function openCart() {

      if (!drawer.classList.contains('active')) {

        toggleBtn?.click();
      }
    }

    // ==============================================
    // BUSY STATE
    // ==============================================

    function setBusy(value) {

      busy = value;

      drawer.setAttribute('aria-busy', String(value));
    }

    // ==============================================
    // INITIAL CART LOAD
    // ==============================================

    async function refreshCart() {

      if (busy) return;

      setBusy(true);

      try {

        await requestCart();

      } catch (error) {

        notify(error.message, true);

      } finally {

        setBusy(false);
      }
    }

    // ==============================================
    // ADD PRODUCT TO CART
    // ==============================================

    async function addItem(button) {

      if (busy || button.disabled) return;

      const productId = Number(
        button.dataset.productId ||
        button.dataset.id ||
        button.closest('.product-card')?.dataset.productId
      );

      if (!Number.isSafeInteger(productId) || productId <= 0) {

        notify('Invalid product.', true);
        return;
      }

      const isDetailsButton =
        button.id === 'addToCartBtn' ||
        button.classList.contains('add-to-cart-btn');

      const quantity = isDetailsButton
        ? Number(document.getElementById('itemQty')?.value || 1)
        : 1;

      if (!Number.isInteger(quantity) || quantity <= 0) {

        notify('Please select a valid quantity.', true);
        return;
      }

      setBusy(true);

      const originalText = button.textContent;

      button.disabled = true;
      button.textContent = 'Adding…';

      try {

        const data = await requestCart('add', {
          product_id: productId,
          quantity: quantity
        });

        notify(data.message || 'Added to your shopping bag.');

        openCart();

      } catch (error) {

        notify(error.message, true);

      } finally {

        button.textContent = originalText;
        button.disabled = false;

        setBusy(false);
      }
    }

    // ==============================================
    // UPDATE OR REMOVE CART ITEM
    // ==============================================

    async function handleCartControl(button) {

      if (busy || button.disabled || !currentCart) return;

      const action = button.dataset.mmCartAction;

      const productId = Number(button.dataset.productId);

      const item = currentCart.items.find(
        item => Number(item.product_id ?? item.id) === productId
      );

      if (!item) return;

      setBusy(true);

      button.disabled = true;

      try {

        if (action === 'remove') {

          const data = await requestCart('remove', {
            product_id: productId
          });

          notify(data.message);

        } else if (
          action === 'increase' ||
          action === 'decrease'
        ) {

          const quantity = Number(item.quantity) +
            (action === 'increase' ? 1 : -1);

          if (quantity < 1) return;

          if (
            action === 'increase' &&
            quantity > Number(item.max_quantity)
          ) {

            notify('Maximum available quantity reached.', true);
            return;
          }

          await requestCart('update', {
            product_id: productId,
            quantity: quantity
          });
        }

      } catch (error) {

        notify(error.message, true);

      } finally {

        setBusy(false);

        if (currentCart) {
          renderCart(currentCart);
        }
      }
    }

    // ==============================================
    // GLOBAL CLICK DELEGATION
    // ==============================================

    document.addEventListener('click', event => {

      const addButton = event.target.closest(
        '.quick-add-btn, #addToCartBtn, .add-to-cart-btn'
      );

      if (addButton) {

        event.preventDefault();

        addItem(addButton);

        return;
      }

      const cartControl = event.target.closest(
        '[data-mm-cart-action]'
      );

      if (cartControl) {

        event.preventDefault();

        handleCartControl(cartControl);
      }
    });

    // Refresh whenever the existing cart toggle is used.

    toggleBtn?.addEventListener('click', refreshCart);

    // Restore session cart after browser back navigation.

    window.addEventListener('pageshow', event => {

      if (event.persisted) {
        refreshCart();
      }
    });

    // ==============================================
    // INITIALIZE
    // ==============================================

    refreshCart();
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
