const CACHE_NAME = 'ukweli-party-v4';
const OFFLINE_URL = '/offline/';
const CORE_ASSETS = [
  OFFLINE_URL,
  '/manifest.json',
  '/static/css/output.css?v=20261214-brand4',
  '/static/css/themes.css?v=20261214-brand4',
  '/static/fonts/oswald-latin.woff2',
  '/static/fonts/oswald-latin-ext.woff2',
  '/static/vendor/htmx/htmx.min.js',
  '/static/vendor/leaflet/leaflet.css',
  '/static/vendor/leaflet/leaflet.js',
  '/static/js/app.js',
  '/static/images/favicon.png',
  '/static/images/logo-192.png',
  '/static/images/logo-512.png'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => Promise.allSettled(
        CORE_ASSETS.map(asset => cache.add(new Request(asset, { cache: 'reload' })))
      ))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(cacheNames => Promise.all(
        cacheNames
          .filter(cacheName => /^(ukweli|roots)[-_]party[-_]/i.test(cacheName) && cacheName !== CACHE_NAME)
          .map(cacheName => caches.delete(cacheName))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);

  // Let the browser handle cross-origin requests (Google Fonts, CDNs, etc.)
  // directly so the service worker's connect-src CSP never blocks them.
  if (url.origin !== self.location.origin) return;

  // Keep personalized HTML, status responses and downloads out of Cache Storage.
  if (event.request.mode === 'navigate') {
    event.respondWith(fetch(event.request, { cache: 'no-cache' }).catch(() => caches.match(OFFLINE_URL)));
    return;
  }
  if (CORE_ASSETS.includes(url.pathname + url.search)) {
    event.respondWith(fetch(event.request).catch(() => caches.match(event.request)));
  }
});
