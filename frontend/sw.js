/* Lingora AI offline shell cache. API responses and personal data are never cached. */
const CACHE = "lingora-shell-v1";
const SHELL = ["/", "/index.html", "/manifest.webmanifest", "/icon.svg", "/css/tokens.css", "/css/app.css", "/js/store.js", "/js/api.js", "/js/ui.js", "/js/mascot.js", "/js/pages/onboarding.js", "/js/pages/auth.js", "/js/pages/home.js", "/js/pages/learn.js", "/js/pages/lesson.js", "/js/pages/practice.js", "/js/pages/panda.js", "/js/pages/global.js", "/js/pages/wallet.js", "/js/pages/profile.js", "/js/pages/more.js", "/js/pages/community.js", "/js/pages/career.js", "/js/pages/ads.js", "/js/pages/admin.js", "/js/app.js"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/")) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).then(response => {
      const copy = response.clone(); caches.open(CACHE).then(cache => cache.put("/index.html", copy)); return response;
    }).catch(() => caches.match("/index.html")));
    return;
  }
  event.respondWith(caches.match(request).then(cached => cached || fetch(request).then(response => {
    if (response.ok) { const copy = response.clone(); caches.open(CACHE).then(cache => cache.put(request, copy)); }
    return response;
  })));
});
