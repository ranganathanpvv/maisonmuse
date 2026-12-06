
/* ==================================================
   MAISON MUSE - NAVIGATION CONTROLLER
   ================================================== */

document.addEventListener('DOMContentLoaded', () => {

  // ================================================
  // SEARCH BAR
  // ================================================

  const searchToggleBtn = document.getElementById('searchToggleBtn');
  const closeSearchBtn = document.getElementById('closeSearchBtn');
  const headerSearchBar = document.getElementById('headerSearchBar');
  const searchInput = document.getElementById('searchInput');

  function openSearch() {
    headerSearchBar?.classList.add('active');
    searchToggleBtn?.setAttribute('aria-expanded', 'true');
    searchInput?.focus();
  }

  function closeSearch() {
    headerSearchBar?.classList.remove('active');
    searchToggleBtn?.setAttribute('aria-expanded', 'false');
  }

  searchToggleBtn?.setAttribute('aria-expanded', 'false');

  searchToggleBtn?.addEventListener('click', () => {

    if (headerSearchBar?.classList.contains('active')) {
      closeSearch();
    } else {
      openSearch();
    }

  });

  closeSearchBtn?.addEventListener('click', closeSearch);


  // ================================================
  // CART DRAWER
  // ================================================

  const cartToggleBtn = document.getElementById('cartToggleBtn');
  const closeCartBtn = document.getElementById('closeCartBtn');
  const cartDrawer = document.getElementById('cartDrawer');
  const cartOverlay = document.getElementById('cartOverlay');

  function openCart() {
    closeSearch();
    closeMobileNav();

    cartDrawer?.classList.add('active');
    cartOverlay?.classList.add('active');

    document.body.style.overflow = 'hidden';
  }

  function closeCart() {
    cartDrawer?.classList.remove('active');
    cartOverlay?.classList.remove('active');

    document.body.style.overflow = '';
  }

  cartToggleBtn?.addEventListener('click', openCart);
  closeCartBtn?.addEventListener('click', closeCart);
  cartOverlay?.addEventListener('click', closeCart);


  // ================================================
  // MOBILE NAVIGATION DRAWER
  // ================================================

  const mobileMenuBtn = document.getElementById('mobileMenuBtn');
  const closeMobileNavBtn = document.getElementById('closeMobileNavBtn');
  const mobileNavDrawer = document.getElementById('mobileNavDrawer');
  const mobileNavOverlay = document.getElementById('mobileNavOverlay');

  function openMobileNav() {
    closeSearch();
    closeCart();

    mobileNavDrawer?.classList.add('active');
    mobileNavOverlay?.classList.add('active');

    document.body.style.overflow = 'hidden';
  }

  function closeMobileNav() {
    mobileNavDrawer?.classList.remove('active');
    mobileNavOverlay?.classList.remove('active');

    document.body.style.overflow = '';
  }

  mobileMenuBtn?.addEventListener('click', openMobileNav);
  closeMobileNavBtn?.addEventListener('click', closeMobileNav);
  mobileNavOverlay?.addEventListener('click', closeMobileNav);


  // ================================================
  // KEYBOARD INTERACTIONS
  // ================================================

  document.addEventListener('keydown', (event) => {

    if (event.key === 'Escape') {

      if (cartDrawer?.classList.contains('active')) {
        closeCart();
        cartToggleBtn?.focus();
      }

      else if (mobileNavDrawer?.classList.contains('active')) {
        closeMobileNav();
        mobileMenuBtn?.focus();
      }

      else if (headerSearchBar?.classList.contains('active')) {
        closeSearch();
        searchToggleBtn?.focus();
      }

    }

  });

});
