/* CIRCUIT PICK 서비스 워커 - 오프라인/설치용 캐시
 * 파일을 고치면 CACHE 버전을 올려 주세요. (예: circuitpick-v11)
 */
const CACHE = 'circuitpick-v33';
const ASSETS = [
  './',
  './index.html',
  './install.html',
  './manifest.json',
  './icon.svg',
  './icon-192.png',
  './icon-512.png',
  './js/word-art.js?v=33',
  './js/core.js?v=33',
  './js/sfx.js?v=33',
  './js/app.js?v=33',
  /* 코치 목소리 (미리 받아 두는 영어 멘트 · 띵 소리와 0ms로 시작) */
  './audio/ready.wav',
  './audio/5.wav',
  './audio/4.wav',
  './audio/3.wav',
  './audio/2.wav',
  './audio/1.wav',
  './audio/start.wav',
  './audio/rest.wav',
  './audio/done.wav',
  './audio/halfway.wav',
  './audio/complete.wav',
  './img/ex/bicycle.webp',
  './img/ex/bridge.webp',
  './img/ex/burpee.webp',
  './img/ex/calf.webp',
  './img/ex/clappush.webp',
  './img/ex/climber.webp',
  './img/ex/crossknee.webp',
  './img/ex/crunch.webp',
  './img/ex/deadbug.webp',
  './img/ex/dropsquat.webp',
  './img/ex/floorlunge.webp',
  './img/ex/frontkick.webp',
  './img/ex/hindupush.webp',
  './img/ex/inchworm.webp',
  './img/ex/jog.webp',
  './img/ex/jumpingjack.webp',
  './img/ex/jumpsquat.webp',
  './img/ex/legraise.webp',
  './img/ex/lunge.webp',
  './img/ex/plank.webp',
  './img/ex/plankjack.webp',
  './img/ex/pushup.webp',
  './img/ex/reverselunge.webp',
  './img/ex/roundkick.webp',
  './img/ex/russian.webp',
  './img/ex/shouldertap.webp',
  './img/ex/sideplank.webp',
  './img/ex/sideskip.webp',
  './img/ex/sprinter.webp',
  './img/ex/squat.webp',
  './img/ex/squatelbow.webp',
  './img/ex/steptouch.webp',
  './img/ex/sumo.webp',
  './img/ex/superman.webp',
  './img/ex/vup.webp',
  /* ⚡ 초능력 피구 카드 28장 (v27 — v23에서 30장, v26 '더블 볼'·v27 '미사일' 제거) */
  './img/dodge_lefthand.webp',
  './img/dodge_magnet.webp',
  './img/dodge_castle.webp',
  './img/dodge_snowflake.webp',
  './img/dodge_shield.webp',
  './img/dodge_rescue.webp',
  './img/dodge_deathmatch.webp',
  './img/dodge_wall.webp',
  './img/dodge_carousel.webp',
  './img/dodge_jail.webp',
  './img/dodge_divine.webp',
  './img/dodge_ironbody.webp',
  './img/dodge_ice.webp',
  './img/dodge_king.webp',
  './img/dodge_invade.webp',
  './img/dodge_nullify.webp',
  './img/dodge_bounce.webp',
  './img/dodge_bind.webp',
  './img/dodge_twohand.webp',
  './img/dodge_comeback.webp',
  './img/dodge_bomb.webp',
  './img/dodge_double.webp',
  './img/dodge_chance.webp',
  './img/dodge_duckwalk.webp',
  './img/dodge_silence.webp',
  './img/dodge_magician.webp',
  './img/dodge_seizure.webp',
  './img/dodge_ball.webp',
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    /* 같은 캐시 이름으로 다시 올릴 때도 옛 파일·이미 지운 그림이 남지 않게 새로 채웁니다 */
    caches.delete(CACHE)
      .catch(function () {})
      .then(function () { return caches.open(CACHE); })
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
