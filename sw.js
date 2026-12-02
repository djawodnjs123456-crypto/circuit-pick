/* CIRCUIT PICK 서비스 워커 - 오프라인/설치용 캐시
 * 파일을 고치면 CACHE 버전을 올려 주세요. (예: circuitpick-v2)
 */
const CACHE = 'circuitpick-v3';
const ASSETS = [
  './',
  './index.html',
  './install.html',
  './manifest.json',
  './icon.svg',
  './icon-192.png',
  './icon-512.png',
  './js/core.js',
  './js/sfx.js',
  './js/app.js',
  './img/ex/jog.webp',
  './img/ex/jumpingjack.webp',
  './img/ex/kneeup.webp',
  './img/ex/steptouch.webp',
  './img/ex/sideskip.webp',
  './img/ex/shadowrun.webp',
  './img/ex/shuttle.webp',
  './img/ex/burpee.webp',
  './img/ex/squat.webp',
  './img/ex/lunge.webp',
  './img/ex/wallsit.webp',
  './img/ex/calf.webp',
  './img/ex/sumo.webp',
  './img/ex/flamingo.webp',
  './img/ex/bridge.webp',
  './img/ex/stairs.webp',
  './img/ex/tigerjump.webp',
  './img/ex/jumpsquat.webp',
  './img/ex/pushup.webp',
  './img/ex/wallpush.webp',
  './img/ex/shouldertap.webp',
  './img/ex/armcircle.webp',
  './img/ex/towelrow.webp',
  './img/ex/superman.webp',
  './img/ex/clappush.webp',
  './img/ex/plank.webp',
  './img/ex/crunch.webp',
  './img/ex/bicycle.webp',
  './img/ex/russian.webp',
  './img/ex/legraise.webp',
  './img/ex/sideplank.webp',
  './img/ex/deadbug.webp',
  './img/ex/plankjack.webp',
  './img/ex/vup.webp',
  './img/ex/frontkick.webp',
  './img/ex/roundkick.webp',
  './img/ex/sidekick.webp',
  './img/ex/backkick.webp',
  './img/ex/fastkick.webp',
  './img/ex/poomsae.webp',
  './img/ex/stance.webp',
  './img/ex/footstep.webp',
  './img/ex/spin360.webp',
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE)
      .then(function (c) { return c.addAll(ASSETS); })
      .catch(function () {})
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // 문서는 네트워크 우선(새 버전 반영), 실패하면 캐시
  if (req.mode === 'navigate' || /\.html?$/.test(url.pathname)) {
    e.respondWith(
      fetch(req).then(function (res) {
        const copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
        return res;
      }).catch(function () {
        return caches.match(req).then(function (r) { return r || caches.match('./index.html'); });
      })
    );
    return;
  }

  // 정적 파일은 캐시 우선
  e.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        const copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
        return res;
      });
    })
  );
});
