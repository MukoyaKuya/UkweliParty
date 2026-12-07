const CACHE_NAME = 'roots-party-v7';
const OFFLINE_URL = '/offline/';
// Never served from Cache Storage: these responses carry CSRF tokens that must
// match the visitor's current cookie, so they must always come from the network.
const NEVER_CACHE = ['/newsletter-form/', '/subscribe/'];
const CORE_ASSETS = [
  '/',
  OFFLINE_URL,
  '/manifest.json',
  '/static/css/output.css?v=20261205-1',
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
          .filter(cacheName => cacheName !== CACHE_NAME)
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

  // Never intercept /media/ uploads/thumbnails or large /static/geojson/ boundaries
  if (url.pathname.startsWith('/media/') || url.pathname.startsWith('/static/geojson/')) return;

  if (NEVER_CACHE.some(path => url.pathname.startsWith(path))) {
    event.respondWith(fetch(event.request));
    return;
  }

  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request)
        .then(response => {
          const responseToCache = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(event.request, responseToCache));
          return response;
        })
        .catch(() => caches.match(event.request)
          .then(cached => cached || caches.match('/') || caches.match(OFFLINE_URL)))
    );
    return;
  }

  if (url.origin === self.location.origin) {
    event.respondWith(
      caches.match(event.request).then(cached => {
        const networkFetch = fetch(event.request)
          .then(response => {
            if (response && response.status === 200) {
              const responseToCache = response.clone();
              caches.open(CACHE_NAME).then(cache => cache.put(event.request, responseToCache));
            }
            return response;
          })
          .catch(() => cached || Response.error());

        return cached || networkFetch;
      })
    );
    return;
  }

  event.respondWith(
    fetch(event.request)
      .then(response => {
        if (response && (response.ok || response.type === 'opaque')) {
          const responseToCache = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(event.request, responseToCache));
        }
        return response;
      })
      .catch(() => caches.match(event.request).then(cached => cached || Response.error()))
  );
});
