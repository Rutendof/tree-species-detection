// Offline support without ever serving a stale app.
//  - Pages (the HTML that names the current JavaScript files): network first, cache only when offline.
//    Serving an old cached page after a deploy points at files that no longer exist, i.e. a blank screen.
//  - /assets/* (file names contain a content hash, so a cached copy can never be out of date): cache first.
//  - Tree photos and examples: cache first, refreshed in the background.
//  - API calls, map tiles and anything cross-origin are never touched, so answers are never stale and
//    no user data is ever stored.
const CACHE = "tsd-v3";
const PAGE = /^\/(?:index\.html)?$/;
const HASHED = /^\/assets\//;
const MEDIA = /^\/(?:trees|examples)\/|^\/icon-\d+\.png$|^\/manifest\.webmanifest$/;

self.addEventListener("install", (e) => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then((c) => c.add("./"))); });
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

const put = (req, res) => { if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); } return res; };

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return;
  if (PAGE.test(url.pathname) || e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).then((res) => put(e.request, res)).catch(() => caches.match(e.request).then((h) => h || caches.match("./"))));
  } else if (HASHED.test(url.pathname)) {
    e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request).then((res) => put(e.request, res))));
  } else if (MEDIA.test(url.pathname)) {
    e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request).then((res) => put(e.request, res))));
  }
});
