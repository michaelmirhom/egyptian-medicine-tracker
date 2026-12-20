// Minimal service worker: makes the app installable and shows the page shell
// if the network is down. Medicine data (/api/*) is never cached, so prices
// are always live.
const CACHE = 'harby-shell-v10';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['/', '/icon-192.png'])));
  self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  // Never cache pharmacy offers or private administration responses.
  if (req.method !== 'GET' || req.mode !== 'navigate' || new URL(req.url).pathname !== '/') return;
  e.respondWith(fetch(req).then(r => {
    if (r.ok) {
      const copy = r.clone();
      caches.open(CACHE).then(c => c.put('/', copy));
    }
    return r;
  }).catch(() => caches.match('/')));
});
