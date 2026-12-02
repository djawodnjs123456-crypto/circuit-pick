/*!
 * CIRCUIT PICK - 화면 조작
 * 카드 뽑기 · 뒤집기 · 서킷 타이머 · 종목 관리
 */
(function () {
  'use strict';

  var C = window.CircuitCore;
  var Sfx = window.Sfx;
  var P = window.Poses;

  var LS = {
    custom: 'cp_custom_v2',
    disabled: 'cp_disabled_v2',
    customV1: 'cp_custom_v1',
    disabledV1: 'cp_disabled_v1',
    settings: 'cp_settings_v1'
  };

  var App = {
    mode: C.DEFAULT_MODE,
    count: C.DEFAULT_COUNT,
    difficulty: C.DEFAULT_DIFFICULTY,
    sound: true,
    timerSec: 30,
    mix: { b: 0, i: 0, a: 0 },
    custom: { circuit: [], rope: [] },
    disabled: { circuit: [], rope: [] },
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
    App.custom = readModeMap(LS.custom, LS.customV1, function (x) { return x && x.name && x.target; });
    App.disabled = readModeMap(LS.disabled, LS.disabledV1, function (x) { return typeof x === 'string'; });
    App.disabled.circuit = App.disabled.circuit.map(String);
    App.disabled.rope = App.disabled.rope.map(String);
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

  function myCustom() { return App.custom[App.mode] || (App.custom[App.mode] = []); }
  function myDisabled() { return App.disabled[App.mode] || (App.disabled[App.mode] = []); }

  /* =========================================================
   * 덱
   * ======================================================= */
  function activeDeck() {
    return C.buildDeck({ mode: App.mode, custom: myCustom(), disabled: myDisabled() });
  }
  function poolSize(diff) {
    return C.deckFor(diff || App.difficulty, activeDeck()).length;
  }

  function updateHeader() {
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
    $$('#modeSwitch .mode-pill').forEach(function (b) {
      b.classList.toggle('on', b.dataset.mode === App.mode);
    });
    el.brandSub.textContent = C.modeById(App.mode).sub;
    var advBtn = document.querySelector('#diffs .diff[data-diff="advanced"] span');
    if (advBtn) advBtn.textContent = App.mode === 'rope' ? '상급' : '고급';
    if (el.mixALabel) el.mixALabel.textContent = App.mode === 'rope' ? '상급' : '고급';
    el.heroTitle.innerHTML = App.mode === 'rope'
      ? '오늘의 줄넘기는 <span>카드로 정한다</span>'
      : '오늘의 서킷은 <span>카드로 정한다</span>';
    el.heroDesc.innerHTML = App.mode === 'rope'
      ? '초급·중급·고급 스킬을 카드로 뽑아요. <b>카드 뽑기 시작!</b> 을 누르면<br>카드가 섞여 펼쳐집니다. 하나씩 뒤집거나, 한 번에 모두 뒤집으세요.'
      : '카드 수와 난이도를 고르고 <b>카드 뽑기 시작!</b> 을 누르면<br>카드가 섞여서 펼쳐집니다. 하나씩 눌러 뒤집거나, 한 번에 모두 뒤집으세요.';
    el.soundBtn.textContent = App.sound ? '🔊' : '🔇';
    el.soundBtn.classList.toggle('off', !App.sound);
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
    App.mode = m;
    App.phase = 'idle';
    App.cards = [];
    App.drawToken++;
    App.flipToken++;
    stopTimer();
    Form.cat = C.categoryIds(App.mode)[0];
    saveSettings();
    updateHeader();
    renderStage();
    if (el.mgrModal.classList.contains('show')) renderManager();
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
    var body = rope
      ? '<div class="rname">' + esc(c.name) + '</div>' +
        '<div class="btarget">' + c.amount + '<small>' + esc(c.unit) + '</small></div>' +
        '<div class="btip">' + esc(c.tip) + '</div>'
      : '<div class="bpose">' + (P ? P.svg(P.typeFor(c)) : '<span class="bemoji">' + c.emoji + '</span>') + '</div>' +
        '<div class="btarget">' + c.amount + '<small>' + esc(c.unit) + '</small></div>' +
        '<div class="bname">' + esc(c.name) + '</div>' +
        '<div class="btip">' + esc(c.tip) + '</div>';
    return '' +
      '<div class="card' + (c.flipped ? ' flipped' : '') + (c.boss ? ' boss' : '') + (rope ? ' rope' : '') + '"' +
      ' data-i="' + i + '" role="button" tabindex="0" style="--acc:' + acc + ';--d:' + (i * 70) + 'ms"' +
      ' aria-label="' + (i + 1) + '번 카드' + (c.flipped ? ' · ' + esc(c.name) : ' · 눌러서 뒤집기') + '">' +
        '<div class="ci">' +
          '<div class="face front">' +
            '<span class="fcorner tl"></span><span class="fcorner tr"></span>' +
            '<span class="fcorner bl"></span><span class="fcorner br"></span>' +
            '<span class="femblem">⚡</span>' +
            '<span class="fbrand">CIRCUIT<br><span>PICK</span></span>' +
            '<span class="fno">' + (i + 1) + '번</span>' +
          '</div>' +
          '<div class="face back">' +
            '<div class="bhead">' +
              '<span class="bcat">' + badge + '</span>' +
              (c.boss ? '<span class="bboss">🔥 BOSS</span>' : '') +
            '</div>' +
            body +
            '<button class="reroll" data-reroll="' + i + '" title="이 카드만 다시 뽑기" aria-label="' + (i + 1) + '번 카드만 다시 뽑기">↻</button>' +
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
    if (App.phase !== 'dealt' || !App.cards.length) return;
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

  function renderStage() {
    var showingCards = App.phase === 'dealt' && App.cards.length > 0;
    el.idle.classList.toggle('hidden', App.phase !== 'idle');
    el.shuffle.classList.toggle('on', App.phase === 'shuffling');
    el.bottomBar.hidden = !showingCards;
    el.startBtn.disabled = App.phase === 'shuffling';
    el.grid.dataset.n = showingCards ? String(App.cards.length) : '0';

    if (showingCards) {
      el.grid.innerHTML = App.cards.map(cardHTML).join('');
      $$('.card.dealing', el.grid).forEach(function (c) { c.classList.remove('dealing'); });
      // 새로 뽑힌 카드에 차례대로 등장 애니메이션
      $$('.card', el.grid).forEach(function (node, i) {
        node.classList.add('dealing');
        node.addEventListener('animationend', function once() {
          node.classList.remove('dealing');
          node.removeEventListener('animationend', once);
        });
      });
      // 이미 뒤집힌 카드(타이머 중 상태 유지 등)가 없으므로 그대로
      requestAnimationFrame(function () {
        layout();
        setTimeout(layout, 60);
      });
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
  }

  /* =========================================================
   * 뽑기
   * ======================================================= */
  function startDraw() {
    if (App.phase === 'shuffling') return;
    stopTimer();
    var deck = activeDeck();
    var pool = C.deckFor(App.difficulty, deck);
    if (pool.length < C.CARD_MIN) {
      toast('뽑을 종목이 부족해요. 📝 종목 관리에서 종목을 다시 켜 주세요.');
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
    renderStage();

    Sfx.unlock();
    Sfx.riffle();

    var token = ++App.drawToken;
    var wait = App.reduced ? 280 : 1180;
    setTimeout(function () {
      if (token !== App.drawToken) return;
      App.phase = 'dealt';
      renderStage();
      App.cards.forEach(function (_, i) {
        setTimeout(function () { Sfx.dealTick(i); }, App.reduced ? 0 : i * 70);
      });
    }, wait);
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
    var base = C.baseDeck(App.mode);
    el.mgrMode.textContent = C.modeById(App.mode).emoji + ' ' + C.modeById(App.mode).label;
    el.mgrMode.dataset.mode = App.mode;
    el.fEmojiField.style.display = App.mode === 'rope' ? 'none' : '';
    el.fCatField.style.display = App.mode === 'rope' ? 'none' : '';
    el.mPool.textContent = poolSize();
    el.mCustomCount.textContent = myC.length;
    el.mCustomHint.textContent = myC.length ? myC.length + '개' : '0개';
    el.mOffCount.textContent = off.length;
    el.mBuiltinTotal.textContent = base.length;
    el.mBuiltinHint.textContent = (base.length - off.length) + ' / ' + base.length;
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
          '<div class="rmain"><b>' + esc(c.name) + (c.boss ? ' <span class="bossmark">🔥BOSS</span>' : '') + '</b>' +
          '<small>' + cat.icon + ' ' + cat.label + ' · ' + esc(c.target) + (c.scale ? ' (난이도 자동 조정)' : '') + ' · ' + tierLine(c) + '</small></div>' +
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
        var list = base.filter(function (e) { return e.t && e.t[d.key]; });
        return { label: d.emoji + ' ' + diffLabel(d) + ' · ' + list.length + '개', list: list };
      });
    } else {
      groups = C.categoryIds(App.mode).map(function (cid) {
        var cat = C.CATEGORIES[cid];
        return { label: cat.icon + ' ' + cat.label, list: base.filter(function (e) { return e.cat === cid; }) };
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
          '<div class="rmain"><b>' + esc(e.name) + (e.boss ? ' <span class="bossmark">🔥BOSS</span>' : '') + '</b>' +
          '<small>' + builtinLine(e) + '</small></div>' +
          '<button class="toggle' + (on ? ' on' : '') + '" data-toggle="' + e.id + '">' + (on ? '사용 중' : '꺼짐') + '</button>' +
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

  function openManager() {
    renderManager();
    el.mgrModal.classList.add('show');
    setTimeout(function () { try { el.fName.focus(); } catch (e) {} }, 60);
  }
  function closeManager() {
    el.mgrModal.classList.remove('show');
    App.armDel = null;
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
    el.cntMinus.addEventListener('click', function () {
      App.count = C.clampCount(App.count - 1);
      saveSettings(); updateHeader();
    });
    el.cntPlus.addEventListener('click', function () {
      App.count = C.clampCount(App.count + 1);
      saveSettings(); updateHeader();
    });
    $$('#modeSwitch .mode-pill').forEach(function (b) {
      b.addEventListener('click', function () { setMode(b.dataset.mode); });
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

    el.mgrBtn.addEventListener('click', openManager);
    el.poolChip.addEventListener('click', openManager);
    el.mgrClose.addEventListener('click', closeManager);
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
      saveDisabled(); renderManager(); updateHeader();
      toast('기본 종목을 모두 켰어요');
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
      App._rz = setTimeout(layout, 90);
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
        return;
      }
      if (typing || el.mgrModal.classList.contains('show')) return;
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
      if (document.hidden && Timer.running && !Timer.paused) togglePause();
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
    updateHeader();
    renderStage();
    layout();

    if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
      navigator.serviceWorker.register('sw.js').catch(function () {});
    }
  }

  init();
})();
