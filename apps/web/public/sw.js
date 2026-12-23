// Offline fallback only. Never intercept or cache third-party map tiles.
const CACHE = 'parque-offline-v1'
const FALLBACK = new URL('offline.html', self.registration.scope).href
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.add(FALLBACK)))
  self.skipWaiting()
})
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('parque-offline-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()))
})
self.addEventListener('fetch', event => {
  if (event.request.mode !== 'navigate' || !event.request.url.startsWith(self.registration.scope)) return
  event.respondWith(fetch(event.request).catch(async () => (await caches.match(FALLBACK)) || new Response('Connect to the internet to use parque.', {status: 503})))
})
