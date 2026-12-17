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

  /* =========================================================
   * 5-2. 종목 이름 바꾸기 (v38)
   *   · 기본 종목·내 종목 모두 id로 '이름만' 덮어씁니다.
   *     그림(일러스트)·난이도·목표·분류는 손대지 않습니다.
   *   · 저장 모양 { id: '새 이름' } — cp_custom_exercise_names_v1
   *   · 저장값이 이상해도(빈 이름·16자 초과·배열) 조용히 건너뜁니다.
   * ======================================================= */
  var NAME_MAX = 16;

  function normalizeExerciseName(v) {
    return String(v == null ? '' : v).replace(/\s+/g, ' ').trim();
  }

  /* 이름 하나 검사 → { ok, name, error } */
  function checkExerciseName(v) {
    var name = normalizeExerciseName(v);
    if (!name) return { ok: false, name: '', error: '이름을 입력해 주세요' };
    if (name.length > NAME_MAX) return { ok: false, name: name, error: '이름은 ' + NAME_MAX + '자까지 쓸 수 있어요' };
    return { ok: true, name: name, error: '' };
  }

  /* 저장값 → { id: 이름 } (잘못된 값은 버림) */
  function normalizeNameMap(raw) {
    var out = {};
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return out;
    Object.keys(raw).forEach(function (id) {
      var key = String(id == null ? '' : id).trim();
      /* 저장값에서 온 이름이라 __proto__ 같은 키는 받지 않습니다 */
      if (!key || key === '__proto__' || key === 'constructor' || key === 'prototype') return;
      var res = checkExerciseName(raw[id]);
      if (!res.ok) return;
      out[key] = res.name;
    });
    return out;
  }

  /* 덱(또는 카드·큐)의 이름만 바꾼 새 목록 — 원본 객체는 건드리지 않습니다 */
  function applyNames(list, names) {
    if (!list || !list.length) return list || [];
    var map = names || {};
    return list.map(function (e) {
      if (!e) return e;
      var n = map[String(e.id)];
      if (!n || n === e.name) return e;
      var copy = {};
      Object.keys(e).forEach(function (k) { copy[k] = e[k]; });
      copy.name = n;
      copy.renamed = true;
      return copy;
    });
  }

  /* 바뀐 이름 개수 (0이면 '원래대로' 버튼을 숨깁니다) */
  function nameMapSize(names) {
    return Object.keys(names || {}).length;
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

    /* v38: 바꾼 이름이 있으면 이름만 덮어쓴 덱을 돌려줍니다 (그림·목표는 그대로) */
    return opts.names ? applyNames(out, opts.names) : out;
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

  /* =========================================================
   * 6-3. 🎧 기본 비트 10곡 (v42)
   *   · 앱에 미리 넣어 둔 저작권 0% 워크아웃 비트 — MP3·유튜브 없이 바로 재생
   *   · 파일: audio/tabata_bgm_01.mp3 ~ audio/tabata_bgm_10.mp3 (앱과 같은 위치 기준 상대 경로)
   *   · idx 1~10 · auto(곡이 끝나면 다음 곡, 기본 ON) · shuffle(🔀 다음 곡을 무작위로, 기본 OFF) · on(지금 배경음악이 기본 비트인지)
   * ======================================================= */
  var BEATS = [
    { n: 1, name: '하드 EDM 드랍', bpm: '128 BPM' },
    { n: 2, name: '빅룸·덥스텝', bpm: '140 BPM' },
    { n: 3, name: '드럼앤베이스 172', bpm: '172 BPM' },
    { n: 4, name: '일렉트로 브레이크', bpm: '126 BPM' },
    { n: 5, name: '트랩 짐 하이프', bpm: '150 BPM' },
    { n: 6, name: '사이트랜스', bpm: '140 BPM' },
    { n: 7, name: '퓨처 바운스', bpm: '128 BPM' },
    { n: 8, name: '하드스타일', bpm: '150 BPM' },
    { n: 9, name: '록·일렉트로', bpm: '135 BPM' },
    { n: 10, name: '페스티벌 앤섬', bpm: '128 BPM' }
  ];

  var BEAT_RANGE = { min: 1, max: BEATS.length, def: 1 };

  function beatNumber(v) {
    var n = Math.round(Number(v));
    if (!isFinite(n) || n < BEAT_RANGE.min) return BEAT_RANGE.def;
    if (n > BEAT_RANGE.max) return BEAT_RANGE.max;
    return n;
  }

  function beatInfo(n) {
    return BEATS[beatNumber(n) - 1];
  }

  /* 화면·버튼에 쓰는 이름 — "01 하드 EDM 드랍" */
  function beatTitle(n) {
    var b = beatInfo(n);
    var no = b.n < 10 ? ('0' + b.n) : String(b.n);
    return no + ' ' + b.name;
  }

  /* 앱 안에서의 파일 경로 (문서 위치 기준 상대 경로 — PRO는 app/audio 로 자동 해석) */
  function beatFile(n) {
    var b = beatNumber(n);
    return 'audio/tabata_bgm_' + (b < 10 ? ('0' + b) : String(b)) + '.mp3';
  }

  function isBeatFile(v) {
    return typeof v === 'string' && /^audio\/tabata_bgm_(0[1-9]|10)\.mp3$/.test(v);
  }

  /* {idx, auto, shuffle, on} 을 범위에 맞게 정리 — auto 는 기본 ON, shuffle·on 은 기본 ON/OFF */
  function normalizeBeat(v) {
    v = (v && typeof v === 'object') ? v : {};
    return {
      idx: beatNumber(v.idx),
      auto: (v.auto === undefined || v.auto === null) ? true : !!v.auto,
      shuffle: !!v.shuffle,
      on: (v.on === undefined || v.on === null) ? true : !!v.on
    };
  }

  /* 곡이 끝났을 때 다음 곡 — 순서대로면 01→02…→10→01, 셔플이면 같은 곡만 피한 무작위
     rnd 를 넣으면 결정적으로 셀 수 있습니다(단위 테스트). */
  function beatNext(cur, shuffle, rnd) {
    var n = BEATS.length;
    var c = beatNumber(cur);
    if (!shuffle) return (c % n) + 1;
    var r = (typeof rnd === 'function') ? rnd : Math.random;
    var x = r();
    if (!isFinite(x) || x < 0) x = 0;
    if (x >= 0.999999) x = 0.999999;
    var pick = Math.floor(x * (n - 1)) + 1;   /* 1 ~ n-1 */
    if (pick >= c) pick += 1;                  /* 지금 곡은 건너뜀 → 1 ~ n 중 c 가 아닌 값 */
    return pick;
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
   * 6-2b. 🎚️ 타바타 상단 진행 바 표시 규칙 (v43)
   *   위쪽 흰 바(#tabLive: 🎵 음악 볼륨 · ⏩ 노래 구간 · 🎧 곡 제목)는
   *   타바타가 달리거나 일시정지일 때만 보입니다.
   *   ⚙️ 설정 패널이 열려 있으면 아래 '배경음악' 슬라이더(#tabVol · #tabSeek)와
   *   같은 값의 슬라이더가 두 세트로 겹쳐 보이므로 위쪽 바는 숨깁니다.
   * ======================================================= */
  function tabataLiveShown(st) {
    st = st || {};
    if (!(st.running || st.paused)) return false;
    return !st.cfgOpen;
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

  /* =========================================================
   * 7-2. 🔗 유튜브 링크 (타바타 배경음악) — v41
   *   https://youtu.be/ID · youtube.com/watch?v=ID · shorts/ID · embed/ID · live/ID
   *   ?t=90 · ?t=1m30s · ?start=90 · #t= → 시작 초(초)
   * ======================================================= */
  var YT_ID_RE = /^[A-Za-z0-9_-]{11}$/;

  function normalizeYouTubeId(v) {
    var s = String(v == null ? '' : v);
    return YT_ID_RE.test(s) ? s : '';
  }

  /* '90' · '90s' · '1m30s' · '1h2m3s' · '1h' → 초 (잘못된 값은 0) */
  function parseYouTubeTime(v) {
    if (v == null) return 0;
    var s = String(v).trim();
    if (!s) return 0;
    if (/^\d+(\.\d+)?$/.test(s)) {
      var n = Math.floor(Number(s));
      return (isFinite(n) && n > 0) ? Math.min(n, 86400) : 0;
    }
    var m = /^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$/i.exec(s);
    if (!m || (!m[1] && !m[2] && !m[3])) return 0;
    var sec = (Number(m[1]) || 0) * 3600 + (Number(m[2]) || 0) * 60 + (Number(m[3]) || 0);
    return sec > 0 ? Math.min(sec, 86400) : 0;
  }

  /* 유튜브 주소 → { id, start } · 유튜브 주소가 아니면 null */
  function parseYouTubeUrl(input) {
    var raw = String(input == null ? '' : input).trim();
    if (!raw) return null;
    raw = raw.replace(/^["'<]+|["'>]+$/g, '').trim();
    if (YT_ID_RE.test(raw)) return { id: raw, start: 0 };
    var s = raw;
    if (!/^[a-z][a-z0-9+.-]*:\/\//i.test(s)) {
      if (/^(www\.|m\.|music\.)?youtube\.com\//i.test(s) || /^youtu\.be\//i.test(s)) s = 'https://' + s;
      else return null;
    }
    var u;
    try { u = new URL(s); } catch (e) { return null; }
    var host = String(u.hostname || '').toLowerCase().replace(/^(www\.|m\.|music\.)/, '');
    var id = '';
    if (host === 'youtu.be') {
      id = String(u.pathname || '').split('/').filter(Boolean)[0] || '';
    } else if (host === 'youtube.com' || host === 'youtube-nocookie.com') {
      var parts = String(u.pathname || '').split('/').filter(Boolean);
      if (parts[0] === 'watch') id = u.searchParams.get('v') || '';
      else if (['shorts', 'embed', 'live', 'v'].indexOf(parts[0]) >= 0) id = parts[1] || '';
    } else return null;
    try { id = decodeURIComponent(id); } catch (e) {}
    id = normalizeYouTubeId(id);
    if (!id) return null;
    var t = u.searchParams.get('t');
    if (t == null) t = u.searchParams.get('start');
    if (t == null && u.hash) {
      var hm = /(?:^|[#&])t=([^&]+)/.exec(u.hash);
      if (hm) { try { t = decodeURIComponent(hm[1]); } catch (e) { t = hm[1]; } }
    }
    return { id: id, start: parseYouTubeTime(t) };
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

  /* =========================================================
   * 🗑️ 시트 삭제 기록 (v44) — 방에 함께 올려, 지운 시트만 다른 기기에서도 지웁니다
   *   · deletedIds = [시트 id …] 최근 20개만 남깁니다 (오래된 것은 방에서도 이미 내려갔습니다)
   *   · 뽑기(draw)·피구(dodge) 시트 id 모두 같은 규칙으로 다룹니다
   * ======================================================= */
  var SHEET_DEL_MAX = 20;

  function sheetIdClean(v) {
    var s = String(v == null ? '' : v).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 24);
    return s.length >= 2 ? s : '';
  }

  /* 저장값·방에서 받은 삭제 기록 → 믿을 수 있는 목록 (중복 없음 · 최근 20개) */
  function normalizeDeletedIds(raw) {
    var arr = Array.isArray(raw) ? raw : [];
    var out = [], seen = {};
    for (var i = 0; i < arr.length; i++) {
      var id = sheetIdClean(arr[i]);
      if (!id || seen[id]) continue;
      seen[id] = 1;
      out.push(id);
    }
    return out.slice(-SHEET_DEL_MAX);
  }

  /* 지운 시트 id 하나를 기록에 더합니다 (이미 있으면 맨 뒤로 옮김) */
  function deletedIdAdd(raw, id) {
    var list = normalizeDeletedIds(raw), want = sheetIdClean(id);
    if (!want) return list;
    var out = [];
    for (var i = 0; i < list.length; i++) if (list[i] !== want) out.push(list[i]);
    out.push(want);
    return out.slice(-SHEET_DEL_MAX);
  }

  /* 방금 만든 시트의 id 가 삭제 기록에 남아 있으면 지웁니다 (다시 만든 시트는 살아나야) */
  function deletedIdDrop(raw, id) {
    var want = sheetIdClean(id), list = normalizeDeletedIds(raw), out = [];
    for (var i = 0; i < list.length; i++) if (list[i] !== want) out.push(list[i]);
    return out;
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
    return { v: 2, activeId: activeId, sheets: sheets, deletedIds: normalizeDeletedIds(raw.deletedIds) };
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
    /* v44: 예전에 지운 id 와 같은 id 를 다시 만들었다면 삭제 기록에서 빼야 살아납니다 */
    store.deletedIds = deletedIdDrop(store.deletedIds, sh.id);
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

  /* 시트 지우기 (마지막 한 장은 못 지움) — 지운 id 는 삭제 기록에 남겨 다른 기기에도 알립니다 */
  function drawStoreRemove(store, id) {
    var list = (store && Array.isArray(store.sheets)) ? store.sheets : [];
    if (list.length <= 1) return false;
    var want = drawSheetIdOf(id), idx = -1;
    for (var i = 0; i < list.length; i++) if (list[i].id === want) idx = i;
    if (idx < 0) return false;
    list.splice(idx, 1);
    if (store.activeId === want) store.activeId = list[Math.min(idx, list.length - 1)].id;
    store.deletedIds = deletedIdAdd(store.deletedIds, want);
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
    var store = normalizeDrawStore({ v: 2, activeId: act.id, sheets: list, deletedIds: d.deletedIds });
    return store;
  }

  /* 시트 한 장이 '아직 손대지 않은 기본 시트'인지 — 이름·테마·상품·개수가 기본값이고 뽑은 칸이 없음 */
  function drawSheetDefault(raw) {
    var s0 = normalizeDrawSheet(raw, 0);
    var def = normalizeDraw({});
    if (String(s0.title) !== normalizeDrawSheetTitle('', 0)) return false;
    if (s0.theme !== def.theme) return false;
    for (var i = 0; i < DRAW.RANK_N; i++) {
      if (String(s0.names[i]) !== String(def.names[i])) return false;
      if (Number(s0.counts[i]) !== Number(def.counts[i])) return false;
    }
    if (String(s0.open || '').indexOf('1') >= 0) return false;   /* 한 칸이라도 뽑았으면 손댄 것 */
    if (s0.ev && s0.ev.i >= 1) return false;
    return true;
  }

  /* 이 기기의 뽑기 저장값이 '아직 손대지 않은 기본 한 장'인지 (v44)
     — 새 PC·브라우저·폰이 방에 들어올 때 방의 시트를 덮어쓰지 않게 가르는 기준입니다. */
  function drawStorePristine(store) {
    var raw = (store && typeof store === 'object') ? store : {};
    var list = Array.isArray(raw.sheets) ? raw.sheets : null;
    if (!list || !list.length) return true;            /* 첫 실행 = 기본 한 장과 같습니다 */
    if (list.length !== 1) return false;
    return drawSheetDefault(list[0]);
  }

  /* 방에서 받은 뽑기 스냅샷(d)을 이 기기 저장값과 합칩니다 (v44)
     · 시트는 id 로 합칩니다 — 이 기기에만 있는 시트도, 방에만 있는 시트도 살아남습니다.
     · 지우기는 deletedIds 에 적힌 id 만 지웁니다 (다른 기기의 시트를 실수로 지우지 않음).
     · 아직 기본 한 장뿐인 기기는 방의 시트를 그대로 받아 옵니다 (기본 시트를 올려 덮어쓰지 않음).
     · 손대지 않은 기기가 보낸 스냅샷(d.pristine)은 쓰던 기기의 판·시트를 건드리지 않습니다. */
  function drawStoreMerge(local, d) {
    d = (d && typeof d === 'object') ? d : {};
    var loc = normalizeDrawStore(local);
    var remoteArr = normalizeDrawSheetList(Array.isArray(d.sheets) ? d.sheets : []);
    var actId = drawSheetIdOf(d.sheetId);
    var act = actId ? normalizeDrawSheet({
      id: actId,
      title: d.sheetTitle,
      theme: d.theme,
      names: d.names,
      counts: d.counts,
      board: d.board,
      open: d.open,
      ev: d.ev
    }, 0) : null;
    var remoteDel = normalizeDeletedIds(d.deletedIds);
    var delIds = normalizeDeletedIds((loc.deletedIds || []).concat(remoteDel));
    var deleted = {}, i, j, s, r;
    for (i = 0; i < delIds.length; i++) deleted[delIds[i]] = 1;
    /* v44 이전 버전이 보낸 스냅샷에는 표시가 없으니, 내용이 기본 한 장뿐이면 마찬가지로 봅니다 */
    var remotePristine = !!d.pristine || (remoteArr.length === 1 && drawSheetDefault(remoteArr[0]));
    var localPristine = drawStorePristine(local);
    /* 새 기기(기본 한 장뿐) + 방에 시트가 있음 → 방의 시트를 그대로 따라갑니다 */
    var adopt = remoteArr.length > 0 && localPristine;
    /* 손대지 않은 새 기기가 보낸 시트는 이 기기의 시트·판을 건드리지 않습니다 */
    var trusted = !(remotePristine && !localPristine);
    var out = [], seen = {}, pos = {};

    /* 1) 이 기기의 시트 — 쓰던 순서 그대로 (지우기로 한 시트만 빼고) */
    if (!adopt) {
      for (i = 0; i < loc.sheets.length; i++) {
        s = loc.sheets[i];
        if (deleted[s.id] || seen[s.id]) continue;
        seen[s.id] = 1;
        pos[s.id] = out.length;
        out.push(s);
      }
    }
    /* 2) 방의 시트 — 아는 id 는 방의 내용으로 맞추고, 이 기기에 없는 시트는 더합니다 */
    for (i = 0; i < remoteArr.length; i++) {
      r = remoteArr[i];
      if (deleted[r.id]) continue;                       /* 지운 시트는 되살리지 않음 */
      if (!trusted) continue;
      if (seen[r.id]) { out[pos[r.id]] = r; continue; }
      if (!adopt && remotePristine) continue;            /* 손대지 않은 기기의 기본 시트는 들이지 않음 */
      if (out.length >= DRAW.SHEET_MAX) continue;
      seen[r.id] = 1;
      pos[r.id] = out.length;
      out.push(r);
    }
    /* 3) 방에서 지금 고른 시트의 판 — 그 시트만 방의 것으로 맞춥니다 */
    var activeId = '';
    if (act && act.board && trusted) {
      if (seen[act.id]) { out[pos[act.id]] = act; activeId = act.id; }
      else if (!deleted[act.id] && out.length < DRAW.SHEET_MAX) { out.push(act); activeId = act.id; }
    }
    if (!activeId) {
      for (j = 0; j < out.length; j++) if (out[j].id === loc.activeId) activeId = out[j].id;
    }
    if (!activeId && out.length) activeId = out[0].id;
    var merged = normalizeDrawStore({ v: 2, activeId: activeId, sheets: out, deletedIds: delIds });
    return merged;
  }

  /* 방에 올릴 뽑기 스냅샷 — 지금 시트의 판 + 시트 목록(다른 기기도 시트를 바꿀 수 있게) */
  function drawSnapshot(raw) {
    raw = (raw && typeof raw === 'object') ? raw : {};
    var d = normalizeDraw(raw);
    d.sheetId = drawSheetIdOf(raw.sheetId || raw.id);
    d.sheetTitle = normalizeDrawSheetTitle(raw.sheetTitle || raw.title);
    d.sheets = normalizeDrawSheetList(raw.sheets);
    /* v44: 지운 시트 기록 + '아직 손대지 않은 기본 한 장' 표시 — 받는 기기가 시트를 지키는 데 씁니다 */
    d.deletedIds = normalizeDeletedIds(raw.deletedIds);
    d.pristine = raw.pristine ? 1 : 0;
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
      vs: { on: 0, a: sheets[0].id, b: sheets[1].id },
      deletedIds: normalizeDeletedIds(opts.deletedIds)
    };
  }

  /* 저장값 → { v:1, activeId, sheets, vs } (시트가 하나도 없으면 청팀·홍팀으로 새로) */
  function normalizeDodgeStore(raw, opts) {
    opts = (opts && typeof opts === 'object') ? opts : {};
    raw = (raw && typeof raw === 'object') ? raw : {};
    var list = Array.isArray(raw.sheets) ? raw.sheets : null;
    var fallback = function () {
      var d0 = defaultDodgeStore({ rng: opts.rng, deletedIds: raw.deletedIds });
      return d0;
    };
    if (!list || !list.length) return fallback();
    var sheets = normalizeDodgeSheetList(list, opts);
    if (!sheets.length) return fallback();
    var activeId = dodgeSheetIdOf(raw.activeId), hit = false;
    for (var k = 0; k < sheets.length; k++) if (sheets[k].id === activeId) hit = true;
    if (!hit) activeId = sheets[0].id;
    return {
      v: 1, activeId: activeId, sheets: sheets, vs: dodgeVsPair(raw.vs, sheets),
      deletedIds: normalizeDeletedIds(raw.deletedIds)
    };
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
    /* v44: 지운 id 를 다시 만들었다면 삭제 기록에서 빼야 살아납니다 */
    store.deletedIds = deletedIdDrop(store.deletedIds, sh.id);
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
    store.deletedIds = deletedIdAdd(store.deletedIds, want);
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
    /* v44: 지운 시트 기록 + '아직 손대지 않은 기본값' 표시 — 받는 기기가 팀 시트를 지키는 데 씁니다 */
    d.deletedIds = normalizeDeletedIds(raw.deletedIds);
    d.pristine = raw.pristine ? 1 : 0;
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
    return normalizeDodgeStore({ v: 1, activeId: act.id, sheets: list, vs: d.vs, deletedIds: d.deletedIds });
  }

  /* 팀 시트 한 장이 '아직 손대지 않은 기본 팀'인지 (이름·뽑을 장수 기본 · 손패 없음) */
  function dodgeSheetDefault(raw, i) {
    var idx = (typeof i === 'number' && i >= 0) ? Math.round(i) : 0;
    var sh = normalizeDodgeSheet(raw, idx);
    if (String(sh.title) !== String(DODGE.NAMES[idx] || ('팀 ' + (idx + 1)))) return false;
    if (Number(sh.drawCount) !== DODGE.DEFAULT_HAND) return false;
    if ((sh.hand || []).length) return false;
    return true;
  }

  /* 이 기기의 피구 저장값이 '아직 손대지 않은 기본 두 팀'인지 (v44) */
  function dodgeStorePristine(store) {
    var raw = (store && typeof store === 'object') ? store : {};
    var list = Array.isArray(raw.sheets) ? raw.sheets : null;
    if (!list || !list.length) return true;
    if (list.length !== DODGE.NAMES.length) return false;
    for (var i = 0; i < list.length; i++) {
      if (!dodgeSheetDefault(list[i], i)) return false;
    }
    return true;
  }

  /* 방에서 받은 팀 시트 묶음이 '아직 손대지 않은 기본 두 팀'인지 (v44 이전 스냅샷 대비) */
  function dodgeListDefault(list) {
    var arr = Array.isArray(list) ? list : [];
    if (arr.length !== DODGE.NAMES.length) return false;
    for (var i = 0; i < arr.length; i++) if (!dodgeSheetDefault(arr[i], i)) return false;
    return true;
  }

  /* 방에서 받은 피구 스냅샷(d)을 이 기기 저장값과 합칩니다 (v44) — 뽑기와 같은 규칙:
     시트는 id 로 합치고, 지우기는 deletedIds 에 적힌 id 만, 기본값뿐인 기기는 방의 팀 시트를 따라갑니다. */
  function dodgeStoreMerge(local, d) {
    d = (d && typeof d === 'object') ? d : {};
    var loc = normalizeDodgeStore(local);
    var remoteArr = normalizeDodgeSheetList(Array.isArray(d.sheets) ? d.sheets : []);
    var actId = dodgeSheetIdOf(d.sheetId);
    var act = actId ? normalizeDodgeSheet({
      id: actId, title: d.sheetTitle, drawCount: d.drawCount, hand: d.hand
    }, 0) : null;
    var remoteDel = normalizeDeletedIds(d.deletedIds);
    var delIds = normalizeDeletedIds((loc.deletedIds || []).concat(remoteDel));
    var deleted = {}, i, j, s, r;
    for (i = 0; i < delIds.length; i++) deleted[delIds[i]] = 1;
    /* v44 이전 버전이 보낸 스냅샷에는 표시가 없으니, 내용이 기본 두 팀뿐이면 마찬가지로 봅니다 */
    var remotePristine = !!d.pristine || dodgeListDefault(remoteArr);
    var localPristine = dodgeStorePristine(local);
    var adopt = remoteArr.length > 0 && localPristine;
    /* 손대지 않은 새 기기가 보낸 팀 시트는 이 기기의 팀·손패를 건드리지 않습니다 */
    var trusted = !(remotePristine && !localPristine);
    var out = [], seen = {}, pos = {};

    if (!adopt) {
      for (i = 0; i < loc.sheets.length; i++) {
        s = loc.sheets[i];
        if (deleted[s.id] || seen[s.id]) continue;
        seen[s.id] = 1;
        pos[s.id] = out.length;
        out.push(s);
      }
    }
    for (i = 0; i < remoteArr.length; i++) {
      r = remoteArr[i];
      if (deleted[r.id]) continue;
      if (!trusted) continue;
      if (seen[r.id]) { out[pos[r.id]] = r; continue; }
      if (!adopt && remotePristine) continue;
      if (out.length >= DODGE.SHEET_MAX) continue;
      seen[r.id] = 1;
      pos[r.id] = out.length;
      out.push(r);
    }
    /* 지금 고른 팀 — 방의 손패(카드 발동·소각)까지 그대로 맞춥니다 */
    var activeId = '';
    if (act && trusted) {
      if (seen[act.id]) { out[pos[act.id]] = act; activeId = act.id; }
      else if (!deleted[act.id] && out.length < DODGE.SHEET_MAX) { out.push(act); activeId = act.id; }
    }
    if (!activeId) {
      for (j = 0; j < out.length; j++) if (out[j].id === loc.activeId) activeId = out[j].id;
    }
    if (!activeId && out.length) activeId = out[0].id;
    var vs = (!trusted || !(d.vs && typeof d.vs === 'object')) ? loc.vs : d.vs;
    return normalizeDodgeStore({ v: 1, activeId: activeId, sheets: out, vs: vs, deletedIds: delIds });
  }

  /* 지금 화면 상태 → 방에 올릴 스냅샷 */
  function buildSyncState(src, senderId, ts) {
    src = src || {};
    var t = src.tabata || {};
    var d = src.dice || {};
    var view = SYNC.VIEWS.indexOf(src.view) >= 0 ? src.view : 'play';
    var elapsed = Number(t.elapsed);
    var offset = Number(t.offset);
    var ysk = (t.ytSeek && typeof t.ytSeek === 'object') ? t.ytSeek : {};
    var yskPos = Number(ysk.pos), yskAt = Number(ysk.at);
    var beat = normalizeBeat(t.beat);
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
        offset: isFinite(offset) && offset > 0 ? Math.round(offset * 10) / 10 : 0,
        /* 🔗 v41: 유튜브 영상 id 와 마지막 재생 위치 이동(초 · 서버 시각) — 폰↔PC 같은 영상 */
        ytVideoId: normalizeYouTubeId(t.ytVideoId),
        ytSeek: {
          pos: isFinite(yskPos) && yskPos > 0 ? Math.round(yskPos * 10) / 10 : 0,
          at: isFinite(yskAt) && yskAt > 0 ? Math.round(yskAt) : 0
        },
        /* 🎧 v42: 기본 비트 10곡 — 지금 고른 곡·자동 다음 곡·셔플·켜짐까지 폰↔PC 동기화 */
        beat: {
          idx: beat.idx,
          auto: beat.auto,
          shuffle: beat.shuffle,
          on: beat.on
        }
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
      /* ✏️ v38: 바꾼 종목 이름 { id: '새 이름' } — 같은 방의 폰·PC가 같은 이름을 씁니다 */
      names: normalizeNameMap(src.names),
      senderId: String(senderId || ''),
      updatedAt: Math.max(0, Math.round(Number(ts) || 0)),
      /* v39: 보낸 기기의 단조 증가 번호와 '마지막 화면 이동 시각' —
         카드 뒤집기 같은 내용 변경 스냅샷이 다른 기기의 뒤로가기·모드 버튼을 되돌리지 않게 구분합니다 */
      seq: Math.max(0, Math.round(Number(src.seq) || 0)),
      navAt: Math.max(0, Math.round(Number(src.navAt) || 0))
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
      dodge: raw.dodge || {},
      names: raw.names || {},
      seq: raw.seq,
      navAt: raw.navAt
    }, raw.senderId, raw.updatedAt);
    b.raw = raw;
    return b;
  }

  /* 내가 보낸 것이 돌아온 메아리(echo)인지 · 이미 반영한 옛 상태인지
     · lastAt: 이미 반영한 원격 스냅샷의 가장 최근 updatedAt
     · lastLocalAt: 이 기기에서 마지막으로 조작(뒤로가기·모드/탭 전환·카드 뒤집기 등)한 시각
     v39: 200ms 관용을 없애고, 동시각 이전(<=) 스냅샷은 절대 적용하지 않습니다.
     내가 방금 누른 동작보다 먼저 만들어진 스냅샷이 늦게 도착해 화면을 되돌리는 것을 막습니다. */
  function shouldApplyRemote(remote, senderId, lastAt, lastLocalAt) {
    if (!remote || typeof remote !== 'object') return false;
    if (senderId && remote.senderId && String(remote.senderId) === String(senderId)) return false;
    var ts = Number(remote.updatedAt) || 0;
    var last = Number(lastAt) || 0;
    if (last && ts <= last) return false;
    var localAt = Number(lastLocalAt) || 0;
    if (localAt && ts <= localAt) return false;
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
  var WORD_COUNT_MIN = 3, WORD_COUNT_MAX = 100, WORD_COUNT_DEFAULT = 10;
  var WORD_TEAM_MIN = 1, WORD_TEAM_MAX = 8, WORD_TEAM_NAME_MAX = 12;
  var WORD_TIME_MIN_SEC = 0, WORD_TIME_MAX_SEC = 600, WORD_TIME_DEFAULT_SEC = 60;
  var WORD_SCORE_MAX = 999;
  /* ---------- 단어 데이터 · 주제별 100개씩 총 300개 ----------
     표 한 줄 = [주제, 난이도, 단어, 그림, '힌트①|힌트②|힌트③|힌트④']
     · 힌트는 그림만 봐서는 알 수 없는 것 위주(초성 · 어원/유래 · 사는 곳 · 맛·소리·촉감 ·
       쓰임새 · 옛이야기/속담 · 비슷한 말)로 씁니다. 정답 단어는 힌트에 넣지 않습니다.
     · {초성} {첫} {수} 는 단어에서 자동으로 채워집니다. (예: 사과 → ㅅㄱ · 사 · 두 글자) */
  var WORD_RAW = [
['fruit', 'easy', '사과', '🍎', '휴대폰 로고에 있어요|백설공주가 먹고 쓰러졌죠|아삭아삭 씹히는 소리|"미안해요"를 뜻하기도 해요'],
['fruit', 'easy', '바나나', '🍌', '원숭이가 좋아하는 간식|껍질을 벗겨 먹어요|초성은 {초성}|다이어트 간식으로 인기'],
['fruit', 'easy', '포도', '🍇', '와인과 주스의 재료|여우가 못 먹어 속상한 동화|알이 모여 송이를 이뤄요|{수}예요'],
['fruit', 'easy', '수박', '🍉', '여름철 대표 과일|씨를 멀리 뱉는 놀이|한 통이 5kg도 넘어요|속을 긁어 화채를 만들어요'],
['fruit', 'easy', '딸기', '🍓', '케이크 위 장식 단골|새콤달콤한 맛|봄철 과일로 유명|초성은 {초성}'],
['fruit', 'easy', '귤', '🍊', '겨울철 간식|제주도에서 많이 나요|껍질이 잘 벗겨져요|{수}예요'],
['fruit', 'easy', '배', '🍐', '추석 선물 세트 단골|몸의 일부 이름과 같아요|타는 것 이름과 같아요|목이 아플 때 즙을 내요'],
['fruit', 'easy', '복숭아', '🍑', '봄에 분홍 꽃이 펴요|한입 베어 물면 즙이 흘러요|"도화"라는 한자 이름|초성은 {초성}'],
['fruit', 'easy', '체리', '🍒', '케이크 위에 두 알씩|꼭지가 길어요|두 알이 한 쌍으로 달려요|{수}예요'],
['fruit', 'easy', '레몬', '🍋', '신맛이 아주 강해요|얼굴을 찡그리게 해요|물에 넣어 마셔요|초성은 {초성}'],
['fruit', 'easy', '참외', '🍈', '여름철 밭에서 나요|향이 아주 달콤해요|씨를 숟가락으로 긁어 먹어요|초성은 {초성}'],
['fruit', 'easy', '토마토', '🍅', '케첩의 재료|채소인지 과일인지 논쟁|주스로도 마셔요|초성은 {초성}'],
['fruit', 'easy', '멜론', '🍈', '서양에서 온 여름 과일|향이 달콤해요|아이스크림 맛으로도 나와요|초성은 {초성}'],
['fruit', 'easy', '밤', '🌰', '가을 산에서 주워요|구워 먹으면 달콤해요|가시가 많아요|{수}예요'],
['fruit', 'easy', '파인애플', '🍍', '남쪽 나라에서 와요|통조림으로도 먹어요|피자에 올라가요|초성은 {초성}'],
['fruit', 'easy', '오렌지', '🍊', '비타민C가 많아요|이름이 영어예요|아침 주스로 인기|초성은 {초성}'],
['fruit', 'easy', '감', '🍊', '가을 나무에 주렁주렁|말리면 쫀득한 간식이 돼요|떫은 맛이 나요|{수}예요'],
['fruit', 'easy', '자두', '🍑', '7월에 익는 새콤한 과일|씨가 길쭉해요|말리면 "프룬"이 돼요|초성은 {초성}'],
['fruit', 'easy', '살구', '🍑', '6월에 익어요|씨를 까면 향이 좋아요|말려서 먹기도 해요|초성은 {초성}'],
['fruit', 'hard', '무화과', '🍑', '꽃이 안 보여서 붙은 이름|성경에 나오는 나무|잼이나 말려서 먹어요|초성은 {초성}'],
['fruit', 'hard', '석류', '🍎', '알갱이가 루비 같아요|그리스 신화에 나와요|씨가 아주 많아요|초성은 {초성}'],
['fruit', 'easy', '대추', '🌰', '가을에 붉게 익어요|삼계탕에 들어가요|말려서 차로 끓여요|초성은 {초성}'],
['fruit', 'normal', '앵두', '🍒', '봄에 가장 먼저 익어요|노래 "○○ 따먹기"가 있어요|작은 나무 열매|초성은 {초성}'],
['fruit', 'normal', '매실', '🍏', '5월에 따서 장을 담가요|신맛으로 청을 담가요|매화꽃이 진 뒤 열려요|초성은 {초성}'],
['fruit', 'easy', '유자', '🍋', '차로 마셔요|껍질이 울퉁불퉁해요|남쪽 지방에서 나요|초성은 {초성}'],
['fruit', 'easy', '키위', '🥝', '뉴질랜드가 원산지|속이 초록색|씨가 까맣고 작아요|초성은 {초성}'],
['fruit', 'easy', '망고', '🥭', '열대 과일의 왕|빙수 토핑으로 인기|달콤한 향이 강해요|초성은 {초성}'],
['fruit', 'easy', '블루베리', '🫐', '눈에 좋다고 알려졌어요|요거트에 올려 먹어요|미국이 원산지|초성은 {초성}'],
['fruit', 'normal', '오디', '🫐', '뽕나무 열매예요|손이 보라색으로 물들어요|5월에 익어요|초성은 {초성}'],
['fruit', 'easy', '방울토마토', '🍅', '한입에 쏙 들어가요|샐러드 단골|토마토의 작은 친구|초성은 {초성}'],
['fruit', 'easy', '아보카도', '🥑', '멕시코가 원산지|버터처럼 부드러워요|토스트에 올려 먹어요|초성은 {초성}'],
['fruit', 'easy', '한라봉', '🍊', '꼭지가 볼록 튀어나왔어요|제주도에서 나요|겨울에 먹어요|초성은 {초성}'],
['fruit', 'easy', '청포도', '🍇', '송이째 달려요|새콤달콤해요|이름에 색이 들어가요|초성은 {초성}'],
['fruit', 'easy', '샤인머스캣', '🍇', '요즘 인기 많은 품종|향이 아주 좋아요|봉지를 씌워 키워요|초성은 {초성}'],
['fruit', 'normal', '풋사과', '🍏', '익지 않아 신맛이 강해요|여름에 나와요|이름에 "풋"이 들어가요|초성은 {초성}'],
['fruit', 'easy', '자몽', '🍊', '쓴맛이 조금 있어요|다이어트 식단에 자주 올라요|이름에 "몽"이 들어가요|초성은 {초성}'],
['fruit', 'normal', '라임', '🍋', '소다에 넣어 마셔요|레몬보다 작아요|이름이 색깔 이름으로도 쓰여요|초성은 {초성}'],
['fruit', 'normal', '산딸기', '🍓', '산에서 저절로 자라요|잼으로 만들면 맛있어요|알갱이가 모여 있어요|초성은 {초성}'],
['fruit', 'hard', '구스베리', '🫐', '초록 줄무늬가 있는 작은 열매예요|잼이나 파이에 넣어요|속이 물컹하고 신맛이 나요|영국에서 많이 길러요'],
['fruit', 'normal', '거봉', '🍇', '알이 아주 굵어요|씨가 두세 개 들어요|포도 품종이에요|초성은 {초성}'],
['fruit', 'normal', '복분자', '🫐', '술을 담그는 재료|6월에 익어요|"남자의 기운"에 좋다는 말|초성은 {초성}'],
['fruit', 'hard', '머루', '🍇', '깊은 산 덩굴에서 열려요|작은 포도 같아요|동화에 자주 나와요|초성은 {초성}'],
['fruit', 'hard', '다래', '🥝', '산 덩굴에서 열려요|속이 초록색|키위의 사촌|초성은 {초성}'],
['fruit', 'normal', '호두', '🌰', '속살이 곱슬곱슬해요|과자와 빵에 넣어요|가을에 산에서 주워요|기름이 많아 고소해요'],
['fruit', 'normal', '야자', '🥥', '열대 섬에서 자라요|속에 물이 들어 있어요|껍질이 아주 단단해요|초성은 {초성}'],
['fruit', 'normal', '파파야', '🥭', '씨가 검고 많아요|열대 과일이에요|덜 익으면 샐러드로 먹어요|초성은 {초성}'],
['fruit', 'hard', '구아바', '🍐', '하와이에서 인기|잼으로 만들어요|향이 강해요|초성은 {초성}'],
['fruit', 'hard', '리치', '🍒', '중국에서 온 과일|껍질에 혹이 있어요|속이 하얗고 달아요|초성은 {초성}'],
['fruit', 'hard', '두리안', '🥥', '동남아에서 "과일의 왕"|냄새가 강해 호불호가 갈려요|가시가 많아요|초성은 {초성}'],
['fruit', 'hard', '망고스틴', '🍇', '속이 하얀 마늘 모양|태국에서 유명해요|껍질이 보라색이에요|초성은 {초성}'],
['fruit', 'normal', '용과', '🍈', '선인장 열매예요|속이 흰색이나 빨강|동남아에서 나요|초성은 {초성}'],
['fruit', 'normal', '패션프루트', '🥝', '씨가 가득 들어 있어요|새콤한 주스 재료|이름에 "패션"이 들어가요|초성은 {초성}'],
['fruit', 'normal', '크랜베리', '🫐', '미국 추수감사절 소스|말려서 먹기도 해요|새콤하고 조금 떫어요|초성은 {초성}'],
['fruit', 'normal', '피스타치오', '🥜', '껍질이 벌어져 있어요|속이 연두색이에요|아이스크림 맛으로도 나와요|소금에 절여 먹어요'],
['fruit', 'normal', '블랙베리', '🫐', '덤불에서 자라요|잼으로 만들어요|이름에 "검정"이 들어가요|초성은 {초성}'],
['fruit', 'normal', '람부탄', '🍒', '동남아 과일이에요|털이 난 껍질|속이 흰색이에요|초성은 {초성}'],
['fruit', 'normal', '도토리', '🌰', '모자 같은 껍질을 쓰고 있어요|다람쥐가 모아 둬요|떫어서 그냥은 못 먹어요|동그랗고 갈색이에요'],
['fruit', 'hard', '홍시', '🍊', '물렁하게 익은 감|얼려 먹기도 해요|이름에 "붉을 홍"이 들어가요|초성은 {초성}'],
['fruit', 'easy', '곶감', '🍊', '꼬치에 꿰어 말렸어요|쫀득하고 달아요|겨울 간식이에요|초성은 {초성}'],
['fruit', 'normal', '금귤', '🍊', '아주 작은 감귤류|껍질째 먹어요|청으로 담가요|초성은 {초성}'],
['fruit', 'hard', '모과', '🍐', '향이 아주 강해요|차로 끓여 마셔요|못생긴 과일로 유명해요|초성은 {초성}'],
['fruit', 'hard', '탱자', '🍋', '울타리로 심어요|냄새가 독해요|가시가 있어요|초성은 {초성}'],
['fruit', 'hard', '비파', '🍑', '잎이 커요|5월에 익어요|남쪽 지방에서 자라요|초성은 {초성}'],
['fruit', 'easy', '코코넛', '🥥', '섬나라 기념품|속에 물이 들어 있어요|하얀 살로 우유를 만들어요|초성은 {초성}'],
['fruit', 'normal', '올리브', '🫒', '기름을 짜서 요리에 써요|지중해에서 많이 나요|짠맛이 나요|피자에 올려 먹어요'],
['fruit', 'hard', '아로니아', '🫐', '검은 열매 슈퍼푸드|주스로 마셔요|떫은 맛이 있어요|초성은 {초성}'],
['fruit', 'hard', '블랙커런트', '🫐', '유럽에서 인기|잼으로 만들어요|이름에 "검정"이 들어가요|초성은 {초성}'],
['fruit', 'easy', '은행', '🌰', '가을 길에 떨어져 냄새가 나요|속살이 노랗고 쫀득해요|구워 먹거나 식탁에 올려요|많이 먹으면 안 좋아요'],
['fruit', 'normal', '대추야자', '🌰', '사막 나라에서 나요|쭈글쭈글하고 달아요|갈색이고 길쭉해요|이슬람 사람들이 즐겨 먹어요'],
['fruit', 'normal', '키위베리', '🥝', '포도알만 한 크기예요|한입에 두세 알 먹어요|속이 초록색이에요|껍질째 먹어요'],
['fruit', 'normal', '허니듀', '🍈', '속이 연두색이에요|껍질이 매끈해요|달콤하고 향이 좋아요|서양 멜론이에요'],
['fruit', 'hard', '노니', '🍈', '열대 섬에서 나요|냄새가 아주 독특해요|주스로 갈아 마셔요|울퉁불퉁하고 하얀색이에요'],
['fruit', 'hard', '브레드프루트', '🍈', '빵 같은 맛이 나요|열대 섬에서 나요|한 알이 공만 해요|껍질이 초록색이고 울퉁불퉁해요'],
['fruit', 'normal', '황도', '🍑', '속살이 노란 복숭아|통조림 단골|이름에 "누를 황"이 들어가요|초성은 {초성}'],
['fruit', 'normal', '백도', '🍑', '속살이 하얀 복숭아|부드러운 식감|이름에 "흰 백"이 들어가요|초성은 {초성}'],
['fruit', 'hard', '카카오', '🥥', '초콜릿의 원료|열대 나무 열매|씨가 커요|초성은 {초성}'],
['fruit', 'hard', '아사이베리', '🫐', '아마존에서 나요|슈퍼푸드로 유명|작고 검은 열매|초성은 {초성}'],
['fruit', 'hard', '타마릴로', '🍅', '알이 달걀처럼 생겼어요|껍질을 벗기면 주황색이에요|잼이나 소스에 넣어요|뉴질랜드에서 많이 먹어요'],
['fruit', 'hard', '으름', '🍌', '산 덩굴에서 열려요|껍질이 벌어져요|속이 하얗고 달아요|초성은 {초성}'],
['fruit', 'hard', '돌배', '🍐', '야생에서 자라는 배|작고 딱딱해요|산에서 볼 수 있어요|초성은 {초성}'],
['fruit', 'hard', '산사', '🍒', '가을에 붉게 익어요|약재로 써요|붉고 작아요|초성은 {초성}'],
['fruit', 'hard', '개복숭아', '🍑', '야생에서 자라는 복숭아|작고 신맛이 강해요|효소를 담가요|초성은 {초성}'],
['fruit', 'hard', '꾸지뽕', '🍒', '잎으로 차를 만들어요|붉은 열매가 열려요|뽕나무과 식물|초성은 {초성}'],
['fruit', 'normal', '잭프루트', '🍈', '세계에서 가장 큰 나무 열매|동남아에서 나요|빵 같은 맛|초성은 {초성}'],
['fruit', 'normal', '스타프루트', '🍈', '단면이 별 모양|열대 과일|신맛이 있어요|초성은 {초성}'],
['fruit', 'hard', '사포테', '🍈', '"커스터드 사과"라는 별명|열대 과일|씨가 검어요|초성은 {초성}'],
['fruit', 'normal', '롱안', '🍒', '리치와 비슷해요|동남아 과일|속이 투명해요|초성은 {초성}'],
['fruit', 'hard', '체리모야', '🍈', '이름에 두 과일이 합쳐졌어요|열대 과일|속이 하얗고 씨가 많아요|초성은 {초성}'],
['fruit', 'normal', '포멜로', '🍊', '가장 큰 감귤류|설날 선물로 나와요|껍질이 아주 두꺼워요|초성은 {초성}'],
['fruit', 'hard', '페피노', '🍈', '보라색에 노란 줄무늬가 있어요|알이 달걀만 해요|남아메리카가 고향이에요|오이처럼 아삭해요'],
['fruit', 'hard', '그라비올라', '🍈', '겉이 가시처럼 울퉁불퉁해요|속이 하얗고 시큼해요|열대 지방에서 나요|잎이 뒤집어진 차로도 마셔요'],
['fruit', 'hard', '살락', '🍈', '뱀 비늘처럼 생겼어요|갈색 껍질이 겹겹이 붙어 있어요|속이 하얗고 단맛이 나요|동남아에서 나요'],
['fruit', 'hard', '랑삿', '🧄', '마늘쪽처럼 생긴 알이 모여 있어요|속이 투명하고 달아요|동남아에서 나요|신맛도 조금 나요'],
['fruit', 'hard', '아세롤라', '🍒', '알이 빨갛고 체리처럼 생겼어요|신맛이 아주 강해요|비스타민이 아주 많아요|서인도 제도에서 나요'],
['fruit', 'hard', '쿠푸아수', '🍈', '알이 아주 크고 길쭉해요|껍질이 갈색이고 울퉁불퉁해요|속이 하얗고 시큼해요|아마존에서 나요'],
['fruit', 'easy', '아몬드', '🥜', '껍질을 깨면 안이 갈색이에요|과자와 우유에 넣어요|꽃이 분홍색으로 펴요|한 알이 손톱만 해요'],
['fruit', 'normal', '골드키위', '🥝', '속이 노란 키위|달콤하고 비싸요|이름에 "금"이 들어가요|초성은 {초성}'],
['fruit', 'normal', '산수유', '🍒', '봄에 노란 꽃이 펴요|약재로 쓰여요|붉은 열매가 열려요|초성은 {초성}'],
['fruit', 'normal', '오미자', '🍒', '다섯 가지 맛이 난다는 이름|차로 마셔요|붉게 익어요|초성은 {초성}'],
['fruit', 'normal', '구기자', '🍒', '말려서 차로 마셔요|약재로 유명|작고 빨간 열매|초성은 {초성}'],
['animal', 'easy', '강아지', '🐶', '멍멍 하고 울어요|사람을 잘 따라요|꼬리를 흔들어요|초성은 {초성}'],
['animal', 'easy', '고양이', '🐱', '야옹 하고 울어요|쥐를 잡아요|도도한 성격이에요|초성은 {초성}'],
['animal', 'easy', '토끼', '🐰', '깡충깡충 뛰어요|당근을 좋아해요|달에서 방아 찧는 옛이야기|초성은 {초성}'],
['animal', 'easy', '곰', '🐻', '겨울잠을 자요|꿀을 좋아해요|동화 속 주인공이에요|{수}예요'],
['animal', 'easy', '판다', '🐼', '대나무를 먹어요|중국 대표 동물|느긋한 성격이에요|초성은 {초성}'],
['animal', 'easy', '여우', '🦊', '꾀 많은 동물로 나와요|영리해요|닭을 물어 가요|초성은 {초성}'],
['animal', 'easy', '돼지', '🐷', '꿀꿀 하고 울어요|저금통 모양으로 만들어요|동물농장에 살아요|초성은 {초성}'],
['animal', 'easy', '소', '🐮', '음메 하고 울어요|우유를 짜요|뿔이 있고 논을 갈아요|{수}예요'],
['animal', 'easy', '호랑이', '🐯', '옛이야기 산신령으로 나와요|용맹한 동물|"범"이라고도 불러요|초성은 {초성}'],
['animal', 'easy', '사자', '🦁', '백수의 왕|초원의 대장|큰 소리로 포효해요|초성은 {초성}'],
['animal', 'easy', '코끼리', '🐘', '코가 아주 길어요|몸집이 가장 커요|아프리카에 살아요|초성은 {초성}'],
['animal', 'easy', '원숭이', '🐵', '나무를 잘 타요|바나나를 좋아해요|장난꾸러기예요|초성은 {초성}'],
['animal', 'easy', '닭', '🐔', '꼬끼오 하고 울어요|달걀을 낳아요|아침 알람 역할|{수}예요'],
['animal', 'easy', '오리', '🦆', '꽥꽥 하고 울어요|헤엄을 잘 쳐요|부리가 넓어요|초성은 {초성}'],
['animal', 'easy', '개구리', '🐸', '개굴개굴 울어요|올챙이에서 변해요|파리를 잡아먹어요|초성은 {초성}'],
['animal', 'easy', '물고기', '🐟', '물속에 살아요|지느러미로 헤엄쳐요|비늘이 있어요|초성은 {초성}'],
['animal', 'easy', '쥐', '🐭', '찍찍 하고 울어요|치즈를 좋아해요|고양이를 만나면 도망가요|{수}예요'],
['animal', 'easy', '꿀벌', '🐝', '윙윙 소리를 내요|꽃에서 꿀을 모아요|침에 독이 있어요|초성은 {초성}'],
['animal', 'easy', '병아리', '🐤', '삐약삐약 울어요|달걀에서 깨어나요|노란 솜털이 있어요|초성은 {초성}'],
['animal', 'easy', '참새', '🐦', '짹짹 울어요|동네에서 흔해요|쌀알을 쪼아 먹어요|초성은 {초성}'],
['animal', 'easy', '비둘기', '🕊️', '공원에서 흔해요|평화의 상징|구구 하고 울어요|초성은 {초성}'],
['animal', 'easy', '염소', '🐐', '메에 하고 울어요|산에서 풀을 먹어요|수염이 있어요|초성은 {초성}'],
['animal', 'easy', '양', '🐑', '메에 하고 울어요|털로 옷을 만들어요|목동이 돌봐요|{수}예요'],
['animal', 'easy', '말', '🐴', '히힝 하고 울어요|달리기가 아주 빨라요|발굽 소리가 나요|{수}예요'],
['animal', 'easy', '뱀', '🐍', '다리가 없어요|혀를 날름거려요|땅속에서 겨울을 나요|{수}예요'],
['animal', 'easy', '거북이', '🐢', '느릿느릿 걸어요|등껍질이 단단해요|토끼와 경주한 옛이야기|초성은 {초성}'],
['animal', 'easy', '나비', '🦋', '애벌레에서 변해요|꽃밭을 날아다녀요|날개에 가루가 묻어요|초성은 {초성}'],
['animal', 'easy', '개미', '🐜', '줄지어 걸어요|무거운 것을 나르는 힘|여름에 먹이를 모아요|초성은 {초성}'],
['animal', 'easy', '거위', '🪿', '닭과 함께 길러요|알이 큼직해요|사람을 쫓아오기도 해요|초성은 {초성}'],
['animal', 'easy', '무당벌레', '🐞', '진딧물을 잡아먹어요|농부의 친구|이파리 위에 살아요|초성은 {초성}'],
['animal', 'easy', '달팽이', '🐌', '집을 등에 지고 다녀요|비 온 뒤에 나와요|아주 느리게 기어요|초성은 {초성}'],
['animal', 'easy', '다람쥐', '🐿️', '도토리를 모아요|나무를 잘 타요|겨울 먹이를 준비해요|초성은 {초성}'],
['animal', 'easy', '까치', '🐦‍⬛', '까악 하고 울어요|설날 아침에 울면 좋은 일이 생긴대요|나뭇가지로 둥지를 틀어요|초성은 {초성}'],
['animal', 'easy', '고래', '🐳', '바다에서 가장 커요|물을 뿜어 올려요|노래를 부르는 동물|초성은 {초성}'],
['animal', 'normal', '기린', '🦒', '목이 아주 길어요|아프리카에서 살아요|높은 나뭇잎을 먹어요|초성은 {초성}'],
['animal', 'normal', '얼룩말', '🦓', '아프리카 초원에 살아요|무리 지어 다녀요|달리기가 빨라요|초성은 {초성}'],
['animal', 'normal', '펭귄', '🐧', '남극에 살아요|뒤뚱뒤뚱 걸어요|헤엄을 잘 쳐요|초성은 {초성}'],
['animal', 'normal', '돌고래', '🐬', '바다의 천재|점프 묘기를 보여 줘요|사람을 좋아해요|초성은 {초성}'],
['animal', 'normal', '상어', '🦈', '날카로운 이빨|바다의 포식자|영화 "죠스"에 나와요|초성은 {초성}'],
['animal', 'normal', '사슴', '🦌', '산타의 썰매를 끌어요|숲속에 살아요|뿔이 멋져요|초성은 {초성}'],
['animal', 'normal', '부엉이', '🦉', '밤에 사냥해요|고개를 크게 돌려요|지혜의 상징|초성은 {초성}'],
['animal', 'normal', '앵무새', '🦜', '말을 따라 해요|부리가 굽었어요|열대 숲에 살아요|초성은 {초성}'],
['animal', 'normal', '고릴라', '🦍', '영장류 중 몸집이 커요|가슴을 두드려요|정글에 살아요|초성은 {초성}'],
['animal', 'normal', '낙타', '🐫', '사막의 탈것|등에 혹이 있어요|물을 오래 참아요|초성은 {초성}'],
['animal', 'normal', '하마', '🦛', '입이 아주 커요|물속에 잠겨 지내요|땀이 분홍색이에요|초성은 {초성}'],
['animal', 'normal', '코뿔소', '🦏', '뿔이 하나 있어요|피부가 두꺼워요|초원에 살아요|초성은 {초성}'],
['animal', 'normal', '게', '🦀', '옆으로 걸어요|바다 갑각류|등딱지가 단단해요|{수}예요'],
['animal', 'normal', '문어', '🐙', '다리가 여덟|먹물을 뿜어요|바위 틈에 숨어요|초성은 {초성}'],
['animal', 'hard', '카멜레온', '🦎', '색깔을 바꿔요|나무 위에 사는 파충류|눈이 따로따로 움직여요|초성은 {초성}'],
['animal', 'normal', '고슴도치', '🦔', '등에 가시가 있어요|공처럼 말아요|밤에 활동해요|초성은 {초성}'],
['animal', 'normal', '너구리', '🦝', '검은 눈가면을 썼어요|쓰레기통을 뒤져요|야행성 동물|초성은 {초성}'],
['animal', 'hard', '비버', '🦫', '댐을 만들어요|나무를 갉아요|강가에 집을 지어요|초성은 {초성}'],
['animal', 'normal', '독수리', '🦅', '높이 날아요|날카로운 눈|산 위의 사냥꾼|초성은 {초성}'],
['animal', 'hard', '백조', '🦢', '호수에 살아요|우아한 긴 목|발레 "○의 호수"로 유명해요|초성은 {초성}'],
['animal', 'hard', '홍학', '🦩', '한 다리로 서요|새우를 먹어 분홍색이 돼요|긴 목을 구부려요|초성은 {초성}'],
['animal', 'hard', '공작', '🦚', '깃을 부채처럼 펴요|인도가 고향|깃에 눈 모양 무늬|초성은 {초성}'],
['animal', 'hard', '전갈', '🦂', '집게발이 있어요|꼬리에 독침이 있어요|사막에 살아요|초성은 {초성}'],
['animal', 'normal', '거미', '🕷️', '다리가 여덟|줄을 뽑아 집을 지어요|먹이를 기다려요|초성은 {초성}'],
['animal', 'normal', '오징어', '🦑', '먹물을 뿜어요|다리가 열|바다에 살아요|초성은 {초성}'],
['animal', 'normal', '지렁이', '🪱', '흙속에 살아요|비 온 뒤에 나와요|밭을 부드럽게 해요|초성은 {초성}'],
['animal', 'normal', '메뚜기', '🦗', '풀밭에 살아요|폴짝폴짝 뛰어요|벼를 갉아먹어요|초성은 {초성}'],
['animal', 'normal', '악어', '🐊', '물속에서 매복해요|날카로운 이빨|가죽으로 가방을 만들어요|초성은 {초성}'],
['animal', 'normal', '수달', '🦦', '조개를 먹어요|배를 보이며 둥둥 떠요|강에서 헤엄을 잘 쳐요|초성은 {초성}'],
['animal', 'normal', '티라노사우루스', '🦖', '가장 사나운 공룡|앞발이 아주 짧아요|영화 "쥬라기 공원"|초성은 {초성}'],
['animal', 'normal', '늑대', '🐺', '무리 지어 사냥해요|울음소리로 소통해요|"양치기 소년" 이야기|초성은 {초성}'],
['animal', 'normal', '표범', '🐆', '빠르게 달려요|나무를 잘 타요|점무늬 가죽|초성은 {초성}'],
['animal', 'hard', '두꺼비', '🐸', '개구리와 닮았어요|피부가 울퉁불퉁해요|"황소와 ○○" 옛이야기|초성은 {초성}'],
['animal', 'hard', '오랑우탄', '🦧', '붉은 털이 나요|팔이 아주 길어요|보르네오 섬에 살아요|초성은 {초성}'],
['animal', 'hard', '나무늘보', '🦥', '아주 느리게 움직여요|나무에 거꾸로 매달려요|일주일에 한 번만 볼일을 봐요|초성은 {초성}'],
['animal', 'hard', '알파카', '🦙', '안데스 산맥에 살아요|털이 복슬복슬해요|라마보다 작아요|초성은 {초성}'],
['animal', 'hard', '라마', '🦙', '짐을 나르는 동물|안데스 산맥에 살아요|알파카보다 커요|초성은 {초성}'],
['animal', 'hard', '순록', '🦌', '산타 할아버지가 끌고 다녀요|북쪽 지방에 살아요|이끼를 먹어요|초성은 {초성}'],
['animal', 'hard', '물범', '🦭', '북극 바다에 살아요|둥글고 통통해요|물고기를 먹어요|초성은 {초성}'],
['animal', 'hard', '범고래', '🐋', '무리 지어 사냥해요|바다의 포식자|영화 "프리 윌리"의 주인공과 닮았어요|초성은 {초성}'],
['animal', 'hard', '이구아나', '🦎', '열대 지방에 살아요|목 아래에 주름이 있어요|채소를 먹어요|초성은 {초성}'],
['animal', 'hard', '오소리', '🦡', '땅굴을 파요|얼굴에 흰 줄이 있어요|한밤중에 먹이를 찾아요|초성은 {초성}'],
['animal', 'hard', '스컹크', '🦨', '고약한 냄새를 뿜어요|관을 세우고 다녀요|미국에 살아요|초성은 {초성}'],
['animal', 'normal', '캥거루', '🦘', '배 주머니에 새끼를 키워요|깡충 뛰어 다녀요|호주 대표 동물|초성은 {초성}'],
['animal', 'normal', '코알라', '🐨', '유칼립투스 잎만 먹어요|하루 20시간을 자요|호주에 살아요|초성은 {초성}'],
['animal', 'hard', '칠면조', '🦃', '추수감사절 요리로 유명|부리가 커요|미국에서 많이 길러요|초성은 {초성}'],
['animal', 'hard', '도도', '🦤', '이미 사라진 새|날지 못했어요|모리셔스 섬에 살았어요|초성은 {초성}'],
['animal', 'normal', '박쥐', '🦇', '밤에 날아다녀요|동굴에 거꾸로 매달려요|초음파로 길을 찾아요|초성은 {초성}'],
['animal', 'hard', '멧돼지', '🐗', '산에서 살아요|어금니가 뾰족해요|가을에 도토리를 먹어요|초성은 {초성}'],
['animal', 'hard', '들소', '🦬', '북아메리카 초원의 대형 동물|무리 지어 이동해요|털이 북슬북슬해요|초성은 {초성}'],
['animal', 'hard', '물소', '🐃', '논밭 일을 도와요|아시아에서 기러요|뿔이 넓게 휘었어요|초성은 {초성}'],
['animal', 'hard', '매머드', '🦣', '코끼리의 먼 조상|긴 털이 나 있어요|빙하기에 살았어요|초성은 {초성}'],
['animal', 'hard', '브라키오사우루스', '🦕', '목이 아주 긴 공룡|식물을 먹었어요|몸집이 어마어마했어요|초성은 {초성}'],
['animal', 'hard', '자라', '🐢', '등껍질이 부드러워요|거북이와 닮았어요|탕으로 유명해요|초성은 {초성}'],
['animal', 'hard', '랍스터', '🦞', '집게발이 아주 커요|비싼 바다 음식|삶으면 빨개져요|초성은 {초성}'],
['animal', 'normal', '새우', '🦐', '등을 굽혀요|낚시 미끼로도 써요|바다에서 살아요|초성은 {초성}'],
['animal', 'normal', '복어', '🐡', '위험하면 몸이 부풀어요|맛있지만 독이 있어요|요리사가 꼭 자격증이 필요해요|초성은 {초성}'],
['animal', 'hard', '굴', '🦪', '바위에 붙어 살아요|겨울 별미로 인기|껍질이 아주 단단해요|{수}예요'],
['animal', 'hard', '소라', '🐚', '나선 모양 집에 살아요|삶아서 꼬치로 먹어요|바다에서 잡아요|초성은 {초성}'],
['animal', 'hard', '불가사리', '⭐', '다리가 다섯|바다 밑에 붙어 살아요|별 모양 생물|초성은 {초성}'],
['animal', 'hard', '해파리', '🪼', '몸이 물처럼 투명해요|촉수에 독이 있어요|해수욕장에 나타나요|초성은 {초성}'],
['animal', 'hard', '수탉', '🐓', '새벽에 울어요|암컷과 이름이 달라요|볏이 있어요|초성은 {초성}'],
['animal', 'hard', '장수풍뎅이', '🪲', '뿔이 있고 힘이 세요|여름밤 불빛에 날아와요|아이들이 키우기도 해요|초성은 {초성}'],
['animal', 'hard', '바퀴벌레', '🪳', '어두운 곳에 숨어요|아주 빨리 달려요|살충제로 잡아요|초성은 {초성}'],
['animal', 'normal', '모기', '🦟', '여름밤에 귀에 앵앵거려요|피를 빨아요|물린 자리가 가려워요|초성은 {초성}'],
['animal', 'normal', '애벌레', '🐛', '나비가 되기 전 모습|잎을 갉아 먹어요|꼬물꼬물 기어요|초성은 {초성}'],
['thing', 'easy', '의자', '🪑', '앉는 곳|다리가 네 개|책상과 짝꿍|교실에 있어요'],
['thing', 'easy', '침대', '🛏️', '잠자는 곳|베개와 이불이 있어요|꿈나라로 가는 곳|하루의 끝'],
['thing', 'easy', '책', '📖', '글자가 가득해요|도서관에 많아요|지식 창고|읽는 물건'],
['thing', 'easy', '연필', '✏️', '글씨 쓰는 도구|지우개 친구|나무 몸통|깎아서 써요'],
['thing', 'easy', '가방', '🎒', '등에 메요|책을 넣어요|학교 필수품|지퍼가 있어요'],
['thing', 'easy', '시계', '⌚', '시간을 알려줘요|손목에 차요|째깍째깍 소리|바늘이 세 개'],
['thing', 'easy', '휴대폰', '📱', '손안의 기계|영상과 전화를 해요|게임도 해요|잠들기 전 필수'],
['thing', 'easy', '자동차', '🚗', '네 바퀴|도로를 달려요|경적 소리가 나요|운전대를 돌려요'],
['thing', 'easy', '버스', '🚌', '정류장에 서요|사람들을 태워요|큰 차|교통카드를 찍어요'],
['thing', 'easy', '자전거', '🚲', '두 바퀴|페달을 밟아요|종을 딸랑|헬멧을 써요'],
['thing', 'easy', '비행기', '✈️', '하늘을 날아요|날개가 있어요|공항에서 타요|해외여행'],
['thing', 'easy', '우산', '☂️', '비 올 때 펴요|손잡이가 있어요|빗방울을 막아요|접었다 폈다 해요'],
['thing', 'easy', '안경', '👓', '눈에 써요|두 렌즈|눈이 나쁘면 써요|콧등에 걸쳐요'],
['thing', 'easy', '운동화', '👟', '발에 신어요|끈을 묶어요|달리기에 좋아요|도장에서 신어요'],
['thing', 'easy', '모자', '🧢', '머리에 써요|챙이 있어요|햇볕을 가려요|야구할 때 써요'],
['thing', 'easy', '숟가락', '🥄', '밥 먹을 때 써요|국물을 떠요|밥상에 놓여요|반짝이는 금속'],
['thing', 'easy', '컵', '🥛', '물을 담아요|마시는 그릇|우유를 따라요|{수}예요'],
['thing', 'easy', '풍선', '🎈', '바람을 넣어요|둥둥 떠요|터지면 펑|파티 장식'],
['thing', 'easy', '컴퓨터', '💻', '타자 치는 기계|화면과 키보드|인터넷을 해요|검색을 해요'],
['thing', 'easy', '텔레비전', '📺', '거실의 큰 화면|리모컨으로 켜요|드라마와 뉴스|가족이 모여 봐요'],
['thing', 'easy', '기차', '🚂', '철길 위를 달려요|칙칙폭폭 소리|기적 소리|긴 칸이 이어져요'],
['thing', 'easy', '양말', '🧦', '발에 신어요|두 개가 한 쌍|발을 따뜻하게|구멍이 나요'],
['thing', 'easy', '장갑', '🧤', '손에 껴요|겨울 필수품|다섯 손가락|따뜻해요'],
['thing', 'easy', '젓가락', '🥢', '두 개가 한 쌍|반찬을 집어요|나무나 금속으로 만들어요|콩 집기 놀이'],
['thing', 'easy', '가위', '✂️', '자르는 도구|두 날이 맞물려요|종이를 쓱싹|손가락 두 개를 넣어요'],
['thing', 'easy', '크레용', '🖍️', '색칠 도구|왁스로 만들어요|그림을 그려요|상자에 가득'],
['thing', 'easy', '자', '📏', '길이를 재요|눈금이 있어요|곧은 선을 그어요|{수}예요'],
['thing', 'easy', '비누', '🧼', '거품이 나요|씻을 때 써요|미끌미끌해요|향기가 나요'],
['thing', 'easy', '칫솔', '🪥', '이를 닦아요|솔이 있어요|치약과 함께|양치할 때 써요'],
['thing', 'easy', '전구', '💡', '빛을 내요|천장에 달려요|아이디어의 상징|필라멘트가 있어요'],
['thing', 'easy', '열쇠', '🔑', '문을 열어요|작고 반짝여요|잃어버리면 큰일|쇠로 만들어요'],
['thing', 'easy', '망치', '🔨', '못을 박아요|수리할 때 써요|무거워요|두드려요'],
['thing', 'easy', '기타', '🎸', '줄을 튕겨요|현악기|밴드에서 켜요|소리가 멋져요'],
['thing', 'easy', '퍼즐', '🧩', '조각을 맞춰요|한 그림을 완성해요|머리를 써요|인내가 필요해요'],
['thing', 'hard', '붓', '🖌️', '먹물을 묻혀요|글씨와 그림을 그려요|손잡이가 길어요|{수}예요'],
['thing', 'normal', '화장지', '🧻', '두루마리예요|화장실에 있어요|부드러워요|롤로 말려 있어요'],
['thing', 'hard', '피아노', '🎹', '건반을 눌러요|검은 건반과 흰 건반|건반이 88개|연주해요'],
['thing', 'hard', '드럼', '🥁', '두드려요|채로 쳐요|쿵덕쿵덕 소리|밴드의 심장'],
['thing', 'hard', '트럼펫', '🎺', '입으로 불어요|금빛 관악기|행진곡에 나와요|버튼 세 개'],
['thing', 'hard', '바이올린', '🎻', '활로 켜요|네 줄|오케스트라에서 켜요|어깨에 올려요'],
['thing', 'hard', '카메라', '📷', '찰칵 소리|사진을 찍어요|렌즈가 있어요|추억을 저장해요'],
['thing', 'hard', '마이크', '🎤', '노래할 때 써요|소리를 크게 해요|손에 쥐어요|가수가 잡아요'],
['thing', 'normal', '주사위', '🎲', '던지면 숫자가 나와요|여섯 면|보드게임 필수|점이 찍혀 있어요'],
['thing', 'normal', '거울', '🪞', '비춰 줘요|내 얼굴이 보여요|유리로 만들어요|매일 아침 봐요'],
['thing', 'normal', '양동이', '🪣', '물을 담아요|손잡이가 있어요|청소할 때 써요|철제나 플라스틱'],
['thing', 'normal', '빗자루', '🧹', '쓸어요|마녀가 타고 날아요|먼지를 모아요|청소 도구'],
['thing', 'normal', '손전등', '🔦', '어두울 때 켜요|배터리가 필요해요|캠핑 필수|불빛을 비춰요'],
['thing', 'normal', '자물쇠', '🔒', '잠그는 장치|열쇠 구멍이 있어요|도난을 막아요|단단해요'],
['thing', 'hard', '톱', '🪚', '나무를 잘라요|날이 날카로워요|손잡이가 있어요|{수}예요'],
['thing', 'hard', '드라이버', '🪛', '나사를 조여요|공구통에 들어 있어요|십자와 일자 모양|손잡이를 돌려요'],
['thing', 'hard', '자석', '🧲', '쇠를 끌어당겨요|빨강과 파랑|냉장고에 붙여요|N극 S극'],
['thing', 'hard', '화분', '🪴', '식물을 키워요|창가에 둬요|물을 줘요|흙이 들어 있어요'],
['thing', 'normal', '주전자', '🫖', '물을 끓여요|주둥이가 있어요|차를 따라요|김이 모락모락'],
['thing', 'normal', '냉장고', '🧊', '음식을 시원하게 보관해요|문을 열면 불이 켜져요|주방에 있어요|고장 나면 큰일'],
['thing', 'normal', '세탁기', '🧺', '빨래를 해요|물과 세제가 필요해요|돌아가며 빨아요|주말에 돌려요'],
['thing', 'normal', '전기밥솥', '🍚', '밥을 지어요|김이 모락모락|취사 버튼을 눌러요|주방 가전'],
['thing', 'normal', '전자레인지', '♨️', '음식을 데워요|전파로 익혀요|삑 소리가 나요|주방 가전'],
['thing', 'normal', '선풍기', '🌀', '바람을 일으켜요|여름 필수|날개가 돌아요|목이 좌우로 흔들려요'],
['thing', 'normal', '인형', '🧸', '안고 자요|아이들이 좋아해요|솜이 들어 있어요|선물로 줘요'],
['thing', 'normal', '공', '⚽', '차고 던지는 물건|운동장에서 놀아요|둥글어요|{수}예요'],
['thing', 'hard', '훌라후프', '⭕', '허리로 돌려요|둥근 고리|몸을 흔들어요|운동 기구'],
['thing', 'hard', '호루라기', '📢', '불면 소리가 나요|체육 시간에 써요|심판이 불어요|삐익 소리'],
['thing', 'hard', '팽이', '🌀', '돌리면 빙글빙글|채로 쳐요|겨울 놀이|오래 도는 사람이 이겨요'],
['thing', 'hard', '연', '🪁', '바람을 타고 날아요|실을 잡아요|겨울 놀이|하늘 높이 띄워요'],
['thing', 'hard', '저금통', '🐷', '동전을 모아요|돼지 모양이 많아요|깨서 꺼내요|용돈을 넣어요'],
['thing', 'normal', '달력', '📅', '날짜를 봐요|벽에 걸어요|한 장씩 넘겨요|12월이 마지막'],
['thing', 'normal', '지우개', '⬜', '연필로 쓴 걸 지워요|고무로 만들어요|틀리면 써요|가방에 있어요'],
['thing', 'hard', '로켓', '🚀', '우주로 날아가요|카운트다운을 세요|불꽃을 뿜어요|달나라'],
['thing', 'hard', '렌치', '🔧', '볼트를 조여요|공구통에 있어요|크기가 여러 가지|수리할 때 써요'],
['thing', 'hard', '사다리', '🪜', '높은 곳에 오를 때 써요|발판이 여러 개|기대어 세워요|페인트 칠할 때'],
['thing', 'hard', '망원경', '🔭', '멀리 보는 도구|별을 봐요|렌즈가 두 개|천문대에 있어요'],
['thing', 'hard', '현미경', '🔬', '아주 작은 걸 봐요|과학실에 있어요|렌즈로 확대해요|세포를 봐요'],
['thing', 'hard', '온도계', '🌡️', '더위와 추위를 재요|몸에 넣기도 해요|눈금이 있어요|열이 있으면 올라가요'],
['thing', 'hard', '저울', '⚖️', '무게를 재요|양팔이 있어요|시장에 있어요|kg으로 표시해요'],
['thing', 'hard', '돋보기', '🔍', '작은 글씨를 크게 봐요|손잡이가 있어요|할아버지가 써요|탐정이 들어요'],
['thing', 'hard', '부채', '🪭', '더울 때 부쳐요|접었다 펴요|바람을 일으켜요|춤에 쓰여요'],
['thing', 'hard', '빗', '🪮', '머리를 정리해요|이가 촘촘해요|욕실 서랍에 있어요|{수}예요'],
['thing', 'normal', '프라이팬', '🍳', '달걀을 부쳐요|기름을 둘러요|손잡이가 있어요|뚜껑도 있어요'],
['thing', 'normal', '냄비', '🍲', '국을 끓여요|뚜껑이 있어요|인덕션에 올려요|주방에 있어요'],
['thing', 'hard', '도마', '🪵', '칼로 썰 때 받쳐요|나무로 만들어요|주방에 있어요|자주 씻어야 해요'],
['thing', 'normal', '접시', '🍽️', '음식을 담아요|둥글고 납작해요|식탁에 올려요|깨지기 쉬워요'],
['thing', 'normal', '포크', '🍴', '찍어 먹어요|이빨이 여러 개|서양 식사에 써요|스파게티와 함께'],
['thing', 'normal', '물병', '🥤', '물을 담아 다녀요|뚜껑을 닫아요|운동할 때 챙겨요|텀블러와 비슷해요'],
['thing', 'normal', '빨대', '🥤', '음료를 빨아 마셔요|구멍이 하나|일회용이 많아요|환경을 생각해 종이로도'],
['thing', 'hard', '소화기', '🧯', '불을 끌 때 써요|빨간 통이에요|복도에 있어요|소방 안전'],
['thing', 'normal', '치약', '🪥', '칫솔에 묻혀요|거품이 나요|민트 향이 나요|이를 닦아요'],
['thing', 'normal', '샴푸', '🧴', '머리를 감아요|거품이 나요|욕실에 있어요|향이 좋아요'],
['thing', 'normal', '욕조', '🛁', '목욕할 때 들어가요|물을 받아요|거품 목욕|미끄러워요'],
['thing', 'normal', '쓰레기통', '🗑️', '버리는 곳|뚜껑이 있어요|분리수거해요|냄새가 나요'],
['thing', 'normal', '계산기', '🧮', '숫자를 계산해요|버튼이 많아요|수학 시간에 써요|시험장에서 써요'],
['thing', 'normal', '소파', '🛋️', '푹신해요|거실에 있어요|앉아서 TV를 봐요|가족이 함께 앉아요'],
['thing', 'normal', '옷장', '🧥', '옷을 걸어 두어요|문을 열면 옷이 가득|방에 있어요|정리정돈'],
['thing', 'hard', '우체통', '📮', '편지를 넣어요|빨간 통|골목에 있어요|집배원이 모아 가요'],
['thing', 'normal', '필통', '🖊️', '연필을 담아요|지퍼로 여닫아요|가방에 넣어요|필기도구 보관'],
['thing', 'hard', '물감', '🎨', '그림을 칠해요|튜브에 들어 있어요|붓에 묻혀요|색을 섞어요'],
['thing', 'hard', '안전핀', '🧷', '옷을 고정해요|끝이 뾰족해요|기저귀에도 써요|재봉 도구'],
['thing', 'hard', '바늘', '🪡', '실을 꿰어요|옷을 꿰매요|끝이 뾰족해요|재봉에 써요'],
['thing', 'hard', '단추', '🔘', '옷을 여미어요|구멍에 끼워요|떨어지면 꿰매요|둥근 모양'],
['thing', 'normal', '지갑', '👛', '돈을 넣어요|카드도 들어요|주머니에 넣어요|잃어버리면 큰일'],
['thing', 'normal', '구두', '👞', '발에 신어요|소리가 또각또각|결혼식에 신어요|가죽으로 만들어요'],
  
  ];
  var WORD_CHO = ['\u3131','\u3132','\u3134','\u3137','\u3138','\u3139','\u3141','\u3142','\u3143','\u3145','\u3146','\u3147','\u3148','\u3149','\u314A','\u314B','\u314C','\u314D','\u314E'];
  var WORD_NUM_KO = { 1: '한', 2: '두', 3: '세', 4: '네', 5: '다섯', 6: '여섯', 7: '일곱', 8: '여덟', 9: '아홉', 10: '열' };
  function wordLetters(word) { return Array.from(String(word || '').replace(/\s+/g, '')); }
  function wordChosung(word) {
    var out = '';
    wordLetters(word).forEach(function (ch) {
      var n = ch.charCodeAt(0) - 44032;
      out += (n >= 0 && n < 11172) ? WORD_CHO[Math.floor(n / 588)] : ch;
    });
    return out;
  }
  /* 단어 그림(js/word-art.js → assets/word-art/{단어}.webp) — 이모지가 없거나 겹치던 단어용 */
  function WORD_ART_MAP(word) {
    var map = (typeof window !== 'undefined' && window.WORD_ART) ? window.WORD_ART : null;
    if (!map) return '';
    return String(map[word] || '');
  }
  function wordArt(word) { return WORD_ART_MAP(word); }
  var WORD_ITEMS = (function () {
    var seq = {};
    return WORD_RAW.map(function (r) {
      var key = r[0] + '-' + r[1];
      seq[key] = (seq[key] || 0) + 1;
      var ls = wordLetters(r[2]);
      var hints = String(r[4]).replace(/초성은 \{초성\}(?!이에요)/g, '초성은 {초성}이에요').split('|').map(function (h) {
        return h.replace(/\{초성\}/g, wordChosung(r[2]))
          .replace(/\{첫\}/g, ls[0] || '')
          .replace(/\{수\}/g, (WORD_NUM_KO[ls.length] || String(ls.length)) + ' 글자');
      });
      var art = (typeof WORD_ART_MAP === 'function' ? WORD_ART_MAP(r[2]) : '');
      return { id: key + '-' + seq[key], topic: r[0], diff: r[1], word: r[2], emoji: r[3], art: art, hints: hints };
    });
  })();

  /* ---------- ❓ 스무고개 힌트 팩 · 단어마다 6개 ----------
     표 한 줄 = ['정답단어', '큰 갈래|어디서·언제|쓰임·맛·소리|이야기|크기·감각|결정적']  (| 구분)
     여기에 기본 힌트 4개 + 글자 힌트를 더해 스무고개 20단계를 만듭니다. */
  var QUIZ_RAW = [
['사과', '나무에서 열리는 열매예요|가을에 익어요|주스나 잼으로 만들어요|백설공주가 먹고 쓰러진 그 열매예요|배와 모양이 비슷해 헷갈려요|한입 베어 물면 사각 소리가 나요'],
['바나나', '나무처럼 보이는 풀에서 열려요|열대 지방에서 나요|그냥 벗겨 먹거나 우유와 갈아 마셔요|원숭이가 좋아하는 간식으로 유명해요|참외처럼 노란 빛깔이에요|길쭉해서 손에 쥐고 먹기 좋아요'],
['포도', '덩굴에서 송이째 열려요|가을에 익어요|와인과 주스의 재료예요|여우가 못 먹어 속상한 동화에 나와요|작은 알이 모여 있어요|알을 하나씩 떼어 먹어요'],
['수박', '밭에서 덩굴로 자라요|여름에 가장 맛있어요|화채를 해 먹거나 그냥 썰어 먹어요|씨를 멀리 뱉는 놀이로 유명해요|한 통이 5kg도 넘어 아주 무거워요|두 손으로 안아야 들 수 있어요'],
['딸기', '밭에서 낮게 자라요|봄에 가장 맛있어요|케이크와 요거트에 올려요|동화 속 주인공이 딴 열매로 나와요|씨가 겉에 붙은 신기한 열매예요|꼭지가 초록 모자 같아요'],
['귤', '나무에서 열리는 열매예요|겨울에 익어요|껍질을 벗겨 그냥 먹어요|제주도 특산으로 유명해요|한 손에 두 개도 쥘 수 있어요|손으로 까면 손이 노래져요'],
['배', '나무에서 열리는 열매예요|추석 무렵에 익어요|즙을 내거나 갈아 마셔요|추석 선물 세트의 단골이에요|모양이 물방울을 닮았어요|목이 아플 때 먹으면 좋다고 해요'],
['복숭아', '나무에서 열리는 열매예요|여름에 익어요|한입 베어 물면 즙이 흘러요|봄에 분홍 꽃이 피는 나무의 열매예요|자두와 헷갈리기도 해요|솜털이 있어 만지면 부드러워요'],
['체리', '나무에서 열리는 작은 열매예요|초여름에 익어요|케이크 위에 장식으로 올려요|두 알이 한 쌍으로 달려 있어요|꼭지가 아주 길어요|한 알이 손톱만 해요'],
['레몬', '나무에서 열리는 열매예요|남쪽 나라에서 나요|차나 물에 넣어 마셔요|신맛이 너무 강해 얼굴이 찡그려져요|라임과 자주 비교돼요|껍질에서 좋은 향이 나요'],
['참외', '밭에서 덩굴로 자라요|여름에 익어요|씨를 숟가락으로 긁어 먹어요|향이 아주 달콤해요|한 손에 쏙 들어오는 크기예요|멜론과 닮아 헷갈려요'],
['토마토', '밭에서 열매로 자라요|여름에 많이 나요|케첩과 주스의 재료예요|채소인지 과일인지 논쟁이 있어요|한 알이 주먹만 해요|덜 익으면 단단하고 익으면 물러져요'],
['멜론', '밭에서 덩굴로 자라요|여름에 익어요|아이스크림 맛으로도 나와요|서양에서 온 과일이에요|참외보다 크고 무거워요|그물무늬 껍질이 있어요'],
['밤', '가시가 빽빽한 송이 안에 들어 있어요|가을에 산에서 주워요|가을에 노점에서 팔아요|가을 산행에서 주머니에 담아 와요|알이 작고 단단해요|도토리와 닮아 헷갈려요'],
['파인애플', '남쪽 나라 밭에서 자라요|열대 지방에서 나요|통조림이나 주스로 많이 먹어요|피자에 올라가는 과일이에요|한 통이 꽤 크고 무거워요|잎이 왕관처럼 위로 솟았어요'],
['오렌지', '나무에서 열리는 열매예요|겨울에 많이 나요|아침 주스로 인기예요|비타민C가 많다고 알려졌어요|귤보다 크고 단단해요|껍질을 칼로 잘라 먹어요'],
['감', '나무에서 열리는 열매예요|가을에 익어요|말려서 쫀득한 간식으로 만들어요|가을에 줄에 매달아 말리는 풍경이 유명해요|한 알이 주먹만 해요|떫은 맛이 나는 것도 있어요'],
['자두', '나무에서 열리는 열매예요|여름에 익어요|말리면 프룬이 돼요|씨가 길쭉하고 단단해요|복숭아보다 작고 매끈해요|한입에 쏙 들어가요'],
['살구', '나무에서 열리는 열매예요|초여름에 익어요|씨를 까면 향이 좋아요|씨가 골무처럼 생겼어요|복숭아의 작은 사촌 같아요|한 알이 작고 말랑해요'],
['무화과', '나무에서 열리는 열매예요|가을에 익어요|잼이나 말린 과일로 먹어요|꽃이 안 보여서 붙은 이름이에요|안이 분홍빛 알갱이로 가득해요|한 알이 계란만 해요'],
['석류', '나무에서 열리는 열매예요|가을에 익어요|알갱이를 털어 먹어요|그리스 신화에 나오는 열매예요|알갱이가 루비처럼 반짝여요|한 알이 주먹만 해요'],
['대추', '나무에서 열리는 열매예요|가을에 붉게 익어요|삼계탕에 넣거나 차로 끓여요|말려서 약재로도 써요|알이 작고 단단해요|씨가 길쭉해요'],
['앵두', '나무에서 열리는 아주 작은 열매예요|봄에 가장 먼저 익어요|그냥 따 먹거나 담가서 먹어요|노래 제목에도 나와요|한 알이 손톱만 해요|씨가 하나 들어 있어요'],
['매실', '나무에서 열리는 열매예요|초여름에 열려요|청을 담가 음료로 마셔요|매화꽃이 진 뒤에 열려요|아주 시고 떫어요|씨가 단단하고 골이 패어 있어요'],
['유자', '나무에서 열리는 열매예요|겨울에 익어요|차로 끓여 마셔요|껍질에 향이 가득해요|손으로 만지면 울퉁불퉁해요|레몬보다 향이 강해요'],
['키위', '덩굴에서 열리는 열매예요|가을에 익어요|그냥 먹거나 주스로 갈아요|뉴질랜드가 원산지예요|속이 초록색이고 씨가 까맣어요|껍질이 갈색 털로 덮여 있어요'],
['망고', '나무에서 열리는 열매예요|열대 지방에서 나요|빙수 토핑이나 주스로 먹어요|열대 과일의 왕으로 불려요|한 알이 주먹보다 커요|달콤한 향이 아주 강해요'],
['블루베리', '낮은 나무에서 열려요|여름에 익어요|요거트나 베이킹에 올려요|눈에 좋은 과일로 알려졌어요|알이 아주 작아 한 움큼도 가벼워요|미국이 원산지예요'],
['오디', '뽕나무에서 열려요|5월에 익어요|잼이나 즙으로 먹어요|손이 보라색으로 물들어요|알이 작고 물러요|뽕나무 잎은 누에가 먹어요'],
['방울토마토', '밭에서 열려요|여름에 많이 나요|샐러드에 넣어 먹어요|한입에 쏙 들어가요|토마토와 같은 가족이에요|알이 구슬만 해요'],
['아보카도', '나무에서 열리는 열매예요|멕시코가 원산지예요|토스트에 올리거나 샐러드에 넣어요|버터처럼 부드러운 맛이에요|한 알이 주먹만 해요|씨가 아주 커요'],
['한라봉', '나무에서 열리는 열매예요|겨울에 익어요|껍질을 벗겨 먹어요|제주도에서 나요|꼭지가 볼록 튀어나왔어요|귤보다 크고 달아요'],
['청포도', '덩굴에서 송이째 열려요|가을에 익어요|그냥 씻어 먹어요|이름에 색깔이 들어 있어요|포도보다 알이 크고 씨가 없어요|한 송이가 손바닥만 해요'],
['샤인머스캣', '덩굴에서 송이째 열려요|가을에 익어요|선물 세트로도 많이 팔아요|요즘 가장 인기 있는 품종이에요|알이 아주 굵고 크기가 고르다|향이 좋아 "하늘을 나는" 이름이 붙었대요'],
['풋사과', '나무에서 열리는 열매예요|여름에 따요|아직 덜 익어 신맛이 강해요|익은 것보다 알이 작고 단단해요|이름에 "풋"이 들어 있어요|초록빛 껍질에 신맛이 있어요'],
['자몽', '나무에서 열리는 열매예요|겨울에 나요|주스로 마시거나 다이어트 식단에 올라요|오렌지와 비슷하지만 쓴맛이 있어요|알이 주먹만 해요|속이 분홍색인 것도 있어요'],
['라임', '나무에서 열리는 열매예요|열대 지방에서 나요|소다나 칵테일에 넣어요|이름이 색깔 이름으로도 쓰여요|레몬보다 작아요|껍질이 얇고 향이 강해요'],
['산딸기', '산기슭 덤불에서 열려요|초여름에 익어요|잼이나 효소로 담가요|산에서 저절로 자라요|알갱이가 모여 있어요|라즈베리와 닮아 헷갈려요'],
['거봉', '덩굴에서 송이째 열려요|가을에 익어요|그냥 씻어 먹어요|포도 품종 중 하나예요|알이 아주 굵고 씨가 두세 개 들어 있어요|한 송이가 두 손으로 안을 만해요'],
['복분자', '덤불에서 열려요|초여름에 익어요|술을 담가 먹어요|"남자의 기운"에 좋다는 말이 있어요|알이 작고 진한 보라색이에요|산딸기와 닮았어요'],
['머루', '깊은 산 덩굴에서 열려요|가을에 익어요|그냥 먹거나 술을 담가요|동화와 노래에 자주 나와요|알이 작아 콩알만 해요|포도와 닮아 헷갈려요'],
['다래', '산 덩굴에서 열려요|가을에 익어요|그냥 먹거나 효소로 담가요|키위의 사촌이에요|알이 작고 털이 나 있어요|속이 초록색이에요'],
['야자', '열대 섬에서 자라요|더운 지방에서 나요|속에 든 물을 마셔요|섬나라 기념품으로 유명해요|껍질이 아주 단단하고 무거워요|한 알이 머리만 해요'],
['파파야', '나무에서 열리는 열매예요|열대 지방에서 나요|덜 익으면 샐러드로 먹어요|씨가 검고 많아요|한 알이 멜론만 해요|속이 주황색이고 부드러워요'],
['구아바', '나무에서 열리는 열매예요|열대 지방에서 나요|잼이나 주스로 만들어요|하와이에서 인기가 많아요|한 알이 사과만 해요|향이 아주 강해요'],
['리치', '나무에서 열리는 열매예요|중국이 원산지예요|그냥 까 먹어요|껍질이 혹처럼 울퉁불퉁해요|알이 작고 동글어요|롱안과 자주 비교돼요'],
['두리안', '나무에서 열리는 열매예요|동남아에서 나요|그냥 먹거나 디저트로 써요|냄새가 강해 호불호가 갈려요|한 통이 아주 크고 무거워요|가시가 빽빽해 만지면 아파요'],
['망고스틴', '나무에서 열리는 열매예요|태국에서 유명해요|그냥 까 먹어요|속이 하얀 마늘 모양이에요|알이 주먹만 해요|껍질이 보라색이에요'],
['용과', '선인장에서 열리는 열매예요|동남아에서 나요|그냥 썰어 먹어요|이름에 용이 들어 있어요|속이 흰색이나 빨강이에요|겉이 비늘 모양이에요'],
['패션프루트', '덩굴에서 열려요|열대 지방에서 나요|새콤한 주스로 마셔요|씨가 가득 들어 있어요|이름에 "패션"이 들어 있어요|껍질이 딱딱해요'],
['크랜베리', '낮은 덤불에서 열려요|가을에 익어요|소스나 말린 과일로 먹어요|미국 추수감사절 소스로 유명해요|알이 아주 작고 단단해요|새콤하고 조금 떫어요'],
['블랙베리', '덩굴 덤불에서 열려요|여름에 익어요|잼이나 파이로 만들어요|이름에 검정을 뜻하는 말이 들어 있어요|알갱이가 모여 있고 진한 보라색이에요|라즈베리와 닮아 헷갈려요'],
['람부탄', '나무에서 열리는 열매예요|동남아에서 나요|그냥 까 먹어요|껍질에 털이 나 있어요|알이 작고 동글어요|속이 흰색이고 새콤달콤해요'],
['홍시', '나무에서 열리는 열매예요|겨울철 간식이에요|얼려 먹거나 그냥 먹어요|이름에 "붉을 홍"이 들어 있어요|물렁하게 익어 흘러내려요|감과 같은 나무에서 열려요'],
['곶감', '가을에 딴 감을 말려요|겨울 간식이에요|꼬치에 꿰어 말려요|쫀득하고 달아요|한입에 물면 단단하지 않고 말랑해요|감을 꼬치에 꿰어 만든 것이에요'],
['금귤', '나무에서 열리는 열매예요|겨울에 익어요|껍질째 먹거나 청으로 담가요|아주 작아 손톱만 해요|귤의 작은 친척이에요|껍질이 얇아 그냥 씹어 먹어요'],
['모과', '나무에서 열리는 열매예요|가을에 익어요|차로 끓여 마셔요|향이 아주 강해 향수로도 써요|못생긴 과일로 유명해요|만지면 단단하고 울퉁불퉁해요'],
['탱자', '가시 있는 나무에서 열려요|가을에 익어요|그냥 먹기보다는 약으로 써요|울타리로 심는 나무의 열매예요|알이 작고 둥글어요|냄새가 아주 독해요'],
['비파', '나무에서 열리는 열매예요|5월에 익어요|그냥 까 먹어요|잎이 아주 커요|알이 작고 동글어요|남쪽 지방에서 자라요'],
['코코넛', '야자나무에서 열려요|열대 지방에서 나요|속의 물을 마시고 살은 먹어요|섬나라 기념품으로 유명해요|껍질이 아주 단단해 두드려 깨야 해요|한 알이 머리만 해요'],
['아로니아', '낮은 나무에서 열려요|가을에 익어요|주스나 차로 마셔요|검은 열매 슈퍼푸드로 유명해요|알이 아주 작고 떫어요|한 알이 콩알보다 작아요'],
['블랙커런트', '낮은 나무에서 열려요|여름에 익어요|잼이나 주스로 만들어요|유럽에서 인기가 많아요|알이 아주 작고 시큼해요|이름에 검정을 뜻하는 말이 들어 있어요'],
['황도', '나무에서 열리는 열매예요|여름에 익어요|통조림으로 많이 만나요|속살이 노란 복숭아예요|이름에 "누를 황"이 들어 있어요|백도와 짝을 이루는 이름이에요'],
['백도', '나무에서 열리는 열매예요|여름에 익어요|그냥 베어 먹거나 통조림으로 먹어요|속살이 하얀 복숭아예요|이름에 "흰 백"이 들어 있어요|황도와 짝을 이루는 이름이에요'],
['카카오', '나무에서 열리는 열매예요|열대 지방에서 나요|초콜릿의 원료예요|씨가 아주 커요|한 알이 럭비공만 해요|초콜릿을 만드는 회사 이름과도 같아요'],
['아사이베리', '야자나무에서 열려요|아마존에서 나요|주스나 볼에 넣어 먹어요|슈퍼푸드로 유명해요|알이 아주 작고 검어요|한 알이 콩알만 해요'],
['으름', '산 덩굴에서 열려요|가을에 익어요|속살을 그냥 먹어요|껍질이 벌어지면 먹을 때가 된 거예요|속이 하얗고 달아요|알이 손가락만 해요'],
['돌배', '야생 나무에서 열려요|가을에 익어요|그냥 먹거나 즙을 내요|산에서 저절로 자라는 배예요|알이 작고 딱딱해요|재배하는 배보다 신맛이 강해요'],
['산사', '가시 있는 나무에서 열려요|가을에 익어요|약재나 차로 써요|붉고 작은 열매예요|알이 콩알만 해요|한약 이름으로도 자주 듣는 나무예요'],
['개복숭아', '야생 나무에서 열려요|여름에 익어요|효소를 담가 먹어요|복숭아의 야생 친척이에요|알이 작고 신맛이 강해요|재배하는 복숭아보다 털이 많아요'],
['꾸지뽕', '가시 있는 나무에서 열려요|가을에 익어요|잎으로 차를 만들어요|붉은 열매가 열려요|알이 작고 뽕나무과 식물이에요|잎이 넓고 커요'],
['잭프루트', '나무에서 열리는 열매예요|동남아에서 나요|빵 같은 맛이 나요|세계에서 가장 큰 나무 열매예요|한 통이 20kg도 넘어요|알이 아주 크고 노란 살이에요'],
['스타프루트', '나무에서 열리는 열매예요|열대 지방에서 나요|주스로 마셔요|단면이 별 모양이에요|한 알이 주먹만 해요|신맛이 있어요'],
['사포테', '나무에서 열리는 열매예요|열대 지방에서 나요|디저트로 먹어요|커스터드 사과라는 별명이 있어요|씨가 검고 커요|속이 부드럽고 달아요'],
['롱안', '나무에서 열리는 열매예요|동남아에서 나요|그냥 까 먹어요|리치와 비슷해 헷갈려요|알이 작고 동글어요|속이 투명하고 달아요'],
['체리모야', '나무에서 열리는 열매예요|열대 지방에서 나요|그냥 쪼개 먹어요|이름에 두 과일이 합쳐졌어요|속이 하얗고 씨가 많아요|한 알이 주먹만 해요'],
['포멜로', '나무에서 열리는 열매예요|겨울에 나와요|그냥 까 먹거나 선물로 줘요|가장 큰 감귤류예요|한 알이 머리만 해요|껍질이 아주 두꺼워요'],
['골드키위', '덩굴에서 열리는 열매예요|가을에 나와요|그냥 깎아 먹어요|속이 노란 키위예요|달콤하고 값이 비싸요|이름에 "금"이 들어 있어요'],
['산수유', '나무에서 열리는 열매예요|가을에 익어요|약재나 차로 써요|봄에 노란 꽃이 먼저 펴요|붉은 알이 콩알만 해요|한약 이름으로도 자주 들어요'],
['오미자', '덩굴에서 열려요|가을에 익어요|차로 끓여 마셔요|다섯 가지 맛이 난다는 이름이에요|붉은 알이 작고 동글어요|새콤한 음료로 많이 마셔요'],
['구기자', '낮은 나무에서 열려요|가을에 익어요|말려서 차로 마셔요|약재로 아주 유명해요|알이 작고 빨개요|한 알이 쌀알보다 조금 커요'],
['강아지', '개과 동물이에요|사람과 함께 집에서 살아요|산책을 시키고 밥을 줘요|충성스러운 동물로 유명해요|한 마리가 무릎에 앉을 만해요|고양이와 라이벌이에요'],
['고양이', '고양잇과 동물이에요|집에서 사람과 살아요|밥을 주고 화장실을 치워 줘요|도도한 성격으로 유명해요|한 마리가 무릎에 앉을 만해요|강아지와 자주 비교돼요'],
['토끼', '귀가 긴 동물이에요|들판이나 집에서 살아요|당근과 건초를 먹어요|달에서 방아를 찧는다는 옛이야기가 있어요|한 마리가 두 손에 안겨요|쥐와 비슷하지만 귀가 훨씬 길어요'],
['곰', '큰 몸집의 동물이에요|산속 동굴에서 살아요|꿀을 좋아하고 겨울잠을 자요|동화 속 주인공으로 자주 나와요|한 마리가 사람보다 훨씬 커요|판다와 닮은 친척이에요'],
['판다', '곰과 친척이에요|중국 산속 대나무 숲에 살아요|대나무를 하루 종일 먹어요|중국의 대표 동물이에요|한 마리가 사람만 해요|곰과 닮았지만 훨씬 느긋해요'],
['여우', '개과 동물이에요|숲이나 들에서 살아요|닭을 물어 가기도 해요|꾀 많은 동물로 동화에 자주 나와요|한 마리가 강아지보다 조금 커요|늑대와 닮아 헷갈려요'],
['돼지', '농장에서 기르는 동물이에요|농장 우리에서 살아요|고기로 먹고 저금통 모양으로도 만들어요|꿀꿀거리는 소리로 유명해요|한 마리가 사람보다 무거워요|소와 함께 농장의 주인이에요'],
['소', '농장에서 기르는 큰 동물이에요|축사나 들판에서 살아요|우유를 짜고 논밭을 갈아요|농부의 가장 오랜 친구예요|한 마리가 사람보다 훨씬 무거워요|말과 함께 농사일을 도와요'],
['호랑이', '고양잇과 맹수예요|깊은 산속에서 살아요|사냥으로 먹이를 잡아요|옛이야기 산신령으로 자주 나와요|한 마리가 사람보다 커요|사자와 함께 가장 센 동물로 꼽혀요'],
['사자', '고양잇과 맹수예요|아프리카 초원에서 살아요|무리 지어 사냥해요|백수의 왕으로 불려요|한 마리가 사람보다 커요|호랑이와 자주 비교돼요'],
['코끼리', '육지에서 가장 큰 동물이에요|아프리카와 아시아에 살아요|풀과 나뭇잎을 먹어요|기억력이 좋은 동물로 유명해요|한 마리가 자동차만 해요|하마와 함께 큰 몸집으로 유명해요'],
['원숭이', '영장류 동물이에요|나무가 많은 숲에 살아요|과일과 나뭇잎을 먹어요|장난꾸러기로 동화에 나와요|한 마리가 사람 아이만 해요|사람과 가장 닮은 동물 중 하나예요'],
['닭', '농장에서 기르는 새예요|농장 우리에서 살아요|달걀을 낳아요|새벽에 울어 잠을 깨워요|한 마리가 두 손에 안겨요|오리와 함께 농장의 새예요'],
['오리', '물에서 사는 새예요|연못이나 강가에서 살아요|헤엄을 치고 물고기를 잡아먹어요|새끼들이 줄줄이 따라오는 모습이 유명해요|한 마리가 두 손에 안겨요|닭과 함께 농장에서 길러요'],
['개구리', '양서류 동물이에요|연못이나 논에서 살아요|파리를 잡아먹어요|올챙이에서 변한다는 것이 유명해요|한 마리가 손바닥만 해요|두꺼비와 닮아 헷갈려요'],
['물고기', '물속에 사는 동물이에요|바다나 강에서 살아요|아가미로 숨을 쉬어요|낚시의 대상이에요|손바닥만 한 것부터 사람만 한 것까지 있어요|돌고래와 헷갈리기도 해요'],
['쥐', '작은 설치류예요|집 구석이나 들에서 살아요|치즈를 좋아하고 곡식을 갉아 먹어요|고양이가 쫓아다니는 이야기가 유명해요|한 마리가 손가락만 해요|햄스터와 닮아 헷갈려요'],
['꿀벌', '곤충이에요|꽃밭과 벌집에서 살아요|꽃에서 꿀을 모아요|꿀을 얻으려고 사람이 키우기도 해요|한 마리가 손톱만 해요|말벌과 닮아 헷갈려요'],
['병아리', '새의 아기예요|닭장에서 살아요|모이를 쪼아 먹어요|부화하는 모습이 부활절과 연결돼요|한 마리가 손바닥에 쏙 들어와요|닭의 새끼예요'],
['참새', '작은 새예요|동네 나무나 처마에서 살아요|쌀알과 곡식을 쪼아 먹어요|옛이야기에서 자주 나오는 새예요|한 마리가 손바닥만 해요|까치보다 작아요'],
['비둘기', '새예요|공원과 도시에서 살아요|모이를 주면 모여들어요|평화의 상징이에요|한 마리가 두 손에 들어와요|까치와 함께 도시에서 흔해요'],
['염소', '농장에서 기르는 동물이에요|산비탈에서 풀을 먹어요|젖을 짜서 마셔요|수염이 있는 동물로 유명해요|한 마리가 사람 허리만 해요|양과 닮아 헷갈려요'],
['양', '농장에서 기르는 동물이에요|목초지에서 무리 지어 살아요|털을 깎아 옷을 만들어요|목동이 돌보는 동물로 유명해요|한 마리가 사람 허리만 해요|염소와 닮아 헷갈려요'],
['말', '농장에서 기르는 큰 동물이에요|목장이나 들판에서 살아요|사람을 태우고 짐을 나르며 경주해요|옛날에는 교통수단이었어요|한 마리가 사람보다 커요|당나귀와 닮았어요'],
['뱀', '파충류예요|풀숲이나 땅속에서 살아요|쥐를 잡아먹어요|열두 띠 동물 중 하나예요|한 마리가 팔뚝만 해요|다리가 달린 사촌과 헷갈려요'],
['거북이', '등껍질이 있는 동물이에요|물가나 바다에서 살아요|풀과 물고기를 먹어요|토끼와 경주한 옛이야기가 유명해요|한 마리가 손바닥만 해요|자라와 닮아 헷갈려요'],
['나비', '곤충이에요|꽃밭에서 살아요|꽃의 꿀을 빨아 먹어요|애벌레가 변신한다는 것이 유명해요|한 마리가 손바닥만 해요|나방과 닮아 헷갈려요'],
['개미', '곤충이에요|땅속 굴에서 살아요|먹이를 나르고 줄지어 다녀요|부지런한 동물의 대표예요|한 마리가 쌀알만 해요|벌과 함께 사회생활을 해요'],
['거위', '물에서 사는 새예요|연못이나 농장에서 살아요|알을 낳고 깃털을 써요|사람을 쫓아오는 것으로 유명해요|한 마리가 오리보다 커요|오리와 닮아 헷갈려요'],
['무당벌레', '곤충이에요|이파리 위에서 살아요|진딧물을 잡아먹어요|농부의 친구로 불려요|한 마리가 손톱만 해요|딱정벌레와 닮았어요'],
['달팽이', '껍질을 등에 진 동물이에요|풀숲이나 밭에서 살아요|이파리를 갉아 먹어요|비가 온 뒤에 나온다는 말이 있어요|한 마리가 손가락만 해요|껍질이 없는 친척과 헷갈려요'],
['다람쥐', '설치류예요|숲 나무 위에서 살아요|도토리를 모아 두고 먹어요|겨울 먹이를 모으는 부지런한 동물이에요|한 마리가 손바닥만 해요|청설모와 닮아 헷갈려요'],
['까치', '새예요|동네 나무 위에 둥지를 틀어요|곡식과 벌레를 먹어요|설날 아침에 울면 반갑다고 해요|한 마리가 두 손에 들어와요|비둘기보다 꼬리가 길어요'],
['고래', '바다에 사는 포유류예요|바다에서 살아요|플랑크톤과 작은 물고기를 먹어요|물을 뿜는 모습이 유명해요|한 마리가 배만 해요|지능이 높은 바다 동물이에요'],
['기린', '목이 긴 동물이에요|아프리카 사바나에 살아요|높은 나뭇잎을 먹어요|목이 길어 세상에서 가장 키가 커요|한 마리가 건물 이층만 해요|얼룩말과 함께 아프리카 초원에 살아요'],
['얼룩말', '줄무늬가 있는 포유류예요|아프리카 초원에 살아요|풀을 먹으며 무리 지어 다녀요|줄무늬가 저마다 다르다는 말이 있어요|한 마리가 사람보다 커요|말과 닮아 헷갈려요'],
['펭귄', '새예요|남극과 추운 바다에 살아요|물고기를 먹고 헤엄을 잘 쳐요|뒤뚱뒤뚱 걷는 모습이 유명해요|한 마리가 무릎만 해요|타조처럼 날지 못하는 새예요'],
['돌고래', '바다 포유류예요|바다에서 살아요|물고기를 먹고 점프를 해요|지능이 높아 사람과 친해요|한 마리가 사람보다 커요|고래와 닮아 헷갈려요'],
['상어', '바다 물고기예요|바다에서 살아요|물고기를 잡아먹어요|영화 죠스로 유명해요|한 마리가 사람보다 커요|돌고래와 헷갈리기도 해요'],
['사슴', '뿔이 있는 동물이에요|숲과 산에서 살아요|풀과 나뭇잎을 먹어요|산타의 썰매를 끈다는 이야기가 있어요|한 마리가 사람 허리만 해요|노루와 닮아 헷갈려요'],
['부엉이', '밤에 활동하는 새예요|숲속 나무에서 살아요|쥐를 잡아먹어요|지혜의 상징으로 여겨져요|한 마리가 팔뚝만 해요|올빼미와 닮아 헷갈려요'],
['앵무새', '열대 지방의 새예요|열대 숲에서 살아요|씨앗과 과일을 먹어요|사람 말을 따라 한다는 것이 유명해요|한 마리가 팔뚝만 해요|까치와 닮았지만 훨씬 화려해요'],
['고릴라', '영장류 동물이에요|아프리카 정글에 살아요|나뭇잎과 과일을 먹어요|가슴을 두드리는 행동이 유명해요|한 마리가 사람보다 힘이 세요|원숭이와 닮아 헷갈려요'],
['낙타', '사막 동물이에요|사막과 오아시스에서 살아요|등의 혹에 지방을 저장해요|사막의 탈것으로 불려요|한 마리가 사람보다 커요|말과 닮았지만 혹이 있어요'],
['하마', '아프리카의 큰 동물이에요|강과 호수에서 살아요|풀을 먹고 물속에 잠겨 지내요|입을 크게 벌리는 모습이 유명해요|한 마리가 자동차만 해요|코뿔소와 닮아 헷갈려요'],
['코뿔소', '뿔이 있는 큰 동물이에요|아프리카 초원에 살아요|풀을 먹어요|뿔이 약재로 비싸게 거래돼요|한 마리가 자동차만 해요|하마와 닮아 헷갈려요'],
['게', '갑각류예요|바다나 갯벌에서 살아요|옆으로 걸어요|큰 발로 먹이를 집어요|한 마리가 손바닥만 해요|새우와 함께 갑각류예요'],
['문어', '바다 동물이에요|바다 바위틈에서 살아요|다리 여덟 개로 먹이를 잡아요|먹물을 뿜어 도망간다는 것이 유명해요|한 마리가 팔뚝만 해요|오징어와 닮아 헷갈려요'],
['카멜레온', '도마뱀 종류예요|열대 숲 나무 위에서 살아요|곤충을 잡아먹어요|색깔을 바꾼다는 것이 유명해요|한 마리가 손바닥만 해요|이구아나와 닮아 헷갈려요'],
['고슴도치', '가시가 있는 동물이에요|숲과 풀숲에서 살아요|곤충과 열매를 먹어요|공처럼 말아 가시를 세운다는 것이 유명해요|한 마리가 손바닥만 해요|두더지와 닮아 헷갈려요'],
['너구리', '야행성 동물이에요|도시 근처나 산에서 살아요|쓰레기통을 뒤져 먹이를 찾아요|눈가면을 쓴 모습이 유명해요|한 마리가 고양이보다 커요|오소리와 닮아 헷갈려요'],
['비버', '설치류예요|강가에서 살아요|나무를 갉아 댐을 만들어요|집을 잘 짓는 동물로 유명해요|한 마리가 고양이보다 커요|수달과 함께 물가에 살아요'],
['독수리', '맹금류예요|산과 절벽에서 살아요|토끼나 작은 동물을 잡아먹어요|하늘 높이 나는 사냥꾼으로 유명해요|날개를 펴면 사람보다 넓어요|매와 닮아 헷갈려요'],
['백조', '물새예요|호수와 연못에서 살아요|물풀과 작은 물고기를 먹어요|발레 작품으로 유명해요|한 마리가 팔뚝만 해요|거위와 닮아 헷갈려요'],
['홍학', '물새예요|따뜻한 호수에서 살아요|새우를 먹어 분홍색이 돼요|한 다리로 서 있는 모습이 유명해요|한 마리가 사람 다리만 해요|백조와 닮았지만 목이 굽었어요'],
['공작', '새예요|인도 숲에서 살아요|씨앗과 곤충을 먹어요|깃을 부채처럼 편다는 것이 유명해요|한 마리가 팔뚝만 해요|칠면조와 닮아 헷갈려요'],
['전갈', '거미와 가까운 동물이에요|사막에서 살아요|곤충을 잡아먹어요|꼬리 독침으로 찌른다는 것이 유명해요|한 마리가 손바닥만 해요|거미와 헷갈리기도 해요'],
['거미', '다리가 여덟인 동물이에요|집 구석이나 숲에서 살아요|곤충을 잡아먹어요|줄을 뽑아 집을 짓는 것으로 유명해요|한 마리가 손바닥에 들어와요|전갈과 함께 다리가 여덟이에요'],
['오징어', '바다 동물이에요|바다에서 살아요|물고기와 새우를 먹어요|먹물을 뿜는 것으로 유명해요|한 마리가 팔뚝만 해요|문어보다 다리가 두 개 많아요'],
['지렁이', '흙속에 사는 동물이에요|땅속에서 살아요|흙을 먹고 지나가요|비 온 뒤 길에 나온다는 말이 있어요|한 마리가 손가락만 해요|뱀과 닮았지만 훨씬 작아요'],
['메뚜기', '곤충이에요|풀밭과 논에서 살아요|벼와 풀을 갉아 먹어요|가을에 우는 소리로 유명해요|한 마리가 손가락만 해요|귀뚜라미와 닮아 헷갈려요'],
['악어', '파충류예요|강과 늪에서 살아요|물고기와 동물을 잡아먹어요|물속에서 매복한다는 것이 유명해요|한 마리가 사람보다 길어요|자라와 닮아 헷갈려요'],
['수달', '물에서 사는 포유류예요|강과 호수에서 살아요|물고기와 조개를 먹어요|배를 보이며 둥둥 떠 있는 모습이 유명해요|한 마리가 고양이만 해요|비버와 함께 물가에 살아요'],
['티라노사우루스', '공룡이에요|아주 오래전 지구에 살았어요|다른 공룡을 잡아먹었어요|영화 쥬라기 공원으로 유명해요|한 마리가 건물만 해요|앞발이 아주 짧은 공룡이에요'],
['늑대', '개과 동물이에요|숲과 설원에서 살아요|무리 지어 사냥해요|양치기 소년 이야기에 나와요|한 마리가 사람 허리만 해요|개와 닮아 헷갈려요'],
['표범', '고양잇과 맹수예요|아프리카와 아시아 숲에 살아요|나무 위에서 먹이를 기다려요|나무를 잘 타는 맹수로 유명해요|한 마리가 사람보다 커요|치타와 닮아 헷갈려요'],
['두꺼비', '양서류예요|풀숲과 돌 밑에서 살아요|곤충을 잡아먹어요|황소와 관련된 옛이야기가 있어요|한 마리가 손바닥만 해요|개구리와 닮아 헷갈려요'],
['오랑우탄', '영장류 동물이에요|보르네오 섬 정글에 살아요|과일과 나뭇잎을 먹어요|팔이 아주 긴 영장류로 유명해요|한 마리가 사람보다 커요|고릴라와 닮아 헷갈려요'],
['나무늘보', '나무에 사는 동물이에요|중남미 열대 숲에 살아요|나뭇잎을 아주 조금씩 먹어요|세상에서 가장 느린 동물로 유명해요|한 마리가 고양이만 해요|원숭이와 닮아 헷갈려요'],
['알파카', '남미 낙타과 동물이에요|안데스 산맥에서 살아요|풀을 먹고 털을 깎아 옷을 만들어요|복슬복슬한 털로 유명해요|한 마리가 사람 허리만 해요|라마보다 작아요'],
['라마', '남미 낙타과 동물이에요|안데스 산맥에서 살아요|짐을 나르는 동물로 쓰여요|사람에게 침을 뱉는다는 말이 있어요|한 마리가 사람 어깨만 해요|알파카보다 커요'],
['순록', '사슴과 동물이에요|북쪽 추운 지방에서 살아요|이끼와 풀을 먹어요|산타 할아버지 썰매를 끄는 동물이에요|한 마리가 사람 허리만 해요|사슴과 닮아 헷갈려요'],
['물범', '바다 포유류예요|북극 바다와 해안에서 살아요|물고기를 먹어요|둥글고 통통한 몸으로 유명해요|한 마리가 사람만 해요|물개와 닮아 헷갈려요'],
['범고래', '바다 포유류예요|찬 바다에서 살아요|물고기와 물범을 잡아먹어요|무리 지어 사냥하는 포식자예요|한 마리가 배만 해요|돌고래와 닮았지만 훨씬 커요'],
['이구아나', '도마뱀 종류예요|열대 지방 나무 위에서 살아요|채소와 과일을 먹어요|목 아래 주름을 펴는 것으로 유명해요|한 마리가 팔뚝만 해요|카멜레온과 닮아 헷갈려요'],
['오소리', '땅을 파는 동물이에요|숲과 들의 땅굴에서 살아요|벌레와 열매를 먹어요|얼굴의 흰 줄로 유명해요|한 마리가 고양이보다 커요|너구리와 닮아 헷갈려요'],
['스컹크', '냄새를 뿜는 동물이에요|북미의 들과 숲에서 살아요|곤충과 열매를 먹어요|고약한 냄새를 뿜는 것으로 유명해요|한 마리가 고양이만 해요|족제비와 닮아 헷갈려요'],
['캥거루', '배 주머니가 있는 동물이에요|호주에서 살아요|풀을 먹고 깡충 뛰어 다녀요|배 주머니로 새끼를 키우는 것으로 유명해요|한 마리가 사람보다 커요|코알라와 함께 호주를 대표해요'],
['코알라', '나무에 사는 동물이에요|호주 유칼립투스 숲에 살아요|유칼립투스 잎만 먹어요|하루 20시간을 자는 것으로 유명해요|한 마리가 고양이만 해요|캥거루와 함께 호주를 대표해요'],
['칠면조', '새예요|미국 농장에서 살아요|곡식과 벌레를 먹어요|추수감사절 요리로 유명해요|한 마리가 오리만 해요|닭과 닮아 헷갈려요'],
['도도', '이미 사라진 새예요|모리셔스 섬에 살았어요|과일과 씨앗을 먹었어요|사람 때문에 사라진 새로 유명해요|한 마리가 칠면조만 했어요|타조처럼 날지 못했어요'],
['박쥐', '날아다니는 포유류예요|동굴과 나무 구멍에서 살아요|곤충과 과일을 먹어요|초음파로 길을 찾는 것으로 유명해요|한 마리가 손바닥만 해요|새가 아니라 젖을 먹이는 동물이에요'],
['멧돼지', '돼지과 동물이에요|산과 들에서 살아요|도토리와 뿌리를 먹어요|뾰족한 어금니로 유명해요|한 마리가 사람보다 무거워요|돼지와 닮아 헷갈려요'],
['들소', '소과 동물이에요|북미 초원에서 살아요|풀을 먹어요|무리 지어 이동하는 모습이 유명해요|한 마리가 자동차만 해요|물소와 닮아 헷갈려요'],
['물소', '소과 동물이에요|아시아 논과 습지에서 살아요|풀을 먹고 논밭 일을 도와요|넓게 휜 뿔로 유명해요|한 마리가 소보다 커요|들소와 닮아 헷갈려요'],
['매머드', '코끼리의 먼 조상이에요|빙하기의 추운 지방에 살았어요|풀과 나뭇잎을 먹었어요|긴 털과 굽은 엄니로 유명해요|한 마리가 코끼리만 했어요|얼음 속에서 발견되기도 해요'],
['브라키오사우루스', '공룡이에요|아주 오래전 지구에 살았어요|식물을 먹었어요|목이 가장 긴 공룡으로 유명해요|한 마리가 건물 여러 채만 했어요|티라노사우루스보다 훨씬 커요'],
['자라', '거북이와 닮은 동물이에요|강과 연못에서 살아요|물고기와 곤충을 먹어요|탕으로 유명해요|한 마리가 두 손에 들어와요|등껍질이 거북이보다 부드러워요'],
['랍스터', '갑각류예요|바다 밑바닥에서 살아요|물고기와 조개를 먹어요|큰 집게발과 비싼 요리로 유명해요|한 마리가 두 손에 들어와요|새우의 큰 친척이에요'],
['새우', '갑각류예요|바다와 강에서 살아요|플랑크톤과 작은 물고기를 먹어요|등을 굽혀 점프한다는 말이 있어요|한 마리가 손가락만 해요|랍스터의 작은 친척이에요'],
['복어', '바다 물고기예요|바다와 강 하구에서 살아요|조개를 깨 먹어요|위험하면 몸이 부푸는 것으로 유명해요|한 마리가 손바닥만 해요|쥐치와 헷갈리기도 해요'],
['굴', '조개 종류예요|바다 바위에 붙어 살아요|플랑크톤을 걸러 먹어요|겨울 별미로 유명해요|한 마리가 손바닥만 해요|소라와 함께 바다 껍질 동물이에요'],
['소라', '바다 껍질 동물이에요|바다 바닥에서 살아요|해초와 작은 동물을 먹어요|나선 껍질로 유명해요|한 마리가 주먹만 해요|굴과 함께 바다 껍질 동물이에요'],
['불가사리', '바다 생물이에요|바다 밑바닥에서 살아요|조개를 껍질째 먹어요|다리가 다섯 개인 별 모양으로 유명해요|한 마리가 손바닥만 해요|성게와 가까운 친척이에요'],
['해파리', '바다 생물이에요|바다에 떠다니며 살아요|플랑크톤과 작은 물고기를 잡아먹어요|촉수에 독이 있는 것으로 유명해요|한 마리가 우산만 해요|문어와 헷갈리기도 해요'],
['수탉', '새예요|농장 닭장에서 살아요|모이를 쪼아 먹어요|새벽에 울어 날을 알리는 것으로 유명해요|한 마리가 두 손에 안겨요|암닭과 짝을 이뤄요'],
['장수풍뎅이', '곤충이에요|숲의 참나무에서 살아요|나무 진을 먹어요|머리의 뿔로 힘을 겨루는 것으로 유명해요|한 마리가 손가락만 해요|사슴벌레와 자주 비교돼요'],
['바퀴벌레', '곤충이에요|집 어두운 곳에서 살아요|먹다 남은 음식을 먹어요|아주 빨리 달리는 것으로 유명해요|한 마리가 손가락만 해요|귀뚜라미와 닮아 헷갈려요'],
['모기', '곤충이에요|물가나 집 안에서 살아요|피를 빨아 먹어요|여름밤 앵앵거리는 소리로 유명해요|아주 작아서 잘 보이지 않아요|파리와 함께 여름에 괴롭히는 곤충이에요'],
['애벌레', '곤충의 아기예요|나뭇잎 위에서 살아요|잎을 갉아 먹어요|나비가 되기 전 모습으로 유명해요|한 마리가 손가락만 해요|나비가 되기 전 단계예요'],
['의자', '가구예요|집이나 교실에 있어요|앉아서 밥을 먹거나 공부해요|다리가 부러지면 못 앉아요|한 개가 사람 하나를 받쳐요|책상과 항상 짝을 이뤄요'],
['침대', '가구예요|집 방에 있어요|누워서 자요|하루의 피로를 풀어 주는 곳이에요|한 사람이 누우면 꽉 차요|이불과 베개가 함께 있어요'],
['책', '종이로 만든 물건이에요|서점과 도서관에 있어요|읽어서 지식을 얻어요|선물로도 많이 줘요|한 권이 손에 들 수 있는 무게예요|노트와 달리 글이 이미 인쇄돼 있어요'],
['연필', '필기도구예요|필통과 교실에 있어요|글씨를 쓰고 그림을 그려요|틀리면 지우개로 지워요|한 자루가 손가락만 해요|볼펜과 달리 지울 수 있어요'],
['가방', '생활용품이에요|학교나 집에 있어요|책과 필통을 넣어 메고 다녀요|여행 갈 때도 챙겨요|두 손으로 들 수도 있고 등에 멜 수도 있어요|지퍼로 여닫아요'],
['시계', '생활용품이에요|손목이나 벽에 있어요|몇 시인지 알려줘요|아침에 울려 잠을 깨우기도 해요|손목에 차면 가벼워요|달력과 함께 시간을 알려 줘요'],
['휴대폰', '전자기기예요|주머니나 손안에 있어요|전화와 영상, 게임을 해요|잃어버리면 하루가 힘들어요|한 손에 쏙 들어와요|충전을 해야 쓸 수 있어요'],
['자동차', '탈것이에요|도로와 주차장에 있어요|사람을 태우고 달려요|운전하려면 면허가 필요해요|한 대가 사람 여러 명을 태워요|자전거와 달리 힘을 안 써도 가요'],
['버스', '탈것이에요|도로 정류장에 있어요|사람들을 많이 태워요|교통카드를 찍고 타요|한 대가 사람 수십 명을 태워요|기차와 달리 철길이 없어요'],
['자전거', '탈것이에요|집 현관이나 거치대에 있어요|페달을 밟아 달려요|헬멧을 쓰고 타야 해요|한 대가 두 손으로 들 수 있는 무게예요|자동차와 달리 힘으로 가요'],
['비행기', '탈것이에요|공항에 있어요|하늘을 날아 사람을 태워요|탑승하려면 표와 신분증이 필요해요|한 대가 사람 수백 명을 태워요|기차보다 훨씬 빨라요'],
['우산', '생활용품이에요|현관이나 가방에 있어요|비를 막아 줘요|비 오는 날 꼭 챙겨요|접으면 팔뚝만 해요|비옷과 달리 손으로 들어요'],
['안경', '생활용품이에요|얼굴에 쓰고 다녀요|눈이 나쁜 사람이 써요|렌즈를 닦아야 잘 보여요|접으면 손바닥에 들어와요|선글라스와 비슷하게 생겼어요'],
['운동화', '신발이에요|신발장에 있어요|달리기와 운동할 때 신어요|끈을 묶어 고정해요|한 짝이 손 하나만 해요|구두와 달리 편하고 가벼워요'],
['모자', '생활용품이에요|머리에 써요|햇볕과 추위를 막아 줘요|야구할 때 팀 색으로 맞춰 써요|한 개가 손바닥만 해요|안경과 함께 쓰기도 해요'],
['숟가락', '식기예요|부엌 서랍에 있어요|밥과 국을 떠 먹어요|밥 먹을 때 꼭 필요해요|한 개가 손가락만 해요|젓가락과 함께 상에 올라가요'],
['컵', '식기예요|부엌에 있어요|물이나 음료를 따라 마셔요|손잡이가 있어 뜨거운 것도 들어요|한 개가 주먹만 해요|접시와 함께 식탁에 놓여요'],
['풍선', '장난감이에요|파티장이나 놀이터에 있어요|바람을 넣어 둥둥 띄워요|생일 파티에 꼭 있어요|하나가 머리만 해요|공과 달리 잘 터져요'],
['컴퓨터', '전자기기예요|책상 위에 있어요|인터넷과 문서 작업을 해요|전원을 껐다 켜면 다시 쓸 수 있어요|한 대가 책상만 해요|휴대폰보다 화면이 커요'],
['텔레비전', '전자기기예요|거실 벽이나 장식장 위에 있어요|드라마와 뉴스를 봐요|리모컨으로 켜고 꺼요|화면이 사람보다 커요|컴퓨터와 달리 보기만 해요'],
['기차', '탈것이에요|역과 철길에 있어요|사람과 짐을 실어 나르며 칸이 길어요|표를 끊어야 타요|한 대가 사람 수백 명을 태워요|버스와 달리 철길로만 가요'],
['양말', '옷이에요|서랍에 있어요|발에 신어 따뜻하게 해요|두 짝이 꼭 한 쌍이에요|한 짝이 손바닥만 해요|장갑과 함께 겨울 필수품이에요'],
['장갑', '옷이에요|서랍이나 현관에 있어요|손에 껴 따뜻하게 해요|두 짝이 꼭 한 쌍이에요|한 짝이 손바닥만 해요|양말과 함께 겨울 필수품이에요'],
['젓가락', '식기예요|부엌 서랍에 있어요|반찬을 집어 먹어요|두 개가 꼭 짝을 이뤄요|한 쌍이 손가락만 해요|숟가락과 함께 상에 올라가요'],
['가위', '문구예요|필통이나 서랍에 있어요|종이와 머리카락을 잘라요|두 날이 맞물려 자르고 손가락 두 개를 넣어요|한 자루가 손바닥만 해요|칼과 달리 두 날이 부딪혀 잘라요'],
['크레용', '문구예요|필통이나 상자에 있어요|색칠하고 그림을 그려요|띠를 떼면 다시 써요|한 자루가 손가락만 해요|물감과 달리 손에 묻으면 잘 안 지워져요'],
['자', '문구예요|필통이나 책상에 있어요|길이를 재고 곧은 선을 그어요|눈금을 읽어 크기를 알아요|길이가 30cm쯤 돼요|가위와 함께 문구 세트에 들어요'],
['비누', '생활용품이에요|욕실에 있어요|손과 몸을 씻어요|거품이 나고 미끄러워요|한 개가 손바닥만 해요|샴푸와 비슷한 역할이에요'],
['칫솔', '생활용품이에요|욕실 컵에 꽂혀 있어요|이를 닦아요|치약을 묻혀 써요|한 개가 손가락만 해요|치약과 항상 짝을 이뤄요'],
['전구', '전기용품이에요|천장이나 등에 달려 있어요|빛을 내요|켜고 끄는 스위치가 있어요|한 개가 주먹만 해요|양초와 달리 불을 붙이지 않아요'],
['열쇠', '생활용품이에요|주머니나 현관에 있어요|문을 열어요|잃어버리면 집에 못 들어가요|한 개가 손가락만 해요|자물쇠와 꼭 짝을 이뤄요'],
['망치', '공구예요|공구함이나 창고에 있어요|못을 박고 물건을 두드려요|무겁고 손잡이가 길어요|한 개가 팔뚝만 해요|드라이버와 함께 공구예요'],
['기타', '악기예요|집이나 무대에 있어요|줄을 튕겨 소리를 내요|밴드에서 주로 켜요|두 손으로 안아야 해요|바이올린과 달리 활을 쓰지 않아요'],
['퍼즐', '장난감이에요|거실 탁자나 책상에 있어요|조각을 맞춰 그림을 완성해요|끝내면 뿌듯해요|조각이 수백 개예요|블록과 달리 한 그림을 맞춰요'],
['붓', '미술 도구예요|미술실이나 서예실에 있어요|먹물이나 물감을 묻혀 그려요|끝이 뾰족하고 손잡이가 길어요|길이가 30cm쯤 돼요|크레용과 달리 물감을 묻혀요'],
['화장지', '생활용품이에요|화장실에 있어요|화장실에서 써요|부드러워 피부에 쓸 수 있어요|두루마리로 돌돌 말려 있어요|수건과 달리 한 번 쓰고 버려요'],
['피아노', '악기예요|거실이나 음악실에 있어요|건반을 눌러 소리를 내요|손가락으로 연주하고 발로 페달을 밟아요|건반이 88개예요|기타와 달리 줄을 튕기지 않아요'],
['드럼', '악기예요|무대나 음악실에 있어요|채로 두드려 소리를 내요|쿵덕쿵덕 박자를 만들어요|한 대가 사람보다 넓어요|트럼펫과 달리 불지 않아요'],
['트럼펫', '악기예요|행진이나 무대에 있어요|입으로 불어 소리를 내요|버튼 세 개를 눌러 음을 바꿔요|한 개가 팔뚝만 해요|금빛으로 반짝여요'],
['바이올린', '악기예요|오케스트라나 음악실에 있어요|활로 줄을 켜요|네 줄이 있어요|어깨에 올려 턱으로 받쳐요|기타와 달리 활을 써요'],
['카메라', '전자기기예요|가방이나 목에 걸어 다녀요|사진과 영상을 찍어요|찰칵 소리가 나요|한 대가 두 손에 들어와요|휴대폰에도 같은 기능이 있어요'],
['마이크', '전기용품이에요|무대와 강당에 있어요|소리를 크게 전달해요|가수가 손에 쥐고 노래해요|한 개가 손바닥만 해요|스피커와 짝을 이뤄요'],
['주사위', '놀이 도구예요|보드게임 상자에 있어요|던지면 숫자가 나와요|여섯 면에 점이 찍혀 있어요|한 개가 손바닥만 해요|윷과 달리 손으로 던져요'],
['거울', '생활용품이에요|욕실이나 현관에 있어요|내 얼굴을 비춰 줘요|매일 아침 앞에서 머리를 정리해요|손바닥만 한 것부터 벽만 한 것까지 있어요|창문과 달리 밖이 안 보여요'],
['양동이', '생활용품이에요|창고나 욕실에 있어요|물을 담아 나르고 청소할 때 써요|손잡이가 있어 들고 다녀요|한 개가 팔뚝만 해요|컵보다 훨씬 커요'],
['빗자루', '청소 도구예요|현관이나 창고에 있어요|먼지와 쓰레기를 쓸어요|마녀가 타고 난다는 이야기가 있어요|손잡이가 길고 키만 해요|청소기와 달리 힘으로 쓸어요'],
['손전등', '전기용품이에요|서랍이나 캠핑 가방에 있어요|어두운 곳을 비춰요|배터리를 넣어 켜요|한 개가 손바닥만 해요|전등과 달리 들고 다녀요'],
['자물쇠', '생활용품이에요|문이나 사물함에 달려 있어요|문을 잠가요|열쇠나 비밀번호로 열어요|한 개가 주먹만 해요|열쇠와 꼭 짝을 이뤄요'],
['톱', '공구예요|공구함이나 목공실에 있어요|나무를 잘라요|날이 날카로워 조심해야 해요|한 개가 팔뚝만 해요|망치와 함께 공구예요'],
['드라이버', '공구예요|공구함에 있어요|나사를 조이거나 풀어요|십자와 일자 모양이 있어요|한 개가 손바닥만 해요|망치와 함께 공구예요'],
['자석', '생활용품이에요|냉장고나 책상에 있어요|쇠를 끌어당겨요|빨강과 파랑 두 극이 있어요|한 개가 손톱만 해요|풀과 달리 붙였다 뗄 수 있어요'],
['화분', '생활용품이에요|창가나 베란다에 있어요|식물을 키워요|물을 주고 흙을 채워요|한 개가 두 손으로 드는 무게예요|정원과 달리 실내에 둬요'],
['주전자', '주방용품이에요|부엌에 있어요|물을 끓여 차를 따라요|주둥이로 따르고 손잡이를 잡아요|한 개가 주먹만 해요|냄비와 달리 따르는 주둥이가 있어요'],
['냉장고', '가전제품이에요|부엌에 있어요|음식을 차갑게 보관해요|문을 열면 불이 켜져요|사람보다 커요|김치통을 넣어 두기도 해요'],
['세탁기', '가전제품이에요|욕실이나 세탁실에 있어요|빨래를 빨아요|물과 세제를 넣고 돌려요|사람 허리만 해요|손빨래와 달리 자동으로 돌아가요'],
['전기밥솥', '가전제품이에요|부엌에 있어요|밥을 지어요|취사 버튼을 누르면 김이 나요|한 개가 국솥만 해요|냄비와 달리 저절로 익혀 줘요'],
['전자레인지', '가전제품이에요|부엌에 있어요|음식을 데워요|삑 소리가 나고 전파로 익혀요|한 대가 사람 어깨만 해요|가스레인지와 달리 불이 없어요'],
['선풍기', '가전제품이에요|거실이나 교실에 있어요|바람을 일으켜 시원하게 해요|날개가 돌아가고 목이 흔들려요|사람 허리만 해요|에어컨과 달리 바람만 불어요'],
['인형', '장난감이에요|아이 방 침대 위에 있어요|안고 자고 놀아요|솜을 넣어 만든 것이 많아요|한 개가 두 손에 안겨요|로봇과 달리 움직이지 않아요'],
['공', '운동 도구예요|운동장이나 체육관에 있어요|차고 던지며 놀아요|둥글어서 잘 굴러요|한 개가 손바닥에 들어와요|풍선과 달리 잘 안 터져요'],
['훌라후프', '운동 도구예요|체육관이나 운동장에 있어요|허리로 돌려요|둥근 고리가 몸을 감아요|한 개가 허리만 해요|줄넘기와 함께 운동 도구예요'],
['호루라기', '체육 도구예요|체육 선생님 목에 걸려 있어요|불면 삐익 소리가 나요|심판이 경기를 시작할 때 불어요|한 개가 손가락만 해요|불 때마다 경기가 시작돼요'],
['팽이', '장난감이에요|겨울 놀이터나 마당에 있어요|돌리면 빙글빙글 돌아요|채로 쳐서 오래 돌려요|한 개가 주먹만 해요|요요와 달리 바닥에서 돌려요'],
['연', '장난감이에요|겨울 들판이나 공원에 있어요|바람을 타고 하늘로 올라가요|실을 잡아 당겨 높이 띄워요|한 개가 손바닥만 해요|풍선과 달리 실로 잡아요'],
['저금통', '생활용품이에요|책상이나 선반에 있어요|동전과 용돈을 모아요|돼지 모양이 많아요|한 개가 주먹만 해요|지갑과 달리 꺼내려면 깨야 해요'],
['달력', '생활용품이에요|벽이나 냉장고에 붙어 있어요|날짜와 요일을 봐요|한 장씩 넘겨 한 달을 보내요|한 장이 손바닥만 해요|시계와 함께 시간을 알려 줘요'],
['지우개', '문구예요|필통에 있어요|연필로 쓴 글씨를 지워요|고무로 만들어 밀면 지워져요|한 개가 손톱만 해요|연필과 항상 짝을 이뤄요'],
['로켓', '탈것이에요|우주센터 발사대에 있어요|우주로 올라가 인공위성을 쏘아 올려요|카운트다운 뒤 불꽃을 뿜어요|건물만 하고 아주 커요|비행기보다 훨씬 빠르고 높이 올라요'],
['렌치', '공구예요|공구함이나 정비소에 있어요|볼트와 너트를 조여요|크기가 여러 가지예요|한 개가 손바닥보다 길어요|드라이버와 함께 공구예요'],
['사다리', '생활용품이에요|창고나 공사장에 있어요|높은 곳에 오를 때 써요|발판이 여러 개 이어져 있어요|펼치면 사람 키보다 높아요|계단과 달리 옮겨 세워요'],
['망원경', '광학기구예요|천문대나 산 위에 있어요|멀리 있는 별과 산을 봐요|렌즈가 두 개 들어 있어요|한 대가 팔뚝보다 길어요|현미경과 반대로 먼 것을 봐요'],
['현미경', '광학기구예요|과학실에 있어요|아주 작은 것을 크게 봐요|렌즈로 확대하고 유리판에 올려 봐요|한 대가 팔뚝만 해요|망원경과 반대로 가까운 것을 봐요'],
['온도계', '측정 도구예요|벽이나 냉장고, 병원에 있어요|더위와 추위를 재요|눈금을 읽어 온도를 알아요|한 개가 손가락만 해요|열이 있으면 숫자가 올라가요'],
['저울', '측정 도구예요|시장이나 부엌에 있어요|무게를 재요|kg이나 g으로 표시해요|한 대가 책상만 해요|자와 달리 무게를 재요'],
['돋보기', '광학기구예요|서랍이나 책상에 있어요|작은 글씨를 크게 봐요|손잡이가 있고 렌즈가 하나예요|한 개가 손바닥만 해요|안경과 비슷하지만 손에 들어요'],
['부채', '생활용품이에요|여름에 가방에 챙겨요|더울 때 부쳐 바람을 일으켜요|접었다 펴서 써요|한 개가 손바닥만 해요|선풍기와 달리 손으로 부쳐요'],
['빗', '생활용품이에요|욕실 서랍이나 가방에 있어요|머리를 정리해요|이가 촘촘히 나 있어요|한 개가 손바닥만 해요|칫솔처럼 이가 있지만 다르게 써요'],
['프라이팬', '주방용품이에요|부엌에 있어요|달걀과 고기를 부쳐요|기름을 두르고 손잡이를 잡아요|한 개가 머리만 해요|냄비와 달리 납작하고 넓어요'],
['냄비', '주방용품이에요|부엌에 있어요|국을 끓이고 물을 삶아요|뚜껑을 덮고 가스레인지에 올려요|한 개가 머리만 해요|프라이팬보다 깊어요'],
['도마', '주방용품이에요|부엌에 있어요|칼로 재료를 썰 때 받쳐요|나무나 플라스틱으로 만들어요|한 개가 손바닥보다 커요|접시와 달리 자르는 자리예요'],
['접시', '식기예요|부엌 찬장에 있어요|음식을 담아 상에 올려요|둥글고 납작해요|한 개가 손바닥만 해요|그릇과 함께 식탁에 놓여요'],
['포크', '식기예요|부엌 서랍에 있어요|음식을 찍어 먹어요|이빨이 여러 개 나 있어요|한 개가 손가락만 해요|숟가락과 함께 서양 식사에 써요'],
['물병', '생활용품이에요|가방이나 책상에 있어요|물을 담아 다니며 마셔요|뚜껑을 닫아 새지 않게 해요|한 개가 손에 쥘 만해요|컵과 달리 뚜껑이 있어요'],
['빨대', '생활용품이에요|편의점이나 카페에 있어요|음료를 빨아 마셔요|구멍이 하나뿐인 가느다란 통이에요|한 개가 손가락만 해요|숟가락과 달리 빨아서 마셔요'],
['소화기', '안전용품이에요|복도와 건물 벽에 있어요|불을 끌 때 써요|빨간 통에 손잡이가 있어요|한 개가 팔뚝만 해요|소방 안전에 꼭 필요해요'],
['치약', '생활용품이에요|욕실에 있어요|칫솔에 묻혀 이를 닦아요|거품이 나고 민트 향이 나요|한 통이 손바닥만 해요|칫솔과 항상 짝을 이뤄요'],
['샴푸', '생활용품이에요|욕실 선반에 있어요|머리를 감을 때 써요|거품이 나고 향이 좋아요|한 통이 손바닥보다 커요|비누와 비슷하지만 머리에 써요'],
['욕조', '욕실 설비예요|욕실에 있어요|목욕할 때 물을 받아 들어가요|거품 목욕을 하기도 해요|한 개가 사람 하나 들어가요|샤워기와 함께 욕실에 있어요'],
['쓰레기통', '생활용품이에요|부엌과 교실에 있어요|쓰레기를 버려요|뚜껑이 있어 냄새를 막아요|한 개가 사람 무릎만 해요|분리수거를 할 때도 써요'],
['계산기', '문구예요|책상이나 가방에 있어요|숫자를 계산해요|버튼을 눌러 더하고 곱해요|한 개가 손바닥만 해요|휴대폰에도 같은 기능이 있어요'],
['소파', '가구예요|거실에 있어요|여러 명이 앉아 TV를 봐요|푹신하고 등받이가 있어요|한 개가 사람 여러 명이 앉을 만해요|의자보다 길고 푹신해요'],
['옷장', '가구예요|방에 있어요|옷을 걸어 두고 보관해요|문을 열면 옷이 가득해요|한 개가 사람보다 커요|서랍장과 함께 옷을 정리해요'],
['우체통', '생활 시설이에요|골목이나 건물 입구에 있어요|편지를 넣어요|빨간 통이 많아요|한 개가 사람 무릎만 해요|집배원이 모아 가요'],
['필통', '문구예요|가방 안에 있어요|연필과 지우개를 담아요|지퍼로 여닫아요|한 개가 손바닥만 해요|가방 속에서 문구를 보관해요'],
['물감', '미술 도구예요|미술실이나 책상에 있어요|그림을 칠할 때 써요|튜브나 통에 들어 있어요|한 통이 손바닥만 해요|크레용과 달리 붓에 묻혀 써요'],
['안전핀', '재봉 도구예요|옷장이나 재봉함에 있어요|옷이나 천을 고정해요|끝이 뾰족하고 잠그는 장치가 있어요|한 개가 손톱만 해요|바늘과 함께 재봉에 써요'],
['바늘', '재봉 도구예요|재봉함에 있어요|실을 꿰어 옷을 꿰매요|끝이 뾰족하고 구멍이 있어요|한 개가 손가락만 해요|실과 함께 꿰매요'],
['단추', '옷 부품이에요|옷 앞섶에 달려 있어요|옷을 여미는 데 써요|구멍에 끼워 고정해요|한 개가 손톱만 해요|지퍼와 달리 하나씩 잠가요'],
['지갑', '생활용품이에요|주머니나 가방에 있어요|돈과 카드를 넣어 다녀요|잃어버리면 큰일 나요|한 개가 손바닥만 해요|가방과 달리 돈을 넣어요'],
['구두', '신발이에요|신발장에 있어요|발에 신고 나들이해요|소리가 또각또각 나요|한 짝이 손 하나만 해요|운동화와 달리 반듯하고 단정해요'],
['구스베리', '낮은 덤불에서 열려요|초여름에 익어요|잼이나 파이에 넣어 먹어요|영국에서 많이 길러요|알이 작고 초록빛이에요|껍질에 줄무늬가 있어요'],
['호두', '나무에서 열리는 열매예요|가을에 산에서 주워요|과자나 빵에 넣어 먹어요|속살이 곱슬곱슬해 뇌처럼 생겼어요|기름이 많아 고소해요|한 알이 탁구공만 해요'],
['피스타치오', '나무에서 열리는 열매예요|가을에 익어요|소금에 절여 간식으로 먹어요|아이스크림 맛으로도 유명해요|껍질이 하얗고 벌어져 있어요|속살이 연두색이에요'],
['도토리', '참나무에서 열려요|가을에 떨어져요|묽은 물에 우려내 떡을 만들어요|다람쥐가 모아 두는 먹이예요|알이 작고 단단해요|동그란 알에 모자 같은 껍질이 있어요'],
['올리브', '나무에서 열리는 열매예요|지중해 지방에서 나요|기름을 짜서 요리에 써요|피자나 샐러드에 올려요|알이 작고 타원형이에요|짜거나 쌉쌀한 맛이 나요'],
['은행', '가을에 길에 떨어지는 열매예요|가을에 떨어져요|구워서 먹어요|길에 떨어진 것이 냄새를 풍겨요|알이 작고 노란 속살이 있어요|껍질이 하얗고 단단해요'],
['대추야자', '야자나무에서 열려요|사막 지방에서 나요|그냥 먹거나 말려 먹어요|라마단에 즐겨 먹는 열매예요|알이 작고 길쭉해요|쭈글쭈글하고 아주 달아요'],
['키위베리', '덩굴에서 열려요|가을에 익어요|한입에 넣어 먹어요|작은 키위라서 이름이 붙었어요|알이 포도알만 해요|껍질째 먹을 수 있어요'],
['허니듀', '밭에서 덩굴로 자라요|여름에 익어요|생과일이나 주스로 먹어요|서양에서 온 멜론이에요|속이 연두색이고 쫀득해요|껍질이 매끈하고 연한 초록색이에요'],
['노니', '열대 나무에서 열려요|남태평양 섬에서 나요|주스나 가루로 먹어요|건강에 좋다고 알려졌어요|알이 감자만 해요|껍질이 울퉁불퉁하고 냄새가 독해요'],
['브레드프루트', '열대 나무에서 열려요|남태평양 섬에서 나요|구우면 빵 같은 맛이 나요|섬 사람들의 주식이에요|한 알이 농구공만 해요|겉이 초록색이고 울퉁불퉁해요'],
['타마릴로', '나무에서 열리는 열매예요|뉴질랜드에서 나요|잼이나 소스로 만들어요|알이 달걀 모양이에요|속이 주황색이고 씨가 많아요|겉이 붉고 매끈해요'],
['페피노', '나무에서 열리는 열매예요|남아메리카에서 나요|그냥 먹거나 요리에 넣어요|오이와 닮은 맛이 나요|알이 달걀만 해요|보라색에 노란 줄무늬가 있어요'],
['그라비올라', '나무에서 열리는 열매예요|열대 지방에서 나요|주스나 차로 먹어요|잎을 말려 차로 마시기도 해요|알이 주먹보다 커요|겉이 가시처럼 울퉁불퉁해요'],
['살락', '야자 비슷한 나무에서 열려요|동남아에서 나요|그냥 까 먹거나 통조림으로 먹어요|이름이 뱀 비늘을 닮았어요|알이 계란만 해요|갈색 껍질이 뱀 비늘처럼 겹쳐 있어요'],
['랑삿', '나무에서 열리는 열매예요|동남아에서 나요|그냥 까 먹어요|마늘쪽 같은 모양으로 유명해요|알이 작고 동글동글해요|속이 투명하고 달콤해요'],
['아세롤라', '작은 나무에서 열려요|서인도 제도와 남미에서 나요|주스로 마셔요|비타민이 아주 많은 열매로 유명해요|알이 체리처럼 생겼어요|빨갛고 신맛이 강해요'],
['쿠푸아수', '나무에서 열리는 열매예요|아마존에서 나요|과육을 먹거나 주스로 마셔요|초콜릿 비슷한 과자 원료로도 써요|알이 멜론만 하고 길쭉해요|껍질이 갈색이고 울퉁불퉁해요'],
['아몬드', '나무에서 열리는 열매예요|지중해 지방에서 나요|과자나 우유에 넣어 먹어요|봄에 분홍 꽃이 먼저 펴요|알이 손톱만 하고 갈색이에요|껍질이 딱딱해 깨서 먹어요'],
  
  ];
  var WORD_QUIZ = (function () {
    var map = {};
    QUIZ_RAW.forEach(function (r) {
      map[r[0]] = String(r[1]).split('|').map(function (s) { return String(s).trim(); });
    });
    return map;
  })();
  var WORD_VOWELS = ['ㅏ','ㅐ','ㅑ','ㅒ','ㅓ','ㅔ','ㅕ','ㅖ','ㅗ','ㅘ','ㅙ','ㅚ','ㅛ','ㅜ','ㅝ','ㅞ','ㅟ','ㅠ','ㅡ','ㅢ','ㅣ'];
  function wordTopicLabelOf(id) {
    for (var i = 0; i < WORD_TOPICS.length; i++) if (WORD_TOPICS[i].id === id) return WORD_TOPICS[i].label;
    return '낱말';
  }
  function wordSyllables(word) { return wordLetters(word); }
  function wordJamoInfo(word) {
    var ls = wordSyllables(word);
    var first = ls[0] || '';
    var n = first.charCodeAt(0) - 44032;
    var vowel = (n >= 0 && n < 11172) ? WORD_VOWELS[Math.floor((n % 588) / 28)] : '';
    var last = ls[ls.length - 1] || '';
    var ln = last.charCodeAt(0) - 44032;
    var lastCho = (ln >= 0 && ln < 11172) ? ['ㄱ','ㄲ','ㄴ','ㄷ','ㄸ','ㄹ','ㅁ','ㅂ','ㅃ','ㅅ','ㅆ','ㅇ','ㅈ','ㅉ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'][Math.floor(ln / 588)] : '';
    var batchim = 0;
    ls.forEach(function (ch) {
      var k = ch.charCodeAt(0) - 44032;
      if (k >= 0 && k < 11172 && (k % 28) > 0) batchim++;
    });
    return { first: first, vowel: vowel, lastCho: lastCho, batchim: batchim };
  }
  /* 스무고개 20단계 힌트 — 넓은 갈래 → 문제 팩 → 기본 힌트 → 글자·자모 순서.
     · 정답 음절을 통째로 알려 주는 '첫소리·마지막 소리·거꾸로' 힌트는 쓰지 않습니다.
     · 주제(과일·동물·물건)를 이미 고른 단일 주제에서는 '나는 ○○이에요'를 넣지 않고,
       🎲 랜덤 주제일 때만 첫 힌트로 넣습니다.
     · 어미·조사를 떼고 2-gram 겹침과 3글자 이상 어절이 겹치는 힌트는 아예 넣지 않아
       300개 단어 모두 내용이 다른 정확히 20개가 나옵니다. */
  var WORD_JONG = ['','ㄱ','ㄲ','ㄳ','ㄴ','ㄵ','ㄶ','ㄷ','ㄹ','ㄺ','ㄻ','ㄼ','ㄽ','ㄾ','ㄿ','ㅀ','ㅁ','ㅂ','ㅄ','ㅅ','ㅆ','ㅇ','ㅈ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'];
  var WORD_TOPIC_FILLERS = {
    fruit: ['먹을 수 있는 열매예요', '마트나 시장에서 팔아요', '익으면 색이 바뀌어요', '속에 씨가 들어 있어요', '달거나 새콤한 맛이 나요', '나무나 밭에서 자라요', '계절이 되면 많이 나와요', '선물 세트에 자주 들어요'],
    animal: ['스스로 움직이는 생물이에요', '먹이를 먹고 몸이 커져요', '새끼를 낳거나 알을 낳아요', '사는 곳이 따로 있어요', '동물원이나 집에서 볼 수 있어요', '소리를 내서 뜻을 전해요', '울음소리가 저마다 달라요', '움직이는 모습이 다 달라요'],
    thing: ['사람이 만든 물건이에요', '손으로 잡거나 쓸 수 있어요', '집이나 학교에서 볼 수 있어요', '쓸 때가 따로 있어요', '가게에서 살 수 있어요', '모양과 쓰임이 정해져 있어요', '크기가 제각각이에요', '오래 쓰는 것도 있어요']
  };
  /* 한 글자를 초성·모음·받침으로 나눕니다 */
  function wordSylParts(ch) {
    var n = String(ch || '').charCodeAt(0) - 44032;
    if (!(n >= 0 && n < 11172)) return { cho: String(ch || ''), vowel: '', jong: '' };
    return { cho: WORD_CHO[Math.floor(n / 588)], vowel: WORD_VOWELS[Math.floor((n % 588) / 28)], jong: WORD_JONG[n % 28] };
  }
  function wordUnique(a) {
    var out = [], seen = {};
    a.forEach(function (v) { if (v && !seen[v]) { seen[v] = 1; out.push(v); } });
    return out;
  }
  /* 힌트 비교용 열쇠 — 어미·조사·띄어쓰기·문장부호를 떼고 2글자 이상 어절만 남깁니다 */
  var WORD_HINT_PARTICLE = /(이나|에게서|에서는|으로는|에서|에게|으로|부터|까지|처럼|보다|하고|이랑|에는|에도|이나|랑|은|는|이|가|을|를|에|로|와|과|도|만|의|나|께|네)$/;
  function wordHintKey(t) {
    var s = String(t || '')
      .replace(/\([^)]*\)/g, ' ')
      .replace(/["'“”‘’]/g, '')
      .replace(/[.,!?~…·:;]/g, ' ')
      .replace(/(이에요|예요|어요|아요|해요|합니다|했습니다|습니다|이다|이죠|죠|네요|요)$/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    var toks = s.split(' ').filter(Boolean).map(function (w) {
      return w.replace(WORD_HINT_PARTICLE, '');
    }).filter(Boolean);
    return toks;
  }
  function wordHintSimilar(a, b) {
    var ka = wordHintKey(a), kb = wordHintKey(b);
    if (!ka.length || !kb.length) return false;
    var x = ka.join(''), y = kb.join('');
    if (x === y) return true;
    if (x.length >= 4 && y.length >= 4 && (x.indexOf(y) >= 0 || y.indexOf(x) >= 0)) return true;
    /* 3글자 이상 어절이 하나라도 겹치면 같은 이야기로 봅니다 */
    for (var i = 0; i < ka.length; i++) {
      if (ka[i].length < 3) continue;
      for (var j = 0; j < kb.length; j++) {
        if (kb[j].length >= 3 && (ka[i] === kb[j] || ka[i].indexOf(kb[j]) >= 0 || kb[j].indexOf(ka[i]) >= 0)) return true;
      }
    }
    /* 2-gram 자카드 유사도 */
    var ga = {}, gb = {}, hit = 0, i2;
    for (i2 = 0; i2 < x.length - 1; i2++) ga[x.slice(i2, i2 + 2)] = 1;
    for (i2 = 0; i2 < y.length - 1; i2++) gb[y.slice(i2, i2 + 2)] = 1;
    var sa = Object.keys(ga), sb = Object.keys(gb);
    sa.forEach(function (g) { if (gb[g]) hit++; });
    var union = sa.length + sb.length - hit;
    return union > 0 && (hit / union) >= 0.4;
  }
  function wordQuizHints(item, random) {
    if (!item) return [];
    var out = [];
    function add(s) {
      s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
      if (!s) return;
      if (/\{초성\}|\{첫\}|\{수\}/.test(s)) {
        var ls2 = wordSyllables(item.word);
        s = s.replace(/\{초성\}/g, wordChosung(item.word))
             .replace(/\{첫\}/g, ls2[0] || '')
             .replace(/\{수\}/g, (WORD_NUM_KO[ls2.length] || String(ls2.length)) + ' 글자');
      }
      for (var i = 0; i < out.length; i++) if (wordHintSimilar(out[i], s)) return;
      out.push(s);
    }
    var ls = wordSyllables(item.word);
    var jm = wordJamoInfo(item.word);
    var q = WORD_QUIZ[item.word] || [];
    var topicLabel = wordTopicLabelOf(item.topic);
    /* ① 주제(랜덤일 때만) → ② 문제 팩 6 → ③ 기본 힌트 4 */
    if (random) add('나는 ' + topicLabel + '이에요');
    q.forEach(add);
    /* 기본 힌트에 섞인 '초성' 안내는 맨 마지막 자모 힌트로 미룹니다 */
    (item.hints || []).forEach(function (h) {
      if (String(h).indexOf('초성') >= 0) return;
      add(h);
    });
    /* ④ 글자·자모 힌트 */
    var parts = ls.map(wordSylParts);
    var vowels = wordUnique(parts.map(function (p) { return p.vowel; }));
    var jongs = wordUnique(parts.map(function (p) { return p.jong; }));
    var cons = wordUnique(parts.map(function (p) { return p.cho; }).concat(jongs));
    var numKo = WORD_NUM_KO[ls.length] || ls.length;
    var totCho = '초성은 ' + wordChosung(item.word) + '이에요';
    var cands = [];
    function push(t) { if (t) cands.push(t); }
    push('이름은 ' + numKo + ' 글자예요');
    if (vowels.length) push('이름에 ' + vowels.join(', ') + ' 모음이 들어 있어요');
    if (cons.length) push('이름에 ' + cons.join(', ') + ' 소리가 들어 있어요');
    push(jm.batchim === 0 ? '이름에 받침이 있는 글자가 하나도 없어요' : '이름에 받침이 있는 글자가 ' + jm.batchim + '개 있어요');
    if (jongs.length) push("이름에 '" + jongs.join(', ') + "' 받침이 들어 있어요");
    if (parts.length >= 2) {
      push('첫 글자 모음은 ' + parts[0].vowel + '예요');
      push('마지막 글자 모음은 ' + parts[parts.length - 1].vowel + '예요');
      push('첫 글자 초성은 ' + parts[0].cho + '예요');
      push('마지막 글자 초성은 ' + parts[parts.length - 1].cho + '예요');
      push('첫 글자에는 받침이 ' + (parts[0].jong ? '있어요' : '없어요'));
      push('마지막 글자에는 받침이 ' + (parts[parts.length - 1].jong ? '있어요' : '없어요'));
    }
    if (parts.length >= 3) push('두 번째 글자 초성은 ' + parts[1].cho + '예요');
    push('글자 수는 ' + (ls.length % 2 === 0 ? '짝수' : '홀수') + '예요');
    if (wordUnique(ls).length !== ls.length) push('이름에 같은 글자가 두 번 들어 있어요');
    var jamoCount = parts.reduce(function (n, p) { return n + (p.cho ? 1 : 0) + (p.vowel ? 1 : 0) + (p.jong ? 1 : 0); }, 0);
    if (jamoCount) push('이름은 자모 ' + jamoCount + '개로 되어 있어요');
    if (vowels.length >= 2) push('이름에 모음은 ' + vowels.length + '가지 들어 있어요');
    if (cons.length >= 2) push('이름에는 서로 다른 소리가 ' + cons.length + '가지 있어요');
    var fillers = (WORD_TOPIC_FILLERS[item.topic] || []).concat([
      '이름의 받침은 ' + (jongs.length ? '\'' + jongs.join(', ') + '\'' + ' 하나예요' : '하나도 없어요'),
      '이름을 끝까지 읽으면 숨이 한 번에 나와요',
      '이름은 초성 ' + wordChosung(item.word) + '로 시작해요'
    ]);
    var seq = cands.concat(fillers, [totCho]);
    for (var ci = 0; ci < seq.length && out.length < 19; ci++) add(seq[ci]);
    add(totCho);
    for (var fi = 0; fi < seq.length && out.length < 20; fi++) add(seq[fi]);
    return out.slice(0, 20);
  }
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
  /* 문제 뽑기 — used 에 들어 있는 id(이번 게임에서 이미 쓴 단어)는 뒤로 미루고,
     남은 단어가 모자랄 때만 이미 쓴 단어를 다시 채웁니다. */
  function pickWordQuestions(topic, diff, count, rnd, used) {
    count = wordNormalizeCount(count);
    var pool = wordFilter(topic, diff);
    if (!pool.length) return [];
    var skip = {};
    if (used) {
      if (Array.isArray(used)) used.forEach(function (id) { skip[id] = 1; });
      else Object.keys(used).forEach(function (id) { if (used[id]) skip[id] = 1; });
    }
    var fresh = pool.filter(function (x) { return !skip[x.id]; });
    var seen = {};
    var out = [];
    function fill(list) {
      var chunk = wordShuffle(list, rnd);
      if (chunk.length > 1 && out.length && out[out.length - 1].id === chunk[0].id) {
        chunk.push(chunk.shift());
      }
      for (var i = 0; i < chunk.length && out.length < count; i++) {
        if (seen[chunk[i].id]) continue;
        seen[chunk[i].id] = 1;
        out.push(chunk[i]);
      }
    }
    fill(fresh);
    /* 아직 안 쓴 단어로 다 못 채우면 남은 단어를 채우고, 그것도 모자라면 한 바퀴 더 돕니다 */
    var left = pool.filter(function (x) { return !seen[x.id]; });
    if (out.length < count && left.length) fill(left);
    var guard = 0;
    while (out.length < count && guard++ < 500) {
      var chunk = wordShuffle(pool, rnd);
      var before = out.length;
      for (var k = 0; k < chunk.length && out.length < count; k++) out.push(chunk[k]);
      if (out.length === before) break;
    }
    return out;
  }
  /* 글자수 (공백 제외, 한 글자씩) */
  function wordCharCount(word) {
    return Array.from(String(word || '').replace(/\s+/g, '')).length;
  }
  function wordCircles(word) {
    var n = Math.min(3, wordCharCount(word));
    var out = [];
    for (var i = 0; i < n; i++) out.push('○');
    return out;
  }
  /* 4글자 이상이면 동그라미 3개 + ‘…’ */
  function wordCircleMore(word) { return wordCharCount(word) > 3; }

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
      teamless: !!raw.teamless,
      teams: outTeams,
      time: wordNormalizeTime(raw.time)
    };
  }
  function wordStoreSnapshot(st) {
    st = wordNormalizeStore(st);
    return {
      v: 1, topic: st.topic, diff: st.diff, count: st.count, teamless: !!st.teamless,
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
    wordCircleMore: wordCircleMore,
    WORD_QUIZ: WORD_QUIZ,
    wordQuizHints: wordQuizHints,
    wordArt: wordArt,
    wordHintSimilar: wordHintSimilar,
    wordHintKey: wordHintKey,
    wordJamoInfo: wordJamoInfo,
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
    NAME_MAX: NAME_MAX,
    normalizeExerciseName: normalizeExerciseName,
    checkExerciseName: checkExerciseName,
    normalizeNameMap: normalizeNameMap,
    applyNames: applyNames,
    nameMapSize: nameMapSize,
    buildTimerStations: buildTimerStations,
    formatClock: formatClock,
    shuffle: shuffle,

    TABATA: TABATA,
    tabataDefaults: tabataDefaults,
    normalizeTabata: normalizeTabata,
    /* 🎧 v42 — 기본 비트 10곡 */
    BEATS: BEATS,
    beatInfo: beatInfo,
    beatTitle: beatTitle,
    beatFile: beatFile,
    isBeatFile: isBeatFile,
    normalizeBeat: normalizeBeat,
    beatNext: beatNext,
    tabataTimeline: tabataTimeline,
    tabataStateAt: tabataStateAt,
    tabataCues: tabataCues,
    tabataBadge: tabataBadge,
    /* 🎚️ v43 — 상단 진행 바 표시(달리는 중·일시정지 + 설정 접힘) */
    tabataLiveShown: tabataLiveShown,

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
    normalizeYouTubeId: normalizeYouTubeId,
    parseYouTubeTime: parseYouTubeTime,
    parseYouTubeUrl: parseYouTubeUrl,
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
    drawStorePristine: drawStorePristine,
    drawStoreMerge: drawStoreMerge,
    normalizeDeletedIds: normalizeDeletedIds,
    deletedIdAdd: deletedIdAdd,
    deletedIdDrop: deletedIdDrop,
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
    dodgeStorePristine: dodgeStorePristine,
    dodgeStoreMerge: dodgeStoreMerge,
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
