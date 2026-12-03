/*!
 * CIRCUIT PICK - 화면 조작
 * 카드 뽑기 · 뒤집기 · 서킷 타이머 · 종목 관리
 */
(function () {
  'use strict';

  var C = window.CircuitCore;
  var Sfx = window.Sfx;

  /* 기본 종목 일러스트 (img/ex/{id}.webp) — 내 종목은 그림 없이 배지로 표시 */
  var EX_ART = {};
  C.DECK.forEach(function (e) { EX_ART[e.id] = 'img/ex/' + e.id + '.webp'; });

  function exerciseArt(c) {
    var src = EX_ART[c.id];
    if (src) {
      return '<img class="ex-art" src="' + src + '" alt="' + esc(c.name) + '"' +
        ' width="512" height="512" loading="eager" decoding="async" draggable="false">';
    }
    return '<span class="ex-badge" aria-hidden="true">' + (c.emoji || '🥋') + '</span>';
  }

  var LS = {
    custom: 'cp_custom_v2',
    disabled: 'cp_disabled_v2',
    hidden: 'cp_hidden_v1',
    customV1: 'cp_custom_v1',
    disabledV1: 'cp_disabled_v1',
    settings: 'cp_settings_v1',
    tabata: 'cp_tabata_v1'
  };

  var App = {
    view: 'home',
    mode: C.DEFAULT_MODE,
    count: C.DEFAULT_COUNT,
    difficulty: C.DEFAULT_DIFFICULTY,
    sound: true,
    timerSec: 30,
    mix: { b: 0, i: 0, a: 0 },
    custom: { circuit: [], rope: [] },
    disabled: { circuit: [], rope: [] },
    hidden: { circuit: [], rope: [] },
    tabata: { workout: 20, rest: 10, rounds: 8, volume: 0.7, display: 'group' },
    tabataQueue: [],
    /* 타바타에서 뒤로 나올 때 돌아갈 카드 모드 ('circuit'/'rope', 홈에서 들어왔으면 '') */
    tabataReturnMode: '',
    tabataReturnTo: '',
    cards: [],
    phase: 'idle',
    reduced: false,
    drawToken: 0,
    flipToken: 0,
    armDel: null
  };

  var Form = {
    cat: 'taekwondo',
    tiers: ['beginner', 'intermediate', 'advanced'],
    emoji: C.PRESET_EMOJI[0]
  };

  var Timer = {
    stations: [],
    idx: 0,
    endAt: 0,
    remain: 0,
    total: 0,
    running: false,
    paused: false,
    raf: 0,
    lastSec: -1,
    rounds: 0
  };

  var el = {};

  /* =========================================================
   * 도우미
   * ======================================================= */
  function $(s) { return document.querySelector(s); }
  function $$(s, root) { return Array.prototype.slice.call((root || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function num(v, d) { var n = Number(v); return isFinite(n) ? n : d; }

  /* 긴 이름은 카드 안에서 글씨를 줄입니다 (6·8·10자 이상) */
  function nameLenClass(name) {
    var n = String(name || '').replace(/\s+/g, '').length;
    return n >= 10 ? ' len10' : (n >= 8 ? ' len8' : (n >= 6 ? ' len6' : ''));
  }

  /* 글자 폭을 em 단위로 어림 (한글 1em · 영문/숫자 약 0.6em) — 줄넘기 이름 크기 자동 */
  function wordEm(name) {
    var w = 0;
    String(name || '').split('').forEach(function (ch) {
      if (ch === ' ') w += 0.34;
      else if (/[A-Za-z0-9.\-+~]/.test(ch)) w += 0.62;
      else w += 1;
    });
    return Math.max(1, Math.round(w * 100) / 100);
  }

  /* 줄넘기는 그림 대신 이름을 크게 (타바타 구역 카드 · 다같이) */
  function isRopeExercise(ex) {
    return !!(ex && (ex.cat === 'rope' || ex.rope));
  }

  function toast(msg, ms) {
    if (!el.toast) return;
    el.toast.textContent = msg;
    el.toast.classList.add('show');
    clearTimeout(el.toast._tm);
    el.toast._tm = setTimeout(function () { el.toast.classList.remove('show'); }, ms || 2400);
  }

  /* =========================================================
   * 저장 / 불러오기
   * ======================================================= */
  function safeGet(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }
  function safeSet(key, val) {
    try { localStorage.setItem(key, val); } catch (e) {}
  }

  function loadState() {
    try {
      var s = JSON.parse(safeGet(LS.settings) || '{}') || {};
      App.mode = C.normalizeMode(s.mode);
      App.count = C.clampCount(s.count);
      App.difficulty = C.normalizeDifficulty(s.difficulty);
      App.sound = s.sound !== false;
      var sec = num(s.timerSec, 30);
      App.timerSec = C.TIMER_PRESETS.indexOf(sec) >= 0 ? sec : 30;
      App.mix = C.normalizeMix(s.mix);
    } catch (e) {}
    loadTabata();
    App.custom = readModeMap(LS.custom, LS.customV1, function (x) { return x && x.name && x.target; });
    App.disabled = readModeMap(LS.disabled, LS.disabledV1, function (x) { return typeof x === 'string'; });
    App.disabled.circuit = App.disabled.circuit.map(String);
    App.disabled.rope = App.disabled.rope.map(String);
    /* 지운 종목(기본 목록에서 완전히 뺀 종목) */
    App.hidden = readModeMap(LS.hidden, '', function (x) { return typeof x === 'string'; });
    App.hidden.circuit = App.hidden.circuit.map(String);
    App.hidden.rope = App.hidden.rope.map(String);
  }

  function readModeMap(key, legacyKey, keep) {
    var out = { circuit: [], rope: [] };
    try {
      var raw = JSON.parse(safeGet(key) || 'null');
      if (Array.isArray(raw)) {
        out.circuit = raw.filter(keep);
      } else if (raw && typeof raw === 'object') {
        out.circuit = Array.isArray(raw.circuit) ? raw.circuit.filter(keep) : [];
        out.rope = Array.isArray(raw.rope) ? raw.rope.filter(keep) : [];
      } else {
        var old = JSON.parse(safeGet(legacyKey) || 'null');
        if (Array.isArray(old)) out.circuit = old.filter(keep);
      }
    } catch (e) {}
    return out;
  }

  function saveSettings() {
    safeSet(LS.settings, JSON.stringify({
      mode: App.mode, count: App.count, difficulty: App.difficulty, sound: App.sound, timerSec: App.timerSec, mix: App.mix
    }));
  }
  function saveCustom() { safeSet(LS.custom, JSON.stringify(App.custom)); }
  function saveDisabled() { safeSet(LS.disabled, JSON.stringify(App.disabled)); }
  function saveHidden() { safeSet(LS.hidden, JSON.stringify(App.hidden)); }

  /* ---------- 타바타 설정 저장 ---------- */
  function loadTabata() {
    try {
      var s = JSON.parse(safeGet(LS.tabata) || '{}') || {};
      var n = C.normalizeTabata(s);
      App.tabata = {
        workout: n.workout,
        rest: n.rest,
        rounds: n.rounds,
        volume: Math.max(0, Math.min(1, num(s.volume, 0.7))),
        display: C.normalizeTabataView(s.display)
      };
    } catch (e) {}
  }
  function saveTabata() {
    safeSet(LS.tabata, JSON.stringify({
      workout: App.tabata.workout, rest: App.tabata.rest,
      rounds: App.tabata.rounds, volume: App.tabata.volume,
      display: C.normalizeTabataView(App.tabata.display)
    }));
  }

  function myCustom() { return App.custom[App.mode] || (App.custom[App.mode] = []); }
  function myDisabled() { return App.disabled[App.mode] || (App.disabled[App.mode] = []); }
  function myHidden() { return App.hidden[App.mode] || (App.hidden[App.mode] = []); }

  /* =========================================================
   * 덱
   * ======================================================= */
  function activeDeck() {
    return C.buildDeck({ mode: App.mode, custom: myCustom(), disabled: myDisabled(), hidden: myHidden() });
  }
  function poolSize(diff) {
    return C.deckFor(diff || App.difficulty, activeDeck()).length;
  }

  function updateHeader() {
    $$('#modeSwitch .mode-pill').forEach(function (b) {
      b.classList.toggle('on', b.dataset.mode === App.mode);
    });
    el.brandSub.textContent = C.modeById(App.mode).sub;
    el.soundBtn.textContent = App.sound ? '🔊' : '🔇';
    el.soundBtn.classList.toggle('off', !App.sound);
    if (App.mode === 'tabata') return;

    var n = poolSize();
    el.poolCount.textContent = n;
    el.mgrBadge.textContent = n;
    el.cardChipN.textContent = App.count;
    el.cntVal.textContent = App.count + '장';
    el.cntMinus.disabled = App.count <= C.CARD_MIN;
    el.cntPlus.disabled = App.count >= C.CARD_MAX;
    $$('#diffs .diff').forEach(function (b) {
      b.classList.toggle('on', b.dataset.diff === App.difficulty);
    });
    var advBtn = document.querySelector('#diffs .diff[data-diff="advanced"] span');
    if (advBtn) advBtn.textContent = App.mode === 'rope' ? '상급' : '고급';
    if (el.mixALabel) el.mixALabel.textContent = App.mode === 'rope' ? '상급' : '고급';
    el.heroTitle.innerHTML = App.mode === 'rope'
      ? '오늘의 줄넘기는 <span>카드로 정한다</span>'
      : '오늘의 서킷은 <span>카드로 정한다</span>';
    el.heroDesc.innerHTML = App.mode === 'rope'
      ? '초급·중급·고급 스킬을 카드로 뽑아요. <b>카드 뽑기 시작!</b> 을 누르면<br>카드가 섞여 펼쳐집니다. 하나씩 뒤집거나, 한 번에 모두 뒤집으세요.'
      : '카드 수와 난이도를 고르고 <b>카드 뽑기 시작!</b> 을 누르면<br>카드가 섞여서 펼쳐집니다. 하나씩 눌러 뒤집거나, 한 번에 모두 뒤집으세요.';
    el.timerBtn.textContent = timerLabel();
    renderMix();
    $$('#presetGroup .preset').forEach(function (b) {
      b.classList.toggle('on', num(b.dataset.sec, 0) === App.timerSec);
    });
  }

  function timerLabel() {
    return '⏱️ ' + App.timerSec + '초 ' + (App.mode === 'rope' ? '줄넘기' : '서킷') + ' 타이머';
  }

  /* 난이도 섞기 바 (🎲 랜덤일 때만) */
  function renderMix() {
    if (!el.mixBar) return;
    var on = App.difficulty === 'all';
    el.mixBar.hidden = !on;
    if (!on) return;
    var m = C.normalizeMix(App.mix);
    el.mixB.textContent = m.b;
    el.mixI.textContent = m.i;
    el.mixA.textContent = m.a;
    var sum = m.b + m.i + m.a;
    $$('#mixBar .mix-step').forEach(function (row) {
      var k = row.dataset.tier;
      row.querySelector('[data-mix="-1"]').disabled = m[k] <= 0;
      row.querySelector('[data-mix="1"]').disabled = sum >= C.CARD_MAX;
    });
    el.mixSum.textContent = sum
      ? ('총 ' + sum + '장' + (App.count > sum ? ' + 자동 ' + (App.count - sum) + '장' : ''))
      : '전체 랜덤 (모든 난이도 섞기)';
    el.mixReset.disabled = sum === 0;
  }

  /* 줄넘기 모드에서는 고급을 '상급'으로 부릅니다 */
  function diffLabel(d) {
    if (!d) return '';
    return (App.mode === 'rope' && d.ropeLabel) ? d.ropeLabel : d.label;
  }

  function setMode(m) {
    m = C.normalizeMode(m);
    if (m === App.mode) return;
    if (App.mode === 'tabata') tabataReset();
    App.mode = m;
    App.phase = 'idle';
    App.cards = [];
    App.drawToken++;
    App.flipToken++;
    stopTimer();
    var cats = C.categoryIds(App.mode);
    if (cats.length) Form.cat = cats[0];
    saveSettings();
    /* 카드 화면에서 모드를 바꾸면 뒤로가기 복원용 모드도 같이 갱신 */
    if (App.view === 'play') {
      try { if (history.state && history.state.cp) history.replaceState(navState('play'), ''); } catch (e) {}
    }
    updateHeader();
    renderStage();
    if (el.mgrModal.classList.contains('show')) renderManager();
    Sfx.tap();
  }

  /* =========================================================
   * 화면 전환 (홈 ↔ 플레이 ↔ 타바타) + 뒤로가기
   *   · 화면이 바뀔 때마다 history.pushState 로 기록을 남겨
   *     안드로이드 하드웨어/제스처 뒤로가기(popstate)로도 되돌아옵니다.
   * ======================================================= */
  var Nav = { lock: false };

  /* 지금 화면의 history 상태 — m 은 되돌아왔을 때 복원할 카드 모드 */
  function navState(view) {
    var st = { cp: 1, v: view, m: '', mgr: 0 };
    if (view === 'play') {
      st.m = App.mode === 'tabata' ? (App.tabataReturnMode || 'circuit') : App.mode;
      st.mgr = (el.mgrModal && el.mgrModal.classList.contains('show')) ? 1 : 0;
    } else if (view === 'tabata') {
      st.m = App.tabataReturnMode || '';
    }
    return st;
  }

  function pushNav(view) {
    try { history.pushState(navState(view), ''); } catch (e) {}
  }

  /* 뒤로가기 버튼 문구: 카드에서 넘어온 타바타는 '이전'(카드로), 그 외 '홈' */
  function backLabel() {
    return (App.view === 'tabata' && App.tabataReturnMode) ? '이전' : '홈';
  }

  function updateBackLabel() {
    if (!el.backBtn) return;
    var t = backLabel();
    if (el.backBtn.textContent !== t) el.backBtn.textContent = t;
    el.backBtn.title = t === '이전' ? '뽑은 카드로 돌아가기' : '홈으로';
  }

  /* 타바타를 떠날 때: 타이머 · 음악 · 영어 TTS 를 확실히 멈춥니다 */
  function hushTabata() {
    if (Tab.running && !Tab.paused) { tabataPause(); return; }
    cancelAnimationFrame(Tab.raf);
    clearTimeout(Tab.speakTimer);
    clearTimeout(Tab.duckTimer);
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    stopMusic(false);
    restoreMusic();
  }

  /* history 상태 → 화면. 뒤로가기의 실제 처리 */
  function applyNavState(st) {
    Nav.lock = false;
    if (!st || !st.cp) st = { v: 'home' };
    var v = (st.v === 'tabata' || st.v === 'play') ? st.v : 'home';
    var wantMgr = (v === 'play' && !!st.mgr);
    var sameView = (App.view === v);

    /* 모달은 뒤로가기 한 번에 닫습니다 */
    if (!wantMgr && el.mgrModal.classList.contains('show')) {
      el.mgrModal.classList.remove('show');
      App.armDel = null;
    }
    if (sameView) {
      if (wantMgr && !el.mgrModal.classList.contains('show')) openManager(true);
      updateBackLabel();
      return;
    }

    if (v === 'tabata') {
      stopTimer();
      App.tabataReturnMode = st.m || '';
      App.tabataReturnTo = App.tabataReturnMode ? 'play' : '';
      App.view = 'tabata';
      if (App.mode !== 'tabata') { App.mode = 'tabata'; saveSettings(); }
      applyView();
      updateHeader();
    } else if (v === 'play') {
      var cardMode = (App.view === 'tabata' && App.tabataReturnMode) ? App.tabataReturnMode : (st.m || '');
      if (App.view === 'tabata') hushTabata();
      if (App.mode === 'tabata') App.mode = cardMode || 'circuit';
      App.view = 'play';
      applyView();
      updateHeader();
      renderStage();
      requestAnimationFrame(layout);
    } else {
      stopTimer();
      if (App.view === 'tabata') hushTabata();
      App.tabataReturnMode = '';
      App.tabataReturnTo = '';
      App.view = 'home';
      applyView();
      updateHeader();
    }
    if (wantMgr && !el.mgrModal.classList.contains('show')) openManager(true);
  }

  function applyView() {
    var v = App.view;
    el.viewHome.hidden = v !== 'home';
    el.viewPlay.hidden = v !== 'play';
    el.viewTabata.hidden = v !== 'tabata';
    el.backBtn.hidden = v === 'home';
    updateBackLabel();
    el.topMid.hidden = v !== 'play';
    el.poolChip.hidden = v !== 'play';
    el.cardChip.hidden = v !== 'play';
    el.mgrBtn.hidden = v !== 'play';
    if (v !== 'play') {
      el.mixBar.hidden = true;
      el.timerBar.hidden = true;
      el.bottomBar.hidden = true;
    } else {
      renderMix();
      el.bottomBar.hidden = !(App.phase === 'dealt' && App.cards.length > 0);
    }
    if (v === 'tabata') {
      el.tabata = el.viewTabata;
      Tab.viewUI = '';
      /* 들어올 때마다 설정 카드는 자동 판단(달리는 중·낮은 가로 화면이면 접힘) */
      Tab.cfgOpen = null;
      Tab.cfgUI = null;
      renderTabataView();
      renderTabataSettings();
      renderTabataQueue();
      renderTabataDisplay();
      applyTabataChrome();
    }
  }

  function enterMode(m) {
    m = C.normalizeMode(m);
    var prevView = App.view;
    if (m === 'tabata') {
      /* 카드 화면에서 들어오면 뒤로가기는 '뽑은 카드'로 */
      App.tabataReturnMode = prevView === 'play'
        ? (App.mode === 'tabata' ? (App.tabataReturnMode || 'circuit') : App.mode)
        : '';
      App.tabataReturnTo = App.tabataReturnMode ? 'play' : '';
    } else {
      App.tabataReturnMode = '';
      App.tabataReturnTo = '';
    }
    if (m !== App.mode) setMode(m);
    App.view = m === 'tabata' ? 'tabata' : 'play';
    applyView();
    updateHeader();
    if (App.view === 'play') {
      renderStage();
      requestAnimationFrame(layout);
    }
    if (prevView !== App.view) pushNav(App.view);
  }

  /* 뒤로가기 요청(탑-레프트 버튼 · 브랜드 · Esc) → history 기록으로 되돌아갑니다 */
  function goBack() {
    if (el.mgrModal.classList.contains('show')) { closeManager(); return; }
    if (App.view === 'home') return;
    if (!Nav.lock) {
      try {
        Nav.lock = true;
        setTimeout(function () { Nav.lock = false; }, 450);
        history.back();
        Sfx.tap();
        return;
      } catch (e) { Nav.lock = false; }
    }
    goHome();
  }

  /* history 를 쓸 수 없을 때의 직접 이동 */
  function goHome() {
    if (App.view === 'home') return;
    stopTimer();
    if (App.view === 'tabata') hushTabata();
    App.tabataReturnMode = '';
    App.tabataReturnTo = '';
    App.view = 'home';
    applyView();
    updateHeader();
    Sfx.tap();
  }

  /* =========================================================
   * 카드 무대
   * ======================================================= */
  function cardHTML(c, i) {
    var acc = C.categoryById(c.cat).color;
    var rope = App.mode === 'rope';
    var tierInfo = C.difficultyById(c.tier) || C.difficultyById(App.difficulty) || C.DIFFICULTIES[1];
    var showTier = rope || App.difficulty === 'all';
    var badge = showTier ? (tierInfo.emoji + ' ' + diffLabel(tierInfo)) : (c.catIcon + ' ' + c.catLabel);
    var target = '<div class="btarget"><b>' + c.amount + '</b><small>' + esc(c.unit) + '</small></div>';
    var stage = rope
      ? '<div class="bstage"><div class="rname' + nameLenClass(c.name) + '">' + esc(c.name) + '</div></div>'
      : '<div class="bstage">' + exerciseArt(c) + '</div>';
    var foot = '<div class="bfoot">' +
        '<div class="brow">' +
          (rope ? '' : '<div class="bname">' + esc(c.name) + '</div>') +
          target +
        '</div>' +
        '<div class="btip">' + esc(c.tip) + '</div>' +
      '</div>';
    var face = rope ? ' rope' : '';
    return '' +
      '<div class="card cat-' + c.cat + (c.flipped ? ' flipped' : '') + (c.boss ? ' boss' : '') + face + '"' +
      ' data-i="' + i + '" role="button" tabindex="0" style="--acc:' + acc + ';--d:' + (i * 70) + 'ms"' +
      ' aria-label="' + (i + 1) + '번 카드' + (c.flipped ? ' · ' + esc(c.name) : ' · 눌러서 뒤집기') + '">' +
        '<div class="ci">' +
          '<div class="face front">' +
            '<span class="fframe"></span>' +
            '<span class="fsheen"></span>' +
            '<span class="fcorner tl"></span><span class="fcorner tr"></span>' +
            '<span class="fcorner bl"></span><span class="fcorner br"></span>' +
            '<span class="femblem"><b>⚡</b></span>' +
            '<span class="fbrand">CIRCUIT<br><span>PICK</span></span>' +
            '<span class="fno">' + (i + 1 < 10 ? '0' : '') + (i + 1) + '</span>' +
          '</div>' +
          '<div class="face back">' +
            '<div class="bhead">' +
              '<span class="bcat">' + badge + '</span>' +
              (c.boss ? '<span class="bboss">🔥 BOSS</span>' : '') +
              '<button class="reroll" data-reroll="' + i + '" title="이 카드만 다시 뽑기" aria-label="' + (i + 1) + '번 카드만 다시 뽑기">↻</button>' +
            '</div>' +
            stage +
            foot +
          '</div>' +
        '</div>' +
      '</div>';
  }

  function pickCols(count, w) {
    if (w < 640) return count <= 2 ? count : 2;
    if (w < 1024) return count <= 4 ? count : 3;
    return count <= 5 ? count : (count <= 6 ? 3 : 4);
  }

  function layout() {
    if ((App.phase !== 'dealt' && App.phase !== 'dealing') || !App.cards.length) return;
    var stage = el.stage;
    var w = stage.clientWidth;
    var h = stage.clientHeight;
    if (!w || !h) return;
    var n = App.cards.length;
    var cols = pickCols(n, window.innerWidth);
    var rows = Math.ceil(n / cols);
    var gap = Math.max(7, Math.min(18, Math.round(w * 0.012)));
    var availW = w - 8 - gap * (cols - 1);
    var availH = h - 8 - gap * (rows - 1);
    var ratio = 1.28;
    var cw = Math.min(availW / cols, availH / rows / ratio);
    var minW = window.innerWidth < 640 ? 138 : 118;
    if (cw < minW) cw = Math.min(availW / cols, minW);
    cw = Math.max(88, Math.floor(cw));
    var ch = Math.floor(cw * ratio);
    el.grid.style.setProperty('--cols', cols);
    el.grid.style.setProperty('--cw', cw + 'px');
    el.grid.style.setProperty('--ch', ch + 'px');
    el.grid.style.setProperty('--gap', gap + 'px');
  }

  function renderStage(skipGrid) {
    if (App.mode === 'tabata') return;
    var showingCards = (App.phase === 'dealt' || App.phase === 'dealing') && App.cards.length > 0;
    el.idle.classList.toggle('hidden', App.phase !== 'idle');
    el.shuffle.classList.toggle('on', App.phase === 'shuffling' || App.phase === 'dealing');
    el.bottomBar.hidden = App.phase !== 'dealt' || !showingCards;
    el.startBtn.disabled = App.phase === 'shuffling' || App.phase === 'dealing';
    el.grid.dataset.n = showingCards ? String(App.cards.length) : '0';
    el.grid.dataset.phase = App.phase;

    if (showingCards) {
      if (!skipGrid) {
        el.grid.innerHTML = App.cards.map(cardHTML).join('');
        requestAnimationFrame(function () {
          layout();
          setTimeout(layout, 60);
        });
      }
    } else {
      el.grid.innerHTML = '';
    }
    updateBottom();
  }

  function updateBottom() {
    var unflipped = 0;
    App.cards.forEach(function (c) { if (!c.flipped) unflipped++; });
    el.flipAllBtn.disabled = unflipped === 0 || App.phase !== 'dealt';
    el.flipAllBtn.textContent = unflipped === 0 ? '✨ 모두 뒤집힘' : '✨ 전체 뒤집기' + (unflipped < App.cards.length ? ' (' + unflipped + ')' : '');
    el.timerBtn.textContent = Timer.running ? '⏹ 타이머 정지' : timerLabel();
    el.timerBtn.classList.toggle('on', Timer.running);
    if (el.tabataLinkBtn) el.tabataLinkBtn.disabled = !(App.phase === 'dealt' && App.cards.length > 0);
  }

  /* =========================================================
   * 뽑기
   * ======================================================= */
  function startDraw() {
    if (App.phase === 'shuffling' || App.phase === 'dealing') return;
    stopTimer();
    var deck = activeDeck();
    var pool = C.deckFor(App.difficulty, deck);
    if (pool.length < C.CARD_MIN) {
      toast('뽑을 종목이 부족해요. 📝 종목 관리에서 종목을 켜거나 "기본 목록 복원"을 눌러 주세요.');
      return;
    }
    if (App.difficulty === 'all') {
      var ms = C.mixSum(App.mix);
      if (ms > App.count) { App.count = Math.min(C.CARD_MAX, ms); saveSettings(); updateHeader(); }
    }
    var cards = C.draw({ count: App.count, difficulty: App.difficulty, deck: deck, mix: App.mix });
    if (!cards.length) {
      toast('뽑을 종목이 없어요. 📝 종목 관리에서 종목을 확인해 주세요.');
      return;
    }
    if (cards.length < App.count) {
      toast('종목이 ' + cards.length + '개뿐이라 ' + cards.length + '장만 뽑았어요');
    }
    if (cards.length > App.count) {
      App.count = Math.min(C.CARD_MAX, cards.length);
      saveSettings();
      updateHeader();
    }
    App.cards = cards.map(function (c) {
      return {
        id: c.id, name: c.name, emoji: c.emoji, cat: c.cat, catLabel: c.catLabel, catIcon: c.catIcon,
        amount: c.amount, unit: c.unit, target: c.target, tip: c.tip, boss: c.boss, custom: c.custom, tier: c.tier,
        flipped: false
      };
    });
    App.flipToken++;
    App.phase = 'shuffling';
    if (el.slabel) el.slabel.style.opacity = '';
    renderStage();

    Sfx.unlock();
    Sfx.riffle();

    var token = ++App.drawToken;
    setTimeout(function () {
      if (token !== App.drawToken) return;
      App.phase = 'dealing';
      renderStage();
      dealCards(token);
    }, App.reduced ? 180 : 760);
  }

  /* 가운데 덱에서 카드가 한 장씩 날아가 자리를 잡습니다. */
  function dealCards(token) {
    var nodes = $$('.card', el.grid);
    if (!nodes.length) {
      App.phase = 'dealt';
      renderStage(true);
      return;
    }
    layout();
    if (el.slabel) el.slabel.style.opacity = '0';
    var deck = el.sdeck ? el.sdeck.getBoundingClientRect() : null;
    var stage = el.stage.getBoundingClientRect();
    var cx = deck && deck.width ? deck.left + deck.width / 2 : stage.left + stage.width / 2;
    var cy = deck && deck.height ? deck.top + deck.height / 2 : stage.top + stage.height / 2;
    var step = App.reduced ? 18 : 90;
    var fly = App.reduced ? 20 : 480;

    var rects = nodes.map(function (n) { return n.getBoundingClientRect(); });
    nodes.forEach(function (node, i) {
      var r = rects[i];
      var dx = cx - (r.left + r.width / 2);
      var dy = cy - (r.top + r.height / 2);
      var rot = ((i % 3) - 1) * 5;
      node.style.transition = 'none';
      node.style.transform = 'translate(' + dx.toFixed(1) + 'px,' + dy.toFixed(1) + 'px) scale(.72) rotate(' + rot + 'deg)';
      node.style.opacity = '0.9';
    });

    requestAnimationFrame(function () {
      nodes.forEach(function (node, i) {
        setTimeout(function () {
          if (token !== App.drawToken) return;
          Sfx.dealCard(i);
          node.style.transition = 'transform ' + fly + 'ms cubic-bezier(.2,.85,.3,1), opacity 260ms ease-out';
          node.style.transform = 'translate(0,0) scale(1) rotate(0deg)';
          node.style.opacity = '1';
          if (i === nodes.length - 1) {
            setTimeout(function () {
              if (token !== App.drawToken) return;
              nodes.forEach(function (n) { n.style.transform = ''; n.style.transition = ''; n.style.opacity = ''; });
              el.shuffle.classList.add('fade');
              setTimeout(function () {
                if (token !== App.drawToken) return;
                el.shuffle.classList.remove('fade');
                App.phase = 'dealt';
                renderStage(true);
              }, App.reduced ? 30 : 300);
            }, fly + 30);
          }
        }, i * step);
      });
    });
  }

  /* =========================================================
   * 뒤집기
   * ======================================================= */
  function flipCard(i, silent) {
    var c = App.cards[i];
    if (!c || c.flipped) return false;
    c.flipped = true;
    var node = el.grid.querySelector('.card[data-i="' + i + '"]');
    if (node) {
      node.classList.add('flipped', 'just-flipped');
      node.setAttribute('aria-label', (i + 1) + '번 카드 · ' + c.name + ' ' + c.target);
      setTimeout(function () { node.classList.remove('just-flipped'); }, 420);
    }
    if (!silent) {
      Sfx.flip(c.boss);
      if (c.boss) {
        el.flash.classList.remove('on');
        void el.flash.offsetWidth;
        el.flash.classList.add('on');
        if (navigator.vibrate) { try { navigator.vibrate([30, 40, 70]); } catch (e) {} }
      }
    }
    updateBottom();
    renderTimerBar();
    return true;
  }

  function flipAll() {
    if (App.phase !== 'dealt') return;
    var idxs = [];
    App.cards.forEach(function (c, i) { if (!c.flipped) idxs.push(i); });
    if (!idxs.length) return;
    var token = ++App.flipToken;
    var step = App.reduced ? 10 : 120;
    idxs.forEach(function (i, k) {
      setTimeout(function () {
        if (token !== App.flipToken) return;
        flipCard(i);
        if (k === idxs.length - 1) {
          setTimeout(function () {
            if (token === App.flipToken) Sfx.fanfare();
          }, App.reduced ? 0 : 260);
        }
      }, k * step);
    });
  }

  /* =========================================================
   * 카드 한 장만 다시 뽑기
   * ======================================================= */
  function rerollAt(i) {
    if (App.phase !== 'dealt') return;
    var card = App.cards[i];
    if (!card) return;
    var others = [];
    App.cards.forEach(function (c, k) { if (k !== i) others.push(c.id); });
    var next = C.rerollCard({
      currentId: card.id,
      otherIds: others,
      difficulty: App.difficulty,
      deck: activeDeck(),
      cat: card.cat
    });
    if (!next) { toast('지금은 바꿀 종목이 없어요'); return; }

    Sfx.reroll();
    var node = el.grid.querySelector('.card[data-i="' + i + '"]');
    if (!node) return;
    node.classList.add('swap-out');

    setTimeout(function () {
      if (App.phase !== 'dealt' || !node.isConnected) return;
      var c = {
        id: next.id, name: next.name, emoji: next.emoji, cat: next.cat, catLabel: next.catLabel,
        catIcon: next.catIcon, amount: next.amount, unit: next.unit, target: next.target,
        tip: next.tip, boss: next.boss, custom: next.custom, tier: next.tier, flipped: true
      };
      App.cards[i] = c;
      var tmp = document.createElement('div');
      tmp.innerHTML = cardHTML(c, i);
      var fresh = tmp.firstElementChild;
      node.replaceWith(fresh);
      fresh.classList.add('pop-in');
      setTimeout(function () { fresh.classList.remove('pop-in'); }, 460);
      renderTimerBar();
      updateBottom();
    }, 150);
  }

  /* =========================================================
   * 서킷 타이머
   * ======================================================= */
  function startTimer() {
    if (!App.cards.length || App.phase !== 'dealt') return;
    Sfx.unlock();
    stopTimer();
    Timer.stations = C.buildTimerStations(App.cards.length, App.timerSec, C.REST_SECONDS);
    Timer.idx = 0;
    Timer.running = true;
    Timer.paused = false;
    Timer.rounds = 0;
    el.timerBar.hidden = false;
    beginStation();
    updateBottom();
  }

  function beginStation() {
    var st = Timer.stations[Timer.idx];
    if (!st) { stopTimer(); return; }
    Timer.total = st.seconds * 1000;
    Timer.remain = Timer.total;
    Timer.endAt = Date.now() + Timer.total;
    Timer.lastSec = -1;
    renderTimerBar();
    Sfx.timerStart(st.type === 'rest');
    loopTimer();
  }

  function loopTimer() {
    cancelAnimationFrame(Timer.raf);
    function step() {
      if (!Timer.running || Timer.paused) return;
      var left = Timer.endAt - Date.now();
      if (left <= 0) { advanceStation(); return; }
      Timer.remain = left;
      var sec = Math.ceil(left / 1000);
      var st = Timer.stations[Timer.idx];
      if (sec <= 3 && sec !== Timer.lastSec && sec > 0) {
        Timer.lastSec = sec;
        if (st.type === 'work') Sfx.countdown();
        else Sfx.beep(760, 0.06, 0.07);
      }
      renderTimerBar();
      Timer.raf = requestAnimationFrame(step);
    }
    Timer.raf = requestAnimationFrame(step);
  }

  function advanceStation() {
    var wasWork = Timer.stations[Timer.idx] && Timer.stations[Timer.idx].type === 'work';
    if (wasWork) Sfx.stationEnd(); else Sfx.restEnd();
    Timer.idx++;
    if (Timer.idx >= Timer.stations.length) {
      Timer.idx = 0;
      Timer.rounds++;
      if (Timer.rounds === 1) toast('🔁 한 바퀴 완료! 계속 이어갑니다');
    }
    beginStation();
  }

  function stopTimer() {
    Timer.running = false;
    Timer.paused = false;
    cancelAnimationFrame(Timer.raf);
    el.timerBar.hidden = true;
    el.tbPause.textContent = '⏸ 일시정지';
    $$('.card.active', el.grid).forEach(function (n) { n.classList.remove('active'); });
    updateBottom();
  }

  function togglePause() {
    if (!Timer.running) return;
    if (!Timer.paused) {
      Timer.paused = true;
      Timer.remain = Math.max(0, Timer.endAt - Date.now());
      cancelAnimationFrame(Timer.raf);
      el.tbPause.textContent = '▶ 계속';
    } else {
      Timer.paused = false;
      Timer.endAt = Date.now() + Timer.remain;
      el.tbPause.textContent = '⏸ 일시정지';
      loopTimer();
    }
    renderTimerBar();
  }

  function stationCardName(st) {
    var idx = st.type === 'work' ? st.index : st.next;
    var c = App.cards[idx];
    if (!c) return '';
    return (idx + 1) + '번 ' + (c.flipped ? c.name : '카드');
  }

  function renderTimerBar() {
    if (!Timer.running || !Timer.stations.length) return;
    var st = Timer.stations[Timer.idx];
    if (!st) return;
    var left = Timer.paused ? Timer.remain : Math.max(0, Timer.endAt - Date.now());
    var sec = Math.ceil(left / 1000);
    el.tbTime.textContent = C.formatClock(Math.max(0, sec));
    el.tbBadge.textContent = st.type === 'work' ? '운동' : '휴식';
    el.tbBadge.classList.toggle('rest', st.type === 'rest');
    if (st.type === 'work') {
      el.tbName.textContent = stationCardName(st);
      var nextIdx = (st.index + 1) % App.cards.length;
      var nextSt = Timer.stations[Timer.idx + 1];
      el.tbNext.textContent = nextSt && nextSt.type === 'rest'
        ? '휴식 ' + nextSt.seconds + '초 뒤 → ' + (nextIdx + 1) + '번 ' + (App.cards[nextIdx] && App.cards[nextIdx].flipped ? App.cards[nextIdx].name : '카드')
        : '';
    } else {
      el.tbName.textContent = '휴식';
      el.tbNext.textContent = '다음 → ' + stationCardName({ type: 'work', index: st.next });
    }
    var pct = Timer.total > 0 ? Math.max(0, Math.min(100, (left / Timer.total) * 100)) : 0;
    el.tbFill.style.width = pct + '%';

    $$('.card.active', el.grid).forEach(function (n) { n.classList.remove('active'); });
    if (st.type === 'work' && !Timer.paused) {
      var node = el.grid.querySelector('.card[data-i="' + st.index + '"]');
      if (node) node.classList.add('active');
    }
  }

  /* =========================================================
   * 타바타 타이머 (음악 + 영어 TTS)
   * ======================================================= */
  var Tab = {
    timeline: null,
    cues: [],
    cueIdx: 0,
    running: false,
    paused: false,
    done: false,
    startedAt: 0,
    elapsed: 0,
    raf: 0,
    audio: null,
    url: null,
    fileName: '',
    /* 노래 시작 위치(초) — 처음 시작·초기화 때 이 지점부터 */
    startAt: 0,
    seekDrag: false,
    volTimer: 0,
    duckTimer: 0,
    speakTimer: 0,
    spoken: [],
    last: null,
    uiQueueIdx: -1,
    stationsSig: '',
    cueText: '',
    viewUI: '',
    stationPhase: '',
    /* 설정 카드 펼침: null = 자동(달리는 중·낮은 가로 화면이면 접힘), true/false = 사용자가 직접 */
    cfgOpen: null,
    cfgUI: null
  };

  function tabataSettings() { return C.normalizeTabata(App.tabata); }

  function tabataPrepare() {
    var s = tabataSettings();
    Tab.timeline = C.tabataTimeline(s);
    Tab.cues = C.tabataCues(s);
    Tab.cueIdx = 0;
  }

  /* ---------- 음악 ---------- */
  function ensureAudio() {
    if (Tab.audio) return Tab.audio;
    var a = new Audio();
    a.loop = true;
    a.preload = 'auto';
    a.volume = App.tabata.volume;
    a.addEventListener('loadedmetadata', function () { renderMusicSeek(); });
    a.addEventListener('durationchange', function () { renderMusicSeek(); });
    Tab.audio = a;
    return a;
  }

  /* ---------- 노래 시작·이동 슬라이더 ---------- */
  function musicDuration() {
    var a = Tab.audio;
    if (!a || !Tab.url) return 0;
    var d = Number(a.duration);
    return (isFinite(d) && d > 0.5) ? d : 0;
  }

  function fmtTime(sec) {
    var s = Math.max(0, Math.floor(Number(sec) || 0));
    var m = Math.floor(s / 60);
    var r = s % 60;
    return m + ':' + (r < 10 ? '0' : '') + r;
  }

  function musicPos() {
    var a = Tab.audio;
    if (!a) return 0;
    var t = Number(a.currentTime);
    return (isFinite(t) && t > 0) ? t : 0;
  }

  function musicSeekValue() {
    var d = musicDuration();
    var v = Tab.seekDrag ? num(el.tabSeek.value, 0) : musicPos();
    return Math.max(0, Math.min(d, v));
  }

  function seekMusic(v, remember) {
    var d = musicDuration();
    var x = Math.max(0, Math.min(d, Number(v) || 0));
    if (Tab.audio) { try { Tab.audio.currentTime = x; } catch (e) {} }
    /* 출발 전(또는 일시정지)에 고른 지점은 '시작 위치'로 기억 */
    if (remember) Tab.startAt = x;
    renderMusicSeek();
  }

  function renderMusicSeek() {
    if (!el.tabSeekWrap || !el.tabSeek) return;
    var d = musicDuration();
    var on = !!Tab.fileName && d > 0;
    if (el.tabSeekWrap.hidden === on) el.tabSeekWrap.hidden = !on;
    if (!on) return;
    var max = String(Math.max(1, Math.round(d)));
    if (el.tabSeek.max !== max) el.tabSeek.max = max;
    var cur = musicSeekValue();
    if (!Tab.seekDrag) {
      var v = String(Math.round(cur));
      if (el.tabSeek.value !== v) el.tabSeek.value = v;
    }
    var live = Tab.running && !Tab.paused;
    var txt = (live ? '' : '시작 ') + fmtTime(cur) + ' / ' + fmtTime(d);
    if (el.tabSeekTime.textContent !== txt) el.tabSeekTime.textContent = txt;
  }

  function fadeVolume(level, ms) {
    var a = Tab.audio;
    if (!a || !Tab.url) return;
    var target = Math.max(0, Math.min(1, App.tabata.volume * level));
    clearInterval(Tab.volTimer);
    var from = a.volume;
    var dur = ms == null ? 170 : ms;
    if (dur <= 0 || Math.abs(target - from) < 0.008) { a.volume = target; return; }
    var t0 = Date.now();
    Tab.volTimer = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / dur);
      a.volume = from + (target - from) * k;
      if (k >= 1) clearInterval(Tab.volTimer);
    }, 28);
  }

  function playMusic() {
    if (!Tab.url) return;
    var a = ensureAudio();
    a.volume = App.tabata.volume;
    try {
      var p = a.play();
      if (p && p.catch) p.catch(function () {});
    } catch (e) {}
  }

  function stopMusic(rewind) {
    if (!Tab.audio) return;
    fadeVolume(1, 0);
    try { Tab.audio.pause(); } catch (e) {}
    if (rewind) { try { Tab.audio.currentTime = Tab.startAt || 0; } catch (e) {} }
  }

  function setMusicFile(file) {
    stopMusic(true);
    Tab.startAt = 0;
    if (Tab.url) { try { URL.revokeObjectURL(Tab.url); } catch (e) {} Tab.url = null; }
    if (!file) {
      Tab.fileName = '';
      if (Tab.audio) { try { Tab.audio.removeAttribute('src'); Tab.audio.load(); } catch (e) {} }
      renderTabataSettings();
      renderMusicSeek();
      return;
    }
    Tab.url = URL.createObjectURL(file);
    Tab.fileName = file.name || '노래 파일';
    var a = ensureAudio();
    a.src = Tab.url;
    try { a.load(); } catch (e) {}
    try { a.currentTime = 0; } catch (e) {}
    renderTabataSettings();
    renderMusicSeek();
    if (Tab.running && !Tab.paused) playMusic();
    toast('🎵 ' + Tab.fileName + ' 준비 완료');
  }

  function setVolume(v) {
    App.tabata.volume = Math.max(0, Math.min(1, v));
    if (Tab.audio) Tab.audio.volume = App.tabata.volume;
    saveTabata();
  }

  /* ---------- 영어 코치 (TTS) + 음악 더킹 ---------- */
  function pickVoice() {
    var synth = window.speechSynthesis;
    if (!synth || !synth.getVoices) return null;
    var list;
    try { list = synth.getVoices() || []; } catch (e) { return null; }
    if (!list.length) return null;
    var pref = ['Google US English', 'Microsoft Aria', 'Microsoft Zira', 'Samantha', 'Karen', 'Alex'];
    var i, p;
    for (p = 0; p < pref.length; p++) {
      for (i = 0; i < list.length; i++) {
        if (list[i].name && list[i].name.indexOf(pref[p]) >= 0) return list[i];
      }
    }
    for (i = 0; i < list.length; i++) if (/^en[-_]US/i.test(list[i].lang || '')) return list[i];
    for (i = 0; i < list.length; i++) if (/^en/i.test(list[i].lang || '')) return list[i];
    return null;
  }

  function duck() {
    clearTimeout(Tab.duckTimer);
    fadeVolume(0.25, 130);
  }

  function restoreMusic() {
    clearTimeout(Tab.duckTimer);
    Tab.duckTimer = setTimeout(function () { fadeVolume(1, 240); }, 150);
  }

  function speak(text) {
    if (!text) return;
    Tab.spoken.push(text);
    if (Tab.spoken.length > 40) Tab.spoken.shift();
    Tab.last = { text: text, lang: 'en-US' };
    if (!App.sound) return;
    var synth = window.speechSynthesis;
    if (!synth) return;
    var u;
    try { u = new SpeechSynthesisUtterance(text); } catch (e) { return; }
    u.lang = 'en-US';
    u.rate = 1.02;
    u.pitch = 1;
    u.volume = 1;
    var v = pickVoice();
    if (v) { try { u.voice = v; } catch (e) {} }
    u.onstart = duck;
    u.onend = restoreMusic;
    u.onerror = restoreMusic;
    duck();
    try { synth.speak(u); } catch (e) { restoreMusic(); }
    /* onend가 안 와도 음악은 돌아오게 (안전장치) */
    clearTimeout(Tab.speakTimer);
    Tab.speakTimer = setTimeout(restoreMusic, Math.max(950, 340 + text.length * 105));
  }

  function fireCue(c) {
    if (c.sfx === 'ready') Sfx.tabataReady();
    else if (c.sfx === 'tick') Sfx.tabataTick();
    else if (c.sfx === 'workStart') Sfx.tabataWork();
    else if (c.sfx === 'workEnd') Sfx.tabataStop();
    else if (c.sfx === 'restStart') Sfx.tabataRest();
    else if (c.sfx === 'finish') Sfx.tabataFinish();
    else if (c.sfx === 'complete') Sfx.fanfare();
    if (c.text) speak(c.text);
  }

  function pumpCues() {
    while (Tab.cueIdx < Tab.cues.length && Tab.cues[Tab.cueIdx].at <= Tab.elapsed + 1e-9) {
      fireCue(Tab.cues[Tab.cueIdx]);
      Tab.cueIdx++;
    }
  }

  /* ---------- 진행 ---------- */
  function tabataStart() {
    Sfx.unlock();
    if (Tab.paused) {
      Tab.paused = false;
      Tab.startedAt = Date.now() - Tab.elapsed * 1000;
      playMusic();
      loopTabata();
      renderTabataDisplay();
      Tab.cfgOpen = null;
      applyTabataChrome();
      return;
    }
    if (Tab.running) return;
    if (Tab.done) tabataReset();
    if (!Tab.timeline) tabataPrepare();
    Tab.elapsed = 0;
    Tab.cueIdx = 0;
    Tab.done = false;
    Tab.running = true;
    Tab.paused = false;
    Tab.spoken = [];
    Tab.startedAt = Date.now();
    playMusic();
    renderTabataDisplay();
    /* 달리기 시작하면 설정은 자동으로 접기 */
    Tab.cfgOpen = null;
    applyTabataChrome();
    pumpCues();
    loopTabata();
  }

  function tabataPause() {
    if (!Tab.running || Tab.paused) return;
    Tab.elapsed = Math.min(Tab.timeline.total, (Date.now() - Tab.startedAt) / 1000);
    Tab.paused = true;
    cancelAnimationFrame(Tab.raf);
    stopMusic(false);
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    restoreMusic();
    renderTabataDisplay();
    Tab.cfgOpen = null;
    applyTabataChrome();
  }

  function tabataReset() {
    Tab.running = false;
    Tab.paused = false;
    Tab.done = false;
    Tab.elapsed = 0;
    Tab.cueIdx = 0;
    cancelAnimationFrame(Tab.raf);
    clearTimeout(Tab.speakTimer);
    clearTimeout(Tab.duckTimer);
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    stopMusic(true);
    tabataPrepare();
    renderTabataDisplay();
    Tab.cfgOpen = null;
    applyTabataChrome();
  }

  function finishTabata() {
    Tab.elapsed = Tab.timeline.total;
    pumpCues();
    Tab.done = true;
    Tab.running = false;
    Tab.paused = false;
    cancelAnimationFrame(Tab.raf);
    stopMusic(false);
    renderTabataDisplay();
    Tab.cfgOpen = null;
    applyTabataChrome();
  }

  function loopTabata() {
    cancelAnimationFrame(Tab.raf);
    function step() {
      if (!Tab.running || Tab.paused) return;
      Tab.elapsed = (Date.now() - Tab.startedAt) / 1000;
      if (Tab.elapsed >= Tab.timeline.total) { finishTabata(); return; }
      pumpCues();
      renderTabataDisplay();
      Tab.raf = requestAnimationFrame(step);
    }
    Tab.raf = requestAnimationFrame(step);
  }

  /* ---------- 설정 ---------- */
  function applyTabataSettings() {
    var n = C.normalizeTabata(App.tabata);
    App.tabata.workout = n.workout;
    App.tabata.rest = n.rest;
    App.tabata.rounds = n.rounds;
    saveTabata();
    var wasActive = Tab.running || Tab.paused || Tab.done || Tab.elapsed > 0;
    tabataReset();
    renderTabataSettings();
    if (wasActive) toast('⏱️ 설정을 바꿔 처음부터 다시 준비했어요');
  }

  function nudgeTabata(key, dir) {
    var spec = key === 'workout' ? C.TABATA.workout : (key === 'rest' ? C.TABATA.rest : C.TABATA.rounds);
    var s = tabataSettings();
    s[key] = s[key] + dir * spec.step;
    App.tabata[key] = s[key];
    applyTabataSettings();
    Sfx.tap();
  }

  function setTabataValue(key, val) {
    App.tabata[key] = val;
    applyTabataSettings();
    Sfx.tap();
  }

  /* ---------- 그리기 ---------- */
  function renderTabataSettings() {
    var s = tabataSettings();
    el.tabWorkVal.textContent = s.workout + '초';
    el.tabRestVal.textContent = s.rest + '초';
    el.tabRoundsVal.textContent = s.rounds + 'R';
    el.tabWorkMinus.disabled = s.workout <= C.TABATA.workout.min;
    el.tabWorkPlus.disabled = s.workout >= C.TABATA.workout.max;
    el.tabRestMinus.disabled = s.rest <= C.TABATA.rest.min;
    el.tabRestPlus.disabled = s.rest >= C.TABATA.rest.max;
    el.tabRoundsMinus.disabled = s.rounds <= C.TABATA.rounds.min;
    el.tabRoundsPlus.disabled = s.rounds >= C.TABATA.rounds.max;
    $$('#tabWorkPresets button').forEach(function (b) {
      b.classList.toggle('on', num(b.dataset.w, -1) === s.workout);
    });
    $$('#tabRestPresets button').forEach(function (b) {
      b.classList.toggle('on', num(b.dataset.r, -1) === s.rest);
    });
    el.tabFile.textContent = Tab.fileName || '노래 없이 진행';
    el.tabFile.classList.toggle('on', !!Tab.fileName);
    el.tabMusicClear.disabled = !Tab.fileName;
    el.tabVol.value = String(Math.round(App.tabata.volume * 100));
    renderLapsChips();
    renderMusicSeek();
  }

  /* ---------- 카드 → 타바타 이어하기 ---------- */
  function currentTabataState() {
    if (!Tab.timeline) tabataPrepare();
    return C.tabataStateAt(Tab.timeline, Tab.elapsed);
  }

  function queueStateIndex(st) {
    var n = App.tabataQueue.length;
    if (!n || !st || st.phase === 'done') return -1;
    if (st.phase === 'work') return C.tabataQueueIndex(n, st.round);
    if (st.phase === 'rest') return C.tabataQueueIndex(n, st.round + 1);
    if (st.phase === 'ready') return 0;
    return -1;
  }

  /* 연결된 순서 줄: 1. 팔벌려높이뛰기 · 2. 스쿼트 ... (옆으로 스크롤) */
  function renderTabataQueue() {
    var q = App.tabataQueue || [];
    var on = q.length > 0;
    if (el.tabQueueBar) el.tabQueueBar.hidden = !queueBarShown();
    if (!el.tabQueueStrip) return;
    if (!on) {
      if (el.tabQueueStrip.innerHTML) el.tabQueueStrip.innerHTML = '';
      Tab.uiQueueIdx = -1;
      return;
    }
    el.tabQueueStrip.innerHTML = q.map(function (e, i) {
      return '<span class="tq-item" role="listitem" data-qi="' + i + '"><i>' + (i + 1) + '</i>' + esc(e.name) + '</span>';
    }).join('');
    Tab.uiQueueIdx = -2;
    markQueueActive(queueStateIndex(currentTabataState()));
  }

  function markQueueActive(idx) {
    if (idx === Tab.uiQueueIdx || !el.tabQueueStrip) return;
    Tab.uiQueueIdx = idx;
    var items = $$('.tq-item', el.tabQueueStrip);
    items.forEach(function (n, i) { n.classList.toggle('on', i === idx); });
    if (idx < 0) return;
    var strip = el.tabQueueStrip;
    var node = items[idx];
    if (node && strip.scrollWidth > strip.clientWidth + 4) {
      var sr = strip.getBoundingClientRect();
      var nr = node.getBoundingClientRect();
      var left = strip.scrollLeft + (nr.left - sr.left) - (strip.clientWidth - nr.width) / 2;
      try { strip.scrollTo({ left: Math.max(0, left), behavior: 'smooth' }); } catch (e) { strip.scrollLeft = Math.max(0, left); }
    }
  }

  /* 1바퀴(N) / 2바퀴(2N) 빠른 칩 (연결된 큐가 있을 때만) */
  function renderLapsChips() {
    if (!el.tabLaps) return;
    var n = App.tabataQueue.length;
    el.tabLaps.hidden = !n;
    if (!n) return;
    var rounds = tabataSettings().rounds;
    $$('#tabLaps button').forEach(function (b) {
      var laps = Math.max(1, num(b.dataset.laps, 1));
      var r = C.tabataQueueRounds(n, laps);
      b.textContent = laps + '바퀴(' + r + 'R)';
      b.classList.toggle('on', rounds === r);
    });
  }

  /* =========================================================
   * 보기 방식: 👤 다같이 ↔ 🚩 구역별 전체(고깔 로테이션)
   * ======================================================= */
  /* =========================================================
   * 타바타 설정 카드 접기/펼치기 (⚙️ 설정)
   *   · 타이머가 달리는 중(일시정지 포함)이거나 낮은 가로 화면이면 자동으로 접힘
   *   · ⚙️ 설정 버튼으로 언제든 펼치거나 접을 수 있음
   * ======================================================= */
  function isShortLandscape() {
    try { return !!(window.matchMedia && window.matchMedia('(max-height:540px)').matches); } catch (e) { return false; }
  }

  function tabCfgOpen() {
    /* 사용자가 직접 접거나 펼쳤으면 그 선택을 따릅니다 */
    if (Tab.cfgOpen != null) return !!Tab.cfgOpen;
    /* 달리는 중에는 무대를 넓게 — 일시정지·준비·끝나면 다시 보임 */
    if (Tab.running && !Tab.paused) return false;
    /* 낮은 가로 화면(휴대폰 가로)은 기본으로 접어 둡니다 */
    return !isShortLandscape();
  }

  /* 구역별 전체에서는 순서가 카드 번호로 이미 보이므로, 공간이 좁으면 순서 줄을 숨깁니다 */
  function queueBarShown() {
    if (!(App.tabataQueue || []).length) return false;
    if (tabataView() === 'stations') return tabCfgOpen() && !isShortLandscape();
    return true;
  }

  function applyTabataChrome() {
    var open = tabCfgOpen();
    if (el.tabCfg && Tab.cfgUI !== open) {
      Tab.cfgUI = open;
      el.tabCfg.hidden = !open;
      if (el.tabCfgBtn) {
        el.tabCfgBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
        el.tabCfgBtn.title = open ? '운동·휴식·라운드 설정 접기' : '운동·휴식·라운드 설정 펼치기';
      }
    }
    /* 달리는 중 + 설정 접힘 = 무대를 크게 (구역 카드 그림·이름도 키움) */
    if (el.viewTabata) el.viewTabata.classList.toggle('run-big', !open && Tab.running && !Tab.paused);
    if (el.tabQueueBar) el.tabQueueBar.hidden = !queueBarShown();
  }

  function tabataView() {
    return C.normalizeTabataView(App.tabata.display);
  }

  function renderTabataView() {
    var v = tabataView();
    if (Tab.viewUI === v && el.tabStations && el.tabStations.hidden === (v !== 'stations')) {
      if (el.tabDisplay) el.tabDisplay.classList.toggle('stations', v === 'stations');
      return;
    }
    Tab.viewUI = v;
    if (el.tabView) {
      $$('#tabView button').forEach(function (b) {
        var on = b.dataset.view === v;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    if (el.tabDisplay) el.tabDisplay.classList.toggle('stations', v === 'stations');
    if (el.tabStations) el.tabStations.hidden = v !== 'stations';
  }

  function setTabataView(v, silent) {
    var next = C.normalizeTabataView(v);
    if (next !== tabataView()) {
      App.tabata.display = next;
      Tab.stationsSig = '';
      Tab.stationPhase = '';
      saveTabata();
    }
    renderTabataView();
    renderTabataDisplay();
    applyTabataChrome();
    if (silent) return;
    Sfx.tap();
    toast(next === 'stations'
      ? '🚩 구역별 전체 — 1번부터 모든 고깔을 한눈에'
      : '👤 다같이 — 지금 동작만 크게');
  }

  /* 구역 카드 한 장 (번호 배지 + 그림 + 이름 + 목표) */
  function stationCardHTML(ex, i) {
    var rope = isRopeExercise(ex);
    var art = rope
      ? '<span class="st-bigword" style="--n:' + wordEm(ex.name) + '">' + esc(ex.name) + '</span>'
      : (ex.art
        ? '<img src="' + ex.art + '" alt="' + esc(ex.name) + '" width="512" height="512" decoding="async" draggable="false">'
        : '<span class="tab-ex-emoji" aria-hidden="true">' + esc(ex.emoji || '🥋') + '</span>');
    return '<div class="st-card" role="listitem" data-st="' + i + '"' + (ex.boss ? ' data-boss="1"' : '') + '>' +
      '<span class="st-num">' + C.tabataStationLabel(i) + '</span>' +
      '<span class="st-art' + (rope ? ' rope' : '') + '">' + art + '</span>' +
      (rope ? '' : '<b class="st-name">' + esc(ex.name) + '</b>') +
      (rope ? '' : (ex.target ? '<span class="st-target">' + esc(ex.target) + '</span>' : '')) +
      '</div>';
  }

  /* 매 프레임 호출되므로: 카드 그리기는 큐·폿이 바뀔 때만, 문구는 단계가 바뀔 때만 */
  function renderTabataStations(st) {
    if (!el.tabStations || tabataView() !== 'stations') return;
    var q = App.tabataQueue || [];
    var empty = q.length < 1;
    if (el.tabStationsHint) el.tabStationsHint.hidden = !empty;
    if (el.tabStationGrid) el.tabStationGrid.hidden = empty;
    if (el.tabCue) el.tabCue.hidden = empty;
    if (empty) {
      Tab.stationsSig = '';
      return;
    }

    var cols = C.tabataStationCols(q.length, window.innerWidth);
    var sig = q.map(function (e) { return e.id + ':' + e.name; }).join('|') + '@' + cols;
    if (sig !== Tab.stationsSig) {
      Tab.stationsSig = sig;
      if (el.tabStationGrid) {
        el.tabStationGrid.style.setProperty('--stcols', String(cols));
        el.tabStationGrid.dataset.cols = String(cols);
        el.tabStationGrid.innerHTML = q.map(function (ex, i) { return stationCardHTML(ex, i); }).join('');
      }
    }

    if (Tab.stationPhase !== st.phase) {
      Tab.stationPhase = st.phase;
      el.tabStations.dataset.phase = st.phase;
      if (el.tabCue) el.tabCue.className = 'st-cue ' + st.phase;
    }
    var cue = C.tabataStationCue(st.phase, q.length);
    if (Tab.cueText !== cue) {
      Tab.cueText = cue;
      if (el.tabCue) el.tabCue.textContent = cue;
    }
  }

  /* 타이머 카드 속 "지금 동작" — 그림(서킷) 또는 큰 이름(줄넘기) */
  function renderTabataExercise(st) {
    if (!el.tabEx) return;
    var q = App.tabataQueue || [];
    var group = tabataView() === 'group';
    if (el.tabDisplay) el.tabDisplay.classList.toggle('linked', q.length > 0 && group);
    var ex = C.tabataQueueStep(q, st.phase, st.round);
    var on = !!ex && st.phase !== 'done' && group;
    el.tabEx.hidden = !on;
    if (!on) {
      el.tabExArt.dataset.ex = '';
      return;
    }
    var rest = st.phase === 'rest';
    var rope = isRopeExercise(ex);
    el.tabEx.dataset.phase = st.phase;
    el.tabEx.dataset.rope = rope ? '1' : '0';
    el.tabExK.textContent = rest ? '다음 동작' : (st.phase === 'ready' ? '첫 동작' : '지금 동작');
    if (el.tabExName.textContent !== ex.name) el.tabExName.textContent = ex.name;
    var kind = rope ? 'rope' : 'art';
    if (el.tabExArt.dataset.ex !== ex.id || el.tabExArt.dataset.kind !== kind) {
      el.tabExArt.dataset.ex = ex.id;
      el.tabExArt.dataset.kind = kind;
      el.tabExArt.innerHTML = rope
        ? '<span class="tab-ex-word" style="--n:' + wordEm(ex.name) + '">' + esc(ex.name) + '</span>'
        : (ex.art
          ? '<img src="' + ex.art + '" alt="' + esc(ex.name) + '" width="512" height="512" decoding="async" draggable="false">'
          : '<span class="tab-ex-emoji" aria-hidden="true">' + esc(ex.emoji || '🥋') + '</span>');
    }
  }

  /* 뽑아서 뒤집은 카드 → 타바타 큐. 시작은 자동으로 하지 않습니다. */
  function linkToTabata() {
    if (App.phase !== 'dealt' || !App.cards.length) {
      toast('카드를 먼저 뽑아 주세요');
      return;
    }
    var queue = C.tabataQueueFromCards(App.cards);
    if (!queue.length) return;
    App.tabataQueue = queue;
    /* 라운드는 동작 수만큼(1바퀴). 운동·휴식·음악 설정은 그대로 둡니다. */
    App.tabata.rounds = C.tabataQueueRounds(queue.length, 1);
    saveTabata();
    /* 뒤로가기 → 뽑아 둔 카드 화면 그대로 */
    App.tabataReturnMode = App.mode === 'tabata' ? (App.tabataReturnMode || 'circuit') : App.mode;
    App.tabataReturnTo = 'play';
    App.mode = 'tabata';
    saveSettings();
    App.view = 'tabata';
    stopTimer();
    tabataReset();
    applyView();
    updateHeader();
    renderTabataSettings();
    renderTabataQueue();
    renderTabataDisplay();
    pushNav('tabata');
    Sfx.tap();
    toast('🔥 ' + queue.length + '개 동작 연결 완료', 2600);
  }

  function clearTabataQueue(silent) {
    App.tabataQueue = [];
    Tab.uiQueueIdx = -1;
    Tab.stationsSig = '';
    renderTabataQueue();
    renderLapsChips();
    renderTabataDisplay();
    if (!silent) {
      Sfx.tap();
      toast('연결을 비웠어요 — 일반 타바타로 진행합니다');
    }
  }

  function renderTabataDisplay() {
    if (!Tab.timeline) tabataPrepare();
    var tl = Tab.timeline;
    var st = C.tabataStateAt(tl, Tab.elapsed);
    el.tabata.dataset.phase = st.phase;
    el.tabBadge.textContent = C.tabataBadge(st.phase);
    el.tabCount.textContent = String(st.count);
    el.tabRound.textContent = st.phase === 'ready'
      ? ('ROUND 1 / ' + st.rounds)
      : (st.phase === 'done'
        ? ('ROUND ' + st.rounds + ' / ' + st.rounds)
        : ('ROUND ' + st.round + ' / ' + st.rounds));
    el.tabTotal.textContent = '남은 시간 ' + C.formatClock(st.totalCount);
    el.tabFill.style.width = (st.totalProgress * 100).toFixed(2) + '%';

    var live = Tab.running && !Tab.paused;
    el.tabStart.textContent = Tab.done ? '↻ 다시 시작' : '▶ 시작';
    el.tabStart.disabled = live || Tab.paused;
    el.tabPause.textContent = Tab.paused ? '▶ 계속' : '⏸ 일시정지';
    el.tabPause.disabled = !Tab.running;
    el.tabReset.disabled = !(Tab.running || Tab.paused || Tab.done || Tab.elapsed > 0);

    renderTabataExercise(st);
    markQueueActive(queueStateIndex(st));
    renderTabataStations(st);
    renderMusicSeek();
  }

  /* =========================================================
   * 종목 관리
   * ======================================================= */
  function markForm() {
    $$('#fCat button').forEach(function (b) { b.classList.toggle('on', b.dataset.cat === Form.cat); });
    $$('#fTiers button').forEach(function (b) { b.classList.toggle('on', Form.tiers.indexOf(b.dataset.tier) >= 0); });
    $$('#fEmoji button').forEach(function (b) { b.classList.toggle('on', b.textContent === Form.emoji); });
  }

  function tierLine(ex) {
    if (!ex.t) {
      return (ex.tiers || C.DIFFICULTIES.map(function (d) { return d.id; })).map(function (id) {
        var d = C.difficultyById(id);
        return d ? d.emoji + ' ' + (ex.target || '') : '';
      }).join('  ');
    }
    return C.DIFFICULTIES.map(function (d) {
      var t = ex.t[d.key];
      return t ? d.emoji + ' ' + t.n + t.u : d.emoji + ' –';
    }).join('  ');
  }

  function renderManager() {
    var myC = myCustom();
    var off = myDisabled();
    var hid = myHidden();
    var base = C.baseDeck(App.mode);
    el.mgrMode.textContent = C.modeById(App.mode).emoji + ' ' + C.modeById(App.mode).label;
    el.mgrMode.dataset.mode = App.mode;
    el.fEmojiField.style.display = App.mode === 'rope' ? 'none' : '';
    el.fCatField.style.display = App.mode === 'rope' ? 'none' : '';
    el.mPool.textContent = poolSize();
    el.mCustomCount.textContent = myC.length;
    el.mCustomHint.textContent = myC.length ? myC.length + '개' : '0개';
    el.mOffCount.textContent = off.length;
    if (el.mHiddenCount) el.mHiddenCount.textContent = hid.length;
    el.mBuiltinTotal.textContent = base.length;
    el.mBuiltinHint.textContent = (base.length - off.length - hid.length) + ' / ' + base.length;
    renderFormChips();
    markForm();

    /* 내 종목 */
    if (!myC.length) {
      el.customList.innerHTML = '';
    } else {
      el.customList.innerHTML = myC.map(function (c) {
        var cat = C.categoryById(c.cat);
        return '<div class="mrow" data-cid="' + esc(c.id) + '">' +
          (App.mode === 'rope' ? '' : '<span class="remoji">' + esc(c.emoji || '🥋') + '</span>') +
          '<div class="rmain"><b>' + esc(c.name) + '</b>' +
          '<small>' + (c.boss ? '<span class="bossmark">🔥BOSS</span> · ' : '') + cat.icon + ' ' + cat.label + ' · ' + esc(c.target) + (c.scale ? ' (난이도 자동 조정)' : '') + ' · ' + tierLine(c) + '</small></div>' +
          '<button class="del" data-del="' + esc(c.id) + '">🗑️ 삭제</button>' +
          '</div>';
      }).join('');
    }

    /* 기본 종목 (줄넘기는 난이도별로 묶어서) */
    var q = (el.mSearch.value || '').trim().toLowerCase();
    var html = '';
    var groups;
    if (App.mode === 'rope') {
      groups = C.DIFFICULTIES.map(function (d) {
        var list = base.filter(function (e) { return e.t && e.t[d.key] && hid.indexOf(e.id) < 0; });
        return { label: d.emoji + ' ' + diffLabel(d) + ' · ' + list.length + '개', list: list };
      });
    } else {
      groups = C.categoryIds(App.mode).map(function (cid) {
        var cat = C.CATEGORIES[cid];
        var list = base.filter(function (e) { return e.cat === cid && hid.indexOf(e.id) < 0; });
        return { label: cat.icon + ' ' + cat.label, list: list };
      });
    }
    groups.forEach(function (g) {
      var list = g.list;
      if (q) list = list.filter(function (e) { return e.name.toLowerCase().indexOf(q) >= 0; });
      if (!list.length) return;
      html += '<div class="cat-head">' + g.label + '</div>';
      list.forEach(function (e) {
        var on = off.indexOf(e.id) < 0;
        html += '<div class="mrow" data-bid="' + e.id + '">' +
          (App.mode === 'rope' ? '' : '<span class="remoji">' + e.emoji + '</span>') +
          '<div class="rmain"><b>' + esc(e.name) + '</b>' +
          '<small>' + (e.boss ? '<span class="bossmark">🔥BOSS</span> · ' : '') + builtinLine(e) + '</small></div>' +
          '<button class="toggle' + (on ? ' on' : '') + '" data-toggle="' + e.id + '">' + (on ? '사용 중' : '꺼짐') + '</button>' +
          '<button class="del ico" data-bdel="' + e.id + '" title="목록에서 지우기" aria-label="' + esc(e.name) + ' 목록에서 지우기">🗑️</button>' +
          '</div>';
      });
    });
    el.builtinList.innerHTML = html || '<div class="mrow"><div class="rmain"><small>검색 결과가 없어요</small></div></div>';
  }

  function builtinLine(e) {
    if (App.mode === 'rope') {
      return Object.keys(e.t).map(function (k) {
        var d = C.DIFFICULTIES.filter(function (x) { return x.key === k; })[0];
        return d ? d.emoji + ' ' + e.t[k].n + e.t[k].u : '';
      }).join(' ');
    }
    return tierLine(e);
  }

  /* 모드에 맞는 분류 칩 (서킷 5개 / 줄넘기 5개) */
  function renderFormChips() {
    var ids = C.categoryIds(App.mode);
    if (ids.indexOf(Form.cat) < 0) Form.cat = ids[0];
    if (el.fCat.dataset.mode === App.mode && el.fCat.children.length === ids.length) return;
    el.fCat.dataset.mode = App.mode;
    el.fCat.innerHTML = ids.map(function (id) {
      var c = C.CATEGORIES[id];
      return '<button type="button" data-cat="' + id + '">' + c.icon + ' ' + c.label + '</button>';
    }).join('');
    markForm();
  }

  function openManager(fromHistory) {
    renderManager();
    el.mgrModal.classList.add('show');
    if (!fromHistory) pushNav('play');
    setTimeout(function () { try { el.fName.focus(); } catch (e) {} }, 60);
  }
  function closeManager(fromHistory) {
    var wasOpen = el.mgrModal.classList.contains('show');
    el.mgrModal.classList.remove('show');
    App.armDel = null;
    /* 모달을 열 때 쌓아 둔 history 기록을 정리 → 안드로이드 뒤로가기가 한 번에 홈으로 */
    if (!wasOpen || fromHistory) return;
    try {
      if (history.state && history.state.mgr) {
        Nav.lock = true;
        setTimeout(function () { Nav.lock = false; }, 450);
        history.back();
      }
    } catch (e) { Nav.lock = false; }
  }

  function addCustom() {
    var res = C.makeCustomExercise({
      name: el.fName.value,
      cat: Form.cat,
      target: el.fTarget.value,
      tiers: Form.tiers,
      emoji: App.mode === 'rope' ? '🪢' : Form.emoji,
      boss: el.fBoss.checked,
      scale: el.fScale.checked
    }, { mode: App.mode });
    if (!res.ok) {
      el.fErr.textContent = '⚠ ' + res.errors[0];
      el.fErr.classList.remove('ok');
      return;
    }
    var ex = res.exercise;
    myCustom().push({
      id: ex.id, name: ex.name, emoji: ex.emoji, cat: ex.cat, boss: ex.boss,
      scale: ex.scale, tiers: ex.tiers, target: ex.target, tip: ex.tip, t: ex.t
    });
    saveCustom();
    el.fName.value = '';
    el.fTarget.value = '';
    el.fBoss.checked = false;
    el.fErr.textContent = '✅ "' + ex.name + '" 추가 완료 — 다음 뽑기부터 나옵니다';
    el.fErr.classList.add('ok');
    renderManager();
    updateHeader();
    Sfx.tap();
    toast('➕ ' + ex.name + ' 종목을 추가했어요');
  }

  /* =========================================================
   * 이벤트 연결
   * ======================================================= */
  function bind() {
    /* 홈 · 모드 이동 */
    $$('#hubCards .hub-card').forEach(function (b) {
      b.addEventListener('click', function () {
        Sfx.unlock();
        enterMode(b.dataset.mode);
      });
    });
    el.backBtn.addEventListener('click', goBack);
    el.brandHome.addEventListener('click', goBack);

    /* 안드로이드 하드웨어/제스처 뒤로가기 · 브라우저 뒤로가기 */
    window.addEventListener('popstate', function (e) {
      applyNavState(e.state);
    });

    /* 타바타 */
    el.tabWorkMinus.addEventListener('click', function () { nudgeTabata('workout', -1); });
    el.tabWorkPlus.addEventListener('click', function () { nudgeTabata('workout', 1); });
    el.tabRestMinus.addEventListener('click', function () { nudgeTabata('rest', -1); });
    el.tabRestPlus.addEventListener('click', function () { nudgeTabata('rest', 1); });
    el.tabRoundsMinus.addEventListener('click', function () { nudgeTabata('rounds', -1); });
    el.tabRoundsPlus.addEventListener('click', function () { nudgeTabata('rounds', 1); });
    $$('#tabWorkPresets button').forEach(function (b) {
      b.addEventListener('click', function () { setTabataValue('workout', num(b.dataset.w, 20)); });
    });
    $$('#tabRestPresets button').forEach(function (b) {
      b.addEventListener('click', function () { setTabataValue('rest', num(b.dataset.r, 10)); });
    });
    el.tabMusicBtn.addEventListener('click', function () { el.tabMusicFile.click(); });
    el.tabMusicFile.addEventListener('change', function () {
      var f = el.tabMusicFile.files && el.tabMusicFile.files[0];
      setMusicFile(f || null);
      el.tabMusicFile.value = '';
    });
    el.tabMusicClear.addEventListener('click', function () { setMusicFile(null); });
    el.tabVol.addEventListener('input', function () {
      setVolume(num(el.tabVol.value, 70) / 100);
    });
    el.tabSeek.addEventListener('input', function () {
      Tab.seekDrag = true;
      seekMusic(num(el.tabSeek.value, 0), !(Tab.running && !Tab.paused));
    });
    el.tabSeek.addEventListener('change', function () {
      Tab.seekDrag = false;
      seekMusic(num(el.tabSeek.value, 0), !(Tab.running && !Tab.paused));
    });
    el.tabStart.addEventListener('click', function () { tabataStart(); });
    el.tabCfgBtn.addEventListener('click', function () {
      Tab.cfgOpen = !tabCfgOpen();
      applyTabataChrome();
      Sfx.tap();
    });
    el.tabPause.addEventListener('click', function () {
      if (Tab.paused) tabataStart(); else tabataPause();
    });
    el.tabReset.addEventListener('click', function () { tabataReset(); Sfx.tap(); });

    /* 카드 → 타바타 이어하기 */
    el.tabataLinkBtn.addEventListener('click', linkToTabata);
    el.tabQueueClear.addEventListener('click', function () { clearTabataQueue(); });
    el.tabView.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-view]') : null;
      if (!b) return;
      setTabataView(b.dataset.view);
    });
    $$('#tabLaps button').forEach(function (b) {
      b.addEventListener('click', function () {
        var n = App.tabataQueue.length;
        if (!n) return;
        App.tabata.rounds = C.tabataQueueRounds(n, num(b.dataset.laps, 1));
        applyTabataSettings();
        Sfx.tap();
      });
    });

    el.cntMinus.addEventListener('click', function () {
      App.count = C.clampCount(App.count - 1);
      saveSettings(); updateHeader();
    });
    el.cntPlus.addEventListener('click', function () {
      App.count = C.clampCount(App.count + 1);
      saveSettings(); updateHeader();
    });
    $$('#modeSwitch .mode-pill').forEach(function (b) {
      b.addEventListener('click', function () { enterMode(b.dataset.mode); });
    });
    $$('#diffs .diff').forEach(function (b) {
      b.addEventListener('click', function () {
        App.difficulty = C.normalizeDifficulty(b.dataset.diff);
        saveSettings(); updateHeader();
        if (App.phase === 'dealt') toast(App.difficulty === 'all' ? '🎲 랜덤 난이도 — 다시 뽑으면 적용됩니다' : (C.difficultyById(App.difficulty).emoji + ' ' + C.difficultyById(App.difficulty).label + ' 난이도 — 다시 뽑으면 적용됩니다'));
      });
    });

    el.startBtn.addEventListener('click', startDraw);
    el.mixBar.addEventListener('click', function (e) {
      var mb = e.target.closest ? e.target.closest('[data-mix]') : null;
      if (mb) {
        var row = mb.closest('.mix-step');
        var k = row.getAttribute('data-tier');
        var d = num(mb.getAttribute('data-mix'), 0);
        var m = C.normalizeMix(App.mix);
        var sum = m.b + m.i + m.a;
        if (d > 0 && sum >= C.CARD_MAX) { toast('카드는 최대 ' + C.CARD_MAX + '장까지예요'); return; }
        App.mix = { b: m.b, i: m.i, a: m.a };
        App.mix[k] = Math.max(0, m[k] + d);
        var s2 = C.mixSum(App.mix);
        if (s2 > App.count) App.count = Math.min(C.CARD_MAX, s2);
        saveSettings(); updateHeader(); Sfx.tap();
        return;
      }
      if (e.target.closest && e.target.closest('#mixReset')) {
        App.mix = { b: 0, i: 0, a: 0 };
        saveSettings(); updateHeader(); Sfx.tap();
      }
    });
    el.againBtn.addEventListener('click', startDraw);
    el.flipAllBtn.addEventListener('click', flipAll);

    el.grid.addEventListener('click', function (e) {
      var rb = e.target.closest ? e.target.closest('[data-reroll]') : null;
      if (rb) {
        e.stopPropagation();
        e.preventDefault();
        rerollAt(num(rb.getAttribute('data-reroll'), -1));
        return;
      }
      var node = e.target.closest ? e.target.closest('.card') : null;
      if (!node) return;
      var i = num(node.dataset.i, -1);
      if (i >= 0) flipCard(i);
    });
    el.grid.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var node = e.target.closest ? e.target.closest('.card') : null;
      if (!node || e.target.closest('[data-reroll]')) return;
      e.preventDefault();
      flipCard(num(node.dataset.i, -1));
    });

    el.soundBtn.addEventListener('click', function () {
      App.sound = !App.sound;
      Sfx.setEnabled(App.sound);
      saveSettings(); updateHeader();
      if (App.sound) Sfx.tap();
    });
    el.fullBtn.addEventListener('click', toggleFull);

    el.mgrBtn.addEventListener('click', function () { openManager(); });
    el.poolChip.addEventListener('click', function () { openManager(); });
    el.mgrClose.addEventListener('click', function () { closeManager(); });
    el.mgrModal.addEventListener('click', function (e) {
      if (e.target === el.mgrModal) closeManager();
    });

    $$('#fTiers button').forEach(function (b) {
      b.addEventListener('click', function () {
        var t = b.dataset.tier;
        var i = Form.tiers.indexOf(t);
        if (i >= 0) {
          if (Form.tiers.length === 1) { toast('난이도는 하나 이상 골라야 해요'); return; }
          Form.tiers.splice(i, 1);
        } else Form.tiers.push(t);
        markForm();
      });
    });
    $$('#fEmoji button').forEach(function (b) {
      b.addEventListener('click', function () { Form.emoji = b.textContent; markForm(); });
    });
    el.fCat.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-cat]') : null;
      if (!b) return;
      Form.cat = b.getAttribute('data-cat');
      markForm();
    });
    el.fAdd.addEventListener('click', addCustom);
    el.fName.addEventListener('keydown', function (e) { if (e.key === 'Enter') addCustom(); });
    el.fTarget.addEventListener('keydown', function (e) { if (e.key === 'Enter') addCustom(); });

    el.customList.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-del]') : null;
      if (!b) return;
      var id = b.getAttribute('data-del');
      if (App.armDel !== id) {
        App.armDel = id;
        b.classList.add('arm');
        b.textContent = '정말 삭제?';
        clearTimeout(App._armTm);
        App._armTm = setTimeout(function () {
          App.armDel = null;
          if (b.isConnected) { b.classList.remove('arm'); b.textContent = '🗑️ 삭제'; }
        }, 2600);
        return;
      }
      App.custom[App.mode] = myCustom().filter(function (c) { return c.id !== id; });
      App.armDel = null;
      saveCustom(); renderManager(); updateHeader();
      toast('🗑️ 종목을 삭제했어요');
    });

    el.builtinList.addEventListener('click', function (e) {
      var del = e.target.closest ? e.target.closest('[data-bdel]') : null;
      if (del) {
        var bid = del.getAttribute('data-bdel');
        var key = 'b:' + bid;
        if (App.armDel !== key) {
          App.armDel = key;
          del.classList.add('arm');
          del.textContent = '정말?';
          clearTimeout(App._armTm);
          App._armTm = setTimeout(function () {
            App.armDel = null;
            if (del.isConnected) { del.classList.remove('arm'); del.textContent = '🗑️'; }
          }, 2600);
          return;
        }
        App.armDel = null;
        var offNow = myDisabled();
        var oi = offNow.indexOf(bid);
        if (oi >= 0) offNow.splice(oi, 1);
        var hids = myHidden();
        if (hids.indexOf(bid) < 0) hids.push(bid);
        saveDisabled(); saveHidden();
        renderManager(); updateHeader();
        toast('🗑️ 목록에서 지웠어요 — 아래 "기본 목록 복원"으로 되돌릴 수 있어요', 2800);
        return;
      }
      var b = e.target.closest ? e.target.closest('[data-toggle]') : null;
      if (!b) return;
      var id = b.getAttribute('data-toggle');
      var off = myDisabled();
      var i = off.indexOf(id);
      if (i >= 0) off.splice(i, 1);
      else off.push(id);
      saveDisabled(); renderManager(); updateHeader();
      Sfx.tap();
    });

    el.mSearch.addEventListener('input', renderManager);
    el.allOn.addEventListener('click', function () {
      App.disabled[App.mode] = [];
      App.hidden[App.mode] = [];
      saveDisabled(); saveHidden(); renderManager(); updateHeader();
      toast('↩️ 기본 종목을 모두 되살렸어요');
    });

    $$('#presetGroup .preset').forEach(function (b) {
      b.addEventListener('click', function () {
        App.timerSec = num(b.dataset.sec, 30);
        saveSettings(); updateHeader();
        if (Timer.running) startTimer();
      });
    });
    el.timerBtn.addEventListener('click', function () {
      if (Timer.running) stopTimer();
      else startTimer();
    });
    el.tbPause.addEventListener('click', togglePause);
    el.tbStop.addEventListener('click', stopTimer);

    window.addEventListener('resize', function () {
      clearTimeout(App._rz);
      App._rz = setTimeout(function () { layout(); applyTabataChrome(); }, 90);
    });
    if (window.ResizeObserver) {
      try {
        new ResizeObserver(function () {
          clearTimeout(App._ro);
          App._ro = setTimeout(layout, 40);
        }).observe(el.stage);
      } catch (e) {}
    }

    document.addEventListener('keydown', function (e) {
      var tag = (e.target && e.target.tagName || '').toLowerCase();
      var typing = tag === 'input' || tag === 'textarea' || tag === 'select';
      if (e.key === 'Escape') {
        if (el.mgrModal.classList.contains('show')) { closeManager(); e.preventDefault(); }
        else if (App.view !== 'home') { goBack(); e.preventDefault(); }
        return;
      }
      if (typing || el.mgrModal.classList.contains('show')) return;

      /* 홈: 1·2·3 으로 모드 선택 */
      if (App.view === 'home') {
        if (/^[1-3]$/.test(e.key)) {
          e.preventDefault();
          enterMode(['circuit', 'rope', 'tabata'][num(e.key, 1) - 1]);
        }
        return;
      }

      /* 타바타: Space 시작/일시정지, R 초기화 */
      if (App.mode === 'tabata' && App.view === 'tabata') {
        if (e.key === ' ' || e.key === 'Enter') {
          if (tag === 'button') return;
          e.preventDefault();
          if (Tab.paused || !Tab.running) tabataStart();
          else tabataPause();
        } else if (e.key === 'r' || e.key === 'R') {
          e.preventDefault();
          tabataReset();
        } else if (e.key === 'v' || e.key === 'V') {
          e.preventDefault();
          setTabataView(tabataView() === 'stations' ? 'group' : 'stations');
        } else if (e.key === 'f' || e.key === 'F') {
          e.preventDefault(); toggleFull();
        } else if (e.key === 's' || e.key === 'S') {
          e.preventDefault(); App.sound = !App.sound; Sfx.setEnabled(App.sound); saveSettings(); updateHeader();
        }
        return;
      }

      if (e.key === ' ' || e.key === 'Enter') {
        if (tag === 'button') return;
        e.preventDefault(); startDraw();
      } else if (e.key === 'a' || e.key === 'A') {
        e.preventDefault(); flipAll();
      } else if (e.key === 'r' || e.key === 'R') {
        e.preventDefault(); startDraw();
      } else if (e.key === 't' || e.key === 'T') {
        e.preventDefault();
        if (Timer.running) stopTimer(); else startTimer();
      } else if (e.key === 'f' || e.key === 'F') {
        e.preventDefault(); toggleFull();
      } else if (e.key === 's' || e.key === 'S') {
        e.preventDefault(); App.sound = !App.sound; Sfx.setEnabled(App.sound); saveSettings(); updateHeader();
      } else if (e.key === 'e' || e.key === 'E') {
        e.preventDefault(); openManager();
      } else if (/^[1-8]$/.test(e.key)) {
        flipCard(parseInt(e.key, 10) - 1);
      }
    });

    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) return;
      if (Timer.running && !Timer.paused) togglePause();
      if (Tab.running && !Tab.paused) tabataPause();
    });
  }

  function toggleFull() {
    var d = document;
    if (!d.fullscreenElement) {
      var p = d.documentElement.requestFullscreen && d.documentElement.requestFullscreen();
      if (p && p.catch) p.catch(function () {});
    } else if (d.exitFullscreen) {
      try { d.exitFullscreen(); } catch (e) {}
    }
  }

  /* =========================================================
   * 초기화
   * ======================================================= */
  function cache() {
    el.viewHome = $('#viewHome');
    el.viewPlay = $('#viewPlay');
    el.viewTabata = $('#viewTabata');
    el.tabata = el.viewTabata;
    el.hubCards = $('#hubCards');
    el.backBtn = $('#backBtn');
    el.brandHome = $('#brandHome');
    el.topMid = $('.top-mid');
    el.cardChip = $('#cardChip');
    el.poolChip = $('#poolChip');
    el.poolCount = $('#poolCount');
    el.cardChipN = $('#cardChipN');
    el.modeSwitch = $('#modeSwitch');
    el.mixBar = $('#mixBar');
    el.mixB = $('#mixB');
    el.mixI = $('#mixI');
    el.mixA = $('#mixA');
    el.mixSum = $('#mixSum');
    el.mixReset = $('#mixReset');
    el.mixALabel = $('#mixALabel');
    el.brandSub = $('#brandSub');
    el.heroTitle = $('#heroTitle');
    el.heroDesc = $('#heroDesc');
    el.mgrMode = $('#mgrMode');
    el.mgrBtn = $('#mgrBtn');
    el.mgrBadge = $('#mgrBadge');
    el.soundBtn = $('#soundBtn');
    el.fullBtn = $('#fullBtn');
    el.cntMinus = $('#cntMinus');
    el.cntPlus = $('#cntPlus');
    el.cntVal = $('#cntVal');
    el.startBtn = $('#startBtn');
    el.stage = $('#stage');
    el.idle = $('#idle');
    el.shuffle = $('#shuffle');
    el.grid = $('#grid');
    el.timerBar = $('#timerBar');
    el.tbBadge = $('#tbBadge');
    el.tbName = $('#tbName');
    el.tbNext = $('#tbNext');
    el.tbTime = $('#tbTime');
    el.tbFill = $('#tbFill');
    el.tbPause = $('#tbPause');
    el.tbStop = $('#tbStop');
    el.bottomBar = $('#bottomBar');
    el.againBtn = $('#againBtn');
    el.flipAllBtn = $('#flipAllBtn');
    el.timerBtn = $('#timerBtn');
    el.mgrModal = $('#mgrModal');
    el.mgrClose = $('#mgrClose');
    el.mPool = $('#mPool');
    el.mCustomCount = $('#mCustomCount');
    el.mCustomHint = $('#mCustomHint');
    el.mOffCount = $('#mOffCount');
    el.mHiddenCount = $('#mHiddenCount');
    el.mBuiltinTotal = $('#mBuiltinTotal');
    el.mBuiltinHint = $('#mBuiltinHint');
    el.customList = $('#customList');
    el.builtinList = $('#builtinList');
    el.mSearch = $('#mSearch');
    el.allOn = $('#allOn');
    el.fEmoji = $('#fEmoji');
    el.fName = $('#fName');
    el.fTarget = $('#fTarget');
    el.fCat = $('#fCat');
    el.fCatField = $('#fCatField');
    el.fTiers = $('#fTiers');
    el.fEmojiField = $('#fEmojiField');
    el.fBoss = $('#fBoss');
    el.fScale = $('#fScale');
    el.fErr = $('#fErr');
    el.fAdd = $('#fAdd');
    el.toast = $('#toast');
    el.flash = $('#flash');
    el.sdeck = $('.sdeck');
    el.slabel = $('.slabel');

    /* 타바타 */
    el.tabSet = $('#tabSet');
    el.tabCfg = $('#tabCfg');
    el.tabCfgBtn = $('#tabCfgBtn');
    el.tabWorkMinus = $('#tabWorkMinus');
    el.tabWorkPlus = $('#tabWorkPlus');
    el.tabWorkVal = $('#tabWorkVal');
    el.tabRestMinus = $('#tabRestMinus');
    el.tabRestPlus = $('#tabRestPlus');
    el.tabRestVal = $('#tabRestVal');
    el.tabRoundsMinus = $('#tabRoundsMinus');
    el.tabRoundsPlus = $('#tabRoundsPlus');
    el.tabRoundsVal = $('#tabRoundsVal');
    el.tabMusicBtn = $('#tabMusicBtn');
    el.tabMusicFile = $('#tabMusicFile');
    el.tabMusicClear = $('#tabMusicClear');
    el.tabFile = $('#tabFile');
    el.tabVol = $('#tabVol');
    el.tabSeek = $('#tabSeek');
    el.tabSeekWrap = $('#tabSeekWrap');
    el.tabSeekTime = $('#tabSeekTime');
    el.tabBadge = $('#tabBadge');
    el.tabCount = $('#tabCount');
    el.tabRound = $('#tabRound');
    el.tabTotal = $('#tabTotal');
    el.tabFill = $('#tabFill');
    el.tabStart = $('#tabStart');
    el.tabPause = $('#tabPause');
    el.tabReset = $('#tabReset');
    el.tabDisplay = $('#tabDisplay');
    el.tabEx = $('#tabEx');
    el.tabExArt = $('#tabExArt');
    el.tabExK = $('#tabExK');
    el.tabExName = $('#tabExName');
    el.tabQueueBar = $('#tabQueueBar');
    el.tabQueueStrip = $('#tabQueueStrip');
    el.tabQueueClear = $('#tabQueueClear');
    el.tabView = $('#tabView');
    el.tabStations = $('#tabStations');
    el.tabStationGrid = $('#tabStationGrid');
    el.tabCue = $('#tabCue');
    el.tabStationsHint = $('#tabStationsHint');
    el.tabLaps = $('#tabLaps');
    el.tabataLinkBtn = $('#tabataLinkBtn');
  }

  function init() {
    cache();
    App.reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    loadState();
    Sfx.setEnabled(App.sound);

    el.fEmoji.innerHTML = C.PRESET_EMOJI.map(function (e) {
      return '<button type="button">' + e + '</button>';
    }).join('');

    Form.cat = App.mode === 'rope' ? 'rope_basic' : 'taekwondo';
    renderFormChips();
    bind();
    /* 앱은 항상 홈에서 시작 — 하드웨어 뒤로가기가 헛돌지 않게 현재 기록을 홈으로 */
    try { history.replaceState({ cp: 1, v: 'home', m: '', mgr: 0 }, ''); } catch (e) {}
    updateHeader();
    tabataPrepare();
    renderTabataView();
    renderTabataSettings();
    renderTabataDisplay();
    applyTabataChrome();
    applyView();
    renderStage();
    layout();

    /* 자동 검증용 상태 노출 (테스트 스크립트에서만 사용) */
    window.CircuitPickTest = {
      state: function () {
        var st = Tab.timeline ? C.tabataStateAt(Tab.timeline, Tab.elapsed) : null;
        return {
          view: App.view,
          backLabel: backLabel(),
          tabataReturnTo: App.tabataReturnTo || '',
          mode: App.mode,
          running: Tab.running,
          paused: Tab.paused,
          done: Tab.done,
          elapsed: Tab.elapsed,
          phase: st && st.phase,
          count: st && st.count,
          round: st && st.round,
          total: Tab.timeline && Tab.timeline.total,
          rounds: tabataSettings().rounds,
          queue: App.tabataQueue.map(function (e) { return e.name; }),
          queueLen: App.tabataQueue.length,
          viewMode: tabataView(),
          cfgOpen: tabCfgOpen(),
          queueBarShown: el.tabQueueBar ? !el.tabQueueBar.hidden : false,
          shortLandscape: isShortLandscape(),
          stationCue: el.tabCue ? el.tabCue.textContent : '',
          stationCols: el.tabStationGrid ? num(el.tabStationGrid.dataset.cols, 0) : 0,
          stations: (function () {
            if (tabataView() !== 'stations' || !el.tabStationGrid || el.tabStationGrid.hidden) return [];
            return $$('.st-card', el.tabStationGrid).map(function (c) {
              var img = c.querySelector('img');
              var emo = c.querySelector('.tab-ex-emoji');
              var nm = c.querySelector('.st-name');
              var bw = c.querySelector('.st-bigword');
              var numEl = c.querySelector('.st-num');
              return {
                badge: numEl ? numEl.textContent : '',
                name: nm ? nm.textContent : (bw ? bw.textContent : ''),
                word: bw ? bw.textContent : '',
                art: img ? img.getAttribute('src') : '',
                loaded: img ? !!(img.complete && img.naturalWidth > 0) : false,
                emoji: emo ? emo.textContent : ''
              };
            });
          })(),
          exercise: (el.tabEx && !el.tabEx.hidden) ? el.tabExName.textContent : '',
          exerciseLabel: (el.tabEx && !el.tabEx.hidden) ? el.tabExK.textContent : '',
          exerciseArt: (function () {
            var img = el.tabExArt && el.tabExArt.querySelector('img');
            return img ? { src: img.getAttribute('src'), loaded: !!(img.complete && img.naturalWidth > 0) } : null;
          })(),
          music: {
            name: Tab.fileName,
            loaded: !!Tab.url,
            duration: musicDuration(),
            startAt: Tab.startAt,
            seekVisible: !!(el.tabSeekWrap && !el.tabSeekWrap.hidden),
            playing: !!(Tab.audio && Tab.url && !Tab.audio.paused),
            volume: Tab.audio ? Tab.audio.volume : 0,
            time: Tab.audio ? Tab.audio.currentTime : 0
          },
          spoken: Tab.spoken.slice(),
          last: Tab.last
        };
      },
      seek: function (sec) {
        if (!Tab.timeline) tabataPrepare();
        var v = Math.max(0, Math.min(Tab.timeline.total, Number(sec) || 0));
        Tab.elapsed = v;
        Tab.startedAt = Date.now() - v * 1000;
        Tab.cueIdx = 0;
        while (Tab.cueIdx < Tab.cues.length && Tab.cues[Tab.cueIdx].at <= v - 0.001) Tab.cueIdx++;
        renderTabataDisplay();
        return this.state();
      }
    };

    if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
      navigator.serviceWorker.register('sw.js').catch(function () {});
    }
  }

  init();
})();
