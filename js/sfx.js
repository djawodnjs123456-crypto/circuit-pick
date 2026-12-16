/*!
 * CIRCUIT PICK - 효과음 (Web Audio API 합성)
 * 외부 음원 파일 없이 브라우저에서 바로 소리를 만듭니다.
 * 첫 사용자 동작에서 unlock()을 불러야 소리가 납니다.
 */
(function (root) {
  'use strict';

  var ctx = null;
  var master = null;
  var masterLimiter = null;
  var enabled = true;
  var volume = 1;        /* v37 — 스피커 팝업의 🔔 효과음 볼륨 (0~1, 마스터 게인에 곱해집니다) */
  var noiseBuf = null;
  var primed = false;    /* v40 — 첫 제스처에서 무음 버퍼 1개 재생(iOS 사파리 잠금 해제) */

  /* ---------- 출력단 (v36: 도장 스피커·빔프로젝터에서도 또렷하게) ----------
   * 효과음마다 게인을 하나하나 올리면 큰 소리에서 찌그러지므로,
   * ① 전체 마스터 게인을 올리고(0.85 → 1.45, +4.6dB)
   * ② master → 리미터(DynamicsCompressor) → 스피커 순서로 보내 0dB 위로는 눌러 줍니다.
   * 리미터 덕분에 게인을 올려도 찢어지지 않고, 작은 클릭 소리도 같이 커집니다.
   */
  var MASTER_GAIN = 1.45;
  var LIMIT_THRESHOLD = -1.5;
  var LIMIT_RATIO = 14;

  function AC() {
    var Ctor = root.AudioContext || root.webkitAudioContext;
    return Ctor ? new Ctor() : null;
  }

  function unlock() {
    if (!enabled) return null;
    if (!ctx) {
      ctx = AC();
      if (!ctx) return null;
      master = ctx.createGain();
      master.gain.value = MASTER_GAIN * volume;
      var lim = ctx.createDynamicsCompressor();
      lim.threshold.value = LIMIT_THRESHOLD;
      lim.knee.value = 4;
      lim.ratio.value = LIMIT_RATIO;
      lim.attack.value = 0.003;
      lim.release.value = 0.15;
      master.connect(lim);
      lim.connect(ctx.destination);
      masterLimiter = lim;
    }
    /* v40 — PC(TV)가 한 번도 화면을 누르지 않았어도 첫 사용자 제스처 안에서 이 함수가 불리면
       바로 깨어나도록: suspended·interrupted 모두 resume 하고(Ctrl+C 대비) promise 거부는 조용히 넘깁니다.
       iOS 사파리는 제스처 안에서 무음 버퍼를 한 번 재생해 둬야 다음 재생이 막히지 않습니다. */
    if (ctx.state !== 'running' && ctx.resume) {
      try {
        var pr = ctx.resume();
        if (pr && pr.catch) pr.catch(function () {});
      } catch (e) {}
    }
    if (!primed) {
      primed = true;
      try {
        var sb = ctx.createBuffer(1, 1, ctx.sampleRate || 44100);
        var ss = ctx.createBufferSource();
        ss.buffer = sb;
        ss.connect(ctx.destination);
        ss.start(0);
      } catch (e) {}
    }
    return ctx;
  }

  /* 검증용: 오디오 잠금 상태 (수신 기기에서 실제로 소리가 날 수 있는 상태인지) */
  function audioState() {
    return {
      created: !!ctx,
      state: ctx ? ctx.state : 'none',
      enabled: enabled,
      volume: volume,
      primed: primed
    };
  }

  function ready() {
    if (!enabled) return null;
    if (!ctx) unlock();
    return ctx;
  }

  function getNoise() {
    if (noiseBuf || !ctx) return noiseBuf;
    var len = Math.floor(ctx.sampleRate * 1.2);
    noiseBuf = ctx.createBuffer(1, len, ctx.sampleRate);
    var d = noiseBuf.getChannelData(0);
    for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    return noiseBuf;
  }

  function now() { return ctx ? ctx.currentTime : 0; }

  function tone(freq, dur, gainVal, type, when, slideTo) {
    if (!ready()) return;
    var t0 = now() + (when || 0);
    var o = ctx.createOscillator();
    var g = ctx.createGain();
    o.type = type || 'sine';
    o.frequency.setValueAtTime(freq, t0);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(Math.max(20, slideTo), t0 + dur);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, gainVal == null ? 0.2 : gainVal), t0 + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    o.connect(g); g.connect(master);
    o.start(t0); o.stop(t0 + dur + 0.03);
  }

  function noise(dur, gainVal, filterFreq, when, q, type) {
    if (!ready()) return;
    var t0 = now() + (when || 0);
    var src = ctx.createBufferSource();
    src.buffer = getNoise();
    var bp = ctx.createBiquadFilter();
    bp.type = type || 'bandpass';
    bp.frequency.setValueAtTime(filterFreq || 2000, t0);
    bp.Q.value = q == null ? 1.2 : q;
    var g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, gainVal == null ? 0.12 : gainVal), t0 + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    src.connect(bp); bp.connect(g); g.connect(master);
    src.start(t0); src.stop(t0 + dur + 0.02);
  }

  /* ---------- 카드 섞기 "촤라락~" ---------- */
  function riffle() {
    if (!ready()) return;
    var total = 0.72;
    var n = 18;
    for (var i = 0; i < n; i++) {
      var when = (i / n) * total + (Math.random() * 0.02);
      noise(0.035, 0.06 + Math.random() * 0.05, 1600 + Math.random() * 2600, when, 1.6);
    }
    noise(0.5, 0.05, 900, 0.02, 0.9, 'highpass');
    tone(180, 0.35, 0.05, 'triangle', 0.05, 320);
  }

  /* ---------- 카드 한 장 내려놓기 ---------- */
  function dealTick(i) {
    if (!ready()) return;
    var when = (i || 0) * 0.075;
    noise(0.03, 0.07, 2600 + (i || 0) * 140, when, 2.2);
    tone(420 + (i || 0) * 24, 0.06, 0.05, 'triangle', when);
  }

  /* ---------- 카드 뒤집기 "짠!" ---------- */
  function flip(boss) {
    if (!ready()) return;
    noise(0.18, 0.09, 1500, 0, 1.1, 'highpass');
    tone(520, 0.12, 0.08, 'triangle', 0.02, 860);
    if (!boss) {
      tone(880, 0.16, 0.09, 'sine', 0.06);
      tone(1320, 0.2, 0.06, 'sine', 0.1);
      return;
    }
    /* BOSS: 낮은 쿵 + 금속 반짝임 + 상승 팡파르 */
    tone(120, 0.55, 0.32, 'sine', 0, 46);
    noise(0.4, 0.16, 420, 0.02, 0.7, 'lowpass');
    tone(220, 0.5, 0.1, 'sawtooth', 0.04, 110);
    [0.18, 0.26, 0.34, 0.44].forEach(function (t, k) {
      tone(660 * Math.pow(1.19, k), 0.22, 0.07, 'triangle', t + 0.1);
    });
    tone(1568, 0.6, 0.05, 'sine', 0.4);
    noise(0.5, 0.07, 5200, 0.28, 0.8, 'highpass');
  }

  /* ---------- 카드가 가운데 덱에서 날아오는 휙-딱 ---------- */
  function dealCard(i) {
    if (!ready()) return;
    noise(0.1, 0.065, 2100 + (i || 0) * 190, 0, 1.15, 'bandpass');
    tone(620 + (i || 0) * 45, 0.06, 0.075, 'triangle', 0.055);
  }

  /* ---------- UI ---------- */
  function tap() {
    if (!ready()) return;
    tone(700, 0.05, 0.09, 'triangle');      /* v36: 0.05 → 0.09 (버튼 누를 때 소리) */
  }

  function beep(freq, dur, vol, when, type) {
    tone(freq || 880, dur || 0.1, vol == null ? 0.17 : vol, type || 'sine', when || 0);
  }

  function timerStart(isRest) {
    if (!ready()) return;
    if (isRest) {
      tone(520, 0.12, 0.1, 'sine');
      tone(392, 0.18, 0.09, 'sine', 0.12);
    } else {
      tone(660, 0.1, 0.12, 'triangle');
      tone(990, 0.16, 0.1, 'triangle', 0.1);
    }
  }

  function countdown() {
    if (!ready()) return;
    tone(1100, 0.09, 0.14, 'square');
  }

  function stationEnd() {
    if (!ready()) return;
    tone(880, 0.14, 0.16, 'triangle');
    tone(1320, 0.22, 0.12, 'triangle', 0.12);
  }

  function restEnd() {
    if (!ready()) return;
    tone(660, 0.1, 0.13, 'sine');
    tone(880, 0.14, 0.13, 'sine', 0.1);
    tone(1100, 0.2, 0.11, 'sine', 0.2);
  }

  function fanfare() {
    if (!ready()) return;
    [523, 659, 784, 1047].forEach(function (f, i) {
      tone(f, 0.28, 0.11, 'triangle', i * 0.09);
    });
  }

  /* 카드 한 장 다시 뽑기: 짧은 딸깍 + 톡 */
  function reroll() {
    if (!ready()) return;
    for (var i = 0; i < 5; i++) noise(0.03, 0.055, 2100 + i * 260, i * 0.035, 1.8);
    tone(520, 0.1, 0.07, 'triangle', 0.05, 900);
    tone(1040, 0.12, 0.06, 'sine', 0.16);
  }

  /* ---------- 타바타 ---------- */
  function tabataReady() {
    if (!ready()) return;
    tone(523, 0.14, 0.12, 'triangle');
    tone(659, 0.2, 0.1, 'triangle', 0.11);
  }

  /* 짧은 카운트 비프 */
  function tabataTick() {
    if (!ready()) return;
    tone(1180, 0.07, 0.1, 'square');
  }

  /* 운동 시작 휘슬: 올라가는 두 음 + 숨소리 */
  function tabataWork() {
    if (!ready()) return;
    tone(880, 0.1, 0.2, 'square');
    tone(1320, 0.16, 0.15, 'square', 0.09);
    noise(0.16, 0.06, 3200, 0, 2.2, 'highpass');
  }

  /* 운동 끝 휘슬: 내려가는 두 음 */
  function tabataStop() {
    if (!ready()) return;
    tone(1320, 0.12, 0.2, 'square');
    tone(880, 0.18, 0.17, 'square', 0.1);
    noise(0.28, 0.07, 2400, 0.02, 1.6, 'bandpass');
  }

  /* 휴식 알림 */
  function tabataRest() {
    if (!ready()) return;
    tone(420, 0.16, 0.11, 'sine');
    tone(330, 0.22, 0.1, 'sine', 0.14);
  }

  /* 마지막 라운드 종료 */
  function tabataFinish() {
    if (!ready()) return;
    [523, 659, 784, 1047, 1319].forEach(function (f, i) {
      tone(f, 0.3, 0.12, 'triangle', i * 0.1);
    });
    noise(0.5, 0.06, 5200, 0.1, 0.8, 'highpass');
  }

  /* ---------- 🎲 주사위 ----------
   * 던지는 휙 → 바닥에 튕기는 소리(3번) → 구르는 잔소리가 한 번에,
   * CSS 애니메이션(1150ms)의 튕김 지점과 같은 박자로 울립니다.
   */
  function diceRoll(ms) {
    if (!ready()) return;
    var span = Math.max(0.4, (Number(ms) || 1150) / 1000);
    /* 손에서 떠나는 휙 — 도장에서도 첫 소리가 들리도록 크게(v16: 0.075 → 0.28) */
    noise(0.18, 0.28, 1500, 0, 0.9, 'bandpass');
    tone(240, 0.17, 0.24, 'sine', 0, 560);
    /* 굴러가는 잔소리 — 0.03~0.062 → 0.115~0.147 */
    for (var i = 0; i < 9; i++) {
      noise(0.03, 0.115 + i * 0.004, 2100 + i * 170, span * (0.16 + i * 0.072), 2.2, 'bandpass');
    }
    /* 바닥에 부딪히는 튕김 (42% · 66% · 84%) — 0.105/0.083/0.061 → 0.34/0.305/0.27 */
    [0.42, 0.66, 0.84].forEach(function (p, k) {
      var g = 0.34 - k * 0.035;
      noise(0.055, g, 780, span * p, 1.1, 'lowpass');
      tone(132 - k * 16, 0.08, g * 1.1, 'triangle', span * p);
    });
  }

  /* 착지 — 낮게 툭 */
  function diceLand() {
    if (!ready()) return;
    noise(0.13, 0.17, 520, 0, 0.9, 'lowpass');   /* v16: 0.13 → 0.17 */
    tone(98, 0.17, 0.18, 'triangle');            /* v16: 0.14 → 0.18 */
    tone(196, 0.1, 0.07, 'sine', 0.02);          /* v16: 0.055 → 0.07 */
  }

  /* 숫자 공개 — 올라가는 세 음 */
  function diceResult() {
    if (!ready()) return;
    tone(880, 0.09, 0.11, 'triangle');           /* v16: 0.085 → 0.11 */
    tone(1175, 0.12, 0.095, 'triangle', 0.08);   /* v16: 0.075 → 0.095 */
    tone(1568, 0.2, 0.075, 'sine', 0.16);        /* v16: 0.055 → 0.075 */
  }

  /* ---------- 🎟️ 추억의 뽑기 ----------
   * 딱지를 뜯는 소리 + 등수별 당첨음(1등 빵파레 → 나머지 뿅).
   * 여러 음이 겹쳐도 찢어지지 않게 음마다 게인을 낮게 잡았습니다.
   */
  function drawTear() {
    if (!ready()) return;
    /* 뜯- 찌익: 짧은 종이 소리 네 번 + 살짝 내려가는 톡 */
    for (var i = 0; i < 4; i++) {
      noise(0.045, 0.055 - i * 0.007, 2600 + i * 520, i * 0.026, 1.5, 'highpass');
    }
    tone(320, 0.07, 0.05, 'triangle', 0.02, 180);
  }

  /* 등수별 당첨음: 0=1등 1=2등 2=3등 3=나머지 4=꽝 */
  function drawPrize(rank) {
    if (!ready()) return;
    var r = Math.max(0, Math.min(4, Math.round(Number(rank) || 0)));

    /* 꽝 — 유쾌하게 꺾이는 띠-용~ (내려가는 두음 + 툭) */
    if (r === 4) {
      tone(620, 0.34, 0.11, 'sawtooth', 0, 300);
      tone(300, 0.26, 0.09, 'triangle', 0.28, 196);
      tone(196, 0.42, 0.07, 'sine', 0.5, 130);
      noise(0.1, 0.05, 700, 0.78, 1.1, 'lowpass');
      return;
    }

    /* 1등 — 빵파레: 낮은 팀파니 → 올라가는 금관 아르페지오 → 3화음 + 심벌 */
    if (r === 0) {
      noise(0.3, 0.13, 380, 0, 0.8, 'lowpass');
      tone(110, 0.42, 0.2, 'sine', 0, 55);
      tone(220, 0.18, 0.08, 'triangle', 0, 130);
      var mel = [523, 659, 784, 1047, 1319];
      mel.forEach(function (f, i) {
        tone(f, 0.26, 0.11, 'square', i * 0.1);
        tone(f / 2, 0.26, 0.07, 'triangle', i * 0.1);
      });
      [523, 659, 784].forEach(function (f) {
        tone(f, 0.85, 0.055, 'sawtooth', 0.5);
        tone(f * 2, 0.8, 0.035, 'triangle', 0.5);
      });
      noise(0.95, 0.08, 6400, 0.46, 0.7, 'highpass');
      [1568, 2093, 2637].forEach(function (f, i) { tone(f, 0.5, 0.035, 'sine', 0.58 + i * 0.07); });
      return;
    }

    /* 2등 — 경쾌한 상승 벨 아르페지오 + 은은한 반짝임 */
    if (r === 1) {
      tone(180, 0.22, 0.09, 'sine', 0, 120);
      [659, 880, 1047, 1319].forEach(function (f, i) {
        tone(f, 0.34, 0.1, 'triangle', i * 0.085);
      });
      tone(1760, 0.4, 0.045, 'sine', 0.28);
      noise(0.4, 0.045, 6600, 0.16, 0.8, 'highpass');
      return;
    }

    /* 3등 — 짧은 성공 딩동 */
    if (r === 2) {
      tone(784, 0.14, 0.12, 'triangle');
      tone(1047, 0.24, 0.1, 'triangle', 0.11);
      tone(1568, 0.16, 0.04, 'sine', 0.14);
      return;
    }

    /* 나머지 — 가볍고 경쾌한 뿅 */
    tone(660, 0.09, 0.09, 'triangle', 0, 990);
    tone(1320, 0.12, 0.055, 'sine', 0.05);
  }

  /* ---------- ⚡ 초능력 피구 (v23) ----------
   * 카드를 내려놓는 소리 · 앞면을 여는 휘익 · [사용]의 화르륵 소각음.
   * 도장에서는 TV 스피커로도 들리게 게인을 넉넉히 잡았습니다.
   */
  function dodgeDeal() {
    if (!ready()) return;
    /* 사락- 카드가 한 장씩 놓이는 소리 */
    for (var i = 0; i < 5; i++) {
      noise(0.035, 0.07 - i * 0.006, 2200 + i * 680, i * 0.06, 1.5, 'highpass');
    }
    tone(280, 0.12, 0.07, 'triangle', 0.02, 540);
    tone(560, 0.14, 0.045, 'sine', 0.1);
  }

  /* 카드 앞면을 열 때: 휘익 + 톡 */
  function dodgeFlip() {
    if (!ready()) return;
    noise(0.16, 0.09, 2000, 0, 1.1, 'highpass');
    tone(520, 0.1, 0.07, 'triangle', 0.01, 900);
    tone(1046, 0.14, 0.035, 'sine', 0.07);
  }

  /* 시간제 카드 발동 — 반짝 올라가는 마법 소리 */
  function dodgeStart() {
    if (!ready()) return;
    [523, 659, 784, 1047, 1319].forEach(function (f, i) {
      tone(f, 0.24, 0.10, 'triangle', i * 0.055);
      tone(f * 2, 0.2, 0.03, 'sine', i * 0.055);
    });
    noise(0.34, 0.05, 3800, 0.02, 1.2, 'highpass');
  }

  /* 시간 종료 — 또렷한 땡땡땡 알림 + 사그라드는 소리 */
  function dodgeEnd() {
    if (!ready()) return;
    [0, 0.26, 0.52].forEach(function (t, k) {
      tone(1046, 0.22, 0.17 - k * 0.02, 'sine', t);
      tone(1568, 0.18, 0.07, 'sine', t + 0.005);
      tone(523, 0.2, 0.06, 'triangle', t);
    });
    /* 알림 뒤: 카드가 타는 소리 */
    noise(0.5, 0.12, 900, 0.78, 0.9, 'lowpass');
    tone(180, 0.34, 0.10, 'sine', 0.8, 62);
  }

  /* [🔥 사용] — 화르륵 타오르며 재가 되는 소리 */
  function dodgeBurn() {
    if (!ready()) return;
    /* 낮은 불길이 올라오는 소리 + 타닥타닥 튀는 소리 + 묵직한 퍽 */
    noise(0.62, 0.17, 900, 0, 0.9, 'lowpass');
    noise(0.55, 0.10, 2800, 0.05, 1.2, 'highpass');
    for (var i = 0; i < 13; i++) {
      noise(0.028, 0.05 - i * 0.0022, 1400 + Math.random() * 2800,
        0.06 + i * 0.052 + Math.random() * 0.03, 1.7, 'highpass');
    }
    tone(170, 0.42, 0.15, 'sine', 0, 58);
    tone(430, 0.3, 0.05, 'sawtooth', 0.04, 170);
    /* 다 탄 뒤 사그라드는 바스락 */
    noise(0.5, 0.05, 700, 0.62, 1.1, 'lowpass');
  }

  /* ---------- ⏱ 피구 경기 타이머 (v30) ---------- */
  /* ▶ 시작 — 휘슬 같은 두 마디 */
  function matchStart() {
    if (!ready()) return;
    tone(880, 0.12, 0.12, 'square', 0);
    tone(1320, 0.18, 0.10, 'triangle', 0.13);
    noise(0.2, 0.05, 2600, 0, 1.4, 'highpass');
  }

  /* ⏸ 일시정지 — 내려앉는 두 음 */
  function matchPause() {
    if (!ready()) return;
    tone(660, 0.12, 0.11, 'triangle', 0);
    tone(440, 0.2, 0.09, 'triangle', 0.12);
  }

  /* 경기 종료 — 묵직한 버저 세 번 */
  function matchEnd() {
    if (!ready()) return;
    [0, 0.34, 0.68].forEach(function (t) {
      tone(220, 0.3, 0.20, 'square', t);
      tone(330, 0.26, 0.10, 'sawtooth', t + 0.01);
      tone(110, 0.34, 0.10, 'sine', t);
    });
    noise(0.5, 0.05, 700, 1.0, 1.0, 'lowpass');
  }

  /* ---------- 미리 받아 둔 코치 목소리 (audio/*.wav → AudioBuffer) ----------
   * wav는 인코더 지연이 없어 디코딩한 오디오가 0.000초에서 바로 시작합니다.
   * 브라우저 TTS는 말이 시작되기까지 0.2~0.4초가 걸려, 띵 소리·화면 숫자보다
   * 늦게 들렸습니다. 그래서 목소리를 미리 mp3로 받아 두고, 띵 소리와 같은 순간에
   * AudioBufferSourceNode로 재생합니다(같은 AudioContext의 시계라 밀리지 않음).
   */
  var clips = {};        /* 이름 → AudioBuffer */
  var clipJobs = {};     /* 이름 → Promise (한 번만 받습니다) */
  var CLIP_DIR = 'audio/';

  function clipUrl(name) {
    return CLIP_DIR + String(name).replace(/[^A-Za-z0-9_-]/g, '') + '.wav';
  }

  function loadClips(names) {
    var c = ready();
    if (!c || !root.fetch) return Promise.resolve(null);
    var jobs = [];
    (names || []).forEach(function (n) {
      if (!n) return;
      n = String(n);
      if (!clipJobs[n]) {
        clipJobs[n] = root.fetch(clipUrl(n), { credentials: 'same-origin' })
          .then(function (r) { if (!r || !r.ok) throw new Error('clip ' + n); return r.arrayBuffer(); })
          .then(function (buf) {
            return new Promise(function (res, rej) {
              try { c.decodeAudioData(buf, res, rej); } catch (e) { rej(e); }
            });
          })
          .then(function (audio) { clips[n] = audio; return audio; })
          .catch(function () { clipJobs[n] = null; return null; });
      }
      if (clipJobs[n]) jobs.push(clipJobs[n]);
    });
    return Promise.all(jobs);
  }

  function hasClip(name) { return !!(name && clips[name]); }

  /* ---------- 코치 목소리 전용 경로 (게인 부스트 → 리미터 → master) ----------
   * 목소리는 배경음악·효과음 위에서도 또렷하게 들려야 해서, 효과음(0.85)보다
   * 훨씬 큰 게인(VOICE_GAIN)으로 올려 보냅니다. 그냥 올리면 큰 대사에서 찢어지므로
   * 반드시 DynamicsCompressor(리미터)를 거쳐 master로 보냅니다.
   * 음악 더킹(0.12)과 겹쳐도 숫자·멘트가 묻히지 않습니다.
   */
  var VOICE_GAIN = 2.2;      /* 목소리 +6.8dB */
  var voiceBus = null;

  function voiceChain() {
    var c = ready();
    if (!c) return null;
    if (voiceBus) return voiceBus;
    var boost = c.createGain();
    boost.gain.value = VOICE_GAIN;
    var limiter = c.createDynamicsCompressor();
    limiter.threshold.value = -8;    /* -8dBFS 위는 눌러 찢어짐 방지 */
    limiter.knee.value = 6;
    limiter.ratio.value = 12;
    limiter.attack.value = 0.003;
    limiter.release.value = 0.12;
    boost.connect(limiter);
    limiter.connect(master);
    voiceBus = { input: boost, limiter: limiter };
    return voiceBus;
  }

  /* 검증용: 목소리 경로가 실제로 몇 배로 올리고 리미터를 거치는지 */
  function voiceInfo() {
    var v = voiceChain();
    if (!v) return { gain: VOICE_GAIN, limiter: false, threshold: -8, ratio: 12 };
    return {
      gain: v.input.gain.value,
      limiter: true,
      threshold: v.limiter.threshold.value,
      ratio: v.limiter.ratio.value
    };
  }

  /* 지금 바로 재생. 재생했으면 {duration, stop, onended}, 아니면 null */
  function playClip(name) {
    if (!enabled || !name) return null;
    var c = ready();
    var buf = clips[name];
    if (!c || !buf) return null;
    var src = c.createBufferSource();
    var g = c.createGain();
    var chain = voiceChain();
    src.buffer = buf;
    src.connect(g);
    g.connect(chain ? chain.input : master);
    try { src.start(); } catch (e) { return null; }
    return {
      duration: buf.duration,
      stop: function () { try { src.stop(); } catch (e) {} },
      onended: function (fn) { src.onended = fn; }
    };
  }

  function setEnabled(v) {
    enabled = !!v;
    if (master) {
      try { master.gain.value = enabled ? MASTER_GAIN * volume : 0; } catch (e) {}
    }
  }

  /* v37 — 🔊 스피커 팝업의 🔔 효과음 볼륨 슬라이더 (0~1)
   * 마스터 게인(1.45)에 곱하기만 하고 리미터는 그대로 두어, 볼륨을 올려도 찢어지지 않습니다. */
  function setVolume(v) {
    var n = Number(v);
    if (!isFinite(n)) n = 1;
    volume = Math.min(1, Math.max(0, n));
    if (master) {
      try { master.gain.value = enabled ? MASTER_GAIN * volume : 0; } catch (e) {}
    }
  }

  function getVolume() { return volume; }

  /* 검증용: 마스터 게인과 리미터 설정(찢어짐 방지) */
  function masterInfo() {
    return {
      gain: MASTER_GAIN,
      volume: volume,
      effectiveGain: MASTER_GAIN * volume,
      liveGain: master ? master.gain.value : null,
      limiter: !!masterLimiter,
      threshold: masterLimiter ? masterLimiter.threshold.value : null,
      ratio: masterLimiter ? masterLimiter.ratio.value : null
    };
  }

  function isEnabled() { return enabled; }

  /* ---------- 📝 단어 게임 (v31 · v36 볼륨 상향) ----------
   * 도장에서 빔프로젝터·TV 스피커로 틀어도 들리게 게인을 약 1.5배(+3.5dB)씩 올렸습니다.
   * 겹치는 소리(자명종·정답 팡파르)도 마스터 리미터 안에서 찢어지지 않는 선입니다.
   */
  function wordFlip() {
    if (!ready()) return;
    tone(560, 0.09, 0.16, 'triangle');   /* v36: 0.10 → 0.16 */
    tone(840, 0.13, 0.15, 'triangle', 0.06);
  }
  function wordHint() {
    if (!ready()) return;
    tone(880, 0.08, 0.14, 'sine');       /* v36: 0.085 → 0.14 */
    tone(1175, 0.14, 0.12, 'sine', 0.08);
  }
  function wordReveal() {
    if (!ready()) return;
    [523, 659, 784, 1047].forEach(function (f, i) { tone(f, 0.2, 0.16, 'triangle', i * 0.07); });
  }
  function wordCorrect() {
    if (!ready()) return;
    tone(784, 0.11, 0.20, 'triangle');   /* v36: 0.14 → 0.20 */
    tone(1047, 0.16, 0.19, 'triangle', 0.1);
    tone(1319, 0.22, 0.16, 'triangle', 0.2);
  }
  function wordUrgent() {
    if (!ready()) return;
    tone(1320, 0.07, 0.22, 'square');    /* v36: 0.15 → 0.22 */
  }
  /* 자명종: 짤랑짤랑 종소리를 여러 번 울립니다 */
  function wordAlarm() {
    if (!ready()) return;
    for (var k = 0; k < 7; k++) {
      var t = k * 0.22;
      tone(1046, 0.11, 0.26, 'square', t);   /* v36: 0.20 → 0.26 */
      tone(1318, 0.11, 0.20, 'square', t + 0.09);
    }
  }
  function wordEnd() {
    if (!ready()) return;
    [523, 659, 784, 1047, 1319].forEach(function (f, i) { tone(f, 0.3, 0.18, 'triangle', i * 0.1); });
  }

  root.Sfx = {
    unlock: unlock,
    isEnabled: isEnabled,
    setEnabled: setEnabled,
    riffle: riffle,
    dealTick: dealTick,
    dealCard: dealCard,
    flip: flip,
    tap: tap,
    beep: beep,
    timerStart: timerStart,
    countdown: countdown,
    stationEnd: stationEnd,
    restEnd: restEnd,
    fanfare: fanfare,
    reroll: reroll,
    tabataReady: tabataReady,
    tabataTick: tabataTick,
    tabataWork: tabataWork,
    tabataStop: tabataStop,
    tabataRest: tabataRest,
    tabataFinish: tabataFinish,
    diceRoll: diceRoll,
    diceLand: diceLand,
    diceResult: diceResult,
    drawTear: drawTear,
    drawPrize: drawPrize,
    dodgeDeal: dodgeDeal,
    dodgeFlip: dodgeFlip,
    dodgeBurn: dodgeBurn,
    dodgeStart: dodgeStart,
    dodgeEnd: dodgeEnd,
    matchStart: matchStart,
    matchPause: matchPause,
    matchEnd: matchEnd,
    wordFlip: wordFlip,
    wordHint: wordHint,
    wordReveal: wordReveal,
    wordCorrect: wordCorrect,
    wordUrgent: wordUrgent,
    wordAlarm: wordAlarm,
    wordEnd: wordEnd,
    setVolume: setVolume,
    getVolume: getVolume,
    audioState: audioState,
    masterInfo: masterInfo,
    loadClips: loadClips,
    hasClip: hasClip,
    playClip: playClip,
    voiceInfo: voiceInfo
  };
})(typeof window !== 'undefined' ? window : globalThis);
