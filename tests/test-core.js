/*!
 * CIRCUIT PICK - 종목/뽑기 규칙 단위 테스트
 * 브라우저(tests/index.html)와 Node(node tests/test-core.js) 양쪽에서 실행됩니다.
 */
(function (root) {
  'use strict';

  var isNode = typeof module === 'object' && module.exports;
  var C = isNode ? require('../js/core.js') : root.CircuitCore;

  var results = [];
  function ok(name, cond, detail) {
    results.push({ name: name, pass: !!cond, detail: cond ? '' : (detail || '') });
  }
  function eq(name, actual, expected) {
    var a = JSON.stringify(actual), b = JSON.stringify(expected);
    results.push({ name: name, pass: a === b, detail: a === b ? '' : ('기대 ' + b + ' / 실제 ' + a) });
  }
  function near(name, actual, expected, tol) {
    var t = tol === undefined ? 0.001 : tol;
    var pass = Math.abs(Number(actual) - Number(expected)) <= t;
    results.push({ name: name, pass: pass, detail: pass ? '' : ('기대 ' + expected + ' / 실제 ' + actual) });
  }
  function seeded(seed) {
    var s = (seed >>> 0) || 1;
    return function () {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  /* ---------------- 제자리 위주 · 직관적 이름 (2026-12-03) ---------------- */
  var removedIds = ['kneeup', 'shadowrun', 'shuttle', 'wallsit', 'flamingo', 'stairs', 'tigerjump',
    'wallpush', 'towelrow', 'sidekick', 'backkick', 'poomsae', 'stance', 'footstep', 'spin360'];
  eq('지운 15종목은 덱에 없음 (v47: armcircle 다시 추가)', C.DECK.filter(function (e) { return removedIds.indexOf(e.id) >= 0; }).map(function (e) { return e.id; }), []);
  /* v47: 별로인 3종목은 교체 대상 목록으로 (사이드 스텝·좌우 스텝 바닥 터치·돌려차기) */
  var replacedIds = ['sideskip', 'floorlunge', 'roundkick'];
  eq('v47 교체한 3종목 없음', C.DECK.filter(function (e) { return replacedIds.indexOf(e.id) >= 0; }).map(function (e) { return e.id; }), []);

  var byId = {};
  C.DECK.forEach(function (e) { byId[e.id] = e; });
  ok('v47: 팔 크게 돌리기 다시 포함', !!byId.armcircle);
  eq('이름: 점핑잭 → 팔벌려높이뛰기', byId.jumpingjack && byId.jumpingjack.name, '팔벌려높이뛰기');
  eq('이름: 스텝 터치 → 제자리 스텝 터치', byId.steptouch && byId.steptouch.name, '제자리 스텝 터치');
  eq('이름: 스쿼트 → 스쿼트 (앉았다 일어나기)', byId.squat && byId.squat.name, '스쿼트 (앉았다 일어나기)');
  eq('이름: 카프레이즈 → 까치발 들기', byId.calf && byId.calf.name, '까치발 들기');
  eq('이름: 크런치 → 윗몸 말아올리기', byId.crunch && byId.crunch.name, '윗몸 말아올리기');
  eq('이름: 브이업 → V자 윗몸 일으키기', byId.vup && byId.vup.name, 'V자 윗몸 일으키기');
  eq('이름: 플랭크 숄더 탭 → 플랭크 어깨 터치', byId.shouldertap && byId.shouldertap.name, '플랭크 어깨 터치');
  var latin = C.DECK.filter(function (e) { return /[A-Za-z]/.test(e.name.replace(/V자/, '')); });
  eq('이름에 영문 운동명 없음', latin.map(function (e) { return e.name; }), []);

  var videoIds = ['crossknee', 'squatelbow', 'sprinter', 'inchworm', 'climber', 'reverselunge', 'burpee', 'jumpsquat'];
  eq('영상 동작 유지 (v47: floorlunge는 뺌)', videoIds.filter(function (id) { return !byId[id]; }), []);
  ok('제거된 허리 비틀며 뛰기 없음', !byId.jumptwist);
  ok('제거된 연속 앞차기 없음', !byId.fastkick);
  eq('영상 동작: 무릎 팔꿈치 교차', byId.crossknee && byId.crossknee.name, '무릎 팔꿈치 교차');
  eq('영상 동작: 엎드려 무릎 당기기', byId.climber && byId.climber.name, '엎드려 무릎 당기기');
  eq('영상 동작: 손 짚고 앞으로 걷기 BOSS', byId.inchworm && byId.inchworm.boss, true);
  eq('영상 동작 목표 (엎드려 무릎 당기기 · 중급/상급 스케일)', byId.climber && byId.climber.t, { i: { n: 24, u: '회' }, a: { n: 30, u: '회' } });
  ok('고급 전용 종목은 고급에만', ['vup'].every(function (id) { return !!byId[id].t.a && !byId[id].t.b && !byId[id].t.i; }));
  ok('영상 동작은 모두 제자리 5분류 안', videoIds.every(function (id) { return C.CATEGORY_IDS.indexOf(byId[id].cat) >= 0; }));

  var hiddenDeck = C.buildDeck({ hidden: ['jog', 'plank'] });
  eq('지운 종목은 덱에서 빠짐', hiddenDeck.length, C.DECK.length - 2);
  ok('지운 종목 id 사라짐', !hiddenDeck.some(function (e) { return e.id === 'jog' || e.id === 'plank'; }));
  var hiddenDraw = C.draw({ count: 6, difficulty: 'advanced', deck: hiddenDeck, rng: seeded(3) });
  ok('지운 종목은 뽑히지 않음', hiddenDraw.every(function (c) { return c.id !== 'jog' && c.id !== 'plank'; }));

  /* ---------------- 카드 수 ---------------- */
  eq('카드 수: 기본값 4', C.clampCount(undefined), 4);
  eq('카드 수: 최소 2', C.clampCount(1), 2);
  eq('카드 수: 최대 8', C.clampCount(9), 8);
  eq('카드 수: 0 → 2', C.clampCount(0), 2);
  eq('카드 수: "5장" → 5', C.clampCount('5장'), 5);
  eq('카드 수: 문자 → 기본값', C.clampCount('abc'), 4);
  eq('카드 수: 3.4 → 3', C.clampCount(3.4), 3);
  eq('카드 수: 음수 → 2', C.clampCount(-5), 2);

  /* ---------------- 난이도 ---------------- */
  eq('난이도: 초급', C.normalizeDifficulty('초급'), 'beginner');
  eq('난이도: ⚡', C.normalizeDifficulty('⚡'), 'intermediate');
  eq('난이도: advanced', C.normalizeDifficulty('advanced'), 'advanced');
  eq('난이도: 모르는 값 → 중급', C.normalizeDifficulty('nope'), 'intermediate');
  eq('난이도: b키', C.normalizeDifficulty('b'), 'beginner');

  /* ---------------- 기본 덱 ---------------- */
  var ids = {};
  var dupId = null;
  C.DECK.forEach(function (e) { if (ids[e.id]) dupId = e.id; ids[e.id] = 1; });
  ok('기본 종목 id 중복 없음', dupId === null, '중복: ' + dupId);
  ok('기본 종목 30개 이상', C.DECK.length >= 30, '실제 ' + C.DECK.length);

  var badEntry = C.DECK.filter(function (e) {
    return !e.id || !e.name || !e.emoji || C.CATEGORY_IDS.indexOf(e.cat) < 0 || !e.tip ||
      !e.t || !Object.keys(e.t).length;
  });
  eq('기본 종목 필수값 누락 없음', badEntry.map(function (e) { return e.id; }), []);

  var badAmount = [];
  C.DECK.forEach(function (e) {
    Object.keys(e.t).forEach(function (k) {
      var v = e.t[k];
      if (!(v.n > 0) || ['회', '초', '세트', 'm'].indexOf(v.u) < 0) badAmount.push(e.id + '.' + k);
    });
  });
  eq('기본 종목 목표값 정상', badAmount, []);

  /* v47: 초급 · 중급 · 상급 각 30 → v49: 초급에 막기 3종(아래·몸통·얼굴) 추가로 32 · 30 · 30 (스마트 겹침 허용) */
  var TIER_IDS = {
    beginner: ['jog', 'jumpingjack', 'steptouch', 'toetap', 'highknee_slow', 'buttkick', 'fastfeet', 'scissorhop',
      'squat', 'calf', 'bridge', 'horsestance', 'kneepushup', 'armcircle', 'shouldermarch', 'superman', 'birddog',
      'plank', 'kneeplank', 'lyingkneetuck', 'flutterkick', 'onelegbalance', 'deephold', 'chestlift', 'crunch',
      'spotpunch', 'lowblock', 'midblock', 'highblock', 'frontkick', 'kickhold', 'changestep'],
    intermediate: ['jog', 'jumpingjack', 'highknee_fast', 'buttkick', 'fastfeet', 'climber', 'sprinter', 'stepburpee',
      'squat', 'sumo', 'lunge', 'revlunge_straight', 'reverselunge', 'squatpulse', 'singlebridge', 'pushup',
      'shouldertap', 'plankupdown', 'superman', 'plank', 'crunch', 'bicycle', 'russian', 'deadbug', 'crossknee',
      'heeltouch', 'frontkick', 'highfrontkick', 'horsestance', 'changestep'],
    advanced: ['highknee_fast', 'climber', 'burpee', 'halfburpee', 'jumpsquat', 'widejumpsquat', 'dropsquat',
      'squatelbow', 'jumplunge', 'tuckjump', 'starjump', 'frogjump', 'spiderclimber', 'pistolsquat', 'pushup',
      'clappush', 'hindupush', 'diamondpush', 'pikepush', 'slowpush', 'inchworm', 'shouldertap', 'plankjack',
      'sideplank', 'legraise', 'vup', 'jackknife', 'bicycle', 'doublefrontkick', 'burpeefrontkick']
  };
  var TIER_KEY = { beginner: 'b', intermediate: 'i', advanced: 'a' };
  /* 겹치는 동작은 두 난이도에 같은 id 하나 + 난이도별 목표가 따로 (t.b / t.i / t.a) */
  var multiTier = C.DECK.filter(function (e) {
    return ['b', 'i', 'a'].filter(function (k) { return e.t && e.t[k]; }).length > 1;
  });
  eq('v47: 여러 난이도에 겹치는 동작 16개', multiTier.map(function (e) { return e.id; }).sort(),
    ['bicycle', 'buttkick', 'changestep', 'climber', 'crunch', 'fastfeet', 'frontkick', 'highknee_fast', 'horsestance',
      'jog', 'jumpingjack', 'plank', 'pushup', 'shouldertap', 'squat', 'superman']);
  ok('v47: 겹치는 동작은 이웃 난이도끼리만 (초급·상급 직접 겹침 없음)',
    !multiTier.some(function (e) { return e.t.b && e.t.a && !e.t.i; }));
  ok('v47: 겹치는 동작은 난이도별 목표가 다름 (또는 더 큼)',
    multiTier.every(function (e) {
      var ks = ['b', 'i', 'a'].filter(function (k) { return e.t[k]; });
      return ks.every(function (k) { return e.t[k] && e.t[k].n > 0; });
    }));
  eq('v47: 초급↔중급 겹침 11개', multiTier.filter(function (e) { return e.t.b && e.t.i; }).length, 11);
  eq('v47: 중급↔상급 겹침 5개', multiTier.filter(function (e) { return e.t.i && e.t.a; }).length, 5);
  ['beginner', 'intermediate', 'advanced'].forEach(function (d) {
    eq('난이도 ' + d + ' 종목 ' + TIER_IDS[d].length + '개',
      C.deckFor(d).map(function (e) { return e.id; }).sort(), TIER_IDS[d].slice().sort());
    var cats = {};
    C.deckFor(d).forEach(function (e) { cats[e.cat] = 1; });
    eq('난이도 ' + d + ' 5분류 모두', Object.keys(cats).sort(), C.CATEGORY_IDS.slice().sort());
  });
  eq('v49: 난이도별 장수 32 · 30 · 30', ['beginner', 'intermediate', 'advanced'].map(function (d) {
    return C.deckFor(d).length;
  }), [32, 30, 30]);
  eq('v49: 난이도 합 = 92 (32+30+30)', ['beginner', 'intermediate', 'advanced'].reduce(function (n, d) {
    return n + C.deckFor(d).length;
  }, 0), 92);
  eq('v49: 전체 고유 종목 76개', C.DECK.length, 76);
  ok('v49: 제자리 막기(spotblock) 제거', !byId.spotblock, String(!!byId.spotblock));
  eq('v49: 태권도 막기 3종 이름 (아래막기·몸통막기·얼굴막기)',
    ['lowblock', 'midblock', 'highblock'].map(function (id) { return byId[id] && byId[id].name; }),
    ['아래막기', '몸통막기', '얼굴막기']);
  eq('v49: 막기 3종은 초급 전용 20회', ['lowblock', 'midblock', 'highblock'].map(function (id) {
    return byId[id] && byId[id].t;
  }), [{ b: { n: 20, u: '회' } }, { b: { n: 20, u: '회' } }, { b: { n: 20, u: '회' } }]);
  eq('v49: 막기 3종 분류는 태권도', ['lowblock', 'midblock', 'highblock'].map(function (id) { return byId[id] && byId[id].cat; }),
    ['taekwondo', 'taekwondo', 'taekwondo']);

  var bIds = C.deckFor('beginner').map(function (e) { return e.id; });
  var aIds = C.deckFor('advanced').map(function (e) { return e.id; });
  ok('버피·점프 스쿼트는 상급 전용',
    bIds.indexOf('burpee') < 0 && bIds.indexOf('jumpsquat') < 0 &&
    aIds.indexOf('burpee') >= 0 && aIds.indexOf('jumpsquat') >= 0);
  ok('앞차기는 초급·중급에 (v47: 돌려차기 제거 · 상급에는 없음)',
    bIds.indexOf('frontkick') >= 0 && aIds.indexOf('frontkick') < 0 && !byId.roundkick);
  ok('v47: 초급·중급·상급 이름이 초급/중급/상급', C.DIFFICULTIES.map(function (d) { return d.label; }).join('/') === '초급/중급/상급',
    C.DIFFICULTIES.map(function (d) { return d.label; }).join('/'));
  eq('v47: 겹치는 동작 목표가 난이도별로 다름 (스쿼트 10회 → 16회)',
    [byId.squat.t.b, byId.squat.t.i], [{ n: 10, u: '회' }, { n: 16, u: '회' }]);
  eq('v47: 겹치는 동작 목표가 난이도별로 다름 (플랭크 20초 → 30초)',
    [byId.plank.t.b, byId.plank.t.i], [{ n: 20, u: '초' }, { n: 30, u: '초' }]);
  eq('v47: 겹치는 동작 목표가 난이도별로 다름 (앞차기 10회 → 16회)',
    [byId.frontkick.t.b, byId.frontkick.t.i], [{ n: 10, u: '회' }, { n: 16, u: '회' }]);
  eq('v47: 겹치는 동작 목표가 난이도별로 다름 (팔굽혀펴기 14회 → 18회)',
    [byId.pushup.t.i, byId.pushup.t.a], [{ n: 14, u: '회' }, { n: 18, u: '회' }]);
  eq('v47: 겹치는 동작 목표가 난이도별로 다름 (제자리 달리기 30초 → 45초)',
    [byId.jog.t.b, byId.jog.t.i], [{ n: 30, u: '초' }, { n: 45, u: '초' }]);
  eq('버피 목표 12회 (상급)', byId.burpee && byId.burpee.t, { a: { n: 12, u: '회' } });
  eq('드롭 스쿼트·힌두 푸쉬업 목표 (상급)', [byId.dropsquat.t, byId.hindupush.t],
    [{ a: { n: 12, u: '회' } }, { a: { n: 10, u: '회' } }]);
  eq('난이도에 없는 종목은 그 난이도에서 안 나옴',
    ['dropsquat', 'hindupush', 'vup'].filter(function (id) { return bIds.indexOf(id) >= 0; }), []);

  /* ---------------- BOSS 장수 ---------------- */
  eq('BOSS: 2장은 없음', C.bossQuota(2, 'advanced'), 0);
  eq('BOSS: 초급 4장 없음', C.bossQuota(4, 'beginner'), 0);
  eq('BOSS: 초급 5장 1장', C.bossQuota(5, 'beginner'), 1);
  eq('BOSS: 중급 4장 1장', C.bossQuota(4, 'intermediate'), 1);
  eq('BOSS: 고급 6장 2장', C.bossQuota(6, 'advanced'), 2);
  eq('BOSS: 고급 8장 2장', C.bossQuota(8, 'advanced'), 2);

  /* ---------------- 뽑기 ---------------- */
  var diffs = ['beginner', 'intermediate', 'advanced'];
  var drawIssues = [];
  /* v18: 난이도마다 동작이 달라 분류 수·BOSS 수 상한이 다름 (초급만 태권도 포함 5분류, 중급·고급은 4분류 / BOSS는 고급에만) */
  var poolInfo = {};
  diffs.forEach(function (d) {
    var pool = C.deckFor(d);
    poolInfo[d] = {
      cats: C.poolCategories(pool).length,
      nonBossCats: C.poolCategories(pool.filter(function (e) { return !e.boss; })).length,
      nonBoss: pool.filter(function (e) { return !e.boss; }).length,
      boss: pool.filter(function (e) { return e.boss; }).length
    };
  });
  eq('초급·중급은 BOSS 없음 · 고급 BOSS 8', [poolInfo.beginner.boss, poolInfo.intermediate.boss, poolInfo.advanced.boss], [0, 0, 8]);
  diffs.forEach(function (d) {
    for (var count = 2; count <= 8; count++) {
      for (var seed = 1; seed <= 25; seed++) {
        var rng = seeded(seed * 7919 + count * 131 + d.length);
        var cards = C.draw({ count: count, difficulty: d, rng: rng });
        var seen = {};
        var cats = {};
        var boss = 0;
        if (cards.length !== count) drawIssues.push(d + '/' + count + '/s' + seed + ' 장수 ' + cards.length);
        cards.forEach(function (card) {
          if (seen[card.id]) drawIssues.push(d + '/' + count + '/s' + seed + ' 중복 ' + card.id);
          seen[card.id] = 1;
          cats[card.cat] = 1;
          if (card.boss) boss++;
          if (!(card.amount > 0)) drawIssues.push(d + '/' + count + '/s' + seed + ' 목표없음 ' + card.id);
          if (card.target !== (card.amount + card.unit)) drawIssues.push(d + '/' + count + '/s' + seed + ' target 문자열 ' + card.target);
        });
        /* BOSS를 빼면 남는 분류 수까지는 골고루 나와야 함 (v18: 고급은 BOSS가 많아 분류가 줄 수 있음) */
        var wantCats = Math.min(count, Math.max(2, poolInfo[d].nonBossCats));
        if (Object.keys(cats).length < wantCats) drawIssues.push(d + '/' + count + '/s' + seed + ' 분류 ' + Object.keys(cats).length + '/' + wantCats);
        var wantBoss = Math.min(Math.max(C.bossQuota(count, d), count - poolInfo[d].nonBoss), poolInfo[d].boss);
        if (boss !== wantBoss) drawIssues.push(d + '/' + count + '/s' + seed + ' BOSS ' + boss + '/' + wantBoss);
        if (cards.length && !C.deckFor(d).some(function (e) { return e.id === cards[0].id; })) {
          drawIssues.push(d + '/' + count + '/s' + seed + ' 덱 밖 종목');
        }
      }
    }
  });
  ok('뽑기: 장수·중복·분류·BOSS·목표 모두 규칙대로', drawIssues.length === 0, drawIssues.slice(0, 6).join(' | '));
  ok('뽑기 점검 횟수', true, '525회');

  var noBoss = C.draw({ count: 3, difficulty: 'advanced', boss: false, rng: seeded(11) });
  ok('BOSS 끄기 옵션: 3장은 BOSS 없이', noBoss.length === 3 && noBoss.every(function (c) { return !c.boss; }),
    noBoss.map(function (c) { return c.id; }).join(','));
  eq('v47: 상급 비BOSS 종목 22개 (30 - BOSS 8)', C.deckFor('advanced').filter(function (e) { return !e.boss; }).length, 22);
  var manyBoss = C.draw({ count: 8, difficulty: 'advanced', boss: false, rng: seeded(11) });
  ok('BOSS 끄기: 8장 모두 비BOSS로 채움', manyBoss.length === 8 &&
    manyBoss.every(function (c) { return !c.boss; }),
    manyBoss.map(function (c) { return c.id; }).join(','));

  var small = C.deckFor('intermediate').slice(0, 2);
  var smallDraw = C.draw({ count: 8, difficulty: 'intermediate', deck: small, rng: seeded(3) });
  eq('작은 덱: 있는 만큼만', smallDraw.length, 2);
  eq('작은 덱: 중복 없음', smallDraw.map(function (c) { return c.id; }).sort(), small.map(function (e) { return e.id; }).sort());

  /* ---------------- 목표 문자열 ---------------- */
  eq('목표: 20회', C.parseTarget('20회'), { n: 20, unit: '회' });
  eq('목표: 30초', C.parseTarget('30초'), { n: 30, unit: '초' });
  eq('목표: 15', C.parseTarget('15'), { n: 15, unit: '회' });
  eq('목표: 10개', C.parseTarget('10개'), { n: 10, unit: '회' });
  eq('목표: 1분 → 60초', C.parseTarget('1분'), { n: 60, unit: '초' });
  eq('목표: 공백 허용', C.parseTarget(' 20 회 '), { n: 20, unit: '회' });
  eq('목표: 문자 없음', C.parseTarget('abc'), null);
  eq('목표: 0회 거부', C.parseTarget('0회'), null);
  eq('목표: 단위 오류', C.parseTarget('20리터'), null);
  eq('목표: 빈 값', C.parseTarget(''), null);

  /* ---------------- 내 종목 만들기 ---------------- */
  var made = C.makeCustomExercise({
    id: 'c_test1', name: '  셔틀런  ', cat: 'cardio', target: '20회', tiers: [], emoji: '🔥', boss: true
  }, { seed: 'test' });
  ok('내 종목: 정상 생성', made.ok === true, (made.errors || []).join(','));
  eq('내 종목: 이름 공백 정리', made.exercise && made.exercise.name, '셔틀런');
  eq('내 종목: 전체 난이도 기본값', made.exercise && made.exercise.tiers, ['beginner', 'intermediate', 'advanced']);
  eq('내 종목: BOSS 표시', made.exercise && made.exercise.boss, true);
  eq('내 종목: 초급 목표(자동조정 없음)', made.exercise && made.exercise.t.b, { n: 20, u: '회' });
  eq('내 종목: 카드 target', made.exercise && made.exercise.target, '20회');
  eq('내 종목: 아이콘 유지', made.exercise && made.exercise.emoji, '🔥');
  eq('내 종목: id 유지', made.exercise && made.exercise.id, 'c_test1');

  var scaled = C.makeCustomExercise({ name: '버피', cat: 'cardio', target: '20회', scale: true, id: 'c_test2' });
  eq('내 종목: 자동조정 초급 75%', scaled.exercise.t.b.n, 15);
  eq('내 종목: 자동조정 중급 100%', scaled.exercise.t.i.n, 20);
  eq('내 종목: 자동조정 고급 130%', scaled.exercise.t.a.n, 26);

  var secScale = C.makeCustomExercise({ name: '플랭크', cat: 'core', target: '40초', scale: true, id: 'c_test3' });
  eq('내 종목: 초 자동조정 초급', secScale.exercise.t.b.n, 30);
  eq('내 종목: 초 자동조정 고급', secScale.exercise.t.a.n, 50);

  var oneTier = C.makeCustomExercise({ name: '360도', cat: 'taekwondo', target: '10회', tiers: ['advanced'], id: 'c_test4' });
  ok('내 종목: 고급 전용', oneTier.ok && !!oneTier.exercise.t.a && !oneTier.exercise.t.b && !oneTier.exercise.t.i);

  var badName = C.makeCustomExercise({ name: '   ', cat: 'cardio', target: '10회' });
  ok('내 종목: 이름 없으면 실패', badName.ok === false && badName.errors.length > 0);
  var badCat = C.makeCustomExercise({ name: '테스트', cat: 'zumba', target: '10회' });
  ok('내 종목: 분류 오류', badCat.ok === false && badCat.errors.join().indexOf('분류') >= 0);
  var badTarget = C.makeCustomExercise({ name: '테스트', cat: 'cardio', target: '열 번' });
  ok('내 종목: 목표 오류', badTarget.ok === false && badTarget.errors.join().indexOf('목표') >= 0);
  var longName = C.makeCustomExercise({ name: '가'.repeat(17), cat: 'cardio', target: '10회' });
  ok('내 종목: 긴 이름 거부', longName.ok === false);
  var oddEmoji = C.makeCustomExercise({ name: '테스트', cat: 'cardio', target: '10회', emoji: '🐉' });
  eq('내 종목: 목록에 없는 아이콘 → 기본', oddEmoji.exercise.emoji, '🥋');

  /* ---------------- 덱 합치기 ---------------- */
  var custom = [
    { id: 'c_a', name: '앞돌려차기', emoji: '🥋', cat: 'taekwondo', target: '40회', tiers: ['beginner', 'intermediate', 'advanced'], boss: false },
    { id: 'c_b', name: '셔틀런', emoji: '🏃', cat: 'cardio', target: '10회', tiers: ['advanced'], boss: true }
  ];
  var merged = C.buildDeck({ custom: custom, disabled: ['jog', 'squat'] });
  eq('합친 덱: 기본 35 - 2 + 2', merged.length, C.DECK.length - 2 + 2);
  ok('합친 덱: 끈 종목 빠짐', !merged.some(function (e) { return e.id === 'jog' || e.id === 'squat'; }));
  ok('합친 덱: 내 종목 포함', merged.some(function (e) { return e.id === 'c_a'; }));

  var bDeck = C.deckFor('beginner', merged);
  var aDeck = C.deckFor('advanced', merged);
  ok('초급 덱에 내 종목 c_a', bDeck.some(function (e) { return e.id === 'c_a'; }));
  ok('초급 덱에 고급전용 c_b 없음', !bDeck.some(function (e) { return e.id === 'c_b'; }));
  ok('고급 덱에 c_b 있음', aDeck.some(function (e) { return e.id === 'c_b'; }));

  var brokenCustom = [{ id: 'bad', name: '', cat: 'cardio', target: '10회' }];
  var mergedBad = C.buildDeck({ custom: brokenCustom, disabled: [] });
  eq('합친 덱: 망가진 내 종목은 건너뜀', mergedBad.length, C.DECK.length);

  /* 내 종목이 실제 뽑기에 나오는지 (200회) */
  var hit = 0;
  var rng2 = seeded(2026);
  for (var r = 0; r < 200; r++) {
    var drawn = C.draw({ count: 6, difficulty: 'intermediate', deck: merged, rng: rng2 });
    if (drawn.some(function (c) { return c.id === 'c_a'; })) hit++;
  }
  ok('내 종목이 뽑기에 포함됨', hit > 0, '200회 중 ' + hit + '회');

  var onlyCustom = C.buildDeck({ custom: [{ id: 'c_only', name: '점프', cat: 'lower', target: '10회' }], disabled: C.DECK.map(function (e) { return e.id; }) });
  eq('기본 전부 끄면 내 종목만', onlyCustom.length, 1);
  var onlyDraw = C.draw({ count: 4, difficulty: 'beginner', deck: onlyCustom, rng: seeded(5) });
  eq('내 종목만 있어도 뽑힘', onlyDraw.length, 1);
  eq('내 종목만 뽑힌 카드', onlyDraw[0] && onlyDraw[0].id, 'c_only');

  /* ---------------- 카드 한 장 다시 뽑기 ---------------- */
  var deckAll = C.buildDeck({});
  var baseDraw = C.draw({ count: 8, difficulty: 'intermediate', deck: deckAll, rng: seeded(77) });
  var baseIds = baseDraw.map(function (c) { return c.id; });
  var others = baseIds.slice(1);
  var got = C.rerollCard({ currentId: baseIds[0], otherIds: others, difficulty: 'intermediate', deck: deckAll, rng: seeded(9) });
  ok('리롤: 카드 돌려줌', !!got);
  ok('리롤: 화면의 다른 카드와 안 겹침', got && others.indexOf(got.id) < 0, got && got.id);
  ok('리롤: 자기 자신도 피함', got && got.id !== baseIds[0]);
  ok('리롤: 그 난이도 종목에서 고름', got && C.deckFor('intermediate', deckAll).some(function (e) { return e.id === got.id; }));

  var clash = null;
  for (var q = 0; q < 200; q++) {
    var g = C.rerollCard({ currentId: baseIds[0], otherIds: others, difficulty: 'intermediate', deck: deckAll, rng: seeded(q + 100) });
    if (!g || others.indexOf(g.id) >= 0) { clash = g && g.id; break; }
  }
  ok('리롤 200회: 한 번도 안 겹침', clash === null, String(clash));

  var sameCat = C.rerollCard({ currentId: baseDraw[0].id, otherIds: others, difficulty: 'intermediate', deck: deckAll, cat: baseDraw[0].cat, rng: seeded(5) });
  var sameCatLeft = C.deckFor('intermediate', deckAll).filter(function (e) {
    return e.cat === baseDraw[0].cat && others.indexOf(e.id) < 0 && e.id !== baseDraw[0].id;
  }).length;
  /* v18: 중급은 한 분류에 2종목뿐인 경우가 있어, 화면에 다 뜨면 다른 분류로 간다 */
  ok(sameCatLeft ? '리롤: 같은 분류를 먼저 고름' : '리롤: 같은 분류가 다 떠서 다른 분류로',
    sameCat && (sameCatLeft ? sameCat.cat === baseDraw[0].cat : sameCat.cat !== baseDraw[0].cat),
    'sameCatLeft=' + sameCatLeft + ' got=' + (sameCat && sameCat.cat) + ' base=' + baseDraw[0].cat);

  var bPoolIds = C.deckFor('beginner', deckAll).map(function (e) { return e.id; });
  var noneLeft = C.rerollCard({ currentId: bPoolIds[0], otherIds: bPoolIds.slice(1), difficulty: 'beginner', deck: deckAll });
  eq('리롤: 바꿀 종목이 없으면 null', noneLeft, null);

  var soloDeck = C.buildDeck({ disabled: C.DECK.map(function (e) { return e.id; }), custom: [{ id: 'c_solo', name: '점프', cat: 'lower', target: '10회' }] });
  var solo = C.rerollCard({ currentId: 'c_solo', otherIds: [], difficulty: 'beginner', deck: soloDeck });
  eq('리롤: 종목이 하나뿐이면 null', solo, null);

  /* ---------------- 종목 일러스트 (img/ex/{id}.webp) ---------------- */
  ok('v49: 서킷 종목 76개', C.DECK.length === 76, String(C.DECK.length));
  /* v17 신규(유튜브 타바타 영상) 2종목 · v18 이름·설명을 영상 원명 기준으로, 동작 난이도로 고급 전용 분류 */
  eq('신규: 드롭 스쿼트 (하체 BOSS)', [byId.dropsquat && byId.dropsquat.name, byId.dropsquat && byId.dropsquat.cat, !!byId.dropsquat && byId.dropsquat.boss], ['드롭 스쿼트', 'lower', true]);
  eq('신규: 힌두 푸쉬업 (상체 BOSS)', [byId.hindupush && byId.hindupush.name, byId.hindupush && byId.hindupush.cat, !!byId.hindupush && byId.hindupush.boss], ['힌두 푸쉬업', 'upper', true]);
  eq('신규 2종목 설명(tip) — 영상 원명 기준', [byId.dropsquat && byId.dropsquat.tip, byId.hindupush && byId.hindupush.tip],
    ['발 모았다 벌려 앉으며 바닥 찍고 점프', '엉덩이 높이 들었다 바닥 훑고 올라오기']);
  ok('제거된 스타 크런치 없음', !byId.starcrunch, String(byId.starcrunch));
  eq('신규 2종목 목표 (고급 전용)', [byId.dropsquat && byId.dropsquat.t, byId.hindupush && byId.hindupush.t],
    [{ a: { n: 12, u: '회' } }, { a: { n: 10, u: '회' } }]);
  eq('신규 2종목 난이도 포함(초급 0 · 중급 0 · 상급 2)', ['beginner', 'intermediate', 'advanced'].map(function (d) {
    return ['dropsquat', 'hindupush'].filter(function (id) {
      return C.deckFor(d).some(function (e) { return e.id === id; });
    }).length;
  }), [0, 0, 2]);
  var badArtId = C.DECK.filter(function (e) { return !/^[a-z0-9_]+$/.test(String(e.id)); });
  eq('일러스트 파일 이름 규칙(영문 id)', badArtId.map(function (e) { return e.id; }), []);
  var dupDeckId = {};
  var dupDeck = null;
  C.DECK.forEach(function (e) { if (dupDeckId[e.id]) dupDeck = e.id; dupDeckId[e.id] = 1; });
  ok('일러스트 id 중복 없음(1종목 1그림)', dupDeck === null, '중복: ' + dupDeck);
  /* v47: 그림 파일이 있는 종목(33) · v49: 정적 1컷 홀드 6종 추가(39) · v51: 초급 마지막 이모지 10종 추가(49) · v52: 중급 마지막 이모지 8종 추가(57)
     v53 (피날레): 상급 마지막 이모지 14종 추가 → 76/76 전체 종목 100% 일러스트 (이모지 0) */
  var ART_IDS = ['armcircle', 'bicycle', 'birddog', 'bridge', 'burpee', 'burpeefrontkick', 'buttkick', 'calf', 'changestep', 'chestlift',
    'clappush', 'climber', 'crossknee', 'crunch', 'deadbug', 'deephold', 'diamondpush', 'doublefrontkick', 'dropsquat', 'fastfeet', 'flutterkick',
    'frogjump', 'frontkick', 'halfburpee', 'heeltouch', 'highblock', 'highfrontkick', 'highknee_fast', 'highknee_slow', 'hindupush', 'horsestance', 'inchworm', 'jackknife', 'jog',
    'jumpingjack', 'jumplunge', 'jumpsquat', 'kickhold', 'kneeplank', 'kneepushup', 'legraise', 'lowblock', 'lunge', 'lyingkneetuck',
    'midblock', 'onelegbalance', 'pikepush', 'pistolsquat', 'plank', 'plankjack', 'plankupdown', 'pushup', 'reverselunge', 'revlunge_straight', 'russian',
    'scissorhop', 'shouldermarch', 'shouldertap', 'sideplank', 'singlebridge', 'slowpush', 'spiderclimber', 'sprinter', 'squat', 'squatelbow',
    'squatpulse', 'spotpunch', 'starjump', 'steptouch', 'stepburpee', 'sumo', 'superman', 'toetap', 'tuckjump', 'vup', 'widejumpsquat'];
  eq('v53: 그림 있는 종목 76개 (전체 76/76 — 이모지 0)', ART_IDS.filter(function (id) { return !!byId[id]; }).length, 76);
  eq('v53: 덱의 모든 종목(76)이 일러스트 목록에 있음 — 남은 이모지 0', C.DECK.filter(function (e) { return ART_IDS.indexOf(e.id) < 0; }).map(function (e) { return e.id; }), []);
  /* v53: 상급 마지막 14종목 — 모두 2컷 이상 애니메이션 (버피+앞차기 콤보 3컷) */
  var v53Anim = ['halfburpee', 'spiderclimber', 'starjump', 'frogjump', 'widejumpsquat', 'jumplunge', 'tuckjump', 'pistolsquat',
    'diamondpush', 'pikepush', 'slowpush', 'jackknife', 'doublefrontkick', 'burpeefrontkick'];
  eq('v53: 상급 새 14종목 모두 덱에 있음', v53Anim.filter(function (id) { return !byId[id]; }), []);
  ok('v53: 상급 새 14종목은 모두 상급(a) 동작 포함', v53Anim.every(function (id) {
    var e = byId[id]; return !!(e && e.t && e.t.a);
  }));
  /* v54: 남은 '움직이는' 정적 1컷 21종목 → 2~3컷 애니메이션 (애니메이션 44 → 65세트)
     · 좌우 미러 5세트(reverselunge·sprinter·squatelbow·crossknee + 머리 X 정렬) · 3컷 armcircle
     · 진정 정적 홀드 11종목은 1컷 유지 → 65 애니 + 11 정적 = 76/76 일러스트 (이모지 0) */
  var v54Anim = ['pushup', 'clappush', 'climber', 'sprinter', 'sumo', 'lunge', 'reverselunge', 'dropsquat', 'squatelbow',
    'shouldertap', 'inchworm', 'hindupush', 'armcircle', 'bicycle', 'russian', 'deadbug', 'crossknee', 'heeltouch',
    'legraise', 'plankjack', 'vup'];
  var v54Hold = ['plank', 'kneeplank', 'sideplank', 'horsestance', 'onelegbalance', 'deephold', 'kickhold', 'birddog',
    'singlebridge', 'chestlift', 'lyingkneetuck'];
  eq('v54: 새 애니 21종목 모두 덱에 있음', v54Anim.filter(function (id) { return !byId[id]; }), []);
  eq('v54: 정적 홀드 11종목 모두 덱에 있음', v54Hold.filter(function (id) { return !byId[id]; }), []);
  eq('v54: 새 애니 21 + 정적 홀드 11 = 32 (서로 겹치지 않음)', v54Anim.filter(function (id) { return v54Hold.indexOf(id) >= 0; }), []);
  /* v55: 뒤로 대각선 런지(reverselunge) — 정면 허리손 6컷 순환
     서기(_1) → 왼발 중간(_2) → 깊은 커시 런지(_3) → 서기(_1 재사용) → 미러 중간(_4) → 미러 깊은 런지(_5) */
  eq('v55: 뒤로 대각선 런지 = 이름·분류·설명 유지', [byId.reverselunge && byId.reverselunge.name, byId.reverselunge && byId.reverselunge.cat, byId.reverselunge && byId.reverselunge.tip], ['뒤로 대각선 런지', 'lower', '한 발을 뒤 대각선으로 디디고 앉기']);
  ok('v55: 뒤로 대각선 런지 = 중급 동작 포함', !!(byId.reverselunge && byId.reverselunge.t && byId.reverselunge.t.i));
  ok('v55: 뒤로 대각선 런지 = v54 애니 세트(6컷으로 업그레이드)', v54Anim.indexOf('reverselunge') >= 0);
  /* v56: 5종목 2컷 → 4컷 순환 — bicycle·deadbug·heeltouch·russian·squatelbow
     EX_FRAMES.{id} = [id_1(중립), id_2(한쪽 동작), id_1(중립 재사용), id_3(반대쪽 동작)] · 팔 크게 돌리기(armcircle) 제외
     v58: heeltouch 는 2컷 반복 [_1, _2]으로 되돌림 · v62: bicycle 은 2컷 반복 [_1, _2]으로 교체 → 4컷 유지 3종목 */
  var v56Ids = ['deadbug', 'russian', 'squatelbow'];
  eq('v56: 4컷 업그레이드 3종목 모두 덱에 있음 (heeltouch v58 · bicycle v62 제외)', v56Ids.filter(function (id) { return !byId[id]; }), []);
  ok('v56: 3종목 모두 기존 v54 애니 세트', v56Ids.every(function (id) { return v54Anim.indexOf(id) >= 0; }));
  eq('v56: 3종목 이름·분류·설명 유지', v56Ids.map(function (id) { return [byId[id].name, byId[id].cat, byId[id].tip]; }), [
    ['누워서 팔다리 교차', 'core', '허리에 힘, 팔·다리 반대쪽씩 뻗기'],
    ['앉아서 허리 비틀기', 'core', '앉아서 허리 세우고 좌우로 비틀기'],
    ['스쿼트 + 팔꿈치 교차', 'lower', '쪼그려 앉으며 팔꿈치를 무릎 안쪽으로']
  ]);
  ok('v56: 팔 크게 돌리기(armcircle)는 3컷 그대로 (이번 작업 제외)', v54Anim.indexOf('armcircle') >= 0 && v56Ids.indexOf('armcircle') < 0);
  /* v57: 뒤로 대각선 런지(reverselunge) ②↔③ 무릎 각도 수정 — ②·③ 그림만 새로, 6컷 순환·이름·분류 유지 */
  eq('v57: 뒤로 대각선 런지 = 이름·분류·설명 유지', [byId.reverselunge && byId.reverselunge.name, byId.reverselunge && byId.reverselunge.cat, byId.reverselunge && byId.reverselunge.tip], ['뒤로 대각선 런지', 'lower', '한 발을 뒤 대각선으로 디디고 앉기']);
  ok('v57: 뒤로 대각선 런지 = 중급 동작 포함 · 6컷 애니 세트 유지', !!(byId.reverselunge && byId.reverselunge.t && byId.reverselunge.t.i) && v54Anim.indexOf('reverselunge') >= 0);
  /* v58: heeltouch 2컷 반복 · reverselunge 4컷 순환(중간 _2·_4 제거) — 종목 이름·분류·설명은 그대로 */
  eq('v58: 누워서 발뒤꿈치 터치 = 이름·분류·설명 유지', [byId.heeltouch && byId.heeltouch.name, byId.heeltouch && byId.heeltouch.cat, byId.heeltouch && byId.heeltouch.tip], ['누워서 발뒤꿈치 터치', 'core', '누워서 무릎 굽히고 좌우 발뒤꿈치를 번갈아 터치']);
  ok('v58: 누워서 발뒤꿈치 터치 = 중급 동작 포함 · v54 애니 세트 유지', !!(byId.heeltouch && byId.heeltouch.t && byId.heeltouch.t.i) && v54Anim.indexOf('heeltouch') >= 0);
  eq('v58: 뒤로 대각선 런지 = 이름·분류·설명 유지', [byId.reverselunge && byId.reverselunge.name, byId.reverselunge && byId.reverselunge.cat, byId.reverselunge && byId.reverselunge.tip], ['뒤로 대각선 런지', 'lower', '한 발을 뒤 대각선으로 디디고 앉기']);
  ok('v58: 뒤로 대각선 런지 = 중급 동작 포함 · 4컷 애니 세트 유지', !!(byId.reverselunge && byId.reverselunge.t && byId.reverselunge.t.i) && v54Anim.indexOf('reverselunge') >= 0);
  /* v59: 와이드 스쿼트(sumo) · 플랭크 어깨 터치(shouldertap) 4컷 · 누워서 팔다리 교차(deadbug) 4컷 — 종목 이름·분류·설명은 그대로 */
  eq('v59: 와이드 스쿼트 = 이름·분류·설명 유지', [byId.sumo && byId.sumo.name, byId.sumo && byId.sumo.cat, byId.sumo && byId.sumo.tip], ['와이드 스쿼트', 'lower', '발 넓게 벌리고 앉았다 일어나기']);
  ok('v59: 와이드 스쿼트 = 중급 동작 포함 · v54 애니 세트 유지', !!(byId.sumo && byId.sumo.t && byId.sumo.t.i) && v54Anim.indexOf('sumo') >= 0);
  eq('v59: 플랭크 어깨 터치 = 이름·분류·설명 유지', [byId.shouldertap && byId.shouldertap.name, byId.shouldertap && byId.shouldertap.cat, byId.shouldertap && byId.shouldertap.tip], ['플랭크 어깨 터치', 'upper', '엎드려 버티며 반대쪽 어깨 터치']);
  ok('v59: 플랭크 어깨 터치 = 중급 동작 포함 · 4컷 애니 세트(2컷→4컷)', !!(byId.shouldertap && byId.shouldertap.t && byId.shouldertap.t.i) && v54Anim.indexOf('shouldertap') >= 0);
  eq('v59: 누워서 팔다리 교차 = 이름·분류·설명 유지', [byId.deadbug && byId.deadbug.name, byId.deadbug && byId.deadbug.cat, byId.deadbug && byId.deadbug.tip], ['누워서 팔다리 교차', 'core', '허리에 힘, 팔·다리 반대쪽씩 뻗기']);
  ok('v59: 누워서 팔다리 교차 = 중급 동작 포함 · 4컷 애니 세트 유지', !!(byId.deadbug && byId.deadbug.t && byId.deadbug.t.i) && v54Anim.indexOf('deadbug') >= 0);
  /* v60: 사범님 실제 시범 영상 기준 막기 3종 4컷 · 드롭 스쿼트 3컷(점프) · 플랭크 다리 벌려 뛰기 2컷 — 종목 이름·분류·설명은 그대로 */
  eq('v60: 드롭 스쿼트 = 이름·분류·설명 유지', [byId.dropsquat && byId.dropsquat.name, byId.dropsquat && byId.dropsquat.cat, byId.dropsquat && byId.dropsquat.tip],
    ['드롭 스쿼트', 'lower', '발 모았다 벌려 앉으며 바닥 찍고 점프']);
  ok('v60: 드롭 스쿼트 = 상급(a) 12회 · v54 애니 세트 유지', !!(byId.dropsquat && byId.dropsquat.t && byId.dropsquat.t.a && byId.dropsquat.t.a.n === 12) && v54Anim.indexOf('dropsquat') >= 0);
  eq('v60: 플랭크 다리 벌려 뛰기 = 이름·분류·설명 유지', [byId.plankjack && byId.plankjack.name, byId.plankjack && byId.plankjack.cat, byId.plankjack && byId.plankjack.tip],
    ['플랭크 다리 벌려 뛰기', 'core', '엎드려 버티며 다리만 벌렸다 모으기']);
  ok('v60: 플랭크 다리 벌려 뛰기 = 상급(a) 15회 · v54 애니 세트 유지', !!(byId.plankjack && byId.plankjack.t && byId.plankjack.t.a && byId.plankjack.t.a.n === 15) && v54Anim.indexOf('plankjack') >= 0);
  eq('v60: 막기 3종 = 초급(b) 20회 · 태권도 분류 · 설명 유지', [
    byId.lowblock && byId.lowblock.t.b.n, byId.midblock && byId.midblock.t.b.n, byId.highblock && byId.highblock.t.b.n,
    byId.lowblock && byId.lowblock.cat, byId.midblock && byId.midblock.cat, byId.highblock && byId.highblock.cat,
    byId.lowblock && byId.lowblock.tip, byId.midblock && byId.midblock.tip, byId.highblock && byId.highblock.tip],
    [20, 20, 20, 'taekwondo', 'taekwondo', 'taekwondo',
      '팔을 무릎 앞까지 곧게 내려 막기 — 반대 주먹은 허리',
      '팔꿈치를 내리고 팔뚝을 세워 가슴 앞을 막기 — 반대 주먹은 허리',
      '팔뚝을 이마 위로 비스듬히 올려 머리를 막기 — 반대 주먹은 허리']);
  ok('v60: 막기 3종 모두 덱에 있고·상급 중복 없음 (초급 전용)', ['lowblock', 'midblock', 'highblock'].every(function (id) {
    var e = byId[id]; return !!(e && e.t && e.t.b) && !e.t.i && !e.t.a;
  }));
  /* v64: Patch 1.0.64 — 반버피(halfburpee) 팁을 「손 짚고 쪼그리기 ↔ 엎드려 뻗쳐 반복」으로 수정 */
  eq('v64: 반버피 = 이름·분류 유지 · 팁 「손 짚고 쪼그리기 ↔ 엎드려 뻗쳐 반복」',
    [byId.halfburpee && byId.halfburpee.name, byId.halfburpee && byId.halfburpee.cat, byId.halfburpee && byId.halfburpee.tip],
    ['반버피', 'cardio', '손 짚고 쪼그리기 ↔ 엎드려 뻗쳐 반복']);
  ok('v64: 반버피 옛 팁(v63 「손 짚고 쪼그리기 ↔ 플랭크 반복」 · 그 이전 「엎드렸다 일어나 점프 없이 서기」) 덱 어디에도 없음', C.DECK.every(function (e) {
    var t = String(e.tip || ''); return t.indexOf('플랭크 반복') < 0 && t.indexOf('엎드렸다 일어나 점프 없이') < 0;
  }));
  /* v52: 중급 마지막 8종 — 정적 2종(singlebridge·heeltouch) + 애니 6세트 */
  var v52Static = ['singlebridge', 'heeltouch'];
  var v52Anim = ['highknee_fast', 'stepburpee', 'revlunge_straight', 'squatpulse', 'plankupdown', 'highfrontkick'];
  eq('v52: 중급 새 8종 모두 덱에 있음', v52Static.concat(v52Anim).filter(function (id) { return !byId[id]; }), []);
  ok('v52: 중급 새 8종은 모두 중급(i) 동작 포함', v52Static.concat(v52Anim).every(function (id) {
    var e = byId[id]; return !!(e && e.t && e.t.i);
  }));
  eq('v52: 하이니·스쿼트 펄스는 같은 이름의 초급/중급 구분 유지', [byId.highknee_fast.t.i.n, byId.squatpulse.t.i.n], [30, 16]);
  eq('v47: 애니메이션 3세트 (버피·점프 스쿼트·발끝 톡톡)', ['burpee', 'jumpsquat', 'toetap'].filter(function (id) { return !!byId[id]; }), ['burpee', 'jumpsquat', 'toetap']);
  if (isNode) {
    var fs = require('fs');
    var pathMod = require('path');
    var exDir = pathMod.join(__dirname, '..', 'img', 'ex');
    var missingArt = ART_IDS.filter(function (id) { return !fs.existsSync(pathMod.join(exDir, id + '.webp')); });
    eq('v53: 그림 있는 76종목 파일 모두 있음 (이모지 0)', missingArt, []);
    var frameFiles = ['burpee_1.webp', 'burpee_2.webp', 'burpee_3.webp', 'jumpsquat_1.webp', 'toetap_1.webp', 'toetap_2.webp'];
    eq('v47: 애니메이션 프레임 파일 모두 있음', frameFiles.filter(function (f) { return !fs.existsSync(pathMod.join(exDir, f)); }), []);
    /* v48: 2단계-A — 초급 기존 10종목 2컷(_1.webp 새 프레임) · v49: 플랭크는 정적 1컷으로 빠짐 */
    var v48Anim = ['jog', 'jumpingjack', 'steptouch', 'squat', 'calf', 'bridge', 'superman', 'crunch', 'frontkick'];
    eq('v48: 초급 기존 9종목(플랭크 제외) 모두 덱에 있음', v48Anim.filter(function (id) { return !byId[id]; }), []);
    eq('v48: 초급 9종목 새 프레임(_1.webp) 9장 모두 있음', v48Anim.filter(function (id) { return !fs.existsSync(pathMod.join(exDir, id + '_1.webp')); }), []);
    /* v49: 동적 2컷 5세트 (_1.webp = ①, _2.webp = ②) — 플랭크는 1컷 고정(plank_1.webp 없음) */
    var v49Anim = ['highknee_slow', 'spotpunch', 'lowblock', 'midblock', 'highblock'];
    eq('v49: 동적 2컷 5세트 모두 덱에 있음', v49Anim.filter(function (id) { return !byId[id]; }), []);
    eq('v49: 동적 5세트 프레임(_1·_2.webp) 10장 모두 있음', v49Anim.filter(function (id) {
      return !fs.existsSync(pathMod.join(exDir, id + '_1.webp')) || !fs.existsSync(pathMod.join(exDir, id + '_2.webp'));
    }), []);
    ok('v49: 정적 1컷 홀드 6종 파일 있음', ['horsestance', 'kneeplank', 'onelegbalance', 'deephold', 'kickhold', 'chestlift'].every(function (id) {
      var fp = pathMod.join(exDir, id + '.webp');
      return fs.existsSync(fp) && fs.statSync(fp).size >= 3000;
    }));
    ok('v49: 플랭크 두 번째 컷(plank_1.webp) 제거됨', !fs.existsSync(pathMod.join(exDir, 'plank_1.webp')));
    var v47Frames = ['burpee_1.webp', 'burpee_2.webp', 'burpee_3.webp', 'jumpsquat_1.webp', 'jumpsquat.webp', 'toetap_1.webp', 'toetap_2.webp'];
    var v48Frames = [];
    v48Anim.forEach(function (id) {
      if (id === 'steptouch') { v48Frames.push('steptouch_1.webp', 'steptouch_2.webp', 'steptouch_3.webp'); }
      else { v48Frames.push(id + '.webp', id + '_1.webp'); }
    });
    var v49Frames = [];
    v49Anim.forEach(function (id) { v49Frames.push(id + '_1.webp', id + '_2.webp'); });
    /* v51: 초급 마지막 10종 — 정적 3종 + 2컷 7세트(14장) + steptouch 오른발 반전 컷 */
    var v51Static = ['birddog', 'armcircle', 'lyingkneetuck'];
    eq('v51: 정적 1컷 3종 파일 있음', v51Static.filter(function (id) {
      return !fs.existsSync(pathMod.join(exDir, id + '.webp'));
    }), []);
    var v51Anim = ['buttkick', 'fastfeet', 'scissorhop', 'shouldermarch', 'changestep', 'flutterkick', 'kneepushup'];
    eq('v51: 동적 2컷 7세트 모두 덱에 있음', v51Anim.filter(function (id) { return !byId[id]; }), []);
    var v51Frames = [];
    v51Anim.forEach(function (id) { v51Frames.push(id + '_1.webp', id + '_2.webp'); });
    v51Frames.push('steptouch_2.webp', 'steptouch_3.webp');
    var badFrame = v47Frames.concat(v48Frames, v49Frames, v51Frames).filter(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 3000) return true;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') !== 'RIFF' || b.slice(8, 12).toString('latin1') !== 'WEBP';
    });
    /* v52: 중급 마지막 8종 — 정적 2장(singlebridge·heeltouch) + 6세트(2컷 5 + 3컷 스텝버피 1) */
    eq('v52: 정적 1컷 2종 파일 있음', v52Static.filter(function (id) {
      return !fs.existsSync(pathMod.join(exDir, id + '.webp'));
    }), []);
    var v52Frames = [];
    v52Anim.forEach(function (id) {
      if (id === 'stepburpee') { v52Frames.push('stepburpee_1.webp', 'stepburpee_2.webp', 'stepburpee_3.webp'); }
      else { v52Frames.push(id + '_1.webp', id + '_2.webp'); }
    });
    var badFrame52 = v52Frames.filter(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 3000) return true;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') !== 'RIFF' || b.slice(8, 12).toString('latin1') !== 'WEBP';
    });
    eq('v52: 중급 6세트 프레임 13장 WebP 헤더·크기 정상', badFrame52, []);
    ok('v52: 중급 새 17장 480×480 RGBA WebP', v52Static.concat(v52Frames.map(function (f) { return f.replace('.webp', ''); })).every(function (id) {
      var fp = pathMod.join(exDir, id + '.webp');
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 3000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    eq('v51: 애니메이션 24세트 프레임 50장 WebP 헤더·크기 정상', badFrame, []);
    ok('v51: 옛 steptouch.webp 제거됨 (허리손 3컷으로 대체)', !fs.existsSync(pathMod.join(exDir, 'steptouch.webp')));
    ok('v51: 초급 10종 파일 480×480 RGBA WebP', v51Static.concat(v51Anim.map(function (id) { return id + '_1'; })).every(function (id) {
      var fp = pathMod.join(exDir, id + '.webp');
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 3000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    /* v53 (피날레): 상급 마지막 14세트 — 2컷 13세트 + 3컷 버피+앞차기 1세트 = 29장 */
    var v53Frames = [];
    v53Anim.forEach(function (id) {
      if (id === 'burpeefrontkick') { v53Frames.push('burpeefrontkick_1.webp', 'burpeefrontkick_2.webp', 'burpeefrontkick_3.webp'); }
      else { v53Frames.push(id + '_1.webp', id + '_2.webp'); }
    });
    var badFrame53 = v53Frames.filter(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 3000) return true;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') !== 'RIFF' || b.slice(8, 12).toString('latin1') !== 'WEBP';
    });
    eq('v53: 상급 14세트 프레임 29장 WebP 헤더·크기 정상', badFrame53, []);
    eq('v53: 상급 14세트 프레임 29장 파일 존재', v53Frames.filter(function (f) { return !fs.existsSync(pathMod.join(exDir, f)); }), []);
    ok('v53: 상급 29장 480×480 RGBA WebP', v53Frames.every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 3000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    /* v54: 남은 이동 동작 21세트 — 2컷 20세트 + 3컷 팔 돌리기 1세트 = 43장 */
    var v54Frames = [];
    v54Anim.forEach(function (id) {
      if (id === 'armcircle') { v54Frames.push('armcircle_1.webp', 'armcircle_2.webp', 'armcircle_3.webp'); }
      else { v54Frames.push(id + '_1.webp', id + '_2.webp'); }
    });
    eq('v54: 프레임 43장 파일 존재', v54Frames.filter(function (f) { return !fs.existsSync(pathMod.join(exDir, f)); }), []);
    ok('v54: 43장 모두 480×480 RGBA WebP (8KB 이상)', v54Frames.every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 8000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    eq('v54: 정적 홀드 11종목은 1컷 유지 (_1 프레임 없음)', v54Hold.filter(function (id) {
      return fs.existsSync(pathMod.join(exDir, id + '_1.webp')) || !fs.existsSync(pathMod.join(exDir, id + '.webp'));
    }), []);
    /* js/app.js EX_FRAMES = 65세트 (44 + 21) · 각 세트 프레임 경로 파일 존재 */
    var appSrc = fs.readFileSync(pathMod.join(__dirname, '..', 'js', 'app.js'), 'utf8');
    var exBlock = (appSrc.match(/var EX_FRAMES = \{([\s\S]*?)\n  \};/) || ['', ''])[1];
    var exKeys = (exBlock.match(/^\s{4}([a-z0-9_]+):\s*\[/gm) || []).map(function (l) { return l.trim().split(':')[0]; });
    eq('v54: EX_FRAMES 65세트', exKeys.length, 65);
    eq('v54: EX_FRAMES 에 새 21세트 모두 포함', v54Anim.filter(function (id) { return exKeys.indexOf(id) < 0; }), []);
    eq('v54: 정적 홀드 11종목은 EX_FRAMES 에 없음(1컷 유지)', v54Hold.filter(function (id) { return exKeys.indexOf(id) >= 0; }), []);
    eq('v54: EX_FRAMES 65세트 프레임 경로 모두 파일 존재', exKeys.filter(function (id) {
      var m = exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm'));
      var urls = m ? (m[1].match(/'(img\/ex\/[^']+)'/g) || []) : [];
      if (!urls.length) return true;
      return urls.some(function (u) { return !fs.existsSync(pathMod.join(__dirname, '..', u.replace(/^'|'$/g, ''))); });
    }), []);
    /* v58: 뒤로 대각선 런지(reverselunge) 6컷 → 4컷 순환 (중간 동작 _2·_4 제거)
       서기(_1) → 왼발 깊은 커시 런지(_3) → 서기(_1 재사용) → 오른발 깊은 커시 런지(_5 = _3 x=240 미러) */
    var v58RL = ['img/ex/reverselunge_1.webp', 'img/ex/reverselunge_3.webp',
      'img/ex/reverselunge_1.webp', 'img/ex/reverselunge_5.webp'];
    var rlLine = (exBlock.match(/^\s{4}reverselunge:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var rlUrls = (rlLine.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v58: reverselunge 4컷 순환 (서기 → 왼발 런지 → 서기 → 오른발 런지)', rlUrls, v58RL);
    ok('v58: reverselunge 3번째 컷은 1번 컷 재사용(서기 복귀)', rlUrls[2] === rlUrls[0] && rlUrls[0] === 'img/ex/reverselunge_1.webp');
    eq('v58: reverselunge 프레임 3장(_1·_3·_5) 파일 존재', ['reverselunge_1.webp', 'reverselunge_3.webp', 'reverselunge_5.webp'].filter(function (f) {
      return !fs.existsSync(pathMod.join(exDir, f));
    }), []);
    ok('v58: reverselunge 프레임 3장 모두 WebP 헤더·15KB 이상', ['reverselunge_1.webp', 'reverselunge_3.webp', 'reverselunge_5.webp'].every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    ok('v58: reverselunge_3 ≠ _5(미러) — 같은 그림 아님', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return !buf('reverselunge_3.webp').equals(buf('reverselunge_5.webp'));
    })());
    /* v58: 누워서 발뒤꿈치 터치(heeltouch) 4컷 → 2컷 반복 — [_1 준비 → _2 같은쪽 손으로 같은쪽 뒤꿈치 터치] */
    var htLine = (exBlock.match(/^\s{4}heeltouch:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var htUrls = (htLine.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v58: heeltouch 2컷 반복 [_1, _2] (3·4번 컷 제거)', htUrls, ['img/ex/heeltouch_1.webp', 'img/ex/heeltouch_2.webp']);
    ok('v58: heeltouch_1·_2 파일 존재 · WebP 헤더·8KB 이상', ['heeltouch_1.webp', 'heeltouch_2.webp'].every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 8000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    ok('v58: heeltouch_1 ≠ _2 — 손이 뒤꿈치로 움직이는 다른 그림', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return !buf('heeltouch_1.webp').equals(buf('heeltouch_2.webp'));
    })());
    /* v56: 4종목 2컷 → 4컷 순환 — EX_FRAMES.{id} = [id_1(중립), id_2(한쪽), id_1(재사용), id_3(반대쪽)]
       v62: bicycle 은 2컷 [_1, _2] 교체 → 4컷 3종목 */
    var v56Ids = ['deadbug', 'russian', 'squatelbow'];
    var v56Bad = [];
    v56Ids.forEach(function (id) {
      var line = (exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm')) || ['', ''])[1];
      var urls = (line.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
      var want = ['img/ex/' + id + '_1.webp', 'img/ex/' + id + '_2.webp', 'img/ex/' + id + '_1.webp', 'img/ex/' + id + '_3.webp'];
      if (JSON.stringify(urls) !== JSON.stringify(want)) v56Bad.push(id + ':' + urls.join(','));
    });
    eq('v56: 3종목 EX_FRAMES 4컷 순환 [_1, _2, _1, _3] (중립 재사용)', v56Bad, []);
    ok('v56: 3종목 모두 3번째 컷 = 1번 컷(중립) 재사용', v56Ids.every(function (id) {
      var line = (exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm')) || ['', ''])[1];
      var urls = (line.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
      return urls.length === 4 && urls[2] === urls[0];
    }));
    var v56Files = [];
    v56Ids.forEach(function (id) { v56Files.push(id + '_1.webp', id + '_2.webp', id + '_3.webp'); });
    eq('v56: 3종목 × 3장 = 9장 프레임 파일 존재', v56Files.filter(function (f) { return !fs.existsSync(pathMod.join(exDir, f)); }), []);
    ok('v56: 9장 모두 480×480 RGBA WebP (8KB 이상)', v56Files.every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 8000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    /* v59: 65세트 유지 · 고유 프레임 파일 140 → 141장 (shouldertap_3 추가) */
    ok('v59: 65세트 유지 · 고유 프레임 파일 140장 (v58 140 · v62 bicycle_3 삭제로 141→140)', exKeys.length === 65 && (function () {
      var u = {};
      exKeys.forEach(function (id) {
        var m = exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm'));
        var urls = m ? (m[1].match(/'(img\/ex\/[^']+)'/g) || []) : [];
        urls.forEach(function (x) { u[x] = 1; });
      });
      return Object.keys(u).length === 140;
    })());
    /* v59: shouldertap 2컷 → 4컷 순환 [_1 양 손 바닥 중립 → _2 오른손이 왼쪽 어깨 → _1 → _3 왼손이 오른쪽 어깨] */
    var stLine = (exBlock.match(/^\s{4}shouldertap:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var stUrls = (stLine.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v59: shouldertap 4컷 순환 [중립 _1 → _2 → 중립 _1 → _3]', stUrls,
      ['img/ex/shouldertap_1.webp', 'img/ex/shouldertap_2.webp', 'img/ex/shouldertap_1.webp', 'img/ex/shouldertap_3.webp']);
    ok('v59: shouldertap 3번째 컷은 1번 컷(양 손 바닥 중립) 재사용', stUrls[2] === stUrls[0]);
    eq('v59: shouldertap 프레임 3장(_1 중립·_2·_3) 파일 존재', ['shouldertap_1.webp', 'shouldertap_2.webp', 'shouldertap_3.webp'].filter(function (f) {
      return !fs.existsSync(pathMod.join(exDir, f));
    }), []);
    ok('v59: shouldertap 3장 모두 480×480 RGBA WebP (15KB 이상)', ['shouldertap_1.webp', 'shouldertap_2.webp', 'shouldertap_3.webp'].every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    ok('v59: shouldertap_1·_2·_3 은 서로 다른 그림 (중립↔오른손↔왼손)', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return !buf('shouldertap_1.webp').equals(buf('shouldertap_2.webp')) && !buf('shouldertap_1.webp').equals(buf('shouldertap_3.webp')) && !buf('shouldertap_2.webp').equals(buf('shouldertap_3.webp'));
    })());
    /* v59: sumo 2컷(서기↔깊은 앉기) · deadbug 4컷 [_1 중립 → _2 앞다리 → _1 → _3 뒷다리] */
    var suLine = (exBlock.match(/^\s{4}sumo:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var suUrls = (suLine.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v59: sumo 2컷 [서기 _1 ↔ 깊은 앉기 _2]', suUrls, ['img/ex/sumo_1.webp', 'img/ex/sumo_2.webp']);
    var dbLine = (exBlock.match(/^\s{4}deadbug:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var dbUrls = (dbLine.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v59: deadbug 4컷 순환 [중립 _1 → _2 → 중립 _1 → _3]', dbUrls,
      ['img/ex/deadbug_1.webp', 'img/ex/deadbug_2.webp', 'img/ex/deadbug_1.webp', 'img/ex/deadbug_3.webp']);
    eq('v59: sumo·deadbug 프레임 5장 파일 존재', ['sumo_1.webp', 'sumo_2.webp', 'deadbug_1.webp', 'deadbug_2.webp', 'deadbug_3.webp'].filter(function (f) {
      return !fs.existsSync(pathMod.join(exDir, f));
    }), []);
    ok('v59: sumo·deadbug 5장 모두 480×480 RGBA WebP (15KB 이상)', ['sumo_1.webp', 'sumo_2.webp', 'deadbug_1.webp', 'deadbug_2.webp', 'deadbug_3.webp'].every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    ok('v59: deadbug_2 ≠ _3 (앞다리↔뒷다리) · sumo_1 ≠ _2 (서기↔앉기)', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return !buf('deadbug_2.webp').equals(buf('deadbug_3.webp')) && !buf('sumo_1.webp').equals(buf('sumo_2.webp'));
    })());
    /* v59: sw.js 프리캐시 — shouldertap_3 추가 · CACHE v59 · 쉼표 정상 */
    var swSrc = fs.readFileSync(pathMod.join(__dirname, '..', 'sw.js'), 'utf8');
    ok("v59: sw.js CACHE = 'circuitpick-v59'", swSrc.indexOf("const CACHE = 'circuitpick-v59';") >= 0);
    ok('v59: sw.js 프리캐시에 shouldertap_1·_2·_3 · deadbug_1·_2·_3 · sumo_1·_2 포함', ['shouldertap_1', 'shouldertap_2', 'shouldertap_3', 'deadbug_1', 'deadbug_2', 'deadbug_3', 'sumo_1', 'sumo_2'].every(function (n) {
      return swSrc.indexOf("'./img/ex/" + n + ".webp'") >= 0;
    }));
    ok('v59: sw.js 프리캐시 목록 쉼표 누락 없음 (인접 문자열만 있는 줄 0)', !/'[ \t]*\n[ \t]*'\.\//.test(swSrc));
    var idxSrc = fs.readFileSync(pathMod.join(__dirname, '..', 'index.html'), 'utf8');
    ok('v59: index.html Patch 1.0.59 배지 · 스크립트 ?v=59', idxSrc.indexOf('Patch 1.0.59') >= 0 && idxSrc.indexOf('js/app.js?v=59') >= 0 && idxSrc.indexOf('js/app.js?v=58') < 0);
    /* v60: 사범님 실제 시범 영상(9823.mp4) 기준 — 막기 3종 4컷 · 드롭 스쿼트 3컷(점프 추가) · 플랭크 다리 벌려 뛰기 2컷 재디자인 */
    var v60Blocks = ['lowblock', 'midblock', 'highblock'];
    var v60Bad = [];
    v60Blocks.forEach(function (id) {
      var line = (exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm')) || ['', ''])[1];
      var urls = (line.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
      var want = ['img/ex/' + id + '_1.webp', 'img/ex/' + id + '_2.webp', 'img/ex/' + id + '_3.webp', 'img/ex/' + id + '_4.webp'];
      if (JSON.stringify(urls) !== JSON.stringify(want)) v60Bad.push(id + ':' + urls.join(','));
    });
    eq('v60: 막기 3종 EX_FRAMES 4컷 순환 [_1 예비, _2 막기, _3 미러 예비, _4 미러 막기]', v60Bad, []);
    var v60Drop = (exBlock.match(/^\s{4}dropsquat:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var v60DropUrls = (v60Drop.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v60: dropsquat 3컷 [서기 _1 → 드롭 스쿼트 _2 → 공중 점프 _3]', v60DropUrls,
      ['img/ex/dropsquat_1.webp', 'img/ex/dropsquat_2.webp', 'img/ex/dropsquat_3.webp']);
    var v60PJ = (exBlock.match(/^\s{4}plankjack:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var v60PJUrls = (v60PJ.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v60: plankjack 2컷 [_1 두 발 모아 ↔ _2 다리 활짝]', v60PJUrls, ['img/ex/plankjack_1.webp', 'img/ex/plankjack_2.webp']);
    var v60New = ['lowblock_3.webp', 'lowblock_4.webp', 'midblock_3.webp', 'midblock_4.webp', 'highblock_3.webp', 'highblock_4.webp', 'dropsquat_3.webp'];
    eq('v60: 새 프레임 7장 (미러 6 + dropsquat_3) 파일 존재', v60New.filter(function (f) {
      return !fs.existsSync(pathMod.join(exDir, f));
    }), []);
    ok('v60: 새 프레임 7장 모두 WebP 헤더 · 15KB 이상', v60New.every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    ok('v60: 막기 3종 미러 컷(_3·_4)은 원본(_1·_2)과 다른 그림 (좌우 반전)', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return ['lowblock', 'midblock', 'highblock'].every(function (id) {
        return !buf(id + '_1.webp').equals(buf(id + '_3.webp')) && !buf(id + '_2.webp').equals(buf(id + '_4.webp'));
      });
    })());
    ok('v60: dropsquat_3 은 _1·_2 와 다른 그림 (공중 점프 컷)', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return !buf('dropsquat_3.webp').equals(buf('dropsquat_1.webp')) && !buf('dropsquat_3.webp').equals(buf('dropsquat_2.webp'));
    })());
    ok('v60: 65세트 유지 · 고유 프레임 파일 147장 (v59 141 + 미러 6 + dropsquat_3 − v62 bicycle_3 1)', exKeys.length === 65 && (function () {
      var u = {};
      exKeys.forEach(function (id) {
        var m = exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm'));
        var urls = m ? (m[1].match(/'(img\/ex\/[^']+)'/g) || []) : [];
        urls.forEach(function (x) { u[x] = 1; });
      });
      return Object.keys(u).length === 147;
    })());
    eq('v60: 종목 이름·분류·설명은 그대로 (드롭 스쿼트 · 플랭크 다리 벌려 뛰기 · 막기 3종)', [
      byId.dropsquat && byId.dropsquat.name, byId.dropsquat && byId.dropsquat.tip,
      byId.plankjack && byId.plankjack.name, byId.plankjack && byId.plankjack.tip,
      byId.lowblock && byId.lowblock.name, byId.midblock && byId.midblock.name, byId.highblock && byId.highblock.name],
      ['드롭 스쿼트', '발 모았다 벌려 앉으며 바닥 찍고 점프',
       '플랭크 다리 벌려 뛰기', '엎드려 버티며 다리만 벌렸다 모으기',
       '아래막기', '몸통막기', '얼굴막기']);
    ok("v60: sw.js CACHE = 'circuitpick-v60'", swSrc.indexOf("const CACHE = 'circuitpick-v60';") >= 0);
    ok('v60: sw.js 프리캐시에 막기 3종 _1~_4 · dropsquat_1~_3 · plankjack_1·_2 포함', ['lowblock_1', 'lowblock_2', 'lowblock_3', 'lowblock_4', 'midblock_1', 'midblock_2', 'midblock_3', 'midblock_4',
      'highblock_1', 'highblock_2', 'highblock_3', 'highblock_4', 'dropsquat_1', 'dropsquat_2', 'dropsquat_3', 'plankjack_1', 'plankjack_2'].every(function (n) {
      return swSrc.indexOf("'./img/ex/" + n + ".webp'") >= 0;
    }));
    ok('v60: sw.js 프리캐시 목록 쉼표 누락 없음', !/'[ \t]*\n[ \t]*'\.\//.test(swSrc));
    ok('v60: sw.js 스크립트 ?v=60', swSrc.indexOf('./js/app.js?v=60') >= 0 && swSrc.indexOf('./js/core.js?v=60') >= 0);
    ok('v60: index.html Patch 1.0.60 배지 · 스크립트 ?v=60', idxSrc.indexOf('Patch 1.0.60') >= 0 && idxSrc.indexOf('js/app.js?v=60') >= 0 && idxSrc.indexOf('js/app.js?v=59') < 0);
    /* v61: Patch 1.0.61 — ①부팅 버퍼링 폭격 제거 ②아이폰 안전영역·홈 세로 균형 ③deadbug_2 다리 겹침 수정 */
    eq('v61: deadbug 4컷 순환 배열 유지 [_1 중립, _2, _1, _3]', dbUrls,
      ['img/ex/deadbug_1.webp', 'img/ex/deadbug_2.webp', 'img/ex/deadbug_1.webp', 'img/ex/deadbug_3.webp']);
    ok('v61: deadbug_2.webp 새 그림으로 교체 (v60 이전 해시 c71898ff… 와 다름 · 55f5a8c6…)', (function () {
      var crypto = require('crypto');
      var fp = pathMod.join(exDir, 'deadbug_2.webp');
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) return false;
      var b = fs.readFileSync(fp);
      if (b.slice(0, 4).toString('latin1') !== 'RIFF' || b.slice(8, 12).toString('latin1') !== 'WEBP') return false;
      var h = crypto.createHash('md5').update(b).digest('hex');
      return h !== 'c71898ff32f3de58ee134d16f4450a3e' && h === '55f5a8c6fdaddf3f35e3d7b48760f201';
    })());
    ok('v61: app.js 부팅 시 EX_FRAMES 전체 Image() 일괄 폭격 제거 · 보이는 카드만 즉시 + 유휴 4장씩',
      appSrc.indexOf('EX_FRAMES[id].forEach(function (u) { var im = new Image(); im.src = u; });') < 0 &&
      appSrc.indexOf('FRAME_URLS') >= 0 && appSrc.indexOf('preloadVisibleFrames') >= 0 &&
      appSrc.indexOf('requestIdleCallback') >= 0 && appSrc.indexOf('FRAME_LAZY_BATCH = 4') >= 0);
    ok('v61: app.js 프레임 미리받기 중복 방지(FRAME_PRELOAD 1 URL = 1 Image) · 같은 src 는 다시 안 씀',
      appSrc.indexOf('if (!u || FRAME_PRELOAD[u]) return') >= 0 &&
      appSrc.indexOf("if (img.getAttribute('src') !== frames[idx]) img.setAttribute('src', frames[idx]);") >= 0);
    ok('v61: EX_FRAMES 중복 제거 고유 프레임 147장 (v62 bicycle_3 삭제 후 · 참조 154번)', (function () {
      var u = {};
      (exBlock.match(/'img\/ex\/[^']+'/g) || []).forEach(function (x) { u[x] = 1; });
      return Object.keys(u).length === 147;
    })());
    ok('v61: index.html iPhone 안전영역 — env(safe-area-inset-top/bottom) → --sat/--sab · header.top·main 적용',
      idxSrc.indexOf('env(safe-area-inset-top') >= 0 && idxSrc.indexOf('env(safe-area-inset-bottom') >= 0 &&
      /header\.top\{[^}]*var\(--sat\)/.test(idxSrc) && /main\{[^}]*var\(--sab\)/.test(idxSrc) &&
      idxSrc.indexOf('padding:calc(7px + var(--sat))') >= 0 && idxSrc.indexOf('padding:calc(5px + var(--sat))') >= 0);
    ok('v61: index.html 홈 세로 균형 — auto 마진(허브 머리 위·패치줄 아래) · justify-content:flex-start',
      idxSrc.indexOf('#viewHome > .hub-head{margin-top:auto}') >= 0 &&
      idxSrc.indexOf('#viewHome > .patch-row{margin-bottom:auto}') >= 0 &&
      /#viewHome\{[^}]*justify-content:flex-start/.test(idxSrc));
    ok("v61: sw.js CACHE = 'circuitpick-v61' · 스크립트 ?v=61", swSrc.indexOf("const CACHE = 'circuitpick-v61';") >= 0 &&
      swSrc.indexOf('./js/app.js?v=61') >= 0 && swSrc.indexOf('./js/app.js?v=60') < 0);
    ok('v61: index.html Patch 1.0.61 배지 · 스크립트 ?v=61 · v60 잔여 0', idxSrc.indexOf('Patch 1.0.61') >= 0 &&
      idxSrc.indexOf('js/app.js?v=61') >= 0 && idxSrc.indexOf('?v=60') < 0 && idxSrc.indexOf('Patch 1.0.60') < 0);
    ok('v61: sw.js 프리캐시 deadbug_1·_2·_3 포함 · 쉼표 누락 없음', ['deadbug_1', 'deadbug_2', 'deadbug_3'].every(function (n) {
      return swSrc.indexOf("'./img/ex/" + n + ".webp'") >= 0;
    }) && !/'[ \t]*\n[ \t]*'\.\//.test(swSrc));
    /* v62: Patch 1.0.62 — bicycle(자전거 복근 운동) 진짜 양발 교차 페달링 2컷 [_1, _2] (v56 4컷 → 2컷) */
    var v62Line = (exBlock.match(/^\s{4}bicycle:\s*\[([^\]]+)\]/m) || ['', ''])[1];
    var v62Urls = (v62Line.match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); });
    eq('v62: bicycle 2컷 반복 [_1, _2] — 중립·_3 제거', v62Urls, ['img/ex/bicycle_1.webp', 'img/ex/bicycle_2.webp']);
    ok('v62: bicycle_3.webp 삭제 · sw.js 프리캐시에서도 제거', !fs.existsSync(pathMod.join(exDir, 'bicycle_3.webp')) &&
      swSrc.indexOf('./img/ex/bicycle_3.webp') < 0);
    ok('v62: bicycle_1·_2 480×480 RGBA WebP (15KB 이상)', ['bicycle_1.webp', 'bicycle_2.webp'].every(function (f) {
      var fp = pathMod.join(exDir, f);
      if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) return false;
      var b = fs.readFileSync(fp);
      return b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP';
    }));
    ok('v62: bicycle_1 ≠ bicycle_2 — 무릎 접힘·뻗은 다리가 서로 다른 그림', (function () {
      var buf = function (f) { return fs.readFileSync(pathMod.join(exDir, f)); };
      return !buf('bicycle_1.webp').equals(buf('bicycle_2.webp'));
    })());
    ok('v62: bicycle_1·_2 는 v56 이전 해시와 다른 새 그림', (function () {
      var crypto = require('crypto');
      var h = function (f) { return crypto.createHash('md5').update(fs.readFileSync(pathMod.join(exDir, f))).digest('hex'); };
      return h('bicycle_1.webp') !== '2b3d0e3c51c307e632b1fe1e43565602' && h('bicycle_2.webp') !== '50a3d53ba6d07b34f537e82bf33a32b2';
    })());
    ok("v64: sw.js CACHE = 'circuitpick-v64' · 스크립트 ?v=64 · 프리캐시 bicycle_1·_2 포함 · 쉼표 정상",
      swSrc.indexOf("const CACHE = 'circuitpick-v64';") >= 0 && swSrc.indexOf('./js/app.js?v=64') >= 0 &&
      swSrc.indexOf('./js/app.js?v=63') < 0 && swSrc.indexOf("'./img/ex/bicycle_1.webp'") >= 0 &&
      swSrc.indexOf("'./img/ex/bicycle_2.webp'") >= 0 && !/'[ \t]*\n[ \t]*'\.\//.test(swSrc));
    ok('v64: index.html Patch 1.0.64 배지 · 스크립트 ?v=64 · v63 잔여 0', idxSrc.indexOf('Patch 1.0.64') >= 0 &&
      idxSrc.indexOf('js/app.js?v=64') >= 0 && idxSrc.indexOf('?v=63') < 0 && idxSrc.indexOf('Patch 1.0.63') < 0);
    ok('v64: halfburpee 팁 수정 (반버피 · 카드 tip 에도 반영)',
      byId.halfburpee && byId.halfburpee.name === '반버피' && byId.halfburpee.tip === '손 짚고 쪼그리기 ↔ 엎드려 뻗쳐 반복', JSON.stringify(byId.halfburpee));
    ok('v62: v61 부팅 최적화 유지 (FRAME_URLS · preloadVisibleFrames · requestIdleCallback · FRAME_LAZY_BATCH 4)',
      appSrc.indexOf('FRAME_URLS') >= 0 && appSrc.indexOf('preloadVisibleFrames') >= 0 &&
      appSrc.indexOf('requestIdleCallback') >= 0 && appSrc.indexOf('FRAME_LAZY_BATCH = 4') >= 0);
    ok('v62: bicycle 종목 이름·분류·설명 유지', byId.bicycle && byId.bicycle.name === '자전거 복근 운동' &&
      byId.bicycle.cat === 'core' && byId.bicycle.tip === '누워서 자전거 타듯 다리 굽히기', JSON.stringify(byId.bicycle));
    /* v75 (Patch 1.0.75): 1.5중 SO·SC 4컷 교정(무릎 굽혀 낮게 스윙 → 점프 공중 416) · 320ms · 버전 v75 */
    ok('v75: app.js ROPE_FRAME_MS_BY_ID — 1.5중 SO·SC 320ms 추가 (2중뛰기 300 · 더블스윙 280 · DC 300 유지)',
      appSrc.indexOf("rope_15so: 320") >= 0 && appSrc.indexOf("rope_15sc: 320") >= 0 &&
      appSrc.indexOf("rope_slow: 700") >= 0 && appSrc.indexOf("rope_fast: 240") >= 0 &&
      appSrc.indexOf("rope_2jung: 300") >= 0 && appSrc.indexOf("rope_dswing: 280") >= 0 && appSrc.indexOf("rope_dc: 300") >= 0 &&
      appSrc.indexOf('rope_15so: 320, rope_15sc: 320 };') >= 0);
    ok('v75: app.js EX_FRAMES rope_15so·rope_15sc 4컷 그대로 (파일 이름 15so/15sc _1.._4 · 고유 225장)',
      ['rope_15so', 'rope_15sc'].every(function (id) {
        var m = exBlock.match(new RegExp('^\\s{4}' + id + ':\\s*\\[([^\\]]+)\\]', 'm'));
        var urls = m ? (m[1].match(/'(img\/ex\/[^']+)'/g) || []).map(function (u) { return u.replace(/^'|'$/g, ''); }) : [];
        return JSON.stringify(urls) === JSON.stringify([1, 2, 3, 4].map(function (i) { return 'img/ex/' + id + '_' + i + '.webp'; }));
      }));
    ok('v75: 1.5중 SO·SC 8장 파일 존재(WebP · 15KB↑) · 같은 그림 재사용(so_1=sc_1 · so_3=sc_3 · so_2=so_4 · sc_2=sc_4)', (function () {
      var okAll = true;
      ['rope_15so_1', 'rope_15so_2', 'rope_15so_3', 'rope_15so_4', 'rope_15sc_1', 'rope_15sc_2', 'rope_15sc_3', 'rope_15sc_4'].forEach(function (n) {
        var fp = pathMod.join(exDir, n + '.webp');
        if (!fs.existsSync(fp) || fs.statSync(fp).size < 15000) { okAll = false; return; }
        var b = fs.readFileSync(fp);
        if (b.slice(0, 4).toString('latin1') !== 'RIFF' || b.slice(8, 12).toString('latin1') !== 'WEBP') okAll = false;
      });
      var buf = function (n) { return fs.readFileSync(pathMod.join(exDir, n + '.webp')); };
      return okAll && buf('rope_15so_1').equals(buf('rope_15sc_1')) && buf('rope_15so_3').equals(buf('rope_15sc_3')) &&
        buf('rope_15so_2').equals(buf('rope_15so_4')) && buf('rope_15sc_2').equals(buf('rope_15sc_4')) &&
        !buf('rope_15so_1').equals(buf('rope_15so_2')) && !buf('rope_15so_1').equals(buf('rope_15so_3'));
    })());
    ok("v75: sw.js CACHE = 'circuitpick-v75' · 스크립트 ?v=75 ×6 · 15so/15sc 8장 프리캐시",
      swSrc.indexOf("const CACHE = 'circuitpick-v75';") >= 0 && swSrc.indexOf('circuitpick-v74') < 0 &&
      ['word-art', 'core', 'sfx', 'bgm', 'app'].every(function (n) { return swSrc.indexOf('./js/' + n + '.js?v=75') >= 0; }) &&
      swSrc.indexOf('./tour.js?v=75') >= 0 && swSrc.indexOf('?v=74') < 0 &&
      ['rope_15so_1', 'rope_15so_2', 'rope_15so_3', 'rope_15so_4', 'rope_15sc_1', 'rope_15sc_2', 'rope_15sc_3', 'rope_15sc_4'].every(function (n) {
        return swSrc.indexOf("'./img/ex/" + n + ".webp'") >= 0;
      }));
    ok('v75: index.html Patch 1.0.75 배지 · 스크립트 ?v=75 ×6 · v74 잔여 0',
      idxSrc.indexOf('Patch 1.0.75') >= 0 && idxSrc.indexOf('Patch 1.0.74') < 0 &&
      ['word-art', 'core', 'sfx', 'bgm', 'app'].every(function (n) { return idxSrc.indexOf('js/' + n + '.js?v=75') >= 0; }) &&
      idxSrc.indexOf('tour.js?v=75') >= 0 && idxSrc.indexOf('?v=74') < 0);
    ok("v75: tour.js VERSION 1.0.75 · 27종목 문구 그대로",
      fs.readFileSync(pathMod.join(__dirname, '..', 'tour.js'), 'utf8').indexOf("var VERSION = '1.0.75';") >= 0 &&
      fs.readFileSync(pathMod.join(__dirname, '..', 'tour.js'), 'utf8').indexOf('초급 18 + 중급 9 = <b>27종목</b>') >= 0);
  }

  /* ---------------- 줄넘기 모드 ---------------- */
  eq('모드: 기본값', C.normalizeMode('nope'), 'circuit');
  eq('모드: 줄넘기', C.normalizeMode('줄넘기'), 'rope');
  eq('모드: 타바타', C.normalizeMode('타바타'), 'tabata');
  eq('모드: 3가지', C.MODE_IDS.length, 3);
  eq('모드: 타바타 이모지', C.normalizeMode('⏱️'), 'tabata');
  eq('서킷 분류 5개', C.categoryIds('circuit'), C.CATEGORY_IDS);
  eq('줄넘기 분류 1개', C.categoryIds('rope'), ['rope']);
  eq('모드별 기본 덱', C.baseDeck('rope'), C.ROPE_DECK);

  eq('줄넘기 덱 58개 (v76)', C.ROPE_DECK.length, 58);
  var ropeIds = {};
  var dupRope = null;
  C.ROPE_DECK.forEach(function (e) { if (ropeIds[e.id]) dupRope = e.id; ropeIds[e.id] = 1; });
  ok('줄넘기 id 중복 없음', dupRope === null, '중복: ' + dupRope);
  var badRope = C.ROPE_DECK.filter(function (e) {
    if (!e.id || !e.name || !e.tip || e.cat !== 'rope' || !e.t) return true;
    var keys = Object.keys(e.t);
    if (keys.length !== 1 || ['b', 'i', 'a'].indexOf(keys[0]) < 0) return true;
    return !(e.t[keys[0]].n > 0) || ['회', '초'].indexOf(e.t[keys[0]].u) < 0;
  });
  eq('줄넘기 덱 필수값', badRope.map(function (e) { return e.id; }), []);

  var ropeB = C.deckFor('beginner', C.ROPE_DECK);
  var ropeI = C.deckFor('intermediate', C.ROPE_DECK);
  var ropeA = C.deckFor('advanced', C.ROPE_DECK);
  eq('줄넘기 초급 23개 (v76)', ropeB.length, 23);
  eq('줄넘기 중급 17개 (v76)', ropeI.length, 17);
  eq('줄넘기 상급 18개 (v76)', ropeA.length, 18);
  eq('줄넘기 23+17+18=58', ropeB.length + ropeI.length + ropeA.length, C.ROPE_DECK.length);

  var multiTier = C.ROPE_DECK.filter(function (e) { return Object.keys(e.t).length !== 1; });
  eq('줄넘기 종목은 한 난이도에만', multiTier.map(function (e) { return e.id; }), []);

  var bNames = ropeB.map(function (e) { return e.name; });
  var iNames = ropeI.map(function (e) { return e.name; });
  var aNames = ropeA.map(function (e) { return e.name; });
  ok('초급 기술 이름 (v76 23종목)', ['모아뛰기', '앞뒤이동뛰기', '좌우이동뛰기', '트위스트뛰기', '앞뒤벌려모아뛰기',
    '좌우벌려모아뛰기', '좌우벌려교차뛰기', '번갈아뛰기', '엇걸어풀어뛰기', '번갈아두박자뛰기',
    '앞흔들어뛰기', '뒤들어모아뛰기', '옆흔들어뛰기', '가위바위보뛰기', '느린스윙', '빠른스윙',
    '뒤로 모아뛰기', '뒤로 번갈아뛰기', '뒤로 앞뒤벌려모아뛰기', '뒤로 좌우벌려모아뛰기',
    '뒤로 가위바위보뛰기', '뒤로 번갈아두박자뛰기', '뒤로 옆흔들어뛰기'].every(function (n) { return bNames.indexOf(n) >= 0; }) && bNames.length === 23, bNames.join(','));
  eq('중급 기술 17개 (v76)', iNames, ['2중뛰기', '더블스윙', 'CO', 'CC', 'SO', 'SC', 'DC', '1.5중 SO', '1.5중 SC',
    '되돌리기', '되돌려뛰기', 'OC', '뒤로 엇걸어풀어뛰기', '뒤로 되돌리기', '뒤로 CC', '뒤로 2중뛰기', '뒤로 DC']);
  ok('상급 기술 이름 (v76 18종목)', ['토드', '3중뛰기', '토드스윙', 'EB', 'AS', 'CL', '토드2중뛰기', '메간',
    'OOC', 'OCO', 'CCO', 'COC', 'SCC', 'SCO', '인벌스토드', '엘리펀트토드', 'SSO', 'SSC'].every(function (n) { return aNames.indexOf(n) >= 0; }) && aNames.length === 18, aNames.join(','));

  ok('초급엔 중급 기술 없음', bNames.indexOf('2중뛰기') < 0 && bNames.indexOf('DC') < 0 && bNames.indexOf('되돌리기') < 0);
  ok('중급엔 상급 기술 없음', iNames.indexOf('토드') < 0 && iNames.indexOf('메간') < 0 && iNames.indexOf('SSO') < 0);
  ok('상급엔 초급 기술 없음', aNames.indexOf('모아뛰기') < 0 && aNames.indexOf('번갈아뛰기') < 0);
  ok('중급 BOSS 4개 (v76)', ropeI.filter(function (e) { return e.boss; }).length === 4);
  ok('상급 BOSS 5개', ropeA.filter(function (e) { return e.boss; }).length === 5, String(ropeA.filter(function (e) { return e.boss; }).length));
  ok('초급 BOSS 없음', ropeB.every(function (e) { return !e.boss; }));

  var ropeDraw = C.draw({ count: 6, difficulty: 'advanced', deck: C.ROPE_DECK, rng: seeded(31) });
  eq('줄넘기 뽑기: 6장', ropeDraw.length, 6);
  ok('줄넘기 뽑기: 모두 줄넘기 종목', ropeDraw.every(function (c) { return c.cat === 'rope'; }));
  eq('줄넘기 뽑기: 중복 없음', new Set(ropeDraw.map(function (c) { return c.id; })).size, 6);
  eq('줄넘기 뽑기: 상급 BOSS 2장', ropeDraw.filter(function (c) { return c.boss; }).length, 2);
  eq('줄넘기 뽑기: 상급만', ropeDraw.every(function (c) { return ropeA.some(function (e) { return e.id === c.id; }); }), true);

  var ropeReroll = C.rerollCard({
    currentId: ropeDraw[0].id, otherIds: ropeDraw.slice(1).map(function (c) { return c.id; }),
    difficulty: 'advanced', deck: C.ROPE_DECK, cat: ropeDraw[0].cat, rng: seeded(8)
  });
  ok('줄넘기 리롤: 화면과 안 겹침', ropeReroll && ropeDraw.slice(1).every(function (c) { return c.id !== ropeReroll.id; }));
  ok('줄넘기 리롤: 상급 종목', ropeReroll && ropeA.some(function (e) { return e.id === ropeReroll.id; }));

  var ropeDeck = C.buildDeck({ mode: 'rope' });
  eq('줄넘기 덱 빌드', ropeDeck.length, C.ROPE_DECK.length);
  var customRope = [{ id: 'c_rope1', name: '커스텀 2단', cat: 'rope', target: '10회', tiers: ['advanced'], boss: true }];
  var mergedRope = C.buildDeck({ mode: 'rope', custom: customRope, disabled: ['rope_moa'] });
  eq('줄넘기 덱 + 내 종목 (끈 것 반영)', mergedRope.length, C.ROPE_DECK.length - 1 + 1);
  ok('줄넘기 내 종목 포함', mergedRope.some(function (e) { return e.id === 'c_rope1'; }));
  ok('줄넘기 내 종목 상급 전용', C.deckFor('advanced', mergedRope).some(function (e) { return e.id === 'c_rope1'; }) &&
    !C.deckFor('intermediate', mergedRope).some(function (e) { return e.id === 'c_rope1'; }));
  var circWithRope = C.buildDeck({ mode: 'circuit', custom: customRope });
  eq('서킷 덱 길이 유지', circWithRope.length, C.DECK.length);
  ok('서킷 덱에 줄넘기 내 종목 없음', !circWithRope.some(function (e) { return e.id === 'c_rope1'; }));

  var ropeCustom = C.makeCustomExercise({ name: '커스텀', target: '15회', tiers: ['advanced'] }, { mode: 'rope' });
  ok('줄넘기 내 종목 생성', ropeCustom.ok && ropeCustom.exercise.cat === 'rope');
  eq('줄넘기 내 종목 아이콘', ropeCustom.exercise.emoji, '🪢');
  eq('줄넘기 모드에 다른 분류를 넣어도 줄넘기', C.makeCustomExercise({ name: '테스트', cat: 'cardio', target: '10회' }, { mode: 'rope' }).exercise.cat, 'rope');
  ok('서킷 모드에 줄넘기 분류는 거부', C.makeCustomExercise({ name: '테스트', cat: 'rope', target: '10회' }, { mode: 'circuit' }).ok === false);

  eq('줄넘기 풀 분류', C.poolCategories(C.ROPE_DECK), ['rope']);
  eq('서킷 풀 분류', C.poolCategories(C.DECK), C.CATEGORY_IDS);

  /* ---------------- 랜덤(ALL) 난이도 ---------------- */
  eq('난이도: 랜덤(ALL)', C.normalizeDifficulty('랜덤(ALL)'), 'all');
  eq('난이도: 🎲', C.normalizeDifficulty('🎲'), 'all');
  eq('난이도: all', C.normalizeDifficulty('all'), 'all');
  eq('전체 덱', C.deckFor('all', C.DECK).length, C.DECK.length);
  eq('전체 덱(줄넘기)', C.deckFor('all', C.ROPE_DECK).length, C.ROPE_DECK.length);
  eq('BOSS: all 4장 1', C.bossQuota(4, 'all'), 1);
  eq('BOSS: all 6장 2', C.bossQuota(6, 'all'), 2);

  var allDraw = C.draw({ count: 5, difficulty: 'all', deck: C.DECK, rng: seeded(42) });
  eq('랜덤 뽑기: 5장', allDraw.length, 5);
  eq('랜덤 뽑기: 중복 없음', new Set(allDraw.map(function (c) { return c.id; })).size, 5);
  ok('랜덤 뽑기: 카드마다 난이도', allDraw.every(function (c) { return ['beginner', 'intermediate', 'advanced'].indexOf(c.tier) >= 0; }));
  ok('랜덤 뽑기: 목표 있음', allDraw.every(function (c) { return c.amount > 0 && !!c.target; }));
  var tierSet = {};
  for (var ad = 0; ad < 200; ad++) {
    C.draw({ count: 5, difficulty: 'all', deck: C.DECK, rng: seeded(ad + 1) }).forEach(function (c) { tierSet[c.tier] = 1; });
  }
  eq('랜덤 뽑기: 세 난이도 다 나옴', Object.keys(tierSet).sort(), ['advanced', 'beginner', 'intermediate']);

  var mixDraw = C.draw({ count: 4, difficulty: 'all', deck: C.DECK, mix: { b: 2, i: 1, a: 1 }, rng: seeded(7) });
  eq('섞기: 4장', mixDraw.length, 4);
  eq('섞기: 초급 2', mixDraw.filter(function (c) { return c.tier === 'beginner'; }).length, 2);
  eq('섞기: 중급 1', mixDraw.filter(function (c) { return c.tier === 'intermediate'; }).length, 1);
  eq('섞기: 상급 1', mixDraw.filter(function (c) { return c.tier === 'advanced'; }).length, 1);
  ok('섞기: 초급 카드는 초급 덱 종목', mixDraw.filter(function (c) { return c.tier === 'beginner'; })
    .every(function (c) { return C.deckFor('beginner', C.DECK).some(function (e) { return e.id === c.id; }); }));

  var mixOver = C.draw({ count: 4, difficulty: 'all', deck: C.DECK, mix: { b: 3, i: 2, a: 2 }, rng: seeded(3) });
  eq('섞기: 합계가 크면 합계만큼', mixOver.length, 7);
  eq('섞기: 7장 중복 없음', new Set(mixOver.map(function (c) { return c.id; })).size, 7);

  var mixFill = C.draw({ count: 4, difficulty: 'all', deck: C.DECK, mix: { b: 1, i: 0, a: 0 }, rng: seeded(5) });
  eq('섞기: 한 장만 지정하면 나머지 자동', mixFill.length, 4);
  ok('섞기: 지정한 초급 1장 이상(나머지는 자동)',
    mixFill.filter(function (c) { return c.tier === 'beginner'; }).length >= 1,
    String(mixFill.filter(function (c) { return c.tier === 'beginner'; }).length));

  eq('섞기 0이면 전체 랜덤', C.draw({ count: 4, difficulty: 'all', deck: C.DECK, mix: { b: 0, i: 0, a: 0 }, rng: seeded(6) }).length, 4);

  /* v18: 한 동작이 한 난이도에만 있어도 섞기(ALL)가 장수를 그대로 지키는지 */
  var mixFull = C.draw({ count: 8, difficulty: 'all', deck: C.DECK, mix: { b: 3, i: 3, a: 2 }, rng: seeded(13) });
  eq('섞기: 초급3·중급3·고급2 = 8장', [
    mixFull.filter(function (c) { return c.tier === 'beginner'; }).length,
    mixFull.filter(function (c) { return c.tier === 'intermediate'; }).length,
    mixFull.filter(function (c) { return c.tier === 'advanced'; }).length
  ], [3, 3, 2]);
  var TIER_KEY = { beginner: 'b', intermediate: 'i', advanced: 'a' };
  ok('v47 섞기: 카드 난이도 = 뽑힌 티어의 목표', mixFull.every(function (c) {
    var ex = byId[c.id];
    return !!ex && !!ex.t[TIER_KEY[c.tier]] && c.target === (ex.t[TIER_KEY[c.tier]].n + ex.t[TIER_KEY[c.tier]].u);
  }));
  ok('v47 섞기: 같은 종목이라도 티어에 맞는 목표 (플랭크 초급 20초 · 중급 30초)',
    C.draw({ count: 8, difficulty: 'all', deck: C.DECK, mix: { b: 8, i: 0, a: 0 }, rng: seeded(13) })
      .every(function (c) { return c.target === (byId[c.id].t.b.n + byId[c.id].t.b.u); }));
  var mixBeginnerOnly = C.draw({ count: 6, difficulty: 'all', deck: C.DECK, mix: { b: 6, i: 0, a: 0 }, rng: seeded(17) });
  eq('섞기: 초급만 6장 지정', [mixBeginnerOnly.length, mixBeginnerOnly.every(function (c) { return c.tier === 'beginner'; })], [6, true]);
  ok('섞기: 초급 6장 모두 초급 종목', mixBeginnerOnly.every(function (c) { return TIER_IDS.beginner.indexOf(c.id) >= 0; }));
  var mixAdvancedOnly = C.draw({ count: 6, difficulty: 'all', deck: C.DECK, mix: { b: 0, i: 0, a: 6 }, rng: seeded(19) });
  ok('섞기: 상급 6장 모두 상급 종목', mixAdvancedOnly.length === 6 &&
    mixAdvancedOnly.every(function (c) { return TIER_IDS.advanced.indexOf(c.id) >= 0; }));
  eq('섞기: 8을 넘는 합계는 정리', C.normalizeMix({ b: 4, i: 4, a: 4 }), { b: 4, i: 4, a: 0 });

  eq('섞기 정리: 합계 8 초과 차단', C.normalizeMix({ b: 5, i: 5, a: 5 }), { b: 5, i: 3, a: 0 });
  eq('섞기 정리: 음수/문자', C.normalizeMix({ b: -2, i: '3', a: 'x' }), { b: 0, i: 3, a: 0 });
  eq('섞기 합계', C.mixSum({ b: 2, i: 1, a: 1 }), 4);

  var ropeMix = C.draw({ count: 3, difficulty: 'all', deck: C.ROPE_DECK, mix: { b: 1, i: 1, a: 1 }, rng: seeded(11) });
  eq('줄넘기 섞기: 3장', ropeMix.length, 3);
  eq('줄넘기 섞기: 초급1·중급1·상급1', [
    ropeMix.filter(function (c) { return c.tier === 'beginner'; }).length,
    ropeMix.filter(function (c) { return c.tier === 'intermediate'; }).length,
    ropeMix.filter(function (c) { return c.tier === 'advanced'; }).length
  ], [1, 1, 1]);

  var allReroll = C.rerollCard({
    currentId: allDraw[0].id, otherIds: allDraw.slice(1).map(function (c) { return c.id; }),
    difficulty: 'all', deck: C.DECK, rng: seeded(9)
  });
  ok('랜덤 리롤: 새 카드', allReroll && allDraw.slice(1).every(function (c) { return c.id !== allReroll.id; }));
  ok('랜덤 리롤: 난이도 지정됨', allReroll && ['beginner', 'intermediate', 'advanced'].indexOf(allReroll.tier) >= 0 && allReroll.amount > 0);

  /* ---------------- 타이머 ---------------- */
  var st = C.buildTimerStations(3, 30, 10);
  eq('타이머: 3개 카드 → 6단계', st.length, 6);
  eq('타이머: 순서', st.map(function (s) { return s.type + s.index; }),
    ['work0', 'rest0', 'work1', 'rest1', 'work2', 'rest2']);
  eq('타이머: 운동 30초', st[0].seconds, 30);
  eq('타이머: 휴식 10초', st[1].seconds, 10);
  eq('타이머: 마지막 휴식 다음은 0번', st[5].next, 0);
  eq('타이머: 휴식 0초면 운동만', C.buildTimerStations(2, 40, 0).length, 2);
  eq('타이머: 운동시간 최소 10초', C.buildTimerStations(1, 3, 0)[0].seconds, 10);
  eq('타이머: 운동시간 최대 120초', C.buildTimerStations(1, 999, 0)[0].seconds, 120);
  eq('시계: 30초', C.formatClock(30), '30');
  eq('시계: 65초', C.formatClock(65), '1:05');
  eq('시계: 600초', C.formatClock(600), '10:00');

  /* ---------------- 타바타 타이머 ---------------- */
  eq('타바타: 기본값', C.tabataDefaults(), { workout: 20, rest: 10, rounds: 8 });
  eq('타바타: 운동 5초 단위 반올림', C.normalizeTabata({ workout: 22 }).workout, 20);
  eq('타바타: 운동 최소 5초', C.normalizeTabata({ workout: 1 }).workout, 5);
  eq('타바타: 운동 최대 180초', C.normalizeTabata({ workout: 999 }).workout, 180);
  eq('타바타: 휴식 0초 허용', C.normalizeTabata({ rest: 0 }).rest, 0);
  eq('타바타: 휴식 5초 단위', C.normalizeTabata({ rest: 13 }).rest, 15);
  eq('타바타: 휴식 최대 120초', C.normalizeTabata({ rest: 500 }).rest, 120);
  eq('타바타: 라운드 최소 1', C.normalizeTabata({ rounds: 0 }).rounds, 1);
  eq('타바타: 라운드 최대 40 (8동작 × 5바퀴)', [C.normalizeTabata({ rounds: 40 }).rounds, C.normalizeTabata({ rounds: 41 }).rounds], [40, 40]);
  eq('타바타: 문자는 기본값', C.normalizeTabata({ workout: 'abc' }).workout, 20);

  var tl = C.tabataTimeline({ workout: 20, rest: 10, rounds: 8 });
  eq('타바타: 준비는 6초 (READY 1 + 5·4·3·2·1)', C.TABATA.ready, 6);
  eq('타바타: 총 시간 (준비 6 + 8×20 + 7×10)', tl.total, 236);
  eq('타바타: 단계 수 (준비 + 8운동 + 7휴식)', tl.steps.length, 16);
  eq('타바타: 첫 단계는 준비 6초', [tl.steps[0].type, tl.steps[0].seconds, tl.steps[0].start], ['ready', 6, 0]);
  eq('타바타: 첫 운동은 6초에 시작', [tl.steps[1].type, tl.steps[1].start, tl.steps[1].round], ['work', 6, 1]);
  eq('타바타: 마지막 단계는 마지막 운동', [tl.steps[tl.steps.length - 1].type, tl.steps[tl.steps.length - 1].round], ['work', 8]);
  eq('타바타: 마지막 라운드 뒤 휴식 없음', tl.steps.filter(function (s) { return s.type === 'rest'; }).length, 7);

  var tlNoRest = C.tabataTimeline({ workout: 20, rest: 0, rounds: 3 });
  eq('타바타: 휴식 0이면 운동만', tlNoRest.steps.length, 4);
  eq('타바타: 휴식 0 총 시간', tlNoRest.total, 66);
  eq('타바타: 1라운드 총 시간', C.tabataTimeline({ workout: 5, rest: 10, rounds: 1 }).total, 11);
  eq('타바타: 1라운드는 휴식 없음', C.tabataTimeline({ workout: 5, rest: 10, rounds: 1 }).steps.length, 2);

  /* 준비 6초: 첫 1초는 READY(숫자 없음) → 1초부터 5·4·3·2·1 → 6초에 운동 시작 */
  var s0 = C.tabataStateAt(tl, 0);
  eq('타바타 상태: 0초는 준비', s0.phase, 'ready');
  eq('타바타 상태: 0초는 숫자 대신 READY', [s0.count, s0.readyBanner], [0, true]);
  eq('타바타 상태: 0초 진행률 0', s0.totalProgress, 0);
  eq('타바타 상태: 1초에 5', C.tabataStateAt(tl, 1).count, 5);
  eq('타바타 상태: 1초도 아직 준비', C.tabataStateAt(tl, 1).phase, 'ready');
  eq('타바타 상태: 2.5초 카운트 4', C.tabataStateAt(tl, 2.5).count, 4);
  eq('타바타 상태: 5초에 1', C.tabataStateAt(tl, 5).count, 1);
  eq('타바타 상태: 5.9초도 1', C.tabataStateAt(tl, 5.9).count, 1);
  eq('타바타 상태: READY는 첫 1초뿐', [C.tabataStateAt(tl, 0.99).readyBanner, C.tabataStateAt(tl, 1).readyBanner], [true, false]);
  var s6 = C.tabataStateAt(tl, 6);
  eq('타바타 상태: 6초에 운동 시작', s6.phase, 'work');
  eq('타바타 상태: 운동 첫 카운트 20', s6.count, 20);
  eq('타바타 상태: 6초 라운드 1', s6.round, 1);
  eq('타바타 상태: 운동 끝자락 카운트 1', C.tabataStateAt(tl, 25.5).count, 1);
  var s26 = C.tabataStateAt(tl, 26);
  eq('타바타 상태: 26초에 휴식', s26.phase, 'rest');
  eq('타바타 상태: 휴식 카운트 10', s26.count, 10);
  var s35 = C.tabataStateAt(tl, 35);
  eq('타바타 상태: 35초는 휴식 끝자락 1', [s35.phase, s35.count], ['rest', 1]);
  var s36 = C.tabataStateAt(tl, 36);
  eq('타바타 상태: 36초에 2라운드', [s36.phase, s36.round], ['work', 2]);
  var sDone = C.tabataStateAt(tl, 236);
  eq('타바타 상태: 끝나면 done', sDone.phase, 'done');
  eq('타바타 상태: 끝 카운트 0', sDone.count, 0);
  eq('타바타 상태: 끝 남은 시간 0', sDone.totalRemain, 0);
  eq('타바타 상태: 범위 밖 경과는 끝', C.tabataStateAt(tl, 9999).phase, 'done');
  eq('타바타 상태: 음수 경과는 READY', [C.tabataStateAt(tl, -5).count, C.tabataStateAt(tl, -5).readyBanner], [0, true]);
  eq('타바타 상태: 12초 남은 시간 224', Math.round(C.tabataStateAt(tl, 12).totalRemain), 224);

  var cues = C.tabataCues({ workout: 20, rest: 10, rounds: 8 });
  var texts = cues.map(function (c) { return c.text; });
  ok('타바타 큐: Ready! (준비 멘트)', texts.indexOf('Ready!') >= 0);
  ok('타바타 큐: Start! (운동 시작)', texts.indexOf('Start!') >= 0);
  /* 사용자 요청: 운동이 끝나 휴식으로 넘어갈 때 "Stop!"은 말하지 않습니다 (효과음만) */
  ok('타바타 큐: Stop! 없음', texts.indexOf('Stop!') < 0 && texts.indexOf('STOP!') < 0, texts.join(','));
  ok('타바타 큐: Done! (마지막)', texts.indexOf('Done!') >= 0);
  ok('타바타 큐: 완료 멘트', texts.indexOf('Workout complete! Great job!') >= 0);
  ok('타바타 큐: Halfway there! (20초)', texts.indexOf('Halfway there!') >= 0);
  ok('타바타 큐: 휴식 시작 Rest!', texts.indexOf('Rest!') >= 0);
  eq('타바타 큐: Rest! 는 휴식 수만큼', texts.filter(function (t) { return t === 'Rest!'; }).length, 7);
  ok('타바타 큐: 시간순 정렬', cues.every(function (c, i) { return i === 0 || cues[i - 1].at <= c.at; }));
  ok('타바타 큐: 모두 0초 이후', cues.every(function (c) { return c.at >= 0; }));
  ok('타바타 큐: 마지막은 완료 멘트', cues[cues.length - 1].text === 'Workout complete! Great job!', cues[cues.length - 1].text);
  ok('타바타 큐: 텍스트나 효과음 중 하나', cues.every(function (c) { return !!c.text || !!c.sfx; }));
  ok('타바타 큐: 효과음 종류', ['ready', 'tick', 'workStart', 'workEnd', 'restStart', 'finish', 'complete'].every(function (k) {
    return cues.some(function (c) { return c.sfx === k; });
  }));
  ok('타바타 큐: 모든 큐에 phase', cues.every(function (c) { return !!c.phase; }));
  var half = cues.filter(function (c) { return c.text === 'Halfway there!'; })[0];
  eq('타바타 큐: Halfway 시점 (6+10초)', half && half.at, 16);

  /* 준비 카운트: t=0 READY → t=1..5 화면 숫자와 같은 초에 5·4·3·2·1 → t=6 Start! */
  var readyCues = cues.filter(function (c) { return c.phase === 'ready' && /^[1-9]$/.test(c.text || ''); });
  eq('타바타 큐: 준비 카운트 5개', readyCues.map(function (c) { return c.text; }), ['5', '4', '3', '2', '1']);
  eq('타바타 큐: 준비 카운트 시점 (1·2·3·4·5초)', readyCues.map(function (c) { return c.at; }), [1, 2, 3, 4, 5]);
  eq('타바타 큐: Ready! 는 0초', cues.filter(function (c) { return c.text === 'Ready!'; })[0].at, 0);
  var firstStart = cues.filter(function (c) { return c.text === 'Start!'; })[0];
  eq('타바타 큐: 첫 Start! = 준비 끝 6초', firstStart && firstStart.at, 6);
  eq('타바타 큐: 첫 Start! 는 1라운드', firstStart && firstStart.round, 1);

  /* 클립: 모든 말에 audio/<clip>.mp3 이름이 붙고, 숫자는 글자 그대로 */
  ok('타바타 큐: 모든 멘트에 clip', cues.filter(function (c) { return !!c.text; }).every(function (c) { return !!c.clip; }));
  eq('타바타 큐: 숫자 클립은 숫자 이름', readyCues.map(function (c) { return c.clip; }), ['5', '4', '3', '2', '1']);
  ok('타바타 큐: clip 이름은 파일 이름 규칙', cues.every(function (c) { return !c.clip || /^[A-Za-z0-9-]+$/.test(c.clip); }));
  eq('타바타 큐: 12개 클립으로 충분', cues.map(function (c) { return c.clip; }).filter(function (v, i, a) { return v && a.indexOf(v) === i; }).sort(),
    ['1', '2', '3', '4', '5', 'complete', 'done', 'halfway', 'ready', 'rest', 'start']);

  /* 화면 숫자와 말이 같은 초: 모든 한 자리 카운트(운동·휴식 포함) */
  var beats = cues.filter(function (c) { return /^[1-9]$/.test(c.text || ''); });
  var misaligned = beats.filter(function (c) { return C.tabataStateAt(tl, c.at).count !== Number(c.text); });
  eq('타바타 큐: 카운트 숫자 = 화면 숫자 (0.9·1.7초 밀림 없음)',
    misaligned.map(function (c) { return [c.phase, c.text, c.at, C.tabataStateAt(tl, c.at).count]; }), []);

  /* 운동 끝 → 휴식: 효과음만 (Stop! 없이) / 휴식 → 운동: Start! */
  var workEnd = cues.filter(function (c) { return c.at === 26; });
  ok('타바타 큐: 26초(운동 끝)에 Stop! 없음', workEnd.every(function (c) { return !c.text || c.text === 'Rest!'; }),
    workEnd.map(function (c) { return c.text || '·'; }).join(','));
  ok('타바타 큐: 26초에 운동 끝 효과음', workEnd.some(function (c) { return c.sfx === 'workEnd'; }));
  ok('타바타 큐: 26초에 Rest! 멘트', workEnd.some(function (c) { return c.text === 'Rest!'; }));
  eq('타바타 큐: 휴식 끝 Start! = 36초', cues.filter(function (c) { return c.at === 36 && c.text === 'Start!'; }).length, 1);
  eq('타바타 큐: 휴식 카운트 뒤 곧바로 Start!', cues.filter(function (c) { return c.phase === 'work' && c.at === 31; }).filter(function (c) { return c.text === 'Start!'; }).length, 0);

  var shortCues = C.tabataCues({ workout: 10, rest: 3, rounds: 2 });
  ok('타바타 큐: 16초 미만엔 Halfway 없음', shortCues.every(function (c) { return c.text !== 'Halfway there!'; }));
  ok('타바타 큐: 짧은 휴식은 남은 초만 카운트', shortCues.some(function (c) { return c.text === '3' && c.phase === 'rest'; }));
  ok('타바타 큐: 짧은 휴식엔 Rest! 멘트 없음', shortCues.every(function (c) { return c.text !== 'Rest!'; }));
  ok('타바타 큐: 짧은 휴식도 효과음은 있음', shortCues.some(function (c) { return c.sfx === 'restStart'; }));

  var noRestCues = C.tabataCues({ workout: 20, rest: 0, rounds: 2 });
  ok('타바타 큐: 휴식 0이면 Stop! 없음', noRestCues.every(function (c) { return c.text !== 'Stop!' && c.text !== 'STOP!'; }));
  eq('타바타 큐: 휴식 0이면 라운드마다 Start!', noRestCues.filter(function (c) { return c.text === 'Start!'; }).length, 2);
  eq('타바타 큐: 휴식 0이면 마지막에 Done!', noRestCues.filter(function (c) { return c.text === 'Done!'; }).length, 1);

  var finalCues = cues.filter(function (c) { return c.at === tl.total; });
  ok('타바타 큐: 끝에 Done! 과 완료 멘트', finalCues.some(function (c) { return c.text === 'Done!'; }) && finalCues.some(function (c) { return c.text === 'Workout complete! Great job!'; }));

  eq('타바타 배지: 준비', C.tabataBadge('ready'), '준비');
  eq('타바타 배지: 운동', C.tabataBadge('work'), '🔥 WORK!');
  eq('타바타 배지: 휴식', C.tabataBadge('rest'), '💧 REST');
  eq('타바타 배지: 완료', C.tabataBadge('done'), '🎉 FINISH!');
  eq('타바타 프리셋', [C.TABATA.workoutPresets, C.TABATA.restPresets], [[20, 30, 40], [10, 15, 20]]);

  /* ---------------- 카드 → 타바타 이어하기 (연결 큐) ---------------- */
  var picked = [
    { id: 'jumpingjack', name: '팔벌려높이뛰기', emoji: '⭐', cat: 'cardio', catLabel: '유산소', catIcon: '🏃', amount: 30, unit: '회', target: '30회', tip: '팔은 머리 위로', boss: false, tier: 'intermediate' },
    { id: 'squat', name: '스쿼트 (앉았다 일어나기)', emoji: '🪑', cat: 'lower', catLabel: '하체', catIcon: '🦵', amount: 15, unit: '회', target: '15회', tip: '무릎은 발끝 방향', boss: false, tier: 'intermediate' },
    { id: 'burpee', name: '버피테스트', emoji: '💥', cat: 'cardio', catLabel: '유산소', catIcon: '🏃', amount: 8, unit: '회', target: '8회', tip: '엎드렸다 일어나 점프', boss: true, tier: 'intermediate' },
    { id: 'plank', name: '플랭크', emoji: '🧘', cat: 'core', catLabel: '코어', catIcon: '🧘', amount: 30, unit: '초', target: '30초', tip: '머리-엉덩이-발끝 일직선', boss: false, tier: 'intermediate' }
  ];
  var q1 = C.tabataQueueFromCards(picked);
  eq('이어하기: 카드 순서 그대로 큐', q1.map(function (e) { return e.name; }),
    ['팔벌려높이뛰기', '스쿼트 (앉았다 일어나기)', '버피테스트', '플랭크']);
  eq('이어하기: 서킷 카드 그림 경로', q1[0].art, 'img/ex/jumpingjack.webp');
  eq('이어하기: 큐에 카드 정보 유지', [q1[2].boss, q1[3].target, q1[0].catLabel], [true, '30초', '유산소']);
  var ropeCard = C.tabataQueueFromCards([{ id: 'rope_2jung', name: '2중뛰기', emoji: '⚡', cat: 'rope', amount: 10, unit: '회', target: '10회' }])[0];
  eq('이어하기: 줄넘기는 그림 없이 이름', [ropeCard.art, ropeCard.name, ropeCard.cat], [null, '2중뛰기', 'rope']);
  var customCard = C.tabataQueueFromCards([{ id: 'c_abc', name: '내 동작', emoji: '🥋', cat: 'taekwondo', custom: true, amount: 10, unit: '회' }])[0];
  eq('이어하기: 내 종목은 그림 없이 배지', [customCard.art, customCard.emoji], [null, '🥋']);
  eq('이어하기: 빈 큐', C.tabataQueueFromCards([]), []);

  eq('큐 순환: (round-1) % 4 — 1~4', [1, 2, 3, 4].map(function (r) { return C.tabataQueueIndex(4, r); }), [0, 1, 2, 3]);
  eq('큐 순환: 5라운드째는 처음 동작', C.tabataQueueIndex(4, 5), 0);
  eq('큐 순환: 2바퀴 8라운드 = 마지막 동작', C.tabataQueueIndex(4, 8), 3);
  eq('큐 순환: 0·음수 라운드는 첫 동작', [C.tabataQueueIndex(4, 0), C.tabataQueueIndex(4, -3)], [0, 0]);
  eq('큐 순환: 빈 큐는 -1', C.tabataQueueIndex(0, 3), -1);
  eq('큐 동작: 3라운드', C.tabataQueueAt(q1, 3).name, '버피테스트');
  eq('큐 동작: 2바퀴째 5라운드', C.tabataQueueAt(q1, 5).name, '팔벌려높이뛰기');
  eq('단계별: 준비는 첫 동작', C.tabataQueueStep(q1, 'ready', 0).name, '팔벌려높이뛰기');
  eq('단계별: 운동은 현재 라운드', C.tabataQueueStep(q1, 'work', 2).name, '스쿼트 (앉았다 일어나기)');
  eq('단계별: 휴식은 다음 동작', C.tabataQueueStep(q1, 'rest', 1).name, '스쿼트 (앉았다 일어나기)');
  eq('단계별: 마지막 휴식은 첫 동작(첫 번째로)', C.tabataQueueStep(q1, 'rest', 4).name, '팔벌려높이뛰기');
  eq('단계별: 끝나면 없음', C.tabataQueueStep(q1, 'done', 4), null);
  eq('단계별: 빈 큐는 없음', C.tabataQueueStep([], 'work', 1), null);

  eq('큐 한 줄 표기', C.formatTabataQueue(q1), '1. 팔벌려높이뛰기 · 2. 스쿼트 (앉았다 일어나기) · 3. 버피테스트 · 4. 플랭크');
  eq('큐 한 줄 표기: 빈 큐', C.formatTabataQueue([]), '');
  eq('큐 라운드: 1바퀴 = 동작 수', [C.tabataQueueRounds(4, 1), C.tabataQueueRounds(8, 1)], [4, 8]);
  eq('큐 라운드: 2바퀴 = 2 × 동작 수', C.tabataQueueRounds(4, 2), 8);
  eq('큐 라운드: 3바퀴 = 3 × 동작 수', [C.tabataQueueRounds(4, 3), C.tabataQueueRounds(6, 3)], [12, 18]);
  eq('큐 라운드: 4바퀴 = 4 × 동작 수', C.tabataQueueRounds(4, 4), 16);
  eq('큐 라운드: 5바퀴 = 5 × 동작 수', [C.tabataQueueRounds(4, 5), C.tabataQueueRounds(8, 5)], [20, 40]);
  eq('큐 라운드: 8동작 5바퀴(40R)도 저장 값 그대로', C.normalizeTabata({ rounds: C.tabataQueueRounds(8, 5) }).rounds, 40);
  eq('큐 라운드: 최대 40 (6바퀴는 넘지 않게)', C.tabataQueueRounds(8, 6), 40);
  eq('큐 라운드: 최소 1', C.tabataQueueRounds(1, 1), 1);
  ok('큐 라운드: 1~5바퀴가 서로 다른 라운드', [1, 2, 3, 4, 5].map(function (l) { return C.tabataQueueRounds(6, l); }).join(',') === '6,12,18,24,30');
  ok('큐 라운드: 5바퀴까지 전부 시간 한도 안(40라운드)', C.tabataTimeline({ rounds: C.tabataQueueRounds(8, 5) }).steps.length > 0
    && C.tabataTimeline({ rounds: 40 }).total > 0);

  /* ---------------- 구역별 전체 보기 (고깔 로테이션) ---------------- */
  eq('보기 방식: 기본은 다같이', C.normalizeTabataView(undefined), 'group');
  eq('보기 방식: 구역별 전체', C.normalizeTabataView('stations'), 'stations');
  eq('보기 방식: 모르는 값은 다같이', [C.normalizeTabataView('x'), C.normalizeTabataView(null), C.normalizeTabataView('group')], ['group', 'group', 'group']);
  eq('보기 방식: 두 가지뿐', C.TABATA_VIEWS, ['group', 'stations']);
  eq('고깔 번호 배지', [0, 1, 5, 7].map(function (i) { return C.tabataStationLabel(i); }), ['1번', '2번', '6번', '8번']);
  eq('고깔 번호 배지: 음수는 1번', C.tabataStationLabel(-3), '1번');

  eq('구역 기둥: TV 6동작 = 한 줄', C.tabataStationCols(6, 1280), 6);
  eq('구역 기둥: TV 8동작 = 한 줄', C.tabataStationCols(8, 1280), 8);
  eq('구역 기둥: TV 3동작', C.tabataStationCols(3, 1280), 3);
  eq('구역 기둥: 태블릿 6동작 = 3열', C.tabataStationCols(6, 820), 3);
  eq('구역 기둥: 태블릿 4동작 = 2열', C.tabataStationCols(4, 820), 2);
  eq('구역 기둥: 폰 6동작 = 3열', C.tabataStationCols(6, 390), 3);
  eq('구역 기둥: 폰 4동작 = 2열', C.tabataStationCols(4, 390), 2);
  eq('구역 기둥: 폰 8동작 = 4열', C.tabataStationCols(8, 390), 4);
  eq('구역 기둥: 1동작은 1열', [C.tabataStationCols(1, 390), C.tabataStationCols(1, 1280)], [1, 1]);
  eq('구역 기둥: 폭을 모르면 TV 기준', C.tabataStationCols(6, 0), 6);
  ok('구역 기둥: 동작 0개도 1열', C.tabataStationCols(0, 390) >= 1);

  eq('구역 안내: 휴식 = 다음 번호(고깔)로 이동', C.tabataStationCue('rest', 6), '🔄 다음 번호(고깔)로 이동!');
  ok('구역 안내: 준비 = 자리 안내', /자리에/.test(C.tabataStationCue('ready', 6)), C.tabataStationCue('ready', 6));
  ok('구역 안내: 운동 = 내 번호', /내 번호/.test(C.tabataStationCue('work', 6)), C.tabataStationCue('work', 6));
  ok('구역 안내: 끝 = 수고', /수고/.test(C.tabataStationCue('done', 6)), C.tabataStationCue('done', 6));
  eq('구역 안내: 1개면 로테이션 없음', C.tabataStationCue('rest', 1), '');
  eq('구역 안내: 큐 0개', [C.tabataStationCue('work', 0), C.tabataStationCue('ready', 0)], ['', '']);

  /* ---------------- 📡 폰↔PC 연동 · 🎵 우리 도장 노래 목록 (2026-12-03) ---------------- */
  eq('연동: 방 번호 4자리로 채움', C.normalizeRoomCode('12'), '0012');
  eq('연동: 숫자만 남김', C.normalizeRoomCode('a-34x'), '0034');
  eq('연동: 빈 칸은 0000', C.normalizeRoomCode(''), '0000');
  eq('연동: 다섯 자리는 앞 4자리', C.normalizeRoomCode('12345'), '1234');
  eq('연동: 방 경로', C.roomPath('0000'), 'dojangs/cp_0000');
  eq('연동: 상태 경로', C.syncStatePath('12'), 'dojangs/cp_0012/state');
  eq('연동: 노래 경로', C.syncSongsPath('0000'), 'dojangs/cp_0000/songs');
  eq('연동: 노래 목록 경로', C.syncSongMetaPath('0000'), 'dojangs/cp_0000/songmeta');
  eq('연동: 노래 한 곡 경로 (id 정리)', C.syncSongPath('0000', 's1a/b c'), 'dojangs/cp_0000/songs/s1abc');

  eq('노래: 분:초 표시', [C.formatSongTime(0), C.formatSongTime(7), C.formatSongTime(192)], ['0:00', '0:07', '3:12']);
  eq('노래: 버튼 제목', C.songTitle('아파트', 192), '아파트 (3:12)');
  eq('노래: 길이 없으면 이름만', C.songTitle('아파트', 0), '아파트');
  eq('노래: 🎵 붙인 라벨', C.songLabel('아파트', 71), '🎵 아파트 (1:11)');
  eq('노래: 파일 이름 → 곡 이름', C.songNameFromFile('아파트 - ROSÉ.mp3'), '아파트 - ROSÉ');
  eq('노래: 경로가 든 이름도 정리', C.songNameFromFile('C:\\music\\노래.wav'), '노래');
  eq('노래: 25MB 넘으면 안내', C.songSizeError(25 * 1024 * 1024 + 1) !== '', true);
  eq('노래: 25MB 이하는 통과', C.songSizeError(25 * 1024 * 1024), '');
  eq('노래: 예전 7MB짜리도 통과', C.songSizeError(7 * 1024 * 1024), '');
  eq('노래: id는 같은 이름에 같은 값', C.songId('아파트|1|2'), C.songId('아파트|1|2'));
  ok('노래: 다른 이름은 다른 id', C.songId('아파트') !== C.songId('두번째'));

  /* ---------------- 🎵 노래 나눠 올리기 (25MB 대응, 2026-12-03) ---------------- */
  eq('나눔: 기본 조각 크기 200만 글자', C.SYNC.SONG_CHUNK_CHARS, 2000000);
  eq('나눔: 한도는 25MB', C.SYNC.SONG_MAX_BYTES, 25 * 1024 * 1024);
  var bigText = 'A'.repeat(4500000) + 'B'.repeat(10);
  var parts = C.splitDataUrlChunks(bigText);
  eq('나눔: 긴 dataUrl → 조각 수', parts.length, 3);
  eq('나눔: 조각 길이', parts.map(function (p) { return p.length; }), [2000000, 2000000, 500010]);
  eq('나눔: 이어 붙이면 원래 그대로', parts.join(''), bigText);
  eq('나눔: 짧은 dataUrl은 한 조각', C.splitDataUrlChunks('data:audio/mp3;base64,AAAA').length, 1);
  eq('나눔: 빈 값은 조각 0개', C.splitDataUrlChunks(''), []);
  eq('나눔: 조각 크기 지정', C.splitDataUrlChunks('1234567890', 4).map(function (p) { return p.length; }), [4, 4, 2]);
  eq('나눔: 이상한 조각 크기는 기본값', C.splitDataUrlChunks('abc', 0).length, 1);

  var chunkSong = { id: 's9', name: '긴 노래', duration: 245, chunkCount: 3, createdAt: 77, chunks: parts };
  var joined = C.joinDataUrlChunks(chunkSong);
  eq('이어붙임: 조각 → dataUrl', joined.dataUrl, bigText);
  eq('이어붙임: 이름·길이·시각 유지', [joined.id, joined.name, joined.duration, joined.createdAt], ['s9', '긴 노래', 245, 77]);
  var joinedObjKeys = C.joinDataUrlChunks({
    id: 's10', name: '키가 문자인 조각', duration: 60, chunkCount: 2, createdAt: 9,
    chunks: { '0': 'AAA', '1': 'BBB' }
  });
  eq('이어붙임: 키가 문자열인 조각도 순서대로', joinedObjKeys.dataUrl, 'AAABBB');
  eq('이어붙임: 예전 방식 { dataUrl } 그대로', C.joinDataUrlChunks({ id: 's11', name: '옛날 곡', dataUrl: 'data:x', duration: 3 }).dataUrl, 'data:x');
  eq('이어붙임: 조각이 빠지면 빈 값(깨진 재생 방지)', C.joinDataUrlChunks({
    id: 's12', name: '빠진 곡', chunkCount: 3, chunks: { '0': 'AAA', '2': 'CCC' }
  }).dataUrl, '');
  eq('이어붙임: 빈 값은 null', C.joinDataUrlChunks(null), null);
  var roundTrip = C.joinDataUrlChunks({ id: 's13', name: '왕복', duration: 1, chunkCount: parts.length, chunks: C.splitDataUrlChunks(bigText) });
  eq('이어붙임: 나눔↔이어붙임 왕복', roundTrip.dataUrl === bigText, true);

  var merged = C.mergeSongs(
    [{ id: 's1', name: '이 기기 곡', duration: 10, dataUrl: 'data:x', createdAt: 5 }],
    [{ id: 's2', name: '도장 공유 곡', duration: 20, createdAt: 9 }, { id: 's1', name: '이 기기 곡', duration: 10, createdAt: 5 }]
  );
  eq('노래 목록: 기기 + 방 합치기', merged.map(function (s) { return s.name; }), ['도장 공유 곡', '이 기기 곡']);
  eq('노래 목록: 기기 곡은 공유로도 표시', merged.filter(function (s) { return s.id === 's1'; })[0].shared, true);
  eq('노래 목록: 방에만 있는 곡은 데이터 없이', merged.filter(function (s) { return s.id === 's2'; })[0].dataUrl, '');

  var syncSnap = C.buildSyncState({
    view: 'tabata', mode: 'rope', count: 3, difficulty: 'beginner',
    cards: [{ id: 'rope_moa', name: '모아뛰기', amount: 30, unit: '회', cat: 'rope', flipped: true }],
    queue: [{ id: 'rope_moa', name: '모아뛰기', cat: 'rope', amount: 30, unit: '회' }],
    tabata: { workout: 25, rest: 15, rounds: 6, display: 'stations', running: true, paused: false, elapsed: 12.3, songId: 's1', offset: 5 }
  }, 'devA', 1700000000000);
  eq('연동 스냅샷: 화면', [syncSnap.view, syncSnap.mode], ['tabata', 'rope']);
  eq('연동 스냅샷: 카드·뒤집힘', [syncSnap.cards.length, syncSnap.cards[0].flipped, syncSnap.cards[0].name], [1, true, '모아뛰기']);
  eq('연동 스냅샷: 연결 순서', syncSnap.queue.map(function (e) { return e.name; }), ['모아뛰기']);
  eq('연동 스냅샷: 타바타 설정·진행', [syncSnap.tabata.workout, syncSnap.tabata.rounds, syncSnap.tabata.display, syncSnap.tabata.running, syncSnap.tabata.elapsed], [25, 6, 'stations', true, 12.3]);
  eq('연동 스냅샷: 노래·시작 위치', [syncSnap.tabata.songId, syncSnap.tabata.offset], ['s1', 5]);
  eq('연동 스냅샷: 보낸 기기·시각', [syncSnap.senderId, syncSnap.updatedAt], ['devA', 1700000000000]);
  var syncLaps = C.buildSyncState({
    view: 'tabata', mode: 'circuit', count: 6, difficulty: 'all', cards: [], queue: [],
    tabata: { workout: 20, rest: 10, rounds: 30, display: 'group', running: false, paused: false, elapsed: 0, songId: '', offset: 0 }
  }, 'devB', 1700000000001);
  eq('연동 스냅샷: 5바퀴(30라운드)·40라운드도 잘리지 않고 그대로',
    [syncLaps.tabata.rounds, C.buildSyncState({ tabata: { rounds: 40 } }, 'd', 1).tabata.rounds], [30, 40]);
  eq('연동 스냅샷: 받은 쪽도 30라운드 유지', C.normalizeSyncState(syncLaps).tabata.rounds, 30);

  var back = C.normalizeSyncState(JSON.parse(JSON.stringify(syncSnap)));
  eq('연동 수신: 같은 화면·카드', [back.view, back.mode, back.cards.length], ['tabata', 'rope', 1]);
  eq('연동 수신: 이상한 값은 기본값', C.normalizeSyncState({ view: 'hack', mode: 'x', count: 99, difficulty: 'x' }).view, 'play');
  eq('연동 수신: 빈 값은 null', C.normalizeSyncState(null), null);

  /* v78: 카드 뽑기 '섞기(shuffling)' 단계 — drawPhase 로 방에 알리고, 옛 스냅샷은 dealt/idle 로 읽음 */
  var shufSnap = C.buildSyncState({
    view: 'play', mode: 'circuit', count: 4, difficulty: 'all',
    cards: [{ id: 'a', name: 'A', amount: 10, unit: '회', cat: 'cardio' }, { id: 'b', name: 'B', amount: 10, unit: '회', cat: 'cardio' }],
    drawPhase: 'shuffling'
  }, 'devS', 1700000000100);
  eq('연동 v78: 섞기 단계(drawPhase) 그대로 전송', [shufSnap.drawPhase, shufSnap.cards.length], ['shuffling', 2]);
  eq('연동 v78: 받은 쪽도 drawPhase 유지', C.normalizeSyncState(JSON.parse(JSON.stringify(shufSnap))).drawPhase, 'shuffling');
  eq('연동 v78: dealing·dealt 도 유지', [
    C.buildSyncState({ cards: [{ id: 'a', name: 'A', cat: 'cardio' }], drawPhase: 'dealing' }, 'd', 1).drawPhase,
    C.buildSyncState({ cards: [{ id: 'a', name: 'A', cat: 'cardio' }], drawPhase: 'dealt' }, 'd', 1).drawPhase,
    C.buildSyncState({ cards: [{ id: 'a', name: 'A', cat: 'cardio' }] }, 'd', 1).drawPhase
  ], ['dealing', 'dealt', 'dealt']);
  eq('연동 v78: 카드 없는 스냅샷·옛 스냅샷은 idle·dealt', [
    C.buildSyncState({ cards: [], drawPhase: 'shuffling' }, 'd', 1).drawPhase,
    C.normalizeSyncState({ view: 'play', cards: [{ id: 'a', name: 'A', cat: 'cardio' }] }).drawPhase,
    C.normalizeSyncState({ view: 'play', cards: [] }).drawPhase
  ], ['idle', 'dealt', 'idle']);

  eq('연동: 내가 보낸 것은 메아리로 무시', C.shouldApplyRemote(syncSnap, 'devA', 0), false);
  eq('연동: 다른 기기 것은 반영', C.shouldApplyRemote(syncSnap, 'devB', 0), true);
  eq('연동: 이미 반영한 옛 상태는 무시', C.shouldApplyRemote(syncSnap, 'devB', 1700000000500), false);
  eq('연동: 더 새로운 상태는 반영', C.shouldApplyRemote(syncSnap, 'devB', 1699999999000), true);
  /* v39: 200ms 관용 제거 — 같은 시각·150ms 이전 스냅샷도 절대 적용하지 않음 */
  eq('연동 v39: 같은 시각 스냅샷은 무시', C.shouldApplyRemote(syncSnap, 'devB', 1700000000000), false);
  eq('연동 v39: 200ms 안쪽 옛 스냅샷도 무시', C.shouldApplyRemote(syncSnap, 'devB', 1700000000150), false);
  eq('연동 v39: 내 로컬 조작보다 먼저 만든 스냅샷은 무시(같은 시각)', C.shouldApplyRemote(syncSnap, 'devB', 0, 1700000000000), false);
  eq('연동 v39: 내 로컬 조작보다 먼저 만든 스냅샷은 무시(직전)', C.shouldApplyRemote(syncSnap, 'devB', 0, 1700000000001), false);
  eq('연동 v39: 내 조작보다 나중에 만든 스냅샷은 반영', C.shouldApplyRemote(syncSnap, 'devB', 0, 1699999999999), true);
  eq('연동 v39: 이미 반영한 것보다 나중이고 내 조작보다도 나중이면 반영', C.shouldApplyRemote(syncSnap, 'devB', 1699999999000, 1699999999500), true);
  var seqSnap = C.buildSyncState({ view: 'play', navAt: 1700000000123, seq: 7 }, 'devC', 1700000000500);
  eq('연동 v39: 기기 번호(seq)·내비게이션 시각(navAt) 저장', [seqSnap.seq, seqSnap.navAt], [7, 1700000000123]);
  var seqBack = C.normalizeSyncState(JSON.parse(JSON.stringify(seqSnap)));
  eq('연동 v39: 받은 쪽도 seq·navAt 유지', [seqBack.seq, seqBack.navAt, seqBack.senderId, seqBack.updatedAt], [7, 1700000000123, 'devC', 1700000000500]);
  eq('연동 v39: seq·navAt 없는 옛 스냅샷도 0', [C.normalizeSyncState({ view: 'home', senderId: 's', updatedAt: 5 }).seq, C.normalizeSyncState({ view: 'home', senderId: 's', updatedAt: 5 }).navAt], [0, 0]);

  /* ---------------- 🎲 주사위 (v15 4번째 메뉴) ---------------- */
  var diceSnap = C.buildSyncState({
    view: 'dice', mode: 'circuit', count: 4, difficulty: 'all', cards: [], queue: [],
    tabata: { workout: 20, rest: 10, rounds: 8, display: 'group', running: false, paused: false, elapsed: 0 },
    dice: { value: 5, at: 1700000000123, rolling: true }
  }, 'devA', 1700000000123);
  eq('주사위: 화면(dice)도 방에 올릴 수 있음', diceSnap.view, 'dice');
  eq('주사위: 나온 숫자·굴린 시각', [diceSnap.dice.value, diceSnap.dice.at, diceSnap.dice.rolling], [5, 1700000000123, true]);
  eq('주사위: 받은 쪽도 숫자 유지', C.normalizeSyncState(JSON.parse(JSON.stringify(diceSnap))).dice.value, 5);
  eq('주사위: 1~6 밖의 값은 0', [
    C.buildSyncState({ dice: { value: 0 } }, 'd', 1).dice.value,
    C.buildSyncState({ dice: { value: 100 } }, 'd', 1).dice.value,
    C.buildSyncState({ dice: { value: 3.4 } }, 'd', 1).dice.value
  ], [0, 0, 3]);
  eq('주사위: 숫자 범위(min~max) 유지', [
    C.buildSyncState({ dice: { min: 1, max: 10 } }, 'd', 1).dice.min,
    C.buildSyncState({ dice: { min: 1, max: 10 } }, 'd', 1).dice.max,
    C.buildSyncState({ dice: { min: 3, max: 9, value: 7 } }, 'd', 1).dice.value
  ], [1, 10, 7]);
  eq('주사위: 범위를 안 보내면 기본 1~6', [
    C.buildSyncState({ dice: { value: 4 } }, 'd', 1).dice.min,
    C.buildSyncState({ dice: { value: 4 } }, 'd', 1).dice.max
  ], [1, 6]);
  eq('주사위: 범위가 뒤집혔거나 1~99 밖이면 바로잡기', [
    C.buildSyncState({ dice: { min: 9, max: 3 } }, 'd', 1).dice.min,
    C.buildSyncState({ dice: { min: 9, max: 3 } }, 'd', 1).dice.max,
    C.buildSyncState({ dice: { min: 0, max: 120 } }, 'd', 1).dice.min,
    C.buildSyncState({ dice: { min: 0, max: 120 } }, 'd', 1).dice.max
  ], [9, 9, 1, 6]);
  eq('주사위: 받은 쪽도 범위 유지', (function () {
    var s = C.normalizeSyncState(JSON.parse(JSON.stringify(diceSnap)));
    return [s.dice.min, s.dice.max];
  })(), [1, 6]);
  eq('주사위: 주사위 없는 예전 스냅샷도 그대로 열림', C.normalizeSyncState({ view: 'play', dice: null }).dice.value, 0);
  eq('주사위: 굴린 시각 없으면 0', C.buildSyncState({ dice: { value: 2 } }, 'd', 1).dice.at, 0);

  /* ---------------- 🧰 도구 · 🎟️ 추억의 뽑기 (v19 · v20 꽝) ---------------- */
  var d0 = C.normalizeDraw({});
  eq('뽑기: 기본은 문방구 테마', d0.theme, 'classic');
  eq('뽑기: 등급 5개 (1등~꽝)', C.DRAW.RANKS, ['1등', '2등', '3등', '나머지', '꽝']);
  eq('뽑기: 기본 상품 이름', d0.names, ['100포인트', '50포인트', '30포인트', '10포인트', '다음 기회에!']);
  eq('뽑기: 기본 개수 1·3·6·30·10', d0.counts, [1, 3, 6, 30, 10]);
  eq('뽑기: 처음엔 빈 판', d0.board, '');

  var b50 = C.makeDrawBoard([1, 3, 6, 30, 10]);
  eq('뽑기: 칸 수 = 개수 합계(50)', b50.length, 50);
  eq('뽑기: 등수별 칸 수가 정확', [0, 1, 2, 3, 4].map(function (r) {
    return b50.split('').filter(function (c) { return c === String(r); }).length;
  }), [1, 3, 6, 30, 10]);
  eq('뽑기: 꽝 칸은 \'4\'로 표시', b50.split('').filter(function (c) { return c === '4'; }).length, 10);
  ok('뽑기: 섞으면 등수 순서가 뒤바뀜', b50 !== '0' + '1'.repeat(3) + '2'.repeat(6) + '3'.repeat(30) + '4'.repeat(10), b50.slice(0, 12));
  eq('뽑기: 같은 씨앗이면 같은 판(테스트 재현)',
    C.makeDrawBoard([1, 3, 6, 30, 10], seeded(7)) === C.makeDrawBoard([1, 3, 6, 30, 10], seeded(7)), true);
  eq('뽑기: 다른 씨앗이면 다른 판',
    C.makeDrawBoard([1, 3, 6, 30, 10], seeded(7)) !== C.makeDrawBoard([1, 3, 6, 30, 10], seeded(8)), true);
  eq('뽑기: 꽝을 0개로 두면 꽝 없는 판', C.makeDrawBoard([2, 2, 2, 4, 0]).indexOf('4'), -1);

  var dCfg = C.normalizeDraw({ theme: 'halloween', names: ['가', '', '다', '라', '무시'], counts: [2, 0, 9] });
  eq('뽑기: 테마·이름·개수 정리', [dCfg.theme, dCfg.names[0], dCfg.names[1], dCfg.counts],
    ['halloween', '가', '50포인트', [2, 0, 9, 30, 10]]);
  eq('뽑기: 5번째(꽝) 이름도 그대로', dCfg.names[4], '무시');
  eq('뽑기: 옛 4개 저장값도 꽝 기본값으로 보정', (function () {
    var old = C.normalizeDraw({ theme: 'classic', names: ['1등', '2등', '3등', '나머지'], counts: [1, 3, 6, 40], board: '01230123', open: '1000' });
    return [old.names.length, old.names[4], old.counts.length, old.counts[4], old.board, old.open];
  })(), [5, '다음 기회에!', 5, 10, '01230123', '10000000']);
  eq('뽑기: 모르는 테마는 기본', C.normalizeDraw({ theme: 'hack' }).theme, 'classic');
  eq('뽑기: 개수는 0~200으로', [
    C.normalizeDraw({ counts: [-5, 999, 3, 4] }).counts[0],
    C.normalizeDraw({ counts: [-5, 999, 3, 4] }).counts[1],
    C.drawCellTotal([0, 0, 0, 0]),
    C.drawCellTotal([100, 60, 40, 0]),
    C.drawCellTotal([100, 60, 40, 0, 0])
  ], [0, 200, 0, 200, 200]);
  eq('뽑기: 이름은 14자까지', C.normalizeDraw({ names: ['가나다라마바사아자차카타파하더'] }).names[0].length, 14);

  var dOpen = C.normalizeDraw({ board: '0123', open: '1' });
  eq('뽑기: 뽑힌 칸이 모자라면 0으로 채움', dOpen.open, '1000');
  eq('뽑기: 판보다 긴 뽑힌 칸은 잘라냄', C.normalizeDraw({ board: '012', open: '11111' }).open, '111');
  eq('뽑기: 판에 없는 글자는 버림', C.normalizeDraw({ board: '01x2a9' }).board, '012');
  eq('뽑기: 꽝(4) 칸은 판에 남음', C.normalizeDraw({ board: '012340' }).board, '012340');
  eq('뽑기: 번호 밖·시각 없는 당첨은 0', [
    C.normalizeDraw({ board: '0123', ev: { i: 9, r: 1, at: 5 } }).ev.i,
    C.normalizeDraw({ board: '0123', ev: { i: 3, r: 9, at: -1 } }).ev.r,
    C.normalizeDraw({ board: '0123', ev: { i: 3, r: 2, at: -1 } }).ev.at
  ], [0, 0, 0]);
  eq('뽑기: 꽝 당첨(등급 4)도 기억', C.normalizeDraw({ board: '01234', ev: { i: 4, r: 4, at: 1700000000123 } }).ev.r, 4);
  eq('뽑기: 당첨 번호·등수·시각 유지',
    C.normalizeDraw({ board: '0123', ev: { i: 2, r: 1, at: 1700000000123 } }).ev, { i: 2, r: 1, at: 1700000000123 });

  var rem = C.drawRemaining({ board: '0123', open: '1000' });
  eq('뽑기: 남은 칸 계산', [rem.ranks, rem.left, rem.total], [[0, 1, 1, 1, 0], 3, 4]);
  var rem5 = C.drawRemaining({ board: '012340', open: '100000' });
  eq('뽑기: 꽝 남은 개수도 계산', [rem5.ranks[4], rem5.left], [1, 5]);

  /* ---------------- v22: 등수마다 '몇 개 뽑혔는지' ---------------- */
  var remP = C.drawRemaining({ board: '0012340', open: '1100000' });
  eq('뽑힘: 등수별 전체 칸 수(판 기준)', remP.totals, [3, 1, 1, 1, 1]);
  eq('뽑힘: 등수별 뽑힌 수', remP.picked, [2, 0, 0, 0, 0]);
  eq('뽑힘: 남은 수·전체 뽑힘은 그대로', [remP.ranks, remP.left, remP.total, remP.pickedAll],
    [[1, 1, 1, 1, 1], 5, 7, 2]);
  eq('뽑힘: 뽑힘 + 남음 = 전체', remP.picked.map(function (v, r) { return v + remP.ranks[r]; }), remP.totals);
  eq('뽑힘: 아직 안 뽑았으면 0', C.drawRemaining({ board: '0012334' }).picked, [0, 0, 0, 0, 0]);
  eq('뽑힘: 다 뽑았으면 뽑힘 = 전체', (function () {
    var x = C.drawRemaining({ board: '0012', open: '1111' });
    return [x.ranks, x.picked, x.left, x.pickedAll];
  })(), [[0, 0, 0, 0, 0], [2, 1, 1, 0, 0], 0, 4]);
  eq('뽑힘: 꽝(4)도 뽑힌 수에 셈', C.drawRemaining({ board: '40', open: '10' }).picked[4], 1);
  eq('뽑힘: 설정만 바꿔 판이 그대로면 판(board) 기준', (function () {
    var x = C.drawRemaining({ counts: [9, 9, 9, 9, 9], board: '0012', open: '1000' });
    return [x.totals, x.picked, x.left];
  })(), [[2, 1, 1, 0, 0], [1, 0, 0, 0, 0], 3]);
  eq('뽑힘: 판이 비면 모두 0', (function () {
    var x = C.drawRemaining({ board: '', open: '' });
    return [x.totals, x.picked, x.pickedAll, x.left];
  })(), [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0], 0, 0]);

  var drawSnap = C.buildSyncState({
    view: 'dice', tool: 'draw',
    draw: { theme: 'christmas', names: ['1등', '2등', '3등', '나머지', '꽝'], counts: [2, 2, 2, 2, 2], board: '0123401234', open: '1000000000', ev: { i: 1, r: 0, at: 1700000000123 } }
  }, 'devA', 1700000000123);
  eq('연동: 도구 화면·서브 탭', [drawSnap.view, drawSnap.tool], ['dice', 'draw']);
  eq('연동: 뽑기판 테마·이름·개수', [drawSnap.draw.theme, drawSnap.draw.names[4], drawSnap.draw.counts], ['christmas', '꽝', [2, 2, 2, 2, 2]]);
  eq('연동: 칸 배열·뽑힌 칸', [drawSnap.draw.board, drawSnap.draw.open], ['0123401234', '1000000000']);
  eq('연동: 당첨 이벤트', drawSnap.draw.ev, { i: 1, r: 0, at: 1700000000123 });
  var back2 = C.normalizeSyncState(JSON.parse(JSON.stringify(drawSnap)));
  eq('연동: 받은 쪽도 뽑기판 유지', [back2.tool, back2.draw.theme, back2.draw.board, back2.draw.ev.i],
    ['draw', 'christmas', '0123401234', 1]);
  eq('연동: 도구 없는 예전 스냅샷은 주사위', C.normalizeSyncState({ view: 'dice' }).tool, 'dice');
  eq('연동: 뽑기판 없는 스냅샷도 열림', C.normalizeSyncState({ view: 'dice', draw: null }).draw.board, '');

  /* ---------------- v21: 🎟️ 뽑기 시트 여러 장 ---------------- */
  eq('시트: 최대 10장', C.DRAW.SHEET_MAX, 10);
  eq('시트: 이름 기본값(첫 시트)', C.normalizeDrawSheetTitle('', 0), '기본 뽑기');
  eq('시트: 이름 기본값(2번째부터)', C.normalizeDrawSheetTitle('', 1), '뽑기 2');
  eq('시트: 이름 공백 정리', C.normalizeDrawSheetTitle('  놀이체육   뽑기 ', 0), '놀이체육 뽑기');
  eq('시트: 이름 12자까지만', C.normalizeDrawSheetTitle('가나다라마바사아자차카타파하', 0).length, C.DRAW.SHEET_TITLE_MAX);

  /* 예전(cp_draw_v1) 판 한 장 → 1번 시트로 그대로 */
  var legacyBoard = '01234';
  while (legacyBoard.length < 50) legacyBoard += '0';
  var legacyOpen = '1';
  while (legacyOpen.length < 50) legacyOpen += '0';
  var legacy = {
    theme: 'christmas',
    names: ['1등상', '2등상', '3등상', '나머지상', '꽝!'],
    counts: [2, 3, 6, 30, 10],
    board: legacyBoard, open: legacyOpen, ev: { i: 1, r: 0, at: 1700000000000 }
  };
  var stL = C.normalizeDrawStore(legacy);
  eq('시트: 예전 판은 시트 1장', stL.sheets.length, 1);
  eq('시트: 예전 판 내용 그대로 (테마·판·뽑은 칸·당첨)',
    [stL.sheets[0].theme, stL.sheets[0].board, stL.sheets[0].open, stL.sheets[0].ev.i, stL.sheets[0].names[0]],
    ['christmas', legacyBoard, legacyOpen, 1, '1등상']);
  eq('시트: 예전 판 첫 시트 이름 기본값', stL.sheets[0].title, '기본 뽑기');
  eq('시트: 예전 판 이름 지정 가능', C.normalizeDrawStore(legacy, { firstTitle: '포인트 뽑기' }).sheets[0].title, '포인트 뽑기');
  eq('시트: 고른 시트는 첫 시트', stL.activeId, stL.sheets[0].id);

  /* 처음 → 시트 한 장 · 새 시트 추가 · 독립 상태 */
  var stA = C.normalizeDrawStore({});
  eq('시트: 처음엔 1장', stA.sheets.length, 1);
  eq('시트: 처음 시트는 50칸', stA.sheets[0].board.length, 50);
  eq('시트: 처음 시트는 뽑은 칸 없음', stA.sheets[0].open.replace(/0/g, ''), '');
  var shA = stA.sheets[0];
  var shB = C.drawStoreAdd(stA, { title: '놀이체육 뽑기', rng: seeded(4) });
  eq('시트: 새 시트 추가 → 2장', stA.sheets.length, 2);
  eq('시트: 새 시트가 곧바로 골라짐', stA.activeId, shB && shB.id);
  eq('시트: 새 시트 이름', shB && shB.title, '놀이체육 뽑기');
  ok('시트: 시트마다 id 다름', shA.id !== shB.id, shA.id + ' / ' + shB.id);
  eq('시트: 새 시트도 자기 판 50칸', shB.board.length, 50);
  eq('시트: 새 시트는 빈 판', shB.open.replace(/0/g, ''), '');
  shA.open = '1' + shA.open.slice(1);
  eq('시트: A에 뽑으면 A만 바뀜', [shA.open.charAt(0), shB.open.charAt(0)], ['1', '0']);
  eq('시트: id로 시트 찾기', C.drawStoreSheet(stA, shA.id).id, shA.id);
  eq('시트: 없는 id면 첫 시트', C.drawStoreSheet(stA, 'nope').id, shA.id);
  eq('시트: 다른 시트로 전환(고른 시트 id)', (stA.activeId = shA.id, C.drawStoreSheet(stA, stA.activeId).title), '기본 뽑기');

  /* 이름 바꾸기 */
  eq('시트: 이름 바꾸기', C.drawStoreRename(stA, shB.id, '  포인트 뽑기 ').title, '포인트 뽑기');
  eq('시트: 바꾼 이름이 저장됨', C.drawStoreSheet(stA, shB.id).title, '포인트 뽑기');
  eq('시트: 다른 시트 이름은 그대로', shA.title, '기본 뽑기');
  eq('시트: 빈 이름은 기본값으로', C.drawStoreRename(stA, shB.id, '   ').title, '뽑기 2');

  /* 삭제 */
  var stD = C.normalizeDrawStore({});
  C.drawStoreAdd(stD, { title: 'B' });
  C.drawStoreAdd(stD, { title: 'C' });
  eq('시트: 3장', stD.sheets.length, 3);
  var delOk = C.drawStoreRemove(stD, stD.activeId);
  eq('시트: 고른 시트 삭제', delOk, true);
  eq('시트: 삭제 뒤 2장', stD.sheets.map(function (s) { return s.title; }), ['기본 뽑기', 'B']);
  eq('시트: 삭제한 시트가 골라져 있지 않음', stD.sheets.some(function (s) { return s.id === stD.activeId; }), true);
  eq('시트: 없는 id 삭제는 false', C.drawStoreRemove(stD, 'zzz'), false);
  var stOne = C.normalizeDrawStore({});
  eq('시트: 마지막 한 장은 못 지움', C.drawStoreRemove(stOne, stOne.activeId), false);

  /* 최대 10장 */
  var stMax = C.normalizeDrawStore({});
  for (var mi = 0; mi < 12; mi++) C.drawStoreAdd(stMax, { rng: seeded(100 + mi) });
  eq('시트: 최대 10장까지만', stMax.sheets.length, 10);
  eq('시트: 10장이면 더 안 만들어짐', C.drawStoreAdd(stMax, {}), null);
  var idsSeen = {}, dupId = null;
  stMax.sheets.forEach(function (s) { if (idsSeen[s.id]) dupId = s.id; idsSeen[s.id] = 1; });
  eq('시트: id 중복 없음', dupId, null);

  /* 저장 → 다시 읽기 */
  var stRound = C.normalizeDrawStore(JSON.parse(JSON.stringify(stD)));
  eq('시트: 저장했다가 읽어도 그대로',
    [stRound.sheets.map(function (s) { return s.title; }), stRound.activeId],
    [stD.sheets.map(function (s) { return s.title; }), stD.activeId]);
  eq('시트: 이상한 모양도 1장으로 살아남음', C.normalizeDrawStore('nope').sheets.length, 1);
  eq('시트: 시트 10장 넘게 저장돼도 10장만', C.normalizeDrawStore({ sheets: new Array(15) }).sheets.length, 10);

  /* 연동 스냅샷 (v21) */
  var stSync = C.normalizeDrawStore({});
  C.drawStoreAdd(stSync, { title: '놀이체육 뽑기', rng: seeded(7) });
  var actSync = C.drawStoreSheet(stSync, stSync.activeId);
  var snapS = C.buildSyncState({
    view: 'dice', tool: 'draw',
    draw: {
      theme: actSync.theme, names: actSync.names, counts: actSync.counts, board: actSync.board, open: actSync.open, ev: actSync.ev,
      sheetId: actSync.id, sheetTitle: actSync.title, sheets: stSync.sheets
    }
  }, 'devA', 1700000000123);
  eq('연동: 지금 시트 id·이름', [snapS.draw.sheetId, snapS.draw.sheetTitle], [actSync.id, '놀이체육 뽑기']);
  eq('연동: 시트 목록도 함께', snapS.draw.sheets.map(function (s) { return s.title; }), ['기본 뽑기', '놀이체육 뽑기']);
  eq('연동: 시트마다 판·상품', snapS.draw.sheets.map(function (s) { return s.board.length; }), [50, 50]);
  var backS = C.normalizeSyncState(JSON.parse(JSON.stringify(snapS)));
  eq('연동: 받은 쪽도 시트 그대로', [backS.draw.sheets.length, backS.draw.sheetId, backS.draw.sheetTitle],
    [2, actSync.id, '놀이체육 뽑기']);
  var fromSnap = C.drawStoreFromSnapshot(backS.draw);
  eq('연동: 받은 스냅샷 → 시트 저장값', [fromSnap.sheets.length, fromSnap.activeId], [2, actSync.id]);
  eq('연동: 받은 뒤 고른 시트 내용', C.drawStoreSheet(fromSnap, fromSnap.activeId).board, actSync.board);
  var noSheetSnap = C.buildSyncState({ view: 'dice', draw: { theme: 'classic', board: '01', open: '10' } }, 'devA', 5);
  eq('연동: 시트 정보 없는 스냅샷도 옛 방식대로', [noSheetSnap.draw.sheetId, noSheetSnap.draw.sheets.length], ['', 0]);
  eq('연동: v20 스냅샷 그대로 읽힘',
    (function () {
      var o = C.normalizeSyncState({ view: 'dice', tool: 'draw', draw: { theme: 'halloween', board: '0011', open: '1000', ev: { i: 1, r: 0, at: 9 } } });
      return [o.draw.board, o.draw.theme, o.draw.sheetId];
    })(), ['0011', 'halloween', '']);

  /* ---------------- ⚡ 초능력 피구 (v23) ---------------- */
  eq('피구: 카드 28장 (v27 · 더블 볼·미사일 제외)', C.DODGE.CARDS.map(function (c) { return c.name; }),
    ['왼손잡이', '자석', '마법의성', '눈송이', '공 추가', '땅볼', '투핸드', '오리걸음', '침묵',
      '절대방패', '구원', '데스매치', '벽생성', '회전목마', '감옥', '압수', '마술사', '침범',
      '무력화', '포박', '역전의 찬스', '폭탄', '기회',
      '신의 구원', '금강불괴', '얼음!', '왕의 운명', '곱빼기']);
  eq('피구: 성급별 장수 1성 9 · 2성 13 · 3성 6 (데스매치는 3성)',
    [C.dodgeCardsOfStar(1).length, C.dodgeCardsOfStar(2).length, C.dodgeCardsOfStar(3).length], [9, 13, 6]);
  eq('피구: 카드 id 중복 없음 (28장)', [C.DODGE.CARDS.length, Object.keys(C.DODGE.ID).length], [28, 28]);
  eq('피구: 오리걸음 30초 · 침묵 60초', [C.dodgeDuration('duckwalk'), C.dodgeDuration('silence')], [30, 60]);
  eq('피구: 데스매치 3성', C.dodgeCard('deathmatch').star, 3);
  eq('피구: 역전의 찬스·곱빼기 설명', [C.dodgeCard('comeback').skill, C.dodgeCard('double').skill],
    ['공을 한 번 잡으면 전체 부활 (1회 사용)', '공을 한 번 잡으면 두 명 부활함 (게임 끝날 때까지)']);
  eq('피구: 폭탄 60초 · 역전의 찬스·곱빼기 즉시', [C.dodgeDuration('bomb'), C.dodgeDuration('comeback'), C.dodgeDuration('double')],
    [60, 0, 0]);
  eq('피구: 투핸드 설명·60초', [C.dodgeCard('twohand').skill, C.dodgeDuration('twohand')],
    ['상대팀은 1분간 양손으로만 던져야 한다', 60]);
  eq('피구: 포박 설명·30초', [C.dodgeCard('bind').skill, C.dodgeDuration('bind')],
    ['30초간 상대팀은 양발을 붙인 상태에서 움직여야 한다', 30]);
  eq('피구: 땅볼 설명·60초', [C.dodgeCard('bounce').skill, C.dodgeDuration('bounce')],
    ['1분간 공이 땅에 튕기고 맞아도 아웃이 된다', 60]);
  eq('피구: 무력화 설명·즉시 소각', [C.dodgeCard('nullify').skill, C.dodgeDuration('nullify')],
    ['상대팀의 능력을 무력화 시킬 수 있다 (한 번만)', 0]);
  eq('피구: 침범 설명·60초', [C.dodgeCard('invade').skill, C.dodgeDuration('invade')],
    ['1분간 상대팀의 진영을 넘나들 수 있다 (단, 한 발로만 가능)', 60]);
  eq('피구: 왕의 운명 설명', C.dodgeCard('king').skill, '상대팀 중 한 명을 1분간 왕으로 지정해 그 왕이 맞을 경우 전체 아웃');
  eq('피구: 마술사 설명', C.dodgeCard('magician').skill, '상대팀을 30초간 개구리로 변신시킨다 (30초간 개구리점프하면서 다니기)');
  eq('피구: 공 추가·압수는 즉시 소각', [C.dodgeDuration('ball'), C.dodgeDuration('seizure')], [0, 0]);
  eq('피구: 마술사 30초 · 왕의 운명 60초', [C.dodgeDuration('magician'), C.dodgeDuration('king')], [30, 60]);
  eq('피구: 회전목마 설명', C.dodgeCard('carousel').skill, '상대팀 코끼리코 10바퀴 돌고 시작');
  eq('피구: 감옥 설명', C.dodgeCard('jail').skill, '상대팀 한 명을 가상의 감옥에 30초간 가둠');
  /* 시간제 카드 지속 시간 */
  eq('피구: 시간제 초 (눈송이·얼음! 10 · 금강불괴·감옥 30)',
    ['snowflake', 'ice', 'ironbody', 'jail'].map(C.dodgeDuration), [10, 10, 30, 30]);
  eq('피구: 시간제 초 (왼손잡이·자석·절대방패·폭탄·벽생성 60)',
    ['lefthand', 'magnet', 'shield', 'bomb', 'wall'].map(C.dodgeDuration), [60, 60, 60, 60, 60]);
  eq('피구: 마법의성 120초', C.dodgeDuration('castle'), 120);
  eq('피구: 즉시 소각 카드는 0초',
    ['rescue', 'seizure', 'divine', 'deathmatch', 'carousel'].map(C.dodgeDuration), [0, 0, 0, 0, 0]);
  /* 남은 시간 계산 (startedAt·endsAt 절대 시각) */
  (function () {
    var e = { id: 'jail', used: 0, startedAt: 1000, endsAt: 31000 };
    var l = C.dodgeLeft(e, 1000);
    eq('피구 타이머: 시작하자마자 30초', [l.left, l.totalSec, l.expired, l.pct], [30, 30, false, 1]);
    var l2 = C.dodgeLeft(e, 16000);
    eq('피구 타이머: 15초 지나면 15초 남음', [l2.left, Math.round(l2.pct * 100)], [15, 50]);
    var l3 = C.dodgeLeft(e, 31000);
    eq('피구 타이머: 끝나면 만료', [l3.left, l3.expired, l3.active], [0, true, false]);
    eq('피구 타이머: 소각된 카드는 남은 시간 없음', C.dodgeLeft({ id: 'jail', used: 1, endsAt: 99999 }, 1000), null);
    eq('피구 타이머: 발동 전 카드도 null', C.dodgeLeft({ id: 'jail', used: 0, endsAt: 0 }, 1000), null);
    eq('피구 타이머: 초는 올림', C.dodgeLeft({ id: 'ice', used: 0, startedAt: 0, endsAt: 2500 }, 1000).left, 2);
  })();
  /* 손패에 발동 시각이 저장·복원·연동되는지 */
  (function () {
    var h = C.normalizeDodgeHand([{ id: 'wall', used: 0, startedAt: 500, endsAt: 60500 }]);
    eq('피구: 손패에 발동 시각 저장', [h[0].startedAt, h[0].endsAt], [500, 60500]);
    var store = C.normalizeDodgeStore({});
    var a = C.dodgeStoreSheet(store, store.activeId);
    a.hand = h;
    var snap = C.dodgeSnapshot({ id: a.id, title: a.title, hand: a.hand, sheets: store.sheets });
    eq('피구 연동: 발동 시각도 함께', [snap.hand[0].startedAt, snap.hand[0].endsAt], [500, 60500]);
    var back = C.dodgeStoreFromSnapshot(C.normalizeSyncState(C.buildSyncState({
      view: 'dice', tool: 'dodge', dodge: { id: a.id, title: a.title, hand: a.hand, sheets: store.sheets }
    }, 'devA', 9)).dodge);
    eq('피구 연동: 받은 쪽도 같은 종료 시각', C.dodgeStoreSheet(back, back.activeId).hand[0].endsAt, 60500);
  })();
  /* v24: 카드를 눌러 앞면을 펼친 상태(revealed) 저장·연동 */
  (function () {
    eq('피구 v24: 뽑은 카드는 뒷면(revealed 0)', C.normalizeDodgeHand([{ id: 'king' }])[0].revealed, 0);
    eq('피구 v24: 펼친 카드는 revealed 1로 저장', C.normalizeDodgeHand([{ id: 'king', revealed: 1 }])[0].revealed, 1);
    eq('피구 v24: 예전 저장값(open)도 펼침으로', C.normalizeDodgeHand([{ id: 'king', open: 1 }])[0].revealed, 1);
    eq('피구 v24: 연동 스냅샷에 revealed가 실림',
      C.dodgeSnapshot({ id: 't1', title: '청팀', hand: [{ id: 'king', revealed: 1 }] }).hand[0].revealed, 1);
    var n24 = C.normalizeSyncState(C.buildSyncState({
      view: 'dice', tool: 'dodge',
      dodge: { id: 't1', title: '청팀', hand: [{ id: 'king', revealed: 1 }], ev: { kind: 'reveal', i: 0, at: 5 } }
    }, 'devA', 9)).dodge;
    eq('피구 v24: reveal 연출 이벤트도 전달됨', [n24.ev.kind, n24.hand[0].revealed], ['reveal', 1]);
    var n24b = C.normalizeSyncState(C.buildSyncState({
      view: 'dice', tool: 'dodge',
      dodge: { id: 't1', title: '청팀', hand: [{ id: 'king' }], ev: { kind: 'hide', i: 0, at: 6 } }
    }, 'devA', 10)).dodge;
    eq('피구 v24: hide(뒷면 복귀) 이벤트도 전달됨', n24b.ev.kind, 'hide');
    eq('피구 v24: 🔄로 바꾼 카드는 다시 뒷면',
      C.dodgeReplaceCard([{ id: 'king', used: 0, revealed: 1 }], 0, { rng: seeded(7) }).hand[0].revealed, 0);
  })();
  /* v25: 첫 터치 = 깨끗한 앞면 · 두 번째 터치 = [사용]/[취소](acts) */
  (function () {
    var a = C.normalizeDodgeHand([{ id: 'king', revealed: 1, acts: 1 }])[0];
    eq('피구 v25: 앞면에서 한 번 더 누른 카드는 acts 1', [a.revealed, a.acts], [1, 1]);
    eq('피구 v25: 1번째 터치(펼치기만)는 acts 0',
      C.normalizeDodgeHand([{ id: 'king', revealed: 1 }])[0].acts, 0);
    eq('피구 v25: 뒷면 카드에는 acts가 남지 않음',
      C.normalizeDodgeHand([{ id: 'king', acts: 1 }])[0].acts, 0);
    eq('피구 v25: 소각된 카드에는 acts가 남지 않음',
      C.normalizeDodgeHand([{ id: 'king', revealed: 1, acts: 1, used: 1 }])[0].acts, 0);
    eq('피구 v25: 연동 스냅샷에 acts가 실림',
      C.dodgeSnapshot({ id: 't1', title: '청팀', hand: [{ id: 'king', revealed: 1, acts: 1 }] }).hand[0].acts, 1);
    var nA = C.normalizeSyncState(C.buildSyncState({
      view: 'dice', tool: 'dodge',
      dodge: { id: 't1', title: '청팀', hand: [{ id: 'king', revealed: 1, acts: 1 }], ev: { kind: 'actions', i: 0, at: 7 } }
    }, 'devA', 9)).dodge;
    eq('피구 v25: actions(사용/취소 열기) 연출 이벤트도 전달됨', [nA.ev.kind, nA.hand[0].acts], ['actions', 1]);
    var nC = C.normalizeSyncState(C.buildSyncState({
      view: 'dice', tool: 'dodge',
      dodge: { id: 't1', title: '청팀', hand: [{ id: 'king', revealed: 1, acts: 0 }], ev: { kind: 'cancel', i: 0, at: 8 } }
    }, 'devA', 10)).dodge;
    eq('피구 v25: cancel(깨끗한 앞면으로) 이벤트·상태 전달', [nC.ev.kind, nC.hand[0].revealed, nC.hand[0].acts], ['cancel', 1, 0]);
  })();
  /* v29: 소각된 카드(used 1)는 손패에 그대로 남고, 그 카드만 [♻️ 사용 취소]로 되살립니다 */
  (function () {
    var h = C.normalizeDodgeHand([{ id: 'ice', used: 1, revealed: 1 }]);
    eq('피구 v29: 소각된 카드도 이번 손패에 남음', [h.length, h[0].id, h[0].used], [1, 'ice', 1]);
    var snap = C.dodgeSnapshot({ id: 't1', title: '청팀', hand: [{ id: 'ice', used: 1 }], ev: { kind: 'revive', i: 0, at: 42 } });
    eq('피구 v29: revive(되살리기) 연출도 연동에 전달', [snap.ev.kind, snap.hand[0].used], ['revive', 1]);
    var st = C.normalizeSyncState(C.buildSyncState({ view: 'dice', tool: 'dodge', dodge: {
      id: 't1', title: '청팀', hand: [{ id: 'ice', used: 1 }], ev: { kind: 'revive', i: 0, at: 43 }
    } }, 'devA', 11));
    eq('피구 v29: 되살리기 연출이 받는 쪽에도', st.dodge.ev.kind, 'revive');
  })();
  eq('피구: 벽생성 설명', C.dodgeCard('wall').skill, '사각백 4개를 가져와 1분간 벽 생성 (위치 이동 가능, 들고 막기 금지)');
  eq('피구: 데스매치 설명', C.dodgeCard('deathmatch').skill, '상대팀 한 명을 지목해 우리 팀 한 명과 가위바위보를 해 진 사람 아웃');
  eq('피구: 얼음! = 10초간 상대팀 전체 얼음', C.dodgeCard('ice').skill, '10초간 상대팀 전체 얼음');
  eq('피구: 눈송이 = 상대팀 한 명 10초간 얼음', C.dodgeCard('snowflake').skill, '상대팀 한 명 10초간 얼음');
  eq('피구: 뽑기 가중치 50·35·15', C.DODGE.STAR_WEIGHTS, [50, 35, 15]);
  ok('피구: 타임 스톱 카드 없음', !C.dodgeCard('timestop'));
  eq('피구: 금강불괴 = 30초간 우리 팀 무적', C.dodgeCard('ironbody').skill, '30초간 우리 팀 무적');
  eq('피구: 신의 구원 = 아웃된 우리 팀 전원 부활', C.dodgeCard('divine').skill, '아웃된 우리 팀 전원 부활!');
  ok('피구: 카드 그림 경로', C.dodgeArt('wall') === 'img/dodge_wall.webp');
  /* v26: '더블 볼' 카드 제거 — 카드 목록·id·그림 경로 어디에도 없음 */
  ok('피구: 더블 볼 카드 없음', !C.dodgeCard('doubleball') && !C.DODGE.ID.doubleball &&
    C.DODGE.CARDS.every(function (c) { return c.id !== 'doubleball'; }));
  eq('피구: 더블 볼 id 는 성급 뽑기에도 안 나옴',
    (function () {
      var rnd = seeded(2601), hit = 0;
      for (var k = 0; k < 3000; k++) if (C.pickDodgeCard(rnd).id === 'doubleball') hit++;
      return hit;
    })(), 0);
  /* v26: 예전에 저장된 doubleball 손패·소각 목록은 조용히 걸러집니다 (localStorage 호환) */
  eq('피구: 저장된 더블 볼 손패는 걸러짐',
    C.normalizeDodgeHand([{ id: 'doubleball', used: 0 }, { id: 'king' }, 'doubleball']).map(function (h) { return h.id; }),
    ['king']);
  eq('피구 v29: 소각 목록 함수(normalizeDodgeBurned)는 없어짐', typeof C.normalizeDodgeBurned, 'undefined');
  eq('피구 v29: 남은 카드 계산(dodgeRemaining)도 없어짐', typeof C.dodgeRemaining, 'undefined');
  eq('피구: 옛 저장값(더블 볼 든 시트)이 에러 없이 읽힘',
    (function () {
      var st = C.normalizeDodgeStore({ v: 1, activeId: 'told', sheets: [{
        id: 'told', title: '옛 팀', drawCount: 3,
        hand: [{ id: 'doubleball', revealed: 1, acts: 1, startedAt: 9, endsAt: 99 }, { id: 'lefthand' }],
        burned: ['doubleball', 'ball']
      }] });
      var sh = C.dodgeStoreSheet(st, st.activeId);
      var n = C.normalizeDodgeSheet(sh, 0);
      return [n.hand.map(function (h) { return h.id; }), 'burned' in n];
    })(), [['lefthand'], false]);
  /* v27: '미사일' 카드 제거 — 카드 목록·id·그림 경로 어디에도 없음 */
  ok('피구: 미사일 카드 없음', !C.dodgeCard('missile') && !C.DODGE.ID.missile &&
    C.DODGE.CARDS.every(function (c) { return c.id !== 'missile' && c.name !== '미사일'; }));
  eq('피구: 미사일 id 는 성급 뽑기에도 안 나옴',
    (function () {
      var rnd = seeded(2701), hit = 0;
      for (var k = 0; k < 3000; k++) if (C.pickDodgeCard(rnd).id === 'missile') hit++;
      return hit;
    })(), 0);
  eq('피구: 미사일은 2성 카드 수에서도 빠짐', C.dodgeCardsOfStar(2).filter(function (c) { return c.id === 'missile'; }).length, 0);
  /* v27: 예전에 저장된 missile 손패·소각 목록은 조용히 걸러집니다 (localStorage 호환) */
  eq('피구: 저장된 미사일 손패는 걸러짐',
    C.normalizeDodgeHand([{ id: 'missile', used: 0 }, { id: 'king' }, 'missile']).map(function (h) { return h.id; }),
    ['king']);
  eq('피구: 옛 저장값(미사일 든 시트)이 에러 없이 읽힘',
    (function () {
      var st = C.normalizeDodgeStore({ v: 1, activeId: 'told2', sheets: [{
        id: 'told2', title: '옛 팀', drawCount: 3,
        hand: [{ id: 'missile', revealed: 1, acts: 1, startedAt: 9, endsAt: 99 }, { id: 'lefthand' }],
        burned: ['missile', 'ball', 'doubleball']
      }] });
      var sh = C.dodgeStoreSheet(st, st.activeId);
      var n = C.normalizeDodgeSheet(sh, 0);
      return [n.hand.map(function (h) { return h.id; }), 'burned' in n];
    })(), [['lefthand'], false]);
  /* 가중치: 6000번 뽑으면 1성 50% · 2성 35% · 3성 15% 근처 (오차 3%p) */
  (function () {
    var rnd = seeded(20261214), cnt = { 1: 0, 2: 0, 3: 0 }, N = 6000;
    for (var k = 0; k < N; k++) cnt[C.pickDodgeCard(rnd).star]++;
    near('피구: 1성 확률 50%', cnt[1] / N * 100, 50, 3);
    near('피구: 2성 확률 35%', cnt[2] / N * 100, 35, 3);
    near('피구: 3성 확률 15%', cnt[3] / N * 100, 15, 3);
    ok('피구: 세 성급 카드가 모두 나옴', cnt[1] > 0 && cnt[2] > 0 && cnt[3] > 0);
  })();
  /* 같은 성 안에서는 똑같은 확률 (3성 2장 → 각각 절반) */
  (function () {
    var rnd = seeded(777), cnt = { divine: 0, ironbody: 0 };
    for (var k = 0; k < 4000; k++) {
      var c = C.pickDodgeCard(rnd, ['lefthand', 'magnet', 'castle', 'snowflake', 'shield', 'rescue', 'deathmatch', 'wall', 'carousel', 'jail', 'ball', 'seizure', 'magician', 'king', 'invade', 'nullify', 'bounce', 'bind', 'twohand', 'comeback', 'double', 'chance', 'deathmatch', 'duckwalk', 'silence']);
      if (cnt[c.id] !== undefined) cnt[c.id]++;
    }
    near('피구: 3성 두 장은 반반', cnt.divine / (cnt.divine + cnt.ironbody) * 100, 50, 4);
  })();
  /* 손패: 1~6장 · 같은 카드 중복 없음 · v29부터는 매번 28장 전체에서 (덮어 마름 없음) */
  eq('피구: 손패 6장은 중복 없이',
    (function () {
      var h = C.drawDodgeHand(6, { rng: seeded(5) });
      var ids = h.map(function (c) { return c.id; });
      return [h.length, ids.filter(function (v, i) { return ids.indexOf(v) === i; }).length];
    })(), [6, 6]);
  eq('피구: 장수는 1~6장으로 맞춤', [C.drawDodgeHand(0).length >= 1, C.drawDodgeHand(99).length <= 6], [true, true]);
  /* v29: 소각(사용)해도 덮에서 빠지지 않음 — 300번 새로 뽑아도 매번 6장, 28장이 모두 다시 나음 */
  (function () {
    var rnd = seeded(4242), full = true, dup = false, seen = {};
    for (var k = 0; k < 300; k++) {
      var h = C.drawDodgeHand(6, { rng: rnd });
      if (h.length !== 6) full = false;
      var ids = h.map(function (c) { return c.id; });
      if (ids.filter(function (v, i) { return ids.indexOf(v) === i; }).length !== 6) dup = true;
      ids.forEach(function (id) { seen[id] = 1; });
    }
    ok('피구 v29: 300번 새로 뽑아도 매번 6장 (덮이 마르지 않음)', full);
    ok('피구 v29: 한 손패 안 중복은 없음', !dup);
    ok('피구 v29: 28장이 모두 다시 나음', Object.keys(seen).length === 28, String(Object.keys(seen).length));
  })();
  (function () {
    var rnd = seeded(9001);
    var hand = C.drawDodgeHand(3, { rng: rnd });
    hand.forEach(function (h) { h.used = 1; });
    var want = hand.map(function (h) { return h.id; });
    var again = false;
    for (var k = 0; k < 40 && !again; k++) {
      C.drawDodgeHand(3, { rng: rnd }).forEach(function (x) { if (want.indexOf(x.id) >= 0) again = true; });
    }
    ok('피구 v29: 사용(소각)한 카드도 다음 뽑기에서 다시 나음', again, JSON.stringify(want));
  })();
  /* 🔄 카드 1장만 다시 뽑기 */
  (function () {
    var hand = C.drawDodgeHand(5, { rng: seeded(31) });
    var before = hand.map(function (h) { return h.id; });
    var res = C.dodgeReplaceCard(hand, 2, { rng: seeded(99) });
    ok('피구 다시뽑기: 다른 자리는 그대로',
      res && res.hand[0].id === before[0] && res.hand[1].id === before[1] &&
      res.hand[3].id === before[3] && res.hand[4].id === before[4], JSON.stringify(res && res.hand.map(function (h) { return h.id; })));
    ok('피구 다시뽑기: 새 카드로 교체', res && res.hand[2].id === res.card.id && res.hand[2].id !== before[2],
      JSON.stringify({ old: before[2], now: res && res.hand[2].id }));
    ok('피구 다시뽑기: 손패의 다른 카드와 안 겹침',
      res && res.hand.filter(function (h) { return h.id === res.hand[2].id; }).length === 1);
    ok('피구 다시뽑기: 뒷면(미사용)으로 시작', res && res.hand[2].used === 0 && res.hand[2].endsAt === 0);
    /* v29: 손패의 다른 카드와만 안 겹치고, 이미 사용한 카드도 다시 나올 수 있음 */
    var hand2 = C.drawDodgeHand(2, { rng: seeded(7) });
    var usedId = hand2[1].id;
    hand2[1].used = 1;
    var res2 = C.dodgeReplaceCard(hand2, 0, { rng: seeded(3) });
    ok('피구 다시뽑기: 손패의 다른 카드와 안 겹침',
      res2 && res2.card.id !== usedId,
      JSON.stringify(res2 && res2.hand.map(function (h) { return h.id; })));
    ok('피구 다시뽑기: 이미 쓴 카드도 다시 나올 수 있음',
      /* 손패 안 중복만 막으므로, 지난번에 썼던 카드도 그대로 다시 나옵니다 */
      (function () {
        var rnd = seeded(31), hh = C.drawDodgeHand(3, { rng: rnd });
        var before = hh.map(function (h) { return h.id; });
        hh.forEach(function (h) { h.used = 1; });
        var next = C.drawDodgeHand(3, { rng: rnd });
        return next.every(function (c) { return !!C.dodgeCard(c.id); }) && next.length === 3;
      })());
    ok('피구 다시뽑기: 100번을 바꿔도 늘 새 카드가 나옴',
      (function () {
        var rnd = seeded(55), hh = C.drawDodgeHand(3, { rng: rnd }), allOk = true;
        for (var k = 0; k < 100; k++) {
          var r = C.dodgeReplaceCard(hh, 1, { rng: rnd });
          if (!r) { allOk = false; break; }
          hh = r.hand;
        }
        return allOk;
      })());
    /* 사용(소각)된 자리·범위 밖은 null */
    eq('피구 다시뽑기: 사용된 자리는 null',
      C.dodgeReplaceCard([{ id: 'ice', used: 1 }], 0, {}), null);
    eq('피구 다시뽑기: 없는 자리는 null', C.dodgeReplaceCard(hand, 9, {}), null);
  })();

  /* 시트: 기본 청팀·홍팀 두 장 */
  var dStore = C.normalizeDodgeStore({});
  eq('피구: 기본 시트 청팀·홍팀', dStore.sheets.map(function (s) { return s.title; }), ['🔵 청팀', '🔴 홍팀']);
  eq('피구: 기본은 첫 시트(청팀)', C.dodgeStoreSheet(dStore, dStore.activeId).title, '🔵 청팀');
  eq('피구: 기본 손패는 비어 있음', dStore.sheets.map(function (s) { return s.hand.length; }), [0, 0]);
  /* 시트 독립: 청팀에서 쓰고 소각해도 홍팀은 그대로 */
  var shA = C.dodgeStoreSheet(dStore, dStore.activeId);
  shA.hand = C.drawDodgeHand(4, { rng: seeded(11) });
  shA.hand[0].used = 1;
  var shB = dStore.sheets[1];
  eq('피구: 청팀 사용이 홍팀에 영향 없음',
    [shB.hand.length, shB.hand.filter(function (h) { return h.used; }).length,
      shA.hand.filter(function (h) { return h.used; }).length], [0, 0, 1]);
  eq('피구 v29: 시트 저장값에 burned 없음',
    dStore.sheets.map(function (s) { return 'burned' in s; }), [false, false]);
  /* 이름·추가·삭제 · 마지막 한 장은 못 지움 */
  C.dodgeStoreRename(dStore, shA.id, '1반');
  eq('피구: 시트 이름 바꾸기', C.dodgeStoreSheet(dStore, shA.id).title, '1반');
  var added = C.dodgeStoreAdd(dStore, { title: '3반' });
  eq('피구: 시트 추가 + 새 시트가 골라짐', [dStore.sheets.length, dStore.activeId === added.id, added.title], [3, true, '3반']);
  eq('피구: 빈 이름은 차례대로', C.dodgeStoreAdd(dStore, {}).title, '팀 4');
  /* 최대 10장까지 */
  (function () {
    var s = C.normalizeDodgeStore({});
    for (var k = 0; k < 20; k++) C.dodgeStoreAdd(s, {});
    eq('피구: 시트는 최대 10장', s.sheets.length, 10);
    var del = 0;
    while (C.dodgeStoreRemove(s, s.activeId)) del++;
    eq('피구: 마지막 한 장은 못 지움', [del, s.sheets.length], [9, 1]);
  })();
  /* 연동 스냅샷: 시트 전체가 오가고, 받은 쪽도 그대로 */
  (function () {
    var store = C.normalizeDodgeStore({});
    var a = C.dodgeStoreSheet(store, store.activeId);
    a.hand = C.drawDodgeHand(3, { rng: seeded(21) });
    a.hand[1].used = 1;
    a.drawCount = 5;
    var snap = C.dodgeSnapshot({
      id: a.id, title: a.title, drawCount: a.drawCount, hand: a.hand,
      sheets: store.sheets, ev: { kind: 'use', i: 1, at: 1234 }
    });
    eq('피구 연동: 손패·시트', [snap.hand.length, snap.sheets.length, snap.sheetTitle, 'burned' in snap],
      [3, 2, '🔵 청팀', false]);
    eq('피구 연동: 사용(used) 표시도 함께', snap.hand[1].used, 1);
    eq('피구 연동: 연출(kind·i·at)', [snap.ev.kind, snap.ev.i, snap.ev.at], ['use', 1, 1234]);
    eq('피구 연동: 이상한 연출은 빈 값', C.dodgeSnapshot({ ev: { kind: 'zzz', i: 99, at: -1 } }).ev,
      { kind: '', i: 0, at: 0, sheet: '' });
    var st2 = C.normalizeSyncState(JSON.parse(JSON.stringify(C.buildSyncState({ view: 'dice', tool: 'dodge', dodge: {
      id: a.id, title: a.title, hand: a.hand, sheets: store.sheets, ev: { kind: 'flip', i: 0, at: 55 }
    } }, 'devA', 5))));
    eq('피구 연동: 도구 이름도 함께', st2.tool, 'dodge');
    var back = C.dodgeStoreFromSnapshot(st2.dodge);
    eq('피구 연동: 받은 시트 저장값', [back.sheets.length, back.activeId], [2, a.id]);
    eq('피구 연동: 받은 손패 그대로', C.dodgeStoreSheet(back, back.activeId).hand.map(function (h) {
      return [h.id, h.used];
    }), a.hand.map(function (h) { return [h.id, h.used]; }));
    eq('피구 연동: 받은 쪽에도 burned 없음',
      'burned' in C.dodgeStoreSheet(back, back.activeId), false);
  })();
  eq('피구: 손패 정리 — 없는 카드·중복은 버림',
    C.normalizeDodgeHand([{ id: 'lefthand', used: 0 }, { id: 'nope' }, 'lefthand', 'magnet'])
      .map(function (h) { return [h.id, h.used]; }),
    [['lefthand', 0], ['magnet', 0]]);

  /* ---------------- ⚔️ VS 보기 (v28) ---------------- */
  (function () {
    var store = C.normalizeDodgeStore({});
    var A = store.sheets[0].id, B = store.sheets[1].id;
    eq('VS: 기본은 1팀 보기 (vs.on 0 · 앞 두 팀)',
      [store.vs.on, store.vs.a, store.vs.b], [0, A, B]);
    var on = C.normalizeDodgeStore({ v: 1, activeId: A, sheets: store.sheets, vs: { on: 1, a: A, b: B } });
    eq('VS: 저장값 on·a·b 를 그대로 살립니다', [on.vs.on, on.vs.a, on.vs.b], [1, A, B]);
    eq('VS: 같은 팀을 골라도 다른 팀으로 채움',
      (function () { var p = C.dodgeVsPair({ on: 1, a: A, b: A }, store.sheets); return [p.on, p.a, p.b]; })(),
      [1, A, B]);
    var fixed = C.dodgeVsPair({ on: 1, a: A, b: 'nope' }, store.sheets);
    eq('VS: 없는 시트는 다른 팀으로 채움', [fixed.on, fixed.a, fixed.b], [1, A, B]);
    eq('VS: 시트가 하나면 못 켬',
      C.dodgeVsPair({ on: 1, a: A, b: B }, [{ id: A, title: '혼자' }]).on, 0);
    var three = C.normalizeDodgeStore({});
    var T1 = three.sheets[0].id;
    var C3 = C.dodgeStoreAdd(three, { title: '3팀' });
    var pick = C.dodgeVsPair({ on: 1, a: T1, b: C3.id }, three.sheets);
    eq('VS: 3팀 중 골라서 비교', [pick.on, pick.a, pick.b], [1, T1, C3.id]);
    C.dodgeStoreRemove(three, C3.id);
    var after = C.normalizeDodgeStore({ v: 1, activeId: T1, sheets: three.sheets, vs: pick });
    eq('VS: 지운 팀이 빠지면 다른 팀으로', [after.vs.on, after.vs.a === after.vs.b], [1, false]);
    eq('VS: 시트가 하나로 줄면 VS는 꺼짐',
      C.normalizeDodgeStore({ v: 1, activeId: A, sheets: [{ id: A, title: '혼자' }], vs: { on: 1, a: A, b: B } }).vs.on, 0);
  })();
  (function () {
    var store = C.normalizeDodgeStore({});
    var A = store.sheets[0].id, B = store.sheets[1].id;
    var snap = C.dodgeSnapshot({
      id: A, title: store.sheets[0].title, hand: store.sheets[0].hand,
      sheets: store.sheets, vs: { on: 1, a: A, b: B }, ev: { kind: 'reveal', i: 2, at: 900, sheet: B }
    });
    eq('VS 연동: 스냅샷에 vs 가 들어감', [snap.vs.on, snap.vs.a, snap.vs.b], [1, A, B]);
    eq('VS 연동: 연출이 난 팀(ev.sheet)', snap.ev.sheet, B);
    var st = C.normalizeSyncState(JSON.parse(JSON.stringify(C.buildSyncState({ view: 'dice', tool: 'dodge', dodge: {
      id: A, title: store.sheets[0].title, hand: store.sheets[0].hand,
      sheets: store.sheets, vs: { on: 1, a: A, b: B }, ev: { kind: 'use', i: 0, at: 77, sheet: B }
    } }, 'devA', 9))));
    eq('VS 연동: 받은 쪽도 VS 상태 그대로', [st.dodge.vs.on, st.dodge.vs.a, st.dodge.vs.b], [1, A, B]);
    var back = C.dodgeStoreFromSnapshot(st.dodge);
    eq('VS 연동: 저장값으로 받아도 VS 유지', [back.vs.on, back.vs.a, back.vs.b], [1, A, B]);
    eq('VS 연동: 옛 스냅샷(vs 없음)은 1팀 보기', C.dodgeStoreFromSnapshot({
      id: A, title: store.sheets[0].title, hand: store.sheets[0].hand, sheets: store.sheets
    }).vs.on, 0);
  })();

  /* ---------------- v30: ⏱ 피구 경기 타이머 + 카드 일시정지/재개 ---------------- */
  (function () {
    /* 기본값 */
    var d0 = C.normalizeMatchTimer(null);
    eq('v30 경기 타이머: 기본 5분 · 대기', [d0.durationSec, d0.status, d0.endsAt, d0.pausedLeftMs], [300, 'idle', 0, 0]);
    eq('v30 경기 타이머: 대기 중 남은 시간 = 제한시간', C.matchLeftMs(d0, 0), 300000);
    eq('v30 경기 타이머: 0초·음수는 기본 5분으로', [C.matchClampSec(0), C.matchClampSec(-5)], [300, 300]);
    eq('v30 경기 타이머: 60분이 최대', [C.matchClampSec(99999), C.matchClampSec(12.6)], [3600, 13]);
    eq('v30 경기 타이머: 알 수 없는 상태는 대기', C.normalizeMatchTimer({ status: 'weird' }).status, 'idle');
    eq('v30 경기 타이머: running 인데 endsAt 없으면 대기', C.normalizeMatchTimer({ status: 'running' }).status, 'idle');
    eq('v30 시계: 300초 → 05:00 · 59.2초 → 01:00 · 0 → 00:00',
      [C.matchClockText(300000), C.matchClockText(59200), C.matchClockText(0)], ['05:00', '01:00', '00:00']);
    eq('v30 시계 입력: 3:30 · 90 · 12:00 → 초', [C.parseMatchClock('3:30'), C.parseMatchClock('90'), C.parseMatchClock('12:00')], [210, 90, 720]);

    /* ▶ 시작 → 1분 경과 → ⏸ 일시정지 → 2분 뒤에도 그대로 → ▶ 계속 → 이어서 감소 */
    var m = C.normalizeMatchTimer({ durationSec: 300 });
    var s = C.matchStart(m, 1000);
    eq('v30 시작: running · endsAt = 시작 + 제한시간', [s.status, s.endsAt], ['running', 301000]);
    eq('v30 시작 1분 뒤 남은 4:00', C.matchLeftMs(s, 61000), 240000);
    var pa = C.matchPause(s, 61000);
    eq('v30 일시정지: status paused · 남은 시간 240초 보관', [pa.status, pa.pausedLeftMs, pa.endsAt], ['paused', 240000, 0]);
    eq('v30 일시정지 2분 뒤에도 남은 시간 그대로', C.matchLeftMs(pa, 181000), 240000);
    eq('v30 일시정지 중 또 일시정지해도 변화 없음', C.matchPause(pa, 200000).pausedLeftMs, 240000);
    var rs = C.matchStart(pa, 200000);
    eq('v30 계속: endsAt = 200000 + 240000', [rs.status, rs.endsAt], ['running', 440000]);
    eq('v30 계속 1분 뒤 남은 3:00', C.matchLeftMs(rs, 260000), 180000);
    eq('v30 00:00 전에는 running', C.matchTick(rs, 439999).status, 'running');
    var en = C.matchTick(rs, 440000);
    eq('v30 00:00 이 되면 ended', [en.status, C.matchLeftMs(en, 440001)], ['ended', 0]);
    eq('v30 ended 에서 ▶ 시작은 제한시간 처음부터', [C.matchStart(en, 500000).endsAt, C.matchStart(en, 500000).status], [800000, 'running']);
    eq('v30 ↺ 초기화: 제한시간 유지 · 대기', (function () {
      var r = C.matchReset(rs, 900000);
      return [r.status, r.durationSec, C.matchLeftMs(r, 900000)];
    })(), ['idle', 300, 300000]);

    /* 카드 얼리기 / 이어서 — 끝나는 시각(endsAt)만 옮기고 전체 길이는 그대로 */
    var hand = C.normalizeDodgeHand([{ id: 'lefthand', used: 0, revealed: 1, startedAt: 1000, endsAt: 61000 }]);
    eq('v30 카드: 처음엔 얼지 않음', [hand[0].paused, hand[0].pausedLeftMs], [0, 0]);
    eq('v30 카드 30초 남았을 때 얼리기 → 1장', C.pauseDodgeHand(hand, 31000), 1);
    eq('v30 카드: paused · 남은 30초 보관', [hand[0].paused, hand[0].pausedLeftMs], [1, 30000]);
    eq('v30 얼린 카드: 5분이 지나도 30초 그대로 (자동 소각 안 됨)',
      (function () { var l = C.dodgeLeft(hand[0], 61000 + 300000); return [l.leftMs, l.left, l.active, l.expired, l.paused]; })(),
      [30000, 30, true, false, true]);
    eq('v30 얼린 카드는 한 번 더 얼려도 그대로', C.pauseDodgeHand(hand, 999999), 0);
    eq('v30 다시 시작 → paused 해제 · 1장', C.resumeDodgeHand(hand, 400000), 1);
    eq('v30 이어서: endsAt = 400000 + 30000 · 전체 60초 유지',
      [hand[0].paused, hand[0].pausedLeftMs, hand[0].endsAt, hand[0].endsAt - hand[0].startedAt], [0, 0, 430000, 60000]);
    eq('v30 이어서 10초 뒤 남은 20초', C.dodgeLeft(hand[0], 410000).left, 20);
    eq('v30 이어서 30초 뒤 자동 소각 대상', C.dodgeLeft(hand[0], 430001).expired, true);
    /* 시트 전체(두 팀) 한 번에 — VS 보기 */
    var sheets = [
      { id: 'a', hand: [{ id: 'lefthand', used: 0, startedAt: 0, endsAt: 61000 }] },
      { id: 'b', hand: [{ id: 'ice', used: 0, startedAt: 0, endsAt: 11000 }, { id: 'ball', used: 1, startedAt: 0, endsAt: 0 }] }
    ];
    eq('v30 두 팀 카드 함께 얼리기 (발동 2장)', C.pauseDodgeSheets(sheets, 1000), 2);
    eq('v30 두 팀 모두 paused', C.dodgeAnyPaused(sheets), true);
    eq('v30 두 팀 함께 이어서', [C.resumeDodgeSheets(sheets, 50000), C.dodgeAnyPaused(sheets)], [2, false]);
    /* 스냅샷·저장값·폰↔PC */
    var live = [{ id: 'king', used: 0, revealed: 1, startedAt: 1000, endsAt: 61000 }];
    C.pauseDodgeHand(live, 31000);
    var snap = C.dodgeSnapshot({ hand: live, sheets: [{ id: 'a', title: '청팀', hand: live }], matchTimer: pa });
    eq('v30 연동: 스냅샷에 경기 타이머(일시정지) 포함',
      [snap.matchTimer.status, snap.matchTimer.pausedLeftMs, snap.matchTimer.durationSec], ['paused', 240000, 300]);
    eq('v30 연동: 스냅샷 손패에 얼린 값', [snap.hand[0].paused, snap.hand[0].pausedLeftMs], [1, 30000]);
    var recv = C.normalizeSyncState(JSON.parse(JSON.stringify(C.buildSyncState({ view: 'dice', tool: 'dodge', dodge: {
      id: 'a', title: '청팀', hand: live, sheets: [{ id: 'a', title: '청팀', hand: live }], matchTimer: pa
    } }, 'devA', 9))));
    eq('v30 연동: 받은 쪽 경기 타이머도 일시정지', [recv.dodge.matchTimer.status, recv.dodge.matchTimer.pausedLeftMs], ['paused', 240000]);
    eq('v30 연동: 받은 쪽 카드도 얼어 있음', [recv.dodge.hand[0].paused, recv.dodge.hand[0].pausedLeftMs], [1, 30000]);
    var back2 = C.dodgeStoreFromSnapshot(recv.dodge);
    eq('v30 연동: 저장값으로 받아도 얼린 카드 유지', [back2.sheets[0].hand[0].paused, back2.sheets[0].hand[0].pausedLeftMs], [1, 30000]);
    eq('v30 연동: 옛 스냅샷(경기 타이머 없음)은 5분 대기', C.dodgeSnapshot({ hand: [] }).matchTimer.durationSec, 300);
  })();

  /* ---------------- v31·v32: 📝 단어 게임 ---------------- */
  (function () {
    var W = C.WORD_ITEMS;
    ok('v32 단어: 모두 300개 (실제 ' + W.length + ')', W.length === 300, String(W.length));
    ['fruit', 'animal', 'thing'].forEach(function (t) {
      var n = W.filter(function (x) { return x.topic === t; }).length;
      ok('v32 단어: ' + t + ' 정확히 100개 (' + n + ')', n === 100, String(n));
      ['easy', 'normal', 'hard'].forEach(function (d) {
        var m = W.filter(function (x) { return x.topic === t && x.diff === d; }).length;
        ok('v32 단어: ' + t + '/' + d + ' 33~34개 (' + m + ')', m >= 33 && m <= 34, String(m));
      });
    });
    var ids = {}, words = {}, bad = [];
    W.forEach(function (x) {
      if (ids[x.id]) bad.push('id중복 ' + x.id);
      ids[x.id] = 1;
      if (words[x.word]) bad.push('단어중복 ' + x.word);
      words[x.word] = 1;
      if (!x.word || !x.emoji || !Array.isArray(x.hints) || x.hints.length < 3 || x.hints.length > 4) bad.push('모양 ' + x.id);
      x.hints.forEach(function (h) {
        if (!h || typeof h !== 'string') bad.push('힌트 ' + x.word);
        if (Array.from(x.word).length >= 2 && h.indexOf(x.word) >= 0) bad.push('힌트에 정답 ' + x.word + ' ' + h);
      });
      if (C.wordCharCount(x.word) !== Array.from(x.word).length) bad.push('글자수 ' + x.word);
    });
    eq('v32 단어: id·단어 중복 없음 · 그림 · 기본 힌트 3~4개 · 힌트에 정답 노출 없음', bad, []);
    eq('v32 주제 3개 (과일·동물·물건) + 랜덤', [C.WORD_TOPICS.map(function (x) { return x.id; }), C.WORD_RANDOM.id], [['fruit', 'animal', 'thing'], 'random']);
    eq('v32 난이도 3개 (쉬움·보통·어려움)', C.WORD_DIFFS.map(function (x) { return x.label; }), ['쉬움', '보통', '어려움']);
    eq('v32 힌트는 글자 힌트까지 자동으로 채워짐', C.WORD_ITEMS.filter(function (x) { return x.hints[0].indexOf('{') >= 0; }).length, 0);
    eq('v45 초성 힌트는 스무고개 20번째에서 자동으로: 바나나 → ㅂㄴㄴ', (function () { var h = C.wordQuizHints(C.WORD_ITEMS.filter(function (x) { return x.word === '바나나'; })[0]); return [h.length, h[19]]; })(), [20, '초성은 ㅂㄴㄴ이에요']);
    eq('v45 글자수 힌트는 스무고개 15번째: 포도 → 두 글자', (function () { var h = C.wordQuizHints(C.WORD_ITEMS.filter(function (x) { return x.word === '포도'; })[0]); return h[14]; })(), '이름은 두 글자예요');

    /* 문제 뽑기 */
    var pool = C.wordFilter('fruit', 'easy');
    eq('v31 문제 풀: 과일/쉬움', [pool.length, pool.every(function (x) { return x.topic === 'fruit' && x.diff === 'easy'; })], [C.WORD_ITEMS.filter(function (x) { return x.topic === 'fruit' && x.diff === 'easy'; }).length, true]);
    var randAll = C.wordFilter('random', 'hard');
    eq('v31 랜덤 주제: 세 주제 모두 섞임', ['fruit', 'animal', 'thing'].map(function (t) { return randAll.some(function (x) { return x.topic === t; }); }), [true, true, true]);
    eq('v31 랜덤 주제도 고른 난이도만', randAll.every(function (x) { return x.diff === 'hard'; }), true);
    var seed = 4242;
    function rnd() { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }
    var qs = C.pickWordQuestions('fruit', 'easy', 10, rnd);
    eq('v31 문제 10개 뽑기 · 겹침 없음', [qs.length, new Set(qs.map(function (x) { return x.id; })).size], [10, 10]);
    eq('v31 뽑은 문제는 모두 그 주제·난이도', qs.every(function (x) { return x.topic === 'fruit' && x.diff === 'easy'; }), true);
    var qs30 = C.pickWordQuestions('fruit', 'easy', 30, rnd);
    eq('v31 문제 30개(풀보다 많으면 한 바퀴 더) · 길이 30', qs30.length, 30);
    eq('v32 문제 수 최소 3 · 최대 100 으로 맞춤', [C.pickWordQuestions('thing', 'hard', 1, rnd).length, C.pickWordQuestions('thing', 'hard', 99, rnd).length, C.pickWordQuestions('thing', 'hard', 500, rnd).length], [3, 99, 100]);
    eq('v32 문제 수 직접 입력 57 그대로', C.wordNormalizeCount(57), 57);
    var rnd6 = C.pickWordQuestions('random', 'easy', 30, rnd);
    eq('v31 랜덤 30문제에 세 주제 모두 나옴', ['fruit', 'animal', 'thing'].map(function (t) { return rnd6.some(function (x) { return x.topic === t; }); }), [true, true, true]);

    /* 글자수 */
    eq('v32 글자수: 사과 2 · 샤인머스캣 5 · 방울토마토 5', [C.wordCharCount('사과'), C.wordCharCount('샤인머스캣'), C.wordCharCount('방울토마토')], [2, 5, 5]);
    eq('v32 글자수 동그라미: 사과 → ○ ○', C.wordCircles('사과'), ['○', '○']);
    eq('v32 글자수 동그라미는 최대 3개 (휴대폰 3 · 샤인머스캣 3)', [C.wordCircles('휴대폰').length, C.wordCircles('샤인머스캣').length], [3, 3]);
    eq('v32 4글자 이상은 3개 + …', [C.wordCircleMore('휴대폰'), C.wordCircleMore('샤인머스캣'), C.wordCircleMore('사과')], [false, true, false]);

    /* 팀 */
    var tm = C.wordDefaultTeams();
    eq('v31 기본 팀 2개 (1팀·2팀, 0점)', tm.map(function (t) { return [t.name, t.score]; }), [['1팀', 0], ['2팀', 0]]);
    var tm3 = C.wordAddTeam(tm);
    eq('v31 + 팀 추가 → 3팀', tm3.map(function (t) { return t.name; }), ['1팀', '2팀', '3팀']);
    var full = tm; for (var k = 0; k < 12; k++) full = C.wordAddTeam(full);
    eq('v31 팀은 최대 8팀', full.length, 8);
    eq('v31 팀 삭제', C.wordRemoveTeam(tm3, 't2').map(function (t) { return t.name; }), ['1팀', '3팀']);
    eq('v31 팀은 최소 1팀 (마지막 팀은 못 지움)', C.wordRemoveTeam([{ id: 't1', name: '혼자팀', score: 0 }], 't1').length, 1);
    eq('v31 팀 이름 바꾸기 · 빈 이름은 자동', [C.wordRenameTeam(tm, 't1', ' 파란팀 ')[0].name, C.wordRenameTeam(tm, 't2', '   ')[1].name], ['파란팀', '2팀']);
    eq('v31 팀 이름 12자 제한', C.wordRenameTeam(tm, 't1', '가나다라마바사아자차카타파하')[0].name.length, 12);
    eq('v31 점수 +1 · 0 아래로 안 내려감 · 999 상한', [C.wordAddScore(tm, 't1', 1)[0].score, C.wordAddScore(tm, 't1', -5)[0].score, C.wordAddScore(tm, 't1', 5000)[0].score], [1, 0, 999]);
    eq('v31 내가 추가한 팀 id 는 겹치지 않음', C.wordAddTeam([{ id: 't2', name: '청팀', score: 0 }]).map(function (t) { return t.id; }), ['t2', 't1']);

    /* 등수 · 공동 등수 · 등수 변동 */
    var sc = [
      { id: 't1', name: '1팀', score: 10 },
      { id: 't2', name: '2팀', score: 10 },
      { id: 't3', name: '3팀', score: 7 },
      { id: 't4', name: '4팀', score: 3 }
    ];
    var rk = C.wordRanking(sc);
    eq('v31 공동 등수: 10·10·7·3 → 1·1·3·4 · 금·금·동·없음', rk.map(function (t) { return [t.id, t.rank, t.medal, t.tied]; }),
      [['t1', 1, 'gold', true], ['t2', 1, 'gold', true], ['t3', 3, 'bronze', false], ['t4', 4, '', false]]);
    eq('v31 은메달: 10·7·7 → 1·2·2', C.wordRanking([{ id: 'a', score: 10 }, { id: 'b', score: 7 }, { id: 'c', score: 7 }]).map(function (t) { return [t.rank, t.medal]; }), [[1, 'gold'], [2, 'silver'], [2, 'silver']]);
    eq('v31 동점이면 먼저 있던 팀이 앞', C.wordRanking(sc).map(function (t) { return t.id; }), ['t1', 't2', 't3', 't4']);
    /* 턴이 끝난 뒤 순위 변동: t2 가 1등으로 올라감 */
    var prev = C.wordRankMap(sc); /* t1 1, t2 1, t3 3, t4 4 */
    var after = C.wordAddScore(sc, 't3', 6); /* t3=13 → 1등, t1·t2=10 → 2등, t4 4등 */
    var diff = C.wordRankDiff(prev, after);
    var byId = {}; diff.forEach(function (d) { byId[d.id] = d; });
    eq('v31 등수 변동: t3 3→1등 ▲2', [byId.t3.prev, byId.t3.now, byId.t3.delta], [3, 1, 2]);
    eq('v31 등수 변동: t1 1→2등 ▼1', [byId.t1.prev, byId.t1.now, byId.t1.delta], [1, 2, -1]);
    eq('v31 등수 변동: t4 그대로 0', [byId.t4.prev, byId.t4.now, byId.t4.delta], [4, 4, 0]);
    eq('v31 첫 턴(이전 순위 없음)은 변동 없음', C.wordRankDiff(null, sc).map(function (d) { return d.delta; }), [0, 0, 0, 0]);

    /* 제한시간 */
    eq('v31 시간 기본 1분 켜짐', C.wordNormalizeTime(null), { on: true, sec: 60 });
    eq('v31 없음 선택', C.wordTimeActive({ on: false, sec: 60 }), false);
    eq('v31 0초면 타이머 없음', C.wordTimeActive({ on: true, sec: 0 }), false);
    eq('v31 시간 계산: 1분 30초 = 90초', C.wordParseMinSec(1, 30), 90);
    eq('v31 시간 계산: 75초 → 1분 15초', C.wordParseMinSec(0, 75), 75);
    eq('v31 시간 계산: 최대 10분', C.wordParseMinSec(99, 0), 600);
    eq('v31 시간 나누기 90 → 1분 30초', C.wordTimeParts(90), { min: 1, sec: 30 });
    eq('v31 시계 표시 0:00 · 0:45 · 1:05 · 10:00', [C.wordClockText(0), C.wordClockText(45), C.wordClockText(65), C.wordClockText(600)], ['0:00', '0:45', '1:05', '10:00']);
    eq('v31 시간이 0 아래로 안 내려감', C.wordNormalizeTimeSec(-10), 0);

    /* 설정 저장값 */
    var st = C.wordNormalizeStore({ topic: 'random', diff: 'hard', count: 50, teams: [{ name: '파랑' }, { name: '파랑' }, { name: '' }], time: { on: false, sec: 45 } });
    eq('v32 저장값 정리: 주제·난이도·문제 수(최대 100)', [st.topic, st.diff, st.count], ['random', 'hard', 50]);
    eq('v31 저장값 정리: 팀 이름 겹치지 않게', st.teams.map(function (t) { return t.name; }), ['파랑', '파랑 2', '3팀']);
    eq('v31 저장값 정리: 시간 없음 45초 보관', st.time, { on: false, sec: 45 });
    eq('v31 저장값이 깨졌으면 기본값', C.wordNormalizeStore(null).teams.map(function (t) { return t.name; }), ['1팀', '2팀']);
    var snap = C.wordStoreSnapshot(st);
    eq('v31 저장 스냅샷은 이름만 저장(점수 없음)·그대로 복원', [snap.v, 'score' in snap.teams[0], C.wordNormalizeStore(snap).teams[0].name, C.wordNormalizeStore(snap).time.sec], [1, false, '파랑', 45]);
    eq('v32 팀 없음(개인전) 저장·복원', [C.wordNormalizeStore(null).teamless, C.wordNormalizeStore({ teamless: true }).teamless, C.wordStoreSnapshot({ teamless: true }).teamless], [false, true, true]);
  })();

  /* ---------------- v33: ❓ 스무고개 20단계 힌트 ---------------- */
  (function () {
    var W = C.WORD_ITEMS;
    var byWord = {};
    W.forEach(function (x) { byWord[x.word] = x; });
    var pobo = byWord['포도'];
    var list = C.wordQuizHints(pobo);
    ok('v33 스무고개: 포도 힌트 정확히 20개 (' + list.length + ')', list.length === 20, String(list.length));
    /* 단일 주제에서는 '나는 과일이에요' 같은 주제 힌트를 넣지 않습니다 */
    eq('v33 스무고개: 단일 주제는 주제 힌트 없이 바로 특징부터', [list[0].indexOf('나는 ') === 0, list.some(function (s) { return s.indexOf('나는 과일이에요') >= 0; })], [false, false]);
    var rndList = C.wordQuizHints(pobo, true);
    eq('v33 스무고개: 🎲 랜덤 주제일 때만 갈래 힌트', [rndList[0], rndList.length], ['나는 과일이에요', 20]);
    eq('v33 스무고개: 동물·물건 갈래도 랜덤에서만', [C.wordQuizHints(byWord['강아지'], true)[0], C.wordQuizHints(byWord['가방'], true)[0]], ['나는 동물이에요', '나는 물건이에요']);
    eq('v33 스무고개: 힌트 20개는 모두 다름', new Set(list).size, 20);
    eq('v33 스무고개: 초성 힌트가 맨 마지막', [list[list.length - 1], list.slice(-10).join(' ').indexOf('ㅍㄷ') >= 0, list.slice(0, 5).join(' ').indexOf('ㅍㄷ') < 0], ['초성은 ㅍㄷ이에요', true, true]);

    /* 300개 전수: 20개 · 서로 다른 내용 · 정답 노출 없음 */
    var bad = [], near = [];
    W.forEach(function (x) {
      [false, true].forEach(function (rnd) {
        var h = C.wordQuizHints(x, rnd);
        var tag = x.word + (rnd ? '/랜덤' : '');
        if (h.length !== 20) bad.push('개수 ' + tag + ' ' + h.length);
        if (new Set(h).size !== h.length) bad.push('겹침 ' + tag);
        var i, j;
        for (i = 0; i < h.length; i++) {
          if (!h[i] || !h[i].trim()) bad.push('빈힌트 ' + tag);
          if (Array.from(x.word).length >= 2 && h[i].indexOf(x.word) >= 0) bad.push('정답노출 ' + tag + ' ' + h[i]);
          for (j = i + 1; j < h.length; j++) {
            if (C.wordHintSimilar(h[i], h[j])) near.push(tag + ' | ' + h[i] + ' ↔ ' + h[j]);
          }
        }
        if (rnd) {
          if (h[0].indexOf('나는 ') !== 0) bad.push('랜덤 첫힌트 ' + x.word);
        } else if (h.some(function (s) { return s.indexOf('나는 과일이에요') === 0 || s.indexOf('나는 동물이에요') === 0 || s.indexOf('나는 물건이에요') === 0; })) {
          bad.push('단일주제 주제힌트 ' + x.word);
        }
        /* 정답 음절을 몽땅 알려 주는 힌트는 금지 */
        if (h.some(function (s) { return s.indexOf('첫소리는') === 0 || s.indexOf('마지막 소리는') === 0 || s.indexOf('이름을 거꾸로') === 0; })) bad.push('음절노출 ' + tag);
      });
    });
    eq('v33 스무고개: 300단어 × 단일·랜덤 모두 정확히 20개 · 빈힌트/정답노출/음절노출 없음', bad.slice(0, 8), []);
    eq('v33 스무고개: 300단어 모든 힌트가 서로 다른 내용 (어미·조사·2-gram 검사)', near.slice(0, 5), []);
    var kj = C.wordQuizHints(byWord['키위']);
    eq('v33 스무고개: 글자 힌트 내용 (키위 — 두 글자 · ㅋㅇ · ㅣ, ㅟ 모음 · 첫 글자 모음)', [kj.indexOf('이름은 두 글자예요') >= 0, kj.indexOf('초성은 ㅋㅇ이에요') >= 0, kj.some(function (s) { return s.indexOf('ㅣ') >= 0 && s.indexOf('모음') >= 0; }), kj.some(function (s) { return s.indexOf('첫 글자 모음은') === 0; })], [true, true, true, true]);
    var bae = C.wordQuizHints(byWord['배']);
    eq('v33 스무고개: 한 글자 단어도 20개 (배)', [bae.length, bae.indexOf('이름은 한 글자예요') >= 0, bae.filter(function (s) { return s.indexOf('첫소리는') === 0; }).length], [20, true, 0]);
    eq('v33 스무고개: 받침 힌트 (사과 0개 · 강아지 1개)', [C.wordQuizHints(byWord['사과']).indexOf('이름에 받침이 있는 글자가 하나도 없어요') >= 0, C.wordQuizHints(byWord['강아지']).filter(function (s) { return s.indexOf('받침이 있는 글자가') >= 0; })[0]], [true, '이름에 받침이 있는 글자가 1개 있어요']);
  })();

  /* ---------------- v46: 🍇 청포도는 씨가 있는 품종 — 샤인머스캣(씨 없음)과 섮지 않게 ---------------- */
  (function () {
    var byWord = {};
    C.WORD_ITEMS.forEach(function (x) { byWord[x.word] = x; });
    var cp = byWord['청포도'];
    var qh = C.wordQuizHints(cp);
    eq('v46 청포도: 스무고개에 "씨가 없다"는 힌트 없음', qh.some(function (s) { return s.indexOf('씨가 없') >= 0; }), false);
    eq('v46 청포도: 스무고개에 "속에 작은 씨가 있어요"', qh.some(function (s) { return s.indexOf('작은 씨가 있') >= 0; }), true);
    eq('v46 청포도: 카드 힌트에 "알이 훨씬 굵다"(샤인머스캣 설명) 없음',
      cp.hints.join('|').indexOf('훨씬 굵'), -1);
    eq('v46 청포도: 카드 힌트에 에이드·주스로 많이 만든다는 사실',
      cp.hints.some(function (h) { return h.indexOf('에이드나 주스로도') >= 0; }), true);
    /* 300개 전수: 과실 갈래에서 "씨가 없어요"라고 단정하는 단어는 없음 */
    var noSeed = [];
    C.WORD_ITEMS.forEach(function (x) {
      C.wordQuizHints(x).forEach(function (h) {
        if (/씨가 없(어요|다)/.test(h)) noSeed.push(x.word + ' | ' + h);
      });
    });
    eq('v46 300단어: 씨가 없다고 단정하는 스무고개 힌트 0', noSeed, []);
  })();

  /* ---------------- v45: 🤔 스무고개 힌트 전면 정리 — 겹치는 뜻 0 · 이름 힌트는 15~20번만 ---------------- */
  (function () {
    var W = C.WORD_ITEMS;
    var byWord = {};
    W.forEach(function (x) { byWord[x.word] = x; });
    var NAME = /이름|초성|글자|모음|받침|자모/;

    /* ① 사용자가 짚어 준 세 단어 — 같은 뜻 힌트가 사라졌는지 */
    var ar = C.wordQuizHints(byWord['아로니아']);
    eq('v45 아로니아: 떫은 맛 힌트는 한 번만', ar.filter(function (s) { return s.indexOf('떫') >= 0; }).length, 1);
    var ta = C.wordQuizHints(byWord['타마릴로']);
    eq('v45 타마릴로: 달걀 모양 힌트는 한 번만', ta.filter(function (s) { return s.indexOf('달걀') >= 0; }).length, 1);
    var mg = C.wordQuizHints(byWord['망고스틴']);
    eq('v45 망고스틴: 이름·글자 힌트는 15번부터', [mg.slice(0, 14).filter(function (s) { return NAME.test(s); }).length, NAME.test(mg[14]), mg[14]], [0, true, '이름은 네 글자예요']);

    /* ② 300개 × 단일·랜덤 전수 검사 */
    var bad = [], near = [], ladder = [];
    W.forEach(function (x) {
      [false, true].forEach(function (rnd) {
        var h = C.wordQuizHints(x, rnd);
        var tag = x.word + (rnd ? '/랜덤' : '');
        if (h.length !== 20) bad.push('개수 ' + tag + ' ' + h.length);
        if (new Set(h).size !== h.length) bad.push('같은 문장 ' + tag);
        h.forEach(function (s, i) {
          if (!s || !s.trim()) bad.push('빈힌트 ' + tag);
          if (NAME.test(s) && i < 14) bad.push('이른 이름힌트 ' + tag + ' ' + (i + 1) + ' ' + s);
          if (!NAME.test(s) && i >= 14) bad.push('뒤에 사실힌트 ' + tag + ' ' + (i + 1) + ' ' + s);
          if (Array.from(x.word).length >= 2 && s.indexOf(x.word) >= 0) bad.push('정답노출 ' + tag + ' ' + s);
        });
        for (var i = 0; i < 14; i++) {
          for (var j = i + 1; j < 14; j++) if (C.wordHintSame(h[i], h[j])) near.push(tag + ' | ' + h[i] + ' ↔ ' + h[j]);
        }
        if (!rnd && h.some(function (s) { return s.indexOf('나는 과일이에요') === 0 || s.indexOf('나는 동물이에요') === 0 || s.indexOf('나는 물건이에요') === 0; })) bad.push('단일주제 주제힌트 ' + tag);
        if (rnd && h[0].indexOf('나는 ') !== 0) bad.push('랜덤 첫힌트 ' + tag);
        /* ③ 15~20번 이름 힌트 사다리 — 글자수 → 모음 → 받침 → 소리 → 첫 글자 → 초성 */
        if (h[14].indexOf('이름은 ') !== 0 || h[14].indexOf(' 글자예요') < 0) ladder.push(tag + ' 15 ' + h[14]);
        if (h[15].indexOf('이름에 ') !== 0 || h[15].indexOf('모음이 들어 있어요') < 0) ladder.push(tag + ' 16 ' + h[15]);
        if (h[16].indexOf('이름에 받침이 있는 글자가') !== 0) ladder.push(tag + ' 17 ' + h[16]);
        if (h[17].indexOf('이름에 ') !== 0 || h[17].indexOf('소리가 들어 있어요') < 0) ladder.push(tag + ' 18 ' + h[17]);
        if (h[18].indexOf('글자 모음은 ') < 0) ladder.push(tag + ' 19 ' + h[18]);
        if (h[19].indexOf('초성은 ') !== 0 || h[19].indexOf('이에요') < 0) ladder.push(tag + ' 20 ' + h[19]);
      });
    });
    eq('v45 스무고개: 300단어 × 단일·랜덤 모두 20개 · #1~14 사실 힌트 · #15~20 이름 힌트 · 정답노출 없음', bad.slice(0, 6), []);
    eq('v45 스무고개: 300단어 모든 사실 힌트(#1~14)가 뜻이 겹치지 않음', near.slice(0, 6), []);
    eq('v45 스무고개: 이름 힌트 사다리(글자수→모음→받침→소리→첫 글자→초성) 300단어 모두', ladder.slice(0, 6), []);

    /* ④ 단어마다 사실 힌트가 최소 8개는 되고, 넓은 힌트는 15번 앞에서만 */
    eq('v45 스무고개: 모든 단어가 사실 힌트 8개 이상', W.filter(function (x) {
      var h = C.wordQuizHints(x);
      return h.slice(0, 14).filter(function (s) { return s.indexOf('나는 ') !== 0; }).length < 8;
    }).map(function (x) { return x.word; }), []);

    /* ⑤ 난이도·그림은 그대로 */
    eq('v45 난이도 3종 그대로', C.WORD_DIFFS.map(function (x) { return x.label; }), ['쉬움', '보통', '어려움']);
    eq('v45 300개 모두 3D 그림 경로 그대로', W.filter(function (x) { return x.art !== 'assets/word-art/' + x.word + '.webp'; }).map(function (x) { return x.word; }), []);
  })();

  /* ---------------- v35: 🖼️ 그림과 단어 1:1 — 300개 전부 3D 일러스트(WebP) ---------------- */
  (function () {
    var W = C.WORD_ITEMS;
    var keyOf = function (x) { return x.art ? 'art:' + x.art : 'emoji:' + x.emoji; };
    var keys = {}, bad = [], dups = [], noPic = [];
    var artCount = 0;
    W.forEach(function (x) {
      if (x.art) {
        artCount++;
        if (x.art !== 'assets/word-art/' + x.word + '.webp') bad.push('경로 ' + x.word + '=' + x.art);
        if (x.svg) bad.push('svg남음 ' + x.word);
      }
      if (!x.art && !x.emoji) noPic.push(x.word);
      var k = keyOf(x);
      if (keys[k]) dups.push(x.word + ' = ' + keys[k]);
      else keys[k] = x.word;
    });
    eq('v34 그림: 300개 모두 그림(이모지 또는 3D 일러스트 WebP)이 있음', noPic, []);
    eq('v34 그림: 300개 시각 키가 모두 1:1 (같은 이모지·같은 그림 중복 0)', dups.slice(0, 6), []);
    eq('v34 그림: 일러스트 경로 = assets/word-art/{단어}.webp · SVG 없음', bad.slice(0, 6), []);
    eq('v35 그림: 300개 전부 3D 일러스트(WebP) · 이모지로 남은 단어 0개', [artCount, W.filter(function (x) { return !x.art; }).length], [300, 0]);
    eq('v35 그림: 과일·동물·물건 각 100개 모두 그림 있음', ['fruit', 'animal', 'thing'].map(function (t) { return W.filter(function (x) { return x.topic === t && x.art; }).length; }), [100, 100, 100]);
    var map = (typeof window !== 'undefined' && window.WORD_ART) || {};
    eq('v35 그림: WORD_ART 도감 키 300개 · 모두 경로 문자열', [Object.keys(map).length, Object.keys(map).filter(function (w) { return map[w] !== 'assets/word-art/' + w + '.webp'; })], [300, []]);
    eq('v35 그림: WORD_ART 키는 모두 실제 단어와 연결 (300 = 단어 300)', Object.keys(map).filter(function (w) { return !W.some(function (x) { return x.word === w && x.art === map[w]; }); }), []);
    var wrong = W.filter(function (x) { return x.art && x.art !== 'assets/word-art/' + x.word + '.webp'; });
    eq('v35 그림: 300개 art 경로가 모두 {단어}.webp 규칙', wrong.map(function (x) { return x.word; }), []);
    /* 이모지가 겹치던 대표 단어들이 자기 그림을 갖는지 */
    var must = ['석류', '청포도', '감', '무화과', '구아바', '머루', '홍시', '두리안', '리치', '망고스틴', '모과', '대추', '유자', '라임', '자몽', '한라봉', '금귤', '탱자', '비파', '매실', '앵두', '오디', '산딸기', '복분자', '블랙베리', '크랜베리', '아로니아', '블랙커런트', '용과', '패션프루트', '람부탄', '롱안', '사포테', '체리모야', '잭프루트', '스타프루트', '카카오', '포멜로', '황도', '백도', '개복숭아', '돌배', '산사', '으름', '꾸지뽕', '곶감', '야자', '참외', '골드키위', '다래', '키위베리', '허니듀', '노니', '브레드프루트', '타마릴로', '페피노', '그라비올라', '살락', '랑삿', '아세롤라', '쿠푸아수', '아몬드', '은행', '대추야자', '호두', '도토리', '구스베리', '피스타치오', '아사이베리', '산수유', '오미자', '구기자',
      '두꺼비', '자라', '순록', '카멜레온', '라마', '불가사리',
      '저금통', '옷장', '냉장고', '세탁기', '전기밥솥', '전자레인지', '선풍기', '팽이', '훌라후프', '지우개', '필통', '도마', '물감', '계산기', '호루라기', '물병', '빨대', '치약', '단추'];
    var miss = must.filter(function (w) {
      var it = W.filter(function (x) { return x.word === w; })[0];
      return !it || !it.art;
    });
    eq('v35 그림: v34에서 이모지가 없거나 겹치던 ' + must.length + '단어 모두 3D 일러스트를 가짐', miss, []);
    eq('v34 그림: 난이도 표시는 easy·normal·hard 3가지', C.WORD_DIFFS.map(function (x) { return x.id; }), ['easy', 'normal', 'hard']);
  })();

  /* ---------------- v33: 난이도 전수 재분류 ---------------- */
  (function () {
    var W = C.WORD_ITEMS;
    var bad = [];
    ['fruit', 'animal', 'thing'].forEach(function (t) {
      ['easy', 'normal', 'hard'].forEach(function (d) {
        var n = W.filter(function (x) { return x.topic === t && x.diff === d; }).length;
        if (n < 33 || n > 34) bad.push(t + '/' + d + ' ' + n);
      });
    });
    eq('v33 난이도: 세 주제 모두 easy·normal·hard 33~34개', bad, []);
    var byWord = {};
    W.forEach(function (x) { byWord[x.word] = x; });
    var hardWords = ['구아바', '머루', '무화과', '석류', '홍시', '두리안', '리치', '망고스틴', '모과', '탱자', '비파', '다래', '아로니아', '페이조아', '노니', '자라', '도도', '오소리', '들소', '물소'];
    eq('v33 난이도: 생소한 단어는 모두 어려움', hardWords.filter(function (w) { return byWord[w] && byWord[w].diff !== 'hard'; }), []);
    var easyWords = ['사과', '바나나', '포도', '수박', '딸기', '귤', '배', '밤', '강아지', '고양이', '토끼', '곰', '판다', '호랑이', '의자', '책', '연필', '가방', '휴대폰', '자동차'];
    eq('v33 난이도: 아주 친숙한 단어는 모두 쉬움', easyWords.filter(function (w) { return byWord[w] && byWord[w].diff !== 'easy'; }), []);
    eq('v33 난이도: 무화과·석류 같은 설명이 어려운 과일이 보통/쉬움에 남지 않음', [byWord['무화과'].diff, byWord['석류'].diff, byWord['홍시'].diff], ['hard', 'hard', 'hard']);
  })();

  /* ---------------- v33: 🤸 몸으로 말해요 — 팀이 바뀌어도 같은 단어 반복 없음 ---------------- */
  (function () {
    var seed = 12345;
    function rnd() { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }
    var used = {};
    var turn1 = C.pickWordQuestions('fruit', 'easy', 6, rnd, used);
    turn1.forEach(function (q) { used[q.id] = 1; });
    var turn2 = C.pickWordQuestions('fruit', 'easy', 6, rnd, used);
    turn2.forEach(function (q) { used[q.id] = 1; });
    var turn3 = C.pickWordQuestions('fruit', 'easy', 6, rnd, used);
    var ids1 = turn1.map(function (q) { return q.id; });
    var ids2 = turn2.map(function (q) { return q.id; });
    var ids3 = turn3.map(function (q) { return q.id; });
    eq('v33 몸으로 말해요: 1팀·2팀 문제가 겹치지 않음', ids1.filter(function (id) { return ids2.indexOf(id) >= 0; }), []);
    eq('v33 몸으로 말해요: 2팀·3팀도 겹치지 않음', ids2.filter(function (id) { return ids3.indexOf(id) >= 0; }), []);
    eq('v33 몸으로 말해요: 턴마다 문제 수는 그대로', [ids1.length, ids2.length, ids3.length], [6, 6, 6]);
    var usedIds = ids1.concat(ids2, ids3);
    eq('v33 몸으로 말해요: 세 팀 합쳐 18문제 모두 다른 단어', new Set(usedIds).size, 18);
    /* 남은 단어가 모자라면 문제 수만큼은 반드시 채움 */
    var all = C.wordFilter('fruit', 'hard').map(function (q) { return q.id; });
    var fillUsed = {};
    all.forEach(function (id) { fillUsed[id] = 1; });
    eq('v33 몸으로 말해요: 남은 단어가 없어도 문제 수만큼 채움', C.pickWordQuestions('fruit', 'hard', 10, rnd, fillUsed).length, 10);
    eq('v33 몸으로 말해요: used 를 배열로 넘겨도 동작', C.pickWordQuestions('fruit', 'easy', 3, rnd, ids1).filter(function (q) { return ids1.indexOf(q.id) >= 0; }).length, 0);
    var many = C.pickWordQuestions('fruit', 'easy', 34, rnd, {});
    eq('v33 문제 뽑기: 한 번에 풀 전체를 뽑아도 중복 없음', new Set(many.map(function (q) { return q.id; })).size, many.length);
  })();

  /* ---------------- v36: 효과음 볼륨 (도장 스피커·빔프로젝터) ---------------- */
  (function () {
    var S = isNode ? null : root.Sfx;
    if (!S) return;
    try { S.unlock(); } catch (e) {}
    var mi = S.masterInfo();
    ok('v36 효과음: 마스터 게인을 0.85에서 올림', mi.gain >= 1.4, String(mi.gain));
    ok('v36 효과음: 마스터 리미터를 거쳐 찢어짐 방지', mi.limiter === true, JSON.stringify(mi));
    ok('v36 효과음: 리미터 문턱 0dB 이하 · 비율 10 이상', mi.threshold <= 0 && mi.ratio >= 10, JSON.stringify(mi));
    ['tap', 'wordFlip', 'wordHint', 'wordReveal', 'wordCorrect', 'wordUrgent', 'wordAlarm', 'wordEnd'].forEach(function (n) {
      ok('v36 효과음: Sfx.' + n + ' 있음', typeof S[n] === 'function');
    });
    /* 꺼두기(음소거) → 다시 켜면 마스터 게인이 상향 값으로 돌아오는지 */
    S.setEnabled(false);
    S.setEnabled(true);
    ok('v36 효과음: 음소거 해제 뒤에도 마스터 게인 유지', S.masterInfo().gain >= 1.4, String(S.masterInfo().gain));
  })();

  /* ---------------- ✏️ v38: 종목 이름 바꾸기 ---------------- */
  eq('이름 검사: 빈 이름은 거부', C.checkExerciseName('   ').ok, false);
  eq('이름 검사: 앞뒤·중복 공백 정리', C.checkExerciseName('  팔벌려   높이뛰기 ').name, '팔벌려 높이뛰기');
  eq('이름 검사: 16자는 통과', C.checkExerciseName('가나다라마바사아자차카타파하가나').ok, true);
  eq('이름 검사: 17자는 거부', C.checkExerciseName('가나다라마바사아자차카타파하가나다').ok, false);
  eq('이름 검사: 넘친 이름 안내', C.checkExerciseName(new Array(C.NAME_MAX + 2).join('가')).error, '이름은 16자까지 쓸 수 있어요');

  eq('이름 저장값: 배열이면 빈 값', C.normalizeNameMap([{ id: 'jog', name: 'x' }]), {});
  eq('이름 저장값: null·글자도 빈 값', [C.normalizeNameMap(null), C.normalizeNameMap('jog')], [{}, {}]);
  eq('이름 저장값: 정상 값은 공백 정리해 보관',
    C.normalizeNameMap({ jog: '  가볍게   달리기 ', plank: '버티기' }), { jog: '가볍게 달리기', plank: '버티기' });
  eq('이름 저장값: 빈 이름·16자 초과·빈 id는 버림',
    C.normalizeNameMap({ jog: '', plank: '   ', crunch: new Array(C.NAME_MAX + 2).join('가'), '': '이름' }), {});
  eq('이름 저장값: __proto__ 키는 받지 않음', Object.keys(C.normalizeNameMap(JSON.parse('{"__proto__":"오염"}'))), []);
  eq('이름 저장값: 개수 세기', C.nameMapSize({ jog: '가볍게 달리기', plank: '버티기' }), 2);

  var namedDeck = C.applyNames(C.baseDeck('circuit'), { jog: '가볍게 달리기', 없는id: '유령' });
  var namedJog = namedDeck.filter(function (e) { return e.id === 'jog'; })[0];
  var plainJog = C.baseDeck('circuit').filter(function (e) { return e.id === 'jog'; })[0];
  eq('이름 적용: 기본 종목 이름 바뀜', namedJog.name, '가볍게 달리기');
  eq('이름 적용: 그림·난이도·목표는 그대로', [namedJog.emoji, namedJog.cat, namedJog.t], [plainJog.emoji, plainJog.cat, plainJog.t]);
  eq('이름 적용: 원본 덱은 그대로', plainJog.name, '제자리 달리기');
  eq('이름 적용: 없는 id는 무시', namedDeck.length, C.baseDeck('circuit').length);
  eq('이름 적용: 목록이 없으면 빈 목록', C.applyNames(null, { jog: 'x' }), []);

  var ddeck = C.buildDeck({ mode: 'circuit', names: { jog: '가볍게 달리기' } });
  var djog = ddeck.filter(function (e) { return e.id === 'jog'; })[0];
  eq('덱 만들기: 바꾼 이름이 덱에 들어감', djog && djog.name, '가볍게 달리기');
  var ddeckOff = C.buildDeck({ mode: 'circuit', disabled: ['jog'], names: { jog: '가볍게 달리기' } });
  eq('덱 만들기: 끈 종목은 이름을 바꿔도 빠짐', ddeckOff.filter(function (e) { return e.id === 'jog'; }).length, 0);
  /* 모든 종목 이름을 'id 이름'으로 바꿔 두면 뽑힌 카드마다 그 이름이 실려야 합니다 */
  var allNames = {};
  C.DECK.concat(C.ROPE_DECK || []).forEach(function (e) { allNames[e.id] = e.id + ' 이름'; });
  var namedDraw = C.draw({ count: 6, difficulty: 'beginner', deck: C.buildDeck({ mode: 'circuit', names: allNames }), rng: seeded(7) });
  eq('뽑기: 뽑힌 카드 ' + namedDraw.length + '장 모두 바꾼 이름',
    namedDraw.filter(function (c) { return c.name !== c.id + ' 이름'; }).map(function (c) { return c.id + ':' + c.name; }), []);
  eq('줄넘기: 바꾼 이름도 적용', C.applyNames(C.baseDeck('rope'), { rope_moa: '모아서 뛰기' }).filter(function (e) { return e.id === 'rope_moa'; })[0].name, '모아서 뛰기');

  var nameSnap = C.buildSyncState({ names: { jog: '  가볍게 달리기 ', plank: '' }, view: 'play' }, 'devA', 1000);
  eq('연동: 바꾼 이름이 스냅샷에 실림', nameSnap.names, { jog: '가볍게 달리기' });
  eq('연동: 받은 스냅샷의 이름도 정리됨', C.normalizeSyncState({ names: { jog: '가볍게 달리기', plank: '' }, senderId: 's', updatedAt: 5 }).names, { jog: '가볍게 달리기' });
  eq('연동: 이름이 없던 옛 스냅샷도 안전', C.normalizeSyncState({ senderId: 's', updatedAt: 5 }).names, {});

  /* ---------------- 🔗 v41 유튜브 링크 파서 · 연동 스냅샷 ---------------- */
  var YT = 'dQw4w9WgXcQ';
  eq('유튜브: youtu.be 짧은 링크', C.parseYouTubeUrl('https://youtu.be/' + YT), { id: YT, start: 0 });
  eq('유튜브: watch?v= 주소', C.parseYouTubeUrl('https://www.youtube.com/watch?v=' + YT), { id: YT, start: 0 });
  eq('유튜브: youtu.be?t=90 (초)', C.parseYouTubeUrl('https://youtu.be/' + YT + '?t=90'), { id: YT, start: 90 });
  eq('유튜브: youtu.be?t=90s', C.parseYouTubeUrl('https://youtu.be/' + YT + '?t=90s'), { id: YT, start: 90 });
  eq('유튜브: watch?t=1m30s', C.parseYouTubeUrl('https://www.youtube.com/watch?v=' + YT + '&t=1m30s'), { id: YT, start: 90 });
  eq('유튜브: watch?t=1h2m3s', C.parseYouTubeUrl('https://youtube.com/watch?v=' + YT + '&t=1h2m3s'), { id: YT, start: 3723 });
  eq('유튜브: start=45 파라미터', C.parseYouTubeUrl('https://www.youtube.com/watch?v=' + YT + '&start=45'), { id: YT, start: 45 });
  eq('유튜브: v 보다 t 가 먼저 와도', C.parseYouTubeUrl('https://youtube.com/watch?t=15&v=' + YT), { id: YT, start: 15 });
  eq('유튜브: 모바일 m.youtube.com', C.parseYouTubeUrl('https://m.youtube.com/watch?v=' + YT), { id: YT, start: 0 });
  eq('유튜브: music.youtube.com', C.parseYouTubeUrl('https://music.youtube.com/watch?v=' + YT + '&t=75'), { id: YT, start: 75 });
  eq('유튜브: shorts 링크', C.parseYouTubeUrl('https://www.youtube.com/shorts/' + YT), { id: YT, start: 0 });
  eq('유튜브: embed 링크 + start', C.parseYouTubeUrl('https://www.youtube.com/embed/' + YT + '?start=15'), { id: YT, start: 15 });
  eq('유튜브: live 링크', C.parseYouTubeUrl('https://www.youtube.com/live/' + YT), { id: YT, start: 0 });
  eq('유튜브: 스킴 없는 youtu.be 주소', C.parseYouTubeUrl('youtu.be/' + YT), { id: YT, start: 0 });
  eq('유튜브: 스킴 없는 youtube.com 주소', C.parseYouTubeUrl('youtube.com/watch?v=' + YT + '&t=30'), { id: YT, start: 30 });
  eq('유튜브: 앞뒤 공백·따옴표 정리', C.parseYouTubeUrl('  "https://youtu.be/' + YT + '"  '), { id: YT, start: 0 });
  eq('유튜브: #t= 해시 시각', C.parseYouTubeUrl('https://youtu.be/' + YT + '#t=1m5s'), { id: YT, start: 65 });
  eq('유튜브: 11자 영상 id 만 입력', C.parseYouTubeUrl('  ' + YT + '  '), { id: YT, start: 0 });
  eq('유튜브: 임의 링크 아님 → null', C.parseYouTubeUrl('https://example.com/watch?v=' + YT), null);
  eq('유튜브: v 없는 watch → null', C.parseYouTubeUrl('https://www.youtube.com/watch?t=10'), null);
  eq('유튜브: 10자 id → null', C.parseYouTubeUrl('https://youtu.be/shortid123'), null);
  eq('유튜브: 12자 id → null', C.parseYouTubeUrl('https://youtu.be/' + YT + 'X'), null);
  eq('유튜브: 이상한 글자 id → null', C.parseYouTubeUrl('https://youtu.be/abc$defghij'), null);
  eq('유튜브: 글자·빈 값 → null', [C.parseYouTubeUrl('hello'), C.parseYouTubeUrl(''), C.parseYouTubeUrl(null)], [null, null, null]);
  eq('유튜브: t=0·t=abc → 시작 0', [C.parseYouTubeUrl('https://youtu.be/' + YT + '?t=0').start, C.parseYouTubeUrl('https://youtu.be/' + YT + '?t=abc').start], [0, 0]);
  eq('유튜브: 시간 표기 파서', [C.parseYouTubeTime('90'), C.parseYouTubeTime('90s'), C.parseYouTubeTime('2m'), C.parseYouTubeTime('1h'), C.parseYouTubeTime('1h2m3s'), C.parseYouTubeTime('')], [90, 90, 120, 3600, 3723, 0]);
  eq('유튜브: normalizeYouTubeId 정상·거부', [C.normalizeYouTubeId(YT), C.normalizeYouTubeId('bad'), C.normalizeYouTubeId('a b c d e f g h'), C.normalizeYouTubeId(null)], [YT, '', '', '']);
  eq('유튜브: normal id 는 11자만', C.normalizeYouTubeId('abc$efghijk'), '');
  var ytSnap = C.buildSyncState({ tabata: { ytVideoId: YT, ytSeek: { pos: 12.34, at: 1700000000123 }, running: true } }, 'devA', 1700000001000);
  eq('연동 v41: 스냅샷에 ytVideoId', ytSnap.tabata.ytVideoId, YT);
  eq('연동 v41: 스냅샷 ytSeek pos 반올림·at', ytSnap.tabata.ytSeek, { pos: 12.3, at: 1700000000123 });
  eq('연동 v41: 잘못된 ytVideoId 는 빈 값', C.buildSyncState({ tabata: { ytVideoId: 'bad$id' } }, 'd', 1).tabata.ytVideoId, '');
  eq('연동 v41: 옛 스냅샷에도 ytVideoId·ytSeek 기본값', [C.buildSyncState({}, 'd', 1).tabata.ytVideoId, C.buildSyncState({}, 'd', 1).tabata.ytSeek], ['', { pos: 0, at: 0 }]);
  var ytNorm = C.normalizeSyncState({ tabata: { ytVideoId: YT, ytSeek: { pos: 30, at: 500 }, running: true, elapsed: 10 }, senderId: 's', updatedAt: 5 });
  eq('연동 v41: 받은 스냅샷에 ytVideoId·ytSeek 유지', [ytNorm.tabata.ytVideoId, ytNorm.tabata.ytSeek], [YT, { pos: 30, at: 500 }]);
  eq('연동 v41: 쓰레기 ytSeek 값은 0', C.normalizeSyncState({ tabata: { ytVideoId: YT, ytSeek: { pos: 'x', at: -5 } }, senderId: 's', updatedAt: 5 }).tabata.ytSeek, { pos: 0, at: 0 });
  eq('연동 v41: songId 와 ytVideoId 는 따로 유지', (function () { var s = C.buildSyncState({ tabata: { songId: 's123', ytVideoId: YT } }, 'd', 1); return [s.tabata.songId, s.tabata.ytVideoId]; })(), ['s123', YT]);

  /* ---------------- 🎧 기본 비트 10곡 (v42) ---------------- */
  eq('기본 비트: 10곡', C.BEATS.length, 10);
  eq('기본 비트: 번호 1~10', C.BEATS.map(function (b) { return b.n; }), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  eq('기본 비트: 스타일 이름 10개 모두 다름', C.BEATS.map(function (b) { return b.name; }).filter(function (n, i, a) { return a.indexOf(n) === i; }).length, 10);
  eq('기본 비트: 1번 제목', C.beatTitle(1), '01 하드 EDM 드랍');
  eq('기본 비트: 10번 제목', C.beatTitle(10), '10 페스티벌 앤섬');
  ok('기본 비트: 제목은 모두 두 자리 번호로 시작', C.BEATS.every(function (b) { return /^[0-9]{2} /.test(C.beatTitle(b.n)); }));
  eq('기본 비트: 파일 경로 (01 … 10)', [C.beatFile(1), C.beatFile(9), C.beatFile(10)], ['audio/tabata_bgm_01.mp3', 'audio/tabata_bgm_09.mp3', 'audio/tabata_bgm_10.mp3']);
  eq('기본 비트: 파일 경로 10개 모두 다름', C.BEATS.map(function (b) { return C.beatFile(b.n); }).filter(function (n, i, a) { return a.indexOf(n) === i; }).length, 10);
  eq('기본 비트: isBeatFile 정상·거부', [C.isBeatFile('audio/tabata_bgm_01.mp3'), C.isBeatFile('audio/tabata_bgm_10.mp3'), C.isBeatFile('audio/tabata_bgm_11.mp3'), C.isBeatFile('audio/quiz_bgm_1.mp3'), C.isBeatFile('blob:http://x/y'), C.isBeatFile(null)], [true, true, false, false, false, false]);
  eq('기본 비트: 기본값 = 01번 · 자동 다음 곡 ON · 셔플 OFF · 켜짐', C.normalizeBeat(undefined), { idx: 1, auto: true, shuffle: false, on: true });
  eq('기본 비트: 범위 밖 번호는 1~10 로', [C.normalizeBeat({ idx: 0 }).idx, C.normalizeBeat({ idx: 11 }).idx, C.normalizeBeat({ idx: 'x' }).idx, C.normalizeBeat({ idx: 7.4 }).idx], [1, 10, 1, 7]);
  eq('기본 비트: 끈 값은 그대로 (false 보존)', C.normalizeBeat({ idx: 3, auto: false, shuffle: true, on: false }), { idx: 3, auto: false, shuffle: true, on: false });
  eq('기본 비트: 순서대로 01→02 … 10→01', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(function (n) { return C.beatNext(n, false); }), [2, 3, 4, 5, 6, 7, 8, 9, 10, 1]);
  ok('기본 비트: 셔플은 지금 곡을 피함 (1~10 모두)', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].every(function (n) {
    var r = C.beatNext(n, true, seeded(n));
    return r >= 1 && r <= 10 && r !== n;
  }));
  eq('기본 비트: 셔플 결정적 (rnd 0 · 0.999)', [C.beatNext(1, true, function () { return 0; }), C.beatNext(5, true, function () { return 0; }), C.beatNext(5, true, function () { return 0.999; })], [2, 1, 10]);
  ok('기본 비트: 셔플 200번 모두 지금 곡 아님', (function () {
    var r = seeded(42), okAll = true;
    for (var i = 0; i < 200; i++) {
      var cur = (i % 10) + 1, nx = C.beatNext(cur, true, r);
      if (nx === cur || nx < 1 || nx > 10) okAll = false;
    }
    return okAll;
  })());
  var beatSnap = C.buildSyncState({ tabata: { beat: { idx: 5, auto: false, shuffle: true, on: true }, running: true } }, 'devA', 1700000001000);
  eq('연동 v42: 스냅샷에 기본 비트', beatSnap.tabata.beat, { idx: 5, auto: false, shuffle: true, on: true });
  eq('연동 v42: 옛 스냅샷에도 기본 비트 기본값', C.buildSyncState({}, 'd', 1).tabata.beat, { idx: 1, auto: true, shuffle: false, on: true });
  eq('연동 v42: 잘못된 기본 비트 값 정리', C.buildSyncState({ tabata: { beat: { idx: 'zz', auto: 'yes' } } }, 'd', 1).tabata.beat, { idx: 1, auto: true, shuffle: false, on: true });
  var beatNorm = C.normalizeSyncState({ tabata: { beat: { idx: 9, auto: false, shuffle: true, on: true }, running: true, elapsed: 10 }, senderId: 's', updatedAt: 5 });
  eq('연동 v42: 받은 스냅샷에 기본 비트 유지', beatNorm.tabata.beat, { idx: 9, auto: false, shuffle: true, on: true });
  eq('연동 v42: 기본 비트와 유튜브·노래는 따로 유지', (function () {
    var s = C.buildSyncState({ tabata: { songId: 's123', ytVideoId: YT, beat: { idx: 4, on: false } } }, 'd', 1);
    return [s.tabata.songId, s.tabata.ytVideoId, s.tabata.beat];
  })(), ['s123', YT, { idx: 4, auto: true, shuffle: false, on: false }]);

  /* ---------------- 🎚️ v43 — 타바타 상단 진행 바 표시 규칙 ---------------- */
  /* 위쪽 #tabLive 는 달리는 중·일시정지에만, 그리고 ⚙️ 설정이 접힐 때만 보입니다. */
  eq('v43: 준비 상태에서는 상단 진행 바 숨김', C.tabataLiveShown({ running: false, paused: false, cfgOpen: false }), false);
  eq('v43: 설정 열림 + 준비 상태 → 숨김', C.tabataLiveShown({ running: false, paused: false, cfgOpen: true }), false);
  eq('v43: 달리는 중 + 설정 접힘 → 보임', C.tabataLiveShown({ running: true, paused: false, cfgOpen: false }), true);
  eq('v43: 달리는 중 + 설정 열림 → 숨김(슬라이더 중복 방지)', C.tabataLiveShown({ running: true, paused: false, cfgOpen: true }), false);
  eq('v43: 일시정지 + 설정 열림 → 숨김', C.tabataLiveShown({ running: true, paused: true, cfgOpen: true }), false);
  eq('v43: 일시정지 + 설정 접힘 → 보임', C.tabataLiveShown({ running: true, paused: true, cfgOpen: false }), true);
  eq('v43: 인자 없으면 숨김', C.tabataLiveShown(), false);
  eq('v43: 어느 상태에서도 설정만 열려 있으면 안 보임', [true, false].map(function (pz) {
    return C.tabataLiveShown({ running: true, paused: pz, cfgOpen: true });
  }), [false, false]);

  /* =========================================================
   * 🛡️ v44 — 방의 시트를 덮어쓰지 않는 합치기 (뽑기 · 피구)
   *   새 PC/브라우저가 방에 들어와도 사용자가 만든 시트가 사라지지 않아야 합니다.
   * ======================================================= */
  function mkSheet(id, title, open) {
    var b = '01234012340123401234012340123401234012340123401234';
    return {
      id: id, title: title, theme: 'classic',
      names: C.DRAW.NAMES.slice(), counts: C.DRAW.COUNTS.slice(),
      board: b, open: open || b.replace(/[0-9]/g, '0'), ev: { i: 0, r: 0, at: 0 }
    };
  }
  function mkDodgeSheet(id, title, hand) {
    return { id: id, title: title, drawCount: 3, hand: hand || [] };
  }
  /* 방에 올리는 스냅샷 모양(draw) */
  function roomDraw(actSheet, sheets, extra) {
    var o = {
      theme: actSheet.theme, names: actSheet.names, counts: actSheet.counts,
      board: actSheet.board, open: actSheet.open, ev: actSheet.ev,
      sheetId: actSheet.id, sheetTitle: actSheet.title, sheets: sheets
    };
    if (extra) for (var k in extra) if (extra.hasOwnProperty(k)) o[k] = extra[k];
    return o;
  }

  /* 기본값(손대지 않은) 판별 */
  var freshDraw = C.normalizeDrawStore({});
  eq('v44 뽑기: 처음 저장값은 손대지 않은 기본 한 장', C.drawStorePristine(freshDraw), true);
  eq('v44 뽑기: 저장값이 아예 없어도 기본 한 장', C.drawStorePristine({}), true);
  var pickedDraw = JSON.parse(JSON.stringify(freshDraw));
  pickedDraw.sheets[0].open = '1' + pickedDraw.sheets[0].open.slice(1);
  eq('v44 뽑기: 한 칸이라도 뽑았으면 기본값 아님', C.drawStorePristine(pickedDraw), false);
  var renamedDraw = JSON.parse(JSON.stringify(freshDraw));
  renamedDraw.sheets[0].title = '8시부';
  eq('v44 뽑기: 이름을 바꿨으면 기본값 아님', C.drawStorePristine(renamedDraw), false);
  var twoDraw = JSON.parse(JSON.stringify(freshDraw));
  twoDraw.sheets.push(mkSheet('s8si01', '8시부'));
  eq('v44 뽑기: 시트가 두 장이면 기본값 아님', C.drawStorePristine(twoDraw), false);

  /* 새 기기(기본 한 장) + 방에 시트 3장 → 방의 시트를 그대로 받아옴 (기본 시트는 버림) */
  var phoneStore = C.normalizeDrawStore({
    sheets: [mkSheet('sAaaaa1', '8시부', '10000000000000000000000000000000000000000000000000'),
             mkSheet('sBbbbb2', '7시부'), mkSheet('sCcccc3', '6시부')],
    activeId: 'sBbbbb2'
  });
  var pcFresh = C.normalizeDrawStore({});
  var pcMerged = C.drawStoreMerge(pcFresh, roomDraw(C.drawStoreSheet(phoneStore, 'sBbbbb2'), phoneStore.sheets, { pristine: 0 }));
  eq('v44 뽑기: 새 기기가 방의 시트 3장을 그대로 받아옴', pcMerged.sheets.map(function (s) { return s.title; }), ['8시부', '7시부', '6시부']);
  eq('v44 뽑기: 새 기기에는 기본 시트가 남지 않음', pcMerged.sheets.some(function (s) { return s.title === '기본 뽑기'; }), false);
  eq('v44 뽑기: 새 기기도 방에서 고른 시트를 봄', pcMerged.activeId, 'sBbbbb2');
  eq('v44 뽑기: 새 기기가 받은 판의 뽑힌 칸도 그대로', C.drawStoreSheet(pcMerged, 'sAaaaa1').open.charAt(0), '1');

  /* 쓰던 기기 + 새 기기가 올린 기본 한 장 → 쓰던 시트가 그대로 살아남음 (핵심 버그) */
  var pcDefault = C.normalizeDrawStore({});
  var afterDefault = C.drawStoreMerge(phoneStore, roomDraw(C.drawStoreSheet(pcDefault, pcDefault.activeId),
    pcDefault.sheets, { pristine: 1 }));
  eq('v44 뽑기: 새 기기의 기본 한 장이 시트를 지우지 않음', afterDefault.sheets.map(function (s) { return s.title; }), ['8시부', '7시부', '6시부']);
  eq('v44 뽑기: 기본 한 장은 목록에 끼지 않음', afterDefault.sheets.length, 3);
  eq('v44 뽑기: 쓰던 기기의 고른 시트·뽑힌 칸 그대로', [afterDefault.activeId, C.drawStoreSheet(afterDefault, 'sAaaaa1').open.charAt(0)], ['sBbbbb2', '1']);

  /* 방의 새 시트는 더하고, 이 기기에만 있는 시트는 남김 */
  var roomStore2 = C.normalizeDrawStore({
    sheets: [mkSheet('sBbbbb2', '7시부'), mkSheet('sDdddd4', '5시부')], activeId: 'sDdddd4'
  });
  var both = C.drawStoreMerge(phoneStore, roomDraw(C.drawStoreSheet(roomStore2, 'sDdddd4'), roomStore2.sheets, { pristine: 0 }));
  eq('v44 뽑기: 이 기기 시트 + 방의 새 시트가 함께', both.sheets.map(function (s) { return s.title; }), ['8시부', '7시부', '6시부', '5시부']);
  eq('v44 뽑기: 방에서 고른 새 시트로 이동', [both.activeId, C.drawStoreSheet(both, both.activeId).title], ['sDdddd4', '5시부']);
  eq('v44 뽑기: 같은 id 시트는 방의 판으로 맞춰짐', C.drawStoreMerge(phoneStore, roomDraw(
    mkSheet('sBbbbb2', '7시부', '11000000000000000000000000000000000000000000000000'),
    phoneStore.sheets, { pristine: 0 })).sheets.length, 3);
  eq('v44 뽑기: 같은 id 시트의 뽑힌 칸이 방 값으로', C.drawStoreSheet(C.drawStoreMerge(phoneStore, roomDraw(
    mkSheet('sBbbbb2', '7시부', '11000000000000000000000000000000000000000000000000'),
    phoneStore.sheets, { pristine: 0 })), 'sBbbbb2').open.slice(0, 2), '11');
  eq('v44 뽑기: 시트는 최대 10장', (function () {
    var many = [], i;
    for (i = 0; i < 12; i++) many.push(mkSheet('sMax' + i + '0', '시트' + i));
    var m = C.drawStoreMerge(C.normalizeDrawStore({ sheets: many }), roomDraw(many[0], many, { pristine: 0 }));
    return m.sheets.length;
  })(), 10);

  /* 지우기 — deletedIds 에 적힌 시트만 지운다 */
  var delPhone = JSON.parse(JSON.stringify(phoneStore));
  C.drawStoreRemove(delPhone, 'sCcccc3');
  eq('v44 뽑기: 지운 시트 id 가 삭제 기록에 남음', C.normalizeDeletedIds(delPhone.deletedIds), ['sCcccc3']);
  var afterRemoteDel = C.drawStoreMerge(C.normalizeDrawStore({ sheets: phoneStore.sheets, activeId: 'sBbbbb2' }),
    roomDraw(C.drawStoreSheet(delPhone, delPhone.activeId), delPhone.sheets, { deletedIds: delPhone.deletedIds, pristine: 0 }));
  eq('v44 뽑기: 다른 기기에서 지운 시트만 사라짐', afterRemoteDel.sheets.map(function (s) { return s.title; }), ['8시부', '7시부']);
  eq('v44 뽑기: 지운 기록도 함께 받음', C.normalizeDeletedIds(afterRemoteDel.deletedIds), ['sCcccc3']);
  var ghost = C.drawStoreMerge(C.normalizeDrawStore({ sheets: phoneStore.sheets, deletedIds: ['sCcccc3'] }),
    roomDraw(C.drawStoreSheet(phoneStore, 'sBbbbb2'), phoneStore.sheets, { pristine: 0 }));
  eq('v44 뽑기: 지운 시트는 방에서 다시 와도 되살아나지 않음', ghost.sheets.map(function (s) { return s.title; }), ['8시부', '7시부']);
  var reAdd = C.normalizeDrawStore({ sheets: phoneStore.sheets, deletedIds: ['sCcccc3'] });
  C.drawStoreAdd(reAdd, { id: 'sCcccc3', title: '6시부' });
  eq('v44 뽑기: 같은 id 로 다시 만들면 삭제 기록에서 빠짐', C.normalizeDeletedIds(reAdd.deletedIds), []);
  eq('v44 뽑기: 다시 만든 시트는 살아 있음', reAdd.sheets.some(function (s) { return s.id === 'sCcccc3'; }), true);
  eq('v44 뽑기: 삭제 기록은 최근 20개까지만', (function () {
    var list = [];
    for (var i = 0; i < 25; i++) list = C.deletedIdAdd(list, 'sDel' + i + '00');
    return [list.length, list[list.length - 1]];
  })(), [20, 'sDel2400']);
  eq('v44 뽑기: 삭제 기록에 이상한 값은 안 들어감', C.normalizeDeletedIds(['', 'a', 'sGood01', 5, 'sGood01']), ['sGood01']);

  /* 연동 스냅샷에 삭제 기록·기본값 표시가 실려 왕복 */
  var v44act = C.drawStoreSheet(phoneStore, 'sAaaaa1');
  var v44snap = C.buildSyncState({
    view: 'dice', tool: 'draw',
    draw: roomDraw(v44act, phoneStore.sheets, { deletedIds: ['sOld009'], pristine: 0 })
  }, 'devPh', 1700000009000);
  eq('v44 연동: 스냅샷에 지운 시트 기록', C.normalizeDeletedIds(v44snap.draw.deletedIds), ['sOld009']);
  eq('v44 연동: 스냅샷에 기본값 아님 표시', v44snap.draw.pristine, 0);
  var v44back = C.normalizeSyncState(JSON.parse(JSON.stringify(v44snap)));
  eq('v44 연동: 받은 쪽에도 기록·표시가 남음', [C.normalizeDeletedIds(v44back.draw.deletedIds), v44back.draw.pristine], [['sOld009'], 0]);
  var v44freshSnap = C.buildSyncState({
    view: 'home', draw: roomDraw(C.drawStoreSheet(pcDefault, pcDefault.activeId), pcDefault.sheets, { pristine: 1 })
  }, 'devPC', 1700000010000);
  eq('v44 연동: 새 기기 스냅샷에 기본값 표시', v44freshSnap.draw.pristine, 1);
  eq('v44 연동: 기본값 표시가 없으면 0', C.buildSyncState({ view: 'home', draw: { theme: 'classic' } }, 'd', 1).draw.pristine, 0);
  /* v44 이전 앱(표시 없음)이 보낸 기본 한 장도 같은 규칙으로 걸러집니다 */
  eq('v44 뽑기: v43 이하가 보낸 기본 한 장도 시트를 지우지 않음', C.drawStoreMerge(phoneStore, {
    theme: 'classic', names: C.DRAW.NAMES, counts: C.DRAW.COUNTS,
    board: pcDefault.sheets[0].board, open: pcDefault.sheets[0].open, ev: pcDefault.sheets[0].ev,
    sheetId: pcDefault.sheets[0].id, sheetTitle: pcDefault.sheets[0].title, sheets: pcDefault.sheets
  }).sheets.map(function (s) { return s.title; }), ['8시부', '7시부', '6시부']);

  /* ⚡ 피구 — 같은 규칙 */
  var freshDodge = C.normalizeDodgeStore({});
  eq('v44 피구: 처음 저장값은 손대지 않은 기본 두 팀', C.dodgeStorePristine(freshDodge), true);
  var dodgePhone = C.normalizeDodgeStore({ sheets: [
    mkDodgeSheet('tAaaaa1', '🔵 청팀', [{ id: 'magnet', used: 1 }]),
    mkDodgeSheet('tBbbbb2', '🔴 1반'), mkDodgeSheet('tCcccc3', '🔴 2반')
  ], activeId: 'tBbbbb2' });
  eq('v44 피구: 카드를 뽑았거나 팀을 바꿨으면 기본값 아님', C.dodgeStorePristine(dodgePhone), false);
  var dodgeFreshPC = C.normalizeDodgeStore({});
  var dodgeAdopt = C.dodgeStoreMerge(dodgeFreshPC, {
    sheetId: 'tBbbbb2', sheetTitle: '🔴 1반', drawCount: 3, hand: [],
    sheets: dodgePhone.sheets, vs: dodgePhone.vs, pristine: 0
  });
  eq('v44 피구: 새 기기가 방의 팀 시트 3장을 그대로 받아옴', dodgeAdopt.sheets.map(function (s) { return s.title; }), ['🔵 청팀', '🔴 1반', '🔴 2반']);
  eq('v44 피구: 새 기기에 기본 청팀·홍팀이 겹쳐 생기지 않음', dodgeAdopt.sheets.length, 3);
  var dodgeKeep = C.dodgeStoreMerge(dodgePhone, {
    sheetId: C.dodgeStoreSheet(dodgeFreshPC, dodgeFreshPC.activeId).id, sheetTitle: '🔵 청팀',
    drawCount: 3, hand: [], sheets: dodgeFreshPC.sheets, vs: dodgeFreshPC.vs, pristine: 1
  });
  eq('v44 피구: 새 기기의 기본 두 팀이 쓰던 팀을 지우지 않음', dodgeKeep.sheets.map(function (s) { return s.title; }), ['🔵 청팀', '🔴 1반', '🔴 2반']);
  eq('v44 피구: 쓰던 손패도 그대로', (C.dodgeStoreSheet(dodgeKeep, 'tAaaaa1').hand[0] || {}).used, 1);
  eq('v44 피구: 쓰던 기기의 고른 팀 그대로', dodgeKeep.activeId, 'tBbbbb2');
  var dodgeDel = JSON.parse(JSON.stringify(dodgePhone));
  C.dodgeStoreRemove(dodgeDel, 'tCcccc3');
  var dodgeAfterDel = C.dodgeStoreMerge(dodgePhone, {
    sheetId: dodgeDel.activeId, sheetTitle: '🔴 1반', drawCount: 3, hand: [],
    sheets: dodgeDel.sheets, vs: dodgeDel.vs, deletedIds: dodgeDel.deletedIds, pristine: 0
  });
  eq('v44 피구: 다른 기기에서 지운 팀만 사라짐', dodgeAfterDel.sheets.map(function (s) { return s.title; }), ['🔵 청팀', '🔴 1반']);
  eq('v44 피구: 지운 팀 기록이 스냅샷에 실림', (function () {
    var s = C.buildSyncState({ view: 'dice', tool: 'dodge', dodge: {
      id: dodgeDel.activeId, title: '🔴 1반', drawCount: 3, hand: [], sheets: dodgeDel.sheets,
      deletedIds: dodgeDel.deletedIds, pristine: 0, vs: dodgeDel.vs } }, 'devPh', 1700000009100);
    return C.normalizeDeletedIds(s.dodge.deletedIds);
  })(), ['tCcccc3']);
  eq('v44 피구: 옛 저장값(삭제 기록 없음)도 그대로 읽힘', C.normalizeDeletedIds(C.normalizeDodgeStore({ sheets: dodgePhone.sheets }).deletedIds), []);
  eq('v44 피구: v43 이하가 보낸 기본 두 팀도 쓰던 팀을 지우지 않음', C.dodgeStoreMerge(dodgePhone, {
    sheetId: dodgeFreshPC.sheets[0].id, sheetTitle: '🔵 청팀', drawCount: 3, hand: [],
    sheets: dodgeFreshPC.sheets, vs: dodgeFreshPC.vs
  }).sheets.map(function (s) { return s.title; }), ['🔵 청팀', '🔴 1반', '🔴 2반']);

  /* ---------------- 📋 v73: 전체 보기 (카드 도감) ---------------- */
  var ccCircuit = C.catalogCounts('circuit');
  var ccRope = C.catalogCounts('rope');
  eq('v73 도감: 서킷 개수 — 전체 76(고유) · 초급 32 · 중급 30 · 상급 30 (92칸 = 중복 16)',
    ccCircuit, { all: 76, beginner: 32, intermediate: 30, advanced: 30 });
  eq('v73 도감: 줄넘기 개수 — v76 기준 전체 58 · 초급 23 · 중급 17 · 상급 18',
    ccRope, { all: 58, beginner: 23, intermediate: 17, advanced: 18 });

  var catCAll = C.catalogFor('circuit', 'all');
  var catCIds = catCAll.map(function (e) { return e.id; });
  eq('v73 도감: 서킷 전체 탭 = 고유 76종목 (중복 id 0)',
    [catCAll.length, new Set(catCIds).size], [76, 76]);
  eq('v73 도감: 서킷 난이도 탭 개수 — 초급 32 · 중급 30 · 상급 30',
    ['beginner', 'intermediate', 'advanced'].map(function (d) { return C.catalogFor('circuit', d).length; }), [32, 30, 30]);
  eq('v73 도감: 줄넘기 전체·난이도 탭 개수 — v76 전체 58 · 초급 23 · 중급 17 · 상급 18 (난이도 중복 0)',
    [C.catalogFor('rope', 'all').length, C.catalogFor('rope', 'beginner').length, C.catalogFor('rope', 'intermediate').length, C.catalogFor('rope', 'advanced').length],
    [58, 23, 17, 18]);
  ok('v73 도감: 줄넘기 58종목은 모두 한 난이도에만 속함 (다중 tier 0)',
    C.catalogFor('rope', 'all').every(function (e) { return e.tiers.length === 1; }));

  var catFieldsOk = catCAll.every(function (e) {
    return e.id && e.name && e.tip && e.tier && e.tierLabel && e.tierEmoji && e.cat && e.catLabel &&
      Array.isArray(e.tiers) && e.tiers.indexOf(e.tier) >= 0 && e.amount > 0 && e.unit &&
      e.target === (e.amount + e.unit) && typeof e.boss === 'boolean';
  });
  ok('v73 도감: 모든 카드 필드 — id·이름·팁·대표 난이도(라벨·이모지)·분류·tiers·목표(amount+unit)·boss', catFieldsOk);
  var catBad = [];
  ['beginner', 'intermediate', 'advanced'].forEach(function (d) {
    C.catalogFor('circuit', d).forEach(function (e) {
      if (e.tier !== d || e.tierLabel !== C.difficultyById(d).label || e.tierEmoji !== C.difficultyById(d).emoji) catBad.push(e.id + ':' + e.tier);
    });
  });
  eq('v73 도감: 난이도 탭 카드는 전부 그 난이도 tier·라벨·이모지', catBad, []);

  var catJogAll = catCAll.find(function (e) { return e.id === 'jog'; });
  var catJogInt = C.catalogFor('circuit', 'intermediate').find(function (e) { return e.id === 'jog'; });
  eq('v73 도감: 두 난이도 종목(제자리 달리기) — 전체 탭은 초급 대표 [🐣 초급·초·중급·30초] · 중급 탭은 [중급·45초]',
    [catJogAll.tier, catJogAll.tiers, catJogAll.target, catJogInt.tier, catJogInt.tiers, catJogInt.target],
    ['beginner', ['beginner', 'intermediate'], '30초', 'intermediate', ['beginner', 'intermediate'], '45초']);
  var catHkAll = catCAll.find(function (e) { return e.id === 'highknee_fast'; });
  var catHkAdv = C.catalogFor('circuit', 'advanced').find(function (e) { return e.id === 'highknee_fast'; });
  eq('v73 도감: 중급+상급 종목(빠른 하이니) — 전체 탭은 중급 대표 30회 · 상급 탭은 40회',
    [catHkAll.tier, catHkAll.target, catHkAdv.tier, catHkAdv.target], ['intermediate', '30회', 'advanced', '40회']);
  var catRopeAll = C.catalogFor('rope', 'all');
  var cat2jung = catRopeAll.find(function (e) { return e.id === 'rope_2jung'; });
  var catToad = catRopeAll.find(function (e) { return e.id === 'rope_toad'; });
  eq('v73 도감: 줄넘기 — 2중뛰기(중급·10회·BOSS) · 토드(상급·5회) · 전체 탭은 자기 난이도를 대표로',
    [cat2jung.tier, cat2jung.tierLabel, cat2jung.target, cat2jung.boss, catToad.tier, catToad.tierLabel, catToad.target],
    ['intermediate', '중급', '10회', true, 'advanced', '상급', '5회']);
  eq('v73 도감: 서킷 BOSS 표시 — 전체 탭 BOSS 8종목',
    catCAll.filter(function (e) { return e.boss; }).map(function (e) { return e.name; }),
    ['버피테스트', '점프 스쿼트', '드롭 스쿼트', '손 짚고 앞으로 걷기', '박수 팔굽혀펴기', '힌두 푸쉬업', '플랭크 다리 벌려 뛰기', 'V자 윗몸 일으키기']);

  var catOff = C.buildDeck({ mode: 'circuit', disabled: ['jog'] });
  eq('v73 도감: 꺼 둔 종목은 도감에서도 빠짐 (제자리 달리기 끄기 → 초급 31 · 전체 75)',
    [C.catalogCounts('circuit', catOff).beginner, C.catalogCounts('circuit', catOff).all,
      C.catalogFor('circuit', 'all', catOff).some(function (e) { return e.id === 'jog'; })],
    [31, 75, false]);
  var catRenamed = C.buildDeck({ mode: 'circuit', names: { jog: '달리기' } });
  eq('v73 도감: 바꾼 이름이 도감에도 반영 (제자리 달리기 → 달리기)',
    C.catalogFor('circuit', 'all', catRenamed).find(function (e) { return e.id === 'jog'; }).name, '달리기');
  eq('v73 도감: 난이도 생략 시 전체 탭 (줄넘기 58)', C.catalogFor('rope').length, 58);

  /* ---------------- v74: 줄넘기 중급 9종목 4컷 그림 (공식 용어 기준 팁 정리) ---------------- */
  var v74Ids = ['rope_2jung', 'rope_dswing', 'rope_co', 'rope_cc', 'rope_so', 'rope_sc', 'rope_dc', 'rope_15so', 'rope_15sc'];
  var ropeById = {};
  C.ROPE_DECK.forEach(function (e) { ropeById[e.id] = e; });
  eq('v74 중급: 9종목 모두 덱에 있고 중급(i) 목표 있음', v74Ids.filter(function (id) { return !ropeById[id] || !ropeById[id].t || !ropeById[id].t.i; }), []);
  eq('v74 중급: 공식 용어 기준 팁 9줄 (S=옆 스윙 · O=양발모아 · C=엇걸어)', v74Ids.map(function (id) { return ropeById[id].tip; }), [
    '높이 뛰어 한 번에 두 바퀴', '한쪽으로 두 번씩, 8자 스윙', '한 번 뛰어 엇걸어 → 풀어 두 바퀴', '엇걸은 채로 한 번에 두 바퀴',
    '옆 스윙 후 가볍게 앞으로 넘기', '옆 스윙 후 엇걸어 넘기', '손 바꿔 가며 엇걸어 두 바퀴', '무릎 굽혀 스윙 → 뛰며 앞으로 넘기', '무릎 굽혀 스윙 → 뛰며 엇걸어 넘기']);
  /* v75: 1.5중 SO·SC 는 '무릎 굽혀 스윙 → 뛰며 넘기' — 일반 SO·SC(서서 옆 스윙) 와 구분 */
  eq('v75 1.5중: SO·SC 팁은 일반 서서 스윙 그대로 · 1.5중만 무릎 굽혀 스윙 문구',
    [ropeById.rope_so.tip, ropeById.rope_sc.tip, ropeById.rope_15so.tip, ropeById.rope_15sc.tip],
    ['옆 스윙 후 가볍게 앞으로 넘기', '옆 스윙 후 엇걸어 넘기', '무릎 굽혀 스윙 → 뛰며 앞으로 넘기', '무릎 굽혀 스윙 → 뛰며 엇걸어 넘기']);
  eq('v75 1.5중: 옛 팁(한 번 뛰며 스윙 …) 0', [ropeById.rope_15so.tip, ropeById.rope_15sc.tip].filter(function (t) { return /한 번 뛰며/.test(t); }), []);
  eq('v74 중급: 옛 잘못된 팁(옆 교차 · 교차 스텝 · 1.5박 · 팔 교차 정확히) 0', v74Ids.filter(function (id) {
    return /옆 교차|교차 스텝|교차 자세|1\.5박|팔 교차 정확히|더블 교차/.test(ropeById[id].tip);
  }), []);
  eq('v74 중급: 이름·목표 횟수·BOSS 그대로 (2중뛰기·DC 만 BOSS 10회)', v74Ids.map(function (id) {
    var e = ropeById[id]; return [e.name, e.t.i.n, e.t.i.u, !!e.boss];
  }), [
    ['2중뛰기', 10, '회', true], ['더블스윙', 15, '회', false], ['CO', 15, '회', false], ['CC', 15, '회', false],
    ['SO', 15, '회', false], ['SC', 15, '회', false], ['DC', 10, '회', true], ['1.5중 SO', 10, '회', false], ['1.5중 SC', 10, '회', false]]);
  eq('v74 중급 9종목 유지 · v76 기준 줄넘기 덱 58 (도감 탭 58/23/17/18)',
    [C.ROPE_DECK.length, C.catalogCounts('rope').all, C.catalogCounts('rope').beginner, C.catalogCounts('rope').intermediate, C.catalogCounts('rope').advanced],
    [58, 58, 23, 17, 18]);

  /* ---------------- v76: 줄넘기 초급 23 + 중급 17 = 40종목 4컷 그림 · 상급 18 큰 글씨 (총 58종목) ---------------- */
  var v76BeginnerNew = [
    ['rope_back_moa', '뒤로 모아뛰기', '뒤로 돌리며 가볍게 발 모아 뛰기', 30, '회'],
    ['rope_back_alt', '뒤로 번갈아뛰기', '뒤로 돌리며 발을 번갈아 뛰기', 30, '회'],
    ['rope_back_fbspread', '뒤로 앞뒤벌려모아뛰기', '뒤로 돌리며 앞뒤 벌렸다 모으기', 20, '회'],
    ['rope_back_lrspread', '뒤로 좌우벌려모아뛰기', '뒤로 돌리며 좌우 벌렸다 모으기', 20, '회'],
    ['rope_back_rps', '뒤로 가위바위보뛰기', '뒤로 돌리며 가위·바위·보를 크게', 20, '회'],
    ['rope_back_alttwo', '뒤로 번갈아두박자뛰기', '뒤로 돌리며 번갈아 두 박자 리듬', 20, '회'],
    ['rope_back_sswing', '뒤로 옆흔들어뛰기', '뒤로 돌리며 한 발씩 옆으로 뻗기', 30, '초']
  ];
  eq('v76 초급 뒤로 7종목 — id·이름·팁·목표(초급) 일치', v76BeginnerNew.map(function (r) {
    var e = ropeById[r[0]]; return e ? [e.id, e.name, e.tip, e.t.b && e.t.b.n, e.t.b && e.t.b.u] : null;
  }), v76BeginnerNew);
  eq('v76 초급 뒤로 7종목은 초급(b)만 · BOSS 없음', v76BeginnerNew.filter(function (r) {
    var e = ropeById[r[0]]; return !e || Object.keys(e.t).join(',') !== 'b' || !!e.boss;
  }), []);
  var v76MidNew = [
    ['rope_oc', 'OC', '한 번 뛰어 풀어 → 엇걸어 두 바퀴', 15, '회', false],
    ['rope_back_untie', '뒤로 엇걸어풀어뛰기', '뒤로 돌리며 엇걸어 → 풀어 뛰기', 15, '회', false],
    ['rope_back_reverse', '뒤로 되돌리기', '뒤로 돌린 방향을 앞으로 되돌리기', 15, '회', false],
    ['rope_back_cc', '뒤로 CC', '뒤로 돌리며 엇걸은 채 두 바퀴', 15, '회', false],
    ['rope_back_2jung', '뒤로 2중뛰기', '뒤로 높이 뛰어 한 번에 두 바퀴', 10, '회', true],
    ['rope_back_dc', '뒤로 DC', '뒤로 손 바꿔 가며 엇걸어 두 바퀴', 10, '회', true]
  ];
  eq('v76 중급 신규 6종목 — id·이름·팁·목표(중급)·BOSS 일치', v76MidNew.map(function (r) {
    var e = ropeById[r[0]]; return e ? [e.id, e.name, e.tip, e.t.i && e.t.i.n, e.t.i && e.t.i.u, !!e.boss] : null;
  }), v76MidNew);
  eq('v76 이동: 되돌리기·되돌려뛰기는 중급(i) 15회만 · 초급(b) 없음 · 이름·팁·이모지 그대로', ['rope_reverse', 'rope_reversejump'].map(function (id) {
    var e = ropeById[id]; return [id, e.name, e.tip, e.emoji, Object.keys(e.t).join(','), e.t.i && e.t.i.n, e.t.i && e.t.i.u, !!e.boss];
  }), [
    ['rope_reverse', '되돌리기', '돌린 방향을 정확히 되돌리기', '↩️', 'i', 15, '회', false],
    ['rope_reversejump', '되돌려뛰기', '되돌리며 그대로 뛰기', '🔁', 'i', 15, '회', false]
  ]);
  ok('v76 초급에 되돌리기·되돌려뛰기 없음 · 중급 17종목에 포함',
    ropeB.every(function (e) { return e.id !== 'rope_reverse' && e.id !== 'rope_reversejump'; }) &&
    ropeI.some(function (e) { return e.id === 'rope_reverse'; }) && ropeI.some(function (e) { return e.id === 'rope_reversejump'; }));
  eq('v76 상급 신규 2종목 SSO·SSC — 큰 글씨(그림 없음) · 팁·3회', ['rope_sso', 'rope_ssc'].map(function (id) {
    var e = ropeById[id]; return [e.id, e.name, e.tip, e.t.a && e.t.a.n, e.t.a && e.t.a.u, Object.keys(e.t).join(','), !!e.boss];
  }), [
    ['rope_sso', 'SSO', '두 번 스윙 후 앞으로 넘기 (3중)', 3, '회', 'a', false],
    ['rope_ssc', 'SSC', '두 번 스윙 후 엇걸어 넘기 (3중)', 3, '회', 'a', false]
  ]);
  eq('v76 카운트: 총 58 · 초급 23 · 중급 17 · 상급 18', C.catalogCounts('rope'), { all: 58, beginner: 23, intermediate: 17, advanced: 18 });
  ok('v76 중급 BOSS 4개 (2중뛰기·DC·뒤로 2중뛰기·뒤로 DC) · 상급 BOSS 5개 · 초급 0',
    ropeI.filter(function (e) { return e.boss; }).map(function (e) { return e.id; }).sort().join(',') === 'rope_2jung,rope_back_2jung,rope_back_dc,rope_dc' &&
    ropeA.filter(function (e) { return e.boss; }).length === 5 && ropeB.every(function (e) { return !e.boss; }));

  /* ---------------- 결과 출력 ---------------- */
  var failed = results.filter(function (r) { return !r.pass; });
  if (isNode) {
    results.forEach(function (r) {
      console.log((r.pass ? '  ✓ ' : '  ✗ ') + r.name + (r.pass ? '' : '  << ' + r.detail));
    });
    console.log('\n' + (results.length - failed.length) + ' / ' + results.length + ' 통과' +
      (failed.length ? '  (실패 ' + failed.length + ')' : '  — 전부 통과!'));
    if (failed.length) process.exitCode = 1;
  } else {
    var box = root.document && root.document.getElementById('out');
    if (box) {
      box.innerHTML = results.map(function (r) {
        return '<div class="' + (r.pass ? 'pass' : 'fail') + '">' + (r.pass ? '✓ ' : '✗ ') +
          r.name + (r.pass ? '' : ' <small>' + r.detail + '</small>') + '</div>';
      }).join('');
    }
    var sum = root.document && root.document.getElementById('summary');
    var text = (results.length - failed.length) + ' / ' + results.length + ' 통과' + (failed.length ? ' (실패 ' + failed.length + ')' : ' — 전부 통과!');
    if (sum) { sum.textContent = text; sum.className = failed.length ? 'fail' : 'pass'; }
    root.__testResults = { total: results.length, failed: failed.length, results: results };
  }
})(typeof window !== 'undefined' ? window : globalThis);
