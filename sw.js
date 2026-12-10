/*
 * Wordify service worker (#171): offline repeat visits, no backend.
 *
 * Registered from assets/js/app.js on HTTP(S) loads only (never
 * file://). Lives at the site root so its default scope covers the
 * demo page. There is no build step to stamp asset versions, so
 * CACHE_VERSION must be bumped manually whenever precached assets
 * change incompatibly; activation deletes every other cache.
 *
 * Freshness strategy:
 *   - Navigations: network-first, falling back to the cached page
 *     when offline (HTML stays as fresh as the network allows).
 *   - data/words.json: stale-while-revalidate — serve the cached
 *     word list immediately and refresh it in the background, so
 *     the dictionary can lag one visit behind a deploy at worst.
 *   - Static assets (CSS/JS/SVG): cache-first with runtime fill.
 */
const CACHE_VERSION = 'wordify-v1';
const PRECACHE_URLS = [
  './',
  'index.html',
  'assets/css/style.css',
  'assets/js/trie.js',
  'assets/js/wordifier.js',
  'assets/js/app.js',
  'assets/social-card.svg',
  'data/words.json',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_VERSION)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key !== CACHE_VERSION).map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

function isWordListRequest(url) {
  return url.pathname.endsWith('data/words.json');
}

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);

  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          const copy = response.clone();
          caches.open(CACHE_VERSION).then((cache) => cache.put('index.html', copy));
          return response;
        })
        .catch(() => caches.match('index.html'))
    );
    return;
  }

  if (isWordListRequest(url)) {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        const network = fetch(event.request).then((response) => {
          const copy = response.clone();
          caches.open(CACHE_VERSION).then((cache) => cache.put(event.request, copy));
          return response;
        });
        event.waitUntil(network.catch(() => undefined));
        return cached || network;
      })
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((response) => {
        const copy = response.clone();
        caches.open(CACHE_VERSION).then((cache) => cache.put(event.request, copy));
        return response;
      });
    })
  );
});
