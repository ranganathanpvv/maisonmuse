document.addEventListener('DOMContentLoaded', () => {
  // Wishlist Button Handler
  document.querySelectorAll('.wishlist-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      btn.classList.toggle('active');
      const icon = btn.querySelector('svg');
      if (btn.classList.contains('active')) {
        icon.setAttribute('fill', 'currentColor');
      } else {
        icon.setAttribute('fill', 'none');
      }
    });
  });
});