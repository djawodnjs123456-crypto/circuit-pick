/*!
 * CIRCUIT PICK - 서킷 트레이닝 랜덤 카드 (순수 로직)
 * 브라우저(window.CircuitCore)와 Node(module.exports)에서 함께 씁니다.
 * DOM도, 저장소도, 시간 측정도 없습니다. 종목 데이터와 뽑기 규칙만 담당합니다.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.CircuitCore = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  /* =========================================================
   * 1. 기본 상수
   * ======================================================= */
  var CARD_MIN = 2;
  var CARD_MAX = 8;
  var DEFAULT_COUNT = 4;
  var DEFAULT_DIFFICULTY = 'intermediate';

  var CATEGORY_IDS = ['cardio', 'lower', 'upper', 'core', 'taekwondo'];
  var ROPE_CATEGORY_IDS = ['rope'];
  var CATEGORY_IDS_BY_MODE = { circuit: CATEGORY_IDS, rope: ROPE_CATEGORY_IDS, tabata: [] };
  var CATEGORY_ORDER = CATEGORY_IDS.concat(ROPE_CATEGORY_IDS);
  var CATEGORIES = {
    cardio: { id: 'cardio', label: '유산소', icon: '🏃', color: '#35e08a' },
    lower: { id: 'lower', label: '하체', icon: '🦵', color: '#69b4ff' },
    upper: { id: 'upper', label: '상체', icon: '💪', color: '#ff8fb1' },
    core: { id: 'core', label: '코어', icon: '🧘', color: '#b58cff' },
    taekwondo: { id: 'taekwondo', label: '태권도', icon: '🥋', color: '#ffd83d' },
    /* 줄넘기 모드 */
    rope: { id: 'rope', label: '줄넘기', icon: '🪢', color: '#2dd4bf' }
  };

  var MODES = [
    { id: 'circuit', label: '서킷 트레이닝', emoji: '🏋️', sub: '서킷 트레이닝 랜덤 카드' },
    { id: 'rope', label: '줄넘기', emoji: '🪢', sub: '줄넘기 스킬 랜덤 카드' },
    { id: 'tabata', label: '타바타', emoji: '⏱️', sub: '타바타 타이머 · 음악 + 영어 코치' }
  ];
  var MODE_IDS = ['circuit', 'rope', 'tabata'];
  var DEFAULT_MODE = 'circuit';

  var DIFFICULTIES = [
    { id: 'beginner', key: 'b', label: '초급', emoji: '🐣', sub: '유치·저학년' },
    { id: 'intermediate', key: 'i', label: '중급', emoji: '⚡', sub: '초등·고학년' },
    { id: 'advanced', key: 'a', label: '고급', ropeLabel: '상급', emoji: '🔥', sub: '시범단·중고등' }
  ];

  var DEFAULT_TIPS = {
    cardio: '발끝으로 가볍게, 호흡은 리듬 있게',
    lower: '무릎은 발끝 방향으로, 천천히 정확하게',
    upper: '어깨 힘 빼고, 몸통은 일직선으로',
    core: '허리가 꺾이지 않게, 배에 힘을 주세요',
    taekwondo: '차고 나서 제자리로, 중심을 잃지 않게',
    rope: '자세 유지, 리듬에 맞춰 가볍게'
  };

  var PRESET_EMOJI = ['🥋', '🦵', '🔥', '⚡', '🏃', '💪', '🤸', '🥊'];

  var TIMER_PRESETS = [30, 40, 50];
  var REST_SECONDS = 10;

  /* =========================================================
   * 2. 기본 종목 덱 (5분류 · 35종목)
   *    · 모두 도구 없이 제자리에서 하는 동작만 담았습니다.
   *    · 이름은 아이도 코치도 바로 알아듣는 우리말 동작 설명입니다.
   *    t = 그 동작의 난이도 하나만 { b:초급, i:중급, a:고급 }
   *    동작 자체의 어려움으로 나눕니다 — 한 동작은 한 난이도에만 나옵니다.
   * ======================================================= */
  var DECK = [
    /* ---------- 유산소 ---------- */
    { id: 'jog', name: '제자리 달리기', emoji: '🏃', cat: 'cardio', tip: '팔을 가슴 높이로, 발끝으로 가볍게',
      t: { b: { n: 30, u: '초' } } },
    { id: 'jumpingjack', name: '팔벌려높이뛰기', emoji: '⭐', cat: 'cardio', tip: '팔은 머리 위로, 다리는 옆으로 활짝',
      t: { b: { n: 20, u: '회' } } },
    { id: 'steptouch', name: '제자리 스텝 터치', emoji: '👟', cat: 'cardio', tip: '한 발씩 옆으로 디디고 다시 모으기',
      t: { b: { n: 30, u: '회' } } },
    { id: 'sideskip', name: '사이드 스텝 (좌우 이동)', emoji: '↔️', cat: 'cardio', tip: '옆으로 두 걸음, 다시 두 걸음',
      t: { b: { n: 30, u: '회' } } },
    { id: 'climber', name: '엎드려 무릎 당기기', emoji: '🧗', cat: 'cardio', tip: '엎드린 자세로 무릎을 번갈아 가슴으로',
      t: { i: { n: 24, u: '회' } } },
    { id: 'sprinter', name: '달리기 자세 무릎 당기기', emoji: '🏇', cat: 'cardio', tip: '한 발 앞으로 내딛고 무릎을 빠르게',
      t: { i: { n: 16, u: '회' } } },
    { id: 'burpee', name: '버피테스트', emoji: '💥', cat: 'cardio', boss: true, tip: '엎드렸다 일어나 점프까지 한 번에',
      t: { a: { n: 12, u: '회' } } },

    /* ---------- 하체 ---------- */
    { id: 'squat', name: '스쿼트 (앉았다 일어나기)', emoji: '🪑', cat: 'lower', tip: '엉덩이를 뒤로, 무릎은 발끝 방향',
      t: { b: { n: 10, u: '회' } } },
    { id: 'lunge', name: '런지 (앞뒤 굽히기)', emoji: '🧎', cat: 'lower', tip: '앞무릎 90도, 상체는 세워서',
      t: { i: { n: 12, u: '회' } } },
    { id: 'calf', name: '까치발 들기', emoji: '🦶', cat: 'lower', tip: '발끝으로 높이 올라가 2초 멈추기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'sumo', name: '와이드 스쿼트', emoji: '🥋', cat: 'lower', tip: '발 넓게 벌리고 앉았다 일어나기',
      t: { i: { n: 15, u: '회' } } },
    { id: 'bridge', name: '엉덩이 들기 (브릿지)', emoji: '🌉', cat: 'lower', tip: '누워서 엉덩이를 천장까지',
      t: { b: { n: 12, u: '회' } } },
    { id: 'jumpsquat', name: '점프 스쿼트', emoji: '🚀', cat: 'lower', boss: true, tip: '가볍게 뛰어 올라 살짝 착지',
      t: { a: { n: 12, u: '회' } } },
    { id: 'squatelbow', name: '스쿼트 + 팔꿈치 교차', emoji: '🔀', cat: 'lower', tip: '쪼그려 앉으며 팔꿈치를 무릎 안쪽으로',
      t: { a: { n: 16, u: '회' } } },
    { id: 'dropsquat', name: '드롭 스쿼트', emoji: '🐸', cat: 'lower', boss: true, tip: '발 모았다 벌려 앉으며 바닥 찍고 점프',
      t: { a: { n: 12, u: '회' } } },
    { id: 'reverselunge', name: '뒤로 대각선 런지', emoji: '↩️', cat: 'lower', tip: '한 발을 뒤 대각선으로 디디고 앉기',
      t: { i: { n: 14, u: '회' } } },
    { id: 'floorlunge', name: '좌우 스텝 바닥 터치', emoji: '🤸', cat: 'lower', tip: '옆으로 디디며 손으로 바닥 터치',
      t: { i: { n: 12, u: '회' } } },

    /* ---------- 상체 ---------- */
    { id: 'pushup', name: '팔굽혀펴기', emoji: '💪', cat: 'upper', tip: '손은 어깨 넓이, 몸은 일직선',
      t: { i: { n: 14, u: '회' } } },
    { id: 'shouldertap', name: '플랭크 어깨 터치', emoji: '👋', cat: 'upper', tip: '엎드려 버티며 반대쪽 어깨 터치',
      t: { i: { n: 16, u: '회' } } },
    { id: 'superman', name: '엎드려 팔다리 들기', emoji: '🦸', cat: 'upper', tip: '엎드려 팔·다리를 들어 2초 버티기',
      t: { b: { n: 10, u: '회' } } },
    { id: 'inchworm', name: '손 짚고 앞으로 걷기', emoji: '🐛', cat: 'upper', boss: true, tip: '손 짚고 다리 쪽으로 걸어가 다시 서기',
      t: { a: { n: 12, u: '회' } } },
    { id: 'clappush', name: '박수 팔굽혀펴기', emoji: '👏', cat: 'upper', boss: true, tip: '힘차게 밀어 올려 앞에서 박수',
      t: { a: { n: 10, u: '회' } } },
    { id: 'hindupush', name: '힌두 푸쉬업', emoji: '🌊', cat: 'upper', boss: true, tip: '엉덩이 높이 들었다 바닥 훑고 올라오기',
      t: { a: { n: 10, u: '회' } } },

    /* ---------- 코어 ---------- */
    { id: 'plank', name: '플랭크', emoji: '🧘', cat: 'core', tip: '머리-엉덩이-발끝을 일직선으로',
      t: { b: { n: 20, u: '초' } } },
    { id: 'crunch', name: '윗몸 말아올리기', emoji: '🌀', cat: 'core', tip: '누워서 상체를 천천히 말아 올리기',
      t: { i: { n: 20, u: '회' } } },
    { id: 'bicycle', name: '자전거 복근 운동', emoji: '🚲', cat: 'core', tip: '누워서 자전거 타듯 다리 굽히기',
      t: { i: { n: 16, u: '회' } } },
    { id: 'russian', name: '앉아서 허리 비틀기', emoji: '🥎', cat: 'core', tip: '앉아서 허리 세우고 좌우로 비틀기',
      t: { i: { n: 20, u: '회' } } },
    { id: 'legraise', name: '누워서 다리 들기', emoji: '🦵', cat: 'core', tip: '누워서 두 다리를 천천히 들기',
      t: { a: { n: 20, u: '회' } } },
    { id: 'sideplank', name: '사이드 플랭크', emoji: '📐', cat: 'core', tip: '옆으로 일직선, 엉덩이 들어 올리기',
      t: { a: { n: 20, u: '초' } } },
    { id: 'deadbug', name: '누워서 팔다리 교차', emoji: '🐞', cat: 'core', tip: '허리에 힘, 팔·다리 반대쪽씩 뻗기',
      t: { i: { n: 16, u: '회' } } },
    { id: 'crossknee', name: '무릎 팔꿈치 교차', emoji: '✖️', cat: 'core', tip: '무릎과 반대편 팔꿈치를 서로 당기기',
      t: { i: { n: 24, u: '회' } } },
    { id: 'plankjack', name: '플랭크 다리 벌려 뛰기', emoji: '🔥', cat: 'core', boss: true, tip: '엎드려 버티며 다리만 벌렸다 모으기',
      t: { a: { n: 15, u: '회' } } },
    { id: 'vup', name: 'V자 윗몸 일으키기', emoji: '✌️', cat: 'core', boss: true, tip: '팔과 다리를 동시에 V자로',
      t: { a: { n: 10, u: '회' } } },

    /* ---------- 태권도 ---------- */
    { id: 'frontkick', name: '앞차기', emoji: '🦵', cat: 'taekwondo', tip: '무릎 들고 차고, 제자리로',
      t: { b: { n: 10, u: '회' } } },
    { id: 'roundkick', name: '돌려차기', emoji: '🌀', cat: 'taekwondo', tip: '축발을 돌리고 발등으로',
      t: { b: { n: 10, u: '회' } } },
  ];

  /* =========================================================
   * 2-2. 줄넘기 스킬 덱 (초급 · 중급 · 고급)
   * ======================================================= */
  var ROPE_DECK = [
    /* ---------- 초급 ---------- */
    { id: 'rope_moa', name: '모아뛰기', emoji: '🪢', cat: 'rope', tip: '발을 모아 가볍게, 발목 힘으로',
      t: { b: { n: 30, u: '회' } } },
    { id: 'rope_fbmove', name: '앞뒤이동뛰기', emoji: '↕️', cat: 'rope', tip: '앞뒤로 작게 이동, 중심 유지',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_lrmove', name: '좌우이동뛰기', emoji: '↔️', cat: 'rope', tip: '좌우로 살짝, 상체는 세우기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_twist', name: '트위스트뛰기', emoji: '🌀', cat: 'rope', tip: '허리를 좌우로, 발은 가볍게',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_fbspread', name: '앞뒤벌려모아뛰기', emoji: '👟', cat: 'rope', tip: '앞뒤로 벌렸다 모아 뛰기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_lrspread', name: '좌우벌려모아뛰기', emoji: '🦵', cat: 'rope', tip: '좌우로 벌렸다 모아 뛰기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_lrcross', name: '좌우벌려교차뛰기', emoji: '✖️', cat: 'rope', tip: '벌린 발을 교차로 바꾸기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_alt', name: '번갈아뛰기', emoji: '🏃', cat: 'rope', tip: '제자리 구보처럼 발을 번갈아',
      t: { b: { n: 30, u: '회' } } },
    { id: 'rope_untie', name: '엇걸어풀어뛰기', emoji: '➰', cat: 'rope', tip: '팔을 교차했다가 바로 풀기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_alttwo', name: '번갈아두박자뛰기', emoji: '🎵', cat: 'rope', tip: '번갈아 뛰며 두 박자 리듬',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_fswing', name: '앞흔들어뛰기', emoji: '↕️', cat: 'rope', tip: '앞으로 크게 흔들며 뛰기',
      t: { b: { n: 30, u: '초' } } },
    { id: 'rope_backmoa', name: '뒤들어모아뛰기', emoji: '🔄', cat: 'rope', tip: '뒤로 돌려 모아 뛰기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_sswing', name: '옆흔들어뛰기', emoji: '↔️', cat: 'rope', tip: '옆으로 흔들어 리듬 만들기',
      t: { b: { n: 30, u: '초' } } },
    { id: 'rope_rps', name: '가위바위보뛰기', emoji: '✊', cat: 'rope', tip: '가위·바위·보를 크게',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_slow', name: '느린스윙', emoji: '🐢', cat: 'rope', tip: '천천히 크게, 손목은 편하게',
      t: { b: { n: 30, u: '초' } } },
    { id: 'rope_fast', name: '빠른스윙', emoji: '⚡', cat: 'rope', tip: '작고 빠르게, 리듬 유지',
      t: { b: { n: 20, u: '초' } } },
    { id: 'rope_reverse', name: '되돌리기', emoji: '↩️', cat: 'rope', tip: '돌린 방향을 정확히 되돌리기',
      t: { b: { n: 20, u: '회' } } },
    { id: 'rope_reversejump', name: '되돌려뛰기', emoji: '🔁', cat: 'rope', tip: '되돌리며 그대로 뛰기',
      t: { b: { n: 20, u: '회' } } },

    /* ---------- 중급 ---------- */
    { id: 'rope_2jung', name: '2중뛰기', emoji: '⚡', cat: 'rope', boss: true, tip: '높이 뜨고 두 번 넘기기',
      t: { i: { n: 10, u: '회' } } },
    { id: 'rope_dswing', name: '더블스윙', emoji: '🌀', cat: 'rope', tip: '스윙을 두 번, 손목으로',
      t: { i: { n: 15, u: '회' } } },
    { id: 'rope_co', name: 'CO', emoji: '⭕', cat: 'rope', tip: '팔 교차 정확히, 리듬 유지',
      t: { i: { n: 15, u: '회' } } },
    { id: 'rope_cc', name: 'CC', emoji: '✖️', cat: 'rope', tip: '교차 자세 유지, 발은 가볍게',
      t: { i: { n: 15, u: '회' } } },
    { id: 'rope_so', name: 'SO', emoji: '↔️', cat: 'rope', tip: '옆 교차 타이밍에 집중',
      t: { i: { n: 15, u: '회' } } },
    { id: 'rope_sc', name: 'SC', emoji: '🔀', cat: 'rope', tip: '교차와 스텝을 자연스럽게',
      t: { i: { n: 15, u: '회' } } },
    { id: 'rope_dc', name: 'DC', emoji: '💥', cat: 'rope', boss: true, tip: '더블 교차, 손목 빠르게',
      t: { i: { n: 10, u: '회' } } },
    { id: 'rope_15so', name: '1.5중 SO', emoji: '↔️', cat: 'rope', tip: '1.5박 리듬으로 옆 교차',
      t: { i: { n: 10, u: '회' } } },
    { id: 'rope_15sc', name: '1.5중 SC', emoji: '🔀', cat: 'rope', tip: '1.5박 리듬으로 교차 스텝',
      t: { i: { n: 10, u: '회' } } },

    /* ---------- 상급 ---------- */
    { id: 'rope_toad', name: '토드', emoji: '🐸', cat: 'rope', tip: '토드 자세로 정확히, 착지 가볍게',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_3jung', name: '3중뛰기', emoji: '💥', cat: 'rope', boss: true, tip: '아주 높이 뜨고 세 번, 도전!',
      t: { a: { n: 3, u: '회' } } },
    { id: 'rope_toadswing', name: '토드스윙', emoji: '🐸', cat: 'rope', tip: '토드 자세에서 스윙까지',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_eb', name: 'EB', emoji: '✖️', cat: 'rope', tip: '자세 정확히, 리듬 놓치지 않기',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_as', name: 'AS', emoji: '↔️', cat: 'rope', tip: '발 동작 정확히, 중심 유지',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_cl', name: 'CL', emoji: '➰', cat: 'rope', tip: '교차 타이밍에 집중',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_toaddouble', name: '토드2중뛰기', emoji: '🐸', cat: 'rope', boss: true, tip: '토드로 두 번, 손목 빠르게',
      t: { a: { n: 3, u: '회' } } },
    { id: 'rope_megan', name: '메간', emoji: '🔥', cat: 'rope', boss: true, tip: '메간 자세, 높이와 리듬 함께',
      t: { a: { n: 3, u: '회' } } },
    { id: 'rope_ooc', name: 'OOC', emoji: '🔁', cat: 'rope', tip: '연속 교차, 손목은 작게',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_oco', name: 'OCO', emoji: '🔀', cat: 'rope', tip: '교차 순서 정확히',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_cco', name: 'CCO', emoji: '✖️', cat: 'rope', tip: '두 번 교차 후 풀기',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_coc', name: 'COC', emoji: '➰', cat: 'rope', tip: '교차-풀기-교차 리듬',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_scc', name: 'SCC', emoji: '↔️', cat: 'rope', tip: '옆 교차 두 번, 리듬 유지',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_sco', name: 'SCO', emoji: '🔀', cat: 'rope', tip: '옆 교차 후 풀기까지',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_inverse', name: '인벌스토드', emoji: '🐸', cat: 'rope', boss: true, tip: '인벌스 토드, 자세 흔들리지 않게',
      t: { a: { n: 3, u: '회' } } },
    { id: 'rope_elephant', name: '엘리펀트토드', emoji: '🐘', cat: 'rope', boss: true, tip: '엘리펀트 토드, 크게 벌려 정확히',
      t: { a: { n: 3, u: '회' } } }
  ];

  /* =========================================================
   * 3. 작은 도우미
   * ======================================================= */
  function shuffle(arr, rng) {
    rng = typeof rng === 'function' ? rng : Math.random;
    for (var i = arr.length - 1; i > 0; i--) {
      var j = Math.floor(rng() * (i + 1)) % (i + 1);
      var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
    return arr;
  }

  function clampCount(v) {
    var n;
    if (typeof v === 'number') n = v;
    else {
      var m = String(v == null ? '' : v).match(/-?\d+/);
      n = m ? parseInt(m[0], 10) : NaN;
    }
    if (!isFinite(n)) n = DEFAULT_COUNT;
    n = Math.round(n);
    if (n < CARD_MIN) n = CARD_MIN;
    if (n > CARD_MAX) n = CARD_MAX;
    return n;
  }

  function difficultyById(id) {
    if (id == null) return null;
    var s = String(id).trim().toLowerCase();
    for (var i = 0; i < DIFFICULTIES.length; i++) {
      var d = DIFFICULTIES[i];
      if (d.id === s || d.key === s || d.label === String(id).trim() || d.emoji === String(id).trim()) return d;
    }
    return null;
  }

  function normalizeDifficulty(v) {
    var s = String(v == null ? '' : v).trim().toLowerCase().replace(/\s+/g, '');
    if (s === 'all' || s === 'random' || s === '랜덤' || s === '랜덤(all)' || s === '🎲') return 'all';
    var d = difficultyById(v);
    return d ? d.id : DEFAULT_DIFFICULTY;
  }

  function categoryById(id) {
    return CATEGORIES[id] || CATEGORIES.taekwondo;
  }

  function modeById(id) {
    var s = String(id == null ? '' : id).trim().toLowerCase();
    for (var i = 0; i < MODES.length; i++) {
      if (MODES[i].id === s || MODES[i].label === String(id).trim() || MODES[i].emoji === String(id).trim()) return MODES[i];
    }
    return null;
  }

  function normalizeMode(v) {
    var m = modeById(v);
    return m ? m.id : DEFAULT_MODE;
  }

  function categoryIds(mode) {
    return (CATEGORY_IDS_BY_MODE[normalizeMode(mode)] || CATEGORY_IDS).slice();
  }

  function baseDeck(mode) {
    var m = normalizeMode(mode);
    if (m === 'rope') return ROPE_DECK;
    if (m === 'tabata') return [];
    return DECK;
  }

  /* 풀에 실제로 들어 있는 분류만 (줄넘기 모드는 분류가 다릅니다) */
  function poolCategories(pool) {
    var out = [];
    CATEGORY_ORDER.forEach(function (c) {
      if (out.indexOf(c) >= 0) return;
      var has = false;
      for (var i = 0; i < pool.length; i++) { if (pool[i].cat === c) { has = true; break; } }
      if (has) out.push(c);
    });
    return out;
  }

  /* =========================================================
   * 4. 덱 · 카드
   * ======================================================= */
  function hasAnyTier(e) {
    return !!(e && e.t && (e.t.b || e.t.i || e.t.a));
  }

  /* 난이도별 덱. 'all'은 모든 난이도를 합칩니다. */
  function deckFor(difficulty, deck) {
    var src = deck || DECK;
    var id = normalizeDifficulty(difficulty);
    if (id === 'all') return src.filter(hasAnyTier);
    var d = difficultyById(id) || difficultyById(DEFAULT_DIFFICULTY);
    return src.filter(function (e) {
      return e && e.t && e.t[d.key] && e.t[d.key].n > 0;
    });
  }

  function resolveCard(ex, difficulty) {
    var d = difficultyById(difficulty) || difficultyById(DEFAULT_DIFFICULTY);
    var t = (ex.t && ex.t[d.key]) || null;
    var cat = categoryById(ex.cat);
    return {
      id: ex.id,
      name: ex.name,
      emoji: ex.emoji || '⚡',
      cat: cat.id,
      catLabel: cat.label,
      catIcon: cat.icon,
      amount: t ? t.n : 0,
      unit: t ? t.u : '회',
      target: t ? (t.n + t.u) : '',
      tip: ex.tip || DEFAULT_TIPS[cat.id] || '정확한 자세로, 호흡은 편하게',
      boss: !!ex.boss,
      custom: !!ex.custom,
      tier: d.id
    };
  }

  /* BOSS 카드 장수: 뽑는 장수와 난이도에 따라 정해집니다. */
  function bossQuota(count, difficulty) {
    var n = clampCount(count);
    var diff = normalizeDifficulty(difficulty);
    if (n < 3) return 0;
    if (diff === 'beginner') return n >= 5 ? 1 : 0;
    if (diff === 'advanced' || diff === 'all') return n >= 6 ? 2 : 1;
    return 1;
  }

  function takeFrom(list, used, rng) {
    var avail = list.filter(function (e) { return e && !used[e.id]; });
    if (!avail.length) return null;
    var i = Math.floor(rng() * avail.length);
    if (i >= avail.length) i = avail.length - 1;
    return avail[i];
  }

  var TIER_KEY_TO_ID = { b: 'beginner', i: 'intermediate', a: 'advanced' };

  function randomTierOf(ex, rng) {
    var keys = ['b', 'i', 'a'].filter(function (k) { return ex.t && ex.t[k]; });
    if (!keys.length) return DEFAULT_DIFFICULTY;
    var k = keys[Math.min(keys.length - 1, Math.floor(rng() * keys.length))];
    return TIER_KEY_TO_ID[k] || DEFAULT_DIFFICULTY;
  }

  /* 카드 뽑기: 분류를 고르게 섞고, 같은 종목은 한 번만, BOSS는 정해진 장수만큼. */
  function pickExercises(pool, count, rng, bossCount, allowBossInFill) {
    var used = {};
    var picked = [];
    if (!pool.length || count <= 0) return picked;

    /* 분류별 목표 장수 (고르게 나눠 담기) */
    var poolCats = poolCategories(pool);
    var q = {};
    poolCats.forEach(function (c) { q[c] = 0; });
    var order = shuffle(poolCats.slice(), rng);
    for (var i = 0; i < count; i++) q[order[i % order.length]] += 1;

    /* 1) BOSS 카드 먼저 (서로 다른 분류로) */
    var bossCats = [];
    for (var b = 0; b < bossCount; b++) {
      var bossPool = pool.filter(function (e) {
        return e.boss && !used[e.id] && bossCats.indexOf(e.cat) < 0;
      });
      if (!bossPool.length) {
        bossPool = pool.filter(function (e) { return e.boss && !used[e.id]; });
      }
      if (!bossPool.length) break;
      var pref = bossPool.filter(function (e) { return q[e.cat] > 0; });
      var bossEx = takeFrom(pref.length ? pref : bossPool, used, rng);
      if (!bossEx) break;
      used[bossEx.id] = 1;
      bossCats.push(bossEx.cat);
      if (q[bossEx.cat] > 0) q[bossEx.cat] -= 1;
      picked.push(bossEx);
    }

    /* 2) 남은 자리는 목표 장수가 많은 분류부터 */
    while (picked.length < count) {
      var cats = poolCats.filter(function (c) { return q[c] > 0; });
      var cat = null;
      if (cats.length) {
        var maxq = Math.max.apply(null, cats.map(function (c) { return q[c]; }));
        var tops = cats.filter(function (c) { return q[c] === maxq; });
        cat = tops[Math.min(tops.length - 1, Math.floor(rng() * tops.length))];
      }
      var cands = cat ? pool.filter(function (e) {
        return e.cat === cat && (!e.boss || allowBossInFill) && !used[e.id];
      }) : [];
      var ex = takeFrom(cands, used, rng);
      if (!ex && cat) {
        /* 같은 분류에서 한 번 더 — BOSS 규칙(정해진 장수·끄기)은 지킨다 */
        ex = takeFrom(pool.filter(function (e) {
          return e.cat === cat && !used[e.id] && (!e.boss || allowBossInFill);
        }), used, rng);
      }
      if (!ex) {
        /* 그 분류는 더 낼 종목이 없음 — 목표를 비워야 다른 분류가 빠지지 않음 (v18: 난이도별 종목이 적어짐) */
        if (cat) q[cat] = 0;
        /* 아직 안 나온 분류를 먼저 골라 부위가 고르게 섞이게 */
        var seenCat = {};
        picked.forEach(function (e) { seenCat[e.cat] = 1; });
        ex = takeFrom(pool.filter(function (e) {
          return (!e.boss || allowBossInFill) && !used[e.id] && !seenCat[e.cat];
        }), used, rng);
        if (!ex) ex = takeFrom(pool.filter(function (e) { return !e.boss || allowBossInFill; }), used, rng);
      }
      if (!ex) ex = takeFrom(pool, used, rng);
      if (!ex) break;
      used[ex.id] = 1;
      if (q[ex.cat] > 0) q[ex.cat] -= 1;
      picked.push(ex);
    }
    return picked;
  }

  /* 난이도 섞기 설정 (0~8). 합계가 8장을 넘지 않게 정리합니다. */
  function normalizeMix(mix) {
    mix = mix || {};
    function c(v) {
      var n = parseInt(v, 10);
      if (!isFinite(n) || n < 0) return 0;
      return Math.min(CARD_MAX, n);
    }
    var out = { b: c(mix.b), i: c(mix.i), a: c(mix.a) };
    out.b = Math.min(out.b, CARD_MAX);
    out.i = Math.min(out.i, CARD_MAX - out.b);
    out.a = Math.min(out.a, CARD_MAX - out.b - out.i);
    return out;
  }

  function mixSum(mix) {
    var m = normalizeMix(mix);
    return m.b + m.i + m.a;
  }

  /* 난이도 랜덤(ALL): 전체에서 뽑거나, 초급·중급·상급 장수를 지정해 뽑기 */
  function drawAll(opts, rng, count, deck) {
    var pool = deckFor('all', deck);
    if (!pool.length) return [];
    var mix = normalizeMix(opts.mix);
    var sum = mix.b + mix.i + mix.a;
    var total = sum > 0 ? Math.min(CARD_MAX, Math.max(count, sum)) : count;
    var used = {};
    var out = [];

    if (sum > 0) {
      ['b', 'i', 'a'].forEach(function (k) {
        var want = mix[k];
        if (!want) return;
        var tierPool = pool.filter(function (e) { return e.t && e.t[k] && !used[e.id]; });
        var picks = pickExercises(tierPool, Math.min(want, tierPool.length), rng, 0, true);
        picks.forEach(function (ex) {
          used[ex.id] = 1;
          out.push(resolveCard(ex, TIER_KEY_TO_ID[k]));
        });
      });
      if (out.length < total) {
        var restPool = pool.filter(function (e) { return !used[e.id]; });
        var rest = pickExercises(restPool, total - out.length, rng, 0, true);
        rest.forEach(function (ex) {
          used[ex.id] = 1;
          out.push(resolveCard(ex, randomTierOf(ex, rng)));
        });
      }
    } else {
      var picks = pickExercises(pool, total, rng, opts.boss === false ? 0 : bossQuota(total, 'all'), false);
      picks.forEach(function (ex) {
        out.push(resolveCard(ex, randomTierOf(ex, rng)));
      });
    }
    return shuffle(out, rng);
  }

  function draw(opts) {
    opts = opts || {};
    var rng = typeof opts.rng === 'function' ? opts.rng : Math.random;
    var count = clampCount(opts.count);
    var diff = normalizeDifficulty(opts.difficulty);
    var deck = opts.deck || DECK;
    if (diff === 'all') return drawAll(opts, rng, count, deck);

    var pool = deckFor(diff, deck);
    if (!pool.length) return [];
    var quota = opts.boss === false ? 0 : bossQuota(count, diff);
    var picks = pickExercises(pool, count, rng, quota, false);
    return shuffle(picks.map(function (ex) { return resolveCard(ex, diff); }), rng);
  }

  /* 카드 한 장만 다시 뽑기: 화면의 다른 카드와 겹치지 않는 종목으로 */
  function rerollCard(opts) {
    opts = opts || {};
    var rng = typeof opts.rng === 'function' ? opts.rng : Math.random;
    var diff = normalizeDifficulty(opts.difficulty);
    var pool = deckFor(diff, opts.deck || DECK);
    var others = (opts.otherIds || []).map(String);
    var currentId = opts.currentId == null ? null : String(opts.currentId);

    var avail = pool.filter(function (e) {
      return others.indexOf(e.id) < 0 && e.id !== currentId;
    });
    if (!avail.length) return null;

    /* 같은 분류를 먼저 (화면의 부위 균형 유지), 없으면 아무거나 */
    var sameCat = opts.cat ? avail.filter(function (e) { return e.cat === opts.cat; }) : [];
    var pick = takeFrom(sameCat.length ? sameCat : avail, {}, rng);
    if (!pick) return null;
    return resolveCard(pick, diff === 'all' ? randomTierOf(pick, rng) : diff);
  }

  /* =========================================================
   * 5. 내 종목(커스텀) 만들기
   * ======================================================= */
  var UNIT_MAP = { '': '회', '회': '회', '번': '회', '개': '회', '초': '초', '분': '초', '세트': '세트', 'm': 'm', '미터': 'm' };

  function parseTarget(str) {
    var s = String(str == null ? '' : str).trim().replace(/\s+/g, '');
    if (!s) return null;
    var m = s.match(/^(\d{1,3})([가-힣A-Za-z]{0,2})$/);
    if (!m) return null;
    var n = parseInt(m[1], 10);
    if (!n || n > 300) return null;
    var raw = m[2];
    if (!(raw in UNIT_MAP)) return null;
    var unit = UNIT_MAP[raw];
    if (raw === '분') n = n * 60;
    if (n > 600) return null;
    return { n: n, unit: unit };
  }

  function scaleAmount(n, unit, difficulty, scale) {
    if (!scale) return n;
    var diff = normalizeDifficulty(difficulty);
    var mul = diff === 'beginner' ? 0.75 : (diff === 'advanced' ? 1.3 : 1);
    var v = n * mul;
    if (unit === '초') {
      v = Math.round(v / 5) * 5;
      if (v < 10) v = 10;
    } else {
      v = Math.round(v);
      if (v < 1) v = 1;
    }
    if (unit === 'm') {
      v = Math.round(v);
      if (v < 2) v = 2;
    }
    return v;
  }

  function targetLabel(n, unit) {
    return String(n) + unit;
  }

  /* 새 종목 입력값 검증 + 저장용 레코드 만들기 */
  function makeCustomExercise(input, opts) {
    opts = opts || {};
    input = input || {};
    var errors = [];
    var mode = normalizeMode(opts.mode || input.mode);
    var catIds = categoryIds(mode);

    var name = String(input.name == null ? '' : input.name).replace(/\s+/g, ' ').trim();
    if (!name) errors.push('종목 이름을 입력해 주세요');
    else if (name.length > 16) errors.push('이름은 16자까지 쓸 수 있어요');

    var cat = catIds.indexOf(input.cat) >= 0 ? input.cat : null;
    if (!cat) {
      if (mode === 'rope') cat = 'rope';
      else errors.push('분류를 골라 주세요');
    }

    var parsed = parseTarget(input.target);
    if (!parsed) errors.push('목표는 "20회"·"30초"처럼 숫자+단위로 넣어 주세요');

    var wantTiers = Array.isArray(input.tiers) ? input.tiers : [];
    var tiers = [];
    wantTiers.forEach(function (t) {
      var d = difficultyById(t);
      if (d && tiers.indexOf(d.id) < 0) tiers.push(d.id);
    });
    if (!tiers.length) tiers = DIFFICULTIES.map(function (d) { return d.id; });

    var emoji = String(input.emoji == null ? '' : input.emoji).trim();
    if (PRESET_EMOJI.indexOf(emoji) < 0) emoji = mode === 'rope' ? '🪢' : '🥋';

    if (errors.length) return { ok: false, errors: errors, exercise: null };

    var scale = input.scale === true;
    var t = {};
    DIFFICULTIES.forEach(function (d) {
      if (tiers.indexOf(d.id) < 0) return;
      t[d.key] = { n: scaleAmount(parsed.n, parsed.unit, d.id, scale), u: parsed.unit };
    });

    var id = String(input.id == null ? '' : input.id).trim();
    if (!id) id = 'c_' + String(opts.seed == null ? Date.now().toString(36) : opts.seed) + Math.random().toString(36).slice(2, 5);

    var tip = String(input.tip == null ? '' : input.tip).replace(/\s+/g, ' ').trim();
    if (!tip) tip = DEFAULT_TIPS[cat] || '정확한 자세로, 호흡은 편하게';
    if (tip.length > 30) tip = tip.slice(0, 30);

    return {
      ok: true,
      errors: [],
      exercise: {
        id: id,
        name: name,
        emoji: emoji,
        cat: cat,
        boss: !!input.boss,
        custom: true,
        mode: mode,
        tip: tip,
        scale: scale,
        tiers: tiers,
        target: targetLabel(parsed.n, parsed.unit),
        t: t
      }
    };
  }

  /* 기본 종목(끄기 반영) + 내 종목을 합친 실제 뽑기 덱 */
  function buildDeck(opts) {
    opts = opts || {};
    var mode = normalizeMode(opts.mode);
    var disabled = (opts.disabled || []).map(String);
    /* 지운 종목(hidden)도 꺼 둔 종목과 똑같이 덱에서 빠집니다. */
    (opts.hidden || []).forEach(function (id) {
      id = String(id);
      if (disabled.indexOf(id) < 0) disabled.push(id);
    });
    var custom = opts.custom || [];
    if (mode === 'tabata') return [];
    var base = baseDeck(mode);
    var out = [];
    var ids = {};

    base.forEach(function (e) {
      if (disabled.indexOf(e.id) >= 0) return;
      ids[e.id] = 1;
      out.push(e);
    });

    custom.forEach(function (c) {
      if (!c || typeof c !== 'object') return;
      var made = makeCustomExercise({
        id: c.id,
        name: c.name,
        emoji: c.emoji,
        cat: c.cat,
        target: c.target,
        tiers: c.tiers,
        boss: c.boss,
        scale: c.scale === true,
        tip: c.tip
      }, { mode: mode });
      if (!made.ok) return;
      var ex = made.exercise;
      if (ids[ex.id]) return;
      ids[ex.id] = 1;
      out.push(ex);
    });

    return out;
  }

  /* =========================================================
   * 6. 서킷 타이머
   * ======================================================= */
  function buildTimerStations(cardCount, workSec, restSec) {
    var n = Math.max(1, Math.min(CARD_MAX, parseInt(cardCount, 10) || 1));
    var w = Math.max(10, Math.min(120, parseInt(workSec, 10) || 30));
    var r = restSec == null ? REST_SECONDS : parseInt(restSec, 10);
    if (!isFinite(r) || r < 0) r = REST_SECONDS;
    if (r > 60) r = 60;
    var out = [];
    for (var i = 0; i < n; i++) {
      out.push({ type: 'work', index: i, seconds: w });
      if (r > 0) out.push({ type: 'rest', index: i, next: (i + 1) % n, seconds: r });
    }
    return out;
  }

  function formatClock(sec) {
    var s = Math.max(0, Math.round(Number(sec) || 0));
    var m = Math.floor(s / 60);
    var r = s % 60;
    return m > 0 ? (m + ':' + (r < 10 ? '0' : '') + r) : String(r);
  }

  /* =========================================================
   * 6-2. 타바타 타이머
   *   준비 6초(READY 1초 + 5·4·3·2·1) → (운동 N초 → 휴식 M초) × 라운드 → 끝
   *   마지막 라운드 뒤에는 휴식 없이 바로 끝납니다.
   * ======================================================= */
  var TABATA = {
    /* 준비 6초 = READY 1초 + 카운트 5·4·3·2·1 (숫자는 준비가 끝난 뒤부터) */
    ready: 6,
    readyBanner: 1,
    workout: { min: 5, max: 180, step: 5, def: 20 },
    rest: { min: 0, max: 120, step: 5, def: 10 },
    /* 1~20라운드는 손으로, 연결한 큐는 8동작 × 5바퀴까지(최대 40) 고를 수 있습니다 */
    rounds: { min: 1, max: 40, step: 1, def: 8 },
    workoutPresets: [20, 30, 40],
    restPresets: [10, 15, 20],
    badges: {
      ready: '준비',
      work: '🔥 WORK!',
      rest: '💧 REST',
      done: '🎉 FINISH!'
    }
  };

  function tabataClamp(v, spec) {
    var n = Number(v);
    if (!isFinite(n)) n = spec.def;
    n = Math.round(n / spec.step) * spec.step;
    if (n < spec.min) n = spec.min;
    if (n > spec.max) n = spec.max;
    return n;
  }

  /* {workout, rest, rounds} 를 범위·단위에 맞게 정리 */
  function normalizeTabata(s) {
    s = s || {};
    return {
      workout: tabataClamp(s.workout, TABATA.workout),
      rest: tabataClamp(s.rest, TABATA.rest),
      rounds: tabataClamp(s.rounds, TABATA.rounds)
    };
  }

  function tabataDefaults() {
    return normalizeTabata({});
  }

  /* 타임라인: 준비 + 라운드별 운동/휴식 단계 (초 단위 offset 포함) */
  function tabataTimeline(settings) {
    var s = normalizeTabata(settings);
    var steps = [];
    var t = 0;
    steps.push({ type: 'ready', round: 0, nextRound: 1, seconds: TABATA.ready, start: 0 });
    t = TABATA.ready;
    for (var r = 1; r <= s.rounds; r++) {
      steps.push({ type: 'work', round: r, seconds: s.workout, start: t });
      t += s.workout;
      if (s.rest > 0 && r < s.rounds) {
        steps.push({ type: 'rest', round: r, nextRound: r + 1, seconds: s.rest, start: t });
        t += s.rest;
      }
    }
    return { settings: s, steps: steps, total: t };
  }

  /* 경과 초 → 지금 단계/남은 시간/진행률 */
  function tabataStateAt(timeline, elapsedSec) {
    var tl = timeline || tabataTimeline();
    var e = Number(elapsedSec);
    if (!isFinite(e) || e < 0) e = 0;
    var total = tl.total;
    var done = e >= total;
    var idx = tl.steps.length - 1;
    if (!done) {
      for (var i = 0; i < tl.steps.length; i++) {
        if (e < tl.steps[i].start + tl.steps[i].seconds) { idx = i; break; }
      }
    }
    var st = tl.steps[idx];
    var inStep = done ? st.seconds : Math.max(0, e - st.start);
    var remain = done ? 0 : Math.max(0, st.seconds - inStep);
    var count = done ? 0 : Math.max(0, Math.ceil(remain - 1e-6));
    /* 준비 첫 1초는 숫자 대신 READY — 1초가 지나면 5·4·3·2·1 */
    var readyBanner = !done && st.type === 'ready' && inStep < TABATA.readyBanner;
    if (readyBanner) count = 0;
    return {
      phase: done ? 'done' : st.type,
      type: done ? 'done' : st.type,
      index: idx,
      round: st.round,
      rounds: tl.settings.rounds,
      stepSeconds: st.seconds,
      elapsed: Math.min(e, total),
      remain: remain,
      count: count,
      readyBanner: readyBanner,
      totalRemain: Math.max(0, total - e),
      totalCount: Math.max(0, Math.ceil(total - e - 1e-6)),
      totalProgress: total > 0 ? Math.min(1, e / total) : 1,
      stepProgress: st.seconds > 0 ? Math.min(1, Math.max(0, inStep / st.seconds)) : 1,
      done: done
    };
  }

  /* 영어 코치 멘트 + 효과음 큐 (시간순)
   *   · clip = audio/<clip>.mp3 (미리 받아 둔 코치 목소리, 0.000초에 바로 시작)
   *   · text는 같은 말의 글로, 클립을 못 받았을 때 브라우저 TTS로 대신 읽습니다.
   *   · 숫자는 화면에 그 숫자가 뜨는 바로 그 순간(cue.at)에 말합니다.
   *   · 운동 끝 → 휴식으로 넘어갈 때는 "Stop!" 없이 효과음만 냅니다(사용자 요청).
   */
  function tabataCues(settings) {
    var tl = tabataTimeline(settings);
    var s = tl.settings;
    var cues = [];
    function add(at, o) {
      o = o || {};
      var c = { at: Math.round(at * 1000) / 1000, i: cues.length };
      if (o.text) c.text = o.text;
      if (o.clip) c.clip = o.clip;
      if (o.sfx) c.sfx = o.sfx;
      if (o.phase) c.phase = o.phase;
      if (o.round != null) c.round = o.round;
      cues.push(c);
    }
    /* 숫자 하나: 화면과 같은 초에 말하고 같은 클립을 씁니다 */
    function addCount(at, n, phase, round) {
      add(at, { text: String(n), clip: String(n), phase: phase, sfx: 'tick', round: round });
    }

    /* 준비 6초: t=0 화면 READY + "Ready!" → t=1..5 화면 5·4·3·2·1
       → t=6(첫 운동 시작) 화면 20(운동 시간) + "Start!" */
    add(0, { text: 'Ready!', clip: 'ready', phase: 'ready', sfx: 'ready' });
    for (var i = TABATA.readyBanner; i < TABATA.ready; i++) {
      addCount(i, TABATA.ready - i, 'ready', 0);
    }

    tl.steps.forEach(function (st, k) {
      if (st.type !== 'work' && st.type !== 'rest') return;
      var prev = k > 0 ? tl.steps[k - 1] : null;
      var end = st.start + st.seconds;

      if (st.type === 'work') {
        var isLast = st.round === s.rounds;
        /* 준비 → 첫 운동, 휴식 없이 이어지는 라운드는 여기서 "Start!"
           휴식 끝은 휴식 카운트가 끝나며 이미 "Start!" 했으니 겹치지 않게 비워 둡니다. */
        if (!prev || prev.type !== 'rest') {
          add(st.start, { text: 'Start!', clip: 'start', phase: 'work', sfx: 'workStart', round: st.round });
        }
        if (st.seconds >= 16) {
          add(st.start + st.seconds / 2, { text: 'Halfway there!', clip: 'halfway', phase: 'work', round: st.round });
        }
        [3, 2, 1].forEach(function (n) {
          if (st.seconds > n) addCount(end - n, n, 'work', st.round);
        });
        if (isLast) {
          add(end, { text: 'Done!', clip: 'done', phase: 'done', sfx: 'finish', round: st.round });
        } else {
          /* 휴식으로 넘어갈 때: "Stop!" 없이 효과음만 */
          add(end, { sfx: 'workEnd', phase: 'work', round: st.round });
        }
      } else {
        /* 휴식 시작: "Rest!" (카운트가 바로 붙는 5초 휴식은 소리만) */
        if (st.seconds >= 7) {
          add(st.start, { text: 'Rest!', clip: 'rest', phase: 'rest', sfx: 'restStart', round: st.round });
        } else {
          add(st.start, { sfx: 'restStart', phase: 'rest', round: st.round });
        }
        var top = Math.min(5, st.seconds);
        for (var n2 = top; n2 >= 1; n2--) {
          addCount(end - n2, n2, 'rest', st.round);
        }
        add(end, { text: 'Start!', clip: 'start', phase: 'work', sfx: 'workStart', round: st.nextRound });
      }
    });

    add(tl.total, { text: 'Workout complete! Great job!', clip: 'complete', phase: 'done', sfx: 'complete' });

    cues.sort(function (a, b) { return (a.at - b.at) || (a.i - b.i); });
    return cues;
  }

  function tabataBadge(phase) {
    return TABATA.badges[phase] || TABATA.badges.ready;
  }

  /* =========================================================
   * 6-3. 카드 → 타바타 이어하기 (연결 큐)
   *   뽑아서 뒤집은 카드를 순서 그대로(1..N) 타바타 라운드에 연결합니다.
   *   큐가 2바퀴 이상이면 (round - 1) % N 으로 처음 동작부터 다시 이어집니다.
   * ======================================================= */
  /* 뽑은 카드 → 타바타 큐 (그림 경로 포함). 줄넘기·내 종목은 그림 없이 이름으로. */
  function tabataQueueFromCards(cards) {
    return (cards || []).filter(function (c) { return c && c.name; }).map(function (c) {
      var cat = c.cat || 'cardio';
      var catInfo = categoryById(cat);
      var hasArt = cat !== 'rope' && !c.custom && !!c.id;
      return {
        id: String(c.id == null ? '' : c.id),
        name: String(c.name),
        emoji: c.emoji || (cat === 'rope' ? '🪢' : '🥋'),
        cat: cat,
        catLabel: c.catLabel || catInfo.label,
        catIcon: c.catIcon || catInfo.icon,
        amount: Number(c.amount) || 0,
        unit: c.unit || '회',
        target: c.target || (c.amount ? (c.amount + (c.unit || '회')) : ''),
        tip: c.tip || '',
        boss: !!c.boss,
        tier: c.tier || null,
        art: hasArt ? ('img/ex/' + c.id + '.webp') : null
      };
    });
  }

  /* 라운드 → 큐 인덱스. 0이 아닌 1부터 시작하고, 2바퀴째는 다시 0부터. */
  function tabataQueueIndex(len, round) {
    var n = Math.max(0, Math.floor(Number(len) || 0));
    if (!n) return -1;
    var r = Math.max(1, Math.floor(Number(round) || 1));
    return (r - 1) % n;
  }

  function tabataQueueAt(queue, round) {
    if (!queue || !queue.length) return null;
    return queue[tabataQueueIndex(queue.length, round)];
  }

  /* 지금 보여줄 동작: 준비=첫 동작, 운동=현재 라운드, 휴식=다음 라운드 동작 */
  function tabataQueueStep(queue, phase, round) {
    if (!queue || !queue.length) return null;
    if (phase === 'work') return tabataQueueAt(queue, round);
    if (phase === 'rest') return tabataQueueAt(queue, Math.max(1, Math.floor(Number(round) || 0) + 1));
    if (phase === 'ready') return queue[0];
    return null;
  }

  /* "1. 팔벌려높이뛰기 · 2. 스쿼트 (앉았다 일어나기)" 처럼 한 줄로 */
  function formatTabataQueue(queue) {
    return (queue || []).map(function (e, i) {
      return (i + 1) + '. ' + (e && e.name ? e.name : '');
    }).join(' · ');
  }

  /* 큐 길이 × 바퀴 수 → 타바타 라운드(1~40). 8동작 × 5바퀴 = 40라운드까지 */
  function tabataQueueRounds(queueLength, laps) {
    var n = Math.max(0, Math.floor(Number(queueLength) || 0));
    var l = Math.max(1, Math.floor(Number(laps) || 1));
    var v = n ? n * l : TABATA.rounds.def;
    return Math.max(TABATA.rounds.min, Math.min(TABATA.rounds.max, v));
  }

  /* =========================================================
   * 6-4. 구역별 전체 보기 (고깔 로테이션)
   *   뽑은 동작 1..N을 한 화면에 모두 띄워, 각 번호(고깔) 학생이
   *   자기 자리에서 언제나 자기 동작을 볼 수 있게 합니다.
   * ======================================================= */
  var TABATA_VIEWS = ['group', 'stations'];   /* 👤 다같이 · 🚩 구역별 전체 */

  function normalizeTabataView(v) {
    return v === 'stations' ? 'stations' : 'group';
  }

  /* 고깔 번호 배지 문구: 1번 ~ N번 */
  function tabataStationLabel(i) {
    var n = Math.floor(Number(i) || 0);
    if (n < 0) n = 0;
    return (n + 1) + '번';
  }

  /* 구역 카드 기둥 수 — TV는 1번~N번을 한 줄로, 폰은 2~4열 */
  function tabataStationCols(count, width) {
    var n = Math.max(1, Math.floor(Number(count) || 1));
    var w = Number(width);
    if (!isFinite(w) || w <= 0) w = 1280;
    if (w < 640) return n <= 4 ? (n <= 1 ? 1 : 2) : (n <= 6 ? 3 : 4);
    if (w < 1024) return n <= 2 ? n : (n <= 4 ? 2 : 3);
    return n;
  }

  /* 단계별 안내 문구 — 휴식에는 "다음 번호(고깔)로 이동!" */
  function tabataStationCue(phase, count) {
    var n = Math.max(0, Math.floor(Number(count) || 0));
    if (n < 2) return '';
    if (phase === 'rest') return '🔄 다음 번호(고깔)로 이동!';
    if (phase === 'ready') return '🚩 각자 번호(고깔) 자리에 서세요';
    if (phase === 'done') return '🎉 끝! 수고했어요';
    return '🔥 내 번호(고깔) 자리에서!';
  }

  /* =========================================================
   * 7. 폰 ↔ PC 연동 · 우리 도장 노래 목록
   *   · 폰과 PC(TV)가 같은 방 번호(dojangs/cp_0000)를 보며
   *     뽑은 카드 · 뒤집기 · 타바타 시작/일시정지/초기화를 함께 합니다.
   *   · 노래는 방의 songs/{id} 에 올려 두고, 목록은 songmeta/{id} 로 가볍게 받습니다.
   * ======================================================= */
  var SYNC = {
    DB_URL: 'https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app',
    PROJECT: 'chaoreum',
    ROOT: 'dojangs',
    ROOM_PREFIX: 'cp_',
    DEFAULT_ROOM: '0000',
    /* 25MB 음원까지 — RTDB 한 번 쓰기 한도 안쪽으로 2MB씩 잘라 올립니다(chunks) */
    SONG_MAX_BYTES: 25 * 1024 * 1024,
    /* 25MB 원본 → base64 약 33~35MB 글자 */
    SONG_MAX_CHARS: 35000000,
    SONG_CHUNK_CHARS: 2000000,
    VIEWS: ['home', 'play', 'tabata', 'dice']
  };

  /* '12' → '0012', '0000' → '0000' (숫자 4자리) */
  function normalizeRoomCode(v) {
    var d = String(v == null ? '' : v).replace(/[^0-9]/g, '').slice(0, 4);
    while (d.length < 4) d = '0' + d;
    return d;
  }
  function roomPath(code) {
    return SYNC.ROOT + '/' + SYNC.ROOM_PREFIX + normalizeRoomCode(code);
  }
  function syncStatePath(code) { return roomPath(code) + '/state'; }
  function syncSongsPath(code) { return roomPath(code) + '/songs'; }
  function syncSongMetaPath(code) { return roomPath(code) + '/songmeta'; }
  function syncSongPath(code, id) {
    return syncSongsPath(code) + '/' + String(id == null ? '' : id).replace(/[^A-Za-z0-9_-]/g, '');
  }

  /* 0:07 · 3:12 처럼 (분:초) */
  function formatSongTime(sec) {
    var s = Math.max(0, Math.round(Number(sec) || 0));
    var m = Math.floor(s / 60);
    var r = s % 60;
    return m + ':' + (r < 10 ? '0' : '') + r;
  }

  /* 노래 버튼에 쓰는 제목: "아파트 (3:12)" · 앞에 🎵 를 붙인 songLabel */
  function songTitle(name, duration) {
    var n = String(name == null ? '' : name).trim() || '이름 없는 노래';
    var d = Number(duration);
    return n + (isFinite(d) && d > 0 ? ' (' + formatSongTime(d) + ')' : '');
  }
  function songLabel(name, duration) {
    return '🎵 ' + songTitle(name, duration);
  }

  /* 올린 파일 이름 → 보여 줄 곡 이름 (확장자 제거) */
  function songNameFromFile(fileName) {
    var s = String(fileName == null ? '' : fileName).split(/[\\/]/).pop();
    s = s.replace(/\.[A-Za-z0-9]{1,5}$/, '').trim();
    return s.slice(0, 60) || '새 노래';
  }

  /* 같은 이름을 다시 올려도 다른 노래로 (문자열 → 짧은 id) */
  function songId(seed) {
    var s = String(seed == null ? '' : seed);
    var h = 5381;
    for (var i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
    return 's' + h.toString(36);
  }

  /* 너무 큰 파일은 방(RTDB)에 올릴 수 없습니다 — 올리기 전에 알려 줍니다 */
  function songSizeError(bytes) {
    var b = Number(bytes);
    if (!isFinite(b) || b <= 0) return '';
    if (b > SYNC.SONG_MAX_BYTES) {
      return '노래 파일이 너무 커요 (최대 25MB). 더 짧은 곡이나 낮은 음질로 다시 올려 주세요.';
    }
    return '';
  }

  /* 긴 dataUrl을 RTDB에 나눠 올릴 수 있게 조각냅니다 (기본 200만 글자 ≈ 2MB) */
  function splitDataUrlChunks(dataUrl, chunkSize) {
    var s = typeof dataUrl === 'string' ? dataUrl : '';
    var size = Math.floor(Number(chunkSize));
    if (!isFinite(size) || size <= 0) size = SYNC.SONG_CHUNK_CHARS;
    var out = [];
    for (var i = 0; i < s.length; i += size) out.push(s.slice(i, i + size));
    return out;
  }

  /* 방에서 받은 노래 → 이어 붙인 dataUrl.
   * · 예전 방식 { dataUrl } 도 그대로 읽고
   * · 나눠 올린 방식 { chunkCount, chunks } 는 0..chunkCount-1 순서로 이어 붙입니다. */
  function joinDataUrlChunks(songObj) {
    var raw = songObj;
    if (!raw || typeof raw !== 'object') return null;
    var id = String(raw.id || '').replace(/[^A-Za-z0-9_-]/g, '');
    var name = String(raw.name == null ? '' : raw.name).trim().slice(0, 60) || '이름 없는 노래';
    var dur = Number(raw.duration);
    var out = {
      id: id,
      name: name,
      duration: isFinite(dur) && dur > 0 ? Math.round(dur) : 0,
      dataUrl: '',
      createdAt: Math.max(0, Math.round(Number(raw.createdAt) || 0))
    };
    if (typeof raw.dataUrl === 'string' && raw.dataUrl) {
      out.dataUrl = raw.dataUrl;
      return out;
    }
    var n = Math.floor(Number(raw.chunkCount) || 0);
    if (n > 0 && raw.chunks && typeof raw.chunks === 'object') {
      var parts = [];
      for (var i = 0; i < n; i++) {
        var part = raw.chunks[i] != null ? raw.chunks[i] : raw.chunks[String(i)];
        if (typeof part !== 'string') { parts = null; break; }
        parts.push(part);
      }
      if (parts) out.dataUrl = parts.join('');
    }
    return out;
  }

  function normalizeSong(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var id = String(raw.id || '').replace(/[^A-Za-z0-9_-]/g, '');
    if (!id) return null;
    var name = String(raw.name == null ? '' : raw.name).trim().slice(0, 60);
    var dur = Number(raw.duration);
    return {
      id: id,
      name: name || '이름 없는 노래',
      duration: isFinite(dur) && dur > 0 ? Math.round(dur) : 0,
      dataUrl: typeof raw.dataUrl === 'string' ? raw.dataUrl : '',
      createdAt: Math.max(0, Math.round(Number(raw.createdAt) || 0))
    };
  }

  /* 방에 올린 노래 메타(가벼운 목록) */
  function songMeta(rec) {
    var s = normalizeSong(rec);
    if (!s) return null;
    return { id: s.id, name: s.name, duration: s.duration, createdAt: s.createdAt };
  }

  /* 목록 합치기: 이 기기(IndexedDB) + 방(songmeta). 같은 id는 기기 것을 씁니다. */
  function mergeSongs(local, room) {
    var out = [];
    var seen = {};
    (local || []).forEach(function (r) {
      var s = normalizeSong(r);
      if (!s || seen[s.id]) return;
      seen[s.id] = true;
      s.shared = false;
      out.push(s);
    });
    (room || []).forEach(function (r) {
      var s = normalizeSong(r);
      if (!s) return;
      if (seen[s.id]) {
        out.forEach(function (o) { if (o.id === s.id) o.shared = true; });
        return;
      }
      seen[s.id] = true;
      s.shared = true;
      s.dataUrl = '';
      out.push(s);
    });
    out.sort(function (a, b) { return (b.createdAt || 0) - (a.createdAt || 0); });
    return out;
  }

  /* ---------- 동기화 상태(스냅샷) ---------- */
  function syncCard(c) {
    if (!c || !c.name) return null;
    var amount = Number(c.amount);
    return {
      id: String(c.id == null ? '' : c.id),
      name: String(c.name).slice(0, 40),
      emoji: String(c.emoji || ''),
      cat: String(c.cat || 'cardio'),
      catLabel: String(c.catLabel || ''),
      catIcon: String(c.catIcon || ''),
      amount: isFinite(amount) ? amount : 0,
      unit: String(c.unit || '회'),
      target: String(c.target || ''),
      tip: String(c.tip || ''),
      boss: !!c.boss,
      custom: !!c.custom,
      tier: c.tier ? String(c.tier) : null,
      flipped: !!c.flipped
    };
  }

  function syncQueueItem(e) {
    if (!e || !e.name) return null;
    var amount = Number(e.amount);
    return {
      id: String(e.id == null ? '' : e.id),
      name: String(e.name).slice(0, 40),
      emoji: String(e.emoji || ''),
      cat: String(e.cat || 'cardio'),
      catLabel: String(e.catLabel || ''),
      catIcon: String(e.catIcon || ''),
      amount: isFinite(amount) ? amount : 0,
      unit: String(e.unit || '회'),
      target: String(e.target || ''),
      tip: String(e.tip || ''),
      boss: !!e.boss,
      tier: e.tier ? String(e.tier) : null,
      art: e.art ? String(e.art) : null
    };
  }

  /* =========================================================
   * 7-b. 🎟️ 추억의 뽑기 (문방구 뽑기판)
   *   · 1등·2등·3등·나머지·꽝 다섯 등급의 상품 이름과 개수로 칸을 만듭니다.
   *   · board = 칸마다 등급 숫자('0'~'4')를 이어 붙인 글자, open = '1'이면 뽑힌 칸.
   *     (칸이 200개까지라 숫자 배열보다 글자 하나가 방(RTDB)에 가볍습니다)
   *   · '4' = 꽝. 예전에 저장된 판('0'~'3')은 그대로 읽힙니다(꽝 칸이 없을 뿐).
   * ======================================================= */
  var DRAW = {
    THEMES: ['classic', 'christmas', 'halloween'],
    THEME_LABELS: { classic: '기본', christmas: '크리스마스', halloween: '할로윈' },
    RANKS: ['1등', '2등', '3등', '나머지', '꽝'],
    /* 4번(꽝)은 상품 대신 '꽝' 문구를 씁니다 */
    BLANK: 4,
    NAMES: ['100포인트', '50포인트', '30포인트', '10포인트', '다음 기회에!'],
    COUNTS: [1, 3, 6, 30, 10],
    MIN_CELLS: 1,
    MAX_CELLS: 200,
    NAME_MAX: 14,
    /* v21: 판(시트)을 여러 개 저장 — 용도별(포인트·놀이체육)로 따로 쓰고 전환 */
    SHEET_MAX: 10,
    SHEET_TITLE_MAX: 12
  };

  /* 등급 개수(1등~꽝) — 화면·저장·연동이 모두 이 값을 씁니다 */
  DRAW.RANK_N = DRAW.RANKS.length;
  /* 판에 쓸 수 없는 글자(등급 숫자 0~4 이외) */
  var DRAW_BOARD_BAD = new RegExp('[^0-' + (DRAW.RANK_N - 1) + ']', 'g');

  function normalizeDrawTheme(v) {
    var t = String(v == null ? '' : v);
    return DRAW.THEMES.indexOf(t) >= 0 ? t : 'classic';
  }

  function normalizeDrawName(v, i) {
    var s = String(v == null ? '' : v).replace(/[\r\n\t]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, DRAW.NAME_MAX);
    return s || DRAW.NAMES[i] || '';
  }

  function normalizeDrawCount(v) {
    var n = Math.round(Number(v));
    if (!isFinite(n) || n < 0) n = 0;
    return Math.min(DRAW.MAX_CELLS, n);
  }

  /* 개수 다섯 개 → 총 칸 수 */
  function drawCellTotal(counts) {
    var t = 0;
    for (var i = 0; i < DRAW.RANK_N; i++) t += normalizeDrawCount((counts || [])[i]);
    return t;
  }

  /* 개수대로 등급을 채운 칸 배열을 무작위로 섞어 만듭니다 (rnd 는 테스트용) */
  function makeDrawBoard(counts, rnd) {
    var arr = [];
    for (var r = 0; r < DRAW.RANK_N; r++) {
      var c = normalizeDrawCount((counts || [])[r]);
      for (var k = 0; k < c; k++) arr.push(String(r));
    }
    arr = arr.slice(0, DRAW.MAX_CELLS);
    var rand = typeof rnd === 'function' ? rnd : Math.random;
    for (var i = arr.length - 1; i > 0; i--) {
      var j = Math.floor(rand() * (i + 1));
      var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
    return arr.join('');
  }

  /* 방에서 받은·저장해 둔 뽑기판 → 믿을 수 있는 모양으로 */
  function normalizeDraw(raw) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var names = [], counts = [];
    var rawNames = Array.isArray(raw.names) ? raw.names : [];
    var rawCounts = Array.isArray(raw.counts) ? raw.counts : [];
    /* 예전 저장값(cp_draw_v1)은 이름·개수가 네 개뿐 → 꽝(5번째)은 기본값으로 채웁니다 */
    for (var i = 0; i < DRAW.RANK_N; i++) {
      names.push(normalizeDrawName(rawNames[i], i));
      counts.push(normalizeDrawCount(rawCounts[i] == null ? DRAW.COUNTS[i] : rawCounts[i]));
    }
    var board = String(raw.board == null ? '' : raw.board).replace(DRAW_BOARD_BAD, '').slice(0, DRAW.MAX_CELLS);
    var open = String(raw.open == null ? '' : raw.open).replace(/[^0-1]/g, '').slice(0, DRAW.MAX_CELLS);
    while (open.length < board.length) open += '0';
    open = open.slice(0, board.length);
    var ev = (raw.ev && typeof raw.ev === 'object') ? raw.ev : {};
    var evI = Math.round(Number(ev.i));
    var evR = Math.round(Number(ev.r));
    var evAt = Number(ev.at);
    return {
      theme: normalizeDrawTheme(raw.theme),
      names: names,
      counts: counts,
      board: board,
      open: open,
      ev: {
        i: (isFinite(evI) && evI >= 1 && evI <= board.length) ? evI : 0,
        r: (isFinite(evR) && evR >= 0 && evR < DRAW.RANK_N) ? evR : 0,
        at: (isFinite(evAt) && evAt > 0) ? Math.round(evAt) : 0
      }
    };
  }

  /* =========================================================
   * 7-c. 🎟️ 뽑기 시트 여러 개 (v21)
   *   · 시트 한 장 = { id, title, theme, names[5], counts[5], board, open, ev }
   *     → 판·상품 구성·테마·뽑은 칸이 시트마다 따로 저장됩니다.
   *   · 저장 모양 = { v: 2, activeId, sheets: [시트...] }
   *     예전(cp_draw_v1) 저장값은 시트 한 장으로 그대로 옮겨 옵니다(진행 상태 보존).
   *   · 시트는 최대 10장, 마지막 한 장은 지울 수 없습니다.
   * ======================================================= */

  /* 시트 이름 — 빈 값이면 '기본 뽑기' · '뽑기 2' 처럼 차례대로 */
  function normalizeDrawSheetTitle(v, i) {
    var s = String(v == null ? '' : v).replace(/[\r\n\t]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, DRAW.SHEET_TITLE_MAX);
    if (s) return s;
    var n = (typeof i === 'number' && i >= 0) ? Math.round(i) : 0;
    return n === 0 ? '기본 뽑기' : '뽑기 ' + (n + 1);
  }

  function drawSheetIdOf(v) {
    return String(v == null ? '' : v).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 24);
  }

  /* 새 시트 id — 이미 쓰는 id(seen)는 피해서 */
  function drawSheetId(rand, seen) {
    var r = typeof rand === 'function' ? rand : Math.random;
    for (var k = 0; k < 50; k++) {
      var s = 's';
      for (var i = 0; i < 6; i++) s += Math.min(35, Math.floor(r() * 36)).toString(36);
      if (!seen || !seen[s]) return s;
    }
    return 's' + Date.now().toString(36);
  }

  /* 시트 한 장 만들기 — 판을 주지 않으면 개수대로 새로 섞습니다 */
  function createDrawSheet(opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    var d = normalizeDraw(opts);
    if (!d.board) {
      d.board = makeDrawBoard(d.counts, opts.rng);
      d.open = '';
      while (d.open.length < d.board.length) d.open += '0';
      d.ev = { i: 0, r: 0, at: 0 };
    }
    return {
      id: drawSheetIdOf(opts.id) || drawSheetId(opts.rng),
      title: normalizeDrawSheetTitle(opts.title, opts.index),
      theme: d.theme,
      names: d.names,
      counts: d.counts,
      board: d.board,
      open: d.open,
      ev: d.ev
    };
  }

  /* 저장·방에서 받은 시트 → 믿을 수 있는 모양으로 */
  function normalizeDrawSheet(raw, i) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var d = normalizeDraw(raw);
    return {
      id: drawSheetIdOf(raw.id || raw.sheetId),
      title: normalizeDrawSheetTitle(raw.title || raw.sheetTitle, i),
      theme: d.theme,
      names: d.names,
      counts: d.counts,
      board: d.board,
      open: d.open,
      ev: d.ev
    };
  }

  /* 시트 목록 → 최대 10장 · id 중복 없음 */
  function normalizeDrawSheetList(list, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    var arr = Array.isArray(list) ? list.slice(0, DRAW.SHEET_MAX) : [];
    var out = [], seen = {};
    for (var i = 0; i < arr.length; i++) {
      var sh = normalizeDrawSheet(arr[i], i);
      if (!sh.id || seen[sh.id]) sh.id = drawSheetId(opts.rng, seen);
      seen[sh.id] = 1;
      out.push(sh);
    }
    return out;
  }

  /* 저장값(또는 예전 cp_draw_v1 한 장) → { v:2, activeId, sheets } */
  function normalizeDrawStore(raw, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    raw = (raw && typeof raw === 'object') ? raw : {};
    var list = Array.isArray(raw.sheets) ? raw.sheets : null;
    /* 예전 저장값: 판 한 장이 그대로 들어 있습니다 */
    if (!list && (raw.board !== undefined || raw.names || raw.counts || raw.theme || raw.title)) list = [raw];
    if (!list || !list.length) list = [{}];
    var sheets = normalizeDrawSheetList(list, opts);
    if (!sheets.length) sheets = [createDrawSheet({ index: 0, rng: opts.rng })];
    /* 예전 판을 옮겨 올 때 첫 시트 이름을 넘겨받을 수 있습니다 (예: '포인트 뽑기') */
    if (opts.firstTitle && !String((list[0] || {}).title || (list[0] || {}).sheetTitle || '').trim()) {
      sheets[0].title = normalizeDrawSheetTitle(opts.firstTitle, 0);
    }
    var activeId = drawSheetIdOf(raw.activeId);
    var hit = false;
    for (var k = 0; k < sheets.length; k++) if (sheets[k].id === activeId) hit = true;
    if (!hit) activeId = sheets[0].id;
    /* 시트마다 판이 비어 있으면 개수대로 새로 섞습니다 */
    for (var j = 0; j < sheets.length; j++) {
      if (!sheets[j].board) {
        sheets[j].board = makeDrawBoard(sheets[j].counts, opts.rng);
        sheets[j].open = '';
        while (sheets[j].open.length < sheets[j].board.length) sheets[j].open += '0';
        sheets[j].ev = { i: 0, r: 0, at: 0 };
      }
    }
    return { v: 2, activeId: activeId, sheets: sheets };
  }

  /* 지금 고른 시트 (없으면 첫 시트) */
  function drawStoreSheet(store, id) {
    var list = (store && Array.isArray(store.sheets)) ? store.sheets : [];
    var want = drawSheetIdOf(id);
    for (var i = 0; i < list.length; i++) if (list[i].id === want) return list[i];
    return list[0] || null;
  }

  /* 새 시트 추가 (가득 찼으면 null) — 새 시트가 곧바로 골라진 시트가 됩니다 */
  function drawStoreAdd(store, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    if (!store || !Array.isArray(store.sheets)) return null;
    if (store.sheets.length >= DRAW.SHEET_MAX) return null;
    var seen = {}, i;
    for (i = 0; i < store.sheets.length; i++) seen[store.sheets[i].id] = 1;
    var sh = createDrawSheet({
      id: opts.id || drawSheetId(opts.rng, seen),
      title: opts.title,
      index: store.sheets.length,
      theme: opts.theme,
      names: opts.names,
      counts: opts.counts,
      board: opts.board,
      open: opts.open,
      ev: opts.ev,
      rng: opts.rng
    });
    store.sheets.push(sh);
    store.v = 2;
    store.activeId = sh.id;
    return sh;
  }

  /* 시트 이름 바꾸기 */
  function drawStoreRename(store, id, title) {
    var sh = drawStoreSheet(store, id);
    if (!sh) return null;
    var idx = (store.sheets || []).indexOf(sh);
    sh.title = normalizeDrawSheetTitle(title, idx < 0 ? 0 : idx);
    return sh;
  }

  /* 시트 지우기 (마지막 한 장은 못 지움) */
  function drawStoreRemove(store, id) {
    var list = (store && Array.isArray(store.sheets)) ? store.sheets : [];
    if (list.length <= 1) return false;
    var want = drawSheetIdOf(id), idx = -1;
    for (var i = 0; i < list.length; i++) if (list[i].id === want) idx = i;
    if (idx < 0) return false;
    list.splice(idx, 1);
    if (store.activeId === want) store.activeId = list[Math.min(idx, list.length - 1)].id;
    return true;
  }

  /* 폰이 보낸 스냅샷(draw) → 이 기기의 시트 저장값 (시트 전체를 그대로 받아 옵니다) */
  function drawStoreFromSnapshot(d) {
    d = (d && typeof d === 'object') ? d : {};
    var act = normalizeDrawSheet({
      id: d.sheetId,
      title: d.sheetTitle,
      theme: d.theme,
      names: d.names,
      counts: d.counts,
      board: d.board,
      open: d.open,
      ev: d.ev
    }, 0);
    var list = Array.isArray(d.sheets) ? d.sheets.slice(0, DRAW.SHEET_MAX) : [];
    var hit = -1;
    if (act.id) {
      for (var i = 0; i < list.length; i++) if (drawSheetIdOf(list[i] && list[i].id) === act.id) hit = i;
      if (hit >= 0) list[hit] = act;
      else list.unshift(act);
      list = list.slice(0, DRAW.SHEET_MAX);
    }
    var store = normalizeDrawStore({ v: 2, activeId: act.id, sheets: list });
    return store;
  }

  /* 방에 올릴 뽑기 스냅샷 — 지금 시트의 판 + 시트 목록(다른 기기도 시트를 바꿀 수 있게) */
  function drawSnapshot(raw) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var d = normalizeDraw(raw);
    d.sheetId = drawSheetIdOf(raw.sheetId || raw.id);
    d.sheetTitle = normalizeDrawSheetTitle(raw.sheetTitle || raw.title);
    d.sheets = normalizeDrawSheetList(raw.sheets);
    return d;
  }

  /* 아직 뽑히지 않은 칸 수 (등급별 · 전체) + 등급별 전체 칸 수·뽑힌 칸 수
     판(board)에 실제로 들어 있는 칸을 기준으로 세므로 설정을 바꿔 아직 새 판을 만들지 않은 상태에서도 어긋나지 않습니다. */
  function drawRemaining(draw) {
    var d = normalizeDraw(draw);
    var rem = [], totals = [], picked = [], left = 0;
    for (var k = 0; k < DRAW.RANK_N; k++) { rem.push(0); totals.push(0); picked.push(0); }
    for (var i = 0; i < d.board.length; i++) {
      var r = Number(d.board.charAt(i)) || 0;
      if (!(r >= 0 && r < DRAW.RANK_N)) r = 0;
      totals[r]++;
      if (d.open.charAt(i) === '1') { picked[r]++; continue; }
      rem[r]++;
      left++;
    }
    return {
      ranks: rem, left: left, total: d.board.length,
      totals: totals, picked: picked, pickedAll: d.board.length - left
    };
  }

  /* =========================================================
   * 7-d. ⚡ 초능력 피구 (v23 · v24에서 카드 앞면·뒤집기 개편 · v25에서 사용/취소 2번째 터치 · v26에서 '더블 볼' 제거 · v27에서 '미사일' 제거 · v29에서 소각 목록 제거)
   *   · 초능력 카드 28장 — 1성 9장 · 2성 13장 · 3성 6장
   *     (2026-12-14 사용자 지시: '타임 스톱' 제외 · '금강불괴' = '30초간 우리 팀 무적' · '더블 볼'·'미사일' 제거)
   *   · 뽑기 가중치: 1성 50% · 2성 35% · 3성 15% (같은 성 안에서는 똑같은 확률)
   *   · 시트(팀) 여러 장 — 기본 '🔵 청팀'·'🔴 홍팀', 시트마다 손패가 완전히 따로
   *   · 손패 = [{ id, used, revealed }] — used=1 이면 '이번 손패에서 이미 사용(소각 연출)'
   *     revealed=1 이면 그리드 안에서 3D로 돌아 앞면(포켓몬 카드 스타일)이 펼쳐진 상태입니다.
   *     [↩️ 취소]하면 revealed=0 으로 다시 뒷면, [🔥 사용]하면 타이머 발동(시간제) 또는 즉시 소각.
   *   · v29 (2026-12-14 사용자 지시): 소각 목록(burned)과 '♻️ 덱 되살리기'를 없앴습니다.
   *     사용한 카드는 이번 손패에서만 회색('🔥 소각됨')으로 남고, [🃏 카드 뽑기]·[🔄 다시 뽑기]는
   *     **매번 28장 전체에서 무조건 새로 뽑습니다**(중복은 손패 안에서만 막습니다).
   * ======================================================= */
  var DODGE = {
    /* star = 성급(1~3) · skill = 카드에 적히는 효과 설명
       durationSec = 시간제 카드의 지속 시간(초) — 0 이면 누르는 즉시 소각.
       시간제 카드는 [사용]을 누르면 카드에 카운트다운이 돌고, 끝나면 종료음과 함께 자동 소각됩니다.
       2026-12-14 사용자 지시로 정한 카드 — '타임 스톱' 제외,
       '얼음!'·'눈송이'·'데스매치'·'벽생성'·'회전목마'·'감옥'·'공 추가'·'압수'·'마술사'·'왕의 운명'·'침범'·'무력화'·'땅볼'·'포박'·'투핸드'·'역전의 찬스'·'곱빼기'·'폭탄'·'기회'·'오리걸음'·'침묵' 추가,
       v26에서 '더블 볼', v27에서 '미사일'을 빼서 최종 28장 (1성 9 · 2성 13 · 3성 6) */
    CARDS: [
      { id: 'lefthand', name: '왼손잡이', star: 1, durationSec: 60, skill: '지정한 상대팀 1명은 1분간 왼손으로만 던져야 한다.' },
      { id: 'magnet', name: '자석', star: 1, durationSec: 60, skill: '상대팀이 1분간 벽 뒤로 붙는다. 양옆으로만 움직일 수 있다.' },
      { id: 'castle', name: '마법의성', star: 1, durationSec: 120, skill: '상대팀에게 2분간 성을 하나 추가한다.' },
      { id: 'snowflake', name: '눈송이', star: 1, durationSec: 10, skill: '상대팀 한 명 10초간 얼음' },
      { id: 'ball', name: '공 추가', star: 1, durationSec: 0, skill: '공 한 개를 우리 팀에 추가함' },
      { id: 'bounce', name: '땅볼', star: 1, durationSec: 60, skill: '1분간 공이 땅에 튕기고 맞아도 아웃이 된다' },
      { id: 'twohand', name: '투핸드', star: 1, durationSec: 60, skill: '상대팀은 1분간 양손으로만 던져야 한다' },
      { id: 'duckwalk', name: '오리걸음', star: 1, durationSec: 30, skill: '지정한 상대 1명, 30초간 오리걸음으로만 이동하기' },
      { id: 'silence', name: '침묵', star: 1, durationSec: 60, skill: '상대팀 1분간 말·소리 금지 (어기면 말한 사람 아웃!)' },
      { id: 'shield', name: '절대방패', star: 2, durationSec: 60, skill: '1분간 방패를 사용할 수 있다.' },
      { id: 'rescue', name: '구원', star: 2, durationSec: 0, skill: '팀 한 명을 살린다.' },
      { id: 'deathmatch', name: '데스매치', star: 3, durationSec: 0, skill: '상대팀 한 명을 지목해 우리 팀 한 명과 가위바위보를 해 진 사람 아웃' },
      { id: 'wall', name: '벽생성', star: 2, durationSec: 60, skill: '사각백 4개를 가져와 1분간 벽 생성 (위치 이동 가능, 들고 막기 금지)' },
      { id: 'carousel', name: '회전목마', star: 2, durationSec: 0, skill: '상대팀 코끼리코 10바퀴 돌고 시작' },
      { id: 'jail', name: '감옥', star: 2, durationSec: 30, skill: '상대팀 한 명을 가상의 감옥에 30초간 가둠' },
      { id: 'seizure', name: '압수', star: 2, durationSec: 0, skill: '상대팀이 가지고 있는 공을 우리 팀에게 전부 넘긴다' },
      { id: 'magician', name: '마술사', star: 2, durationSec: 30, skill: '상대팀을 30초간 개구리로 변신시킨다 (30초간 개구리점프하면서 다니기)' },
      { id: 'invade', name: '침범', star: 2, durationSec: 60, skill: '1분간 상대팀의 진영을 넘나들 수 있다 (단, 한 발로만 가능)' },
      { id: 'nullify', name: '무력화', star: 2, durationSec: 0, skill: '상대팀의 능력을 무력화 시킬 수 있다 (한 번만)' },
      { id: 'bind', name: '포박', star: 2, durationSec: 30, skill: '30초간 상대팀은 양발을 붙인 상태에서 움직여야 한다' },
      { id: 'comeback', name: '역전의 찬스', star: 2, durationSec: 0, skill: '공을 한 번 잡으면 전체 부활 (1회 사용)' },
      { id: 'bomb', name: '폭탄', star: 2, durationSec: 60, skill: '1분간 상대팀이 우리 팀 공을 잡으면 아웃' },
      { id: 'chance', name: '기회', star: 2, durationSec: 0, skill: '한 명 남았을 때 공을 5번 피하면 전체 부활' },
      { id: 'divine', name: '신의 구원', star: 3, durationSec: 0, skill: '아웃된 우리 팀 전원 부활!' },
      { id: 'ironbody', name: '금강불괴', star: 3, durationSec: 30, skill: '30초간 우리 팀 무적' },
      { id: 'ice', name: '얼음!', star: 3, durationSec: 10, skill: '10초간 상대팀 전체 얼음' },
      { id: 'king', name: '왕의 운명', star: 3, durationSec: 60, skill: '상대팀 중 한 명을 1분간 왕으로 지정해 그 왕이 맞을 경우 전체 아웃' },
      { id: 'double', name: '곱빼기', star: 3, durationSec: 0, skill: '공을 한 번 잡으면 두 명 부활함 (게임 끝날 때까지)' }
    ],
    /* 성급별 뽑기 가중치 (합 100) */
    STAR_WEIGHTS: [50, 35, 15],
    /* 한 번에 뽑는 카드 장수 */
    HAND_MIN: 1,
    HAND_MAX: 6,
    DEFAULT_HAND: 3,
    /* 시트(팀) — 최대 10장, 마지막 한 장은 지울 수 없음 */
    SHEET_MAX: 10,
    SHEET_TITLE_MAX: 12,
    NAMES: ['🔵 청팀', '🔴 홍팀'],
    /* ⏱ 피구 경기 타이머 (v30) — 기본 5분 · 직접 입력은 1초~60분 · 자주 쓰는 프리셋 */
    MATCH: {
      DEFAULT: 300,
      MIN: 1,
      MAX: 3600,
      PRESETS: [60, 180, 300, 600]
    }
  };
  DODGE.STARS = [1, 2, 3];
  DODGE.STAR_LABEL = { 1: '⭐️', 2: '⭐️⭐️', 3: '⭐️⭐️⭐️' };
  DODGE.ID = {};
  DODGE.CARDS.forEach(function (c) { DODGE.ID[c.id] = c; });

  function dodgeCard(id) { return DODGE.ID[String(id || '')] || null; }

  /* 성급 → 그 성급 카드 목록 */
  function dodgeCardsOfStar(star) {
    var s = Math.max(1, Math.min(3, Math.round(Number(star) || 1)));
    return DODGE.CARDS.filter(function (c) { return c.star === s; });
  }

  /* 카드 그림 경로 */
  function dodgeArt(id) { return 'img/dodge_' + String(id || '').replace(/[^a-z0-9_]/g, '') + '.webp'; }

  /* 성급 뽑기 — 남은 카드(exclude)를 빼고 가중치대로 성급을 고른 뒤 그 안에서 하나 */
  function pickDodgeCard(rand, exclude) {
    var r = typeof rand === 'function' ? rand : Math.random;
    var skip = {};
    (exclude || []).forEach(function (id) { skip[String(id)] = 1; });
    var pool = DODGE.CARDS.filter(function (c) { return !skip[c.id]; });
    if (!pool.length) return null;
    /* 남은 카드가 있는 성급만으로 가중치를 다시 나눕니다 */
    var buckets = [], total = 0;
    for (var s = 1; s <= 3; s++) {
      var list = pool.filter(function (c) { return c.star === s; });
      var w = DODGE.STAR_WEIGHTS[s - 1];
      if (!list.length) continue;
      buckets.push({ star: s, list: list, w: w });
      total += w;
    }
    if (!total) return pool[Math.floor(r() * pool.length)];
    var pick = r() * total, hit = buckets[buckets.length - 1];
    for (var i = 0; i < buckets.length; i++) {
      if (pick < buckets[i].w) { hit = buckets[i]; break; }
      pick -= buckets[i].w;
    }
    return hit.list[Math.min(hit.list.length - 1, Math.floor(r() * hit.list.length))] || null;
  }

  /* 카드 여러 장 뽑기 — 매번 28장 전체에서 뽑고, 같은 카드는 한 손패 안에서 두 번 나오지 않습니다
     (v29: 이미 사용한 카드도 다음 뽑기에서는 다시 나옵니다 — 제외 목록을 받지 않습니다) */
  function drawDodgeHand(count, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    var n = Math.round(Number(count));
    if (!isFinite(n)) n = DODGE.DEFAULT_HAND;
    n = Math.max(DODGE.HAND_MIN, Math.min(DODGE.HAND_MAX, n));
    var skip = (opts.exclude || []).slice();
    var hand = [];
    for (var i = 0; i < n; i++) {
      var c = pickDodgeCard(opts.rng, skip);
      if (!c) break;
      skip.push(c.id);
      hand.push({ id: c.id, used: 0 });
    }
    return hand;
  }

  /* 카드 한 장만 다시 뽑기 — 그 자리만 새 카드로 바꿉니다(뒷면 유지).
     v29: 28장 전체에서 뽑고, 손패의 다른 카드와만 겹치지 않게 합니다(사용한 카드도 다시 나옴). */
  function dodgeReplaceCard(hand, i, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    var list = normalizeDodgeHand(hand);
    var idx = Math.round(Number(i));
    if (!(idx >= 0 && idx < list.length)) return null;
    if (list[idx].used) return null;
    var skip = [];
    list.forEach(function (h, k) { if (k !== idx) skip.push(h.id); });
    var c = pickDodgeCard(opts.rng, skip);
    if (!c) return null;
    list[idx] = { id: c.id, used: 0, revealed: 0, startedAt: 0, endsAt: 0 };
    return { hand: list, card: c };
  }

  /* 시트 이름 — 빈 값이면 '🔵 청팀' · '🔴 홍팀' · '팀 3' */
  function normalizeDodgeTitle(v, i) {
    var s = String(v == null ? '' : v).replace(/[\r\n\t]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, DODGE.SHEET_TITLE_MAX);
    if (s) return s;
    var n = (typeof i === 'number' && i >= 0) ? Math.round(i) : 0;
    return DODGE.NAMES[n] || ('팀 ' + (n + 1));
  }

  function dodgeSheetIdOf(v) {
    return String(v == null ? '' : v).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 24);
  }

  function dodgeSheetId(rand, seen) {
    var r = typeof rand === 'function' ? rand : Math.random;
    for (var k = 0; k < 50; k++) {
      var s = 't';
      for (var i = 0; i < 6; i++) s += Math.min(35, Math.floor(r() * 36)).toString(36);
      if (!seen || !seen[s]) return s;
    }
    return 't' + Date.now().toString(36);
  }

  /* 손패 → 믿을 수 있는 모양 (없는 카드 id 는 버립니다) */
  function normalizeDodgeHand(list) {
    var arr = Array.isArray(list) ? list.slice(0, DODGE.HAND_MAX) : [];
    var out = [], seen = {};
    for (var i = 0; i < arr.length; i++) {
      var raw = arr[i];
      var id = String(raw && typeof raw === 'object' ? raw.id : raw).replace(/[^a-z0-9_]/g, '');
      if (!DODGE.ID[id] || seen[id]) continue;
      seen[id] = 1;
      var st = Math.round(Number(raw && raw.startedAt));
      var en = Math.round(Number(raw && raw.endsAt));
      /* v30: 경기 타이머 일시정지로 얼려 둔 카드 — paused · pausedLeftMs
         (끝나는 시각 endsAt 은 그대로 두고 남은 시간만 따로 기억합니다) */
      var pz = (raw && raw.paused) ? 1 : 0;
      var pl = Math.round(Number(raw && raw.pausedLeftMs));
      out.push({
        id: id,
        used: (raw && raw.used) ? 1 : 0,
        /* v24: 카드를 눌러 3D로 돌려 앞면을 펼친 상태(revealed)도 저장·연동합니다 */
        revealed: (raw && (raw.revealed || raw.open)) ? 1 : 0,
        /* v25: 앞면을 한 번 더 눌러 [🔥 사용]/[↩️ 취소]를 띄운 상태(acts)
           — 앞면이 공개된 카드에만 남습니다 (뒷면·소각 카드는 항상 0) */
        acts: (raw && raw.acts && (raw.revealed || raw.open) && !raw.used) ? 1 : 0,
        startedAt: (isFinite(st) && st > 0) ? st : 0,
        endsAt: (isFinite(en) && en > 0) ? en : 0,
        paused: (pz && isFinite(en) && en > 0 && !(raw && raw.used)) ? 1 : 0,
        pausedLeftMs: (pz && isFinite(pl) && pl > 0) ? pl : 0
      });
    }
    return out;
  }

  /* 시트 한 장 = { id, title, hand[{id,used}], drawCount } — v29에서 소각 목록(burned)은 없앴습니다.
     예전 저장값에 남은 burned 는 읽지 않고 조용히 버립니다.
     (v29: 소각된 카드 한 장만 되살리는 [♻️ 사용 취소]는 손패의 used 를 0 으로 돌리는 것으로 처리) */
  function normalizeDodgeSheet(raw, i) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var n = Math.round(Number(raw.drawCount));
    if (!isFinite(n)) n = DODGE.DEFAULT_HAND;
    n = Math.max(DODGE.HAND_MIN, Math.min(DODGE.HAND_MAX, n));
    return {
      id: dodgeSheetIdOf(raw.id || raw.sheetId),
      title: normalizeDodgeTitle(raw.title || raw.sheetTitle, i),
      drawCount: n,
      hand: normalizeDodgeHand(raw.hand)
    };
  }

  /* 저장·방에서 받은 시트 목록 → 최대 10장 · id 중복 없음 */
  function normalizeDodgeSheetList(list, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    var arr = Array.isArray(list) ? list.slice(0, DODGE.SHEET_MAX) : [];
    var out = [], seen = {};
    for (var i = 0; i < arr.length; i++) {
      var sh = normalizeDodgeSheet(arr[i], i);
      if (!sh.id || seen[sh.id]) sh.id = dodgeSheetId(opts.rng, seen);
      seen[sh.id] = 1;
      out.push(sh);
    }
    return out;
  }

  /* ⚔️ VS 보기(두 팀 한 화면): { on, a, b } — a·b 는 시트 id.
     시트가 2장 미만이거나 a·b 가 같은 시트면 켤 수 없습니다(on → 0). */
  function dodgeVsPair(raw, sheets) {
    var list = Array.isArray(sheets) ? sheets : [];
    var w = (raw && typeof raw === 'object') ? raw : {};
    var want = (w.on ? 1 : 0);
    var has = {};
    for (var i = 0; i < list.length; i++) has[dodgeSheetIdOf(list[i] && list[i].id)] = 1;
    var a = dodgeSheetIdOf(w.a), b = dodgeSheetIdOf(w.b);
    if (!has[a]) a = list[0] ? dodgeSheetIdOf(list[0].id) : '';
    if (!has[b] || b === a) {
      b = '';
      for (var j = 0; j < list.length; j++) {
        var id = dodgeSheetIdOf(list[j] && list[j].id);
        if (id && id !== a) { b = id; break; }
      }
    }
    if (!a || !b || a === b) return { on: 0, a: a || '', b: b || '' };
    return { on: want ? 1 : 0, a: a, b: b };
  }

  /* 기본 저장값: 청팀·홍팀 두 시트 */
  function defaultDodgeStore(opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    var sheets = [], seen = {};
    for (var i = 0; i < DODGE.NAMES.length; i++) {
      var sh = normalizeDodgeSheet({ title: DODGE.NAMES[i] }, i);
      sh.id = dodgeSheetId(opts.rng, seen);
      seen[sh.id] = 1;
      sheets.push(sh);
    }
    return {
      v: 1, activeId: sheets[0].id, sheets: sheets,
      vs: { on: 0, a: sheets[0].id, b: sheets[1].id }
    };
  }

  /* 저장값 → { v:1, activeId, sheets, vs } (시트가 하나도 없으면 청팀·홍팀으로 새로) */
  function normalizeDodgeStore(raw, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    raw = (raw && typeof raw === 'object') ? raw : {};
    var list = Array.isArray(raw.sheets) ? raw.sheets : null;
    if (!list || !list.length) return defaultDodgeStore(opts);
    var sheets = normalizeDodgeSheetList(list, opts);
    if (!sheets.length) return defaultDodgeStore(opts);
    var activeId = dodgeSheetIdOf(raw.activeId), hit = false;
    for (var k = 0; k < sheets.length; k++) if (sheets[k].id === activeId) hit = true;
    if (!hit) activeId = sheets[0].id;
    return { v: 1, activeId: activeId, sheets: sheets, vs: dodgeVsPair(raw.vs, sheets) };
  }

  function dodgeStoreSheet(store, id) {
    var list = (store && Array.isArray(store.sheets)) ? store.sheets : [];
    var want = dodgeSheetIdOf(id);
    for (var i = 0; i < list.length; i++) if (list[i].id === want) return list[i];
    return list[0] || null;
  }

  /* 새 시트 추가 — 새 시트가 곧바로 골라진 시트가 됩니다 */
  function dodgeStoreAdd(store, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    if (!store || !Array.isArray(store.sheets)) return null;
    if (store.sheets.length >= DODGE.SHEET_MAX) return null;
    var seen = {}, i;
    for (i = 0; i < store.sheets.length; i++) seen[store.sheets[i].id] = 1;
    var sh = normalizeDodgeSheet({
      id: opts.id || dodgeSheetId(opts.rng, seen),
      title: opts.title || normalizeDodgeTitle('', store.sheets.length),
      drawCount: opts.drawCount,
      hand: opts.hand
    }, store.sheets.length);
    store.sheets.push(sh);
    store.activeId = sh.id;
    return sh;
  }

  function dodgeStoreRename(store, id, title) {
    var sh = dodgeStoreSheet(store, id);
    if (!sh) return null;
    var idx = (store.sheets || []).indexOf(sh);
    sh.title = normalizeDodgeTitle(title, idx < 0 ? 0 : idx);
    return sh;
  }

  function dodgeStoreRemove(store, id) {
    var list = (store && Array.isArray(store.sheets)) ? store.sheets : [];
    if (list.length <= 1) return false;
    var want = dodgeSheetIdOf(id), idx = -1;
    for (var i = 0; i < list.length; i++) if (list[i].id === want) idx = i;
    if (idx < 0) return false;
    list.splice(idx, 1);
    if (store.activeId === want) store.activeId = list[Math.min(idx, list.length - 1)].id;
    return true;
  }

  /* =========================================================
   * ⏱ 피구 경기 타이머 (v30)
   *   · matchTimer = { v:1, durationSec, status:'idle'|'running'|'paused'|'ended', endsAt, pausedLeftMs, at }
   *     durationSec  = 정한 경기 제한시간(초)
   *     endsAt       = running 일 때 00:00 이 되는 절대 시각(ms) — 폰·PC가 같은 숫자를 봅니다
   *     pausedLeftMs = paused 일 때 얼려 둔 남은 시간(ms)
   *     at           = 마지막으로 상태를 바꾼 시각(ms) — 폰↔PC 중 누가 최신인지 가르는 값
   *   · status 가 'running' → 'paused' 로 멈출 때 발동 중인 카드의 남은 시간도 함께 얼립니다
   *     (pauseDodgeSheets / resumeDodgeSheets — 경기 타이머를 켜지 않고 카드만 쓸 때는 그대로 돕니다)
   * ======================================================= */
  function matchClampSec(v) {
    var n = Math.round(Number(v));
    if (!isFinite(n) || n <= 0) return DODGE.MATCH.DEFAULT;
    return Math.max(DODGE.MATCH.MIN, Math.min(DODGE.MATCH.MAX, n));
  }

  /* 저장값·방에서 받은 값 → 믿을 수 있는 모양 */
  function normalizeMatchTimer(raw) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var dur = matchClampSec(raw.durationSec);
    var status = String(raw.status || '');
    if (['idle', 'running', 'paused', 'ended'].indexOf(status) < 0) status = 'idle';
    var endsAt = Math.round(Number(raw.endsAt));
    if (!isFinite(endsAt) || endsAt < 0) endsAt = 0;
    var leftMs = Math.round(Number(raw.pausedLeftMs));
    if (!isFinite(leftMs) || leftMs < 0) leftMs = 0;
    leftMs = Math.min(leftMs, dur * 1000);
    var at = Math.round(Number(raw.at));
    at = (isFinite(at) && at > 0) ? at : 0;
    /* running 인데 끝나는 시각이 없으면 대기로 되돌립니다 */
    if (status === 'running' && !endsAt) status = 'idle';
    if (status === 'idle' || status === 'ended') { endsAt = 0; leftMs = 0; }
    return { v: 1, durationSec: dur, status: status, endsAt: endsAt, pausedLeftMs: leftMs, at: at };
  }

  /* 남은 시간(ms) — idle 이면 정한 제한시간, running 이면 endsAt 까지, paused 면 얼린 값, ended 면 0 */
  function matchLeftMs(m, now) {
    var t = normalizeMatchTimer(m);
    var n = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    if (t.status === 'ended') return 0;
    if (t.status === 'running') return Math.max(0, t.endsAt - n);
    if (t.status === 'paused') return Math.max(0, Math.min(t.durationSec * 1000, t.pausedLeftMs));
    return t.durationSec * 1000;
  }

  /* ▶ 시작 / ▶ 계속 — paused 면 얼려 둔 시간부터, ended 면 제한시간 처음부터 다시 */
  function matchStart(m, now) {
    var t = normalizeMatchTimer(m);
    var n = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    if (t.status === 'running') return t;
    var left = matchLeftMs(t, n);
    if (left <= 0) left = t.durationSec * 1000;
    return { v: 1, durationSec: t.durationSec, status: 'running', endsAt: n + left, pausedLeftMs: 0, at: n };
  }

  /* ⏸ 일시정지 — running 일 때만 (그 밖에는 그대로) */
  function matchPause(m, now) {
    var t = normalizeMatchTimer(m);
    var n = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    if (t.status !== 'running') return t;
    return { v: 1, durationSec: t.durationSec, status: 'paused', endsAt: 0, pausedLeftMs: Math.max(0, t.endsAt - n), at: n };
  }

  /* ↺ 초기화 — 정한 제한시간은 그대로 두고 대기로 */
  function matchReset(m, now) {
    var t = normalizeMatchTimer(m);
    var n = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    return { v: 1, durationSec: t.durationSec, status: 'idle', endsAt: 0, pausedLeftMs: 0, at: n };
  }

  /* 경기 시간이 다 됐는지 — running 이 00:00 을 지나면 'ended' (종료음·토스트는 화면 쪽에서) */
  function matchTick(m, now) {
    var t = normalizeMatchTimer(m);
    var n = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    if (t.status !== 'running' || t.endsAt > n) return t;
    return { v: 1, durationSec: t.durationSec, status: 'ended', endsAt: 0, pausedLeftMs: 0, at: n };
  }

  /* 'M:SS' — 경기 타이머 표시(00:00 ~ 59:59) */
  function matchClockText(ms) {
    var sec = Math.max(0, Math.ceil((Number(ms) || 0) / 1000));
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
  }

  /* 'M:SS' 문자열·(분, 초) → 초 (직접 입력용) */
  function parseMatchClock(text) {
    var s = String(text == null ? '' : text).replace(/[^0-9:]/g, '');
    if (!s) return 0;
    var parts = s.split(':');
    var m = Math.round(Number(parts[0]) || 0);
    var sec = Math.round(Number(parts[1]) || 0);
    if (parts.length < 2) { m = 0; sec = Math.round(Number(parts[0]) || 0); }
    return Math.max(0, Math.min(DODGE.MATCH.MAX, m * 60 + sec));
  }

  /* 발동 중인 손패의 남은 시간을 그 자리에서 얼립니다 (경기 타이머가 running → paused 될 때)
     · 남은 시간이 이미 0인 카드는 그대로 두어 정상적으로 소각되게 합니다
     · 돌려주는 값 = 얼린 카드 수 */
  function pauseDodgeHand(hand, now) {
    var t = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    var n = 0;
    (Array.isArray(hand) ? hand : []).forEach(function (h) {
      if (!h || h.used || !h.endsAt || h.paused) return;
      var left = Math.max(0, h.endsAt - t);
      if (left <= 0) return;
      h.paused = 1;
      h.pausedLeftMs = left;
      n++;
    });
    return n;
  }

  /* 얼려 둔 카드를 그 남은 시간부터 다시 — 끝나는 시각만 now 기준으로 옮기고 전체 길이는 그대로 */
  function resumeDodgeHand(hand, now) {
    var t = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    var n = 0;
    (Array.isArray(hand) ? hand : []).forEach(function (h) {
      if (!h || !h.paused) return;
      var left = Math.max(0, Number(h.pausedLeftMs) || 0);
      var total = Math.max(1000, (h.endsAt || 0) - (h.startedAt || 0));
      h.paused = 0;
      h.pausedLeftMs = 0;
      if (left > 0) { h.endsAt = t + left; h.startedAt = h.endsAt - total; }
      n++;
    });
    return n;
  }

  /* 시트 목록 전체(모든 팀)에 적용 — VS 보기의 두 팀 카드도 함께 멈춥니다 */
  function pauseDodgeSheets(sheets, now) {
    var n = 0;
    (Array.isArray(sheets) ? sheets : []).forEach(function (sh) {
      n += pauseDodgeHand(sh && sh.hand, now);
    });
    return n;
  }

  function resumeDodgeSheets(sheets, now) {
    var n = 0;
    (Array.isArray(sheets) ? sheets : []).forEach(function (sh) {
      n += resumeDodgeHand(sh && sh.hand, now);
    });
    return n;
  }

  function dodgeAnyPaused(sheets) {
    var list = Array.isArray(sheets) ? sheets : [];
    for (var i = 0; i < list.length; i++) {
      var hand = (list[i] && list[i].hand) || [];
      for (var k = 0; k < hand.length; k++) if (hand[k] && hand[k].paused) return true;
    }
    return false;
  }

  /* 시간제 카드 지속 시간(초) — 0 이면 즉시 소각 카드 */
  function dodgeDuration(id) {
    var c = dodgeCard(id);
    var n = Math.round(Number(c && c.durationSec));
    return (isFinite(n) && n > 0) ? n : 0;
  }

  /* 발동 중인 카드의 남은 시간 — startedAt·endsAt(절대 시각)으로 계산해
     폰과 PC가 같은 순간에 같은 숫자를 봅니다. */
  function dodgeLeft(entry, now) {
    if (!entry || entry.used || !entry.endsAt) return null;
    var t = (typeof now === 'number' && isFinite(now)) ? now : Date.now();
    var total = Math.max(1, entry.endsAt - (entry.startedAt || 0));
    /* v30: 경기 타이머가 일시정지되면 카드도 그 자리에 얼립니다(paused · pausedLeftMs) */
    var paused = !!entry.paused && !entry.used;
    var leftMs = paused
      ? Math.max(0, Math.min(total, Number(entry.pausedLeftMs) || 0))
      : Math.max(0, entry.endsAt - t);
    return {
      leftMs: leftMs,
      left: Math.ceil(leftMs / 1000),
      totalSec: Math.round(total / 1000),
      pct: Math.max(0, Math.min(1, leftMs / total)),
      expired: leftMs <= 0,
      active: leftMs > 0,
      paused: paused
    };
  }

  /* 방에 올릴 스냅샷 — 시트 전체 + 화면 연출(ev) */
  function dodgeSnapshot(raw) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var d = normalizeDodgeSheet(raw, 0);
    var ev = (raw.ev && typeof raw.ev === 'object') ? raw.ev : {};
    var kind = String(ev.kind || '');
    if (['deal', 'flip', 'use', 'cancel', 'reveal', 'hide', 'actions', 'start', 'burn', 'reroll', 'revive'].indexOf(kind) < 0) kind = '';
    var at = Number(ev.at);
    var idx = Math.round(Number(ev.i));
    d.sheetId = d.id;
    d.sheetTitle = d.title;
    d.sheets = normalizeDodgeSheetList(raw.sheets);
    /* v28: ⚔️ VS 보기 상태(두 팀)도 함께 보냅니다 */
    d.vs = dodgeVsPair(raw.vs, d.sheets);
    /* v30: ⏱ 피구 경기 타이머 + 카드 일시정지 상태도 함께 (폰↔PC 100% 동일) */
    d.matchTimer = normalizeMatchTimer(raw.matchTimer);
    d.ev = {
      kind: kind,
      i: (isFinite(idx) && idx >= 0 && idx < DODGE.HAND_MAX) ? idx : 0,
      at: (isFinite(at) && at > 0) ? Math.round(at) : 0,
      /* v28: 연출이 어느 팀 시트에서 났는지 (VS 보기에서 두 팀을 같이 그리므로) */
      sheet: dodgeSheetIdOf(ev.sheet)
    };
    return d;
  }

  /* 폰이 보낸 스냅샷 → 이 기기의 시트 저장값 (시트 전체를 그대로 받아 옵니다) */
  function dodgeStoreFromSnapshot(d) {
    d = (d && typeof d === 'object') ? d : {};
    var act = normalizeDodgeSheet({
      id: d.sheetId, title: d.sheetTitle, drawCount: d.drawCount, hand: d.hand
    }, 0);
    var list = Array.isArray(d.sheets) ? d.sheets.slice(0, DODGE.SHEET_MAX) : [];
    var hit = -1;
    if (act.id) {
      for (var i = 0; i < list.length; i++) if (dodgeSheetIdOf(list[i] && list[i].id) === act.id) hit = i;
      if (hit >= 0) list[hit] = act;
      else list.unshift(act);
      list = list.slice(0, DODGE.SHEET_MAX);
    }
    return normalizeDodgeStore({ v: 1, activeId: act.id, sheets: list, vs: d.vs });
  }

  /* 지금 화면 상태 → 방에 올릴 스냅샷 */
  function buildSyncState(src, senderId, ts) {
    src = src || {};
    var t = src.tabata || {};
    var d = src.dice || {};
    var view = SYNC.VIEWS.indexOf(src.view) >= 0 ? src.view : 'play';
    var elapsed = Number(t.elapsed);
    var offset = Number(t.offset);
    var diceVal = Math.round(Number(d.value));
    var diceAt = Number(d.at);
    var diceMin = Math.round(Number(d.min));
    var diceMax = Math.round(Number(d.max));
    if (!isFinite(diceMin) || diceMin < 1 || diceMin > 99) diceMin = 1;
    if (!isFinite(diceMax) || diceMax < 1 || diceMax > 99) diceMax = 6;
    if (diceMax < diceMin) diceMax = diceMin;
    return {
      v: 1,
      view: view,
      mode: src.mode === 'rope' ? 'rope' : 'circuit',
      count: clampCount(src.count),
      difficulty: normalizeDifficulty(src.difficulty),
      cards: (src.cards || []).map(syncCard).filter(function (c) { return !!c; }).slice(0, CARD_MAX),
      queue: (src.queue || []).map(syncQueueItem).filter(function (e) { return !!e; }).slice(0, CARD_MAX),
      tabata: {
        workout: tabataClamp(t.workout, TABATA.workout),
        rest: tabataClamp(t.rest, TABATA.rest),
        rounds: tabataClamp(t.rounds, TABATA.rounds),
        display: normalizeTabataView(t.display),
        running: !!t.running,
        paused: !!t.paused,
        done: !!t.done,
        elapsed: isFinite(elapsed) && elapsed > 0 ? Math.round(elapsed * 10) / 10 : 0,
        songId: String(t.songId || '').replace(/[^A-Za-z0-9_-]/g, ''),
        offset: isFinite(offset) && offset > 0 ? Math.round(offset * 10) / 10 : 0
      },
      /* 🎲 주사위: 나온 숫자(1~99) · 숫자 범위(min~max)와 굴린 시각 — 폰에서 굴리면 PC도 같이 굴러갑니다 */
      dice: {
        value: isFinite(diceVal) && diceVal >= 1 && diceVal <= 99 ? diceVal : 0,
        min: diceMin,
        max: diceMax,
        at: isFinite(diceAt) && diceAt > 0 ? Math.round(diceAt) : 0,
        rolling: !!d.rolling
      },
      /* 🧰 도구: 지금 열어 둔 도구('dice' 주사위 / 'draw' 추억의 뽑기 / 'dodge' 초능력 피구) */
      tool: src.tool === 'draw' ? 'draw' : (src.tool === 'dodge' ? 'dodge' : 'dice'),
      /* 🎟️ 추억의 뽑기판: 테마 · 상품 이름·개수 · 칸 배열 · 뽑힌 칸 · 마지막 당첨
         · v21: 지금 고른 시트(sheetId·sheetTitle)와 시트 목록 전체(sheets) */
      draw: drawSnapshot(src.draw),
      /* ⚡ 초능력 피구: 지금 팀 시트의 손패 + 시트 목록 전체 + 마지막 연출(ev) */
      dodge: dodgeSnapshot(src.dodge),
      senderId: String(senderId || ''),
      updatedAt: Math.max(0, Math.round(Number(ts) || 0))
    };
  }

  /* 방에서 받은 스냅샷 → 믿을 수 있는 모양으로 */
  function normalizeSyncState(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var b = buildSyncState({
      view: raw.view,
      mode: raw.mode,
      count: raw.count,
      difficulty: raw.difficulty,
      cards: Array.isArray(raw.cards) ? raw.cards : [],
      queue: Array.isArray(raw.queue) ? raw.queue : [],
      tabata: raw.tabata || {},
      dice: raw.dice || {},
      tool: raw.tool,
      draw: raw.draw || {},
      dodge: raw.dodge || {}
    }, raw.senderId, raw.updatedAt);
    b.raw = raw;
    return b;
  }

  /* 내가 보낸 것이 돌아온 메아리(echo)인지 · 이미 반영한 옛 상태인지 */
  function shouldApplyRemote(remote, senderId, lastAt) {
    if (!remote || typeof remote !== 'object') return false;
    if (senderId && remote.senderId && String(remote.senderId) === String(senderId)) return false;
    var ts = Number(remote.updatedAt) || 0;
    var last = Number(lastAt) || 0;
    if (ts && last && ts < last - 200) return false;
    return true;
  }

  /* =========================================================
   * 8. 📝 단어 게임 (v31) — 주제(과일·동물·물건) × 난이도(쉬움·보통·어려움)
   *    · 단어마다 그림(이모지) · 글자수 · 구름 힌트 4개
   *    · 순수 로직: 문제 뽑기 · 팀 점수 · 공동 등수 · 등수 변동 · 제한시간
   * ======================================================= */
  var WORD_TOPICS = [
    { id: 'fruit', label: '과일', emoji: '🍎' },
    { id: 'animal', label: '동물', emoji: '🐾' },
    { id: 'thing', label: '물건', emoji: '🎒' }
  ];
  var WORD_RANDOM = { id: 'random', label: '랜덤', emoji: '🎲' };
  var WORD_DIFFS = [
    { id: 'easy', label: '쉬움', emoji: '🌱' },
    { id: 'normal', label: '보통', emoji: '⭐' },
    { id: 'hard', label: '어려움', emoji: '🔥' }
  ];
  var WORD_COUNT_MIN = 3, WORD_COUNT_MAX = 30, WORD_COUNT_DEFAULT = 10;
  var WORD_TEAM_MIN = 1, WORD_TEAM_MAX = 8, WORD_TEAM_NAME_MAX = 12;
  var WORD_TIME_MIN_SEC = 0, WORD_TIME_MAX_SEC = 600, WORD_TIME_DEFAULT_SEC = 60;
  var WORD_SCORE_MAX = 999;
  var WORD_ITEMS = [
    { id: "fruit-easy-1", topic: "fruit", diff: "easy", word: "사과", emoji: "🍎", hints: ["빨갛다", "아삭아삭", "휴대폰 로고", "백설공주가 먹어요"] },
    { id: "fruit-easy-2", topic: "fruit", diff: "easy", word: "바나나", emoji: "🍌", hints: ["노랗다", "길쭉길쭉", "원숭이가 좋아해요", "껍질을 벗겨 먹어요"] },
    { id: "fruit-easy-3", topic: "fruit", diff: "easy", word: "포도", emoji: "🍇", hints: ["보라색", "한 송이", "알알이 동그랗다", "와인의 재료"] },
    { id: "fruit-easy-4", topic: "fruit", diff: "easy", word: "수박", emoji: "🍉", hints: ["초록 줄무늬", "여름 대표 과일", "빨간 속살", "씨가 많아요"] },
    { id: "fruit-easy-5", topic: "fruit", diff: "easy", word: "딸기", emoji: "🍓", hints: ["빨간 점박이", "초록 모자", "새콤달콤", "케이크 위에"] },
    { id: "fruit-easy-6", topic: "fruit", diff: "easy", word: "귤", emoji: "🍊", hints: ["겨울 과일", "주황색", "껍질이 잘 벗겨져요", "제주도 특산"] },
    { id: "fruit-easy-7", topic: "fruit", diff: "easy", word: "배", emoji: "🍐", hints: ["노란색", "시원한 과즙", "추석 선물", "물방울 모양"] },
    { id: "fruit-easy-8", topic: "fruit", diff: "easy", word: "복숭아", emoji: "🍑", hints: ["분홍색", "솜털이 있어요", "달콤한 냄새", "엉덩이 닮았어요"] },
    { id: "fruit-easy-9", topic: "fruit", diff: "easy", word: "체리", emoji: "🍒", hints: ["빨간 작은 알", "두 알이 한 쌍", "꼭지가 길어요", "케이크 장식"] },
    { id: "fruit-easy-10", topic: "fruit", diff: "easy", word: "레몬", emoji: "🍋", hints: ["노랗고 신맛", "신 얼굴 만들기", "물에 넣어 마셔요", "새콤 폭발"] },
    { id: "fruit-easy-11", topic: "fruit", diff: "easy", word: "참외", emoji: "🍈", hints: ["노란 껍질", "달콤한 향", "여름 과일", "씨가 가득"] },
    { id: "fruit-easy-12", topic: "fruit", diff: "easy", word: "토마토", emoji: "🍅", hints: ["빨갛고 동그래요", "채소 같지만 과일", "케첩 재료", "주스로도 마셔요"] },
    { id: "fruit-easy-13", topic: "fruit", diff: "easy", word: "멜론", emoji: "🍈", hints: ["엷은 초록색", "달달한 냄새", "여름 철", "껍질이 딱딱해요"] },
    { id: "fruit-easy-14", topic: "fruit", diff: "easy", word: "밤", emoji: "🌰", hints: ["갈색 알맹이", "가시가 감싸요", "가을 간식으로 먹어요", "가을 산에서"] },
    { id: "fruit-easy-15", topic: "fruit", diff: "easy", word: "파인애플", emoji: "🍍", hints: ["남쪽 나라 과일", "까칠한 껍질", "노란 알맹이", "왕관을 닮은 잎"] },
    { id: "fruit-easy-16", topic: "fruit", diff: "easy", word: "오렌지", emoji: "🍊", hints: ["주황색", "새콤달콤", "비타민C 가득", "주스로 인기"] },
    { id: "fruit-normal-1", topic: "fruit", diff: "normal", word: "풋사과", emoji: "🍏", hints: ["초록빛", "새콤 달콤", "아직 덜 익었어요", "신맛이 강해요"] },
    { id: "fruit-normal-2", topic: "fruit", diff: "normal", word: "키위", emoji: "🥝", hints: ["갈색 솜털", "초록 속살", "새콤달콤", "뉴질랜드 대표"] },
    { id: "fruit-normal-3", topic: "fruit", diff: "normal", word: "망고", emoji: "🥭", hints: ["열대 과일", "노란 주황", "달콤 끝판왕", "빙수 토핑"] },
    { id: "fruit-normal-4", topic: "fruit", diff: "normal", word: "블루베리", emoji: "🫐", hints: ["작고 파래요", "생크림 위에", "눈에 좋아요", "냉동실 상주"] },
    { id: "fruit-normal-5", topic: "fruit", diff: "normal", word: "코코넛", emoji: "🥥", hints: ["갈색 야자 열매", "하얀 속", "시원한 물", "섬나라 대표"] },
    { id: "fruit-normal-6", topic: "fruit", diff: "normal", word: "아보카도", emoji: "🥑", hints: ["초록 과육", "버터 같은 식감", "토스트 위에", "건강식 대표"] },
    { id: "fruit-normal-7", topic: "fruit", diff: "normal", word: "방울토마토", emoji: "🍅", hints: ["작고 빨갛다", "한입에 쏙", "샐러드 단골", "동글동글"] },
    { id: "fruit-normal-8", topic: "fruit", diff: "normal", word: "올리브", emoji: "🫒", hints: ["초록 알맹이", "피자 위에", "기름을 짜요", "지중해"] },
    { id: "fruit-normal-9", topic: "fruit", diff: "normal", word: "한라봉", emoji: "🍊", hints: ["튀어나온 꼭지", "제주 특산", "달콤 주황", "껍질이 잘 벗겨짐"] },
    { id: "fruit-normal-10", topic: "fruit", diff: "normal", word: "자몽", emoji: "🍊", hints: ["씁쓸한 맛", "분홍빛 속", "다이어트 과일", "아침 식단"] },
    { id: "fruit-normal-11", topic: "fruit", diff: "normal", word: "라임", emoji: "🍋", hints: ["작고 초록", "신맛", "소다에 넣어요", "레몬 친구"] },
    { id: "fruit-normal-12", topic: "fruit", diff: "normal", word: "앵두", emoji: "🍒", hints: ["작고 빨개요", "나무 열매", "봄에 열려요", "입에 쏙"] },
    { id: "fruit-normal-13", topic: "fruit", diff: "normal", word: "청포도", emoji: "🍇", hints: ["초록빛 송이", "새콤달콤", "알이 동그래요", "반짝이는 품종"] },
    { id: "fruit-normal-14", topic: "fruit", diff: "normal", word: "거봉", emoji: "🍇", hints: ["큼직한 알", "보라색", "한입 가득", "알이 굵은 품종"] },
    { id: "fruit-normal-15", topic: "fruit", diff: "normal", word: "산딸기", emoji: "🍓", hints: ["산에서 나요", "빨간 알갱이", "새콤한 맛", "잼으로"] },
    { id: "fruit-normal-16", topic: "fruit", diff: "normal", word: "천도복숭아", emoji: "🍑", hints: ["겉이 매끄러워요", "분홍 노랑", "달콤하다", "여름 철"] },
    { id: "fruit-hard-1", topic: "fruit", diff: "hard", word: "샤인머스캣", emoji: "🍇", hints: ["반짝이는 알", "커다란 초록 알", "최신 인기 품종", "향긋한 달콤"] },
    { id: "fruit-hard-2", topic: "fruit", diff: "hard", word: "참다래", emoji: "🥝", hints: ["우리말 이름", "갈색 털", "초록 살", "키위의 다른 말"] },
    { id: "fruit-hard-3", topic: "fruit", diff: "hard", word: "야자", emoji: "🥥", hints: ["열대 나무", "단단한 열매", "시원한 물", "섬나라"] },
    { id: "fruit-hard-4", topic: "fruit", diff: "hard", word: "황도", emoji: "🍑", hints: ["노란 빛깔", "단단한 살", "통조림 단골", "여름 제철"] },
    { id: "fruit-hard-5", topic: "fruit", diff: "hard", word: "백도", emoji: "🍑", hints: ["하얀 살", "부드러운 식감", "분홍빛", "여름 제철"] },
    { id: "fruit-hard-6", topic: "fruit", diff: "hard", word: "버찌", emoji: "🍒", hints: ["야생 벚나무", "작고 시큼", "검붉은 색", "새들이 좋아해요"] },
    { id: "fruit-hard-7", topic: "fruit", diff: "hard", word: "아오리", emoji: "🍏", hints: ["초록빛", "여름에 나와요", "새콤한 맛", "국내산 품종"] },
    { id: "fruit-hard-8", topic: "fruit", diff: "hard", word: "천혜향", emoji: "🍊", hints: ["제주 명품", "꼭지가 볼록", "달콤한 향", "한라봉의 친척"] },
    { id: "fruit-hard-9", topic: "fruit", diff: "hard", word: "레드향", emoji: "🍊", hints: ["붉은빛", "꼭지가 볼록", "달콤 새콤", "제주 특산"] },
    { id: "fruit-hard-10", topic: "fruit", diff: "hard", word: "감귤", emoji: "🍊", hints: ["제주 대표", "작은 주황", "겨울 간식", "껍질이 잘 벗겨져요"] },
    { id: "fruit-hard-11", topic: "fruit", diff: "hard", word: "금귤", emoji: "🍊", hints: ["아주 작아요", "껍질째 먹어요", "반짝이는 노랑", "간식용 한입"] },
    { id: "fruit-hard-12", topic: "fruit", diff: "hard", word: "파파야", emoji: "🥭", hints: ["열대 과일", "주황빛 살", "검은 씨", "달콤한 맛"] },
    { id: "fruit-hard-13", topic: "fruit", diff: "hard", word: "복분자", emoji: "🫐", hints: ["검은 열매", "술의 재료", "산딸기 친척", "새콤달콤"] },
    { id: "fruit-hard-14", topic: "fruit", diff: "hard", word: "오디", emoji: "🫐", hints: ["뽕나무 열매", "검붉은 색", "손이 보라색", "5월 간식"] },
    { id: "fruit-hard-15", topic: "fruit", diff: "hard", word: "머루", emoji: "🍇", hints: ["산포도", "작은 보라 알", "깊은 산속", "새콤한 맛"] },
    { id: "fruit-hard-16", topic: "fruit", diff: "hard", word: "다래", emoji: "🥝", hints: ["산에서 나요", "갈색 껍질", "초록 속", "키위 사촌"] },
    { id: "animal-easy-1", topic: "animal", diff: "easy", word: "강아지", emoji: "🐶", hints: ["멍멍", "사람을 잘 따라요", "꼬리를 흔들어요", "귀여운 반려동물"] },
    { id: "animal-easy-2", topic: "animal", diff: "easy", word: "고양이", emoji: "🐱", hints: ["야옹", "쥐를 잡아요", "사뭇 도도해요", "낮잠 좋아"] },
    { id: "animal-easy-3", topic: "animal", diff: "easy", word: "토끼", emoji: "🐰", hints: ["긴 귀", "깡충깡충", "당근을 좋아해요", "빠른 발"] },
    { id: "animal-easy-4", topic: "animal", diff: "easy", word: "곰", emoji: "🐻", hints: ["크고 뚱뚱", "꿀을 좋아해요", "겨울잠", "동화 속 주인공"] },
    { id: "animal-easy-5", topic: "animal", diff: "easy", word: "판다", emoji: "🐼", hints: ["흑백 얼굴", "대나무를 먹어요", "중국 대표", "느긋해요"] },
    { id: "animal-easy-6", topic: "animal", diff: "easy", word: "여우", emoji: "🦊", hints: ["영리해요", "꼬리가 부슬부슬", "주황빛", "동화 속 꾀꾼"] },
    { id: "animal-easy-7", topic: "animal", diff: "easy", word: "돼지", emoji: "🐷", hints: ["꿀꿀", "뚱뚱해요", "코가 커요", "동물농장"] },
    { id: "animal-easy-8", topic: "animal", diff: "easy", word: "소", emoji: "🐮", hints: ["음메", "우유를 줘요", "뿔이 있어요", "논밭 일꾼"] },
    { id: "animal-easy-9", topic: "animal", diff: "easy", word: "호랑이", emoji: "🐯", hints: ["산의 왕", "줄무늬", "용맹한 동물", "옛이야기 산신령"] },
    { id: "animal-easy-10", topic: "animal", diff: "easy", word: "사자", emoji: "🦁", hints: ["갈기가 멋져요", "백수의 왕", "큰 포효", "초원 대장"] },
    { id: "animal-easy-11", topic: "animal", diff: "easy", word: "코끼리", emoji: "🐘", hints: ["긴 코", "큰 귀", "아프리카", "몸집 최고"] },
    { id: "animal-easy-12", topic: "animal", diff: "easy", word: "원숭이", emoji: "🐵", hints: ["나무를 잘 타요", "바나나를 좋아해요", "긴 꼬리", "장난꾸러기"] },
    { id: "animal-easy-13", topic: "animal", diff: "easy", word: "닭", emoji: "🐔", hints: ["꼬끼오", "달걀을 낳아요", "볏이 빨개요", "아침 알람"] },
    { id: "animal-easy-14", topic: "animal", diff: "easy", word: "오리", emoji: "🦆", hints: ["꽥꽥", "헤엄을 잘 쳐요", "부리가 넓어요", "물갈퀴"] },
    { id: "animal-easy-15", topic: "animal", diff: "easy", word: "개구리", emoji: "🐸", hints: ["개굴개굴", "깡충 뛰어요", "연못 주인", "파리 잡이"] },
    { id: "animal-easy-16", topic: "animal", diff: "easy", word: "물고기", emoji: "🐟", hints: ["물속 주민", "비늘이 덮여", "지느러미", "낚시 대상"] },
    { id: "animal-easy-17", topic: "animal", diff: "easy", word: "쥐", emoji: "🐭", hints: ["찍찍", "작고 회색", "치즈를 좋아해요", "고양이가 무서워"] },
    { id: "animal-easy-18", topic: "animal", diff: "easy", word: "꿀벌", emoji: "🐝", hints: ["윙윙", "꽃에서 꿀을 모아요", "벌집", "침이 있어요"] },
    { id: "animal-normal-1", topic: "animal", diff: "normal", word: "기린", emoji: "🦒", hints: ["목이 아주 길어요", "아프리카", "높은 나뭇잎", "무늬가 예뻐요"] },
    { id: "animal-normal-2", topic: "animal", diff: "normal", word: "얼룩말", emoji: "🦓", hints: ["검은 줄무늬", "아프리카 초원", "무리 지어 살아요", "빠른 발"] },
    { id: "animal-normal-3", topic: "animal", diff: "normal", word: "펭귄", emoji: "🐧", hints: ["남극 대표", "뒤뚱뒤뚱", "헤엄 잘해요", "턱시도"] },
    { id: "animal-normal-4", topic: "animal", diff: "normal", word: "돌고래", emoji: "🐬", hints: ["바다의 천재", "지능 높음", "점프 묘기", "사람을 좋아해요"] },
    { id: "animal-normal-5", topic: "animal", diff: "normal", word: "상어", emoji: "🦈", hints: ["날카로운 이빨", "지느러미", "바다 포식자", "영화 죠스"] },
    { id: "animal-normal-6", topic: "animal", diff: "normal", word: "거북이", emoji: "🐢", hints: ["등껍질", "느릿느릿", "경주에서 이긴 느림보", "오래 살아요"] },
    { id: "animal-normal-7", topic: "animal", diff: "normal", word: "뱀", emoji: "🐍", hints: ["길쭉해요", "다리가 없어요", "혀를 날름", "겁나요"] },
    { id: "animal-normal-8", topic: "animal", diff: "normal", word: "사슴", emoji: "🦌", hints: ["뿔이 멋져요", "산타의 썰매", "숲속", "눈망울"] },
    { id: "animal-normal-9", topic: "animal", diff: "normal", word: "다람쥐", emoji: "🐿️", hints: ["도토리를 모아요", "나무 위", "부지런", "꼬리가 복슬"] },
    { id: "animal-normal-10", topic: "animal", diff: "normal", word: "부엉이", emoji: "🦉", hints: ["밤에 사냥", "눈이 크다", "고개를 돌려요", "지혜의 상징"] },
    { id: "animal-normal-11", topic: "animal", diff: "normal", word: "앵무새", emoji: "🦜", hints: ["말을 따라해요", "화려한 깃", "부리가 굽었어요", "열대 숲"] },
    { id: "animal-normal-12", topic: "animal", diff: "normal", word: "고릴라", emoji: "🦍", hints: ["영장류 최강", "큰 몸집", "가슴 두드리기", "정글"] },
    { id: "animal-normal-13", topic: "animal", diff: "normal", word: "낙타", emoji: "🐫", hints: ["사막의 탈것", "등에 혹", "물을 오래 참아요", "모래 위"] },
    { id: "animal-normal-14", topic: "animal", diff: "normal", word: "하마", emoji: "🦛", hints: ["입이 아주 커요", "아프리카", "물속에 잠겨", "땀은 분홍"] },
    { id: "animal-normal-15", topic: "animal", diff: "normal", word: "코뿔소", emoji: "🦏", hints: ["뿔이 하나", "두꺼운 피부", "큰 몸집", "초원"] },
    { id: "animal-normal-16", topic: "animal", diff: "normal", word: "게", emoji: "🦀", hints: ["단단한 껍질", "옆으로 걸어요", "바다 갑각류", "가위처럼 큰 발"] },
    { id: "animal-normal-17", topic: "animal", diff: "normal", word: "문어", emoji: "🐙", hints: ["다리가 여덟", "먹물", "바위틈", "흡반"] },
    { id: "animal-normal-18", topic: "animal", diff: "normal", word: "나비", emoji: "🦋", hints: ["꽃밭의 손님", "화려한 날개", "애벌레에서 변신", "봄"] },
    { id: "animal-hard-1", topic: "animal", diff: "hard", word: "카멜레온", emoji: "🦎", hints: ["색깔을 바꿔요", "나무 위 파충류", "긴 혀", "눈이 따로따로"] },
    { id: "animal-hard-2", topic: "animal", diff: "hard", word: "고슴도치", emoji: "🦔", hints: ["등에 가시", "공처럼 말아요", "밤에 활동", "사과를 나를까요"] },
    { id: "animal-hard-3", topic: "animal", diff: "hard", word: "너구리", emoji: "🦝", hints: ["검은 눈가면", "쓰레기통 뒤짐", "야행성", "꼬리 줄무늬"] },
    { id: "animal-hard-4", topic: "animal", diff: "hard", word: "비버", emoji: "🦫", hints: ["댐을 만들어요", "앞니가 튼튼", "나무를 갉아요", "강가 집"] },
    { id: "animal-hard-5", topic: "animal", diff: "hard", word: "오랑우탄", emoji: "🦧", hints: ["붉은 털", "긴 팔", "영장류", "보르네오"] },
    { id: "animal-hard-6", topic: "animal", diff: "hard", word: "독수리", emoji: "🦅", hints: ["높이 날아요", "날카로운 눈", "큰 날개", "산 위 사냥꾼"] },
    { id: "animal-hard-7", topic: "animal", diff: "hard", word: "백조", emoji: "🦢", hints: ["하얀 깃털", "호수의 우아함", "긴 목", "발레"] },
    { id: "animal-hard-8", topic: "animal", diff: "hard", word: "홍학", emoji: "🦩", hints: ["분홍색", "한 다리로 서요", "긴 목", "새우를 먹어요"] },
    { id: "animal-hard-9", topic: "animal", diff: "hard", word: "공작", emoji: "🦚", hints: ["화려한 꽁지", "부채처럼 펴요", "인도", "깃에 눈 모양"] },
    { id: "animal-hard-10", topic: "animal", diff: "hard", word: "전갈", emoji: "🦂", hints: ["집게발", "독침", "사막", "꼬리가 굽었어요"] },
    { id: "animal-hard-11", topic: "animal", diff: "hard", word: "거미", emoji: "🕷️", hints: ["다리가 여덟", "줄을 뽑아요", "먹이를 기다려요", "집을 짓는 실뽑기 왕"] },
    { id: "animal-hard-12", topic: "animal", diff: "hard", word: "오징어", emoji: "🦑", hints: ["먹물을 뿜어요", "다리가 열", "바다", "문어와 사촌"] },
    { id: "animal-hard-13", topic: "animal", diff: "hard", word: "지렁이", emoji: "🪱", hints: ["흙속", "꼬불꼬불", "비 온 뒤", "밭을 부드럽게"] },
    { id: "animal-hard-14", topic: "animal", diff: "hard", word: "무당벌레", emoji: "🐞", hints: ["빨간 날개", "검은 점박이", "진딧물 잡이", "이파리 위"] },
    { id: "animal-hard-15", topic: "animal", diff: "hard", word: "메뚜기", emoji: "🦗", hints: ["풀밭", "폴짝 뛰어요", "벼를 갉아요", "가을 소리"] },
    { id: "animal-hard-16", topic: "animal", diff: "hard", word: "악어", emoji: "🐊", hints: ["물속 매복", "날카로운 이빨", "가죽 가방", "초록 파충류"] },
    { id: "animal-hard-17", topic: "animal", diff: "hard", word: "수달", emoji: "🦦", hints: ["강의 천재", "배를 보이며 둥둥", "조개를 먹어요", "귀여운 수염"] },
    { id: "animal-hard-18", topic: "animal", diff: "hard", word: "티라노사우루스", emoji: "🦖", hints: ["최강 포식자", "큰 이빨", "작은 팔", "쥬라기 영화"] },
    { id: "thing-easy-1", topic: "thing", diff: "easy", word: "의자", emoji: "🪑", hints: ["앉는 곳", "다리가 네 개", "책상 짝꿍", "교실에"] },
    { id: "thing-easy-2", topic: "thing", diff: "easy", word: "침대", emoji: "🛏️", hints: ["잠자는 곳", "베개와 이불", "꿈나라", "하루 끝"] },
    { id: "thing-easy-3", topic: "thing", diff: "easy", word: "책", emoji: "📖", hints: ["글자가 가득", "읽는 것", "도서관", "지식 창고"] },
    { id: "thing-easy-4", topic: "thing", diff: "easy", word: "연필", emoji: "✏️", hints: ["글씨 쓰는 도구", "지우개 친구", "나무 몸", "깎아요"] },
    { id: "thing-easy-5", topic: "thing", diff: "easy", word: "가방", emoji: "🎒", hints: ["등에 메요", "책을 넣어요", "학교 필수", "지퍼"] },
    { id: "thing-easy-6", topic: "thing", diff: "easy", word: "시계", emoji: "⌚", hints: ["시간을 알려줘", "손목에", "째깍째깍", "바늘 세 개"] },
    { id: "thing-easy-7", topic: "thing", diff: "easy", word: "휴대폰", emoji: "📱", hints: ["손안의 기계", "영상과 전화", "게임도", "잠들기 전 필수"] },
    { id: "thing-easy-8", topic: "thing", diff: "easy", word: "자동차", emoji: "🚗", hints: ["네 바퀴", "도로를 달려요", "경적 소리", "운전대"] },
    { id: "thing-easy-9", topic: "thing", diff: "easy", word: "버스", emoji: "🚌", hints: ["정류장에 서요", "노란색", "사람들을 태워요", "큰 차"] },
    { id: "thing-easy-10", topic: "thing", diff: "easy", word: "자전거", emoji: "🚲", hints: ["두 바퀴", "페달을 밟아요", "핸들", "종을 딸랑"] },
    { id: "thing-easy-11", topic: "thing", diff: "easy", word: "비행기", emoji: "✈️", hints: ["하늘을 날아요", "날개가 있어요", "공항", "해외여행"] },
    { id: "thing-easy-12", topic: "thing", diff: "easy", word: "우산", emoji: "☂️", hints: ["비 올 때", "펼쳐요", "손잡이", "빗방울 막이"] },
    { id: "thing-easy-13", topic: "thing", diff: "easy", word: "안경", emoji: "👓", hints: ["눈에 써요", "두 렌즈", "눈이 나쁘면", "콧등에"] },
    { id: "thing-easy-14", topic: "thing", diff: "easy", word: "운동화", emoji: "👟", hints: ["발에 신어요", "끈 묶어요", "달리기", "도장에"] },
    { id: "thing-easy-15", topic: "thing", diff: "easy", word: "모자", emoji: "🧢", hints: ["머리에 써요", "챙이 있어요", "햇볕 가려요", "야구"] },
    { id: "thing-easy-16", topic: "thing", diff: "easy", word: "숟가락", emoji: "🥄", hints: ["밥 먹을 때", "국물 떠요", "밥상", "반짝 금속"] },
    { id: "thing-easy-17", topic: "thing", diff: "easy", word: "컵", emoji: "🥛", hints: ["물 담는 그릇", "손잡이", "마시는", "우유"] },
    { id: "thing-easy-18", topic: "thing", diff: "easy", word: "풍선", emoji: "🎈", hints: ["바람을 넣어요", "둥둥 떠요", "터지면 펑", "파티 장식"] },
    { id: "thing-normal-1", topic: "thing", diff: "normal", word: "컴퓨터", emoji: "💻", hints: ["타자 치는 기계", "화면과 키보드", "인터넷", "검색"] },
    { id: "thing-normal-2", topic: "thing", diff: "normal", word: "텔레비전", emoji: "📺", hints: ["거실의 큰 화면", "리모컨", "드라마와 뉴스", "가족 모임"] },
    { id: "thing-normal-3", topic: "thing", diff: "normal", word: "기차", emoji: "🚂", hints: ["철길 위", "칙칙폭폭", "기적 소리", "긴 칸"] },
    { id: "thing-normal-4", topic: "thing", diff: "normal", word: "로켓", emoji: "🚀", hints: ["우주로", "카운트다운", "불꽃", "달나라"] },
    { id: "thing-normal-5", topic: "thing", diff: "normal", word: "양말", emoji: "🧦", hints: ["발에 신어요", "두 개가 한 쌍", "발을 따뜻하게", "구멍 나기"] },
    { id: "thing-normal-6", topic: "thing", diff: "normal", word: "장갑", emoji: "🧤", hints: ["손에 껴요", "겨울 필수", "다섯 손가락", "따뜻해요"] },
    { id: "thing-normal-7", topic: "thing", diff: "normal", word: "젓가락", emoji: "🥢", hints: ["두 개 한 쌍", "반찬 집어요", "나무나 금속", "콩 집기"] },
    { id: "thing-normal-8", topic: "thing", diff: "normal", word: "가위", emoji: "✂️", hints: ["자르는 도구", "두 날", "종이 쓱싹", "손가락 두 개"] },
    { id: "thing-normal-9", topic: "thing", diff: "normal", word: "크레용", emoji: "🖍️", hints: ["색칠 도구", "왁스", "그림 그려요", "상자 가득"] },
    { id: "thing-normal-10", topic: "thing", diff: "normal", word: "붓", emoji: "🖌️", hints: ["먹물 묻혀", "글씨와 그림", "손잡이 길다", "서예"] },
    { id: "thing-normal-11", topic: "thing", diff: "normal", word: "자", emoji: "📏", hints: ["길이 재기", "눈금", "곧게 그리기", "눈금이 가득"] },
    { id: "thing-normal-12", topic: "thing", diff: "normal", word: "화장지", emoji: "🧻", hints: ["두루마리", "화장실", "롤", "부드러움"] },
    { id: "thing-normal-13", topic: "thing", diff: "normal", word: "비누", emoji: "🧼", hints: ["거품", "씻을 때", "미끌미끌", "향기"] },
    { id: "thing-normal-14", topic: "thing", diff: "normal", word: "칫솔", emoji: "🪥", hints: ["이 닦기", "솔", "치약과 함께", "양치"] },
    { id: "thing-normal-15", topic: "thing", diff: "normal", word: "전구", emoji: "💡", hints: ["빛을 내요", "노란 빛", "천장", "아이디어 상징"] },
    { id: "thing-normal-16", topic: "thing", diff: "normal", word: "열쇠", emoji: "🔑", hints: ["문을 열어요", "작고 반짝", "잃어버리면 큰일", "쇠"] },
    { id: "thing-normal-17", topic: "thing", diff: "normal", word: "망치", emoji: "🔨", hints: ["못을 박아요", "수리할 때", "무거워요", "두드려요"] },
    { id: "thing-normal-18", topic: "thing", diff: "normal", word: "기타", emoji: "🎸", hints: ["줄을 튕겨요", "현악기", "밴드", "소리 멋져요"] },
    { id: "thing-hard-1", topic: "thing", diff: "hard", word: "피아노", emoji: "🎹", hints: ["건반", "흑백", "눌러서 연주", "88개"] },
    { id: "thing-hard-2", topic: "thing", diff: "hard", word: "드럼", emoji: "🥁", hints: ["두드려요", "채", "쿵덕쿵덕", "밴드 심장"] },
    { id: "thing-hard-3", topic: "thing", diff: "hard", word: "트럼펫", emoji: "🎺", hints: ["관악기", "금빛", "입으로 불어요", "행진곡"] },
    { id: "thing-hard-4", topic: "thing", diff: "hard", word: "바이올린", emoji: "🎻", hints: ["활로 켜요", "현악기", "네 줄", "오케스트라"] },
    { id: "thing-hard-5", topic: "thing", diff: "hard", word: "카메라", emoji: "📷", hints: ["찰칵", "사진", "렌즈", "추억 저장"] },
    { id: "thing-hard-6", topic: "thing", diff: "hard", word: "마이크", emoji: "🎤", hints: ["노래할 때", "소리를 크게", "손에 쥐어요", "가수"] },
    { id: "thing-hard-7", topic: "thing", diff: "hard", word: "퍼즐", emoji: "🧩", hints: ["조각 맞추기", "한 그림", "머리 쓰는", "인내"] },
    { id: "thing-hard-8", topic: "thing", diff: "hard", word: "주사위", emoji: "🎲", hints: ["던지면 숫자", "여섯 면", "점", "보드게임"] },
    { id: "thing-hard-9", topic: "thing", diff: "hard", word: "거울", emoji: "🪞", hints: ["비춰줘요", "내 얼굴", "유리", "매일 아침"] },
    { id: "thing-hard-10", topic: "thing", diff: "hard", word: "양동이", emoji: "🪣", hints: ["물을 담아요", "손잡이", "철제나 플라스틱", "청소"] },
    { id: "thing-hard-11", topic: "thing", diff: "hard", word: "빗자루", emoji: "🧹", hints: ["쓸어요", "마녀의 탈것", "먼지", "청소"] },
    { id: "thing-hard-12", topic: "thing", diff: "hard", word: "손전등", emoji: "🔦", hints: ["어두울 때", "불빛", "배터리", "캠핑"] },
    { id: "thing-hard-13", topic: "thing", diff: "hard", word: "자물쇠", emoji: "🔒", hints: ["잠그는 장치", "열쇠 구멍", "도난 방지", "단단"] },
    { id: "thing-hard-14", topic: "thing", diff: "hard", word: "톱", emoji: "🪚", hints: ["나무 자르기", "날카로운 날", "손잡이", "목공"] },
    { id: "thing-hard-15", topic: "thing", diff: "hard", word: "드라이버", emoji: "🪛", hints: ["나사를 조여요", "손잡이", "공구", "십자"] },
    { id: "thing-hard-16", topic: "thing", diff: "hard", word: "자석", emoji: "🧲", hints: ["쇠를 끌어당겨요", "빨강 파랑", "냉장고에", "N극 S극"] },
    { id: "thing-hard-17", topic: "thing", diff: "hard", word: "화분", emoji: "🪴", hints: ["흙 담은 그릇", "식물 키우기", "창가", "물 주기"] },
    { id: "thing-hard-18", topic: "thing", diff: "hard", word: "주전자", emoji: "🫖", hints: ["물을 끓여요", "주둥이", "차", "김이 모락"] },
  ];
  function wordTopic(id) {
    if (id === 'random') return WORD_RANDOM;
    for (var i = 0; i < WORD_TOPICS.length; i++) if (WORD_TOPICS[i].id === id) return WORD_TOPICS[i];
    return null;
  }
  function wordDiff(id) {
    for (var i = 0; i < WORD_DIFFS.length; i++) if (WORD_DIFFS[i].id === id) return WORD_DIFFS[i];
    return null;
  }
  function wordNormalizeTopic(t) {
    if (t === 'random') return 'random';
    for (var i = 0; i < WORD_TOPICS.length; i++) if (WORD_TOPICS[i].id === t) return t;
    return 'fruit';
  }
  function wordNormalizeDiff(d) {
    for (var i = 0; i < WORD_DIFFS.length; i++) if (WORD_DIFFS[i].id === d) return d;
    return 'easy';
  }
  function wordNormalizeCount(n) {
    n = Math.round(Number(n));
    if (!isFinite(n)) n = WORD_COUNT_DEFAULT;
    return Math.max(WORD_COUNT_MIN, Math.min(WORD_COUNT_MAX, n));
  }
  function wordFilter(topic, diff) {
    topic = wordNormalizeTopic(topic);
    diff = wordNormalizeDiff(diff);
    return WORD_ITEMS.filter(function (x) {
      return x.diff === diff && (topic === 'random' || x.topic === topic);
    });
  }
  function wordShuffle(arr, rnd) {
    var a = arr.slice();
    var r = typeof rnd === 'function' ? rnd : Math.random;
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(r() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  /* 문제 뽑기 — 같은 문제는 되도록 겹치지 않게, 문제 수가 풀보다 많으면 한 바퀴 더 섞어서 */
  function pickWordQuestions(topic, diff, count, rnd) {
    count = wordNormalizeCount(count);
    var pool = wordFilter(topic, diff);
    if (!pool.length) return [];
    var out = [];
    while (out.length < count) {
      var chunk = wordShuffle(pool, rnd);
      if (chunk.length > 1 && out.length && out[out.length - 1].id === chunk[0].id) {
        chunk.push(chunk.shift());
      }
      for (var i = 0; i < chunk.length && out.length < count; i++) out.push(chunk[i]);
    }
    return out;
  }
  /* 글자수 (공백 제외, 한 글자씩) */
  function wordCharCount(word) {
    return Array.from(String(word || '').replace(/\s+/g, '')).length;
  }
  function wordCircles(word) {
    var n = wordCharCount(word);
    var out = [];
    for (var i = 0; i < n; i++) out.push('○');
    return out;
  }

  /* ---------- 팀 · 점수 ---------- */
  function wordTeamName(name, n) {
    var s = String(name == null ? '' : name).replace(/\s+/g, ' ').trim();
    if (!s) s = (n || 1) + '팀';
    return s.slice(0, WORD_TEAM_NAME_MAX);
  }
  function wordDefaultTeams() {
    return [
      { id: 't1', name: '1팀', score: 0 },
      { id: 't2', name: '2팀', score: 0 }
    ];
  }
  function wordNormalizeTeams(list) {
    if (!Array.isArray(list)) return wordDefaultTeams();
    var seen = {};
    var out = [];
    list.forEach(function (t, i) {
      if (!t || typeof t !== 'object') return;
      var id = String(t.id || ('t' + (i + 1))).replace(/[^a-zA-Z0-9_-]/g, '');
      if (!id || seen[id]) id = 't' + (i + 1);
      while (seen[id]) id = id + 'x';
      seen[id] = 1;
      var sc = Math.round(Number(t.score));
      if (!isFinite(sc) || sc < 0) sc = 0;
      out.push({ id: id, name: wordTeamName(t.name, out.length + 1), score: Math.min(WORD_SCORE_MAX, sc) });
    });
    if (!out.length) return wordDefaultTeams();
    return out.slice(0, WORD_TEAM_MAX);
  }
  function wordAddTeam(teams) {
    teams = wordNormalizeTeams(teams);
    if (teams.length >= WORD_TEAM_MAX) return teams;
    var used = {};
    teams.forEach(function (t) { used[t.id] = 1; });
    var n = 1;
    while (used['t' + n]) n++;
    var num = teams.length + 1;
    var names = {};
    teams.forEach(function (t) { names[t.name] = 1; });
    while (names[(num) + '팀']) num++;
    var next = teams.slice();
    next.push({ id: 't' + n, name: num + '팀', score: 0 });
    return next;
  }
  function wordRemoveTeam(teams, id) {
    teams = wordNormalizeTeams(teams);
    if (teams.length <= WORD_TEAM_MIN) return teams;
    var out = teams.filter(function (t) { return t.id !== id; });
    return out.length ? out : teams;
  }
  function wordRenameTeam(teams, id, name) {
    teams = wordNormalizeTeams(teams);
    return teams.map(function (t, i) {
      if (t.id !== id) return t;
      return { id: t.id, name: wordTeamName(name, i + 1), score: t.score };
    });
  }
  function wordAddScore(teams, id, delta) {
    teams = wordNormalizeTeams(teams);
    return teams.map(function (t) {
      if (t.id !== id) return t;
      var sc = t.score + Math.round(Number(delta) || 0);
      return { id: t.id, name: t.name, score: Math.max(0, Math.min(WORD_SCORE_MAX, sc)) };
    });
  }
  /* 등수 — 점수가 같으면 공동 등수(1, 1, 3 …) · 1~3등 메달 */
  function wordRanking(teams) {
    teams = wordNormalizeTeams(teams);
    var sorted = teams.map(function (t, i) { return { id: t.id, name: t.name, score: t.score, order: i }; });
    sorted.sort(function (a, b) { return (b.score - a.score) || (a.order - b.order); });
    var rank = 0, prevScore = null, same = 0;
    var total = {};
    sorted.forEach(function (t) { total[t.score] = (total[t.score] || 0) + 1; });
    sorted.forEach(function (t, i) {
      if (prevScore === null || t.score !== prevScore) { rank = i + 1; prevScore = t.score; }
      t.rank = rank;
      t.tied = total[t.score] > 1;
      t.medal = rank === 1 ? 'gold' : (rank === 2 ? 'silver' : (rank === 3 ? 'bronze' : ''));
    });
    return sorted;
  }
  function wordRankMap(teams) {
    var out = {};
    wordRanking(teams).forEach(function (t) { out[t.id] = t.rank; });
    return out;
  }
  /* 이전 등수(prevMap) → 지금 등수: delta > 0 이면 위로(▲), delta < 0 이면 아래로(▼) */
  function wordRankDiff(prevMap, teams) {
    var now = wordRankMap(teams);
    var out = [];
    teams.forEach(function (t) {
      var before = prevMap && prevMap[t.id] != null ? prevMap[t.id] : null;
      var after = now[t.id];
      out.push({ id: t.id, prev: before, now: after, delta: before == null ? 0 : (before - after) });
    });
    return out;
  }

  /* ---------- 몸으로 말해요 제한시간 ---------- */
  function wordNormalizeTimeSec(sec) {
    sec = Math.round(Number(sec));
    if (!isFinite(sec)) sec = WORD_TIME_DEFAULT_SEC;
    return Math.max(WORD_TIME_MIN_SEC, Math.min(WORD_TIME_MAX_SEC, sec));
  }
  function wordNormalizeTime(t) {
    t = (t && typeof t === 'object') ? t : {};
    var on = t.on !== false;
    var sec = t.sec == null ? WORD_TIME_DEFAULT_SEC : wordNormalizeTimeSec(t.sec);
    return { on: on, sec: sec };
  }
  function wordTimeActive(time) {
    var t = wordNormalizeTime(time);
    return !!(t.on && t.sec > 0);
  }
  function wordParseMinSec(min, sec) {
    var m = Math.max(0, Math.floor(Number(min) || 0));
    var s = Math.max(0, Math.floor(Number(sec) || 0));
    if (s > 59) { m += Math.floor(s / 60); s = s % 60; }
    return wordNormalizeTimeSec(m * 60 + s);
  }
  function wordTimeParts(sec) {
    sec = Math.max(0, Math.round(Number(sec) || 0));
    return { min: Math.floor(sec / 60), sec: sec % 60 };
  }
  function wordClockText(sec) {
    sec = Math.max(0, Math.ceil(Number(sec) || 0));
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ':' + (s < 10 ? '0' : '') + s;
  }

  /* ---------- 저장값(설정만) ---------- */
  function wordNormalizeStore(raw) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var teams = Array.isArray(raw.teams) ? raw.teams : wordDefaultTeams();
    var names = [];
    var seen = {};
    teams.forEach(function (t, i) {
      if (names.length >= WORD_TEAM_MAX) return;
      var nm = wordTeamName(t && t.name, i + 1);
      var base = nm, k = 2;
      while (seen[nm]) { nm = (base + ' ' + k).slice(0, WORD_TEAM_NAME_MAX); k++; }
      seen[nm] = 1;
      names.push(nm);
    });
    if (!names.length) names = ['1팀', '2팀'];
    var outTeams = names.map(function (nm, i) { return { id: 't' + (i + 1), name: nm, score: 0 }; });
    return {
      topic: wordNormalizeTopic(raw.topic),
      diff: wordNormalizeDiff(raw.diff),
      count: wordNormalizeCount(raw.count),
      teams: outTeams,
      time: wordNormalizeTime(raw.time)
    };
  }
  function wordStoreSnapshot(st) {
    st = wordNormalizeStore(st);
    return {
      v: 1, topic: st.topic, diff: st.diff, count: st.count,
      teams: st.teams.map(function (t) { return { name: t.name }; }),
      time: { on: st.time.on, sec: st.time.sec }
    };
  }


  /* =========================================================
   * 9. 내보내기
   * ======================================================= */
  return {
    WORD_TOPICS: WORD_TOPICS,
    WORD_RANDOM: WORD_RANDOM,
    WORD_DIFFS: WORD_DIFFS,
    WORD_ITEMS: WORD_ITEMS,
    WORD_COUNT_MIN: WORD_COUNT_MIN,
    WORD_COUNT_MAX: WORD_COUNT_MAX,
    WORD_COUNT_DEFAULT: WORD_COUNT_DEFAULT,
    WORD_TEAM_MIN: WORD_TEAM_MIN,
    WORD_TEAM_MAX: WORD_TEAM_MAX,
    WORD_TEAM_NAME_MAX: WORD_TEAM_NAME_MAX,
    WORD_TIME_MIN_SEC: WORD_TIME_MIN_SEC,
    WORD_TIME_MAX_SEC: WORD_TIME_MAX_SEC,
    WORD_TIME_DEFAULT_SEC: WORD_TIME_DEFAULT_SEC,
    wordTopic: wordTopic,
    wordDiff: wordDiff,
    wordNormalizeTopic: wordNormalizeTopic,
    wordNormalizeDiff: wordNormalizeDiff,
    wordNormalizeCount: wordNormalizeCount,
    wordFilter: wordFilter,
    wordShuffle: wordShuffle,
    pickWordQuestions: pickWordQuestions,
    wordCharCount: wordCharCount,
    wordCircles: wordCircles,
    wordTeamName: wordTeamName,
    wordDefaultTeams: wordDefaultTeams,
    wordNormalizeTeams: wordNormalizeTeams,
    wordAddTeam: wordAddTeam,
    wordRemoveTeam: wordRemoveTeam,
    wordRenameTeam: wordRenameTeam,
    wordAddScore: wordAddScore,
    wordRanking: wordRanking,
    wordRankMap: wordRankMap,
    wordRankDiff: wordRankDiff,
    wordNormalizeTimeSec: wordNormalizeTimeSec,
    wordNormalizeTime: wordNormalizeTime,
    wordTimeActive: wordTimeActive,
    wordParseMinSec: wordParseMinSec,
    wordTimeParts: wordTimeParts,
    wordClockText: wordClockText,
    wordNormalizeStore: wordNormalizeStore,
    wordStoreSnapshot: wordStoreSnapshot,
    CARD_MIN: CARD_MIN,
    CARD_MAX: CARD_MAX,
    DEFAULT_COUNT: DEFAULT_COUNT,
    DEFAULT_DIFFICULTY: DEFAULT_DIFFICULTY,
    CATEGORY_IDS: CATEGORY_IDS,
    ROPE_CATEGORY_IDS: ROPE_CATEGORY_IDS,
    CATEGORY_IDS_BY_MODE: CATEGORY_IDS_BY_MODE,
    CATEGORY_ORDER: CATEGORY_ORDER,
    CATEGORIES: CATEGORIES,
    MODES: MODES,
    MODE_IDS: MODE_IDS,
    DEFAULT_MODE: DEFAULT_MODE,
    DIFFICULTIES: DIFFICULTIES,
    DECK: DECK,
    ROPE_DECK: ROPE_DECK,
    DEFAULT_TIPS: DEFAULT_TIPS,
    PRESET_EMOJI: PRESET_EMOJI,
    TIMER_PRESETS: TIMER_PRESETS,
    REST_SECONDS: REST_SECONDS,

    clampCount: clampCount,
    difficultyById: difficultyById,
    normalizeDifficulty: normalizeDifficulty,
    normalizeMix: normalizeMix,
    mixSum: mixSum,
    categoryById: categoryById,
    modeById: modeById,
    normalizeMode: normalizeMode,
    categoryIds: categoryIds,
    baseDeck: baseDeck,
    poolCategories: poolCategories,
    deckFor: deckFor,
    resolveCard: resolveCard,
    bossQuota: bossQuota,
    draw: draw,
    rerollCard: rerollCard,
    parseTarget: parseTarget,
    scaleAmount: scaleAmount,
    targetLabel: targetLabel,
    makeCustomExercise: makeCustomExercise,
    buildDeck: buildDeck,
    buildTimerStations: buildTimerStations,
    formatClock: formatClock,
    shuffle: shuffle,

    TABATA: TABATA,
    tabataDefaults: tabataDefaults,
    normalizeTabata: normalizeTabata,
    tabataTimeline: tabataTimeline,
    tabataStateAt: tabataStateAt,
    tabataCues: tabataCues,
    tabataBadge: tabataBadge,

    tabataQueueFromCards: tabataQueueFromCards,
    tabataQueueIndex: tabataQueueIndex,
    tabataQueueAt: tabataQueueAt,
    tabataQueueStep: tabataQueueStep,
    TABATA_VIEWS: TABATA_VIEWS,
    normalizeTabataView: normalizeTabataView,
    tabataStationLabel: tabataStationLabel,
    tabataStationCols: tabataStationCols,
    tabataStationCue: tabataStationCue,
    formatTabataQueue: formatTabataQueue,
    tabataQueueRounds: tabataQueueRounds,

    SYNC: SYNC,
    normalizeRoomCode: normalizeRoomCode,
    roomPath: roomPath,
    syncStatePath: syncStatePath,
    syncSongsPath: syncSongsPath,
    syncSongMetaPath: syncSongMetaPath,
    syncSongPath: syncSongPath,
    formatSongTime: formatSongTime,
    songLabel: songLabel,
    songTitle: songTitle,
    songNameFromFile: songNameFromFile,
    songId: songId,
    songSizeError: songSizeError,
    splitDataUrlChunks: splitDataUrlChunks,
    joinDataUrlChunks: joinDataUrlChunks,
    normalizeSong: normalizeSong,
    songMeta: songMeta,
    mergeSongs: mergeSongs,
    DRAW: DRAW,
    normalizeDrawTheme: normalizeDrawTheme,
    normalizeDraw: normalizeDraw,
    normalizeDrawName: normalizeDrawName,
    normalizeDrawCount: normalizeDrawCount,
    drawCellTotal: drawCellTotal,
    drawRemaining: drawRemaining,
    normalizeDrawSheetTitle: normalizeDrawSheetTitle,
    createDrawSheet: createDrawSheet,
    normalizeDrawSheet: normalizeDrawSheet,
    normalizeDrawSheetList: normalizeDrawSheetList,
    normalizeDrawStore: normalizeDrawStore,
    drawStoreSheet: drawStoreSheet,
    drawStoreAdd: drawStoreAdd,
    drawStoreRename: drawStoreRename,
    drawStoreRemove: drawStoreRemove,
    drawStoreFromSnapshot: drawStoreFromSnapshot,
    drawSnapshot: drawSnapshot,
    makeDrawBoard: makeDrawBoard,
    DODGE: DODGE,
    dodgeCard: dodgeCard,
    dodgeCardsOfStar: dodgeCardsOfStar,
    dodgeArt: dodgeArt,
    pickDodgeCard: pickDodgeCard,
    drawDodgeHand: drawDodgeHand,
    dodgeReplaceCard: dodgeReplaceCard,
    normalizeDodgeTitle: normalizeDodgeTitle,
    normalizeDodgeHand: normalizeDodgeHand,
    normalizeDodgeSheet: normalizeDodgeSheet,
    normalizeDodgeSheetList: normalizeDodgeSheetList,
    normalizeDodgeStore: normalizeDodgeStore,
    defaultDodgeStore: defaultDodgeStore,
    dodgeStoreSheet: dodgeStoreSheet,
    dodgeVsPair: dodgeVsPair,
    dodgeStoreAdd: dodgeStoreAdd,
    dodgeStoreRename: dodgeStoreRename,
    dodgeStoreRemove: dodgeStoreRemove,
    dodgeDuration: dodgeDuration,
    dodgeLeft: dodgeLeft,
    matchClampSec: matchClampSec,
    normalizeMatchTimer: normalizeMatchTimer,
    matchLeftMs: matchLeftMs,
    matchStart: matchStart,
    matchPause: matchPause,
    matchReset: matchReset,
    matchTick: matchTick,
    matchClockText: matchClockText,
    parseMatchClock: parseMatchClock,
    pauseDodgeHand: pauseDodgeHand,
    resumeDodgeHand: resumeDodgeHand,
    pauseDodgeSheets: pauseDodgeSheets,
    resumeDodgeSheets: resumeDodgeSheets,
    dodgeAnyPaused: dodgeAnyPaused,
    dodgeSnapshot: dodgeSnapshot,
    dodgeStoreFromSnapshot: dodgeStoreFromSnapshot,
    buildSyncState: buildSyncState,
    normalizeSyncState: normalizeSyncState,
    shouldApplyRemote: shouldApplyRemote
  };
});
