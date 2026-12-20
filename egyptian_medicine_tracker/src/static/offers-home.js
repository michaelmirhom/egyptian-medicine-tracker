'use strict';
const adminMenu = document.getElementById('harby-admin-menu');
if (adminMenu) {
  document.addEventListener('click', (event) => {
    if (adminMenu.open && !adminMenu.contains(event.target)) adminMenu.open = false;
  });
  adminMenu.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && adminMenu.open) {
      adminMenu.open = false;
      adminMenu.querySelector('summary').focus();
    }
  });
}
(async () => {
  const section = document.getElementById('harby-offers');
  if (!section) return;
  try {
    const response = await fetch('/pharmacy/feed?cards=1', { cache: 'no-store' });
    if (!response.ok || !response.headers.get('Content-Type')?.includes('application/json')) throw new Error();
    const data = await response.json();
    if (!Array.isArray(data.cards) || data.href !== '/pharmacy/') throw new Error();
    const notice = document.getElementById('pharmacy-updates');
    if (data.announcement) {
      notice.querySelector('[data-offers-notice]').textContent = data.announcement;
      notice.hidden = false;
    }
    const tmpl = document.getElementById('harby-offer-template');
    const fragment = document.createDocumentFragment();
    for (const offer of data.cards) {
      if (typeof offer.detail !== 'string' || !/^\/pharmacy\/offer\/-?\d+$/.test(offer.detail)) continue;
      const item = tmpl.content.cloneNode(true);
      item.querySelector('[data-name]').textContent = offer.name;
      item.querySelector('[data-end]').textContent = offer.end;
      item.querySelector('[data-detail]').href = offer.detail;
      if (typeof offer.price === 'string' && /^\d+\.\d{2}$/.test(offer.price)) {
        item.querySelector('[data-price]').textContent = offer.price;
        item.querySelector('[data-price-block]').hidden = false;
      }
      if (offer.blurb) {
        const text = item.querySelector('[data-description]');
        text.textContent = offer.blurb;
        text.hidden = false;
      }
      if (typeof offer.photo === 'string' && /^\/pharmacy\/photo\/-?\d+\.jpg$/.test(offer.photo)) {
        const image = document.createElement('img');
        image.alt = '';
        image.loading = 'lazy';
        image.src = offer.photo;
        item.firstElementChild.classList.add('has-photo');
        item.firstElementChild.append(image);
      }
      fragment.append(item);
    }
    const grid = document.getElementById('harby-offer-cards');
    grid.append(fragment);
    document.getElementById('harby-offers-empty').hidden = grid.childElementCount > 0;

  } catch (_) {
    document.getElementById('harby-offers-error').hidden = false;
  }
})();
