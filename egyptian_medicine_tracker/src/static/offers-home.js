'use strict';
(async () => {
  const box = document.getElementById('pharmacy-updates');
  if (!box) return;
  try {
    const response = await fetch('/pharmacy/feed', { cache: 'no-store' });
    if (!response.ok || !response.headers.get('Content-Type')?.includes('application/json')) return;
    const data = await response.json();
    if ((!data.announcement && !data.count) || data.href !== '/pharmacy/') return;
    const notice = box.querySelector('[data-offers-notice]');
    const label = box.querySelector('[data-offers-link]');
    notice.textContent = data.announcement || ''; notice.hidden = !data.announcement;
    label.hidden = !data.count; box.hidden = false;
  } catch (_) { /* keep medicine search usable if the optional offers feed is down */ }
})();
