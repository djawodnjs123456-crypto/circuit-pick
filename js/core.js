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
  var ROPE_CATEGORY_IDS = ['rope_basic', 'rope_step', 'rope_swing', 'rope_cross', 'rope_double'];
  var CATEGORY_IDS_BY_MODE = { circuit: CATEGORY_IDS, rope: ROPE_CATEGORY_IDS };
  var CATEGORY_ORDER = CATEGORY_IDS.concat(ROPE_CATEGORY_IDS);
  var CATEGORIES = {
    cardio: { id: 'cardio', label: '유산소', icon: '🏃', color: '#35e08a' },
    lower: { id: 'lower', label: '하체', icon: '🦵', color: '#69b4ff' },
    upper: { id: 'upper', label: '상체', icon: '💪', color: '#ff8fb1' },
    core: { id: 'core', label: '코어', icon: '🧘', color: '#b58cff' },
    taekwondo: { id: 'taekwondo', label: '태권도', icon: '🥋', color: '#ffd83d' },
    /* 줄넘기 모드 */
    rope_basic: { id: 'rope_basic', label: '기본', icon: '🪢', color: '#35e08a' },
    rope_step: { id: 'rope_step', label: '스텝', icon: '👟', color: '#69b4ff' },
    rope_swing: { id: 'rope_swing', label: '스윙', icon: '🌀', color: '#ff8fb1' },
    rope_cross: { id: 'rope_cross', label: '엇갈이', icon: '✖️', color: '#b58cff' },
    rope_double: { id: 'rope_double', label: '2단', icon: '⚡', color: '#ffd83d' }
  };

  var MODES = [
    { id: 'circuit', label: '서킷 트레이닝', emoji: '🏋️', sub: '서킷 트레이닝 랜덤 카드' },
    { id: 'rope', label: '줄넘기', emoji: '🪢', sub: '줄넘기 스킬 랜덤 카드' }
  ];
  var MODE_IDS = ['circuit', 'rope'];
  var DEFAULT_MODE = 'circuit';

  var DIFFICULTIES = [
    { id: 'beginner', key: 'b', label: '초급', emoji: '🐣', sub: '유치·저학년' },
    { id: 'intermediate', key: 'i', label: '중급', emoji: '⚡', sub: '초등·고학년' },
    { id: 'advanced', key: 'a', label: '고급', emoji: '🔥', sub: '시범단·중고등' }
  ];

  var DEFAULT_TIPS = {
    cardio: '발끝으로 가볍게, 호흡은 리듬 있게',
    lower: '무릎은 발끝 방향으로, 천천히 정확하게',
    upper: '어깨 힘 빼고, 몸통은 일직선으로',
    core: '허리가 꺾이지 않게, 배에 힘을 주세요',
    taekwondo: '차고 나서 제자리로, 중심을 잃지 않게',
    rope_basic: '발목 힘으로 가볍게, 무릎은 살짝 굽혀요',
    rope_step: '리듬을 유지하고, 발은 가볍게',
    rope_swing: '손목은 작게, 팔은 몸 가까이',
    rope_cross: '팔을 몸 앞에서 교차하고 한 번 뜨기',
    rope_double: '높이 뜨고 손목만 빠르게 돌리기'
  };

  var PRESET_EMOJI = ['🥋', '🦵', '🔥', '⚡', '🏃', '💪', '🤸', '🥊'];

  var TIMER_PRESETS = [30, 40, 50];
  var REST_SECONDS = 10;

  /* =========================================================
   * 2. 기본 종목 덱 (5분류 · 43종목)
   *    t = 난이도별 목표 { b:초급, i:중급, a:고급 }
   *    해당 난이도에 항목이 없으면 그 난이도에서는 뽑히지 않습니다.
   * ======================================================= */
  var DECK = [
    /* ---------- 유산소 ---------- */
    { id: 'jog', name: '제자리 달리기', emoji: '🏃', cat: 'cardio', tip: '팔을 가슴 높이로, 발끝으로 가볍게',
      t: { b: { n: 30, u: '초' }, i: { n: 45, u: '초' }, a: { n: 60, u: '초' } } },
    { id: 'jumpingjack', name: '점핑잭', emoji: '⭐', cat: 'cardio', tip: '팔을 머리 위까지 쭉 뻗기',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'kneeup', name: '무릎 들어 뛰기', emoji: '🦵', cat: 'cardio', tip: '무릎을 배꼽 높이까지 올리기',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'steptouch', name: '스텝 터치', emoji: '👟', cat: 'cardio', tip: '좌우로 가볍게, 무릎은 살짝 굽히기',
      t: { b: { n: 30, u: '회' }, i: { n: 40, u: '회' }, a: { n: 60, u: '회' } } },
    { id: 'sideskip', name: '사이드 스텝', emoji: '↔️', cat: 'cardio', tip: '옆으로 두 걸음, 다시 두 걸음',
      t: { b: { n: 30, u: '회' }, i: { n: 40, u: '회' }, a: { n: 60, u: '회' } } },
    { id: 'shadowrun', name: '그림자 달리기', emoji: '🌬️', cat: 'cardio', tip: '짧고 빠르게, 팔도 함께 흔들기',
      t: { b: { n: 20, u: '초' }, i: { n: 30, u: '초' }, a: { n: 40, u: '초' } } },
    { id: 'shuttle', name: '왕복달리기', emoji: '💨', cat: 'cardio', boss: true, tip: '5m 왕복, 돌 때 무릎 굽히기',
      t: { b: { n: 6, u: '회' }, i: { n: 8, u: '회' }, a: { n: 10, u: '회' } } },
    { id: 'burpee', name: '버피테스트', emoji: '💥', cat: 'cardio', boss: true, tip: '엎드렸다 일어나 점프까지 한 번에',
      t: { b: { n: 5, u: '회' }, i: { n: 8, u: '회' }, a: { n: 12, u: '회' } } },

    /* ---------- 하체 ---------- */
    { id: 'squat', name: '스쿼트', emoji: '🪑', cat: 'lower', tip: '엉덩이를 뒤로, 무릎은 발끝 방향',
      t: { b: { n: 10, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'lunge', name: '런지', emoji: '🧎', cat: 'lower', tip: '앞무릎 90도, 상체는 세워서',
      t: { b: { n: 8, u: '회' }, i: { n: 12, u: '회' }, a: { n: 16, u: '회' } } },
    { id: 'wallsit', name: '월싯', emoji: '🧱', cat: 'lower', tip: '벽에 등 붙이고 허벅지 수평',
      t: { b: { n: 15, u: '초' }, i: { n: 30, u: '초' }, a: { n: 45, u: '초' } } },
    { id: 'calf', name: '카프레이즈', emoji: '🦶', cat: 'lower', tip: '발끝으로 높이 올라가 2초 멈추기',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'sumo', name: '스모 스쿼트', emoji: '🥋', cat: 'lower', tip: '발 넓게 벌리고 팔꿈치 안쪽으로',
      t: { b: { n: 10, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'flamingo', name: '한발 서기', emoji: '🦩', cat: 'lower', tip: '한 발 들고 중심 잡기, 눈은 앞을',
      t: { b: { n: 15, u: '초' }, i: { n: 20, u: '초' }, a: { n: 30, u: '초' } } },
    { id: 'bridge', name: '힙 브릿지', emoji: '🌉', cat: 'lower', tip: '엉덩이를 천장까지, 허리 꺾지 않기',
      t: { b: { n: 12, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'stairs', name: '계단 오르내리기', emoji: '🪜', cat: 'lower', tip: '한 칸씩, 발 전체로 디디기',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'tigerjump', name: '타이거 점프', emoji: '🐯', cat: 'lower', boss: true, tip: '무릎 높이 뛰고 착지 충격 흡수',
      t: { b: { n: 10, u: '회' }, i: { n: 14, u: '회' }, a: { n: 18, u: '회' } } },
    { id: 'jumpsquat', name: '점프 스쿼트', emoji: '🚀', cat: 'lower', boss: true, tip: '가볍게 뛰어 올라 살짝 착지',
      t: { b: { n: 5, u: '회' }, i: { n: 8, u: '회' }, a: { n: 12, u: '회' } } },

    /* ---------- 상체 ---------- */
    { id: 'pushup', name: '팔굽혀펴기', emoji: '💪', cat: 'upper', tip: '손은 어깨 넓이, 몸은 일직선',
      t: { b: { n: 8, u: '회' }, i: { n: 14, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'wallpush', name: '벽 팔굽혀펴기', emoji: '🧱', cat: 'upper', tip: '벽을 밀며 천천히 내려갔다 오기',
      t: { b: { n: 10, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'shouldertap', name: '플랭크 숄더 탭', emoji: '👋', cat: 'upper', tip: '엉덩이가 흔들리지 않게 터치',
      t: { b: { n: 10, u: '회' }, i: { n: 16, u: '회' }, a: { n: 24, u: '회' } } },
    { id: 'armcircle', name: '팔 돌리기', emoji: '🔄', cat: 'upper', tip: '앞으로 크게 10번, 뒤로 크게 10번',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'towelrow', name: '수건 당기기', emoji: '🧻', cat: 'upper', tip: '수건을 팽팽하게, 등에 힘주기',
      t: { b: { n: 12, u: '회' }, i: { n: 16, u: '회' }, a: { n: 24, u: '회' } } },
    { id: 'superman', name: '슈퍼맨 플라이', emoji: '🦸', cat: 'upper', tip: '팔·다리를 들어 2초 버티기',
      t: { b: { n: 10, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'clappush', name: '박수 팔굽혀펴기', emoji: '👏', cat: 'upper', boss: true, tip: '힘차게 밀어 올려 앞에서 박수',
      t: { i: { n: 6, u: '회' }, a: { n: 10, u: '회' } } },

    /* ---------- 코어 ---------- */
    { id: 'plank', name: '플랭크', emoji: '🧘', cat: 'core', tip: '머리-엉덩이-발끝을 일직선으로',
      t: { b: { n: 20, u: '초' }, i: { n: 30, u: '초' }, a: { n: 45, u: '초' } } },
    { id: 'crunch', name: '크런치', emoji: '🌀', cat: 'core', tip: '배에 힘주고 천천히 올리기',
      t: { b: { n: 12, u: '회' }, i: { n: 20, u: '회' }, a: { n: 30, u: '회' } } },
    { id: 'bicycle', name: '바이시클 크런치', emoji: '🚲', cat: 'core', tip: '반대 팔꿈치와 무릎을 가까이',
      t: { b: { n: 10, u: '회' }, i: { n: 16, u: '회' }, a: { n: 24, u: '회' } } },
    { id: 'russian', name: '러시안 트위스트', emoji: '🥎', cat: 'core', tip: '허리 세우고 좌우로 비틀기',
      t: { b: { n: 12, u: '회' }, i: { n: 20, u: '회' }, a: { n: 30, u: '회' } } },
    { id: 'legraise', name: '레그 레이즈', emoji: '🦵', cat: 'core', tip: '허리가 뜨지 않게 천천히',
      t: { b: { n: 10, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'sideplank', name: '사이드 플랭크', emoji: '📐', cat: 'core', tip: '옆으로 일직선, 엉덩이 들어 올리기',
      t: { b: { n: 10, u: '초' }, i: { n: 15, u: '초' }, a: { n: 20, u: '초' } } },
    { id: 'deadbug', name: '데드버그', emoji: '🐞', cat: 'core', tip: '허리에 힘, 팔·다리 번갈아 뻗기',
      t: { b: { n: 10, u: '회' }, i: { n: 16, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'plankjack', name: '플랭크 잭', emoji: '🔥', cat: 'core', boss: true, tip: '플랭크 자세로 다리 벌렸다 모으기',
      t: { i: { n: 10, u: '회' }, a: { n: 15, u: '회' } } },
    { id: 'vup', name: '브이업', emoji: '✌️', cat: 'core', boss: true, tip: '팔과 다리를 동시에 V자로',
      t: { a: { n: 10, u: '회' } } },

    /* ---------- 태권도 ---------- */
    { id: 'frontkick', name: '앞차기', emoji: '🦵', cat: 'taekwondo', tip: '무릎 들고 차고, 제자리로',
      t: { b: { n: 10, u: '회' }, i: { n: 20, u: '회' }, a: { n: 30, u: '회' } } },
    { id: 'roundkick', name: '돌려차기', emoji: '🌀', cat: 'taekwondo', tip: '축발을 돌리고 발등으로',
      t: { b: { n: 10, u: '회' }, i: { n: 16, u: '회' }, a: { n: 24, u: '회' } } },
    { id: 'sidekick', name: '옆차기', emoji: '↗️', cat: 'taekwondo', tip: '발날로 옆을 차고 중심 유지',
      t: { b: { n: 10, u: '회' }, i: { n: 16, u: '회' }, a: { n: 24, u: '회' } } },
    { id: 'backkick', name: '뒤차기', emoji: '↩️', cat: 'taekwondo', tip: '뒤를 확인하고 발뒤꿈치로',
      t: { b: { n: 8, u: '회' }, i: { n: 12, u: '회' }, a: { n: 16, u: '회' } } },
    { id: 'fastkick', name: '연속 앞차기', emoji: '⚡', cat: 'taekwondo', tip: '빠르게 번갈아, 중심은 낮게',
      t: { b: { n: 10, u: '초' }, i: { n: 20, u: '초' }, a: { n: 30, u: '초' } } },
    { id: 'poomsae', name: '품새 스텝', emoji: '🥋', cat: 'taekwondo', tip: '앞서기-뒷굽이 번갈아',
      t: { b: { n: 10, u: '회' }, i: { n: 15, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'stance', name: '서기 바꾸기', emoji: '🧍', cat: 'taekwondo', tip: '주춤서기에서 앞서기로',
      t: { b: { n: 15, u: '회' }, i: { n: 20, u: '회' }, a: { n: 30, u: '회' } } },
    { id: 'footstep', name: '발바닥 스텝', emoji: '👣', cat: 'taekwondo', tip: '발바닥으로 빠르게 터치',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'spin360', name: '360도 점프', emoji: '🤸', cat: 'taekwondo', boss: true, tip: '한 바퀴 돌아 안전하게 착지',
      t: { i: { n: 6, u: '회' }, a: { n: 10, u: '회' } } }
  ];

  /* =========================================================
   * 2-2. 줄넘기 스킬 덱 (초급 · 중급 · 고급)
   * ======================================================= */
  var ROPE_DECK = [
    /* ---------- 초급 · 기본 ---------- */
    { id: 'rope_two_foot', name: '양발 모아뛰기', emoji: '🪢', cat: 'rope_basic', tip: '발목 힘으로 가볍게, 무릎은 살짝 굽혀요',
      t: { b: { n: 30, u: '회' }, i: { n: 60, u: '회' }, a: { n: 100, u: '회' } } },
    { id: 'rope_back_basic', name: '뒤로 모아뛰기', emoji: '🔄', cat: 'rope_basic', tip: '뒤로 돌릴 때 손목은 작게',
      t: { b: { n: 15, u: '회' }, i: { n: 30, u: '회' }, a: { n: 50, u: '회' } } },
    { id: 'rope_two_beat', name: '두 박자 뛰기', emoji: '🎵', cat: 'rope_basic', tip: '한 번 뜨고 두 번 넘기기, 리듬 유지',
      t: { b: { n: 20, u: '회' }, i: { n: 35, u: '회' }, a: { n: 50, u: '회' } } },
    { id: 'rope_rhythm8', name: '리듬 8박자 뛰기', emoji: '🥁', cat: 'rope_basic', tip: '8박자를 세며 박자에 맞춰',
      t: { b: { n: 20, u: '회' }, i: { n: 30, u: '회' }, a: { n: 45, u: '회' } } },
    { id: 'rope_high_knee', name: '무릎 높이 뛰기', emoji: '🦵', cat: 'rope_basic', tip: '무릎을 허리 높이까지, 착지는 가볍게',
      t: { b: { n: 15, u: '회' }, i: { n: 25, u: '회' }, a: { n: 35, u: '회' } } },

    /* ---------- 초급 · 스텝 ---------- */
    { id: 'rope_jog', name: '번갈아 뛰기(구보)', emoji: '🏃', cat: 'rope_step', tip: '제자리 달리듯 발을 번갈아',
      t: { b: { n: 30, u: '회' }, i: { n: 50, u: '회' }, a: { n: 80, u: '회' } } },
    { id: 'rope_one_foot', name: '한 발 뛰기', emoji: '🦩', cat: 'rope_step', tip: '한 발로 중심 잡고, 발바닥으로 가볍게',
      t: { b: { n: 15, u: '회' }, i: { n: 30, u: '회' }, a: { n: 45, u: '회' } } },
    { id: 'rope_v_step', name: 'V스텝 뛰기', emoji: '✅', cat: 'rope_step', tip: '앞으로 V자로 벌렸다 모으기',
      t: { b: { n: 10, u: '회' }, i: { n: 20, u: '회' }, a: { n: 30, u: '회' } } },
    { id: 'rope_rps', name: '가위바위보 뛰기', emoji: '✊', cat: 'rope_step', tip: '가위·바위·보를 크게, 리듬은 그대로',
      t: { b: { n: 15, u: '회' }, i: { n: 25, u: '회' }, a: { n: 35, u: '회' } } },
    { id: 'rope_back_jog', name: '제자리 뒤로 구보', emoji: '↩️', cat: 'rope_step', tip: '뒤로 뛰어도 발끝은 가볍게',
      t: { b: { n: 15, u: '회' }, i: { n: 30, u: '회' }, a: { n: 45, u: '회' } } },
    { id: 'rope_toe_touch', name: '토우 터치 뛰기', emoji: '👟', cat: 'rope_step', tip: '발끝을 앞으로 톡톡, 상체는 세우기',
      t: { b: { n: 8, u: '회' }, i: { n: 16, u: '회' }, a: { n: 24, u: '회' } } },
    { id: 'rope_ski', name: '스키(좌우) 뛰기', emoji: '⛷️', cat: 'rope_step', tip: '좌우로 살짝 점프, 무릎은 붙여서',
      t: { b: { n: 12, u: '회' }, i: { n: 25, u: '회' }, a: { n: 40, u: '회' } } },
    { id: 'rope_twist', name: '트위스트 뛰기', emoji: '🌀', cat: 'rope_step', tip: '허리를 좌우로, 발은 제자리',
      t: { b: { n: 10, u: '회' }, i: { n: 20, u: '회' }, a: { n: 30, u: '회' } } },

    /* ---------- 스윙 ---------- */
    { id: 'rope_side_swing', name: '옆흔들어뛰기', emoji: '↔️', cat: 'rope_swing', tip: '옆으로 크게 흔들고 발은 제자리',
      t: { b: { n: 15, u: '회' }, i: { n: 30, u: '회' }, a: { n: 45, u: '회' } } },
    { id: 'rope_front_swing', name: '앞흔들어뛰기', emoji: '↕️', cat: 'rope_swing', tip: '앞뒤로 흔들어 리듬 만들기',
      t: { b: { n: 15, u: '회' }, i: { n: 30, u: '회' }, a: { n: 45, u: '회' } } },
    { id: 'rope_side_cross', name: '사이드 스윙 크로스', emoji: '✖️', cat: 'rope_swing', tip: '옆 스윙 후 몸 앞에서 교차',
      t: { i: { n: 10, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'rope_figure8', name: '8자 스윙', emoji: '♾️', cat: 'rope_swing', tip: '8자를 그리며 손목으로 돌리기',
      t: { i: { n: 15, u: '회' }, a: { n: 30, u: '회' } } },

    /* ---------- 중급 · 엇갈이 ---------- */
    { id: 'rope_cross_x', name: '엇걸었다 풀어뛰기(X자)', emoji: '❌', cat: 'rope_cross', tip: '팔을 몸 앞에서 교차하고 한 번 뜨기',
      t: { i: { n: 10, u: '회' }, a: { n: 25, u: '회' } } },
    { id: 'rope_back_cross', name: '뒤로 엇걸어 뛰기', emoji: '🔙', cat: 'rope_cross', tip: '뒤로 돌리며 팔을 교차',
      t: { i: { n: 8, u: '회' }, a: { n: 18, u: '회' } } },
    { id: 'rope_alt_x', name: '한 발 번갈아 X자', emoji: '🦵', cat: 'rope_cross', tip: '한 발씩 번갈아 X자로',
      t: { i: { n: 8, u: '회' }, a: { n: 16, u: '회' } } },
    { id: 'rope_continuous_cross', name: '연속 엇걸어 뛰기', emoji: '➰', cat: 'rope_cross', tip: '풀지 않고 계속 교차, 리듬 유지',
      t: { a: { n: 30, u: '회' } } },
    { id: 'rope_front_back_cross', name: '앞뒤 크로스 콤보', emoji: '🔀', cat: 'rope_cross', tip: '앞 크로스-뒤 크로스 번갈아',
      t: { a: { n: 20, u: '회' } } },

    /* ---------- 2단 뛰기 ---------- */
    { id: 'rope_double_challenge', name: '2단 뛰기(쌩쌩이) 도전', emoji: '⚡', cat: 'rope_double', tip: '한 번 뜨고 두 번 넘기기, 손목 빠르게',
      t: { i: { n: 5, u: '회' }, a: { n: 10, u: '회' } } },
    { id: 'rope_double_continuous', name: '연속 2단 뛰기(쌩쌩이)', emoji: '🔥', cat: 'rope_double', boss: true, tip: '높이 뜨고 손목만 빠르게',
      t: { a: { n: 25, u: '회' } } },
    { id: 'rope_triple', name: '3단 뛰기 도전', emoji: '💥', cat: 'rope_double', boss: true, tip: '아주 높이 뜨고 세 번, 도전!',
      t: { a: { n: 5, u: '회' } } },
    { id: 'rope_cross_double', name: 'X자 2단 뛰기(크로스 더블)', emoji: '✖️', cat: 'rope_double', boss: true, tip: '교차한 채로 두 번 넘기기',
      t: { a: { n: 8, u: '회' } } },
    { id: 'rope_back_double', name: '뒤로 2단 뛰기', emoji: '🔄', cat: 'rope_double', boss: true, tip: '뒤로 두 번, 착지 충격 흡수',
      t: { a: { n: 8, u: '회' } } },
    { id: 'rope_double_alt', name: '고속 2단 번갈아', emoji: '🌪️', cat: 'rope_double', tip: '2단과 기본을 번갈아, 속도 조절',
      t: { i: { n: 10, u: '회' }, a: { n: 20, u: '회' } } },
    { id: 'rope_one_foot_double', name: '한발 2단 뛰기', emoji: '🦩', cat: 'rope_double', tip: '한 발로 두 번, 중심 유지',
      t: { a: { n: 6, u: '회' } } }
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
    return normalizeMode(mode) === 'rope' ? ROPE_DECK : DECK;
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
  function deckFor(difficulty, deck) {
    var d = difficultyById(difficulty) || difficultyById(DEFAULT_DIFFICULTY);
    var src = deck || DECK;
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
    if (diff === 'advanced') return n >= 6 ? 2 : 1;
    return 1;
  }

  function takeFrom(list, used, rng) {
    var avail = list.filter(function (e) { return e && !used[e.id]; });
    if (!avail.length) return null;
    var i = Math.floor(rng() * avail.length);
    if (i >= avail.length) i = avail.length - 1;
    return avail[i];
  }

  /* 카드 뽑기: 분류를 고르게 섞고, 같은 종목은 한 번만, BOSS는 정해진 장수만큼. */
  function draw(opts) {
    opts = opts || {};
    var rng = typeof opts.rng === 'function' ? opts.rng : Math.random;
    var count = clampCount(opts.count);
    var diff = normalizeDifficulty(opts.difficulty);
    var pool = deckFor(diff, opts.deck || DECK);
    if (!pool.length) return [];
    var used = {};
    var picked = [];

    /* 분류별 목표 장수 (고르게 나눠 담기) */
    var poolCats = poolCategories(pool);
    var q = {};
    poolCats.forEach(function (c) { q[c] = 0; });
    var order = shuffle(poolCats.slice(), rng);
    for (var i = 0; i < count; i++) q[order[i % order.length]] += 1;

    /* 1) BOSS 카드 먼저 (서로 다른 분류로) */
    var quota = opts.boss === false ? 0 : bossQuota(count, diff);
    var bossCats = [];
    for (var b = 0; b < quota; b++) {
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
      picked.push(resolveCard(bossEx, diff));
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
      var cands = cat ? pool.filter(function (e) { return e.cat === cat && !e.boss && !used[e.id]; }) : [];
      var ex = takeFrom(cands, used, rng);
      if (!ex && cat) ex = takeFrom(pool.filter(function (e) { return e.cat === cat && !used[e.id]; }), used, rng);
      if (!ex) ex = takeFrom(pool.filter(function (e) { return !e.boss; }), used, rng);
      if (!ex) ex = takeFrom(pool, used, rng);
      if (!ex) break;
      used[ex.id] = 1;
      if (q[ex.cat] > 0) q[ex.cat] -= 1;
      picked.push(resolveCard(ex, diff));
    }

    return shuffle(picked, rng);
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
    return pick ? resolveCard(pick, diff) : null;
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
    if (!cat) errors.push('분류를 골라 주세요');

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
    var custom = opts.custom || [];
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
   * 7. 내보내기
   * ======================================================= */
  return {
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
    shuffle: shuffle
  };
});
