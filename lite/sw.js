/* Lite Edition offline copy (nevadacitynugget.com/lite/).
   Network first, so readers get the newest copy when there is signal; if the network fails,
   or has not answered in 4 seconds, the last saved copy is shown instead.
   Only /lite/ is handled; every other request goes to the network as usual. */
var CACHE = 'nugget-lite-v1';
var PAGE = '/lite/';

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.add(PAGE); }));
  self.skipWaiting();
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname !== '/lite/' && url.pathname !== '/lite/index.html') return;

  var net = fetch(req, { cache: 'no-cache' }).then(function (res) {
    if (res && res.ok) {
      var copy = res.clone();
      caches.open(CACHE).then(function (c) { c.put(PAGE, copy); });
    }
    return res;
  });
  e.waitUntil(net.catch(function () {}));
  e.respondWith(new Promise(function (resolve) {
    var done = false;
    function give(r) { if (!done && r) { done = true; resolve(r); } }
    var timer = setTimeout(function () { caches.match(PAGE).then(give); }, 4000);
    net.then(function (r) {
      clearTimeout(timer);
      if (r.ok) give(r); else caches.match(PAGE).then(function (m) { give(m || r); });
    }).catch(function () {
      clearTimeout(timer);
      caches.match(PAGE).then(function (m) { give(m || Response.error()); });
    });
  }));
});
