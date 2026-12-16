/* CIRCUIT PICK 서비스 워커 - 오프라인/설치용 캐시
 * 파일을 고치면 CACHE 버전을 올려 주세요. (예: circuitpick-v11)
 */
const CACHE = 'circuitpick-v34';
const ASSETS = [
  './',
  './index.html',
  './install.html',
  './manifest.json',
  './icon.svg',
  './icon-192.png',
  './icon-512.png',
  './js/word-art.js?v=34',
  './js/core.js?v=34',
  './js/sfx.js?v=34',
  './js/app.js?v=34',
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
  /* 📝 단어 게임 그림 104개 (v34 — 고화질 3D 일러스트 WebP) */
  './assets/word-art/오렌지.webp',
  './assets/word-art/감.webp',
  './assets/word-art/자두.webp',
  './assets/word-art/살구.webp',
  './assets/word-art/무화과.webp',
  './assets/word-art/석류.webp',
  './assets/word-art/대추.webp',
  './assets/word-art/앵두.webp',
  './assets/word-art/매실.webp',
  './assets/word-art/유자.webp',
  './assets/word-art/오디.webp',
  './assets/word-art/방울토마토.webp',
  './assets/word-art/한라봉.webp',
  './assets/word-art/청포도.webp',
  './assets/word-art/샤인머스캣.webp',
  './assets/word-art/자몽.webp',
  './assets/word-art/라임.webp',
  './assets/word-art/산딸기.webp',
  './assets/word-art/거봉.webp',
  './assets/word-art/복분자.webp',
  './assets/word-art/머루.webp',
  './assets/word-art/다래.webp',
  './assets/word-art/야자.webp',
  './assets/word-art/파파야.webp',
  './assets/word-art/구아바.webp',
  './assets/word-art/두리안.webp',
  './assets/word-art/망고스틴.webp',
  './assets/word-art/용과.webp',
  './assets/word-art/패션프루트.webp',
  './assets/word-art/크랜베리.webp',
  './assets/word-art/블랙베리.webp',
  './assets/word-art/람부탄.webp',
  './assets/word-art/홍시.webp',
  './assets/word-art/곶감.webp',
  './assets/word-art/금귤.webp',
  './assets/word-art/모과.webp',
  './assets/word-art/탱자.webp',
  './assets/word-art/비파.webp',
  './assets/word-art/아로니아.webp',
  './assets/word-art/블랙커런트.webp',
  './assets/word-art/은행.webp',
  './assets/word-art/대추야자.webp',
  './assets/word-art/키위베리.webp',
  './assets/word-art/허니듀.webp',
  './assets/word-art/노니.webp',
  './assets/word-art/브레드프루트.webp',
  './assets/word-art/황도.webp',
  './assets/word-art/백도.webp',
  './assets/word-art/카카오.webp',
  './assets/word-art/아사이베리.webp',
  './assets/word-art/타마릴로.webp',
  './assets/word-art/으름.webp',
  './assets/word-art/돌배.webp',
  './assets/word-art/산사.webp',
  './assets/word-art/개복숭아.webp',
  './assets/word-art/꾸지뽕.webp',
  './assets/word-art/잭프루트.webp',
  './assets/word-art/스타프루트.webp',
  './assets/word-art/사포테.webp',
  './assets/word-art/롱안.webp',
  './assets/word-art/체리모야.webp',
  './assets/word-art/포멜로.webp',
  './assets/word-art/페피노.webp',
  './assets/word-art/그라비올라.webp',
  './assets/word-art/살락.webp',
  './assets/word-art/랑삿.webp',
  './assets/word-art/아세롤라.webp',
  './assets/word-art/쿠푸아수.webp',
  './assets/word-art/아몬드.webp',
  './assets/word-art/골드키위.webp',
  './assets/word-art/산수유.webp',
  './assets/word-art/오미자.webp',
  './assets/word-art/구기자.webp',
  './assets/word-art/참외.webp',
  './assets/word-art/두꺼비.webp',
  './assets/word-art/자라.webp',
  './assets/word-art/순록.webp',
  './assets/word-art/카멜레온.webp',
  './assets/word-art/라마.webp',
  './assets/word-art/불가사리.webp',
  './assets/word-art/저금통.webp',
  './assets/word-art/옷장.webp',
  './assets/word-art/냉장고.webp',
  './assets/word-art/세탁기.webp',
  './assets/word-art/전기밥솥.webp',
  './assets/word-art/전자레인지.webp',
  './assets/word-art/선풍기.webp',
  './assets/word-art/팽이.webp',
  './assets/word-art/훌라후프.webp',
  './assets/word-art/지우개.webp',
  './assets/word-art/필통.webp',
  './assets/word-art/도마.webp',
  './assets/word-art/물감.webp',
  './assets/word-art/계산기.webp',
  './assets/word-art/호루라기.webp',
  './assets/word-art/물병.webp',
  './assets/word-art/빨대.webp',
  './assets/word-art/치약.webp',
  './assets/word-art/단추.webp',
  './assets/word-art/리치.webp',
  './assets/word-art/호두.webp',
  './assets/word-art/도토리.webp',
  './assets/word-art/구스베리.webp',
  './assets/word-art/피스타치오.webp',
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
