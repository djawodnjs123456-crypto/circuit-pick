/*!
 * CIRCUIT PICK - 🎵 퀴즈쇼 배경음악(BGM)  (v37)
 * ============================================================
 * 단어 게임(🔤 단어 맞추기 · 🤸 몸으로 말해요 · ❓ 스무고개)에서만 흐르는
 * 저작권 0% 오리지널 예능·퀴즈쇼 인스트루멘탈 3곡입니다.
 *   audio/quiz_bgm_1.mp3 (마림바 퀴즈쇼 · 62초)
 *   audio/quiz_bgm_2.mp3 (신스 게임쇼 · 66초)
 *   audio/quiz_bgm_3.mp3 (유쾌한 예능 · 61초)   ← 112kbps MP3 로 압축(곡당 약 0.9MB)
 *
 * ▸ 게임에 들어가면 3곡 중 1곡이 페이드 인으로 흐르고, 곡이 끝나면 이어서 반복(loop)합니다.
 * ▸ 메인으로 나가거나 게임이 끝나면 페이드 아웃, 바탕화면·다른 앱으로 나가면(visibilitychange)
 *   **즉시** 멈춥니다. 돌아오면 게임 중일 때만 다시 흐릅니다.
 * ▸ 🔊 스피커 팝업의 🎵 배경음악 ON/OFF · 볼륨 슬라이더가 이 소리를 바로 조절하고,
 *   설정은 localStorage(cp_settings_v1)에 저장돼 재접속해도 그대로입니다.
 * ▸ 카운트다운·자명종·정답 효과음이 나는 동안은 Bgm.duck(ms) 로 잠깐 낮춰(덕킹)
 *   사범님 목소리와 효과음이 묻히지 않습니다.
 */
(function (root) {
  'use strict';

  var TRACKS = [
    'audio/quiz_bgm_1.mp3',
    'audio/quiz_bgm_2.mp3',
    'audio/quiz_bgm_3.mp3'
  ];
  var NAMES = ['마림바 퀴즈쇼', '신스 게임쇼', '유쾌한 예능'];

  /* v37.1 — 사용자 요청: 슬라이더는 0~100% 그대로 자유롭게, 100%면 실제 최대 볼륨.
     모드별 '최적 기본값'(몸으로 말해요 40% · 단어 맞추기·스무고개 25%)은 app.js 가
     게임에 들어갈 때 자동으로 넣어 줍니다. */
  var GAIN_MAX = 1;
  var DUCK_FACTOR = 0.35;    /* 덕킹 중에는 이만큼만 (약 -9dB) */
  var DEFAULT_VOL = 0.25;    /* 게임 밖에서의 기본값 (게임 안에서는 모드별 기본값) */
  var FADE_IN_MS = 420;
  var FADE_OUT_MS = 320;

  var el = null;
  var cur = -1, last = -1;
  var started = false;
  var on = true;
  var vol = DEFAULT_VOL;
  var fadeTimer = null;
  var duckTimer = null;
  var ducking = false;
  var blocked = false;       /* 화면 밖(바탕화면·다른 앱)에서는 절대 소리 X */

  function clamp01(n) {
    n = Number(n);
    if (!isFinite(n)) return 0;
    return Math.min(1, Math.max(0, n));
  }

  function available() { return TRACKS.length > 0; }

  function ensureEl() {
    if (el || !available()) return el;
    try {
      el = new root.Audio();
      el.loop = true;
      el.preload = 'auto';
      el.volume = 0;
      el.addEventListener('error', function () { started = false; });
    } catch (e) { el = null; }
    return el;
  }

  function baseVol() { return clamp01(vol) * GAIN_MAX; }
  function targetVol() { return baseVol() * (ducking ? DUCK_FACTOR : 1); }

  function clearFade() {
    if (fadeTimer) { clearInterval(fadeTimer); fadeTimer = null; }
  }

  function fadeTo(target, ms, done) {
    clearFade();
    if (!el) return;
    var from = Number(el.volume) || 0;
    var shoot = Math.min(1, Math.max(0, target));
    var steps = Math.max(1, Math.round((ms || 300) / 40));
    var n = 0;
    if (ms <= 0) {
      try { el.volume = shoot; } catch (e) {}
      if (typeof done === 'function') done();
      return;
    }
    fadeTimer = setInterval(function () {
      n++;
      var v = from + (shoot - from) * (n / steps);
      try { el.volume = Math.min(1, Math.max(0, v)); } catch (e) {}
      if (n >= steps) {
        clearFade();
        if (typeof done === 'function') done();
      }
    }, 40);
  }

  /* 새 게임마다 바로 전 곡은 피해서 뽑습니다 */
  function pick() {
    if (TRACKS.length <= 1) return 0;
    var i = Math.floor(Math.random() * TRACKS.length);
    if (i === last) i = (i + 1) % TRACKS.length;
    return i;
  }

  function start() {
    if (!available() || !on || blocked) return false;
    if (root.document && root.document.hidden) return false;   /* 화면 밖에서는 켜지 않습니다 */
    if (started && el) {
      /* 이미 흐르는 중 — 볼륨만 맞춰 두고 그대로 둡니다 */
      if (el.paused) {
        try {
          var p2 = el.play();
          if (p2 && p2.catch) p2.catch(function () {});
        } catch (e) { return false; }
      }
      return true;
    }
    ensureEl();
    if (!el) return false;
    cur = pick();
    last = cur;
    try {
      el.src = TRACKS[cur];
      el.currentTime = 0;
      el.volume = 0;
      var p = el.play();
      if (p && p.catch) p.catch(function () {});
    } catch (e) { return false; }
    started = true;
    fadeTo(targetVol(), FADE_IN_MS);
    return true;
  }

  /* 게임 종료·메인 복귀 — '뚝' 끊지 않고 0.32초 동안 서서히 줄인 뒤 정지 */
  function stop() {
    if (!el || !started) return;
    started = false;
    ducking = false;
    if (duckTimer) { clearTimeout(duckTimer); duckTimer = null; }
    fadeTo(0, FADE_OUT_MS, function () {
      try { el.pause(); el.currentTime = 0; } catch (e) {}
    });
  }

  /* 즉시 정지 — 배경음악 OFF · 바탕화면/다른 앱 전환 · 도구 화면 이탈 */
  function hardStop() {
    clearFade();
    started = false;
    ducking = false;
    if (duckTimer) { clearTimeout(duckTimer); duckTimer = null; }
    if (!el) return;
    try { el.pause(); el.currentTime = 0; el.volume = 0; } catch (e) {}
  }

  function block(v) {
    blocked = !!v;
    if (blocked) hardStop();
  }

  /* 잠깐 낮추기(덕킹) — 효과음·목소리가 끝나면 원래 볼륨으로 */
  function duck(ms) {
    if (!started || !el) return;
    var hold = Math.max(200, Number(ms) || 1200);
    if (!ducking) {
      ducking = true;
      fadeTo(targetVol(), 110);
    }
    if (duckTimer) clearTimeout(duckTimer);
    duckTimer = setTimeout(function () {
      duckTimer = null;
      ducking = false;
      if (started && el) fadeTo(targetVol(), 260);
    }, hold);
  }

  function applyVol() {
    if (!el) return;
    if (!started) { try { el.volume = 0; } catch (e) {} return; }
    fadeTo(targetVol(), 120);
  }

  function setOn(v) {
    on = !!v;
    if (!on) hardStop();
  }
  function isOn() { return on; }

  function setVolume(v) {
    vol = clamp01(v);
    applyVol();
  }
  function volume() { return clamp01(vol); }

  /* 곡 바꾸기 — 흐르는 중이면 그 자리에서 바로 다음 곡으로,
     멈춰 있으면 '다음에 틀 곡'만 바꿔 둡니다(팝업에서 현재 곡 표시가 바뀝니다). */
  function next() {
    if (!available() || TRACKS.length <= 1) return false;
    var was = !!(started && el && !el.paused);
    clearFade();
    cur = (cur + 1) % TRACKS.length;
    last = cur;
    if (!was) {
      started = false;
      return false;
    }
    try {
      el.src = TRACKS[cur];
      el.currentTime = 0;
      el.volume = 0;
      var p = el.play();
      if (p && p.catch) p.catch(function () {});
    } catch (e) { started = false; return false; }
    started = true;
    fadeTo(targetVol(), 260);
    return true;
  }

  function trackName() {
    if (cur < 0) return '';
    return NAMES[cur] || ('곡 ' + (cur + 1));
  }
  function trackNo() { return cur < 0 ? 0 : (cur + 1); }
  function tracks() { return TRACKS.slice(); }
  function names() { return NAMES.slice(); }

  /* 검증용 상태 */
  function state() {
    return {
      on: on,
      volume: clamp01(vol),
      elVolume: el ? el.volume : 0,
      baseVolume: baseVol(),
      gainMax: GAIN_MAX,
      started: started,
      playing: !!(started && el && !el.paused),
      paused: el ? el.paused : null,
      currentTime: el ? Math.round(el.currentTime * 100) / 100 : 0,
      track: cur >= 0 ? TRACKS[cur] : '',
      trackNo: trackNo(),
      trackName: trackName(),
      trackCount: TRACKS.length,
      ducking: ducking,
      blocked: blocked,
      loop: el ? el.loop : true
    };
  }

  root.Bgm = {
    available: available,
    start: start,
    stop: stop,
    hardStop: hardStop,
    block: block,
    duck: duck,
    ducking: function () { return ducking; },
    setOn: setOn,
    isOn: isOn,
    setVolume: setVolume,
    volume: volume,
    next: next,
    trackName: trackName,
    trackNo: trackNo,
    tracks: tracks,
    names: names,
    state: state
  };
})(typeof window !== 'undefined' ? window : globalThis);
