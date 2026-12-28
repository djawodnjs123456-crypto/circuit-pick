'use strict';
/* ==========================================================================
 * 📖 서킷픽 — 게임식 스포트라이트 튜토리얼 (tour.js · Patch 1.0.68 → 1.0.78 줄넘기 초급 23 + 중급 17 = 40종목 4컷 · 뒤로 12종목 ↺ 배지 · 상급 18)
 *
 *   판매용 서킷픽 PRO(app/tour.js)와 같은 엔진 · 같은 모양 (태권체크 PRO · 스마트킥 PRO · 포인트픽 가족)
 *   · 어두운 가림막 + 노란 발광 컷아웃 + 흰 말풍선 카드(진행 배지 1 / N · 점 진행바 · 건너뛰기 · 이전/다음)
 *   · 390×844 · 1280×720 모두에서 매 프레임 위치 재계산 · 말풍선은 강조 영역을 가리지 않게 위/아래 자동 배치
 *   · 홈 아래 [📖 튜토리얼] 버튼 하나 · 첫 방문에는 홈 안에 조용한 [📖 서킷픽이 처음이신가요?] 카드
 *     → [다시 보지 않기] 를 누르거나 튜토리얼을 한 번 보면 localStorage(cp_tour_done = '1') 로 기억
 *
 *   과정(6가지 — 📖 튜토리얼 선택 창)
 *     home    — 홈 화면: 4가지 모드(서킷·줄넘기·타바타·도구)와 위쪽 설정 버튼
 *     circuit — 서킷 트레이닝: 장수 · 난이도 · 📋 전체 보기 · 카드 뽑기 · 개별 다시 뽑기(↻) · 타이머 · 타바타로 이어하기
 *     rope    — 줄넘기 모드: 초급 23 + 중급 17 = 40종목 4컷 그림 · 📋 전체 보기 · 상급 18은 큰 글씨 · 타바타 연동
 *   v73 — 새 기능 추가 규칙에 따라 [📋 전체 보기] 도감 단계를 서킷·줄넘기 두 과정에 넣었습니다 (#catOpenBtn).
 *     tabata  — 타바타 타이머: 운동/휴식 · 라운드(바퀴) · 배경음악 · 보기 방식 · 무대 · 시작
 *     tools   — 수업 도구 4종: 주사위 · 추억의 뽑기 · 초능력 피구 · 단어 게임
 *     sync    — 📡 실시간 연동: 방 번호로 폰↔PC(TV) 연결
 *               (판매용 PRO: 체험 중에는 🔒 잠김 → 💎 유료 장점 · 폰↔TV 최대 3대 기기)
 *
 *   조용한 튜토리얼 — window.__cpTourQuiet 를 켜 둔 동안 app.js 의 Firebase 발행(publishNow/publishSoon)과
 *     원격 반영을 건너뜁니다 → 튜토리얼이 교실 TV·다른 기기 화면을 바꾸지 않음.
 *     (끝나면 홈으로 돌아오며 한 번만 새 상태를 발행)
 *   줄넘기 과정은 초급 4컷 그림을 보여 주려고 난이도를 잠깐 '초급'으로 바꿨다가,
 *     끝나거나 건너뛸 때 원래 난이도로 되돌립니다.
 *
 *  ⚠️ 이 파일은 js/app.js 뒤에 로드됩니다. 앱의 실제 함수를 부르는 대신 화면의 진짜 버튼을 눌러
 *     사용자와 똑같이 움직입니다 (허브 카드 · 카드 뽑기 시작 · 전체 뒤집기 · 탭 …).
 * ========================================================================== */
(function () {
  /* ───────────── 판매용 PRO 빌드는 아래 3줄만 다릅니다 ───────────── */
  var VERSION = '1.0.78';
  var PRO = false;                       /* circuit-pick-pro/app/tour.js → true */
  var TOUR_DONE_KEY = 'cp_tour_done';    /* PRO → 'cpp_tour_done' */
  var APP_NAME = PRO ? '서킷픽 PRO' : '서킷픽';
  /* ─────────────────────────────────────────────────────────────── */

  var HOLE_PAD = 6;   /* 강조 영역 바깥 여유(px) */
  var GAP = 14;       /* 강조 영역 ↔ 말풍선 간격 */
  var VM = 10;        /* 화면 가장자리 여유 */

  var FINISH_MSG = '🎉 튜토리얼 완료! 이제 수업에서 바로 써 보세요!';
  var FINISH_MSG_HOME = '🎉 튜토리얼 완료! 이제 서킷픽과 친해졌어요!';
  var SKIP_MSG = "홈 화면의 '📖 튜토리얼' 버튼을 누르면 언제든 다시 볼 수 있습니다.";
  var HINT_NEXT = '강조된 곳을 누르거나 [다음 ▶]을 눌러요';
  var HINT_LAST = '화면을 터치하거나 [완료 🎉]를 누르면 끝나요';

  var SYNC_SUB = PRO ? '체험 중엔 잠김 · 💎 유료에서 최대 3대 연결' : '폰↔TV·PC를 같은 방 번호로 실시간 연결';
  var SYNC_SUB_PAID = '폰↔TV·PC 실시간 연결 · 한 이용권 최대 3대';
  var ROPE_SUB = PRO ? '급수별 기술 카드 · 전체 보기 · 큰 글씨 안내 · 타바타 연동' : '초급·중급 40종목 4컷 그림 · 전체 보기 도감 · 타바타 연동';

  /* 📖 튜토리얼 선택 창 — 6가지 과정 (홈 카드 순서와 같음) */
  var SUBJECTS = [
    { id: 'home',    ico: '🏠',  title: '홈 화면',        sub: '4가지 모드와 위쪽 설정 버튼 한눈에 보기', tint: 'rgba(59,139,255,.16)' },
    { id: 'circuit', ico: '🏋️', title: '서킷 트레이닝',   sub: '장수·난이도 · 전체 보기 · 카드 뽑기 · ↻ 다시 뽑기 · 타이머', tint: 'rgba(59,139,255,.16)' },
    { id: 'rope',    ico: '🪢',  title: '줄넘기 모드',    sub: ROPE_SUB, tint: 'rgba(20,184,166,.18)' },
    { id: 'tabata',  ico: '⏱️',  title: '타바타 타이머',  sub: '운동·휴식 시간 · 라운드 · 음악과 영어 코치', tint: 'rgba(16,185,129,.18)' },
    { id: 'tools',   ico: '🧰',  title: '수업 도구 4종',  sub: '주사위 · 추억의 뽑기 · 초능력 피구 · 단어 게임', tint: 'rgba(99,102,241,.18)' },
    { id: 'sync',    ico: '📡',  title: '실시간 연동',    sub: SYNC_SUB, tint: 'rgba(245,158,11,.20)' }
  ];

  var T = {
    active: false,
    kind: 'home',
    steps: [],
    total: 0,
    stepIndex: -1,
    finishMsg: FINISH_MSG,
    raf: 0,
    busy: false,
    synth: false,
    missing: 0,
    retried: false,
    needScroll: false,
    needSize: true,
    vpKey: '',
    lastKey: '',
    bubbleSize: { w: 340, h: 200 },
    keepDiff: '',
    prevQuiet: false,
    root: null,
    ring: null,
    glow: null,
    bubble: null,
    arrow: null,
    panes: null
  };

  var pickerOpen = false;
  var pickerEl = null;
  var noticeKeyHandler = null;

  /* ───────────────────────── 작은 도우미 ───────────────────────── */
  function $(s, root) { try { return (root || document).querySelector(s); } catch (e) { return null; } }
  function $$(s, root) { try { return Array.prototype.slice.call((root || document).querySelectorAll(s)); } catch (e) { return []; } }
  function byId(id) { return document.getElementById(id); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function readDone() { try { return localStorage.getItem(TOUR_DONE_KEY) === '1'; } catch (e) { return false; } }
  function markDone() { try { localStorage.setItem(TOUR_DONE_KEY, '1'); } catch (e) {} }
  function shown(el) {
    if (!el) return false;
    try {
      var r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return false;
      var cs = getComputedStyle(el);
      return cs.visibility !== 'hidden' && cs.display !== 'none' && cs.opacity !== '0';
    } catch (e) { return false; }
  }
  function vis(sel) { var el = typeof sel === 'string' ? $(sel) : sel; return shown(el) ? el : null; }
  function toast(msg, ms) {
    try {
      var t = byId('toast');
      if (!t) return;
      t.textContent = msg;
      t.classList.add('show');
      clearTimeout(t._tm);
      t._tm = setTimeout(function () { t.classList.remove('show'); }, ms || 2400);
    } catch (e) {}
  }

  /* 판매용 PRO — 이용권 상태 (CircuitLic) */
  function licState() { try { return (window.CircuitLic && typeof window.CircuitLic.state === 'function') ? window.CircuitLic.state() : null; } catch (e) { return null; } }
  function isLocked() { try { return PRO && !!(window.CircuitLic && !window.CircuitLic.isActive()); } catch (e) { return false; } }
  function isTrial() { var s = licState(); return !!(s && s.active && s.trial); }
  function isPaid() { var s = licState(); return !!(s && s.active && !s.trial); }

  /* ───────────────────────── 화면 상태 · 이동 ───────────────────────── */
  function isHome() { var v = byId('viewHome'); return !!(v && !v.hidden); }
  function isPlay() { var v = byId('viewPlay'); return !!(v && !v.hidden); }
  function isTabata() { var v = byId('viewTabata'); return !!(v && !v.hidden); }
  function isTools() { var v = byId('viewTools'); return !!(v && !v.hidden); }
  function hubCard(mode) { return $('#hubCards .hub-card[data-mode="' + mode + '"]'); }
  function gridPhase() { var g = byId('grid'); return g ? (g.dataset.phase || '') : ''; }
  function cardNodes() { return $$('#grid .card'); }
  function dealt() { return isPlay() && gridPhase() === 'dealt' && cardNodes().length > 0; }
  function anyUnflipped() { return !!$('#grid .card:not(.flipped)'); }

  /* 화면의 진짜 버튼을 누르듯 클릭 (튜토리얼의 가로채기를 잠깐 끕니다) */
  function rawClick(el) {
    if (!el) return;
    T.synth = true;
    try { el.click(); } catch (e) {}
    T.synth = false;
  }
  function closeModals() {
    var open = $$('.modal.show');
    for (var i = 0; i < open.length; i++) {
      var x = open[i].querySelector('.mx');
      if (x) rawClick(x);
      else open[i].classList.remove('show');
    }
  }
  var homeTimer = 0;
  function ensureHome() {
    closeModals();
    if (isHome()) return;
    clearTimeout(homeTimer);
    var n = 0;
    (function step() {
      if (isHome()) return;
      if (n++ > 14) return;
      var b = byId('backBtn');
      if (b && !b.hidden) rawClick(b);
      homeTimer = setTimeout(step, 470);
    })();
  }
  function enterPlay(mode) {
    if (!isPlay()) { rawClick(hubCard(mode)); return; }
    var p = $('#modeSwitch .mode-pill[data-mode="' + mode + '"]');
    if (p && !p.classList.contains('on')) rawClick(p);
  }
  function enterTabata() {
    if (!isTabata()) rawClick(hubCard('tabata'));
  }
  function ensureWordMenu() {
    clearTimeout(ensureWordMenu._t);
    var n = 0;
    (function step() {
      var menu = byId('wgMenu');
      if (menu && !menu.hidden) return;
      if (n++ > 10) return;
      var backs = ['wgCatalogBack', 'wgTopicsBack', 'wgSetupBack', 'wgGuessBack', 'wgQuizBack', 'wgCharPickBack', 'wgCharadeBack'];
      for (var i = 0; i < backs.length; i++) {
        var b = byId(backs[i]);
        if (b && b.offsetParent !== null) { rawClick(b); break; }
      }
      ensureWordMenu._t = setTimeout(step, 150);
    })();
  }
  function ensureTools(tool) {
    if (!isTools()) rawClick(hubCard('dice'));
    if (!isTools()) return;
    var t = $('#toolsTabs .tool-tab[data-tool="' + tool + '"]');
    if (t && !t.classList.contains('on')) rawClick(t);
    if (tool === 'word') ensureWordMenu();
  }
  /* 줄넘기 초급 4컷 그림을 보여 주려고 난이도를 잠깐 '초급'으로 — 원래 난이도는 기억해 두었다가 되돌립니다 */
  function setBeginnerForTour() {
    if (!T.keepDiff) {
      var on = $('#diffs .diff.on');
      if (on && on.dataset.diff && on.dataset.diff !== 'beginner') T.keepDiff = on.dataset.diff;
    }
    var b = $('#diffs .diff[data-diff="beginner"]');
    if (b && !b.classList.contains('on')) rawClick(b);
  }
  function restoreDifficulty() {
    if (!T.keepDiff) return;
    var want = T.keepDiff;
    T.keepDiff = '';
    var btn = $('#diffs .diff[data-diff="' + want + '"]');
    var on = $('#diffs .diff.on');
    if (!btn || (on && on.dataset.diff === want)) return;
    rawClick(btn);
  }

  /* ───────────────────────── 스포트라이트 단계 ─────────────────────────
   * target(): 그 순간의 실제 DOM 요소 (매 프레임 다시 조회 → 없으면 null → 나타날 때까지 기다림)
   * onEnter(): 단계에 들어올 때 필요한 화면을 맞춥니다 (앞으로 가기·뒤로 가기 모두)
   * onTap():   강조 영역·가림막·말풍선·[다음 ▶] 을 눌렀을 때 — 행동 후 next() / finishTour()
   */
  function tapNext() { next(); }

  function buildHomeSteps() {
    return [
      {
        id: 'home-circuit', radius: 20,
        target: function () { return vis(hubCard('circuit')); },
        html: '🏋️ <b>서킷 트레이닝</b> — 76종목 랜덤 카드 뽑기! 카드를 누르면 장수·난이도를 고르는 화면으로 들어가요.',
        onEnter: ensureHome, onTap: tapNext
      },
      {
        id: 'home-rope', radius: 20,
        target: function () { return vis(hubCard('rope')); },
        html: PRO
          ? '🪢 <b>줄넘기</b> — 급수별(초·중·상급) 기술 카드! 도장에서 쓰는 기술 이름이 <b>큰 글씨</b>로 크게 나와요.'
          : '🪢 <b>줄넘기</b> — 급수별 기술 카드! 초급 23 + 중급 17 = <b>40종목</b>은 움직이는 <b>4컷 그림</b>, 상급 18종목은 <b>큰 글씨</b>로 나와요.',
        onEnter: ensureHome, onTap: tapNext
      },
      {
        id: 'home-tabata', radius: 20,
        target: function () { return vis(hubCard('tabata')); },
        html: '⏱️ <b>타바타</b> — 노래에 맞춰 운동·휴식을 반복하고, <b>영어 코치</b>가 숫자를 세어 줘요.',
        onEnter: ensureHome, onTap: tapNext
      },
      {
        id: 'home-dice', radius: 20,
        target: function () { return vis(hubCard('dice')); },
        html: '🧰 <b>도구</b> — 🎲 주사위 · 🎟️ 추억의 뽑기 · ⚡ 초능력 피구 · 📝 단어 게임, 수업 도구 4종이 다 있어요.',
        onEnter: ensureHome, onTap: tapNext
      },
      {
        id: 'home-top', radius: 14,
        target: function () { return vis('.top-right'); },
        html: '위쪽 버튼이에요 — 📡 <b>연동</b>(폰↔PC) · 🔊 <b>소리 설정</b> · ⛶ <b>전체화면</b>. 카드 화면에서는 📝 <b>종목 관리</b>도 여기서 열려요.',
        onEnter: ensureHome, onTap: tapNext
      },
      {
        id: 'home-tour', radius: 14,
        target: function () { return vis('#tourBtn'); },
        html: '언제든 여기 <b>📖 튜토리얼</b>을 누르면 다른 기능도 하나씩 다시 볼 수 있어요!',
        hint: HINT_LAST,
        onEnter: ensureHome, onTap: function () { finishTour(FINISH_MSG_HOME); }
      }
    ];
  }

  function buildCircuitSteps() {
    return [
      {
        id: 'circuit-home', radius: 20,
        target: function () { return vis(hubCard('circuit')); },
        html: '🏋️ <b>서킷 트레이닝</b>을 눌러 들어가요!',
        onEnter: ensureHome,
        onTap: function () { rawClick(hubCard('circuit')); next(); }
      },
      {
        id: 'circuit-count', radius: 14,
        target: function () { var v = byId('cntVal'); return vis(v && v.closest('.set-group')); },
        html: '<b>카드 수</b> — − / + 로 <b>2~8장</b>까지 정해요. 수업 인원에 맞게 고르세요.',
        onEnter: function () { enterPlay('circuit'); }, onTap: tapNext
      },
      {
        id: 'circuit-diff', radius: 14,
        target: function () { return vis('#diffs'); },
        html: '<b>난이도</b> — 🐣 초급(유치·저학년) · ⚡ 중급(초등·고학년) · 🔥 상급(시범단·중고등) · 🎲 랜덤(전체 섞기). 🎲 랜덤은 난이도별 장수도 직접 섞을 수 있어요.',
        onEnter: function () { enterPlay('circuit'); }, onTap: tapNext
      },
      {
        id: 'circuit-catalog', radius: 14,
        target: function () { return vis('#catOpenBtn'); },
        html: '📋 <b>전체 보기</b> — 수업 전에 <b>전체 · 초급 · 중급 · 상급</b> 탭으로 모든 서킷 카드의 그림·목표 횟수·팁을 먼저 한눈에 볼 수 있어요!',
        onEnter: function () { enterPlay('circuit'); }, onTap: tapNext
      },
      {
        id: 'circuit-start', radius: 14,
        target: function () { return vis('#startBtn'); },
        html: '<b>🃏 카드 뽑기 시작!</b> — 카드가 사각사각 섞인 뒤 한 장씩 펼쳐져요.',
        onEnter: function () { enterPlay('circuit'); },
        onTap: function () { rawClick(byId('startBtn')); next(); }
      },
      {
        id: 'circuit-grid', radius: 18,
        target: function () { return dealt() ? vis(byId('grid')) : null; },
        html: '카드가 펼쳐졌어요! 카드를 <b>하나씩 눌러 뒤집거나</b> 아래 <b>✨ 전체 뒤집기</b>로 한 번에 뒤집어요.',
        onEnter: function () { enterPlay('circuit'); },
        onTap: function () { if (anyUnflipped()) rawClick(byId('flipAllBtn')); next(); }
      },
      {
        id: 'circuit-reroll', radius: 12,
        target: function () { return vis($('#grid .card.flipped[data-i="0"] [data-reroll="0"]')); },
        html: '카드 오른쪽 위 <b>↻</b> — 이 카드 <b>한 장만</b> 다른 종목으로 다시 뽑아요. 이미 나온 종목은 다시 나오지 않아요.',
        onEnter: function () { if (dealt() && !$('#grid .card.flipped') && anyUnflipped()) rawClick(byId('flipAllBtn')); },
        onTap: tapNext
      },
      {
        id: 'circuit-timer', radius: 14,
        target: function () { return vis('#timerBtn'); },
        html: '<b>⏱️ 카드 타이머</b> — 옆의 <b>30·40·50초</b>에서 운동 시간을 고르고 누르면 카드 순서대로 <b>운동 ⇄ 휴식</b> 타이머가 돌아가요.',
        onTap: tapNext
      },
      {
        id: 'circuit-tabata', radius: 14,
        target: function () { return vis('#tabataLinkBtn'); },
        html: '<b>🔥 타바타로 이어하기</b> — 뽑은 카드 순서 그대로 타바타 타이머에 연결해요!',
        hint: HINT_LAST, onTap: tapNext
      }
    ];
  }

  function buildRopeSteps() {
    return [
      {
        id: 'rope-home', radius: 20,
        target: function () { return vis(hubCard('rope')); },
        html: '🪢 <b>줄넘기</b>를 눌러 들어가요!',
        onEnter: ensureHome,
        onTap: function () { rawClick(hubCard('rope')); next(); }
      },
      {
        id: 'rope-diff', radius: 14,
        target: function () { return vis('#diffs'); },
        html: PRO
          ? '난이도 — 🐣 <b>초급 18</b> · ⚡ 중급 9 · 🔥 상급 16, 급수별 기술 카드예요. 기술 이름이 <b>큰 글씨</b>로 나와서 멀리서도 잘 보여요.'
          : '난이도 — 🐣 <b>초급 23종목</b> · ⚡ <b>중급 17종목</b> = <b>총 40종목</b>이 줄이 머리 위 ↔ 발밑으로 도는 <b>4컷 움직이는 그림</b>, 🔥 <b>상급 18종목</b>은 <b>큰 글씨 카드</b>예요.',
        onEnter: function () { enterPlay('rope'); },
        onTap: function () { setBeginnerForTour(); next(); }
      },
      {
        id: 'rope-catalog', radius: 14,
        target: function () { return vis('#catOpenBtn'); },
        html: PRO
          ? '📋 <b>전체 보기</b> — 줄넘기도 <b>전체 · 초급 · 중급 · 상급</b> 탭으로 모든 기술 카드를 미리 한눈에 볼 수 있어요!'
          : '📋 <b>전체 보기</b> — 줄넘기도 <b>전체 · 초급 · 중급 · 상급</b> 탭으로 모든 기술 카드를 미리 볼 수 있어요! 초급·중급 40종목은 움직이는 4컷 그림, 상급은 큰 글씨 카드예요.',
        onEnter: function () { enterPlay('rope'); setBeginnerForTour(); }, onTap: tapNext
      },
      {
        id: 'rope-start', radius: 14,
        target: function () { return vis('#startBtn'); },
        html: PRO
          ? '<b>🃏 카드 뽑기 시작!</b> — 급수별 줄넘기 기술 카드가 나와요.'
          : '<b>🃏 카드 뽑기 시작!</b> — 초급·중급으로 뽑으면 4컷 그림 카드가 나와요.',
        onEnter: function () { enterPlay('rope'); setBeginnerForTour(); },
        onTap: function () { rawClick(byId('startBtn')); next(); }
      },
      {
        id: 'rope-grid', radius: 18,
        target: function () { return dealt() ? vis(byId('grid')) : null; },
        html: PRO
          ? '줄넘기 기술 카드가 펼쳐졌어요. 카드를 눌러 뒤집어 보세요!'
          : '초급·중급 카드는 <b>이름 + 움직이는 4컷 그림</b>이에요. 카드를 눌러 뒤집어 보세요!',
        onTap: function () { if (anyUnflipped()) rawClick(byId('flipAllBtn')); next(); }
      },
      {
        id: PRO ? 'rope-card' : 'rope-art', radius: 16,
        target: function () {
          return vis($(PRO ? '#grid .card.flipped[data-i="0"]' : '#grid .card.rope-art.flipped[data-i="0"]'));
        },
        html: PRO
          ? '기술 이름이 <b>큰 글씨</b>로, 아래에는 <b>목표 횟수·시간</b>과 한 줄 팁이 함께 나와요.'
          : '줄이 <b>머리 위 ↔ 발밑으로 0.3~0.4초마다</b> 움직여서 동작을 눈으로 바로 이해해요. 오른쪽 위 <b>↺ 배지</b>가 있으면 뒤로 돌리는 기술! 이름·목표 횟수·팁도 함께 나와요.',
        onEnter: function () { if (dealt() && !$('#grid .card.flipped') && anyUnflipped()) rawClick(byId('flipAllBtn')); },
        onTap: tapNext
      },
      {
        id: 'rope-tabata', radius: 14,
        target: function () { return vis('#tabataLinkBtn'); },
        html: PRO
          ? '<b>🔥 타바타로 이어하기</b> — 뽑은 줄넘기 카드 순서 그대로 타바타 타이머로 넘어가요!'
          : '<b>🔥 타바타로 이어하기</b> — 뽑은 줄넘기 카드 순서 그대로 타바타 타이머로 넘어가요. 타바타에서도 4컷 그림이 움직여요!',
        hint: HINT_LAST, onTap: tapNext
      }
    ];
  }

  function buildTabataSteps() {
    return [
      {
        id: 'tabata-home', radius: 20,
        target: function () { return vis(hubCard('tabata')); },
        html: '⏱️ <b>타바타</b>를 눌러 들어가요!',
        onEnter: ensureHome,
        onTap: function () { rawClick(hubCard('tabata')); next(); }
      },
      {
        id: 'tabata-work', radius: 14,
        target: function () { var v = byId('tabWorkVal'); return vis(v && v.closest('.tab-grp')); },
        html: '<b>운동 시간</b> — − / + 또는 <b>20·30·40초</b> 프리셋으로 정해요. 바로 아래 <b>휴식 시간</b>도 같은 방법으로!',
        onEnter: function () { enterTabata(); }, onTap: tapNext
      },
      {
        id: 'tabata-rounds', radius: 14,
        target: function () { var v = byId('tabRoundsVal'); return vis(v && v.closest('.tab-grp')); },
        html: '<b>라운드(세트)</b> — 몇 판 돌릴지 정해요. 카드와 이어하면 <b>1~5바퀴</b> 칩도 나와요.',
        onEnter: function () { enterTabata(); }, onTap: tapNext
      },
      {
        id: 'tabata-music', radius: 14,
        target: function () { return vis('.tab-music'); },
        html: '<b>배경음악</b> — 기본 비트 10곡이 기본으로 들어 있어요. 🎵 <b>노래 고르기</b>로 우리 도장 노래를, 🔗 <b>유튜브 링크</b>로도 틀 수 있어요.',
        onEnter: function () { enterTabata(); }, onTap: tapNext
      },
      {
        id: 'tabata-view', radius: 14,
        target: function () { return vis('#tabView'); },
        html: '<b>👤 다같이</b>는 한 동작씩 크게, <b>🚩 구역별 전체</b>는 1~N번 고깔 동작을 한 화면에 보여 줘요.',
        onEnter: function () { enterTabata(); }, onTap: tapNext
      },
      {
        id: 'tabata-display', radius: 16,
        target: function () { return vis('#tabDisplay'); },
        html: '무대 화면 — <b>READY → 5·4·3·2·1 → Start!</b> 영어 코치가 소리와 함께 세어 줘요. 지금 동작 그림·이름과 남은 시간이 크게 보여요.',
        onEnter: function () { enterTabata(); }, onTap: tapNext
      },
      {
        id: 'tabata-start', radius: 14,
        target: function () { return vis('#tabStart'); },
        html: '<b>▶ 시작</b>을 누르면 6초 레디 뒤 바로 시작해요. ⚙️ <b>설정</b>을 누르면 접혀서 무대가 더 커져요!',
        hint: HINT_LAST, onEnter: function () { enterTabata(); }, onTap: tapNext
      }
    ];
  }

  function buildToolsSteps() {
    return [
      {
        id: 'tools-home', radius: 20,
        target: function () { return vis(hubCard('dice')); },
        html: '🧰 <b>도구</b>를 눌러 들어가요!',
        onEnter: ensureHome,
        onTap: function () { rawClick(hubCard('dice')); next(); }
      },
      {
        id: 'tools-tabs', radius: 14,
        target: function () { return vis('#toolsTabs'); },
        html: '위 탭에서 <b>🎲 주사위 · 🎟️ 추억의 뽑기 · ⚡ 초능력 피구 · 📝 단어 게임</b>을 골라요.',
        onEnter: function () { ensureTools('dice'); }, onTap: tapNext
      },
      {
        id: 'tools-dice', radius: 14,
        target: function () { var b = byId('diceRollBtn'); return vis(b && b.closest('.dice-actions')); },
        html: '🎲 <b>주사위</b> — 위 칩에서 <b>1~4·6·8·10·12</b> 또는 <b>직접</b> 범위를 고르고 <b>🎲 주사위 돌리기</b>! 통통 굴러 숫자가 나와요.',
        onEnter: function () { ensureTools('dice'); }, onTap: tapNext
      },
      {
        id: 'tools-draw', radius: 16,
        target: function () { return vis('#drawHero'); },
        html: '🎟️ <b>추억의 뽑기</b> — 번호를 입력해 뽑거나 판의 번호 칸을 누르면 뽑혀요. <b>1·2·3등·꽝</b> 등급과 테마, 반별 시트도 있어요.',
        onEnter: function () { ensureTools('draw'); }, onTap: tapNext
      },
      {
        id: 'tools-dodge', radius: 16,
        target: function () { var b = byId('dodgeDrawBtn'); return vis(b && b.closest('.dodge-hero')); },
        html: '⚡ <b>초능력 피구</b> — 장수(1~6)를 고르고 <b>🃏 카드 뽑기</b>! 카드를 누르면 초능력이 발동하고 <b>⏱ 경기 타이머 · ⚔️ VS 보기 · 📖 카드 설명</b>도 있어요.',
        onEnter: function () { ensureTools('dodge'); }, onTap: tapNext
      },
      {
        id: 'tools-word', radius: 18,
        target: function () { return vis($('#wgMenu .wg-menu-cards')); },
        html: '📝 <b>단어 게임</b> — 🤸 몸으로 말해요 · 🔤 단어 맞추기 · ❓ 스무고개, 3가지 모드! 300개 그림 단어가 들어 있어요.',
        hint: HINT_LAST, onEnter: function () { ensureTools('word'); }, onTap: tapNext
      }
    ];
  }

  /* 📡 실시간 연동 — 판매용 PRO 는 체험(잠김)과 유료(열림)를 나눠서 안내 */
  function buildSyncSteps() {
    if (PRO && !isPaid()) {
      /* 🎁 14일 무료 체험 — 연동은 잠겨 있고, 누르면 💎 유료 장점 팝업 */
      return [
        {
          id: 'sync-locked', radius: 14,
          target: function () { return vis('#syncBtn'); },
          html: '<b>📡 연동</b>은 지금 <b>🔒 잠겨 있어요</b> — 🎁 14일 무료 체험 동안에는 게임·도구만 쓰고, 실시간 연동은 💎 유료 이용권에서 열려요. 눌러 보면 뭐가 좋아지는지 알려드려요!',
          onEnter: ensureHome,
          onTap: function () { closeModals(); rawClick(byId('syncBtn')); next(); }
        },
        {
          id: 'sync-paid', radius: 16,
          target: function () { return vis('#paidModal.show #paidList'); },
          html: '💎 유료가 되면 ① 📡 <b>폰 ↔ TV·PC 실시간 연동</b> ② 📱 한 이용권으로 <b>최대 3대 기기 동시 사용</b>(관장님·사범님 폰 + 교실 PC) ③ ♾️ 기간 제한 없이 계속 사용 + 도장 전용 배지!',
          onEnter: function () { if (!$('#paidModal.show')) rawClick(byId('syncBtn')); },
          onTap: tapNext
        },
        {
          id: 'sync-code', radius: 14,
          target: function () { return vis('#paidModal.show #paidGoCode'); },
          html: '<b>🔑 이용권 코드 등록</b>에서 받으신 <b>CP-XXXX</b> 코드를 넣으면 바로 연동이 열려요. 위쪽 배지(<b>🎁 무료 체험</b>)를 눌러 <b>🔑 내 이용권</b>에서도 바꿀 수 있어요!',
          hint: HINT_LAST,
          onEnter: function () { if (!$('#paidModal.show')) rawClick(byId('syncBtn')); },
          onTap: tapNext
        }
      ];
    }
    return [
      {
        id: 'sync-btn', radius: 14,
        target: function () { return vis('#syncBtn'); },
        html: PRO
          ? '<b>📡 연동</b> — 💎 유료 이용권이라 바로 열려 있어요! 누르면 이 도장의 폰·PC(TV)를 같은 방으로 이어요.'
          : '<b>📡 연동</b> — 누르면 폰과 PC(TV)를 같은 방으로 이어요.',
        onEnter: ensureHome,
        onTap: function () { closeModals(); rawClick(byId('syncBtn')); next(); }
      },
      {
        id: 'sync-room', radius: 14,
        target: function () { return vis('#syncModal.show .room-row'); },
        html: PRO
          ? '이 도장의 방은 <b>이용권 코드</b> 그대로예요. <b>📡 연결하기</b>를 누르면 폰·PC(TV)·태블릿이 실시간으로 함께 움직여요 — 한 이용권당 <b>최대 3대</b>까지!'
          : '<b>방 번호 4자리</b>(예: 0000)를 넣고 <b>📡 연결하기</b>! 폰과 PC(TV)에 같은 번호를 넣으면 폰에서 뽑고 뒤집고 시작한 게 PC에 그대로 떠요.',
        onEnter: function () { if (!$('#syncModal.show')) rawClick(byId('syncBtn')); },
        onTap: tapNext
      },
      {
        id: 'sync-note', radius: 14,
        target: function () { return vis('#syncModal.show .sync-note'); },
        html: PRO
          ? '폰에서 카드를 뽑으면 교실 TV가 그대로 따라오고, 폰 소리는 위 🔊 로 끄면 돼요. <b>🔌 연결 끊기</b>로 언제든 혼자 돌아와요.'
          : '방 번호는 기기에 기억돼 다음에 자동 연결! 폰 소리는 위 🔊 로 끄고, <b>🔌 연결 끊기</b>로 언제든 혼자 돌아와요.',
        hint: HINT_LAST,
        onEnter: function () { if (!$('#syncModal.show')) rawClick(byId('syncBtn')); },
        onTap: tapNext
      }
    ];
  }

  function buildDef(kind) {
    if (kind === 'home') return { steps: buildHomeSteps(), finishMsg: FINISH_MSG_HOME };
    if (kind === 'circuit') return { steps: buildCircuitSteps(), finishMsg: FINISH_MSG };
    if (kind === 'rope') return { steps: buildRopeSteps(), finishMsg: FINISH_MSG };
    if (kind === 'tabata') return { steps: buildTabataSteps(), finishMsg: FINISH_MSG };
    if (kind === 'tools') return { steps: buildToolsSteps(), finishMsg: FINISH_MSG };
    if (kind === 'sync') return { steps: buildSyncSteps(), finishMsg: FINISH_MSG };
    return { steps: buildHomeSteps(), finishMsg: FINISH_MSG_HOME };
  }

  /* ───────────────────────── CSS (가족 공통 모양 · 화이트 카드 테마에 맞춘 선택 창) ───────────────────────── */
  var CSS = '' +
    '.tour-root{position:fixed;inset:0;z-index:1000;pointer-events:none;}' +
    '.tour-root[hidden]{display:none;}' +
    '.tour-pane{position:fixed;pointer-events:auto;background:transparent;cursor:pointer;}' +
    '.tour-ring{position:fixed;border-radius:18px;pointer-events:none;box-shadow:0 0 0 3px #ffffff,0 0 0 7px #ffd60a,0 0 0 9999px rgba(8,16,36,.74);transition:border-radius .15s;}' +
    '.tour-glow{position:fixed;border-radius:22px;pointer-events:none;box-shadow:0 0 26px 10px rgba(255,214,10,.62),inset 0 0 18px rgba(255,255,255,.28);animation:cpTourGlow 1.35s ease-in-out infinite;}' +
    '@keyframes cpTourGlow{0%,100%{opacity:.65;transform:scale(1);}50%{opacity:1;transform:scale(1.035);}}' +
    '.tour-bubble{position:fixed;left:10px;top:10px;width:min(360px,calc(100vw - 20px));box-sizing:border-box;pointer-events:auto;cursor:pointer;background:#ffffff;border-radius:20px;padding:11px 14px 12px;box-shadow:0 16px 44px rgba(8,18,42,.44),0 0 0 2px rgba(255,214,10,.95);animation:cpTourIn .22s cubic-bezier(.2,1.2,.3,1);color:#0f172a;text-align:left;user-select:none;}' +
    '@keyframes cpTourIn{from{opacity:0}to{opacity:1}}' +
    '.tour-arrow{position:absolute;width:16px;height:16px;background:#fff;transform:rotate(45deg);border-radius:3px;}' +
    '.tour-bubble[data-place="below"] .tour-arrow{top:-8px;box-shadow:-1px -1px 0 rgba(255,214,10,.95);}' +
    '.tour-bubble[data-place="above"] .tour-arrow{bottom:-8px;box-shadow:1px 1px 0 rgba(255,214,10,.95);}' +
    '.tour-top{display:flex;align-items:center;gap:8px;margin-bottom:7px;}' +
    '.tour-step-pill{flex:none;display:inline-flex;align-items:center;height:24px;padding:0 10px;border-radius:999px;background:linear-gradient(135deg,#3b8bff,#1f6feb);color:#fff;font-size:11px;font-weight:900;letter-spacing:.02em;font-variant-numeric:tabular-nums;box-shadow:0 3px 8px rgba(47,124,246,.3);}' +
    '.tour-dots{flex:1 1 auto;min-width:0;display:flex;align-items:center;gap:5px;overflow:hidden;}' +
    '.tour-dot{flex:none;width:7px;height:7px;border-radius:50%;background:#dbe4f0;transition:all .18s;}' +
    '.tour-dot.done{background:#9db8ff;}' +
    '.tour-dot.on{width:18px;border-radius:999px;background:#ffb800;}' +
    '.tour-skip{flex:none;height:28px;padding:0 10px;border-radius:999px;background:#f1f5fb;border:1px solid #dbe4f0;color:#5b6b82;font-size:11.5px;font-weight:800;white-space:nowrap;cursor:pointer;}' +
    '.tour-skip:active{background:#e3ebf7;}' +
    '.tour-text{font-size:14px;font-weight:800;line-height:1.5;color:#0f172a;letter-spacing:-.02em;word-break:keep-all;}' +
    '.tour-text b{color:#1c63da;font-weight:900;background:#eaf2ff;padding:0 4px;border-radius:6px;}' +
    '.tour-hint{margin-top:6px;font-size:11px;font-weight:800;color:#1c63da;display:flex;align-items:center;gap:4px;line-height:1.35;word-break:keep-all;}' +
    '.tour-hint:before{content:"👆";font-size:12px;line-height:1;}' +
    '.tour-acts{display:flex;align-items:center;gap:7px;margin-top:10px;}' +
    '.tour-nav{height:40px;border-radius:12px;font-size:13.5px;font-weight:900;letter-spacing:-.01em;cursor:pointer;transition:transform .08s,background .12s;}' +
    '.tour-nav:active{transform:scale(.985);}' +
    '.tour-nav.prev{flex:0 0 auto;min-width:78px;padding:0 14px;border:1.5px solid #dbe4f0;background:#f8fafc;color:#475569;}' +
    '.tour-nav.prev:disabled{opacity:.35;cursor:default;transform:none;}' +
    '.tour-nav.next{flex:1 1 auto;border:0;background:linear-gradient(135deg,#3b8bff,#1f6feb);color:#fff;box-shadow:0 5px 14px rgba(47,124,246,.3);}' +
    '.tour-nav.next:disabled{opacity:.55;}' +
    /* 건너뛰기 안내 카드 */
    '.pnotice-root{position:fixed;inset:0;z-index:1200;display:flex;align-items:center;justify-content:center;padding:24px;}' +
    '.pnotice-backdrop{position:absolute;inset:0;background:rgba(8,16,36,.55);backdrop-filter:blur(3px);animation:cpTourFade .16s;}' +
    '.pnotice-card{position:relative;width:100%;max-width:330px;box-sizing:border-box;background:#fff;border-radius:24px;padding:22px 20px 18px;text-align:center;box-shadow:0 22px 60px rgba(8,18,42,.4);animation:cpTourPop .28s cubic-bezier(.2,1.2,.3,1);color:#0f172a;}' +
    '.pnotice-ico{width:52px;height:52px;border-radius:50%;margin:0 auto 10px;display:grid;place-items:center;font-size:26px;background:linear-gradient(135deg,#eaf2ff,#fff3c4);}' +
    '.pnotice-msg{margin:0 0 16px;font-size:14px;font-weight:800;line-height:1.55;color:#0f172a;letter-spacing:-.02em;word-break:keep-all;}' +
    '.pnotice-ok{width:100%;height:46px;border-radius:13px;border:0;background:linear-gradient(135deg,#3b8bff,#1f6feb);color:#fff;font-size:14.5px;font-weight:900;box-shadow:0 5px 14px rgba(47,124,246,.3);cursor:pointer;}' +
    '.pnotice-ok:active{transform:scale(.98);}' +
    '@keyframes cpTourFade{from{opacity:0}to{opacity:1}}' +
    '@keyframes cpTourPop{from{transform:scale(.9) translateY(8px);opacity:0}to{transform:none;opacity:1}}' +
    /* 축하 색종이 */
    '.confetti-root{position:fixed;inset:0;z-index:1300;pointer-events:none;overflow:hidden;}' +
    '.confetti-root i{position:absolute;top:-12vh;border-radius:2px;opacity:.95;animation:cpConfettiFall linear forwards;}' +
    '@keyframes cpConfettiFall{0%{transform:translateY(0) rotate(0deg);opacity:1;}100%{transform:translateY(118vh) rotate(720deg);opacity:.85;}}' +
    /* 📖 튜토리얼 선택 창 (밝은 카드 테마) */
    '.cp-picker{position:fixed;inset:0;z-index:1100;display:none;align-items:center;justify-content:center;padding:14px;}' +
    '.cp-picker.show{display:flex;}' +
    '.cp-picker-bg{position:absolute;inset:0;background:rgba(8,16,36,.62);backdrop-filter:blur(4px);animation:cpTourFade .18s;}' +
    '.cp-picker-card{position:relative;width:min(460px,100%);max-height:92dvh;overflow-y:auto;box-sizing:border-box;border-radius:24px;background:linear-gradient(180deg,#ffffff 0%,#f7fbff 100%);padding:18px 15px 14px;box-shadow:0 26px 70px rgba(8,18,42,.42);animation:cpTourPop .26s cubic-bezier(.2,1.2,.3,1);color:#0f172a;}' +
    '.cp-picker-x{position:absolute;top:12px;right:12px;width:34px;height:34px;border-radius:11px;border:1px solid #dbe4f0;background:#f8fafc;color:#64748b;font-size:15px;font-weight:900;line-height:1;display:grid;place-items:center;cursor:pointer;}' +
    '.cp-picker-head{padding-right:38px;}' +
    '.cp-picker-head h2{margin:0 0 4px;font-size:19px;font-weight:900;letter-spacing:-.02em;color:#0f172a;}' +
    '.cp-picker-head p{margin:0 0 12px;font-size:12px;font-weight:700;color:#64748b;line-height:1.45;word-break:keep-all;}' +
    '.cp-tile{display:flex;align-items:center;gap:10px;width:100%;box-sizing:border-box;padding:9px 11px;border-radius:16px;background:#f8fbff;border:1.5px solid #dbe8fb;text-align:left;margin:0 0 7px;transition:transform .08s,border-color .12s,background .12s;cursor:pointer;}' +
    '.cp-tile:hover{transform:translateY(-1px);border-color:#a9c8fb;background:#f1f7ff;}' +
    '.cp-tile:active{transform:scale(.99);}' +
    '.cp-tile-ico{flex:none;width:42px;height:42px;border-radius:13px;display:grid;place-items:center;font-size:21px;line-height:1;}' +
    '.cp-tile-body{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px;}' +
    '.cp-tile-body b{font-size:13.5px;font-weight:900;letter-spacing:-.02em;color:#0f172a;word-break:keep-all;}' +
    '.cp-tile-body small{font-size:11px;font-weight:700;color:#64748b;line-height:1.4;word-break:keep-all;}' +
    '.cp-tile-tag{flex:none;padding:4px 8px;border-radius:999px;font-size:10px;font-weight:900;white-space:nowrap;}' +
    '.cp-tile-tag.lock{color:#92400e;background:#fff3d6;border:1px solid #fcd34d;}' +
    '.cp-tile-tag.paid{color:#047857;background:#ecfdf5;border:1px solid #6ee7b7;}' +
    '.cp-tile-chev{flex:none;color:#b3c0d2;font-size:18px;font-weight:800;line-height:1;}' +
    '.cp-picker-foot{margin-top:4px;}' +
    '.cp-picker-close{width:100%;height:44px;border-radius:13px;border:1.5px solid #dbe4f0;background:#f8fafc;color:#475569;font-size:14px;font-weight:900;cursor:pointer;}' +
    '.cp-picker-close:active{background:#eef2f7;}';

  function injectCss() {
    if (byId('cpTourStyle')) return;
    var st = document.createElement('style');
    st.id = 'cpTourStyle';
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  /* ───────────────────────── 스포트라이트 오버레이 ───────────────────────── */
  function ensureOverlay() {
    injectCss();
    if (T.root) return;
    var root = document.createElement('div');
    root.id = 'cpTourRoot';
    root.className = 'tour-root';
    root.hidden = true;
    root.innerHTML =
      '<div class="tour-pane" data-pane="top"></div>' +
      '<div class="tour-pane" data-pane="bottom"></div>' +
      '<div class="tour-pane" data-pane="left"></div>' +
      '<div class="tour-pane" data-pane="right"></div>' +
      '<div class="tour-glow" id="tourGlow" aria-hidden="true"></div>' +
      '<div class="tour-ring" id="tourRing" aria-hidden="true"></div>' +
      '<div class="tour-bubble" id="tourBubble" role="dialog" aria-label="' + esc(APP_NAME) + ' 사용법 안내" data-place="below">' +
        '<div class="tour-arrow" id="tourArrow" aria-hidden="true"></div>' +
        '<div class="tour-top">' +
          '<span class="tour-step-pill" id="tourStepPill">1 / 6</span>' +
          '<div class="tour-dots" id="tourDots" aria-hidden="true"></div>' +
          '<button type="button" class="tour-skip" id="tourSkip">건너뛰기</button>' +
        '</div>' +
        '<div class="tour-text" id="tourText"></div>' +
        '<div class="tour-hint" id="tourHint"></div>' +
        '<div class="tour-acts">' +
          '<button type="button" class="tour-nav prev" id="tourPrev" aria-label="이전 단계">◀ 이전</button>' +
          '<button type="button" class="tour-nav next" id="tourNext" aria-label="다음 단계">다음 ▶</button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(root);
    T.root = root;
    T.ring = byId('tourRing');
    T.glow = byId('tourGlow');
    T.bubble = byId('tourBubble');
    T.arrow = byId('tourArrow');
    T.panes = {
      top: root.querySelector('[data-pane="top"]'),
      bottom: root.querySelector('[data-pane="bottom"]'),
      left: root.querySelector('[data-pane="left"]'),
      right: root.querySelector('[data-pane="right"]')
    };
    Object.keys(T.panes).forEach(function (k) {
      T.panes[k].addEventListener('click', function (e) {
        e.preventDefault(); e.stopPropagation();
        activateStep();
      });
    });
    /* 말풍선 카드 탭 → 다음. 단추(건너뛰기·이전·다음)는 자기 리스너가 처리 */
    T.bubble.addEventListener('click', function (e) {
      if (e.target && e.target.closest && e.target.closest('#tourSkip, #tourPrev, #tourNext')) return;
      e.preventDefault(); e.stopPropagation();
      activateStep();
    });
    byId('tourSkip').addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      if (e.stopImmediatePropagation) e.stopImmediatePropagation();
      blurActive();
      skipTour();
    });
    byId('tourPrev').addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      if (e.stopImmediatePropagation) e.stopImmediatePropagation();
      blurActive();
      prev();
    });
    byId('tourNext').addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      if (e.stopImmediatePropagation) e.stopImmediatePropagation();
      blurActive();
      activateStep();
    });
  }
  function blurActive() { try { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); } catch (e) {} }

  function renderStep(step) {
    byId('tourStepPill').textContent = step.num + ' / ' + T.total;
    byId('tourText').innerHTML = step.html || '';
    byId('tourHint').textContent = step.hint || HINT_NEXT;
    var nextBtn = byId('tourNext');
    var isLast = step.num >= T.total;
    nextBtn.textContent = isLast ? '완료 🎉' : '다음 ▶';
    nextBtn.setAttribute('aria-label', isLast ? '튜토리얼 완료' : '다음 단계');
    byId('tourPrev').disabled = step.num <= 1;
    var d = '';
    for (var i = 1; i <= T.total; i++) {
      d += '<span class="tour-dot' + (i < step.num ? ' done' : (i === step.num ? ' on' : '')) + '"></span>';
    }
    byId('tourDots').innerHTML = d;
    if (T.ring && T.glow) {
      var r = (step.radius || 16) + 'px';
      T.ring.style.borderRadius = r;
      T.glow.style.borderRadius = ((step.radius || 16) + 4) + 'px';
    }
    T.root.dataset.step = step.id;
    T.root.dataset.num = String(step.num);
    T.root.dataset.total = String(T.total);
  }

  /* ───────────────────────── 위치 계산 엔진 ───────────────────────── */
  function setRect(el, x, y, w, h) {
    el.style.left = Math.round(x) + 'px';
    el.style.top = Math.round(y) + 'px';
    el.style.width = Math.max(0, Math.round(w)) + 'px';
    el.style.height = Math.max(0, Math.round(h)) + 'px';
  }
  function measureBubble() {
    var b = T.bubble;
    b.style.visibility = 'hidden';
    b.style.animation = 'none';
    b.style.width = '';
    var r = b.getBoundingClientRect();
    T.bubbleSize = { w: r.width || 340, h: r.height || 200 };
    b.style.visibility = '';
    b.style.animation = '';
  }
  function scrollableAncestor(el) {
    var p = el && el.parentElement;
    while (p && p !== document.body && p !== document.documentElement) {
      var cs = null;
      try { cs = getComputedStyle(p); } catch (e) {}
      if (cs && (/(auto|scroll)/.test(cs.overflowY) || /(auto|scroll)/.test(cs.overflowX))) {
        if (p.scrollHeight > p.clientHeight + 4 || p.scrollWidth > p.clientWidth + 4) return p;
      }
      p = p.parentElement;
    }
    return null;
  }
  function scrollTargetIntoView(el) {
    var sc = scrollableAncestor(el);
    if (!sc) return;
    var cr = sc.getBoundingClientRect();
    var er = el.getBoundingClientRect();
    var vh = window.innerHeight || document.documentElement.clientHeight;
    var vw = window.innerWidth || document.documentElement.clientWidth;
    var bh = (T.bubbleSize && T.bubbleSize.h) || 200;
    var need = bh + GAP + 10;
    var out = er.top < Math.max(cr.top, 0) + 4 || er.bottom > Math.min(cr.bottom, vh) - 4 || er.left < 0 || er.right > vw;
    var noRoom = ((er.top - VM) < need) && ((vh - er.bottom - VM) < need);
    if (out || noRoom) {
      try { el.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'auto' }); }
      catch (e) { try { el.scrollIntoView(); } catch (e2) {} }
    }
  }
  function layoutOverlay(el, step) {
    var vw = window.innerWidth || document.documentElement.clientWidth;
    var vh = window.innerHeight || document.documentElement.clientHeight;
    var r = el.getBoundingClientRect();
    var x0 = clamp(r.left - HOLE_PAD, 0, vw);
    var y0 = clamp(r.top - HOLE_PAD, 0, vh);
    var x1 = clamp(r.right + HOLE_PAD, 0, vw);
    var y1 = clamp(r.bottom + HOLE_PAD, 0, vh);
    var w = Math.max(0, x1 - x0), h = Math.max(0, y1 - y0);

    var key = [Math.round(x0), Math.round(y0), Math.round(w), Math.round(h), vw, vh, step.id, T.bubbleSize.h].join('|');
    if (key === T.lastKey) return;
    T.lastKey = key;

    setRect(T.ring, x0, y0, w, h);
    setRect(T.glow, x0 - 3, y0 - 3, w + 6, h + 6);
    setRect(T.panes.top, 0, 0, vw, y0);
    setRect(T.panes.bottom, 0, y1, vw, Math.max(0, vh - y1));
    setRect(T.panes.left, 0, y0, x0, h);
    setRect(T.panes.right, x1, y0, Math.max(0, vw - x1), h);

    var bw = T.bubbleSize.w, bh = T.bubbleSize.h;
    var spaceBelow = vh - y1 - VM;
    var spaceAbove = y0 - VM;
    var place;
    if (step.placement === 'below') place = 'below';
    else if (step.placement === 'above') place = 'above';
    else if (spaceBelow >= bh + GAP) place = 'below';
    else if (spaceAbove >= bh + GAP) place = 'above';
    else place = (spaceBelow >= spaceAbove) ? 'below' : 'above';

    var top = place === 'below' ? (y1 + GAP) : (y0 - GAP - bh);
    top = clamp(top, VM, Math.max(VM, vh - VM - bh));
    var overlaps = !(top + bh <= y0 - 2 || top >= y1 + 2);
    if (overlaps) {
      var other = place === 'below' ? 'above' : 'below';
      var raw = other === 'below' ? (y1 + GAP) : (y0 - GAP - bh);
      var otop = clamp(raw, VM, Math.max(VM, vh - VM - bh));
      if (otop + bh <= y0 - 2 || otop >= y1 + 2) { place = other; top = otop; }
    }
    var left = clamp((r.left + r.right) / 2 - bw / 2, VM, Math.max(VM, vw - VM - bw));

    T.bubble.dataset.place = place;
    T.bubble.style.left = Math.round(left) + 'px';
    T.bubble.style.top = Math.round(top) + 'px';

    var cx = clamp((r.left + r.right) / 2 - left, 22, Math.max(22, bw - 22));
    var ax = clamp(cx - 8, 12, Math.max(12, bw - 26));
    T.arrow.style.left = Math.round(ax) + 'px';
    if (place === 'below') { T.arrow.style.top = '-8px'; T.arrow.style.bottom = ''; }
    else { T.arrow.style.bottom = '-8px'; T.arrow.style.top = ''; }
  }

  function tick() {
    if (!T.active) return;
    var vk = (window.innerWidth || 0) + 'x' + (window.innerHeight || 0);
    if (vk !== T.vpKey) { T.vpKey = vk; T.needSize = true; T.needScroll = true; T.lastKey = ''; }
    var step = T.steps[T.stepIndex];
    if (step) {
      var el = null;
      try { el = step.target && step.target(); } catch (e) { el = null; }
      if (el && el.getBoundingClientRect) {
        var rr = el.getBoundingClientRect();
        if (rr.width < 2 || rr.height < 2) el = null;
      } else { el = null; }
      if (el) {
        T.missing = 0;
        if (T.needSize) { measureBubble(); T.needSize = false; }
        if (T.needScroll) { T.needScroll = false; scrollTargetIntoView(el); }
        if (T.needScroll) { T.needScroll = false; }   /* 스크롤 직후 좌표로 한 번 더 잡음 */
        layoutOverlay(el, step);
        T.root.dataset.found = '1';
        T.ring.style.opacity = '1';
        T.glow.style.opacity = '';
      } else {
        T.missing++;
        T.root.dataset.found = '0';
        T.ring.style.opacity = '0';
        T.glow.style.opacity = '0';
        /* 화면 전환·카드 뽑기·뒤집기가 늦게 끝난 경우 0.5초마다 한 번씩 다시 준비 (반복 가능) */
        if (T.missing > 0 && T.missing % 30 === 0) {
          try { if (step.onEnter) step.onEnter(); } catch (e) {}
          T.needSize = true; T.needScroll = true; T.lastKey = '';
        }
      }
    }
    T.raf = requestAnimationFrame(tick);
  }

  /* ───────────────────────── 흐름 제어 ───────────────────────── */
  function curStep() { if (!T.active) return null; return T.steps[T.stepIndex] || null; }
  function activateStep() {
    if (!T.active || T.busy) return;
    var step = curStep();
    if (!step) return;
    T.busy = true;
    try {
      if (step.onTap) step.onTap();
      else next();
    } catch (e) {}
    setTimeout(function () { T.busy = false; }, 70);
  }
  function next() { if (!T.active) return; gotoStep(T.stepIndex + 1); }
  function prev() {
    if (!T.active || T.busy) return;
    if (T.stepIndex <= 0) return;
    var cur = curStep();
    try { if (cur && cur.onLeave) cur.onLeave(); } catch (e) {}
    gotoStep(T.stepIndex - 1);
  }
  function gotoStep(index) {
    if (!T.active) return;
    if (index >= T.steps.length) { finishTour(T.finishMsg); return; }
    if (index < 0) index = 0;
    T.stepIndex = index;
    var step = T.steps[index];
    try { if (step.onEnter) step.onEnter(); } catch (e) {}
    renderStep(step);
    T.lastKey = '';
    T.needScroll = true;
    T.needSize = true;
    T.missing = 0;
    T.retried = false;
  }

  function startTour(kind) {
    if (T.active) return;
    if (PRO && isLocked()) return;
    var want = kind || 'home';
    var def = buildDef(want);
    if (!def.steps.length) return;
    ensureOverlay();
    closePicker(true);
    hideIntro();
    markDone();
    ensureHome();
    var t = byId('toast');
    if (t) { clearTimeout(t._tm); t.classList.remove('show'); }
    T.keepDiff = '';
    T.prevQuiet = !!window.__cpTourQuiet;
    try { window.__cpTourQuiet = true; } catch (e) {}
    T.kind = want;
    T.finishMsg = def.finishMsg || FINISH_MSG;
    T.steps = def.steps;
    T.steps.forEach(function (s, i) { s.num = i + 1; });
    T.total = def.steps.length;
    T.active = true;
    T.stepIndex = -1;
    T.busy = false;
    T.missing = 0;
    T.retried = false;
    T.lastKey = '';
    T.vpKey = '';
    T.needSize = true;
    T.needScroll = true;
    T.root.hidden = false;
    T.root.dataset.kind = want;
    T.root.dataset.found = '0';
    document.body.classList.add('cp-tour-on');
    gotoStep(0);
    cancelAnimationFrame(T.raf);
    T.raf = requestAnimationFrame(tick);
  }

  function cleanupTour() {
    var step = curStep();
    try { if (step && step.onLeave) step.onLeave(); } catch (e) {}
    cancelAnimationFrame(T.raf);
    T.raf = 0;
    if (T.root) T.root.hidden = true;
    T.active = false;
    T.stepIndex = -1;
    T.busy = false;
    T.missing = 0;
    document.body.classList.remove('cp-tour-on');
    closeModals();
    restoreDifficulty();
    ensureHome();
    try { window.__cpTourQuiet = T.prevQuiet; } catch (e) {}
    markDone();
    hideIntro();
  }

  function finishTour(msg) {
    if (!T.active) return;
    var m = msg || T.finishMsg || FINISH_MSG;
    cleanupTour();
    toast(m);
    confetti();
  }
  function skipTour() {
    if (!T.active) return;
    cleanupTour();
    showSkipNotice();
  }

  /* ───────────────────────── 건너뛰기 안내 카드 · 축하 색종이 ───────────────────────── */
  function removeSkipNotice() {
    var old = byId('cpTourNotice');
    if (old && old.parentNode) old.parentNode.removeChild(old);
    if (noticeKeyHandler) {
      try { window.removeEventListener('keydown', noticeKeyHandler, true); } catch (e) {}
      noticeKeyHandler = null;
    }
  }
  function showSkipNotice() {
    removeSkipNotice();
    var wrap = document.createElement('div');
    wrap.id = 'cpTourNotice';
    wrap.className = 'pnotice-root';
    wrap.innerHTML =
      '<div class="pnotice-backdrop" id="cpNoticeBackdrop"></div>' +
      '<div class="pnotice-card" role="dialog" aria-modal="true" aria-labelledby="cpNoticeMsg">' +
        '<div class="pnotice-ico" aria-hidden="true">📖</div>' +
        '<p class="pnotice-msg" id="cpNoticeMsg">' + SKIP_MSG + '</p>' +
        '<button type="button" class="pnotice-ok" id="cpNoticeOk">확인</button>' +
      '</div>';
    document.body.appendChild(wrap);
    var close = function () { removeSkipNotice(); };
    byId('cpNoticeOk').addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); close(); });
    byId('cpNoticeBackdrop').addEventListener('click', function (e) { e.preventDefault(); close(); });
    noticeKeyHandler = function (e) {
      if (e.key === 'Escape' || e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); close(); }
    };
    window.addEventListener('keydown', noticeKeyHandler, true);
  }
  function confetti() {
    try {
      var old = byId('cpConfetti');
      if (old && old.parentNode) old.parentNode.removeChild(old);
      var wrap = document.createElement('div');
      wrap.id = 'cpConfetti';
      wrap.className = 'confetti-root';
      wrap.setAttribute('aria-hidden', 'true');
      var colors = ['#ffd60a', '#3b8bff', '#12c4a3', '#ff7aa8', '#ff9f43', '#9b7bff'];
      var html = '';
      for (var i = 0; i < 42; i++) {
        var l = 6 + Math.random() * 88;
        var d = 0.9 + Math.random() * 0.9;
        var dl = Math.random() * 0.25;
        var c = colors[i % colors.length];
        var rot = Math.round(Math.random() * 360);
        var w = 6 + Math.round(Math.random() * 5);
        var h = 9 + Math.round(Math.random() * 6);
        html += '<i style="left:' + l.toFixed(1) + 'vw;width:' + w + 'px;height:' + h + 'px;background:' + c +
          ';animation-duration:' + d.toFixed(2) + 's;animation-delay:' + dl.toFixed(2) + 's;transform:rotate(' + rot + 'deg)"></i>';
      }
      wrap.innerHTML = html;
      document.body.appendChild(wrap);
      setTimeout(function () { try { if (wrap.parentNode) wrap.parentNode.removeChild(wrap); } catch (e) {} }, 2400);
    } catch (e) {}
  }

  /* ───────────────────────── 📖 튜토리얼 선택 창 ───────────────────────── */
  function ensurePicker() {
    if (pickerEl) return pickerEl;
    var wrap = document.createElement('div');
    wrap.id = 'cpTourPicker';
    wrap.className = 'cp-picker';
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-label', '튜토리얼 선택');
    wrap.innerHTML =
      '<div class="cp-picker-bg" data-tp-close="1"></div>' +
      '<div class="cp-picker-card" role="document">' +
        '<button type="button" class="cp-picker-x" data-tp-close="1" aria-label="튜토리얼 닫기">✕</button>' +
        '<div class="cp-picker-head">' +
          '<h2>📖 튜토리얼</h2>' +
          '<p>보고 싶은 기능을 누르면 화면에서 반짝이는 곳을 하나씩 알려드려요!</p>' +
        '</div>' +
        '<div id="cpPickerBody"></div>' +
        '<div class="cp-picker-foot"><button type="button" class="cp-picker-close" data-tp-close="1">닫기</button></div>' +
      '</div>';
    document.body.appendChild(wrap);
    pickerEl = wrap;
    wrap.addEventListener('click', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[data-tp-close], [data-tpk]') : null;
      if (!t || !wrap.contains(t)) return;
      if (t.hasAttribute('data-tp-close')) { e.preventDefault(); closePicker(); return; }
      var kind = t.getAttribute('data-tpk');
      if (!kind) return;
      e.preventDefault();
      closePicker(true);
      setTimeout(function () { if (!T.active) startTour(kind); }, 140);
    });
    return wrap;
  }
  function renderPicker() {
    if (!pickerEl) return;
    var body = pickerEl.querySelector('#cpPickerBody');
    if (!body) return;
    var paid = PRO && isPaid();
    var html = '';
    for (var i = 0; i < SUBJECTS.length; i++) {
      var s = SUBJECTS[i];
      var sub = s.sub;
      var tag = '';
      if (s.id === 'sync' && PRO) {
        if (paid) { sub = SYNC_SUB_PAID; tag = '<span class="cp-tile-tag paid">💎 유료 열림</span>'; }
        else { sub = SYNC_SUB; tag = '<span class="cp-tile-tag lock">🔒 체험 중 잠금</span>'; }
      }
      html += '<button type="button" class="cp-tile" data-tpk="' + s.id + '" data-tile="' + s.id + '" aria-label="' + esc(s.title) + ' 사용법 보기">' +
        '<span class="cp-tile-ico" style="background:' + s.tint + '" aria-hidden="true">' + s.ico + '</span>' +
        '<span class="cp-tile-body"><b>' + s.ico + ' ' + esc(s.title) + '</b><small>' + esc(sub) + '</small></span>' +
        tag + '<span class="cp-tile-chev" aria-hidden="true">›</span>' +
        '</button>';
    }
    body.innerHTML = html;
    pickerEl.dataset.license = PRO ? (paid ? 'paid' : 'trial') : 'free';
  }
  function openPicker() {
    if (T.active) return;
    if (PRO && isLocked()) return;
    ensurePicker();
    renderPicker();
    pickerOpen = true;
    pickerEl.classList.add('show');
    hideIntro();
    markDone();
  }
  function closePicker(immediate) {
    if (!pickerEl) { pickerOpen = false; return; }
    pickerOpen = false;
    pickerEl.classList.remove('show');
  }

  /* ───────────────────────── 첫 방문 안내 카드 (조용한 · 가리지 않음) ───────────────────────── */
  function hideIntro() { var el = byId('tourIntro'); if (el) el.hidden = true; }
  function showIntroIfNeeded() {
    if (readDone()) return;
    var el = byId('tourIntro');
    if (el) el.hidden = false;
  }
  function dismissIntro() {
    markDone();
    hideIntro();
  }

  /* ───────────────────────── 전역 이벤트 ───────────────────────── */
  function bindGlobal() {
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      if (T.synth) return;   /* 튜토리얼이 대신 누르는 클릭은 그대로 통과 */
      if (T.active) {
        if (t.closest('#cpTourRoot')) return;   /* 말풍선·건너뛰기·이전/다음은 자기 리스너 */
        var step = curStep();
        if (!step) return;
        var el = null;
        try { el = step.target && step.target(); } catch (err) { el = null; }
        if (el && (t === el || (el.contains && el.contains(t)))) {
          e.preventDefault();
          if (e.stopPropagation) e.stopPropagation();
          if (e.stopImmediatePropagation) e.stopImmediatePropagation();
          activateStep();
          return;
        }
        if (!t.closest('#cpTourNotice')) {
          e.preventDefault();
          if (e.stopPropagation) e.stopPropagation();
          if (e.stopImmediatePropagation) e.stopImmediatePropagation();
          activateStep();
        }
        return;
      }
      if (pickerOpen) return;   /* 선택 창 안 클릭은 선택 창 리스너가 */
      if (t.closest('#tourBtn')) {
        e.preventDefault();
        if (e.stopPropagation) e.stopPropagation();
        openPicker();
        return;
      }
      if (t.closest('#tourIntroGo')) {
        e.preventDefault();
        openPicker();
        return;
      }
      if (t.closest('#tourIntroNever')) {
        e.preventDefault();
        dismissIntro();
        return;
      }
    }, true);

    window.addEventListener('keydown', function (e) {
      if (noticeKeyHandler) return;
      if (pickerOpen) {
        if (e.key === 'Escape') {
          e.preventDefault();
          if (e.stopPropagation) e.stopPropagation();
          if (e.stopImmediatePropagation) e.stopImmediatePropagation();
          closePicker();
        } else if (e.key.length === 1 || e.key === 'Backspace' || e.key.indexOf('Arrow') === 0) {
          if (e.stopPropagation) e.stopPropagation();
          if (e.stopImmediatePropagation) e.stopImmediatePropagation();
        }
        return;
      }
      if (!T.active) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        if (e.stopPropagation) e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();
        skipTour();
        return;
      }
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        if (e.stopPropagation) e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();
        prev();
        return;
      }
      if (e.key === 'ArrowRight' || e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        if (e.stopPropagation) e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();
        activateStep();
        return;
      }
      if (e.key.length === 1 || e.key === 'Backspace' || e.key.indexOf('Arrow') === 0) {
        e.preventDefault();
        if (e.stopPropagation) e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();
      }
    }, true);
  }

  /* ───────────────────────── 시작 ───────────────────────── */
  function boot() {
    injectCss();
    bindGlobal();
    showIntroIfNeeded();
  }

  window.CircuitPickTour = {
    version: VERSION,
    isPro: PRO,
    start: function (kind) { startTour(kind || 'home'); },
    skip: function () { skipTour(); },
    finish: function () { finishTour(T.finishMsg); },
    next: function () { activateStep(); },
    prev: function () { prev(); },
    openPicker: function () { openPicker(); },
    closePicker: function () { closePicker(); },
    isActive: function () { return T.active; },
    isPickerOpen: function () { return pickerOpen; },
    isDone: readDone,
    markDone: markDone,
    dismissIntro: dismissIntro,
    introShown: function () { var el = byId('tourIntro'); return !!(el && !el.hidden); },
    current: function () {
      var s = curStep();
      return s ? { id: s.id, num: s.num, total: T.total, kind: T.kind } : null;
    },
    targetEl: function () {
      var s = curStep();
      try { return (s && s.target) ? s.target() : null; } catch (e) { return null; }
    },
    kinds: SUBJECTS.map(function (s) { return s.id; }),
    subjectInfo: function (id) {
      for (var i = 0; i < SUBJECTS.length; i++) if (SUBJECTS[i].id === id) return SUBJECTS[i];
      return null;
    },
    isTrial: isTrial,
    isPaid: isPaid,
    quiet: function () { return !!window.__cpTourQuiet; },
    toast: toast
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
