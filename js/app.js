/*!
 * CIRCUIT PICK - 화면 조작
 * 카드 뽑기 · 뒤집기 · 서킷 타이머 · 종목 관리
 */
(function () {
  'use strict';

  var C = window.CircuitCore;
  var Sfx = window.Sfx;

  /* 기본 종목 일러스트 (img/ex/{id}.webp) — 내 종목·그림 없는 종목은 이모지 배지로 표시 */
  /* v47: 지금 실제 그림 파일이 있는 종목만 싱글 그림으로 (없는 파일을 <img> 로 걸지 않음) */
  /* v49: 2단계-B — 정적 1컷 홀드 6종 추가 (기마 서기·무릎 플랭크·한 발 균형·쪼그려 앉기·무릎 들고 버티기·가슴 들기) */
  /* v51: 초급 마지막 이모지 10종 완성 — 정적 1컷 3종(버드독·팔 돌리기·무릎 당기기) + 2컷 7세트 */
  /* v52: 중급 마지막 이모지 8종 완성 — 정적 1컷 2종(싱글 브릿지·발뒤꿈치 터치) + 애니 6세트(빠른 하이니·스텝 버피 3컷·제자리 뒤로 런지·스쿼트 펄스·플랭크 업다운·높게 앞차기) */
  /* v53 (피날레): 상급 마지막 이모지 14종목 완성 → 전체 76/76 종목 100% 일러스트 (남은 이모지 0) */
  var EX_ART_IDS = {
    armcircle: 1, bicycle: 1, birddog: 1, bridge: 1, burpee: 1, burpeefrontkick: 1, buttkick: 1, calf: 1, changestep: 1, chestlift: 1,
    clappush: 1, climber: 1, crossknee: 1, crunch: 1, deadbug: 1, deephold: 1, diamondpush: 1, dropsquat: 1, fastfeet: 1,
    flutterkick: 1, frogjump: 1, frontkick: 1, halfburpee: 1, heeltouch: 1, highfrontkick: 1, highknee_fast: 1, hindupush: 1, horsestance: 1,
    inchworm: 1, jackknife: 1, jog: 1, jumpingjack: 1, jumplunge: 1, jumpsquat: 1, kickhold: 1, kneeplank: 1, kneepushup: 1, legraise: 1, lunge: 1,
    lyingkneetuck: 1, onelegbalance: 1, pikepush: 1, pistolsquat: 1, plank: 1, plankjack: 1, plankupdown: 1, pushup: 1, reverselunge: 1,
    revlunge_straight: 1, russian: 1, scissorhop: 1, shouldertap: 1, sideplank: 1, singlebridge: 1,
    slowpush: 1, spiderclimber: 1, sprinter: 1, squat: 1, squatelbow: 1, squatpulse: 1, steptouch: 1, stepburpee: 1, sumo: 1, superman: 1,
    toetap: 1, tuckjump: 1, widejumpsquat: 1
  };
  var EX_ART = {};
  C.DECK.forEach(function (e) { if (EX_ART_IDS[e.id]) EX_ART[e.id] = 'img/ex/' + e.id + '.webp'; });

  /* v47: 2~3컷 애니메이션 캐릭터 (data-frames 를 가진 <img> 를 480ms 마다 순환) */
  /* v48: 2단계-A — 초급 기존 10종목 2컷 (시작 자세 → 동작 자세 · 유니온 크롭 480px 고정) */
  /* v49: 2단계-B — 플랭크는 정적 1컷(plank.webp)으로 되돌리고, 동적 5세트 추가
     (무릎 높이 들기 · 제자리 주먹 지르기 · 아래막기 · 몸통막기 · 얼굴막기) */
  /* v50: 17세트 전부 '위치·크기 0px 고정' — 컷마다 머리 중심 X=240 · 머리 크기(√면적) 일치 ·
     바닥선 y=450 · 좌우 대칭 7세트는 중심선(x=240) 기준 완전 좌우 반전 (480×480 WebP) */
  /* v51: steptouch '허리손' 4프레임 순환(중앙→왼발 옆딛기→중앙→오른발 반전) + 초급 7세트 추가 → 24세트 */
  /* v52: fastfeet(넓은 낮은 자세)·scissorhop(고정 옆모습) 재디자인 + 중급 6세트 추가 → 30세트 */
  /* v53 (피날레): 상급 마지막 14세트 추가 → 44세트 (전체 76종목 100% 일러스트) */
  /* v54: 남은 '움직이는' 정적 1컷 21종목 → 2~3컷 애니메이션 → 65세트 (진짜 정적 홀드 11종목은 1컷 유지 · 76/76 일러스트) */
  /* v55: reverselunge(뒤로 대각선 런지) 2컷 미러 → 6컷 순환 — 서기 → 왼발 중간 동작 → 깊은 커시 런지 → 서기 복귀 → 오른발 반전 2컷 */
  /* v57: reverselunge ②↔③ 무릎 각도 자연스럽게 수정 — ② 중간(왼발 들려 오른발목 뒤) · ③ 깊은 커시 런지(앞무릎 정면) 새 그림, 6컷 순환 유지 */
  /* v56: 5종목 2컷 → 4컷 순환 — bicycle·deadbug·heeltouch·russian·squatelbow (중립 _1 → 동작 _2 → 중립 _1 재사용 → 반대 동작 _3 · 팔 크게 돌리기 제외) */
  /* v58: heeltouch(누워서 발뒤꿈치 터치) 4컷 → 2컷 반복 [_1 준비 → _2 같은쪽 손으로 같은쪽 뒤꿈치 터치] · reverselunge(뒤로 대각선 런지) 6컷 → 4컷 순환 [_1 서기 → _3 왼발 깊은 커시 런지 → _1 서기 → _5 오른발 깊은 커시 런지(= _3 미러)] — 중간 동작 _2·_4 제거 */
  /* v59: shouldertap(플랭크 어깨 터치) 2컷 → 4컷 순환 [_1 양 손 바닥 중립 → _2 오른손이 왼쪽 어깨 터치 → _1 → _3 왼손이 오른쪽 어깨 터치] · deadbug(누워서 팔다리 교차) 4컷 [_1 중립 → _2 앞다리 내려옴 + 먼팔 overhead → _1 → _3 뒷다리 내려옴 + 가까운팔 overhead] · sumo(와이드 스쿼트) 2컷 [_1 넓게 서기(허리손) ↔ _2 깊은 수모 스쿼트] 새 그림 */
  /* v60: 사범님 실제 시범 영상(9823.mp4) 막기 3종 4컷 — lowblock·midblock·highblock = [_1 예비 → _2 막기 → _3 ① 미러 → _4 ② 미러] (서기 정면 · 머리 X=240 · 바닥 450) · dropsquat 2→3컷 [_1 서기 → _2 드롭 스쿼트 손 바닥 → _3 공중 점프 양팔 위로] · plankjack 2컷 전완 플랭크 [_1 발 모아 ↔ _2 다리 활짝] 재디자인 */
  /* v62: bicycle(자전거 복근 운동) 4컷 → 2컷 [_1 앞다리 무릎 가슴으로 접고 뒤다리 쭉(낮게) ↔ _2 뒤다리 무릎 접고 앞다리 쭉] — 두 발이 같이 위아래로 까딱이던 문제 수정, 한쪽 무릎 접힘↔반대 다리 쭉이 480ms 마다 번갈아 교차 */
  /* v68 (Patch 1.0.68): 📖 게임식 스포트라이트 튜토리얼 (tour.js · 홈의 📖 튜토리얼 버튼 · 첫 방문 안내 카드) — 종목 그림·프레임 변경 없음 */
  var EX_FRAMES = {
    burpee: ['img/ex/burpee_1.webp', 'img/ex/burpee_2.webp', 'img/ex/burpee_1.webp', 'img/ex/burpee_3.webp'],
    jumpsquat: ['img/ex/jumpsquat_1.webp', 'img/ex/jumpsquat.webp'],
    toetap: ['img/ex/toetap_1.webp', 'img/ex/toetap_2.webp'],
    jog: ['img/ex/jog.webp', 'img/ex/jog_1.webp'],
    jumpingjack: ['img/ex/jumpingjack_1.webp', 'img/ex/jumpingjack.webp'],
    steptouch: ['img/ex/steptouch_1.webp', 'img/ex/steptouch_2.webp', 'img/ex/steptouch_1.webp', 'img/ex/steptouch_3.webp'],
    squat: ['img/ex/squat_1.webp', 'img/ex/squat.webp'],
    calf: ['img/ex/calf_1.webp', 'img/ex/calf.webp'],
    bridge: ['img/ex/bridge_1.webp', 'img/ex/bridge.webp'],
    superman: ['img/ex/superman_1.webp', 'img/ex/superman.webp'],
    crunch: ['img/ex/crunch_1.webp', 'img/ex/crunch.webp'],
    frontkick: ['img/ex/frontkick_1.webp', 'img/ex/frontkick.webp'],
    highknee_slow: ['img/ex/highknee_slow_1.webp', 'img/ex/highknee_slow_2.webp'],
    spotpunch: ['img/ex/spotpunch_1.webp', 'img/ex/spotpunch_2.webp'],
    lowblock: ['img/ex/lowblock_1.webp', 'img/ex/lowblock_2.webp', 'img/ex/lowblock_3.webp', 'img/ex/lowblock_4.webp'],
    midblock: ['img/ex/midblock_1.webp', 'img/ex/midblock_2.webp', 'img/ex/midblock_3.webp', 'img/ex/midblock_4.webp'],
    highblock: ['img/ex/highblock_1.webp', 'img/ex/highblock_2.webp', 'img/ex/highblock_3.webp', 'img/ex/highblock_4.webp'],
    buttkick: ['img/ex/buttkick_1.webp', 'img/ex/buttkick_2.webp'],
    fastfeet: ['img/ex/fastfeet_1.webp', 'img/ex/fastfeet_2.webp'],
    scissorhop: ['img/ex/scissorhop_1.webp', 'img/ex/scissorhop_2.webp'],
    /* v86 (Patch 1.0.86): changestep(제자리 체인지 스텝) 4컷 v3 — [_1 스탠스(오른발 앞) → _2 공중 점프 1 → _3 스탠스(왼발 앞) → _4 공중 점프 2] */
    changestep: ['img/ex/changestep_1.webp', 'img/ex/changestep_2.webp', 'img/ex/changestep_3.webp', 'img/ex/changestep_4.webp'],
    flutterkick: ['img/ex/flutterkick_1.webp', 'img/ex/flutterkick_2.webp'],
    kneepushup: ['img/ex/kneepushup_1.webp', 'img/ex/kneepushup_2.webp'],
    highknee_fast: ['img/ex/highknee_fast_1.webp', 'img/ex/highknee_fast_2.webp'],
    stepburpee: ['img/ex/stepburpee_1.webp', 'img/ex/stepburpee_2.webp', 'img/ex/stepburpee_3.webp'],
    revlunge_straight: ['img/ex/revlunge_straight_1.webp', 'img/ex/revlunge_straight_2.webp'],
    squatpulse: ['img/ex/squatpulse_1.webp', 'img/ex/squatpulse_2.webp'],
    /* v86 (Patch 1.0.86): plankupdown(플랭크 업다운) 3컷 — [_1 팔꿈치 플랭크 → _2 밀어 올리는 중간 → _3 하이 플랭크 → _2] */
    plankupdown: ['img/ex/plankupdown_1.webp', 'img/ex/plankupdown_2.webp', 'img/ex/plankupdown_3.webp', 'img/ex/plankupdown_2.webp'],
    highfrontkick: ['img/ex/highfrontkick_1.webp', 'img/ex/highfrontkick_2.webp'],
    /* v86 (Patch 1.0.86): halfburpee(반버피) 4컷 — [_1 쪼그려 손 짚기 → _2 두 발 뒤로 뻗기 → _3 하이 플랭크 → _4 두 발 당겨오기] */
    halfburpee: ['img/ex/halfburpee_1.webp', 'img/ex/halfburpee_2.webp', 'img/ex/halfburpee_3.webp', 'img/ex/halfburpee_4.webp'],
    /* v83 (Patch 1.0.83): 로토스코핑 3종 교체 — spiderclimber 3컷 점프 스위치 [_1 오른발 앞 → _2 공중 교차 → _3 왼발 앞 → _2] */
    spiderclimber: ['img/ex/spiderclimber_1.webp', 'img/ex/spiderclimber_2.webp', 'img/ex/spiderclimber_3.webp', 'img/ex/spiderclimber_2.webp'],
    frogjump: ['img/ex/frogjump_1.webp', 'img/ex/frogjump_2.webp'],
    widejumpsquat: ['img/ex/widejumpsquat_1.webp', 'img/ex/widejumpsquat_2.webp'],
    /* v86 (Patch 1.0.86): jumplunge(점프 런지) 3컷 — [_1 오른발 앞 런지 → _2 공중 홉 → _3 왼발 앞 런지 → _2] */
    jumplunge: ['img/ex/jumplunge_1.webp', 'img/ex/jumplunge_2.webp', 'img/ex/jumplunge_3.webp', 'img/ex/jumplunge_2.webp'],
    tuckjump: ['img/ex/tuckjump_1.webp', 'img/ex/tuckjump_2.webp'],
    pistolsquat: ['img/ex/pistolsquat_1.webp', 'img/ex/pistolsquat_2.webp'],
    diamondpush: ['img/ex/diamondpush_1.webp', 'img/ex/diamondpush_2.webp'],
    /* v86 (Patch 1.0.86): pikepush(파이크 푸쉬업) 3컷 — [_1 하이 파이크 준비 → _2 내려오는 중간 → _3 최저점 → _2] */
    pikepush: ['img/ex/pikepush_1.webp', 'img/ex/pikepush_2.webp', 'img/ex/pikepush_3.webp', 'img/ex/pikepush_2.webp'],
    slowpush: ['img/ex/slowpush_1.webp', 'img/ex/slowpush_2.webp'],
    /* v85 (Patch 1.0.85): jackknife(브이 싯업) 3컷 로토스코핑 — [_1 눕기 → _2 절반 올라오기 → _3 브이 정점 → _2 절반] */
    jackknife: ['img/ex/jackknife_1.webp', 'img/ex/jackknife_2.webp', 'img/ex/jackknife_3.webp', 'img/ex/jackknife_2.webp'],
    burpeefrontkick: ['img/ex/burpeefrontkick_1.webp', 'img/ex/burpeefrontkick_2.webp', 'img/ex/burpeefrontkick_3.webp'],
    pushup: ['img/ex/pushup_1.webp', 'img/ex/pushup_2.webp'],
    clappush: ['img/ex/clappush_1.webp', 'img/ex/clappush_2.webp'],
    climber: ['img/ex/climber_1.webp', 'img/ex/climber_2.webp'],
    sprinter: ['img/ex/sprinter_1.webp', 'img/ex/sprinter_2.webp'],
    sumo: ['img/ex/sumo_1.webp', 'img/ex/sumo_2.webp'],
    lunge: ['img/ex/lunge_1.webp', 'img/ex/lunge_2.webp'],
    reverselunge: ['img/ex/reverselunge_1.webp', 'img/ex/reverselunge_3.webp', 'img/ex/reverselunge_1.webp', 'img/ex/reverselunge_5.webp'],
    dropsquat: ['img/ex/dropsquat_1.webp', 'img/ex/dropsquat_2.webp', 'img/ex/dropsquat_3.webp'],
    /* v84 (Patch 1.0.84): squatelbow 4컷 v3 — [_1 깊은 스쿼트 → _2 오른 무릎↑ 왼손 머리 옆 → _3 = ① 복사 → _4 왼 무릎↑ 오른손 머리 옆] */
    squatelbow: ['img/ex/squatelbow_1.webp', 'img/ex/squatelbow_2.webp', 'img/ex/squatelbow_3.webp', 'img/ex/squatelbow_4.webp'],
    shouldertap: ['img/ex/shouldertap_1.webp', 'img/ex/shouldertap_2.webp', 'img/ex/shouldertap_1.webp', 'img/ex/shouldertap_3.webp'],
    /* v86 (Patch 1.0.86): inchworm(손 짚고 앞으로 걷기) 4컷 v2 — [_1 두 손 나란히 → _2 오른손 먼저 → _3 왼손이 더 앞으로 → _4 하이 플랭크 → _3 → _2] 6프레임 왕복 */
    inchworm: ['img/ex/inchworm_1.webp', 'img/ex/inchworm_2.webp', 'img/ex/inchworm_3.webp', 'img/ex/inchworm_4.webp', 'img/ex/inchworm_3.webp', 'img/ex/inchworm_2.webp'],
    /* v83: hindupush 4컷 파도 웨이브 [_1 다운독 → _2 다이브 → _3 스쿠프 → _4 코브라 → _3 → _2] */
    hindupush: ['img/ex/hindupush_1.webp', 'img/ex/hindupush_2.webp', 'img/ex/hindupush_3.webp', 'img/ex/hindupush_4.webp', 'img/ex/hindupush_3.webp', 'img/ex/hindupush_2.webp'],
    armcircle: ['img/ex/armcircle_1.webp', 'img/ex/armcircle_2.webp', 'img/ex/armcircle_3.webp'],
    bicycle: ['img/ex/bicycle_1.webp', 'img/ex/bicycle_2.webp'],
    russian: ['img/ex/russian_1.webp', 'img/ex/russian_2.webp', 'img/ex/russian_1.webp', 'img/ex/russian_3.webp'],
    deadbug: ['img/ex/deadbug_1.webp', 'img/ex/deadbug_2.webp', 'img/ex/deadbug_1.webp', 'img/ex/deadbug_3.webp'],
    crossknee: ['img/ex/crossknee_1.webp', 'img/ex/crossknee_2.webp'],
    heeltouch: ['img/ex/heeltouch_1.webp', 'img/ex/heeltouch_2.webp'],
    legraise: ['img/ex/legraise_1.webp', 'img/ex/legraise_2.webp'],
    plankjack: ['img/ex/plankjack_1.webp', 'img/ex/plankjack_2.webp'],
    /* v65 (Patch 1.0.65): 줄넘기 그림 모드 — 초급 8종목 4컷 (컷당 400ms · 승인 v2 3종목 + 새 초급 5종목)
       · 같은 그림은 파일 1장을 URL 로 공유: 점프+머리 위 = rope_lrspread_2 · 옆모습 공중 = rope_fbmove_2 · 좌우 벌려 = rope_lrspread_1
       · rope_lrmove = 정면 기본 바운스를 왼쪽(−20px) ↔ 오른쪽(+20px) 이동  ·  rope_alttwo = rope_alt 4컷을 [오른 발밑 → 오른 머리 위 → 왼 발밑 → 왼 머리 위] 두 박자 순서로 재배열
       v66 (Patch 1.0.66): 초급 나머지 10종목 4컷 추가 → 초급 18/18 완성 (새 그림 13장 · rope_*.webp 32장)
       · rope_lrspread 순서 교정: 모아(발밑 _3) → 공중(머리 위 _2) → 벌려(발밑 _1) → 공중(_2)
       · rope_moa = [_3 모아 ↔ _2 공중] · rope_rps = [_1 보 → _2 → _3 바위 → _2] (새 그림 0)
       · rope_untie = [_1 팔 X 교차 → _2 → _3 → _2] · rope_backmoa = [_1 뒤꿈치 뒤로 접기 → _2 → _3 → _2]
       · rope_fswing = [_1 앞쪽 고리 → fbmove_2 → _3 미러 → fbmove_2] · rope_sswing = [_1 옆 고리 오른쪽 → _2 → _3 미러 → _2]
       · rope_slow = [_3 ↔ _2 넓고 높은 아치] · rope_fast = [_1 ↔ _2 낮고 좁은 아치·웅크림] · rope_fswing·sswing 공중은 fbmove_2 / lrspread_2 재사용
       · rope_reverse = [_1 뒤꿈치 뒤로 + ↺ → _2 뒤로 도는 아치 + ↺] · rope_reversejump = [_1 뒤로 이동(+20) → _2 → _3 뒤로 이동(−20) → _2]
       v67 (Patch 1.0.67): 되돌리기·되돌려뛰기·뒤들어모아뛰기 영상(오늘도빡쌤 '되돌리기 배우기') 기준 교체 — ↺ 화살표 제거 · rope_*.webp 35장
       · rope_reverse(되돌리기) = [lrspread_3 앞으로 넘겨줌 → reverse_1 ★왼손 등 뒤(허리)·오른손 얼굴 옆 위, 줄이 머리 위로 → lrspread_1 양손 펴며 풀기 → reverse_2 = reverse_1 정확한 좌우 미러]
       · rope_reversejump(되돌려뛰기) = 되돌리기와 같은 손·줄 순서를 뛰면서 — 전 컷 공중(−18px·무릎 굽힘) [reversejump_1 공중 발밑 → reversejump_2 ★공중 되돌리기 자세 → reversejump_3 공중 양손 펴기 → reversejump_4 미러]
       · rope_backmoa(뒤들어모아뛰기) = 3/4 옆모습 통일 [backmoa_1 ★양 발뒤꿈치 뒤로 접기 + 줄 발밑 → fbmove_2 공중 머리 위 → backmoa_3 옆모습 모아 발밑 → fbmove_2]
       v69 (Patch 1.0.69): 되돌리기·되돌려뛰기 — 사범님 실사 시범 영상 프레임(downloads/reverse_ref/step1~3) 기준으로 4컷 전부 새 그림 교체 · rope_*.webp 37장
       · rope_reverse(되돌리기 · 서서 434) = [reverse_1 ★컷1 왼손 등 뒤(허리)·오른팔 몸 앞 가로질러 왼쪽 옆구리, 줄이 허리를 감음 → reverse_2 ★컷2 왼손 등 뒤 + 오른손 얼굴 바로 앞(눈 높이) 수직으로 감아 올림, 줄이 머리 위로 → reverse_3 컷3 양팔 양옆 위로 활짝 펴며 풀기, 줄 머리 위 아치 → reverse_4 = 컷2 정확한 좌우 미러(오른손 등 뒤 + 왼손 얼굴 앞)]
       · rope_reversejump(되돌려뛰기 · 공중 −18px=416 · 무릎 살짝 굽힘) = 되돌리기와 같은 4컷 손동작을 뛰면서 [reversejump_1 가로질러 허리 → reversejump_2 ★얼굴 앞 수직 올림 → reversejump_3 양팔 활짝 → reversejump_4 미러]
       v70 (Patch 1.0.70): 가위바위보뛰기 · 느린스윙 · 빠른스윙 — 사범님 실전 동작 기준으로 교체 · rope_*.webp 37장(참조 고유 37)
       · rope_rps(가위바위보뛰기) = [rps_1 ★컷1 앞뒤 벌려(3/4 앞모습, 한 발 앞·한 발 뒤) → lrspread_2 컷2 모아(공중·줄 머리 위) → lrspread_1 컷3 좌우 벌려(줄 발밑) → lrspread_2 컷4 모아(공중·줄 머리 위)]
       · rope_slow(느린스윙 · 컷당 800ms 천천히) · rope_fast(빠른스윙 · 컷당 240ms 빠르게) = 같은 양손 모아 옆 스윙 2컷 반복 [swing_1 오른쪽 옆 고리 ↔ swing_2 = 정확한 좌우 미러(왼쪽 옆 고리)]
       · 옛 fast_1·fast_2·slow_2(웅크린 아치) 3장은 EX_FRAMES·sw 프리캐시에서 빠짐(디스크 파일은 이력용으로 남김)
       v71 (Patch 1.0.71): 느린스윙·빠른스윙 = 진짜 4컷 8자(위·아래) 옆 스윙 — 줄이 위로 올라가는 컷 추가 · rope_*.webp 39장(참조 고유 39)
       · 둘 다 [swing_1 오른쪽 옆/아래 → swing_up_1 ★오른쪽 위(머리 위로 높이 솟는 고리) → swing_2 왼쪽 옆/아래(미러) → swing_up_2 ★왼쪽 위(정확한 미러)]
       · 컷당 rope_slow 700ms(천천히) · rope_fast 240ms(빠르게) — 700 은 80ms 배수가 아니어도 _cpNext 누적 타이머라 평균 700ms(720↔640 교대)
       v72 (Patch 1.0.72): 앞흔들어뛰기(킥스텝) · 옆흔들어뛰기(사이드 스텝) · 뒤들어모아뛰기(컬링 스텝) — 손 흔들기 오류를 한국줄넘기협회 공식 '발 동작'으로 교체 · rope_*.webp 42장(참조 고유 42 · 새 그림 3장 fswing_2·fswing_4·backmoa_4)
       · rope_fswing(앞흔들어뛰기) = 3/4 옆모습 [fswing_1 ★오른발 뒤로 접기(뒤꿈치 엉덩이 쪽·줄 발밑) → fswing_2 ★오른발 앞으로 툭 차기(줄 머리 위 아치) → fswing_3 = _1 정확한 좌우 미러(왼발 뒤로 접기) → fswing_4 = _2 미러(왼발 앞으로 툭)]
       · rope_sswing(옆흔들어뛰기) = 정면 [sswing_1 ★오른쪽 다리 옆으로 쭉 뻗기(발끝 아래·줄 발밑) → lrspread_2 모아(공중·머리 위 줄) → sswing_3 = _1 정확한 미러(왼쪽 다리 옆으로) → lrspread_2 모아]
       · rope_backmoa(뒤들어모아뛰기) = 3/4 옆모습 [backmoa_1 ★오른발 뒤로 접기(뒤꿈치 엉덩이 쪽·줄 발밑) → fbmove_2 양발 모아 공중(머리 위 줄) → backmoa_3 = _1 정확한 미러(왼발 뒤로 접기) → backmoa_4 = fbmove_2 정확한 미러(왼쪽 보기 공중·머리 위 줄)]
       · 컷당 400ms 그대로 · rope_slow/rope_fast 700ms/240ms 그대로
       v74 (Patch 1.0.74): 줄넘기 중급 9종목 4컷 그림 — 공식 용어 기준 (O=양발모아 · C=엇걸어 · S=옆 스윙 0.5중)
       · new master 1장: raw_v74/front_crossarms_over_v1 (팔 X 교차 + 청록 줄 머리 위 아치 + 공중) → cross_over_air / 미러 cross_over_air_L
       · 기존 승인 마스터 공중 재정렬(hop 14 = 발바닥 420 · 2중뛰기만 hop 24 = 410): cross_under_air · open_under_air · swing_right_air(미러 swing_left_air) · open_over_hi · open_under_hi
       · rope_2jung(2중뛰기·300ms) = [open_under_hi 공중 발밑 → open_over_hi 공중 머리 위 → 반복] — 착지 없이 공중에서 두 바퀴(OO)
       · rope_dswing(더블스윙·280ms) = 8컷 순환 [dswing_1 오른쪽 아래 → _2 오른쪽 위 → _1 → _2 → _3 왼쪽 아래 → _4 왼쪽 위 → _3 → _4] — 한 방향 2번씩(8자 변형)
       · rope_co(CO·400ms) = [co_1 공중 팔 X + 발밑(C) → co_2 공중 팔 X + 머리 위(C) → co_3 공중 팔 펴고 머리 위(O) → co_4 공중 팔 펴고 발밑(O)] — 엇걸어 풀어 이중뛰기
       · rope_cc(CC·400ms) = [cc_1 공중 팔 X 발밑 → cc_2 공중 팔 X 머리 위 → 반복] — 두 바퀴 내내 엇걸어 이중뛰기
       · rope_so(SO·400ms) = [so_1 서서 오른쪽 옆 스윙 → so_2 공중 팔 펴고 발밑 → so_3 서서 왼쪽 옆 스윙 → so_4 공중 팔 펴고 발밑] — 스윙 오픈(2박)
       · rope_sc(SC·400ms) = [sc_1 서서 오른쪽 옆 스윙 → sc_2 공중 팔 X 발밑 → sc_3 서서 왼쪽 옆 스윙 → sc_4 공중 팔 X 발밑] — 스윙 크로스(2박)
       · rope_dc(DC·300ms) = [dc_1 공중 팔 X 왼손 위 발밑 → dc_2 왼손 위 머리 위 → dc_3 오른손 위(미러) 발밑 → dc_4 오른손 위 머리 위] — 더블크로스 이중뛰기(손 바꿔 가며)
       · rope_15so(1.5중 SO·v74) = [15so_1 공중 오른쪽 옆 스윙 → 15so_2 공중 팔 펴고 머리 위 → 15so_3 공중 팔 펴고 발밑 → 15so_4 공중 왼쪽 옆 스윙] — 한 번 뛰며 스윙+오픈
       · rope_15sc(1.5중 SC·v74) = [15sc_1 공중 오른쪽 옆 스윙 → 15sc_2 공중 팔 X 머리 위 → 15sc_3 공중 팔 X 발밑 → 15sc_4 공중 왼쪽 옆 스윙] — 한 번 뛰며 스윙+크로스
       v75 (Patch 1.0.75): 1.5중 SO · 1.5중 SC 4컷 교정 — 사범님 "니가하는건 sso이고 so는 무릎굽힐때 스윙하고 점프하면서 모아뛰기해야 1.5중이야"
       · v74 는 4컷 전부 공중(옆 스윙 → 머리 위 → 발밑 → 옆 스윙) = SSO/SSC 처럼 보였음 → 진짜 1.5중 = "무릎 굽혀 낮게 스윙 → 휙 점프!"
       · 새 마스터 1장: raw_v75/front_swing_right_crouch_v1 (무릎 깊게 굽힌 낮은 자세 + 오른쪽 옆 스윙 · 발바닥 434) → swing_right_crouch / 미러 swing_left_crouch
       · 공중 컷은 v74 승인 open_under_air · cross_under_air 를 4px 위로(발바닥 420 → 416) → open_under_jump · cross_under_jump
       · rope_15so(1.5중 SO·320ms) = [15so_1 ★무릎 굽혀 오른쪽 옆 스윙(434) → 15so_2 ★점프 공중 + 팔 펴고 발밑 U(O·416) → 15so_3 ★미러(왼쪽 스윙·434) → 15so_4 점프 발밑 U]
       · rope_15sc(1.5중 SC·320ms) = [15sc_1 ★무릎 굽혀 오른쪽 옆 스윙(434) → 15sc_2 ★점프 공중 + 팔 X 발밑 U(C·416) → 15sc_3 ★미러(왼쪽 스윙·434) → 15sc_4 점프 팔 X 발밑 U]
       · SO·SC(일반 서서 스윙 → 점프) 와의 차이 = 1.5중은 준비 컷이 바닥에 딛고 무릎 굽힌 낮은 자세
       v76 (Patch 1.0.76): 줄넘기 초급 23 + 중급 17 = 40종목 4컷 그림 · 상급 18 큰 글씨 = 총 58종목
       · 초급 '뒤로' 7 (back_moa·back_alt·back_fbspread·back_lrspread·back_rps·back_alttwo·back_sswing) = 앞 동작 프레임 + 오른쪽 위 코랄 뒤로 회전(↺) 배지 (새 AI 그림 0)
       · 중급 신규 6 = OC [공중 open_under_air → 공중 open-over(lrspread_2) → 공중 cross_over_air → 공중 cross_under_air] (CO 반대 순서 · 배지 없음)
         + back_untie(앞 untie 순서+배지) · back_reverse(되돌리기 프레임 [3,2,1,4] 재배열+배지) · back_cc · back_2jung · back_dc (모두 배지)
       · 되돌리기·되돌려뛰기는 초급→중급 이동 · 승인 v69 그림·프레임 그대로 (파일 내용 변경 0) · 상급 SSO·SSC 는 큰 글씨 카드(EX_FRAMES 없음) */
    rope_fbmove: ['img/ex/rope_fbmove_1.webp', 'img/ex/rope_fbmove_2.webp', 'img/ex/rope_fbmove_3.webp', 'img/ex/rope_fbmove_2.webp'],
    rope_lrmove: ['img/ex/rope_lrmove_1.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_lrmove_3.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_twist: ['img/ex/rope_twist_1.webp', 'img/ex/rope_twist_2.webp', 'img/ex/rope_twist_3.webp', 'img/ex/rope_twist_4.webp'],
    rope_fbspread: ['img/ex/rope_fbspread_1.webp', 'img/ex/rope_fbmove_2.webp', 'img/ex/rope_fbspread_3.webp', 'img/ex/rope_fbmove_2.webp'],
    rope_lrspread: ['img/ex/rope_lrspread_3.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_lrspread_1.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_lrcross: ['img/ex/rope_lrspread_1.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_lrcross_3.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_alt: ['img/ex/rope_alt_1.webp', 'img/ex/rope_alt_2.webp', 'img/ex/rope_alt_3.webp', 'img/ex/rope_alt_4.webp'],
    rope_alttwo: ['img/ex/rope_alt_1.webp', 'img/ex/rope_alt_4.webp', 'img/ex/rope_alt_3.webp', 'img/ex/rope_alt_2.webp'],
    rope_moa: ['img/ex/rope_lrspread_3.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_lrspread_3.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_untie: ['img/ex/rope_untie_1.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_lrspread_3.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_fswing: ['img/ex/rope_fswing_1.webp', 'img/ex/rope_fswing_2.webp', 'img/ex/rope_fswing_3.webp', 'img/ex/rope_fswing_4.webp'],
    rope_backmoa: ['img/ex/rope_backmoa_1.webp', 'img/ex/rope_fbmove_2.webp', 'img/ex/rope_backmoa_3.webp', 'img/ex/rope_backmoa_4.webp'],
    rope_sswing: ['img/ex/rope_sswing_1.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_sswing_3.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_rps: ['img/ex/rope_rps_1.webp', 'img/ex/rope_lrspread_2.webp', 'img/ex/rope_lrspread_1.webp', 'img/ex/rope_lrspread_2.webp'],
    rope_slow: ['img/ex/rope_swing_1.webp', 'img/ex/rope_swing_up_1.webp', 'img/ex/rope_swing_2.webp', 'img/ex/rope_swing_up_2.webp'],
    rope_fast: ['img/ex/rope_swing_1.webp', 'img/ex/rope_swing_up_1.webp', 'img/ex/rope_swing_2.webp', 'img/ex/rope_swing_up_2.webp'],
    rope_reverse: ['img/ex/rope_reverse_1.webp', 'img/ex/rope_reverse_2.webp', 'img/ex/rope_reverse_3.webp', 'img/ex/rope_reverse_4.webp'],
    rope_reversejump: ['img/ex/rope_reversejump_1.webp', 'img/ex/rope_reversejump_2.webp', 'img/ex/rope_reversejump_3.webp', 'img/ex/rope_reversejump_4.webp'],
    /* v74 (Patch 1.0.74): 줄넘기 중급 9종목 4컷 그림 (42 → 81장 · 중급 9/9) */
    rope_2jung: ['img/ex/rope_2jung_1.webp', 'img/ex/rope_2jung_2.webp', 'img/ex/rope_2jung_3.webp', 'img/ex/rope_2jung_4.webp'],
    rope_dswing: ['img/ex/rope_dswing_1.webp', 'img/ex/rope_dswing_2.webp', 'img/ex/rope_dswing_1.webp', 'img/ex/rope_dswing_2.webp', 'img/ex/rope_dswing_3.webp', 'img/ex/rope_dswing_4.webp', 'img/ex/rope_dswing_3.webp', 'img/ex/rope_dswing_4.webp'],
    rope_co: ['img/ex/rope_co_1.webp', 'img/ex/rope_co_2.webp', 'img/ex/rope_co_3.webp', 'img/ex/rope_co_4.webp'],
    rope_cc: ['img/ex/rope_cc_1.webp', 'img/ex/rope_cc_2.webp', 'img/ex/rope_cc_3.webp', 'img/ex/rope_cc_4.webp'],
    rope_so: ['img/ex/rope_so_1.webp', 'img/ex/rope_so_2.webp', 'img/ex/rope_so_3.webp', 'img/ex/rope_so_4.webp'],
    rope_sc: ['img/ex/rope_sc_1.webp', 'img/ex/rope_sc_2.webp', 'img/ex/rope_sc_3.webp', 'img/ex/rope_sc_4.webp'],
    rope_dc: ['img/ex/rope_dc_1.webp', 'img/ex/rope_dc_2.webp', 'img/ex/rope_dc_3.webp', 'img/ex/rope_dc_4.webp'],
    rope_15so: ['img/ex/rope_15so_1.webp', 'img/ex/rope_15so_2.webp', 'img/ex/rope_15so_3.webp', 'img/ex/rope_15so_4.webp'],
    rope_15sc: ['img/ex/rope_15sc_1.webp', 'img/ex/rope_15sc_2.webp', 'img/ex/rope_15sc_3.webp', 'img/ex/rope_15sc_4.webp'],
    /* v76 (Patch 1.0.76): 초급 '뒤로' 7종목(앞 동작 + ↺ 배지) + 중급 신규 6종목(OC · 뒤로 5) = 13종목 */
    rope_back_moa: ['img/ex/rope_back_moa_1.webp', 'img/ex/rope_back_moa_2.webp', 'img/ex/rope_back_moa_3.webp', 'img/ex/rope_back_moa_4.webp'],
    rope_back_alt: ['img/ex/rope_back_alt_1.webp', 'img/ex/rope_back_alt_2.webp', 'img/ex/rope_back_alt_3.webp', 'img/ex/rope_back_alt_4.webp'],
    rope_back_fbspread: ['img/ex/rope_back_fbspread_1.webp', 'img/ex/rope_back_fbspread_2.webp', 'img/ex/rope_back_fbspread_3.webp', 'img/ex/rope_back_fbspread_4.webp'],
    rope_back_lrspread: ['img/ex/rope_back_lrspread_1.webp', 'img/ex/rope_back_lrspread_2.webp', 'img/ex/rope_back_lrspread_3.webp', 'img/ex/rope_back_lrspread_4.webp'],
    rope_back_rps: ['img/ex/rope_back_rps_1.webp', 'img/ex/rope_back_rps_2.webp', 'img/ex/rope_back_rps_3.webp', 'img/ex/rope_back_rps_4.webp'],
    rope_back_alttwo: ['img/ex/rope_back_alttwo_1.webp', 'img/ex/rope_back_alttwo_2.webp', 'img/ex/rope_back_alttwo_3.webp', 'img/ex/rope_back_alttwo_4.webp'],
    rope_back_sswing: ['img/ex/rope_back_sswing_1.webp', 'img/ex/rope_back_sswing_2.webp', 'img/ex/rope_back_sswing_3.webp', 'img/ex/rope_back_sswing_4.webp'],
    rope_oc: ['img/ex/rope_oc_1.webp', 'img/ex/rope_oc_2.webp', 'img/ex/rope_oc_3.webp', 'img/ex/rope_oc_4.webp'],
    rope_back_untie: ['img/ex/rope_back_untie_1.webp', 'img/ex/rope_back_untie_2.webp', 'img/ex/rope_back_untie_3.webp', 'img/ex/rope_back_untie_4.webp'],
    rope_back_reverse: ['img/ex/rope_back_reverse_1.webp', 'img/ex/rope_back_reverse_2.webp', 'img/ex/rope_back_reverse_3.webp', 'img/ex/rope_back_reverse_4.webp'],
    rope_back_cc: ['img/ex/rope_back_cc_1.webp', 'img/ex/rope_back_cc_2.webp', 'img/ex/rope_back_cc_3.webp', 'img/ex/rope_back_cc_4.webp'],
    rope_back_2jung: ['img/ex/rope_back_2jung_1.webp', 'img/ex/rope_back_2jung_2.webp', 'img/ex/rope_back_2jung_3.webp', 'img/ex/rope_back_2jung_4.webp'],
    rope_back_dc: ['img/ex/rope_back_dc_1.webp', 'img/ex/rope_back_dc_2.webp', 'img/ex/rope_back_dc_3.webp', 'img/ex/rope_back_dc_4.webp']
  };
  /* v73 (Patch 1.0.73): 📋 전체 보기 (카드 도감) — 서킷·줄넘기 카드 전체를 난이도별로 보는 로컬 팝업 · 튜토리얼 단계 추가 · 종목 그림·프레임 변경 없음 */
  /* v74 (Patch 1.0.74): 줄넘기 중급 9종목 4컷 그림 — 중급 9/9 · 초급 18 + 중급 9 = 27종목 움직이는 4컷 그림 (상급 16은 큰 글씨) */
  /* v75 (Patch 1.0.75): 1.5중 SO·SC 4컷 교정(무릎 굽혀 낮게 스윙 → 점프 공중 416) · 320ms · 파일 이름 그대로 15so/15sc 1~4 */
  /* v76 (Patch 1.0.76): 초급 23 + 중급 17 = 40종목 4컷 그림 (상급 18은 큰 글씨) — 되돌리기·되돌려뛰기 중급 이동 · 뒤로 12종목 ↺ 배지 · OC 신규 */
  var EX_FRAME_MS = 480;
  /* v65: 줄넘기 종목만 컷당 400ms (v2 승인 샘플과 같은 박자) — 나머지 종목은 480ms 그대로.
     v66: 초급 18/18 전부 이 박자.
     400·480 모두 80ms 배수 → 타이머 하나로 80ms 마다 확인하고 그림마다 자기 박자(_cpNext)에 맞춰 바꿉니다. */
  var ROPE_FRAME_MS = 400;
  /* v70: 느린스윙은 천천히 · 빠른스윙은 빠르게 — 종목별 컷 간격 (없으면 위 400ms).
     v71: 느린스윙 800 → 700ms (4컷 8자 스윙에 맞춰 조금 더 경쾌하게) · 빠른스윙 240ms 그대로.
     240 은 80ms 배수(FRAME_TICK_MS) · 700 은 80ms 배수는 아니지만 _cpNext 누적 타이머라 평균 700ms(720↔640 교대). */
  /* v74: 중급 — 2중뛰기·DC 300ms(빠릿하게) · 더블스윙 280ms(한 방향 2번씩 8컷) · CO·CC·SO·SC 400ms(기본)
     v75: 1.5중 SO·SC 320ms — 굽혀 스윙 → 휙 점프! 가 순식간에 읽히는 박자 (80ms 배수라 정확히 320ms)
     v76: OC·뒤로 CC 400ms(기본) · 뒤로 2중뛰기·뒤로 DC 300ms(빠릿하게) — 나머지 초급·중급은 기본 400ms */
  var ROPE_FRAME_MS_BY_ID = { rope_slow: 700, rope_fast: 240, rope_2jung: 300, rope_dswing: 280, rope_dc: 300, rope_15so: 320, rope_15sc: 320, rope_oc: 400, rope_back_cc: 400, rope_back_2jung: 300, rope_back_dc: 300 };
  var FRAME_TICK_MS = 80;
  /* v83 (Patch 1.0.83): 로토스코핑 3종 전용 박자 — 승인 미리보기 GIF 와 같은 속도
     · hindupush = 6컷 [①360 ②220 ③220 ④380 ③220 ②160] = 1.56s 파도 웨이브 (컷별 박자가 달라 data-fseq 로 전달)
     · plankjack = 2컷 420ms · spiderclimber = 4컷 [①450 ②450 ③450 ②450] = 1.8s */
  var EX_FRAME_MS_BY_ID = { plankjack: 420, spiderclimber: 450 };
  /* v84 (Patch 1.0.84): squatelbow 4컷 v3 전용 박자 — 승인 미리보기 GIF 와 같은 속도 [①460 ②440 ③460 ④440] = 1.80s (컷별 박자 data-fseq)
     v85 (Patch 1.0.85): jackknife(브이 싯업) 3컷 전용 박자 — 승인 미리보기 GIF 와 같은 속도 [①420 ②260 ③480 ②260] = 1.42s
     v86 (Patch 1.0.86): 로토스코핑 6종 전용 박자 — 승인 미리보기 GIF 와 같은 속도
       · pikepush 4컷 [460,280,560,280] = 1.58s · plankupdown 4컷 [400,220,400,220] = 1.24s
       · halfburpee 4컷 [280,130,330,140] = 0.88s · changestep 4컷 [190,240,190,240] = 0.86s
       · jumplunge 4컷 [400,190,400,190] = 1.18s · inchworm 6컷 [380,280,280,520,260,260] = 1.98s */
  var EX_FRAME_MS_SEQ = { hindupush: [360, 220, 220, 380, 220, 160], squatelbow: [460, 440, 460, 440], jackknife: [420, 260, 480, 260],
    pikepush: [460, 280, 560, 280], plankupdown: [400, 220, 400, 220], halfburpee: [280, 130, 330, 140],
    changestep: [190, 240, 190, 240], jumplunge: [400, 190, 400, 190], inchworm: [380, 280, 280, 520, 260, 260] };
  var ROPE_FRAME_IDS = {
    rope_fbmove: 1, rope_lrmove: 1, rope_twist: 1, rope_fbspread: 1,
    rope_lrspread: 1, rope_lrcross: 1, rope_alt: 1, rope_alttwo: 1,
    rope_moa: 1, rope_untie: 1, rope_fswing: 1, rope_backmoa: 1, rope_sswing: 1,
    rope_rps: 1, rope_slow: 1, rope_fast: 1, rope_reverse: 1, rope_reversejump: 1,
    rope_2jung: 1, rope_dswing: 1, rope_co: 1, rope_cc: 1, rope_so: 1, rope_sc: 1,
    rope_dc: 1, rope_15so: 1, rope_15sc: 1,
    /* v76: 초급 뒤로 7 + 중급 신규 6 = 13종목 → 초급 23 + 중급 17 = 40종목 */
    rope_back_moa: 1, rope_back_alt: 1, rope_back_fbspread: 1, rope_back_lrspread: 1,
    rope_back_rps: 1, rope_back_alttwo: 1, rope_back_sswing: 1,
    rope_oc: 1, rope_back_untie: 1, rope_back_reverse: 1, rope_back_cc: 1,
    rope_back_2jung: 1, rope_back_dc: 1
  };
  function frameAttr(id) {
    var f = EX_FRAMES[id];
    if (!f) return '';
    var ms = ROPE_FRAME_MS_BY_ID[id] || EX_FRAME_MS_BY_ID[id] || (ROPE_FRAME_IDS[id] ? ROPE_FRAME_MS : 0);
    var seq = EX_FRAME_MS_SEQ[id];
    return ' data-frames="' + f.join('|') + '"' + (ms ? ' data-fms="' + ms + '"' : '') +
      (seq ? ' data-fseq="' + seq.join(',') + '"' : '');
  }
  /* v83: 지금 보여 줄 컷(idx)의 표시 시간(ms) — 컷별 박자(data-fseq) → 종목 고정 박자(data-fms) → 기본 480 */
  function frameMsOf(img, idx) {
    var seq = img.getAttribute('data-fseq');
    if (seq) {
      var a = seq.split(',');
      var sv = parseInt(a[idx % a.length], 10);
      if (sv) return sv;
    }
    return parseInt(img.getAttribute('data-fms'), 10) || EX_FRAME_MS;
  }
  function artSrcOf(id) {
    var f = EX_FRAMES[id];
    if (f) return f[0];
    return EX_ART[id] || '';
  }
  /* v61: 부팅 버퍼링 폭격 제거 — 예전엔 부팅하자마자 148장(중복 포함 156번)을 한꺼번에 Image()로 받아
     페이지 렌더·SW 설치와 대역폭을 다투었다. 이제는 중복 URL 을 1장씩만, 보이는 카드는 즉시,
     나머지는 로드 후 유휴 시간에 4장씩 천천히 받는다. (요청 1 URL = Image 1개 = 캐시 1번) */
  var FRAME_URLS = (function () {
    var seen = {}, list = [];
    Object.keys(EX_FRAMES).forEach(function (id) {
      EX_FRAMES[id].forEach(function (u) { if (!seen[u]) { seen[u] = 1; list.push(u); } });
    });
    return list;
  })();
  var FRAME_PRELOAD = {};        /* url → Image (이미 요청한 URL 은 다시 만들지 않음) */
  var FRAME_LAZY_QUEUE = FRAME_URLS.slice();
  var FRAME_LAZY_STARTED = false;
  var FRAME_LAZY_BATCH = 4;      /* 유휴 시간 한 번에 최대 4장 */

  function preloadFrame(u) {
    if (!u || FRAME_PRELOAD[u]) return FRAME_PRELOAD[u] || null;
    var im = new Image();
    FRAME_PRELOAD[u] = im;
    im.decoding = 'async';
    im.src = u;
    if (im.decode) { try { im.decode().catch(function () {}); } catch (e) {} }
    return im;
  }
  function framesOf(img) {
    return (img.getAttribute('data-frames') || '').split('|');
  }
  function preloadVisibleFrames() {
    var imgs = document.querySelectorAll('img[data-frames]');
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      /* v73: 📋 전체 보기 팝업 안 그림은 팝업 전용 타이머(cardCatTick)가 보이는 것만 받습니다 */
      if (img.closest && img.closest('#cpCatalog')) continue;
      /* 지금 화면에 보이는 카드·그림만 즉시 (홈 화면에서는 0장) */
      if (!img.getClientRects || img.getClientRects().length === 0) continue;
      var frames = framesOf(img);
      for (var j = 0; j < frames.length; j++) preloadFrame(frames[j]);
    }
  }
  function lazyPreloadStep() {
    FRAME_LAZY_STARTED = true;
    var n = 0;
    while (n < FRAME_LAZY_BATCH && FRAME_LAZY_QUEUE.length) {
      var u = FRAME_LAZY_QUEUE.shift();
      if (FRAME_PRELOAD[u]) continue;
      preloadFrame(u);
      n++;
    }
    if (FRAME_LAZY_QUEUE.length) scheduleLazyPreload();
  }
  function scheduleLazyPreload() {
    if (window.requestIdleCallback) {
      window.requestIdleCallback(function () { setTimeout(lazyPreloadStep, 280); }, { timeout: 1500 });
    } else {
      setTimeout(lazyPreloadStep, 480);
    }
  }
  function startLazyPreload() {
    if (FRAME_LAZY_STARTED) return;
    preloadVisibleFrames();
    setTimeout(function () {
      if (FRAME_LAZY_STARTED) return;
      /* 보이는 카드 프레임은 대기열에서 빼고 나머지만 유휴 시간에 조금씩 */
      scheduleLazyPreload();
    }, 400);
  }
  /* 부팅 직후: 화면에 보이는 img[data-frames] 만 즉시 (홈이면 없음 → 요청 0) */
  preloadVisibleFrames();
  if (document.readyState === 'complete') {
    startLazyPreload();
  } else {
    window.addEventListener('load', startLazyPreload, { once: true });
  }
  /* 검증용(v61): 프레임 미리받기 현황 */
  function framePreloadStats() {
    var req = Object.keys(FRAME_PRELOAD).length;
    var pending = FRAME_LAZY_QUEUE.filter(function (u) { return !FRAME_PRELOAD[u]; }).length;
    return { total: FRAME_URLS.length, requested: req, pending: pending, lazyStarted: FRAME_LAZY_STARTED };
  }
  function tickFrames() {
    var now = Date.now();
    var imgs = document.querySelectorAll('img[data-frames]');
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      /* v73: 📋 전체 보기 팝업 안 그림은 cardCatTick 이 팝업에서 보이는 것만 돌립니다 */
      if (img.closest && img.closest('#cpCatalog')) continue;
      /* 보이는 그림만 순환 (숨은 탭·숨은 카드 뒤에서는 멈춰 둠) */
      if (!img.getClientRects || img.getClientRects().length === 0) continue;
      var frames = framesOf(img);
      if (frames.length < 2) continue;
      /* 보이는 카드의 모든 컷은 미리 받아 둠 (이미 받은 URL 은 요청 0) */
      for (var k = 0; k < frames.length; k++) {
        if (!FRAME_PRELOAD[frames[k]]) preloadFrame(frames[k]);
      }
      var idx = img._cpFrame || 0;
      var ms = frameMsOf(img, idx);                             /* v83: 지금 컷의 박자 (컷별 박자 data-fseq 포함) */
      if (!img._cpNext) { img._cpNext = now + ms; continue; }   /* v65: 그림마다 자기 박자 (줄넘기 400ms · 나머지 480ms) */
      if (now < img._cpNext) continue;
      idx = (idx + 1) % frames.length;
      img._cpFrame = idx;
      var nms = frameMsOf(img, idx);
      img._cpNext += nms;
      if (img._cpNext < now) img._cpNext = now + nms;           /* 숨겼다 돌아오면 몰아서 넘기지 않음 */
      /* 같은 주소면 다시 쓰지 않음 (불필요한 재요청·깜빡임 0) */
      if (img.getAttribute('src') !== frames[idx]) img.setAttribute('src', frames[idx]);
    }
  }
  setInterval(tickFrames, FRAME_TICK_MS);

  function exerciseArt(c) {
    var src = artSrcOf(c.id);
    if (src) {
      return '<img class="ex-art" src="' + src + '"' + frameAttr(c.id) + ' alt="' + esc(c.name) + '"' +
        ' width="512" height="512" loading="eager" decoding="async" draggable="false">';
    }
    return '<span class="ex-badge" aria-hidden="true">' + (c.emoji || '🥋') + '</span>';
  }
  /* 종목 관리 줄의 작은 미리보기 (그림이 있으면 그림·애니메이션, 없으면 이모지) */
  function exerciseThumb(id, emoji) {
    var src = artSrcOf(id);
    if (src) return '<img src="' + src + '"' + frameAttr(id) + ' alt="" width="32" height="32" decoding="async" draggable="false">';
    return esc(emoji || '🥋');
  }

  var LS = {
    custom: 'cp_custom_v2',
    disabled: 'cp_disabled_v2',
    hidden: 'cp_hidden_v1',
    names: 'cp_custom_exercise_names_v1',
    customV1: 'cp_custom_v1',
    disabledV1: 'cp_disabled_v1',
    settings: 'cp_settings_v1',
    tabata: 'cp_tabata_v1',
    dice: 'cp_dice_v1',
    draw: 'cp_draw_v1',
    drawStore: 'cp_draw_v2',
    dodge: 'cp_dodge_v1',
    tool: 'cp_tool_v1',
    word: 'cp_word_v1'
  };

  var App = {
    view: 'home',
    /* v39: 지금 화면(보기·모드·도구)을 바꾼 마지막 내비게이션 시각(서버 기준 ms).
       다른 기기의 내용 변경 스냅샷이 이 화면을 되돌리지 않게 합니다 */
    viewAt: 0,
    mode: C.DEFAULT_MODE,
    count: C.DEFAULT_COUNT,
    difficulty: C.DEFAULT_DIFFICULTY,
    sound: true,
    /* v37 — 🔊 소리 설정: 효과음 볼륨 · 배경음악 ON/OFF·볼륨 (cp_settings_v1에 저장) */
    sfxVolume: 1,
    bgmOn: true,
    bgmVolume: 0.30,
    /* 지금 배경음악 볼륨을 맞춰 둔 모드 (모드가 바뀌면 그 모드의 최적값을 다시 넣습니다) */
    bgmModeApplied: '',
    timerSec: 30,
    mix: { b: 0, i: 0, a: 0 },
    custom: { circuit: [], rope: [] },
    disabled: { circuit: [], rope: [] },
    hidden: { circuit: [], rope: [] },
    /* ✏️ 종목 이름 바꾸기 (v38): { 종목 id: '바꾼 이름' } — cp_custom_exercise_names_v1 */
    names: {},
    /* 지금 이름을 고치는 중인 종목 id ('' = 없음) */
    editId: '',
    tabata: { workout: 20, rest: 10, rounds: 8, volume: 0.7, display: 'group', beat: { idx: 1, auto: true, shuffle: false, on: true } },
    tabataQueue: [],
    /* 타바타에서 뒤로 나올 때 돌아갈 카드 모드 ('circuit'/'rope', 홈에서 들어왔으면 '') */
    tabataReturnMode: '',
    tabataReturnTo: '',
    /* 🧰 도구: 지금 열어 둔 도구 ('dice' 주사위 / 'draw' 추억의 뽑기) */
    tool: 'dice',
    /* 🎲 주사위: min~max 숫자 범위 · value(나온 숫자) · at(폰↔PC 동기화 시각) · lastMs(결과까지 걸린 시간) */
    dice: { value: 0, min: 1, max: 6, custom: false, at: 0, rolling: false, lastMs: 0, landFace: 0, t1: 0, t2: 0, t3: 0, tick: 0 },
    /* 🎟️ 추억의 뽑기 (v21: 시트 여러 장)
       · drawStore = 저장 모양 { v:2, activeId, sheets:[시트...] }
       · draw = 지금 고른 시트 한 장 { id, title, theme, names[5], counts[5], board, open, ev }
       → 나머지 뽑기 코드는 늘 '지금 시트'만 봅니다 (loadDraw 에서 채웁니다) */
    draw: null,
    drawStore: { v: 2, activeId: '', sheets: [] },
    /* ⚡ 초능력 피구 (v23: 팀 시트 여러 장)
       · dodgeStore = 저장 모양 { v:1, activeId, sheets:[시트...] }
       · dodge = 지금 고른 시트 한 장 { id, title, drawCount, hand[{id,used}] } (v29: burned 없음) */
    dodge: null,
    dodgeStore: { v: 1, activeId: '', sheets: [] },
    /* v30: ⏱ 피구 경기 타이머 — { durationSec, status, endsAt, pausedLeftMs, at } (core가 모양을 맞춥니다) */
    match: null,
    /* 📝 단어 게임 (v31): 설정·팀·점수 { mode, topic, diff, count, time, teams:[{id,name,score}] } */
    word: { mode: 'guess', topic: 'fruit', diff: 'easy', count: 10, time: { on: true, sec: 60 }, teams: [] },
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
    rounds: 0,
    /* v46: 숨은 동안 건너뛴 구간은 소리를 몰아서 내지 않습니다 */
    quiet: false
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
      /* v37 — 효과음 볼륨 · 배경음악 ON/OFF·볼륨 (없던 예전 저장값은 기본값으로) */
      App.sfxVolume = Math.min(1, Math.max(0, num(s.sfxVolume, 1)));
      App.bgmOn = s.bgmOn !== false;
      App.bgmVolume = Math.min(1, Math.max(0, num(s.bgmVolume, 0.30)));
      var sec = num(s.timerSec, 30);
      App.timerSec = C.TIMER_PRESETS.indexOf(sec) >= 0 ? sec : 30;
      App.mix = C.normalizeMix(s.mix);
    } catch (e) {}
    loadTabata();
    /* 🎧 v42 — 저장된 기본 비트가 켜져 있으면 배경음악은 기본 비트로 시작 (파일은 ▶ 를 누를 때 불러옴) */
    Tab.beatOn = !!C.normalizeBeat(App.tabata.beat).on;
    App.custom = readModeMap(LS.custom, LS.customV1, function (x) { return x && x.name && x.target; });
    App.disabled = readModeMap(LS.disabled, LS.disabledV1, function (x) { return typeof x === 'string'; });
    App.disabled.circuit = App.disabled.circuit.map(String);
    App.disabled.rope = App.disabled.rope.map(String);
    /* 지운 종목(기본 목록에서 완전히 뺀 종목) */
    App.hidden = readModeMap(LS.hidden, '', function (x) { return typeof x === 'string'; });
    App.hidden.circuit = App.hidden.circuit.map(String);
    App.hidden.rope = App.hidden.rope.map(String);
    App.names = loadNames();
  }

  /* ✏️ 바꾼 종목 이름 불러오기·저장 (잘못된 값은 core가 걸러 냅니다) */
  function loadNames() {
    try { return C.normalizeNameMap(JSON.parse(safeGet(LS.names) || '{}')); } catch (e) { return {}; }
  }
  function saveNames() { safeSet(LS.names, JSON.stringify(App.names)); }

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
      mode: App.mode, count: App.count, difficulty: App.difficulty, sound: App.sound, timerSec: App.timerSec, mix: App.mix,
      sfxVolume: App.sfxVolume, bgmOn: !!App.bgmOn, bgmVolume: App.bgmVolume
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
        display: C.normalizeTabataView(s.display),
        /* 🎧 v42: 고른 기본 비트·자동 다음 곡·셔플·켜짐 (없으면 01번·자동 ON) */
        beat: C.normalizeBeat(s.beat)
      };
    } catch (e) {}
  }
  function saveTabata() {
    safeSet(LS.tabata, JSON.stringify({
      workout: App.tabata.workout, rest: App.tabata.rest,
      rounds: App.tabata.rounds, volume: App.tabata.volume,
      display: C.normalizeTabataView(App.tabata.display),
      beat: C.normalizeBeat(App.tabata.beat)
    }));
  }

  function myCustom() { return App.custom[App.mode] || (App.custom[App.mode] = []); }
  function myDisabled() { return App.disabled[App.mode] || (App.disabled[App.mode] = []); }
  function myHidden() { return App.hidden[App.mode] || (App.hidden[App.mode] = []); }

  /* =========================================================
   * 덱
   * ======================================================= */
  function activeDeck() {
    return C.buildDeck({ mode: App.mode, custom: myCustom(), disabled: myDisabled(), hidden: myHidden(), names: App.names });
  }
  function poolSize(diff) {
    return C.deckFor(diff || App.difficulty, activeDeck()).length;
  }

  function updateHeader() {
    publishSoon();
    $$('#modeSwitch .mode-pill').forEach(function (b) {
      b.classList.toggle('on', b.dataset.mode === App.mode);
    });
    el.brandSub.textContent = App.view === 'dice' ? toolSub() : C.modeById(App.mode).sub;
    /* 🔊 v37 — 스피커 버튼은 음소거가 아니라 '소리 설정' 팝업을 엽니다 (스마트킥과 같음) */
    var bgmAvail = (typeof Bgm !== 'undefined') && Bgm.available();
    var bgmOn = !!App.bgmOn && bgmAvail;
    el.soundBtn.textContent = (!App.sound && !bgmOn) ? '🔇' : ((!App.sound || !bgmOn) ? '🔉' : '🔊');
    el.soundBtn.classList.toggle('off', !App.sound && !bgmOn);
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
    if (advBtn) advBtn.textContent = '상급';
    if (el.mixALabel) el.mixALabel.textContent = '상급';
    el.heroTitle.innerHTML = App.mode === 'rope'
      ? '오늘의 줄넘기는 <span>카드로 정한다</span>'
      : '오늘의 서킷은 <span>카드로 정한다</span>';
    el.heroDesc.innerHTML = App.mode === 'rope'
      ? '초급·중급·상급 스킬을 카드로 뽑아요. <b>카드 뽑기 시작!</b> 을 누르면<br>카드가 섞여 펼쳐집니다. 하나씩 뒤집거나, 한 번에 모두 뒤집으세요.'
      : '카드 수와 난이도를 고르고 <b>카드 뽑기 시작!</b> 을 누르면<br>카드가 섞여서 펼쳐집니다. 하나씩 눌러 뒤집거나, 한 번에 모두 뒤집으세요.';
    renderMix();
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

  /* 난이도 이름 — 초급 / 중급 / 상급 (v47: 고급 → 상급으로 통일) */
  function diffLabel(d) {
    if (!d) return '';
    return d.label;
  }

  function setMode(m) {
    m = C.normalizeMode(m);
    if (m === App.mode) return;
    if (CardCat.open) closeCardCat(true);   /* v73: 모드가 바뀌면 전체 보기 팝업도 닫기 */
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
  var Nav = { lock: false, skipNext: false };

  /* 🔙 v79 · 뒤로가기 가드
   *   · 맨 앞(홈)에서 1번째 뒤로가기 → '한 번 더 누르면 종료돼요'(2초) · 2번째에 종료 허용
   *   · 부가 팝업(전체 카드 목록·피구 도감·단어 순위표/점수표·뽑기 결과·팀 이름 변경)은 뒤로가기 1번에 그것만 닫힘 */
  var CP_EXIT_MS = 2000;
  var cpExitArmed = false, cpExitTm = null, cpTourConsumed = false;
  function cpIsGuard() { var s = window.history && history.state; return !!(s && s.cpGuard); }
  function cpPushGuard() {
    if (cpIsGuard()) return;
    try { history.pushState({ cp: 1, v: 'home', m: '', mgr: 0, d: 0, cpGuard: true }, ''); } catch (e) {}
  }
  function cpDisarmExit() { cpExitArmed = false; clearTimeout(cpExitTm); }
  function ovTop() {
    try {
      if (CardCat.open) return 'cardcat';
      if (Cat.open) return 'dodgecat';
      if (el.wgRankModal && !el.wgRankModal.hidden) return 'wgrank';
      if (el.wgScoreModal && !el.wgScoreModal.hidden) return 'wgscore';
      if (el.dodgeRename && !el.dodgeRename.hidden) return 'dodgerename';
      if (el.drawOv && !el.drawOv.hidden && el.drawOv.classList.contains('show')) return 'drawov';
    } catch (e) {}
    return '';
  }
  function closeOverlayFromHistory(id) {
    try {
      if (id === 'cardcat') closeCardCat(true);
      else if (id === 'dodgecat') closeDodgeCatalog(true);
      else if (id === 'wgrank') wordRankClose(true);
      else if (id === 'wgscore') wordScoreClose(true);
      else if (id === 'dodgerename') closeDodgeRename(true);
      else if (id === 'drawov') closeDrawPrize(true, true);
    } catch (e) {}
  }
  function ovPush(id) {
    try {
      if (history.state && history.state.ov === id) return;
      cpDisarmExit();
      var st = navState(App.view);
      st.ov = id; st.md = 1; st.d = stateDepth() + 1;
      history.pushState(st, '');
    } catch (e) {}
  }
  function ovPopHistory(id) {
    try {
      if (Nav.applying) return;
      if (history.state && history.state.ov === id) { Nav.skipNext = true; history.back(); }
    } catch (e) { Nav.skipNext = false; }
  }
  function cpHomeBack(st) {
    if (st && st.cpGuard) return;                  /* 가드 자리로 정상 복귀 */
    if (cpTourConsumed) { cpPushGuard(); return; } /* 튜토리얼만 닫음 → 가드 복구 */
    if (cpExitArmed) { cpDisarmExit(); return; }   /* 2번째 뒤로가기 → 종료 허용 */
    cpExitArmed = true;
    toast('한 번 더 누르면 종료돼요', CP_EXIT_MS);
    clearTimeout(cpExitTm);
    cpExitTm = setTimeout(function () {
      cpExitArmed = false;
      if (App.view === 'home' && !el.mgrModal.classList.contains('show')) cpPushGuard();
    }, CP_EXIT_MS);
  }

  /* history 기록이 홈(0)에서 몇 칸 위인지 — v39: 원격으로 따라온 화면도 기록에 쌓아
     뒤로가기 한 번에 홈으로 돌아가게 합니다 */
  function stateDepth() {
    var hs = null;
    try { hs = history.state; } catch (e) {}
    return (hs && typeof hs.d === 'number' && hs.d >= 0) ? hs.d : 0;
  }

  /* 지금 화면의 history 상태 — m 은 되돌아왔을 때 복원할 카드 모드 */
  function navState(view) {
    var st = { cp: 1, v: view, m: '', mgr: 0, d: stateDepth() };
    if (view === 'play') {
      st.m = App.mode === 'tabata' ? (App.tabataReturnMode || 'circuit') : App.mode;
      st.mgr = (el.mgrModal && el.mgrModal.classList.contains('show')) ? 1 : 0;
    } else if (view === 'tabata') {
      st.m = App.tabataReturnMode || '';
    } else if (view === 'dice') {
      st.m = App.mode === 'tabata' ? (App.tabataReturnMode || 'circuit') : App.mode;
    }
    return st;
  }

  function pushNav(view) {
    try {
      cpDisarmExit();
      var st = navState(view);
      st.d = stateDepth() + 1;
      history.pushState(st, '');
    } catch (e) {}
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
    voiceClear();
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    stopMusic(false);
    restoreMusic();
  }

  /* history 상태 → 화면. 뒤로가기의 실제 처리 */
  function applyNavState(st) {
    Nav.lock = false;
    /* 모달을 닫으려고 우리가 부른 history.back() 은 화면을 바꾸지 않습니다 */
    if (Nav.skipNext) {
      Nav.skipNext = false;
      return;
    }
    if (!st || !st.cp) st = { v: 'home', cp: 1, d: 0 };
    /* 🔙 v79: 열려 있는 부가 팝업은 뒤로가기 한 번에 그 팝업만 닫음 */
    var curOv = ovTop();
    if (curOv && !st.ov) { closeOverlayFromHistory(curOv); return; }
    if (curOv && st.ov === curOv) return;
    /* 연동·노래 모달은 뒤로가기 한 번에 닫힙니다 */
    if (!st.md) closeAuxFromHistory();
    var v = (st.v === 'tabata' || st.v === 'play' || st.v === 'dice') ? st.v : 'home';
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
      /* 🔙 v79: 홈(맨 앞)에서 뒤로가기 — 종료 확인 */
      if (v === 'home' && !curOv && !wantMgr && !el.mgrModal.classList.contains('show')) cpHomeBack(st);
      return;
    }
    /* v39: 이 기기에서 화면을 옮긴 시각을 기록 (뒤로가기·모드 버튼이 원격 스냅샷에 되돌려지지 않게) */
    markNav();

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
    } else if (v === 'dice') {
      stopTimer();
      if (App.view === 'tabata') hushTabata();
      App.tabataReturnMode = '';
      App.tabataReturnTo = '';
      App.view = 'dice';
      applyView();
      updateHeader();
    } else {
      stopTimer();
      if (App.view === 'tabata') hushTabata();
      App.tabataReturnMode = '';
      App.tabataReturnTo = '';
      App.view = 'home';
      applyView();
      updateHeader();
    }
    if (v === 'home' && !cpIsGuard()) {
      if (cpTourConsumed || !cpExitArmed) cpPushGuard();   /* 홈 루트에 가드가 없으면 다시 놓음 */
    }
    if (wantMgr && !el.mgrModal.classList.contains('show')) openManager(true);
  }

  function applyView() {
    var v = App.view;
    if (v !== 'play') closeCardCat(true);   /* v73: 카드 화면을 벗어나면 전체 보기 팝업도 닫기 */
    el.viewHome.hidden = v !== 'home';
    el.viewPlay.hidden = v !== 'play';
    el.viewTabata.hidden = v !== 'tabata';
    el.viewTools.hidden = v !== 'dice';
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
    /* 🧰 도구: 열어 둔 서브 탭(주사위/뽑기)만 보이게 */
    var toolsOpen = v === 'dice';
    if (toolsOpen) { renderToolsBar(); renderToolPanes(); }
    else {
      if (el.viewDice) el.viewDice.hidden = true;
      if (el.viewDraw) el.viewDraw.hidden = true;
      if (el.viewDodge) el.viewDodge.hidden = true;
      if (el.viewWord) el.viewWord.hidden = true;
    }
    /* 도구 화면을 떠나면 굴리던 주사위 애니메이션을 정리 */
    if (!toolsOpen) { diceCancel(); closeDrawPrize(true, true); closeDodgeCard(true); closeDodgeCatalog(true); wordHush(); }
    /* v39: 로컬 화면 전환이면 내비게이션 시각을 갱신 (원격 적용 중에는 applyRemoteView 가 정합니다) */
    if (!Sync.applying) markNav();
    publishSoon();
  }

  function enterMode(m) {
    if (m === 'dice') { enterTools(); return; }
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

  /* 🧰 도구 화면으로 (홈·카드·타바타 어디서든) — 열어 둔 서브 탭 그대로 */
  function enterTools(tool) {
    if (tool) App.tool = normalizeTool(tool);
    if (App.view === 'dice') {
      renderToolsBar();
      renderToolPanes();
      return;
    }
    var prev = App.view;
    stopTimer();
    if (prev === 'tabata') hushTabata();
    App.tabataReturnMode = '';
    App.tabataReturnTo = '';
    App.view = 'dice';
    applyView();
    updateHeader();
    diceReset();
    pushNav('dice');
  }

  /* 뒤로가기 요청(탑-레프트 버튼 · 브랜드 · Esc) → history 기록으로 되돌아갑니다 */
  function goBack() {
    if (CardCat.open) { closeCardCat(); return; }
    if (Cat.open) { closeDodgeCatalog(); return; }
    if (el.sndModal && el.sndModal.classList.contains('show')) { closeSnd(); return; }
    if (el.wgScoreModal && !el.wgScoreModal.hidden) { wordScoreClose(); return; }
    if (el.mgrModal.classList.contains('show')) { closeManager(); return; }
    if (App.view === 'home') return;
    /* v39: 뒤로가기 클릭 즉시 내 조작 시각을 찍어 — popstate 가 오기 전에 도착한 옛 원격 스냅샷이 화면을 되돌리지 않게 */
    markLocalAction();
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
   * 🎲 주사위
   *   · 위로 튀어 올랐다가 세 번 튕기며 굴러 땅에 놓인 뒤 숫자를 보여 줍니다
   *   · 누르고 결과가 나오기까지 약 1.3초(1.0~2.0초 안)
   * ======================================================= */
  var Dice = {
    ROLL_MS: 1150, SHOW_GAP: 130, MIN: 1, MAX: 99,
    /* 카메라를 살짝 비스듬히 본 자세 — 착지 뒤에도 주사위가 입체로 보입니다 */
    POSE: 'rotateX(-12deg) rotateY(-14deg) ',
    POSE_FLAT: 'rotateX(-12deg) rotateY(-14deg) rotateX(0deg) rotateY(0deg)'
  };

  /* 1~6이 나오는 면이 정면을 보도록 돌리는 각도 (f1=앞·f2=오른·f3=위· f4=아래·f5=왼·f6=뒤) */
  var DICE_FACE = {
    1: { x: 0, y: 0 },
    2: { x: 0, y: -90 },
    3: { x: -90, y: 0 },
    4: { x: 90, y: 0 },
    5: { x: 0, y: 90 },
    6: { x: 0, y: 180 }
  };

  /* 빠른 선택 칩 (1~N) */
  var DICE_QUICK = [4, 6, 8, 10, 12];

  function diceClamp(v) {
    var n = Math.round(Number(v));
    if (!isFinite(n)) n = 1;
    return Math.max(Dice.MIN, Math.min(Dice.MAX, n));
  }
  /* 1~6 범위만 주사위 눈(pips), 그 밖의 범위는 숫자 주사위 */
  function dicePipMode() { return App.dice.min === 1 && App.dice.max === 6; }
  function diceSpan() { return Math.max(1, App.dice.max - App.dice.min + 1); }
  function diceRandom() { return App.dice.min + Math.floor(Math.random() * diceSpan()); }
  function diceFaces() { return $$('#diceCube .dice-face'); }

  function setDiceLabel(node, n) {
    if (!node) return;
    var t = String(n);
    if (node.textContent !== t) node.textContent = t;
    node.classList.toggle('sm', t.length > 1);
  }

  function nowMs() {
    return (window.performance && window.performance.now) ? window.performance.now() : Date.now();
  }

  /* 숫자 범위 → 칩·최소/최대·주사위 면을 한번에 */
  function renderDiceRange() {
    if (!el.diceRange || !el.diceCube) return;
    var hit = (App.dice.min === 1 && DICE_QUICK.indexOf(App.dice.max) >= 0) ? App.dice.max : 0;
    var customOn = !!App.dice.custom || !hit;
    $$('#diceRange .dice-chip[data-max]').forEach(function (b) {
      b.classList.toggle('on', !customOn && num(b.dataset.max, 0) === App.dice.max && num(b.dataset.min, 1) === App.dice.min);
    });
    el.diceCustomBtn.classList.toggle('on', customOn);
    el.diceRangeEdit.hidden = !customOn;
    el.diceMinVal.textContent = App.dice.min;
    el.diceMaxVal.textContent = App.dice.max;
    el.diceMinMinus.disabled = App.dice.min <= Dice.MIN;
    el.diceMinPlus.disabled = App.dice.min >= App.dice.max;
    el.diceMaxMinus.disabled = App.dice.max <= App.dice.min;
    el.diceMaxPlus.disabled = App.dice.max >= Dice.MAX;
    if (el.diceHint) {
      el.diceHint.textContent = '지금은 ' + App.dice.min + '~' + App.dice.max +
        ' — 다시 돌리려면 한 번 더 누르면 돼요';
    }
    var pip = dicePipMode();
    el.diceCube.classList.toggle('num-mode', !pip);
    if (!pip) {
      diceFaces().forEach(function (f, i) {
        setDiceLabel(f.querySelector('.dnum'), App.dice.min + (i % diceSpan()));
      });
    }
    /* 범위를 바꾸면서 지난 결과가 범위 밖이 되면 지웁니다 */
    if (App.dice.value && !App.dice.rolling &&
      (App.dice.value < App.dice.min || App.dice.value > App.dice.max)) {
      App.dice.value = 0;
      el.diceResult.classList.remove('show');
      el.diceNum.textContent = '–';
      el.diceNum.classList.remove('two');
    }
  }

  function saveDiceRange() {
    try { safeSet(LS.dice, JSON.stringify({ min: App.dice.min, max: App.dice.max, custom: !!App.dice.custom })); } catch (e) {}
  }
  function loadDiceRange() {
    try {
      var o = JSON.parse(safeGet(LS.dice) || '{}') || {};
      if (o && (o.min != null || o.max != null)) {
        var mn = diceClamp(o.min), mx = diceClamp(o.max);
        if (mx < mn) mx = mn;
        App.dice.min = mn;
        App.dice.max = mx;
        App.dice.custom = !!o.custom;
      }
    } catch (e) {}
  }

  function setDiceRange(min, max, custom) {
    if (App.dice.rolling) return;
    var mn = diceClamp(min), mx = diceClamp(max);
    if (mx < mn) mx = mn;
    App.dice.min = mn;
    App.dice.max = mx;
    App.dice.custom = !!custom;
    saveDiceRange();
    renderDiceRange();
    Sfx.tap();
    publishSoon();
  }

  function nudgeDiceRange(which, d) {
    if (App.dice.rolling) return;
    var mn = which === 'min' ? diceClamp(App.dice.min + d) : App.dice.min;
    var mx = which === 'max' ? diceClamp(App.dice.max + d) : App.dice.max;
    if (mx < mn) { if (which === 'min') mx = mn; else mn = mx; }
    setDiceRange(mn, mx, true);
  }

  /* 주사위 화면에 들어올 때: 살짝 기울어진 3D 주사위 + 결과 숨김 */
  function diceReset() {
    if (!el.diceCube) return;
    diceCancel();
    el.diceScene.classList.remove('rolling');
    el.diceToss.classList.remove('toss');
    el.viewDice.classList.remove('landed');
    el.diceResult.classList.remove('show');
    el.diceNum.textContent = '–';
    el.diceNum.classList.remove('two');
    el.diceRollBtn.disabled = false;
    el.diceCube.style.transition = 'transform .32s ease';
    el.diceCube.style.transform = Dice.POSE + ' rotateX(-12deg) rotateY(-18deg)';
    renderDiceRange();
  }

  /* 화면을 떠날 때 굴리던 타이머 정리 */
  function diceCancel() {
    if (!el.diceCube) return;
    clearTimeout(App.dice.t1);
    clearTimeout(App.dice.t2);
    clearTimeout(App.dice.t3);
    clearInterval(App.dice.tick);
    App.dice.tick = 0;
    App.dice.rolling = false;
    if (el.diceRollBtn) el.diceRollBtn.disabled = false;
  }

  /* 주사위를 굴립니다. remoteValue/remoteAt 은 폰↔PC 연동으로 받은 결과 */
  function rollDice(remoteValue, remoteAt, silent) {
    if (!el.diceCube || App.dice.rolling) return;
    var pip = dicePipMode();
    var val = diceClamp(remoteValue == null ? diceRandom() : remoteValue);
    var t0 = nowMs();
    App.dice.rolling = true;
    App.dice.value = val;
    App.dice.at = Number(remoteAt) || syncServerNow();
    App.dice.lastMs = 0;
    el.diceRollBtn.disabled = true;
    el.diceResult.classList.remove('show');
    el.diceNum.textContent = '–';
    el.diceNum.classList.remove('two');
    el.viewDice.classList.remove('landed');

    /* 착지할 면 — 숫자 주사위는 그 면에 당첨 숫자를 올려 둡니다 */
    var landFace = pip ? val : 1 + Math.floor(Math.random() * 6);
    App.dice.landFace = landFace;

    /* 점프·바운스는 .dice-toss 애니메이션으로, 다시 시작하려면 클래스를 갈았다 붙입니다 */
    el.diceToss.classList.remove('toss');
    el.diceScene.classList.remove('rolling');
    void el.diceToss.offsetWidth;
    el.diceToss.classList.add('toss');
    el.diceScene.classList.add('rolling');

    /* 회전: 2~3바퀴 돌고 나서 착지할 면이 정면 — 살작 기울여 세워 입체감을 남깁니다 */
    var face = DICE_FACE[landFace];
    var spinX = face.x + 360 * (2 + Math.floor(Math.random() * 2));
    var spinY = face.y + 360 * (2 + Math.floor(Math.random() * 2));
    var cube = el.diceCube;
    cube.style.transition = 'none';
    cube.style.transform = Dice.POSE_FLAT;
    void cube.offsetWidth;
    cube.style.transition = 'transform ' + Dice.ROLL_MS + 'ms cubic-bezier(.16,.66,.28,1)';
    /* 앞쪽에 착지 면을 세우고, 화면 전체를 살짝만 비스듬히(윗면·옆면이 보이게) */
    cube.style.transform = Dice.POSE + ' rotateX(' + spinX + 'deg) rotateY(' + spinY + 'deg)';

    /* 숫자 주사위: 굴러가는 동안 면마다 숫자가 바뀌고, 착지 전에 당첨 숫자가 그 면에 잔습니다 */
    clearInterval(App.dice.tick);
    clearTimeout(App.dice.t3);
    App.dice.tick = 0;
    if (!pip) {
      var frozen = false;
      var shuffle = function () {
        diceFaces().forEach(function (f, i) {
          if (frozen && (i + 1) === landFace) return;
          setDiceLabel(f.querySelector('.dnum'), diceRandom());
        });
      };
      shuffle();
      App.dice.tick = setInterval(shuffle, 85);
      App.dice.t3 = setTimeout(function () {
        frozen = true;
        var f = diceFaces()[landFace - 1];
        setDiceLabel(f && f.querySelector('.dnum'), val);
      }, Math.round(Dice.ROLL_MS * 0.62));
    }

    if (!silent) {
      Sfx.unlock();
      Sfx.diceRoll(Dice.ROLL_MS);
    }
    /* 폰↔PC: 같은 순간에 PC(TV)도 같이 굴러가도록 바로 보냅니다 */
    if (!remoteAt) publishNow();

    App.dice.t1 = setTimeout(function () {
      clearInterval(App.dice.tick);
      App.dice.tick = 0;
      el.viewDice.classList.add('landed');
      if (!silent) Sfx.diceLand();
    }, Dice.ROLL_MS);

    App.dice.t2 = setTimeout(function () {
      var s = String(val);
      el.diceNum.textContent = s;
      el.diceNum.classList.toggle('two', s.length > 1);
      el.diceResult.classList.add('show');
      el.diceRollBtn.disabled = false;
      App.dice.rolling = false;
      App.dice.lastMs = Math.round(nowMs() - t0);
      if (!silent) Sfx.diceResult();
    }, Dice.ROLL_MS + Dice.SHOW_GAP);
  }

  /* =========================================================
   * 🧰 도구 — 🎲 주사위 · 🎟️ 추억의 뽑기
   *   · 4번째 메뉴 안에서 서브 탭으로 도구를 바꿉니다
   *   · 주사위는 v15/v16 그대로, 뽑기판은 문방구 딱지 느낌
   * ======================================================= */
  var TOOL_IDS = ['dice', 'draw', 'dodge', 'word'];

  function normalizeTool(t) {
    return t === 'draw' ? 'draw' : (t === 'dodge' ? 'dodge' : (t === 'word' ? 'word' : 'dice'));
  }

  function saveTool() { safeSet(LS.tool, normalizeTool(App.tool)); }

  function loadTool() {
    var t = '';
    try { t = safeGet(LS.tool) || ''; } catch (e) {}
    App.tool = normalizeTool(t);
  }

  function toolSub() {
    return App.tool === 'draw' ? '추억의 뽑기판'
      : (App.tool === 'dodge' ? '초능력 피구 카드' : (App.tool === 'word' ? '단어 게임 — 맞히기 · 몸으로 말해요' : '주사위로 숫자 뽑기'));
  }

  /* 뽑기판 테마: 칸 모양이 테마마다 달라서, 테마를 바꾸면 칸을 다시 그립니다 */
  var DRAW_MOTIF = {
    classic: ['★'],
    christmas: ['❄', '✦', '🎄', '🎁'],
    halloween: ['🎃', '👻', '🍬', '🕸']
  };
  var DRAW_FX = ['first', 'second', 'third', 'rest', 'blank'];
  var DRAW_CONF = {
    classic: ['#ffd93b', '#f59e0b', '#2f69ea', '#ef4444', '#10b981', '#ffffff'],
    christmas: ['#f6d069', '#e11d2e', '#ffffff', '#2e7d4f', '#b8f2c9'],
    halloween: ['#ff9f1c', '#7b2ff7', '#f6d069', '#47d16c', '#c7a4ff']
  };

  var Draw = {
    n: 0, cols: 6, lastEvAt: 0, armedAt: 0,
    lastSfx: '', lastFx: '', lastPrize: null,
    gridSig: '', closeTimer: 0,
    /* 이 기기에서 뽑아서 띄운 당첨인지 / 폰에서 받아 띄운 당첨인지 */
    evLocal: false, remoteOpen: false,
    /* 🗑️ 시트 삭제 확인(두 번 누르기) 타이머 */
    delArm: false, delTimer: 0
  };

  /* ---------- 저장 (v21: 시트 여러 장) ---------- */
  function saveDraw() {
    safeSet(LS.drawStore, JSON.stringify(App.drawStore));
  }

  /* 고른 시트를 App.draw 로 묶습니다 — 나머지 뽑기 코드는 늘 '지금 시트'만 봅니다 */
  function bindActiveDraw() {
    var sh = C.drawStoreSheet(App.drawStore, App.drawStore.activeId);
    if (!sh) {
      sh = C.createDrawSheet({ index: 0 });
      App.drawStore.sheets = [sh];
    }
    App.drawStore.activeId = sh.id;
    App.draw = sh;
    Draw.n = sh.board.length;
    return sh;
  }

  function loadDraw() {
    var raw = null, legacy = null;
    try { raw = JSON.parse(safeGet(LS.drawStore) || 'null'); } catch (e) { raw = null; }
    if (!raw) {
      /* v20 이하: 판 한 장(cp_draw_v1) → 1번 시트로 그대로 옮겨 옵니다 */
      try { legacy = JSON.parse(safeGet(LS.draw) || 'null'); } catch (e) { legacy = null; }
    }
    /* 예전 판이 포인트 상품이었으니 시트 이름은 '포인트 뽑기'로 */
    App.drawStore = C.normalizeDrawStore(raw || legacy || {}, { firstTitle: legacy ? '포인트 뽑기' : '' });
    bindActiveDraw();
    saveDraw();
  }

  /* ---------- 요약 ---------- */
  function drawRemain() { return C.drawRemaining(App.draw); }

  function renderDrawSum() {
    if (!el.drawSum) return;
    var rem = drawRemain();
    var d = App.draw;
    var parts = [];
    /* v22: 등수마다 '남음'과 '뽑힘'을 칩 하나에 같이 — 숫자만 있으면 헷갈리니
       남음/뽑힘 글자를 붙이고, 폰에서는 좁아서 '남'·'뽑'으로 줄입니다. */
    for (var r = 0; r < C.DRAW.RANK_N; r++) {
      var got = rem.picked[r], leftR = rem.ranks[r];
      parts.push('<span class="ds r' + r + (leftR ? '' : ' done') + (got ? ' has' : '') + '"' +
        ' title="' + esc(d.names[r]) + '"' +
        ' aria-label="' + esc(C.DRAW.RANKS[r] + ' ' + d.names[r] + ' · 남음 ' + leftR + '개 · 뽑힘 ' + got + '개') + '">' +
        '<span class="ds-top"><span class="ds-rank">' + esc(C.DRAW.RANKS[r]) + '</span>' +
          '<span class="ds-name">' + esc(d.names[r]) + '</span></span>' +
        '<span class="ds-nums">' +
          '<span class="ds-l"><i>남<em>음</em></i><b>' + leftR + '</b></span>' +
          '<span class="ds-dot" aria-hidden="true">·</span>' +
          '<span class="ds-p"><i>뽑<em>힘</em></i><b>' + got + '</b></span>' +
        '</span></span>');
    }
    parts.push('<span class="ds-all">남은 <b>' + rem.left + '</b>/' + rem.total +
      ' <span class="ds-dot" aria-hidden="true">·</span> <span class="ds-allp">뽑힘 <b>' + rem.pickedAll + '</b></span></span>');
    el.drawSum.innerHTML = parts.join('');
  }

  /* ---------- 칸 ---------- */
  function drawMotif(i) {
    var list = DRAW_MOTIF[App.draw.theme] || DRAW_MOTIF.classic;
    return list[i % list.length];
  }

  function drawCellHTML(i, r, opened) {
    var label = C.DRAW.RANKS[r] || '';
    var name = App.draw.names[r] || '';
    return '<button type="button" class="draw-cell' + (opened ? ' opened' : '') + '" data-i="' + i + '" data-rank="' + r + '"' +
      ' aria-label="' + (i + 1) + '번' + (opened ? ' · ' + esc(label) + ' ' + esc(name) + ' · 뽑힘' : '') + '"' + '>' +
      '<span class="dc-motif" aria-hidden="true">' + esc(drawMotif(i)) + '</span>' +
      '<b class="dc-no">' + (i + 1) + '</b>' +
      (opened ? '<span class="dc-rank r' + r + '">' + esc(label) + '</span>' +
        '<span class="dc-prize">' + esc(name) + '</span>' : '') +
      '</button>';
  }

  /* 칸 폭에 맞춰 번호·글씨 크기를 키우거나 줄입니다 (폰 5~6열 · TV 한눈에) */
  function drawLayout() {
    if (!el.drawGrid || !el.drawBoard || el.viewDraw.hidden) return;
    var W = Math.max(120, el.drawBoard.clientWidth - 16);
    var H = Math.max(120, el.drawBoard.clientHeight - 16);
    var n = Math.max(1, App.draw.board.length);
    var gap = W < 430 ? 6 : 8;
    var cols;
    if (window.innerWidth < 700) {
      /* 폰: 5~6열, 세로로 스크롤 */
      cols = Math.min(n, Math.max(4, Math.min(6, Math.floor(W / 54))));
    } else {
      /* PC/TV: 화면에 한눈에 들어가면서 칸이 가장 큰 열 수 */
      var best = 0, bestScore = -1;
      for (var c = 1; c <= Math.min(n, 24); c++) {
        var rows = Math.ceil(n / c);
        var sw = (W - gap * (c - 1)) / c;
        var sh = (H - gap * (rows - 1)) / rows;
        var size = Math.min(sw, Math.max(sh, 24));
        var score = size + (sh >= 46 ? 1000 : 0);
        if (score > bestScore) { bestScore = score; best = c; }
      }
      cols = best || Math.min(n, 8);
    }
    cols = Math.max(1, Math.min(n, cols));
    var cw = Math.floor((W - gap * (cols - 1)) / cols);
    Draw.cols = cols;
    el.drawGrid.style.setProperty('--cols', cols);
    el.drawGrid.style.setProperty('--gap', gap + 'px');
    el.drawGrid.style.setProperty('--cellw', Math.max(28, cw) + 'px');
  }

  function renderDrawGrid(force) {
    if (!el.drawGrid) return;
    var d = App.draw;
    var sig = d.theme + '|' + d.board + '|' + d.open;
    if (!force && sig === Draw.gridSig) { renderDrawSum(); return; }
    Draw.gridSig = sig;
    var html = [];
    for (var i = 0; i < d.board.length; i++) {
      html.push(drawCellHTML(i, Number(d.board.charAt(i)) || 0, d.open.charAt(i) === '1'));
    }
    el.drawGrid.innerHTML = html.join('');
    renderDrawSum();
    drawLayout();
  }

  /* 한 칸만 다시 그립니다 (뽑을 때 통째로 다시 그리면 방금 칸의 연출이 사라짐) */
  function markDrawCell(i) {
    if (!el.drawGrid) return;
    var old = el.drawGrid.children[i];
    if (!old) return;
    var r = Number(App.draw.board.charAt(i)) || 0;
    old.insertAdjacentHTML('afterend', drawCellHTML(i, r, true));
    var cell = old.nextElementSibling;
    old.parentNode.removeChild(old);
    if (cell) {
      cell.classList.add('just');
      setTimeout(function () { cell.classList.remove('just'); }, 520);
    }
    renderDrawSum();
  }

  /* ---------- 설정 (상품 이름 · 개수) ---------- */
  function renderDrawSettings() {
    var d = App.draw;
    for (var r = 0; r < C.DRAW.RANK_N; r++) {
      var nameEl = el['drawName' + r];
      var cntEl = el['drawCnt' + r];
      if (nameEl && document.activeElement !== nameEl) nameEl.value = d.names[r];
      if (cntEl && document.activeElement !== cntEl) cntEl.value = d.counts[r];
    }
    var total = C.drawCellTotal(d.counts);
    if (el.drawTotal) {
      el.drawTotal.className = 'dcg-total' + (total < C.DRAW.MIN_CELLS || total > C.DRAW.MAX_CELLS ? ' dcg-warn' : '');
      el.drawTotal.textContent = '총 ' + total + '칸' +
        (d.board.length && total !== d.board.length ? ' · 새 뽑기판을 누르면 ' + total + '칸으로 바뀝니다' : '');
    }
    renderDrawSheets();
  }

  function setDrawCount(r, v) {
    App.draw.counts[r] = C.normalizeDrawCount(v);
    saveDraw();
    renderDrawSettings();
    publishSoon();
  }

  function setDrawName(r, v) {
    App.draw.names[r] = C.normalizeDrawName(v, r);
    saveDraw();
    publishSoon();
  }

  /* ---------- 테마 · 설정 패널 · 서브 탭 ---------- */
  function drawTitleText() {
    var t = App.draw.theme;
    return t === 'christmas' ? '🎄 크리스마스 뽑기!' :
      (t === 'halloween' ? '🎃 할로윈 뽑기!' : '⭐ 추억의 뽑기!');
  }

  function renderDrawTheme() {
    if (el.viewDraw) el.viewDraw.dataset.theme = App.draw.theme;
    if (el.drawOv) el.drawOv.dataset.theme = App.draw.theme;
    if (el.drawTitle) el.drawTitle.textContent = drawTitleText();
    if (el.drawSheetName) el.drawSheetName.textContent = App.draw.title;
    $$('#drawThemes .draw-theme').forEach(function (b) {
      var on = b.dataset.theme === App.draw.theme;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function setDrawTheme(t) {
    var next = C.normalizeDrawTheme(t);
    if (next === App.draw.theme) return;
    App.draw.theme = next;
    saveDraw();
    Draw.gridSig = '';
    renderDrawTheme();
    renderDrawGrid(true);
    requestAnimationFrame(drawLayout);
    publishSoon();
    Sfx.tap();
  }

  /* ---------- 시트(판) 여러 장: 고르기 · 만들기 · 이름 · 지우기 ---------- */
  function drawSheetIndex() {
    var list = App.drawStore.sheets || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === App.drawStore.activeId) return i;
    return 0;
  }

  function renderDrawSheets() {
    var list = App.drawStore.sheets || [];
    if (el.drawSheets) {
      var html = [];
      list.forEach(function (s) {
        var on = s.id === App.drawStore.activeId;
        html.push('<button type="button" class="draw-sheet' + (on ? ' on' : '') + '" data-sheet="' + esc(s.id) + '"' +
          ' role="tab" aria-selected="' + (on ? 'true' : 'false') + '" title="' + esc(s.title) + '">' +
          esc(s.title) + '</button>');
      });
      if (list.length < C.DRAW.SHEET_MAX) {
        html.push('<button type="button" class="draw-sheet add" id="drawSheetAdd" title="새 뽑기 시트 만들기">＋ 새 시트</button>');
      }
      el.drawSheets.innerHTML = html.join('');
    }
    if (el.drawSheetName) el.drawSheetName.textContent = App.draw.title;
    if (el.drawSheetTitle && document.activeElement !== el.drawSheetTitle) el.drawSheetTitle.value = App.draw.title;
    var only = list.length < 2;
    if (el.drawSheetDelBtn) {
      el.drawSheetDelBtn.hidden = only;
      el.drawSheetDelBtn.disabled = only;
      if (only) disarmDrawSheetDel();
    }
    if (el.drawSheetNewBtn) el.drawSheetNewBtn.disabled = list.length >= C.DRAW.SHEET_MAX;
    if (el.drawSheetHint) {
      el.drawSheetHint.textContent = list.length >= C.DRAW.SHEET_MAX
        ? '시트는 최대 ' + C.DRAW.SHEET_MAX + '장까지 만들어요.'
        : '시트마다 상품 · 테마 · 뽑은 칸이 따로 저장돼요 (지금 ' + list.length + '/' + C.DRAW.SHEET_MAX + '장).';
    }
  }

  /* 다른 시트로 전환 — 그 시트의 제목 · 테마 · 상품 구성 · 진행된 판으로 바뀝니다 */
  function switchDrawSheet(id, opts) {
    opts = opts || {};
    var sh = C.drawStoreSheet(App.drawStore, id);
    if (!sh) return false;
    if (sh.id === App.drawStore.activeId && !opts.force) return false;
    if (drawPrizeOpen()) closeDrawPrize(true);
    App.drawStore.activeId = sh.id;
    bindActiveDraw();
    Draw.gridSig = '';
    Draw.lastEvAt = 0;
    Draw.armedAt = 0;
    saveDraw();
    renderDrawSheets();
    renderDrawTheme();
    renderDrawSettings();
    renderDrawGrid(true);
    requestAnimationFrame(drawLayout);
    if (!opts.quiet) {
      Sfx.tap();
      toast('🎟️ ' + sh.title, 1500);
    }
    if (!opts.remote) publishNow();
    return true;
  }

  /* 새 시트 — 새로 만들고 바로 설정(이름)을 열어 줍니다 */
  function addDrawSheet(opts) {
    opts = opts || {};
    if (drawPrizeOpen()) closeDrawPrize(true);
    var sh = C.drawStoreAdd(App.drawStore, { title: opts.title, index: (App.drawStore.sheets || []).length });
    if (!sh) {
      toast('시트는 최대 ' + C.DRAW.SHEET_MAX + '장까지 만들 수 있어요');
      return null;
    }
    bindActiveDraw();
    Draw.gridSig = '';
    Draw.lastEvAt = 0;
    saveDraw();
    renderDrawSheets();
    renderDrawTheme();
    renderDrawSettings();
    renderDrawGrid(true);
    requestAnimationFrame(drawLayout);
    Sfx.unlock();
    Sfx.riffle();
    toast('🎟️ 새 시트를 만들었어요 — 이름을 적어 주세요', 2000);
    publishNow();
    if (!opts.noCfg) openDrawCfg(true);
    return sh;
  }

  function renameDrawSheet(v, quiet) {
    var before = App.draw.title;
    var sh = C.drawStoreRename(App.drawStore, App.draw.id, v);
    if (!sh) return false;
    if (sh.title === before) return false;
    saveDraw();
    renderDrawSheets();
    if (!quiet) publishNow(); else publishSoon();
    return true;
  }

  /* 🗑️ 이 시트 삭제 — 두 번 눌러 확인 (실수로 지우지 않게) */
  function disarmDrawSheetDel() {
    clearTimeout(Draw.delTimer);
    Draw.delTimer = 0;
    if (!el.drawSheetDelBtn) return;
    el.drawSheetDelBtn.classList.remove('arm');
    el.drawSheetDelBtn.textContent = '🗑️ 이 시트 삭제';
  }

  function removeDrawSheet() {
    var list = App.drawStore.sheets || [];
    if (list.length < 2) return false;
    if (!Draw.delArm) {
      Draw.delArm = true;
      if (el.drawSheetDelBtn) {
        el.drawSheetDelBtn.classList.add('arm');
        el.drawSheetDelBtn.textContent = '정말 지울까요? (한 번 더)';
      }
      Draw.delTimer = setTimeout(function () { Draw.delArm = false; disarmDrawSheetDel(); }, 4000);
      return false;
    }
    Draw.delArm = false;
    disarmDrawSheetDel();
    var title = App.draw.title;
    if (drawPrizeOpen()) closeDrawPrize(true);
    if (!C.drawStoreRemove(App.drawStore, App.draw.id)) return false;
    bindActiveDraw();
    Draw.gridSig = '';
    Draw.lastEvAt = 0;
    saveDraw();
    renderDrawSheets();
    renderDrawTheme();
    renderDrawSettings();
    renderDrawGrid(true);
    requestAnimationFrame(drawLayout);
    Sfx.tap();
    toast('🗑️ "' + title + '" 시트를 지웠어요', 1800);
    publishNow();
    return true;
  }

  /* ⚙️ 설정은 모달로만 — 닫으면 깔끔한 뽑기판으로 돌아옵니다 (판은 그대로) */
  function drawCfgOpen() { return !!(el.drawCfgModal && el.drawCfgModal.classList.contains('show')); }

  function openDrawCfg(focusTitle) {
    if (!el.drawCfgModal) return;
    renderDrawSettings();
    var wasOpen = el.drawCfgModal.classList.contains('show');
    el.drawCfgModal.classList.add('show');
    if (el.drawCfgBtn) el.drawCfgBtn.setAttribute('aria-expanded', 'true');
    if (!wasOpen) pushAux();
    Sfx.tap();
    setTimeout(function () {
      try {
        /* 그 사이 사용자가(또는 자동 검증이) 이미 입력칸을 눌렀으면 초점을 빼앗지 않습니다 */
        var ae = document.activeElement;
        if (ae && ae !== document.body && el.drawCfgModal && el.drawCfgModal.contains(ae)) return;
        var f = focusTitle && el.drawSheetTitle ? el.drawSheetTitle : el.drawName0;
        f.focus();
        f.select();
      } catch (e) {}
    }, 60);
  }

  function closeDrawCfg(fromHistory) {
    if (!drawCfgOpen()) return;
    closeAux('drawcfg', fromHistory);
    if (el.drawCfgBtn) el.drawCfgBtn.setAttribute('aria-expanded', 'false');
    requestAnimationFrame(drawLayout);
  }

  function renderToolsBar() {
    if (!el.toolsTabs) return;
    $$('#toolsTabs .tool-tab').forEach(function (b) {
      var on = b.dataset.tool === App.tool;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    if (el.toolsNote) el.toolsNote.textContent = App.tool === 'draw'
      ? '번호를 부르면 바로 뽑혀요'
      : (App.tool === 'dodge' ? '초능력 카드를 뽑아 뒤집어요' : (App.tool === 'word' ? '그림·힌트로 맞히는 단어 놀이' : '던져서 숫자 뽑기'));
  }

  /* 도구 화면 안에서 서브 탭 전환 (같은 화면이라 history 는 그대로) */
  function setTool(t, quiet) {
    var next = normalizeTool(t);
    if (App.tool === next && App.view === 'dice') {
      if (!quiet) { renderToolsBar(); renderToolPanes(); }
      return;
    }
    if (App.tool === 'word' && next !== 'word') wordHush();
    App.tool = next;
    saveTool();
    renderToolsBar();
    renderToolPanes();
    if (!quiet) {
      Sfx.tap();
      /* v39: 도구 서브 탭 이동도 내비게이션 — 원격 내용 스냅샷이 탭을 되돌리지 않게 */
      if (!Sync.applying) markNav();
      updateHeader();
      publishSoon();
    }
  }

  function renderToolPanes() {
    var toolsOpen = App.view === 'dice';
    if (el.viewDice) el.viewDice.hidden = !(toolsOpen && App.tool === 'dice');
    if (el.viewDraw) el.viewDraw.hidden = !(toolsOpen && App.tool === 'draw');
    if (el.viewDodge) el.viewDodge.hidden = !(toolsOpen && App.tool === 'dodge');
    if (el.viewWord) el.viewWord.hidden = !(toolsOpen && App.tool === 'word');
    if (toolsOpen && App.tool === 'draw') {
      renderDrawTheme();
      renderDrawSettings();
      renderDrawGrid(false);
      requestAnimationFrame(drawLayout);
    }
    if (toolsOpen && App.tool === 'dodge') {
      renderDodgeSheets();
      renderDodgeCounts();
      renderDodgeGrid(false);
      requestAnimationFrame(dodgeLayout);
    }
    if (toolsOpen && App.tool === 'word') renderWord();
  }

  /* ---------- 뽑기 ---------- */
  function drawSay(msg) {
    toast(msg);
    if (el.drawPickNo) {
      el.drawPickNo.classList.remove('err');
      void el.drawPickNo.offsetWidth;
      el.drawPickNo.classList.add('err');
      setTimeout(function () { if (el.drawPickNo) el.drawPickNo.classList.remove('err'); }, 600);
    }
  }

  /* 당첨 연출: 등수마다 폭죽·빛줄기·카드 팝이 다릅니다 */
  function spawnConfetti(r) {
    if (!el.drawFx) return;
    el.drawFx.innerHTML = '';
    var count = r === 0 ? 96 : (r === 1 ? 56 : (r === 2 ? 26 : 0));
    if (!count) return;
    var palette = (DRAW_CONF[App.draw.theme] || DRAW_CONF.classic).slice();
    if (r === 1) palette = ['#f1f5f9', '#cbd5e1', '#ff9f1c', '#ffd93b', '#94a3b8'];
    if (r === 2) palette = palette.slice(0, 3);
    var html = '';
    for (var i = 0; i < count; i++) {
      var c = palette[i % palette.length];
      var x = Math.random() * 100;
      var w = 6 + Math.random() * 8;
      var h = 8 + Math.random() * 12;
      var dur = ((r === 0 ? 2.1 : 1.8) + Math.random() * 1.3).toFixed(2);
      var delay = (Math.random() * (r === 0 ? 0.85 : 0.45)).toFixed(2);
      var drift = (Math.random() * 26 - 13).toFixed(1);
      var rot = Math.round(Math.random() * 360);
      html += '<i style="--x:' + x.toFixed(1) + '%;--w:' + w.toFixed(0) + 'px;--h:' + h.toFixed(0) +
        'px;--c:' + c + ';--dur:' + dur + 's;--delay:' + delay + 's;--drift:' + drift + 'vw;--r:' + rot + 'deg"></i>';
    }
    el.drawFx.innerHTML = html;
  }

  function drawPrizeOpen() {
    return !!(el.drawOv && !el.drawOv.hidden && el.drawOv.classList.contains('show'));
  }

  function showDrawPrize(num, r, remote) {
    if (!el.drawOv) return;
    clearTimeout(Draw.closeTimer);
    Draw.evLocal = !remote;
    Draw.remoteOpen = !!remote;
    var rank = Math.max(0, Math.min(C.DRAW.RANK_N - 1, Math.round(Number(r) || 0)));
    el.drawOv.dataset.theme = App.draw.theme;
    el.drawOv.dataset.rank = String(rank);
    el.drawOvRank.textContent = C.DRAW.RANKS[rank];
    el.drawOvRank.className = 'ov-rank r' + rank;
    /* 꽝은 축하 대신 아쉬운 한마디 */
    el.drawOvTitle.textContent = rank === C.DRAW.BLANK ? '아쉽네요!' : '축하합니다!';
    el.drawOvPrize.textContent = App.draw.names[rank];
    el.drawOvNo.textContent = '🎟️ ' + num + '번';
    el.drawOv.className = 'draw-ov show fx-' + (DRAW_FX[rank] || 'rest');
    el.drawOv.hidden = false;
    /* iOS Safari: 닫았다 다시 열면 ovPop 이 다시 돌지 않고 opacity:0 에 멈추던 문제 →
       카드 애니메이션을 매번 새로 걸어 줍니다 */
    if (el.drawOvCard) {
      el.drawOvCard.style.animation = 'none';
      void el.drawOvCard.offsetWidth;
      el.drawOvCard.style.animation = '';
    }
    spawnConfetti(rank);
    Sfx.unlock();
    Sfx.drawTear();
    Sfx.drawPrize(rank);
    Draw.lastSfx = 'drawPrize:' + rank;
    Draw.lastFx = DRAW_FX[rank];
    Draw.lastPrize = { no: num, rank: rank, name: App.draw.names[rank] };
    ovPush('drawov');
  }

  function closeDrawPrize(instant, fromHistory) {
    if (!el.drawOv) return;
    clearTimeout(Draw.closeTimer);
    /* 이 기기에서 뽑은 당첨을 닫으면 연결된 PC/TV의 오버레이도 같이 닫아 줍니다 */
    var wasLocal = Draw.evLocal;
    Draw.evLocal = false;
    Draw.remoteOpen = false;
    if (wasLocal && App.draw.ev && App.draw.ev.i >= 1) {
      App.draw.ev = { i: 0, r: 0, at: 0 };
      saveDraw();
      publishNow();
    }
    el.drawOv.classList.remove('show');
    var hide = function () {
      el.drawOv.hidden = true;
      if (el.drawFx) el.drawFx.innerHTML = '';
      Draw.closeTimer = 0;
    };
    if (instant) hide(); else Draw.closeTimer = setTimeout(hide, 220);
    if (!instant && !fromHistory) ovPopHistory('drawov');
  }

  function drawPick(num, opts) {
    opts = opts || {};
    var d = App.draw;
    var n = d.board.length;
    var i = Math.round(Number(num));
    if (!isFinite(i) || i < 1 || i > n) {
      drawSay('1~' + n + '번 사이로 입력해 주세요');
      return false;
    }
    if (d.open.charAt(i - 1) === '1') {
      drawSay('이미 뽑힌 번호예요!');
      return false;
    }
    var r = Number(d.board.charAt(i - 1)) || 0;
    var open = d.open.split('');
    open[i - 1] = '1';
    d.open = open.join('');
    d.ev = { i: i, r: r, at: Math.round(syncServerNow()) };
    Draw.lastEvAt = d.ev.at;
    saveDraw();
    markDrawCell(i - 1);
    showDrawPrize(i, r);
    if (!opts.remote) publishNow();
    return true;
  }

  /* 설정 입력창에 지금 적힌 값을 그대로 읽어 둡니다 (초기화 직전) */
  function syncDrawCfgInputs() {
    for (var r = 0; r < C.DRAW.RANK_N; r++) {
      var nameEl = el['drawName' + r];
      var cntEl = el['drawCnt' + r];
      if (nameEl) App.draw.names[r] = C.normalizeDrawName(nameEl.value, r);
      if (cntEl) App.draw.counts[r] = C.normalizeDrawCount(cntEl.value);
    }
    saveDraw();
  }

  function newDrawBoard(opts) {
    opts = opts || {};
    if (!opts.remote) syncDrawCfgInputs();
    var d = App.draw;
    var total = C.drawCellTotal(d.counts);
    if (total < C.DRAW.MIN_CELLS || total > C.DRAW.MAX_CELLS) {
      toast('개수 합계를 ' + C.DRAW.MIN_CELLS + '~' + C.DRAW.MAX_CELLS + '칸으로 맞춰 주세요 (지금 ' + total + '칸)');
      return false;
    }
    d.board = C.makeDrawBoard(d.counts);
    d.open = '';
    while (d.open.length < d.board.length) d.open += '0';
    d.ev = { i: 0, r: 0, at: 0 };
    Draw.lastEvAt = 0;
    Draw.gridSig = '';
    saveDraw();
    closeDrawPrize(true);
    renderDrawSettings();
    renderDrawGrid(true);
    requestAnimationFrame(drawLayout);
    if (drawCfgOpen()) closeDrawCfg();
    if (!opts.quiet) {
      Sfx.unlock();
      Sfx.riffle();
      toast('🔄 새 뽑기판 ' + d.board.length + '칸을 만들었어요', 1800);
    }
    if (!opts.remote) publishNow();
    return true;
  }

  /* 번호 입력 → 뽑기 */
  function drawPickFromInput() {
    if (!el.drawPickNo) return;
    var raw = String(el.drawPickNo.value || '').trim();
    var n = App.draw.board.length;
    if (!raw) { drawSay('1~' + n + '번 사이로 입력해 주세요'); return; }
    var ok = drawPick(raw);
    if (ok) { el.drawPickNo.value = ''; el.drawPickNo.blur(); }
  }

  /* =========================================================
   * ⚡ 초능력 피구 (v23) — 🧰 도구 3번째 도구
   *   · 팀 시트(처음엔 🔵 청팀·🔴 홍팀)마다 손패가 완전히 따로
   *   · [🃏 카드 뽑기] → 정한 장수만큼 카드가 '모두 뒷면'으로 놓임
   *   · 카드를 터치하면 앞면이 크게 열립니다(⭐️1~3 성급 · 이름 · 그림 · 효과)
   *   · [🔥 사용] = 불꽃과 함께 소각(회색 탄 자국 · 🔥소각됨 · 이번 손패에서 다시 못 씀)
   *     [↩️ 취소] = 그냥 뒤집힌 뒷면으로 돌아감(소각 안 됨)
   *   · v29: 소각돼도 덱에서 빠지지 않습니다 — 다음 [🃏 카드 뽑기]는 늘 28장 전체에서 새로 뽑음
   * ======================================================= */
  var Dodge = {
    i: -1, open: false, burning: false, remoteOpen: false,
    lastEvAt: 0, armedAt: 0, gridSig: '', closeTimer: 0, cols: 3,
    delArm: false, delTimer: 0, renameOpen: false, vsSig: '', ctx: null,
    ev: { kind: '', i: 0, at: 0 }
  };

  /* v30: ⏱ 경기 타이머 표시 캐시 + 📖 카드 설명(도감) 상태 */
  var Match = { sig: '', endedAt: 0, inputTimer: 0 };
  var Cat = { open: false, id: '' };

  /* ---------- 저장 (시트 여러 장) ---------- */
  function saveDodge() {
    safeSet(LS.dodge, JSON.stringify(App.dodgeStore));
  }

  function bindActiveDodge() {
    var sh = C.dodgeStoreSheet(App.dodgeStore, App.dodgeStore.activeId);
    if (!sh) {
      App.dodgeStore = C.defaultDodgeStore();
      sh = C.dodgeStoreSheet(App.dodgeStore, App.dodgeStore.activeId);
    }
    App.dodgeStore.activeId = sh.id;
    /* v28: VS 로 볼 두 팀이 지워졌거나 같은 팀이 되면 바로잡습니다 */
    App.dodgeStore.vs = C.dodgeVsPair(App.dodgeStore.vs, App.dodgeStore.sheets);
    App.dodge = sh;
    return sh;
  }

  function loadDodge() {
    var raw = null;
    try { raw = JSON.parse(safeGet(LS.dodge) || 'null'); } catch (e) { raw = null; }
    App.dodgeStore = C.normalizeDodgeStore(raw || {});
    bindActiveDodge();
    saveDodge();
    applyDodgeVsUI();
    /* v30: 경기 타이머는 앱을 열면 늘 5:00 대기로 시작합니다 */
    App.match = C.normalizeMatchTimer({});
    renderDodgeMatch(true);
    /* 앱을 다시 열어도 발동 중이던 카드의 타이머가 이어서 돕니다 (끝났으면 첫 틱에서 소각) */
    dodgeTick();
  }

  function dodgePaneOpen() {
    return App.view === 'dice' && App.tool === 'dodge';
  }

  /* =========================================================
   * ⚔️ VS 보기 (v28) — 청팀·홍팀 두 팀을 한 화면에
   *   · 상단 [⚔️ VS 보기] 를 누르면 왼쪽(위) A팀 · 오른쪽(아래) B팀
   *   · 두 팀 모두 뽑기·뒤집기·사용·취소·🔄·타이머·소각 전부 그대로
   * ======================================================= */
  /* 지금 VS 로 볼 두 팀 id — 둘 다 실제 시트고 서로 다를 때만 */
  function dodgeVsIds() {
    var vs = App.dodgeStore.vs;
    if (!vs || !vs.on) return null;
    var a = C.dodgeStoreSheet(App.dodgeStore, vs.a);
    var b = C.dodgeStoreSheet(App.dodgeStore, vs.b);
    if (!a || !b || a.id !== vs.a || b.id !== vs.b || a.id === b.id) return null;
    return [a.id, b.id];
  }

  function dodgeVsOn() { return !!dodgeVsIds(); }

  /* VS 패널(위젯) — slot 'a' = 왼쪽(위) · 'b' = 오른쪽(아래) */
  function dodgeVsPanels() {
    var out = [];
    [['a', 0], ['b', 1]].forEach(function (p) {
      var panel = el.dodgeVs ? el.dodgeVs.querySelector('.dvs-panel[data-slot="' + p[0] + '"]') : null;
      var team = panel ? panel.dataset.team : '';
      var sh = team ? C.dodgeStoreSheet(App.dodgeStore, team) : null;
      if (!panel || !sh || sh.id !== team) return;
      out.push({
        slot: p[0], sheet: sh, panel: panel,
        grid: panel.querySelector('.dvs-grid'),
        stage: panel.querySelector('.dvs-stage'),
        empty: panel.querySelector('.dvs-empty')
      });
    });
    return out;
  }

  function dodgeVsPanelOf(sheetId) {
    var list = dodgeVsPanels();
    for (var i = 0; i < list.length; i++) if (list[i].sheet.id === sheetId) return list[i];
    return null;
  }

  /* 이 시트의 카드가 지금 화면 어느 그리드에 그려져 있는지 */
  function dodgeGridFor(sheetId) {
    if (sheetId && dodgeVsOn()) {
      var p = dodgeVsPanelOf(sheetId);
      if (p && p.grid) return p.grid;
      return null;
    }
    if (!sheetId || sheetId === App.dodge.id) return el.dodgeGrid;
    return null;
  }

  /* 카드 조작 한 벌의 대상 — { sheet, grid } */
  function dodgeCtx(sheetId) {
    var sheet = sheetId ? C.dodgeStoreSheet(App.dodgeStore, sheetId) : App.dodge;
    if (!sheet) sheet = App.dodge;
    return { sheet: sheet, grid: dodgeGridFor(sheet.id) || el.dodgeGrid };
  }

  /* 지금 크게 보기(오버레이)가 가리키는 시트·그리드 */
  function dodgeCurSheet() { return (Dodge.ctx && Dodge.ctx.sheet) || App.dodge; }
  function dodgeCurGrid() { return (Dodge.ctx && Dodge.ctx.grid) || el.dodgeGrid; }

  /* VS 보기 켜기/끄기 */
  function setDodgeVs(on, opts) {
    opts = opts || {};
    var vs = App.dodgeStore.vs || {};
    var next = C.dodgeVsPair({ on: on ? 1 : 0, a: vs.a, b: vs.b }, App.dodgeStore.sheets);
    if (on && !next.on) {
      toast('두 팀이 있어야 VS로 볼 수 있어요', 1700);
      return false;
    }
    if (!!next.on === !!vs.on && next.a === vs.a && next.b === vs.b) return false;
    App.dodgeStore.vs = next;
    if (Dodge.open) closeDodgeCard(true);
    saveDodge();
    Dodge.gridSig = '';
    applyDodgeVsUI();
    renderDodgeGrid(true);
    requestAnimationFrame(dodgeLayout);
    if (!opts.quiet) {
      Sfx.unlock();
      Sfx.tap();
      toast(next.on ? '⚔️ VS 보기 — 두 팀을 한 화면에' : '▭ 1팀 보기', 1500);
    }
    if (!opts.remote) publishNow();
    return true;
  }

  /* VS 로 볼 팀 바꾸기 (3팀 이상일 때 위/아래 칸을 각각 고름) */
  function setDodgeVsPick(slot, id) {
    var ids = dodgeVsIds() || [];
    if (!ids.length) return false;
    var a = ids[0], b = ids[1];
    var want = C.dodgeSheetIdOf ? C.dodgeSheetIdOf(id) : String(id || '');
    var hit = C.dodgeStoreSheet(App.dodgeStore, want);
    if (!hit || hit.id !== want) return false;
    if (slot === 'b') {
      if (want === a) { b = a; a = ids[1]; } else { b = want; }
    } else if (want === b) {
      a = b; b = ids[0];
    } else {
      a = want;
    }
    var next = C.dodgeVsPair({ on: 1, a: a, b: b }, App.dodgeStore.sheets);
    if (!next.on) return false;
    App.dodgeStore.vs = next;
    if (Dodge.open) closeDodgeCard(true);
    saveDodge();
    Dodge.gridSig = '';
    Dodge.vsSig = '';
    applyDodgeVsUI();
    renderDodgeGrid(true);
    requestAnimationFrame(dodgeLayout);
    Sfx.unlock();
    Sfx.tap();
    publishNow();
    return true;
  }

  /* VS 전환 버튼·팀 고르기·양팀 동시 뽑기 표시를 지금 상태에 맞춥니다 */
  function applyDodgeVsUI() {
    var list = App.dodgeStore.sheets || [];
    var on = dodgeVsOn();
    if (el.viewDodge) el.viewDodge.classList.toggle('vs-on', on);
    if (el.dodgeVsToggle) {
      el.dodgeVsToggle.hidden = list.length < 2;
      el.dodgeVsToggle.textContent = on ? '▭ 1팀 보기' : '⚔️ VS 보기';
      el.dodgeVsToggle.setAttribute('aria-pressed', on ? 'true' : 'false');
      el.dodgeVsToggle.title = on ? '한 팀씩 크게 보기' : '청팀·홍팀 카드를 한 화면에 (VS 보기)';
    }
    if (el.dodgeVsDrawAll) el.dodgeVsDrawAll.hidden = !on;
    if (el.dodgeVsPicks) {
      var showPicks = on && list.length > 2;
      el.dodgeVsPicks.hidden = !showPicks;
      if (showPicks) renderDodgeVsPicks();
    }
    if (on) {
      if (!el.dodgeVs.children.length) Dodge.vsSig = '';
      renderDodgeVsPanels(false);
    } else if (el.dodgeVs && el.dodgeVs.children.length) { el.dodgeVs.innerHTML = ''; Dodge.vsSig = ''; }
  }

  function renderDodgeVsPicks() {
    if (!el.dodgeVsPickA || !el.dodgeVsPickB) return;
    var list = App.dodgeStore.sheets || [];
    var ids = dodgeVsIds() || ['', ''];
    var html = list.map(function (s) {
      return '<option value="' + esc(s.id) + '">' + esc(s.title) + '</option>';
    }).join('');
    [[el.dodgeVsPickA, ids[0]], [el.dodgeVsPickB, ids[1]]].forEach(function (p) {
      if (p[0].innerHTML !== html) p[0].innerHTML = html;
      p[0].value = p[1];
    });
  }

  /* 두 팀 패널(머리줄 + 카드 무대) 만들기 — 팀·이름·장수가 바뀔 때만 */
  function renderDodgeVsPanels(force) {
    if (!el.dodgeVs) return;
    var ids = dodgeVsIds();
    if (!ids) { el.dodgeVs.innerHTML = ''; Dodge.vsSig = ''; return; }
    var sheets = ids.map(function (id) { return C.dodgeStoreSheet(App.dodgeStore, id); });
    var sig = sheets.map(function (s) { return s.id + '|' + s.title + '|' + s.drawCount; }).join('#');
    if (!force && sig === Dodge.vsSig) { renderDodgeVsSums(); return; }
    Dodge.vsSig = sig;
    Dodge.gridSig = '';
    var html = '';
    sheets.forEach(function (sh, k) {
      var slot = k ? 'b' : 'a';
      var opts = '';
      for (var n = C.DODGE.HAND_MIN; n <= C.DODGE.HAND_MAX; n++) {
        opts += '<option value="' + n + '"' + (sh.drawCount === n ? ' selected' : '') + '>' + n + '</option>';
      }
      html += '<section class="dvs-panel" data-team="' + esc(sh.id) + '" data-slot="' + slot + '"' +
        ' aria-label="' + esc(sh.title) + ' 카드">' +
        '<div class="dvs-head">' +
          '<b class="dvs-title" title="' + esc(sh.title) + '">' + esc(sh.title) + '</b>' +
          '<span class="dvs-sum" data-dsum="' + esc(sh.id) + '"></span>' +
          '<label class="dvs-cntwrap"><span>장수</span>' +
            '<select class="dvs-cnt" data-cnt="' + esc(sh.id) + '" aria-label="' + esc(sh.title) + ' 뽑을 카드 장수">' + opts + '</select>' +
          '</label>' +
          '<button type="button" class="dvs-draw" data-draw="' + esc(sh.id) + '">🃏 카드 뽑기</button>' +
        '</div>' +
        '<div class="dvs-stage">' +
          '<div class="dvs-grid" id="' + (k ? 'dodgeVsGridB' : 'dodgeVsGridA') + '" data-team="' + esc(sh.id) + '"' +
            ' role="group" aria-label="' + esc(sh.title) + ' 카드"></div>' +
          '<div class="dvs-empty" data-empty="' + esc(sh.id) + '"><b>🃏 카드 뽑기</b><span>장수를 고르고 눌러 주세요</span></div>' +
        '</div>' +
      '</section>';
      if (k === 0) html += '<div class="dvs-div" aria-hidden="true"><span>⚡ VS ⚡</span></div>';
    });
    el.dodgeVs.innerHTML = html;
    renderDodgeGrid(true);
    renderDodgeVsSums();
  }

  /* 패널마다 손패 요약 (v29: 소각 수·남은 카드 칩과 ♻️ 덱 되살리기는 없앴습니다) */
  function renderDodgeVsSums() {
    var list = dodgeVsPanels();
    list.forEach(function (p) {
      var sum = p.panel.querySelector('.dvs-sum');
      if (!sum) return;
      var hand = p.sheet.hand || [];
      var used = hand.filter(function (h) { return h.used; }).length;
      sum.innerHTML = hand.length ? '<b>' + (hand.length - used) + '</b>/' + hand.length + '장' : '0장';
    });
  }

  /* 팀별 뽑을 장수 바꾸기 */
  function setDodgeSheetCount(sheetId, n) {
    var sh = C.dodgeStoreSheet(App.dodgeStore, sheetId);
    if (!sh) return false;
    var v = C.normalizeDodgeSheet({ drawCount: n }, 0).drawCount;
    if (sh.drawCount === v) return false;
    sh.drawCount = v;
    saveDodge();
    renderDodgeCounts();
    renderDodgeVsPanels(true);
    renderDodgeSum();
    requestAnimationFrame(dodgeLayout);
    Sfx.tap();
    publishSoon();
    return true;
  }

  /* 카드 한 장 터치 — 1팀 보기·VS 보기 어느 그리드든 같은 규칙
     1번째: 3D로 앞면 · 2번째: [🔥 사용]/[↩️ 취소]/🔄 · 버튼 먼저 처리 */
  function dodgeCardClick(grid, ev) {
    var t = ev.target;
    var closest = function (sel) { return t && t.closest ? t.closest(sel) : null; };
    var team = grid && grid.dataset ? (grid.dataset.team || '') : '';
    var ctx = dodgeCtx(team);
    if (!ctx.grid || ctx.grid !== grid) ctx = { sheet: ctx.sheet, grid: grid };
    /* [♻️ 사용 취소] — 소각된 카드 위 버튼이 가장 먼저
       (카드가 <button> 안이라 클릭이 카드로 모이므로, 실제로 눌린 좌표로 버튼을 찾습니다) */
    var hitEl = null;
    try { hitEl = (ev.clientX || ev.clientY) ? document.elementFromPoint(ev.clientX, ev.clientY) : null; } catch (e) { hitEl = null; }
    var vb = (hitEl && hitEl.closest) ? hitEl.closest('.dc-rev') : null;
    if (!vb) vb = closest('.dc-rev');
    if (vb) {
      ev.preventDefault();
      ev.stopPropagation();
      Sfx.unlock();
      reviveDodgeCard(num(vb.dataset.rev, 0), null, ctx);
      return;
    }
    /* [🔥 사용] / [↩️ 취소] — 공개된 카드 위 버튼이 먼저 */
    var ub = closest('.dc-use');
    if (ub) {
      ev.preventDefault();
      ev.stopPropagation();
      Sfx.unlock();
      useDodgeCardGrid(num(ub.dataset.use, 0), ctx);
      return;
    }
    var cb = closest('.dc-cancel');
    if (cb) {
      ev.preventDefault();
      ev.stopPropagation();
      Sfx.unlock();
      hideDodgeActions(num(cb.dataset.cancel, 0), null, ctx);
      return;
    }
    /* 🔄 카드 한 장만 다시 뽑기 — 카드가 열리지 않게 먼저 처리합니다 (뒷면 · v26 앞면 오른쪽 위) */
    var rb = closest('.dc-re, .dc-re2');
    if (rb) {
      ev.preventDefault();
      ev.stopPropagation();
      Sfx.unlock();
      rerollDodgeCard(num(rb.dataset.re, 0), ctx);
      return;
    }
    /* ⛶ 크게 보기 */
    var zb = closest('.dc-zoom');
    if (zb) {
      ev.preventDefault();
      ev.stopPropagation();
      Sfx.unlock();
      openDodgeBig(num(zb.dataset.zoom, 0), ctx);
      return;
    }
    var cell = closest('.dodge-card');
    if (!cell) return;
    Sfx.unlock();
    var i = num(cell.dataset.i, 0);
    var entry = (ctx.sheet.hand || [])[i];
    if (!entry) return;
    if (entry.used) {
      /* v29: 이미 쓴 카드를 누르면 [♻️ 사용 취소]가 떠서 그 카드만 되살릴 수 있습니다 */
      if (Dodge.open) closeDodgeCard(true);
      entry.rev = entry.rev ? 0 : 1;
      saveDodge();
      paintDodgeActions(cell, entry, i);
      if (entry.rev) Sfx.tap();
      return;
    }
    /* 1번째 터치: 뒷면 → 3D로 돌려 가림 없는 앞면(그림·효과)만 */
    if (!entry.revealed) { revealDodgeCard(i, null, ctx); return; }
    /* 2번째 터치: 앞면 → [🔥 사용]/[↩️ 취소] · 한 번 더 누르면 다시 깨끗한 앞면 */
    if (dodgeEntryState(entry) === 'ready') {
      if (!entry.acts) showDodgeActions(i, null, ctx);
      else hideDodgeActions(i, null, ctx);
      return;
    }
    /* 발동 중인 카드 → 크게 보기 */
    openDodgeBig(i, ctx);
  }

  function dodgeCardKey(grid, ev) {
    if (ev.key !== 'Enter' && ev.key !== ' ' && ev.key !== 'Spacebar') return;
    var t = ev.target;
    var closest = function (sel) { return t && t.closest ? t.closest(sel) : null; };
    var ub = closest('.dc-use');
    var cb = closest('.dc-cancel');
    var rb = closest('.dc-re, .dc-re2');
    var zb = closest('.dc-zoom');
    var vb = closest('.dc-rev');
    if (!ub && !cb && !rb && !zb && !vb) return;
    ev.preventDefault();
    ev.stopPropagation();
    Sfx.unlock();
    var team = grid && grid.dataset ? (grid.dataset.team || '') : '';
    var ctx = dodgeCtx(team);
    if (!ctx.grid || ctx.grid !== grid) ctx = { sheet: ctx.sheet, grid: grid };
    if (ub) useDodgeCardGrid(num(ub.dataset.use, 0), ctx);
    else if (cb) hideDodgeActions(num(cb.dataset.cancel, 0), null, ctx);
    else if (zb) openDodgeBig(num(zb.dataset.zoom, 0), ctx);
    else if (vb) reviveDodgeCard(num(vb.dataset.rev, 0), null, ctx);
    else rerollDodgeCard(num(rb.dataset.re, 0), ctx);
  }

  /* ---------- 시트(팀) 칩: 전환 · ＋ 추가 · ✏️ 이름 · 🗑️ 삭제 ---------- */
  function renderDodgeSheets() {
    if (!el.dodgeSheets) return;
    var list = App.dodgeStore.sheets || [];
    var html = [];
    list.forEach(function (s) {
      var on = s.id === App.dodgeStore.activeId;
      html.push('<button type="button" class="dodge-sheet' + (on ? ' on' : '') + '" data-sheet="' + esc(s.id) + '"' +
        ' role="tab" aria-selected="' + (on ? 'true' : 'false') + '" title="' + esc(s.title) + '">' + esc(s.title) + '</button>');
    });
    if (list.length < C.DODGE.SHEET_MAX) {
      html.push('<button type="button" class="dodge-sheet add" id="dodgeSheetAdd" title="팀 시트 추가">＋ 추가</button>');
    }
    html.push('<button type="button" class="dodge-sheet act" id="dodgeSheetEdit" title="이 시트 이름 바꾸기" aria-label="이 시트 이름 바꾸기">✏️</button>');
    html.push('<button type="button" class="dodge-sheet act' + (Dodge.delArm ? ' arm' : '') + '" id="dodgeSheetDel"' +
      ' title="이 시트 지우기" aria-label="이 시트 지우기"' + (list.length < 2 ? ' disabled' : '') + '>' +
      (Dodge.delArm ? '지울까요?' : '🗑️') + '</button>');
    el.dodgeSheets.innerHTML = html.join('');
    if (el.dodgeSheetName) el.dodgeSheetName.textContent = App.dodge.title;
    applyDodgeVsUI();
  }

  function renderDodgeCounts() {
    if (!el.dodgeCounts) return;
    var n = App.dodge.drawCount;
    $$('#dodgeCounts .dodge-cnt').forEach(function (b) {
      var on = Number(b.dataset.n) === n;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function renderDodgeSum() {
    if (!el.dodgeSum) return;
    var hand = App.dodge.hand || [];
    var used = hand.filter(function (h) { return h.used; }).length;
    var parts = [];
    /* v29: 소각돼도 덱에서 빠지지 않으니 '남은 카드·🔥 소각' 대신 늘 '전체 28장'만 고정으로 */
    parts.push('<span class="dsum-chip">🃏 전체 <b>' + C.DODGE.CARDS.length + '</b>장</span>');
    if (hand.length) parts.push('<span class="dsum-chip">손패 <b>' + (hand.length - used) + '</b>/' + hand.length + '장</span>');
    var now = syncServerNow();
    var act = hand.filter(function (h) { return dodgeEntryState(h, now) === 'active'; }).length;
    if (act) parts.push('<span class="dsum-chip live">⏱ 발동 <b>' + act + '</b></span>');
    el.dodgeSum.innerHTML = parts.join('');
  }

  /* ---------- 카드 ---------- */
  /* 시간 → 'M:SS' (60초 미만은 'NN초'로 더 읽기 쉽게) */
  function dodgeFmt(sec) {
    var n = Math.max(0, Math.round(Number(sec) || 0));
    if (n < 60) return n + '초';
    var m = Math.floor(n / 60), r = n % 60;
    return m + ':' + (r < 10 ? '0' : '') + r;
  }

  /* 손패 한 칸 상태: 'ready'(뒷면) · 'active'(발동 중) · 'used'(소각) */
  function dodgeEntryState(entry, now) {
    if (!entry) return 'ready';
    if (entry.used) return 'used';
    var left = C.dodgeLeft(entry, now === undefined ? syncServerNow() : now);
    return (left && left.active) ? 'active' : 'ready';
  }

  /* 시간제 카드의 시간 표기 — 60 → 1분 · 120 → 2분 · 30 → 30초 */
  function dodgeTimeLabel(sec) {
    var n = Math.round(Number(sec) || 0);
    if (n <= 0) return '';
    if (n % 60 === 0) return (n / 60) + '분';
    return n + '초';
  }

  /* 공개된 카드 액자 위에 겹치는 [🔥 사용] / [↩️ 취소] 버튼 */
  function dodgeActsHTML(i) {
    return '<span class="dc-acts">' +
      '<span class="dc-use" role="button" tabindex="0" data-use="' + i + '"' +
        ' aria-label="' + (i + 1) + '번 카드 사용">🔥 사용</span>' +
      '<span class="dc-cancel" role="button" tabindex="0" data-cancel="' + i + '"' +
        ' aria-label="' + (i + 1) + '번 카드 취소">↩️ 취소</span>' +
    '</span>';
  }

  /* v26: 2번째 터치(사용/취소) 때 앞면 오른쪽 위에 함께 뜨는 🔄 — 그 카드만 다시 뽑기 */
  function dodgeFrontRerollHTML(i) {
    return '<span class="dc-re2" data-re="' + i + '" role="button" tabindex="0"' +
      ' aria-label="' + (i + 1) + '번 카드만 다시 뽑기" title="이 카드만 다시 뽑기">🔄</span>';
  }

  /* v29: 소각된 카드를 누르면 뜨는 [♻️ 사용 취소] — 그 카드 한 장만 되살리기 */
  function dodgeReviveHTML(i) {
    return '<span class="dc-rev" data-rev="' + i + '" role="button" tabindex="0"' +
      ' aria-label="' + (i + 1) + '번 카드 사용 취소(되살리기)" title="이 카드 사용 취소 — 다시 쓸 수 있게 되살립니다">♻️ 사용 취소</span>';
  }

  /* 카드 한 장: 뒷면(서킷픽과 같은 아이보리·실버) + 앞면(포켓몬 카드 스타일) */
  function dodgeCardHTML(entry, i) {
    var c = C.dodgeCard(entry.id) || { id: '', name: '', star: 1, skill: '' };
    var now = syncServerNow();
    var st = dodgeEntryState(entry, now);
    var left = C.dodgeLeft(entry, now);
    var open = !!(entry.revealed || entry.used || st === 'active');
    var cls = (open ? ' open' : '') + (st === 'used' ? ' burned' : (st === 'active' ? ' active' : '')) +
      (st === 'used' && entry.rev ? ' rev-open' : '') +
      (left && left.paused ? ' paused' : '');
    var tlabel = dodgeTimeLabel(C.dodgeDuration(c.id));
    /* v25: [🔥 사용]/[↩️ 취소]는 앞면을 한 번 더 눌렀을 때(acts)만 — 첫 터치엔 그림만 */
    var showActs = open && st === 'ready' && !!entry.acts;
    var label = (i + 1) + '번 카드' +
      (st === 'used' ? ' · ' + esc(c.name) + ' · 소각됨' + (entry.rev ? ' · 사용 취소 버튼' : ' · 눌러서 되살리기')
        : (st === 'active' ? ' · ' + esc(c.name) + ' · ' + left.left + '초 남음'
          : (showActs ? ' · ' + esc(c.name) + ' · 사용하거나 취소하세요'
            : (open ? ' · ' + esc(c.name) + ' · 한 번 더 누르면 사용·취소' : ' · 눌러서 앞면 보기'))));
    return '<button type="button" class="dodge-card' + cls + '" data-i="' + i + '" data-star="' + c.star + '"' +
      ' style="--d:' + (i * 80) + 'ms"' +
      ' aria-label="' + label + '">' +
      '<span class="dci">' +
        '<span class="dcf back">' +
          '<span class="db-frame"></span>' +
          '<span class="db-sheen"></span>' +
          '<span class="db-corner tl"></span><span class="db-corner tr"></span>' +
          '<span class="db-corner bl"></span><span class="db-corner br"></span>' +
          '<span class="db-emblem" aria-hidden="true">⚡</span>' +
          '<span class="db-brand">CIRCUIT<br><span>PICK</span></span>' +
          '<span class="db-no">' + (i + 1 < 10 ? '0' : '') + (i + 1) + '</span>' +
        '</span>' +
        '<span class="dcf front">' +
          '<span class="dcpoke" data-star="' + c.star + '">' +
            '<span class="dp-top">' +
              '<b class="dc-name">' + esc(c.name) + '</b>' +
              '<span class="dp-side">' +
                '<span class="dc-stars" aria-label="' + c.star + '성">' + (C.DODGE.STAR_LABEL[c.star] || '⭐️') + '</span>' +
                (tlabel ? '<span class="dp-time">⏱ ' + tlabel + '</span>' : '') +
              '</span>' +
            '</span>' +
            '<span class="dp-frame' + (showActs ? ' has-acts' : '') + '">' +
              '<img class="dc-art" src="' + C.dodgeArt(c.id) + '" alt="" width="512" height="512"' +
                ' loading="eager" decoding="async" draggable="false">' +
              (showActs ? dodgeActsHTML(i) : '') +
              (showActs ? dodgeFrontRerollHTML(i) : '') +
            '</span>' +
            '<span class="dp-eff">' +
              '<span class="dp-eff-row">' +
                '<i class="dp-eff-lab">⚡ 효과</i>' +
                (open && st !== 'used' ?
                  '<span class="dc-zoom" data-zoom="' + i + '" role="button" tabindex="0"' +
                    ' aria-label="' + (i + 1) + '번 카드 크게 보기" title="크게 보기">⛶</span>' : '') +
              '</span>' +
              '<span class="dc-skill">' + esc(c.skill || '') + '</span>' +
            '</span>' +
            (st === 'active' ?
              '<span class="dc-timerbox">' +
                '<b class="dc-timer" data-left="' + (left ? left.left : 0) + '">' + dodgeFmt(left ? left.left : 0) + '</b>' +
                '<span class="dc-bar"><i style="width:' + Math.round((left ? left.pct : 0) * 100) + '%"></i></span>' +
                '<span class="dc-live">' + (left && left.paused ? '⏸ 정지됨' : '⏱ 발동 중') + '</span>' +
              '</span>' : '') +
          '</span>' +
          '<span class="dc-burned">🔥 소각됨</span>' +
        '</span>' +
        (st === 'ready' && !open ?
          '<span class="dc-re" data-re="' + i + '" role="button" tabindex="0"' +
            ' aria-label="' + (i + 1) + '번 카드만 다시 뽑기" title="이 카드만 다시 뽑기">🔄</span>' : '') +
      '</span>' +
      /* v29: 소각된 카드의 [♻️ 사용 취소] — 3D 카드 밖(버튼 위)에 두어 탭이 확실히 들어가게 */
      (st === 'used' && entry.rev ? dodgeReviveHTML(i) : '') +
    '</button>';
  }

  /* 카드를 크게 보기 (폰·PC 동시에 큰 카드) */
  function openDodgeBig(i, ctx) {
    ctx = ctx || dodgeCtx();
    if (Dodge.open && Dodge.i === i && Dodge.ctx && Dodge.ctx.sheet.id === ctx.sheet.id) return false;
    var entry = (ctx.sheet.hand || [])[i];
    if (!entry || entry.used) return false;
    Dodge.ctx = ctx;
    showDodgeCard(i);
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'flip', i: i, at: at, sheet: ctx.sheet.id };
    Dodge.lastEvAt = at;
    publishNow();
    return true;
  }

  /* 카드 한 장만 다시 그리지 않고 [사용]/[취소]만 붙였다 뗍니다 (3D 회전이 보이게) */
  function paintDodgeActions(cell, entry, i) {
    if (!cell) return;
    var frame = cell.querySelector('.dp-frame');
    if (!frame) return;
    var entry2 = entry || {};
    var show = !!entry2.revealed && !entry2.used && !!entry2.acts && dodgeEntryState(entry2) === 'ready';
    var acts = frame.querySelector('.dc-acts');
    if (show && !acts) {
      var tmp = document.createElement('span');
      tmp.innerHTML = dodgeActsHTML(i);
      acts = tmp.firstChild;
      frame.appendChild(acts);
    } else if (!show && acts) {
      acts.parentNode.removeChild(acts);
    }
    /* v26: 앞면 오른쪽 위 🔄 도 [사용]/[취소]와 함께 뜨고 함께 닫힙니다 */
    var fre = frame.querySelector('.dc-re2');
    if (show && !fre) {
      var tmp2 = document.createElement('span');
      tmp2.innerHTML = dodgeFrontRerollHTML(i);
      fre = tmp2.firstChild;
      frame.appendChild(fre);
    } else if (!show && fre && fre.parentNode) {
      fre.parentNode.removeChild(fre);
    }
    frame.classList.toggle('has-acts', show);
    cell.classList.toggle('open', !!(entry2.revealed || entry2.used || dodgeEntryState(entry2) === 'active'));
    /* ⛶ 크게 보기 — 효과 박스 라벨 줄에 */
    var zoom = null;
    var row = cell.querySelector('.dp-eff-row');
    if (row) {
      for (var k = 0; k < row.children.length; k++) {
        if (row.children[k].classList && row.children[k].classList.contains('dc-zoom')) zoom = row.children[k];
      }
    }
    var wantZoom = !!entry2.revealed && !entry2.used;
    if (wantZoom && !zoom && row) {
      var z = document.createElement('span');
      z.className = 'dc-zoom';
      z.setAttribute('role', 'button');
      z.setAttribute('tabindex', '0');
      z.dataset.zoom = String(i);
      z.setAttribute('aria-label', (i + 1) + '번 카드 크게 보기');
      z.title = '크게 보기';
      z.textContent = '⛶';
      row.appendChild(z);
    } else if (!wantZoom && zoom && zoom.parentNode) {
      zoom.parentNode.removeChild(zoom);
    }
    /* v29: 소각된 카드의 [♻️ 사용 취소] 도 같이 뜨고 사라집니다 (`🔥 소각됨` 도장 자리)
       3D 로 돌아간 앞면 안에 두면 탭이 카드 본체로 빠지므로, 카드 버튼 바로 아래에 둡니다 */
    var revEl = cell.querySelector('.dc-rev');
    var wantRev = !!entry2.used && !!entry2.rev;
    if (wantRev && !revEl) {
      var tmp4 = document.createElement('span');
      tmp4.innerHTML = dodgeReviveHTML(i);
      revEl = tmp4.firstChild;
      cell.appendChild(revEl);
    } else if (!wantRev && revEl && revEl.parentNode) {
      revEl.parentNode.removeChild(revEl);
    }
    cell.classList.toggle('rev-open', wantRev);
    /* 🔄 다시 뽑기는 뒷면 카드에만 */
    var re = cell.querySelector('.dc-re');
    var wantRe = !entry2.revealed && !entry2.used && dodgeEntryState(entry2) === 'ready';
    if (wantRe && !re) {
      var r = document.createElement('span');
      r.className = 'dc-re';
      r.setAttribute('role', 'button');
      r.setAttribute('tabindex', '0');
      r.dataset.re = String(i);
      r.setAttribute('aria-label', (i + 1) + '번 카드만 다시 뽑기');
      r.title = '이 카드만 다시 뽑기';
      r.textContent = '🔄';
      var dci = cell.querySelector('.dci');
      (dci || cell).appendChild(r);
    } else if (!wantRe && re && re.parentNode) {
      re.parentNode.removeChild(re);
    }
  }

  function dodgeLayout() {
    if (!el.dodgeBoard || el.viewDodge.hidden) return;
    if (dodgeVsOn()) { dodgeVsLayout(); return; }
    if (!el.dodgeGrid) return;
    var n = Math.max(1, (App.dodge.hand || []).length);
    var W = Math.max(120, el.dodgeBoard.clientWidth - 6);
    var H = Math.max(120, el.dodgeBoard.clientHeight - 6);
    var gap = W < 430 ? 6 : 10;
    /* 폰: 1~4장은 2열(카드를 크게) · 5~6장은 3열 / PC·TV: 한 줄에 다 */
    var cols = window.innerWidth < 700 ? (n <= 1 ? 1 : (n <= 4 ? 2 : 3)) : Math.min(n, 6);
    cols = Math.max(1, Math.min(n, cols));
    var rows = Math.ceil(n / cols);
    var cw = (W - gap * (cols - 1)) / cols;
    var ch = (H - gap * (rows - 1)) / rows;
    if (ch * 0.72 < cw) cw = ch * 0.72;
    cw = Math.max(74, Math.floor(cw));
    ch = Math.max(96, Math.floor(Math.min(cw / 0.72, ch)));
    Dodge.cols = cols;
    el.dodgeGrid.style.setProperty('--cols', cols);
    el.dodgeGrid.style.setProperty('--gap', gap + 'px');
    el.dodgeGrid.style.setProperty('--cw', cw + 'px');
    el.dodgeGrid.style.setProperty('--ch', ch + 'px');
  }

  /* VS 보기: 두 팀 카드 무대를 각각의 칸 크기에 맞춥니다 */
  function dodgeVsLayout() {
    var list = dodgeVsPanels();
    if (!list.length) return;
    list.forEach(function (p) {
      var stage = p.stage, grid = p.grid, sh = p.sheet;
      if (!stage || !grid || !sh) return;
      var n = Math.max(1, (sh.hand || []).length);
      var W = Math.max(60, stage.clientWidth - 4);
      var H = Math.max(70, stage.clientHeight - 4);
      var gap = W < 430 ? 5 : 8;
      /* 폰·PC 모두 2열(1~4장) / 5~6장은 3열 */
      var cols = n <= 1 ? 1 : (n <= 4 ? 2 : 3);
      cols = Math.max(1, Math.min(n, cols));
      var rows = Math.ceil(n / cols);
      var cw = (W - gap * (cols - 1)) / cols;
      var ch = (H - gap * (rows - 1)) / rows;
      if (ch * 0.72 < cw) cw = ch * 0.72;
      cw = Math.max(56, Math.floor(cw));
      ch = Math.max(74, Math.floor(Math.min(cw / 0.72, ch)));
      grid.style.setProperty('--cols', cols);
      grid.style.setProperty('--gap', gap + 'px');
      grid.style.setProperty('--cw', cw + 'px');
      grid.style.setProperty('--ch', ch + 'px');
    });
  }

  function markDodgeCardOpen(i, on, grid) {
    grid = grid || el.dodgeGrid;
    if (!grid || i < 0) return;
    var cell = grid.children[i];
    if (cell) cell.classList.toggle('open', !!on);
  }

  /* 1번째 터치 — 뒷면 카드를 눌러 그 자리에서 3D로 돌려 앞면을 펼칩니다
     (v25: 이때는 [🔥 사용]/[↩️ 취소]를 띄우지 않아 일러스트를 가리지 않습니다)
     (v28: ctx 로 어느 팀·어느 그리드의 카드인지 받습니다) */
  function revealDodgeCard(i, opts, ctx) {
    opts = opts || {};
    ctx = ctx || dodgeCtx();
    var entry = (ctx.sheet.hand || [])[i];
    if (!entry || entry.used || dodgeEntryState(entry) === 'active') return false;
    var changed = false;
    if (!entry.revealed) {
      entry.revealed = 1;
      changed = true;
    }
    if (entry.acts) {
      entry.acts = 0;
      changed = true;
    }
    if (changed) saveDodge();
    var cell = ctx.grid && ctx.grid.children[i];
    paintDodgeActions(cell, entry, i);
    if (!opts.silent) {
      Sfx.unlock();
      Sfx.dodgeFlip();
    }
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'reveal', i: i, at: at, sheet: ctx.sheet.id };
    Dodge.lastEvAt = at;
    if (!opts.quiet) publishNow();
    return true;
  }

  /* 2번째 터치 — 이미 앞면이 보이는 카드를 한 번 더 누르면 그때 [🔥 사용](위) / [↩️ 취소](아래) */
  function showDodgeActions(i, opts, ctx) {
    opts = opts || {};
    ctx = ctx || dodgeCtx();
    var entry = (ctx.sheet.hand || [])[i];
    if (!entry || entry.used || dodgeEntryState(entry) !== 'ready') return false;
    if (entry.revealed && entry.acts) return false;
    entry.revealed = 1;
    entry.acts = 1;
    saveDodge();
    var cell = ctx.grid && ctx.grid.children[i];
    paintDodgeActions(cell, entry, i);
    if (!opts.silent) {
      Sfx.unlock();
      Sfx.tap();
    }
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'actions', i: i, at: at, sheet: ctx.sheet.id };
    Dodge.lastEvAt = at;
    if (!opts.quiet) publishNow();
    return true;
  }

  /* [↩️ 취소] — 카드를 소각하지 않고 버튼만 닫아 가림 없는 깨끗한 앞면으로 (v25) */
  function hideDodgeActions(i, opts, ctx) {
    opts = opts || {};
    ctx = ctx || dodgeCtx();
    var entry = (ctx.sheet.hand || [])[i];
    if (!entry || entry.used) return false;
    if (dodgeEntryState(entry) === 'active') return false;
    if (!entry.acts) return false;
    entry.acts = 0;
    saveDodge();
    var cell = ctx.grid && ctx.grid.children[i];
    paintDodgeActions(cell, entry, i);
    if (!opts.silent) {
      Sfx.unlock();
      Sfx.tap();
    }
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'cancel', i: i, at: at, sheet: ctx.sheet.id };
    Dodge.lastEvAt = at;
    if (!opts.quiet) publishNow();
    return true;
  }

  /* 카드를 다시 뒷면으로 돌립니다 (v24 이하의 [↩️ 취소] 동작 · 옛 연동 'hide'용) */
  function hideDodgeCard(i, opts, ctx) {
    opts = opts || {};
    ctx = ctx || dodgeCtx();
    var entry = (ctx.sheet.hand || [])[i];
    if (!entry) return false;
    if (dodgeEntryState(entry) === 'active') return false;
    if (entry.revealed) {
      entry.revealed = 0;
      saveDodge();
    }
    if (entry.acts) {
      entry.acts = 0;
      saveDodge();
    }
    var cell = ctx.grid && ctx.grid.children[i];
    paintDodgeActions(cell, entry, i);
    if (!opts.silent) {
      Sfx.unlock();
      Sfx.tap();
    }
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'hide', i: i, at: at, sheet: ctx.sheet.id };
    Dodge.lastEvAt = at;
    if (!opts.quiet) publishNow();
    return true;
  }

  /* 🃏 카드 뽑기 — 가운데에서 한 장씩 날아와 제자리에 깔리는 딜링 연출 (폰·PC 공통)
     v28: sheetId 를 주면 그 팀 그리드에서만 딜링합니다 */
  function dealDodgeCards(sheetId) {
    if (!el.viewDodge || el.viewDodge.hidden) return;
    var grid = dodgeGridFor(sheetId);
    if (!grid) return;
    if (!dodgeVsOn()) dodgeLayout(); else dodgeVsLayout();
    if (!grid.children.length) return;
    var nodes = Array.prototype.slice.call(grid.children);
    var board = grid.parentNode ? grid.parentNode.getBoundingClientRect() : null;
    if (!board || !board.width || !board.height) return;
    var cx = board.left + board.width / 2;
    var cy = board.top + board.height / 2;
    var step = App.reduced ? 18 : 90;
    var fly = App.reduced ? 20 : 470;
    var rects = nodes.map(function (n) { return n.getBoundingClientRect(); });
    nodes.forEach(function (node, i) {
      var r = rects[i];
      if (!r.width || !r.height) return;
      var dx = cx - (r.left + r.width / 2);
      var dy = cy - (r.top + r.height / 2);
      var rot = ((i % 3) - 1) * 6;
      node.style.transition = 'none';
      node.style.transform = 'translate(' + dx.toFixed(1) + 'px,' + dy.toFixed(1) + 'px) scale(.62) rotate(' + rot + 'deg)';
      node.style.opacity = '0';
    });
    requestAnimationFrame(function () {
      nodes.forEach(function (node, i) {
        setTimeout(function () {
          if (!node.isConnected) return;
          Sfx.dealCard(i);
          node.style.transition = 'transform ' + fly + 'ms cubic-bezier(.2,.85,.3,1), opacity 240ms ease-out';
          node.style.transform = 'translate(0,0) scale(1) rotate(0deg)';
          node.style.opacity = '1';
          if (i === nodes.length - 1) {
            setTimeout(function () {
              nodes.forEach(function (n) { n.style.transform = ''; n.style.transition = ''; n.style.opacity = ''; });
            }, fly + 60);
          }
        }, i * step);
      });
    });
  }

  function dodgeHandSigOf(sheet) {
    var now = syncServerNow();
    return (sheet.hand || []).map(function (h) {
      return h.id + (h.used ? '*' : '') + (dodgeEntryState(h, now) === 'active' ? '~' : '') +
        (h.paused ? '||' : '');
    }).join(',');
  }

  /* 지금 화면에 그려야 하는 카드 무대 — 1팀 보기면 한 개, VS 보기면 두 개 */
  function dodgeRenderTargets() {
    var out = [];
    if (dodgeVsOn()) {
      dodgeVsPanels().forEach(function (p) {
        if (p.grid) out.push({ sheet: p.sheet, grid: p.grid, empty: p.empty });
      });
      return out;
    }
    if (el.dodgeGrid) out.push({ sheet: App.dodge, grid: el.dodgeGrid, empty: el.dodgeEmpty });
    return out;
  }

  function renderDodgeGrid(force) {
    if (!el.dodgeGrid) return;
    var targets = dodgeRenderTargets();
    if (!targets.length) { renderDodgeSum(); return; }
    var sig = targets.map(function (t) {
      var d = t.sheet;
      return d.id + '|' + d.drawCount + '|' + dodgeHandSigOf(d);
    }).join('#');
    if (!force && sig === Dodge.gridSig) {
      renderDodgeSum();
      if (dodgeVsOn()) renderDodgeVsSums();
      return;
    }
    Dodge.gridSig = sig;
    targets.forEach(function (t) {
      var hand = t.sheet.hand || [];
      t.grid.innerHTML = hand.map(dodgeCardHTML).join('');
      t.grid.dataset.n = String(hand.length);
      t.grid.dataset.team = t.sheet.id;
      if (t.empty) t.empty.classList.toggle('show', hand.length === 0);
    });
    renderDodgeSum();
    if (dodgeVsOn()) renderDodgeVsSums();
    dodgeLayout();
    if (Dodge.open && Dodge.i >= 0) {
      var g = dodgeCurGrid();
      if (g) markDodgeCardOpen(Dodge.i, true, g);
    }
  }

  /* ---------- 시트 전환 · 추가 · 이름 · 삭제 ---------- */
  function switchDodgeSheet(id, opts) {
    opts = opts || {};
    var sh = C.dodgeStoreSheet(App.dodgeStore, id);
    if (!sh) return false;
    if (sh.id === App.dodgeStore.activeId && !opts.force) return false;
    if (Dodge.open) closeDodgeCard(true);
    Dodge.ctx = null;
    App.dodgeStore.activeId = sh.id;
    bindActiveDodge();
    Dodge.gridSig = '';
    saveDodge();
    renderDodgeSheets();
    renderDodgeCounts();
    renderDodgeGrid(true);
    if (!opts.quiet) {
      Sfx.tap();
      toast('⚡ ' + sh.title, 1400);
    }
    if (!opts.remote) publishNow();
    return true;
  }

  function addDodgeSheet(opts) {
    opts = opts || {};
    var sh = C.dodgeStoreAdd(App.dodgeStore, { title: opts.title });
    if (!sh) {
      toast('팀 시트는 최대 ' + C.DODGE.SHEET_MAX + '장까지 만들 수 있어요');
      return null;
    }
    bindActiveDodge();
    Dodge.gridSig = '';
    saveDodge();
    renderDodgeSheets();
    renderDodgeCounts();
    renderDodgeGrid(true);
    Sfx.unlock();
    Sfx.tap();
    toast('⚡ 새 팀 시트 — 이름을 적어 주세요', 1800);
    openDodgeRename();
    publishNow();
    return sh;
  }

  /* ✏️ 이름 바꾸기 — 칩 줄 아래에 한 줄짜리 입력칸 */
  function openDodgeRename() {
    if (!el.dodgeRename || !el.dodgeRenameInput) return;
    Dodge.renameOpen = true;
    el.dodgeRename.hidden = false;
    el.dodgeRenameInput.value = App.dodge.title;
    ovPush('dodgerename');
    Sfx.tap();
    setTimeout(function () {
      try { el.dodgeRenameInput.focus(); el.dodgeRenameInput.select(); } catch (e) {}
    }, 40);
  }

  function closeDodgeRename(fromHistory) {
    if (!el.dodgeRename) return;
    Dodge.renameOpen = false;
    el.dodgeRename.hidden = true;
    if (!fromHistory) ovPopHistory('dodgerename');
  }

  function commitDodgeRename() {
    if (!el.dodgeRenameInput) return false;
    var ok = renameDodgeSheet(el.dodgeRenameInput.value);
    closeDodgeRename();
    return ok;
  }

  function renameDodgeSheet(v) {
    var before = App.dodge.title;
    var sh = C.dodgeStoreRename(App.dodgeStore, App.dodge.id, v);
    if (!sh) return false;
    saveDodge();
    renderDodgeSheets();
    if (sh.title !== before) {
      publishNow();
      Sfx.tap();
      return true;
    }
    return false;
  }

  function disarmDodgeDel() {
    clearTimeout(Dodge.delTimer);
    Dodge.delTimer = 0;
    if (!Dodge.delArm) return;
    Dodge.delArm = false;
    renderDodgeSheets();
  }

  function removeDodgeSheet() {
    var list = App.dodgeStore.sheets || [];
    if (list.length < 2) {
      toast('시트는 최소 1장은 남겨야 해요');
      return false;
    }
    if (!Dodge.delArm) {
      Dodge.delArm = true;
      renderDodgeSheets();
      Dodge.delTimer = setTimeout(function () { Dodge.delArm = false; renderDodgeSheets(); }, 4000);
      return false;
    }
    Dodge.delArm = false;
    clearTimeout(Dodge.delTimer);
    var title = App.dodge.title;
    if (Dodge.open) closeDodgeCard(true);
    if (!C.dodgeStoreRemove(App.dodgeStore, App.dodge.id)) { renderDodgeSheets(); return false; }
    bindActiveDodge();
    Dodge.gridSig = '';
    saveDodge();
    renderDodgeSheets();
    renderDodgeCounts();
    renderDodgeGrid(true);
    Sfx.tap();
    toast('🗑️ "' + title + '" 시트를 지웠어요', 1700);
    publishNow();
    return true;
  }

  /* ---------- 뽑기 · 열기 · 사용(소각) · 취소 ---------- */
  function setDodgeCount(n) {
    var v = C.normalizeDodgeSheet({ drawCount: n }, 0).drawCount;
    if (App.dodge.drawCount === v) return;
    App.dodge.drawCount = v;
    saveDodge();
    renderDodgeCounts();
    Sfx.tap();
    publishSoon();
  }

  function dodgeDraw(sheetId, opts) {
    opts = opts || {};
    var d = sheetId ? C.dodgeStoreSheet(App.dodgeStore, sheetId) : App.dodge;
    if (!d) d = App.dodge;
    /* v29: 이전에 쓴 카드와 상관없이 매번 28장 전체에서 성급 가중치(50·35·15)대로 새로 뽑습니다 */
    var hand = C.drawDodgeHand(d.drawCount);
    if (!hand.length) return false;
    d.hand = hand;
    Dodge.gridSig = '';
    Dodge.ev = { kind: 'deal', i: 0, at: Math.round(syncServerNow()), sheet: d.id };
    Dodge.lastEvAt = Dodge.ev.at;
    saveDodge();
    if (Dodge.open && dodgeCurSheet().id === d.id) closeDodgeCard(true);
    renderDodgeSheets();
    renderDodgeGrid(true);
    Sfx.unlock();
    Sfx.riffle();
    Sfx.dodgeDeal();
    dealDodgeCards(d.id);
    if (!opts.quiet) publishNow();
    return true;
  }

  /* 🃏 양팀 동시 뽑기 — VS 보기에서 두 팀 손패를 한 번에 새로 */
  function dodgeDrawBoth() {
    var ids = dodgeVsIds() || [];
    if (!ids.length) return false;
    var done = 0;
    ids.forEach(function (id) {
      var sh = C.dodgeStoreSheet(App.dodgeStore, id);
      if (!sh) return;
      var hand = C.drawDodgeHand(sh.drawCount);
      if (!hand.length) return;
      sh.hand = hand;
      done++;
    });
    if (!done) return false;
    Dodge.gridSig = '';
    Dodge.ev = { kind: 'deal', i: 0, at: Math.round(syncServerNow()), sheet: ids[0] };
    Dodge.lastEvAt = Dodge.ev.at;
    saveDodge();
    if (Dodge.open) closeDodgeCard(true);
    renderDodgeSheets();
    renderDodgeGrid(true);
    Sfx.unlock();
    Sfx.riffle();
    Sfx.dodgeDeal();
    ids.forEach(function (id) { dealDodgeCards(id); });
    toast('🃏 두 팀 카드를 새로 뽑았어요', 1700);
    publishNow();
    return true;
  }

  function clearDodgeBurn() {
    clearTimeout(Dodge.closeTimer);
    if (el.dodgeBurn) el.dodgeBurn.innerHTML = '';
  }

  function showDodgeCard(i, remote, sheetId) {
    if (!el.dodgeOv) return;
    if (sheetId) Dodge.ctx = dodgeCtx(sheetId);
    var sheet = dodgeCurSheet();
    if (!Dodge.ctx || Dodge.ctx.sheet.id !== sheet.id) Dodge.ctx = dodgeCtx(sheet.id);
    var entry = (sheet.hand || [])[i];
    if (!entry) return;
    var c = C.dodgeCard(entry.id);
    if (!c) return;
    clearDodgeBurn();
    Dodge.i = i;
    Dodge.cardId = c.id;
    Dodge.open = true;
    Dodge.burning = false;
    Dodge.remoteOpen = !!remote;
    el.dodgeOvStars.textContent = C.DODGE.STAR_LABEL[c.star] || '⭐️';
    el.dodgeOvStars.setAttribute('aria-label', c.star + '성');
    el.dodgeOvName.textContent = c.name;
    el.dodgeOvArt.src = C.dodgeArt(c.id);
    el.dodgeOvArt.alt = c.name;
    el.dodgeOvSkill.textContent = c.skill || '';
    if (el.dodgeOvPoke) el.dodgeOvPoke.dataset.star = String(c.star);
    if (el.dodgeOvTime) {
      var tl = dodgeTimeLabel(C.dodgeDuration(c.id));
      el.dodgeOvTime.textContent = tl ? '⏱ ' + tl : '';
      el.dodgeOvTime.hidden = !tl;
    }
    el.dodgeOv.dataset.star = String(c.star);
    el.dodgeOv.className = 'dodge-ov';
    el.dodgeOv.hidden = false;
    /* iOS Safari: 닫았다 다시 열면 애니메이션이 다시 돌지 않는 문제 → 매번 새로 겁니다 */
    if (el.dodgeOvCard) {
      el.dodgeOvCard.style.animation = 'none';
      void el.dodgeOvCard.offsetWidth;
      el.dodgeOvCard.style.animation = '';
    }
    markDodgeCardOpen(i, true, dodgeCurGrid());
    /* 발동 중인 시간제 카드: 오버레이에도 큰 남은 시간을 띄우고 [지금 끝내기]로 바꿉니다 */
    applyDodgeOverlayMode(i);
    Sfx.unlock();
    if (!remote) Sfx.dodgeFlip();
  }

  /* 오버레이 버튼·타이머를 카드 상태(대기/발동 중)에 맞춥니다 */
  function applyDodgeOverlayMode(i) {
    if (!el.dodgeOv) return;
    var entry = (dodgeCurSheet().hand || [])[i];
    var state = dodgeEntryState(entry);
    var left = C.dodgeLeft(entry);
    var dur = C.dodgeDuration(entry && entry.id);
    el.dodgeOv.dataset.mode = state;
    if (el.dodgeOvTimer) el.dodgeOvTimer.hidden = state !== 'active';
    if (state === 'active' && left) {
      if (el.dodgeOvLeft) el.dodgeOvLeft.textContent = dodgeFmt(left.left);
      if (el.dodgeOvBarFill) el.dodgeOvBarFill.style.width = Math.round(left.pct * 100) + '%';
    }
    if (el.dodgeUseBtn) {
      el.dodgeUseBtn.textContent = state === 'active' ? '⏹ 지금 끝내기 (소각)' : '🔥 사용';
      el.dodgeUseBtn.classList.toggle('stop', state === 'active');
    }
    if (el.dodgeCancelBtn) el.dodgeCancelBtn.textContent = state === 'active' ? '↩️ 닫기' : '↩️ 취소';
    if (el.dodgeOvHint) {
      el.dodgeOvHint.textContent = state === 'active'
        ? '끝나면 알림음과 함께 자동으로 소각돼요'
        : (dur > 0 ? '누르면 ' + dodgeFmt(dur) + ' 타이머가 돌고, 끝나면 자동 소각돼요' : '누르면 이 카드는 바로 소각돼요');
    }
  }

  function closeDodgeCard(instant) {
    if (!el.dodgeOv || !Dodge.open) return;
    var wasI = Dodge.i;
    var wasGrid = dodgeCurGrid();
    var wasHand = (dodgeCurSheet().hand || []);
    Dodge.open = false;
    Dodge.burning = false;
    Dodge.remoteOpen = false;
    Dodge.i = -1;
    Dodge.cardId = '';
    markDodgeCardOpen(wasI, !!(wasHand[wasI] && (wasHand[wasI].used || wasHand[wasI].revealed ||
      dodgeEntryState(wasHand[wasI]) === 'active')), wasGrid);
    el.dodgeOv.classList.remove('show', 'burning', 'charred');
    el.dodgeOv.dataset.mode = '';
    if (el.dodgeOvTimer) el.dodgeOvTimer.hidden = true;
    var hide = function () {
      el.dodgeOv.hidden = true;
      if (el.dodgeBurn) el.dodgeBurn.innerHTML = '';
      Dodge.closeTimer = 0;
    };
    clearTimeout(Dodge.closeTimer);
    if (instant) hide(); else Dodge.closeTimer = setTimeout(hide, 180);
  }

  function spawnDodgeEmbers(n) {
    if (!el.dodgeBurn) return;
    var html = '';
    for (var i = 0; i < n; i++) {
      var x = 26 + Math.random() * 48;
      var s = (3 + Math.random() * 7).toFixed(1);
      var dur = (0.55 + Math.random() * 0.75).toFixed(2);
      var dl = (Math.random() * 0.4).toFixed(2);
      var dx = (Math.random() * 120 - 60).toFixed(0) + 'px';
      var dy = (-(30 + Math.random() * 45)).toFixed(0) + 'vh';
      html += '<i style="--x:' + x.toFixed(1) + '%;--s:' + s + 'px;--dur:' + dur + 's;--dl:' + dl +
        's;--dx:' + dx + ';--dy:' + dy + '"></i>';
    }
    el.dodgeBurn.innerHTML = html;
  }

  /* 🔄 그 자리 카드 한 장만 다시 뽑기 (뒷면 상태 유지 · 소각·발동 중 카드는 제외) */
  function rerollDodgeCard(i, ctx) {
    ctx = ctx || dodgeCtx();
    var d = ctx.sheet;
    var entry = (d.hand || [])[i];
    if (!entry || entry.used) return false;
    if (dodgeEntryState(entry) === 'active') {
      toast('⏱ 발동 중인 카드는 바꿀 수 없어요', 1500);
      return false;
    }
    var res = C.dodgeReplaceCard(d.hand, i);
    if (!res) {
      toast('바꿀 카드가 없어요', 1800);
      return false;
    }
    if (Dodge.open && Dodge.i === i && dodgeCurSheet().id === d.id) closeDodgeCard(true);
    d.hand = res.hand;
    Dodge.ev = { kind: 'reroll', i: i, at: Math.round(syncServerNow()), sheet: d.id };
    Dodge.lastEvAt = Dodge.ev.at;
    saveDodge();
    Dodge.gridSig = '';
    renderDodgeGrid(true);
    var cell = ctx.grid && ctx.grid.children[i];
    if (cell) {
      cell.classList.add('just-rerolled');
      setTimeout(function () { cell.classList.remove('just-rerolled'); }, 520);
    }
    Sfx.unlock();
    Sfx.reroll();
    publishNow();
    return true;
  }

  /* v29: 소각(사용)된 카드 한 장만 되살리기 — 그 자리만 깨끗한 앞면(revealed 1 · used 0)으로 복구
     실수로 [🔥 사용]을 누른 카드를 다시 쓸 수 있게 합니다 (폰↔PC 연동도 같은 상태로) */
  function reviveDodgeCard(i, opts, ctx) {
    opts = opts || {};
    ctx = ctx || dodgeCtx();
    var d = ctx.sheet;
    var entry = (d.hand || [])[i];
    if (!entry || !entry.used) return false;
    var c = C.dodgeCard(entry.id) || { name: '카드' };
    entry.used = 0;
    entry.startedAt = 0;
    entry.endsAt = 0;
    entry.paused = 0;
    entry.pausedLeftMs = 0;
    entry.revealed = 1;
    entry.acts = 0;
    entry.rev = 0;
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'revive', i: i, at: at, sheet: d.id };
    Dodge.lastEvAt = at;
    saveDodge();
    Dodge.gridSig = '';
    renderDodgeGrid(true);
    var cell = ctx.grid && ctx.grid.children[i];
    if (cell) {
      cell.classList.add('just-revived');
      setTimeout(function () { cell.classList.remove('just-revived'); }, 620);
    }
    if (Dodge.open && Dodge.i === i && dodgeCurSheet().id === d.id) closeDodgeCard(true);
    if (!opts.silent) {
      Sfx.unlock();
      Sfx.dodgeFlip();
    }
    toast('♻️ ' + c.name + ' 되살렸어요 — 다시 사용할 수 있어요', 1900);
    if (!opts.quiet) publishNow();
    return true;
  }

  function useDodgeCard() {
    if (!Dodge.open || Dodge.burning) return false;
    var d = dodgeCurSheet(), i = Dodge.i;
    var entry = d.hand[i];
    if (!entry) return false;
    var c = C.dodgeCard(entry.id);
    /* 발동 중인 카드의 [지금 끝내기] → 불꽃 연출 뒤 소각하고 오버레이를 닫습니다 */
    if (dodgeEntryState(entry) === 'active') {
      Dodge.burning = true;
      Sfx.unlock();
      Sfx.dodgeBurn();
      el.dodgeOv.classList.add('burning');
      spawnDodgeEmbers(40);
      setTimeout(function () {
        if (!Dodge.burning) return;
        if (el.dodgeOv) el.dodgeOv.classList.add('charred');
        burnDodgeCard(i);
      }, 520);
      setTimeout(function () {
        Dodge.burning = false;
        closeDodgeCard();
        toast('⏹ ' + (c ? c.name : '카드') + ' 종료 — 소각됐어요', 1700);
      }, 1150);
      return true;
    }
    /* 시간제 카드: 소각하지 않고 타이머를 켜봅니다 (끝나면 자동 소각) */
    var dur = C.dodgeDuration(entry.id);
    if (dur > 0) {
      var now = Math.round(syncServerNow());
      entry.revealed = 1;
      entry.acts = 0;
      entry.startedAt = now;
      entry.endsAt = now + dur * 1000;
      entry.paused = 0;
      entry.pausedLeftMs = 0;
      Dodge.ev = { kind: 'start', i: i, at: now, sheet: d.id };
      Dodge.lastEvAt = now;
      saveDodge();
      Sfx.unlock();
      Sfx.dodgeStart();
      closeDodgeCard();
      Dodge.gridSig = '';
      renderDodgeGrid(true);
      toast('⏱ ' + c.name + ' 발동! ' + dodgeFmt(dur) + ' 뒤에 자동으로 소각돼요', 2000);
      publishNow();
      return true;
    }
    /* 즉시 소각 카드: 불꽃 연출 → 소각 */
    Dodge.burning = true;
    Sfx.unlock();
    Sfx.dodgeBurn();
    el.dodgeOv.classList.add('burning');
    spawnDodgeEmbers(48);
    setTimeout(function () {
      if (!Dodge.burning) return;
      if (el.dodgeOv) el.dodgeOv.classList.add('charred');
      burnDodgeCard(i);
    }, 560);
    setTimeout(function () {
      Dodge.burning = false;
      closeDodgeCard();
      toast('🔥 ' + (c ? c.name : '카드') + ' 사용 완료 — 소각됐어요', 1700);
    }, 1230);
    return true;
  }

  /* 그리드 카드 위 [🔥 사용] — 오버레이 없이 그 자리에서 발동/소각 */
  function useDodgeCardGrid(i, ctx) {
    ctx = ctx || dodgeCtx();
    var d = ctx.sheet, entry = (d.hand || [])[i];
    if (!entry || entry.used || Dodge.burning) return false;
    if (dodgeEntryState(entry) === 'active') return false;
    var c = C.dodgeCard(entry.id) || { name: '카드' };
    var dur = C.dodgeDuration(entry.id);
    var now = Math.round(syncServerNow());
    entry.revealed = 1;
    entry.acts = 0;
    if (dur > 0) {
      entry.startedAt = now;
      entry.endsAt = now + dur * 1000;
      entry.paused = 0;
      entry.pausedLeftMs = 0;
      Dodge.ev = { kind: 'start', i: i, at: now, sheet: d.id };
      Dodge.lastEvAt = now;
      saveDodge();
      Dodge.gridSig = '';
      renderDodgeGrid(true);
      Sfx.unlock();
      Sfx.dodgeStart();
      toast('⏱ ' + c.name + ' 발동! ' + dodgeFmt(dur) + ' 뒤에 자동으로 소각돼요', 2000);
      publishNow();
      return true;
    }
    /* 즉시 소각 카드: 카드 자리에서 불꽃이 번지고 탄 자국으로 */
    var cell = ctx.grid && ctx.grid.children[i];
    if (cell && cell.classList.contains('burning-now')) return false;
    saveDodge();
    if (cell) {
      paintDodgeActions(cell, entry, i);
      cell.classList.add('burning-now');
      var fl = document.createElement('span');
      fl.className = 'dc-flame';
      fl.setAttribute('aria-hidden', 'true');
      cell.appendChild(fl);
      setTimeout(function () { if (fl.parentNode) fl.parentNode.removeChild(fl); }, 680);
      setTimeout(function () { cell.classList.remove('burning-now'); }, 720);
    }
    Sfx.unlock();
    Sfx.dodgeBurn();
    Dodge.ev = { kind: 'use', i: i, at: now, sheet: d.id };
    Dodge.lastEvAt = now;
    setTimeout(function () { burnDodgeCard(i, { local: true }, ctx); }, 300);
    publishNow();
    return true;
  }

  /* 카드 소각 — 오버레이에서 쓰든, 타이머가 끝났든 같은 상태·연출을 씁니다 */
  function burnDodgeCard(i, opts, ctx) {
    opts = opts || {};
    ctx = ctx || (Dodge.open && Dodge.ctx ? Dodge.ctx : dodgeCtx());
    var d = ctx.sheet;
    var entry = (d.hand || [])[i];
    if (!entry || entry.used) return false;
    var c = C.dodgeCard(entry.id);
    entry.used = 1;
    entry.endsAt = 0;
    entry.paused = 0;
    entry.pausedLeftMs = 0;
    /* v29: 소각 목록(burned)은 없앴습니다 — 이번 손패에서만 '🔥 소각됨'으로 남고 다음 뽑기엔 다시 나옵니다 */
    var at = Math.round(syncServerNow());
    Dodge.ev = { kind: 'burn', i: i, at: at, sheet: d.id };
    Dodge.lastEvAt = at;
    saveDodge();
    renderDodgeSheets();
    Dodge.gridSig = '';
    renderDodgeGrid(true);
    var cell = ctx.grid && ctx.grid.children[i];
    if (cell) {
      cell.classList.add('just-burned');
      setTimeout(function () { cell.classList.remove('just-burned'); }, 640);
    }
    if (opts.local) toast('🔥 ' + (c ? c.name : '카드') + ' 소각 완료', 1700);
    publishNow();
    return true;
  }

  /* 지금 화면에 카드가 그려져 있는 시트들 — 1팀 보기면 하나, VS 보기면 둘 */
  function dodgeShownSheets() {
    if (!dodgePaneOpen()) return [];
    if (dodgeVsOn()) {
      return dodgeVsPanels().map(function (p) { return { sheet: p.sheet, grid: p.grid }; });
    }
    return [{ sheet: App.dodge, grid: el.dodgeGrid }];
  }

  /* 발동 중 카드의 남은 시간을 화면에 반영 (0.25초마다) */
  function paintDodgeTimers() {
    if (!el.dodgeGrid || el.viewDodge.hidden) return;
    var now = syncServerNow();
    dodgeShownSheets().forEach(function (t) {
      var hand = t.sheet.hand || [];
      var cells = t.grid ? t.grid.children : [];
      for (var i = 0; i < hand.length && i < cells.length; i++) {
        var cell = cells[i];
        if (!cell.classList.contains('active')) continue;
        var left = C.dodgeLeft(hand[i], now);
        if (!left) continue;
        var tEl = cell.querySelector('.dc-timer');
        var fill = cell.querySelector('.dc-bar i');
        var want = dodgeFmt(left.left);
        if (tEl && tEl.textContent !== want) tEl.textContent = want;
        if (fill) fill.style.width = Math.round(left.pct * 100) + '%';
        /* v30: 경기 일시정지로 얼어 있으면 카드에 `⏸ 정지됨` */
        cell.classList.toggle('paused', !!left.paused);
        var liveEl = cell.querySelector('.dc-live');
        var liveWant = left.paused ? '⏸ 정지됨' : '⏱ 발동 중';
        if (liveEl && liveEl.textContent !== liveWant) liveEl.textContent = liveWant;
        if (el.dodgeOv && Dodge.open && Dodge.i === i && dodgeCurSheet().id === t.sheet.id) {
          if (el.dodgeOvLeft) el.dodgeOvLeft.textContent = want;
          if (el.dodgeOvBarFill) el.dodgeOvBarFill.style.width = Math.round(left.pct * 100) + '%';
          if (el.dodgeOvHint && left.paused) el.dodgeOvHint.textContent = '⏸ 경기 일시정지 — 카드 타이머도 멈춰 있어요';
        }
      }
    });
  }

  /* 타이머가 끝난 카드를 모든 팀 시트에서 찾아 자동 소각 (폰·PC 각자 계산) */
  function expireDodgeCards() {
    var now = syncServerNow();
    var changed = false, last = null, lastSheet = null;
    (App.dodgeStore.sheets || []).forEach(function (sh) {
      (sh.hand || []).forEach(function (entry, idx) {
        if (entry.used || !entry.endsAt) return;
        var left = C.dodgeLeft(entry, now);
        if (!left || !left.expired) return;
        entry.used = 1;
        entry.endsAt = 0;
        entry.paused = 0;
        entry.pausedLeftMs = 0;
        changed = true;
        var pair = dodgeVsIds() || [];
        var shown = (sh.id === App.dodge.id || pair.indexOf(sh.id) >= 0) && dodgePaneOpen();
        if (shown) { last = idx; lastSheet = sh; }
      });
    });
    if (!changed) return false;
    var at = Math.round(now);
    Dodge.ev = { kind: 'burn', i: last === null ? 0 : last, at: at, sheet: lastSheet ? lastSheet.id : App.dodge.id };
    Dodge.lastEvAt = at;
    saveDodge();
    renderDodgeSheets();
    renderDodgeSum();
    Dodge.gridSig = '';
    renderDodgeGrid(true);
    Sfx.unlock();
    Sfx.dodgeEnd();
    if (last !== null && lastSheet) {
      var lgrid = dodgeGridFor(lastSheet.id);
      var cell = lgrid && lgrid.children[last];
      if (cell) {
        cell.classList.add('just-burned');
        setTimeout(function () { cell.classList.remove('just-burned'); }, 640);
      }
      var c = C.dodgeCard((lastSheet.hand[last] || {}).id);
      toast('⏱ 시간 종료! 🔥 ' + (c ? c.name : '카드') + ' 소각됐어요', 2200);
    }
    if (Dodge.open) {
      /* 타이머가 끝난 카드를 보고 있었다면 오버레이도 소각 화면으로 */
      if (last !== null && Dodge.i === last && lastSheet && dodgeCurSheet().id === lastSheet.id) {
        el.dodgeOv.classList.add('charred');
        setTimeout(function () { closeDodgeCard(); }, 700);
      }
    }
    publishNow();
    return true;
  }

  /* 0.25초마다: 남은 시간 표시 + 만료 카드 소각 + 경기 타이머 */
  function dodgeTick() {
    expireDodgeCards();
    paintDodgeTimers();
    matchTick();
  }

  /* =========================================================
   * ⏱ 피구 경기 타이머 (v30)
   *   · ▶ 시작 / ⏸ 일시정지 / ↺ 초기화
   *   · running → paused 로 멈출 때 발동 중인 모든 카드의 남은 시간을 함께 얼립니다
   *     (경기 타이머를 안 켜고 카드만 쓸 땐 그대로 — 카드는 경기 타이머와 무관하게 돕니다)
   *   · 상태·남은 시간은 dodgeSnapshot 으로 폰·PC에 그대로 전달됩니다
   * ======================================================= */
  function matchEnsure() {
    App.match = C.normalizeMatchTimer(App.match || {});
    return App.match;
  }

  function matchNowMs() { return Math.round(syncServerNow()); }

  function matchLeftMsNow() { return C.matchLeftMs(matchEnsure(), matchNowMs()); }

  /* 시간 설정 줄(분·초·프리셋)이 지금 값을 보여 주도록 */
  function syncMatchInputs(sec) {
    var s = C.matchClampSec(sec);
    var mm = Math.floor(s / 60), ss = s % 60;
    if (el.dodgeMatchMin && document.activeElement !== el.dodgeMatchMin) el.dodgeMatchMin.value = String(mm);
    if (el.dodgeMatchSec && document.activeElement !== el.dodgeMatchSec) el.dodgeMatchSec.value = String(ss);
    $$('#dodgeMatchSet .dm-preset').forEach(function (b) {
      b.classList.toggle('on', Number(b.dataset.sec) === s);
    });
  }

  /* 화면 표시 — 남은 시간은 바뀔 때만, 나머지(버튼·배지·설정줄)는 상태가 바뀔 때만 */
  function renderDodgeMatch(force) {
    if (!el.dodgeMatch) return;
    var m = matchEnsure();
    var left = C.matchLeftMs(m, matchNowMs());
    var clock = C.matchClockText(left);
    if (el.dodgeMatchLeft && el.dodgeMatchLeft.textContent !== clock) el.dodgeMatchLeft.textContent = clock;
    var anyPaused = C.dodgeAnyPaused(App.dodgeStore.sheets);
    var showSet = (m.status === 'idle' || m.status === 'ended');
    var sig = m.status + '|' + m.durationSec + '|' + (showSet ? 1 : 0) + '|' + (anyPaused ? 1 : 0);
    if (!force && sig === Match.sig) return;
    Match.sig = sig;
    el.dodgeMatch.dataset.status = m.status;
    if (el.dodgeMatchStart) {
      el.dodgeMatchStart.textContent = m.status === 'running' ? '⏸ 일시정지'
        : (m.status === 'paused' ? '▶ 계속' : '▶ 시작');
      el.dodgeMatchStart.classList.toggle('pausing', m.status === 'running');
      el.dodgeMatchStart.title = m.status === 'running' ? '경기 시간을 멈추면 발동 중인 카드 타이머도 함께 멈춰요'
        : (m.status === 'paused' ? '멈춰 둔 시간부터 이어서 (카드 타이머도 함께)' : '경기 제한시간 시작');
    }
    if (el.dodgeMatchBadge) {
      var badge = m.status === 'paused' ? '⏸ 정지됨' : (m.status === 'ended' ? '⏹ 종료' : (anyPaused ? '⏸ 정지됨' : ''));
      el.dodgeMatchBadge.hidden = !badge;
      if (badge) el.dodgeMatchBadge.textContent = badge;
    }
    if (el.dodgeMatchSet) {
      el.dodgeMatchSet.hidden = !showSet;
      if (showSet) syncMatchInputs(m.durationSec);
    }
    /* 카드에 붙는 `⏸ 정지됨` 도 그리드에 반영 */
    if (el.dodgeGrid && !el.viewDodge.hidden) {
      $$('.dodge-card.active').forEach(function (c) {
        var i = Number(c.dataset.i);
        var grid = c.parentNode;
        var sheet = (grid && grid.dataset.team) ? C.dodgeStoreSheet(App.dodgeStore, grid.dataset.team) : App.dodge;
        var ent = ((sheet && sheet.hand) || [])[i];
        var lf = ent ? C.dodgeLeft(ent, matchNowMs()) : null;
        c.classList.toggle('paused', !!(lf && lf.paused));
      });
    }
  }

  /* 시간 설정 — 대기·종료 상태에서만 (달리는 중에는 설정 줄이 숨습니다) */
  function setMatchDuration(sec, opts) {
    opts = opts || {};
    var m = matchEnsure();
    if (m.status === 'running' || m.status === 'paused') {
      if (!opts.silent) toast('⏱ 먼저 ↺ 초기화를 누르면 시간을 바꿀 수 있어요', 1800);
      return false;
    }
    var v = C.matchClampSec(sec);
    App.match = C.normalizeMatchTimer({ durationSec: v, status: m.status === 'ended' ? 'idle' : m.status, at: m.at });
    renderDodgeMatch(true);
    if (!opts.silent) toast('⏱ 경기 시간 ' + C.matchClockText(v * 1000), 1500);
    if (!opts.local) pushMatchSoon();
    return true;
  }

  /* 분·초 입력칸의 값 → 시간 (비었거나 0이면 기본 5분) */
  function commitMatchInputs() {
    var mm = Math.round(Number(el.dodgeMatchMin && el.dodgeMatchMin.value) || 0);
    var ss = Math.round(Number(el.dodgeMatchSec && el.dodgeMatchSec.value) || 0);
    mm = Math.max(0, Math.min(60, isFinite(mm) ? mm : 0));
    ss = Math.max(0, Math.min(59, isFinite(ss) ? ss : 0));
    var total = mm * 60 + ss;
    /* 0:00 은 받지 않습니다 (분을 0으로 지우는 중일 수 있으니 입력칸도 건드리지 않음) */
    if (total <= 0) return false;
    return setMatchDuration(total, { silent: true });
  }

  /* ▶ 시작 / ⏸ 일시정지 / ▶ 계속 — 한 버튼으로 상태에 따라 */
  function matchToggle() {
    var m = matchEnsure();
    if (m.status === 'running') pauseMatch();
    else startMatch();
  }

  function startMatch() {
    var before = matchEnsure();
    if (before.status === 'running') return false;
    var now = matchNowMs();
    App.match = C.matchStart(before, now);
    /* ▶ 계속 — 얼려 둔 카드 타이머를 그때의 남은 시간부터 이어서 */
    var resumed = C.resumeDodgeSheets(App.dodgeStore.sheets, now);
    saveDodge();
    Dodge.gridSig = '';
    if (dodgePaneOpen()) renderDodgeGrid(true);
    renderDodgeMatch(true);
    Sfx.unlock();
    Sfx.matchStart();
    toast(resumed ? '▶ 계속 — 카드 타이머 ' + resumed + '개도 이어서 돌아갑니다'
      : '⏱ 경기 시작! ' + C.matchClockText(C.matchLeftMs(App.match, now)), 1900);
    publishNow();
    return true;
  }

  function pauseMatch() {
    var before = matchEnsure();
    if (before.status !== 'running') return false;
    var now = matchNowMs();
    App.match = C.matchPause(before, now);
    /* ★ 핵심(v30): 발동 중인 모든 카드(두 팀 전부)의 남은 시간을 그 자리에 얼립니다 */
    var frozen = C.pauseDodgeSheets(App.dodgeStore.sheets, now);
    saveDodge();
    Dodge.gridSig = '';
    if (dodgePaneOpen()) renderDodgeGrid(true);
    renderDodgeMatch(true);
    Sfx.unlock();
    Sfx.matchPause();
    toast(frozen
      ? '⏸ 일시정지 — 카드 ' + frozen + '개도 ' + dodgeFmt(Math.ceil(C.matchLeftMs(App.match, now) / 1000)) + '에서 멈췄어요'
      : '⏸ 일시정지 — 발동 중인 카드가 없어요', 2200);
    publishNow();
    return true;
  }

  function resetMatch() {
    var m = matchEnsure();
    var now = matchNowMs();
    var wasPaused = C.dodgeAnyPaused(App.dodgeStore.sheets);
    App.match = C.matchReset(m, now);
    /* 초기화해도 얼어 있던 카드가 갇히지 않게 — 남은 시간부터 다시 돌립니다 */
    if (wasPaused) C.resumeDodgeSheets(App.dodgeStore.sheets, now);
    saveDodge();
    Dodge.gridSig = '';
    if (dodgePaneOpen()) renderDodgeGrid(true);
    renderDodgeMatch(true);
    Sfx.unlock();
    Sfx.tap();
    toast('↺ 경기 타이머 초기화 — ' + C.matchClockText(App.match.durationSec * 1000), 1600);
    publishNow();
    return true;
  }

  /* 0.25초마다 — 00:00 이 되면 종료음 + 토스트 (한 번만) */
  function matchTick() {
    var m = matchEnsure();
    if (m.status !== 'running') return;
    var now = matchNowMs();
    var next = C.matchTick(m, now);
    if (next.status !== 'ended') { renderDodgeMatch(); return; }
    App.match = next;
    Match.endedAt = now;
    renderDodgeMatch(true);
    Sfx.unlock();
    Sfx.matchEnd();
    toast('⏱ 경기 시간 종료! 00:00 — 수고했어요 👏', 3200);
    publishNow();
  }

  function pushMatchSoon() {
    /* setMatchDuration 은 직접 publishNow 로 보냅니다 (적용 중이어도 놓치지 않게) */
    if (Sync.connected && Sync.stateRef) publishNow();
  }

  /* =========================================================
   * 📖 카드 설명 (도감) — 28장을 성급별로 · 누르면 그 카드를 크게
   *   · 폰↔PC 연동·경기 진행과 무관한 로컬 화면입니다 (열어 둔 채로 경기가 돌아도 영향 없음)
   * ======================================================= */
  function dodgeCatalogHTML() {
    var out = [];
    C.DODGE.STARS.forEach(function (s) {
      var list = C.dodgeCardsOfStar(s);
      out.push('<section class="dcat-sec" data-star="' + s + '">' +
        '<h4><span class="dcat-stars">' + C.DODGE.STAR_LABEL[s] + '</span> ' + s + '성 <small>' + list.length + '장</small></h4>' +
        '<div class="dcat-grid">');
      list.forEach(function (c) {
        var dur = C.dodgeDuration(c.id);
        out.push('<button type="button" class="dcat-chip" data-id="' + esc(c.id) + '" data-star="' + c.star + '"' +
          ' aria-label="' + esc(c.name) + ' 자세히 보기">' +
          '<span class="dcat-art"><img src="' + C.dodgeArt(c.id) + '" alt="" width="512" height="512"' +
            ' loading="lazy" decoding="async" draggable="false"></span>' +
          '<span class="dcat-name">' + esc(c.name) + '</span>' +
          '<span class="dcat-time' + (dur ? '' : ' none') + '">' + (dur ? '⏱ ' + dur + '초' : '⏱') + '</span>' +
        '</button>');
      });
      out.push('</div></section>');
    });
    return out.join('');
  }

  /* 카드 하나 크게 — 경기 카드와 똑같은 포켓몬 카드 모양(.dvpoke) 그대로 */
  function dodgeCatalogDetailHTML(c) {
    var dur = C.dodgeDuration(c.id);
    return '<div class="dcat-detail">' +
      '<div class="dvpoke" data-star="' + c.star + '">' +
        '<div class="dvp-top">' +
          '<h4 class="dv-name">' + esc(c.name) + '</h4>' +
          '<div class="dvp-side">' +
            '<span class="dv-stars" aria-label="' + c.star + '성">' + (C.DODGE.STAR_LABEL[c.star] || '⭐️') + '</span>' +
            (dur ? '<span class="dv-time">⏱ ' + dodgeTimeLabel(dur) + '</span>' : '') +
          '</div>' +
        '</div>' +
        '<div class="dvp-frame">' +
          '<img src="' + C.dodgeArt(c.id) + '" alt="" width="512" height="512" decoding="async" draggable="false">' +
        '</div>' +
        '<div class="dvp-eff">' +
          '<span class="dvp-eff-lab">⚡ 효과</span>' +
          '<p class="dv-skill">' + esc(c.skill || '') + '</p>' +
        '</div>' +
      '</div>' +
      '<p class="dcat-hint">[← 목록] 을 누르면 28장 전체로 돌아갑니다</p>' +
    '</div>';
  }

  function renderDodgeCatalog() {
    if (!el.dodgeCat || !el.dodgeCatBody) return;
    var c = Cat.id ? C.dodgeCard(Cat.id) : null;
    if (c) {
      if (el.dodgeCatTitle) el.dodgeCatTitle.textContent = '📖 ' + c.name;
      if (el.dodgeCatBack) el.dodgeCatBack.hidden = false;
      el.dodgeCatBody.innerHTML = dodgeCatalogDetailHTML(c);
      el.dodgeCatBody.scrollTop = 0;
      return;
    }
    Cat.id = '';
    if (el.dodgeCatTitle) el.dodgeCatTitle.textContent = '📖 초능력 카드 설명 · ' + C.DODGE.CARDS.length + '장';
    if (el.dodgeCatBack) el.dodgeCatBack.hidden = true;
    el.dodgeCatBody.innerHTML = dodgeCatalogHTML();
  }

  function openDodgeCatalog() {
    if (!el.dodgeCat) return false;
    Cat.open = true;
    Cat.id = '';
    el.dodgeCat.hidden = false;
    renderDodgeCatalog();
    ovPush('dodgecat');
    Sfx.unlock();
    Sfx.tap();
    return true;
  }

  function closeDodgeCatalog(fromHistory) {
    if (!el.dodgeCat || !Cat.open) return false;
    Cat.open = false;
    Cat.id = '';
    el.dodgeCat.hidden = true;
    if (el.dodgeCatBody) el.dodgeCatBody.innerHTML = '';
    if (!fromHistory) ovPopHistory('dodgecat');
    return true;
  }

  function showDodgeCatalogCard(id) {
    var c = C.dodgeCard(id);
    if (!c) return false;
    if (!Cat.open) openDodgeCatalog();
    Cat.id = c.id;
    renderDodgeCatalog();
    Sfx.unlock();
    Sfx.tap();
    return true;
  }

  /* =========================================================
   * 📋 전체 보기 (카드 도감 · v73) — 서킷·줄넘기 카드 전체를 난이도별로
   *   · 카드 화면 위 설정 줄의 작은 [📋 전체 보기] 버튼 하나로 여는 로컬 팝업 (홈 화면은 그대로)
   *   · 탭: 전체 · 초급 · 중급 · 상급 (개수 표시)
   *   · 그림 있는 종목: EX_FRAMES 데이터 그대로 애니메이션 (보이는 카드만 · 닫으면 타이머 정리)
   *   · 줄넘기 중급·상급: 그림 없이 큰 글씨 (실제 카드 화면과 같은 모양)
   *   · 카드를 콕 누르면 한 장 크게 보기 (← 목록으로 돌아오기)
   *   · 폰↔PC 연동·카드 상태와 무관 (발행 없음 · 닫기: ✕ 닫기 / 바깥 탭 / Esc / 뒤로가기)
   * ======================================================= */
  var CardCat = { open: false, mode: 'circuit', diff: 'all', detailId: '', timer: 0, io: null };

  function cardCatTierBadges(e, allTiers) {
    var ids = (allTiers || CardCat.diff === 'all')
      ? ((e.tiers && e.tiers.length) ? e.tiers : [e.tier])
      : [e.tier];
    return ids.map(function (id) {
      var d = C.difficultyById(id) || C.difficultyById(e.tier) || C.DIFFICULTIES[1];
      return '<span class="cp-cat-tier tier-' + d.id + '">' + d.emoji + ' ' + d.label + '</span>';
    }).join('');
  }

  /* 카드 한 장 HTML — 실제 카드의 분류 색(--tint/--acc)과 같은 느낌 */
  function cardCatItemHTML(e, allTiers) {
    var rope = CardCat.mode === 'rope';
    var frames = EX_FRAMES[e.id];
    var art = frames ? frames[0] : (EX_ART[e.id] || '');
    var hasArt = !!art;
    var top = '<span class="cp-cat-top">' + cardCatTierBadges(e, allTiers) +
      (e.boss ? '<span class="cp-cat-boss">🔥 BOSS</span>' : '') + '</span>';
    var img = hasArt
      ? '<img class="cp-cat-img" src="' + art + '"' + frameAttr(e.id) + ' alt="' + esc(e.name) + '"' +
        ' width="512" height="512" loading="lazy" decoding="async" draggable="false">'
      : '';
    var stage, mid = '';
    if (rope) {
      if (hasArt) {
        stage = '<span class="cp-cat-stage has-art"><b class="cp-cat-name">' + esc(e.name) + '</b>' + img + '</span>';
      } else {
        stage = '<span class="cp-cat-stage rope-text"><b class="cp-cat-name' + nameLenClass(e.name) + '">' + esc(e.name) + '</b></span>';
      }
    } else {
      stage = '<span class="cp-cat-stage">' + (hasArt ? img : '<span class="cp-cat-emoji" aria-hidden="true">' + esc(e.emoji || '🥋') + '</span>') + '</span>';
      mid = '<b class="cp-cat-name">' + esc(e.name) + '</b>';
    }
    var foot = '<span class="cp-cat-foot">' +
      (e.target ? '<span class="cp-cat-target"><b>' + e.amount + '</b><small>' + esc(e.unit) + '</small></span>' : '') +
      '<span class="cp-cat-tip">' + esc(e.tip) + '</span>' +
    '</span>';
    return '<button type="button" class="cp-cat-item cat-' + e.cat + (e.boss ? ' boss' : '') + '"' +
      ' data-cat-id="' + esc(e.id) + '" data-cat-tier="' + esc(e.tier) + '"' +
      ' aria-label="' + esc(e.name) + ' 자세히 보기">' + top + stage + mid + foot + '</button>';
  }

  function renderCardCat() {
    if (!el.cpCatalog) return;
    var mode = App.mode === 'rope' ? 'rope' : 'circuit';
    CardCat.mode = mode;
    el.cpCatalog.dataset.mode = mode;
    var deck = activeDeck();
    var counts = C.catalogCounts(mode, deck);
    ['all', 'beginner', 'intermediate', 'advanced'].forEach(function (k) {
      var n = el.cpCatalog.querySelector('[data-cat-n="' + k + '"]');
      if (n) n.textContent = String(counts[k] || 0);
    });
    $$('#cpCatTabs .cp-cat-tab').forEach(function (b) {
      var on = b.dataset.catDiff === CardCat.diff;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var list = C.catalogFor(mode, CardCat.diff, deck);
    var detail = null;
    if (CardCat.detailId) {
      for (var i = 0; i < list.length; i++) if (list[i].id === CardCat.detailId) { detail = list[i]; break; }
      if (!detail) CardCat.detailId = '';
    }
    if (el.cpCatBack) el.cpCatBack.hidden = !detail;
    if (detail) {
      if (el.cpCatTitle) el.cpCatTitle.textContent = '📋 ' + detail.name;
      el.cpCatGrid.classList.add('is-detail');
      el.cpCatGrid.innerHTML = '<div class="cp-cat-detail">' + cardCatItemHTML(detail, true) +
        '<p class="cp-cat-detail-hint">← 목록을 누르면 전체 카드로 돌아가요</p></div>';
    } else {
      var tabDiff = CardCat.diff === 'all' ? null : C.difficultyById(CardCat.diff);
      if (el.cpCatTitle) {
        el.cpCatTitle.textContent = '📋 전체 보기 · ' + (mode === 'rope' ? '줄넘기' : '서킷 트레이닝') +
          (tabDiff ? ' · ' + tabDiff.label : '') + ' (' + list.length + ')';
      }
      el.cpCatGrid.classList.remove('is-detail');
      el.cpCatGrid.innerHTML = list.map(function (e) { return cardCatItemHTML(e, false); }).join('');
    }
    if (el.cpCatScroll) el.cpCatScroll.scrollTop = 0;
    cardCatObserve();
  }

  /* 팝업 안에서 지금 보이는 그림만 애니메이션·미리받기 (IntersectionObserver · 팝업 닫으면 해제) */
  function cardCatObserve() {
    if (CardCat.io) { try { CardCat.io.disconnect(); } catch (e) {} CardCat.io = null; }
    if (!CardCat.open || !el.cpCatGrid) return;
    var imgs = el.cpCatGrid.querySelectorAll('img.cp-cat-img');
    if (!imgs.length) return;
    if (typeof IntersectionObserver === 'undefined') {
      for (var i = 0; i < imgs.length; i++) imgs[i]._cpCatVis = true;
      return;
    }
    CardCat.io = new IntersectionObserver(function (entries) {
      for (var j = 0; j < entries.length; j++) entries[j].target._cpCatVis = !!entries[j].isIntersecting;
    }, { root: el.cpCatScroll, rootMargin: '160px 0px' });
    for (var k = 0; k < imgs.length; k++) CardCat.io.observe(imgs[k]);
  }

  function cardCatTick() {
    if (!CardCat.open || document.hidden || !el.cpCatGrid) return;
    var now = Date.now();
    var imgs = el.cpCatGrid.querySelectorAll('img.cp-cat-img[data-frames]');
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      if (!img._cpCatVis) continue;
      var frames = framesOf(img);
      if (frames.length < 2) continue;
      for (var k = 0; k < frames.length; k++) { if (!FRAME_PRELOAD[frames[k]]) preloadFrame(frames[k]); }
      var idx = img._cpFrame || 0;
      var ms = frameMsOf(img, idx);
      if (!img._cpNext) { img._cpNext = now + ms; continue; }
      if (now < img._cpNext) continue;
      idx = (idx + 1) % frames.length;
      img._cpFrame = idx;
      var nms = frameMsOf(img, idx);
      img._cpNext += nms;
      if (img._cpNext < now) img._cpNext = now + nms;
      if (img.getAttribute('src') !== frames[idx]) img.setAttribute('src', frames[idx]);
    }
  }

  function openCardCat() {
    if (!el.cpCatalog) return false;
    if (App.view !== 'play' || (App.mode !== 'circuit' && App.mode !== 'rope')) return false;
    if (CardCat.open) return true;
    CardCat.open = true;
    CardCat.mode = App.mode;
    CardCat.diff = 'all';
    CardCat.detailId = '';
    el.cpCatalog.hidden = false;
    renderCardCat();
    if (!CardCat.timer) CardCat.timer = setInterval(cardCatTick, FRAME_TICK_MS);
    ovPush('cardcat');
    Sfx.unlock();
    Sfx.tap();
    return true;
  }

  function closeCardCat(fromHistory) {
    if (!el.cpCatalog || !CardCat.open) return false;
    CardCat.open = false;
    CardCat.detailId = '';
    if (CardCat.timer) { clearInterval(CardCat.timer); CardCat.timer = 0; }
    if (CardCat.io) { try { CardCat.io.disconnect(); } catch (e) {} CardCat.io = null; }
    el.cpCatalog.hidden = true;
    if (el.cpCatGrid) el.cpCatGrid.innerHTML = '';
    if (!fromHistory) ovPopHistory('cardcat');
    return true;
  }

  function showCardCatDetail(id) {
    if (!CardCat.open) return false;
    CardCat.detailId = String(id || '');
    renderCardCat();
    Sfx.tap();
    return true;
  }

  function bindCardCat() {
    if (el.catOpenBtn) el.catOpenBtn.addEventListener('click', function () { openCardCat(); });
    if (el.cpCatalog) {
      el.cpCatalog.addEventListener('click', function (ev) {
        if (ev.target === el.cpCatalog) closeCardCat();
      });
    }
    if (el.cpCatClose) el.cpCatClose.addEventListener('click', function () { Sfx.unlock(); closeCardCat(); });
    if (el.cpCatBack) el.cpCatBack.addEventListener('click', function () { Sfx.unlock(); CardCat.detailId = ''; renderCardCat(); });
    if (el.cpCatTabs) {
      el.cpCatTabs.addEventListener('click', function (ev) {
        var b = ev.target && ev.target.closest ? ev.target.closest('.cp-cat-tab') : null;
        if (!b || !b.dataset.catDiff) return;
        if (CardCat.diff === b.dataset.catDiff && !CardCat.detailId) return;
        CardCat.diff = b.dataset.catDiff;
        CardCat.detailId = '';
        Sfx.unlock(); Sfx.tap();
        renderCardCat();
      });
    }
    if (el.cpCatGrid) {
      el.cpCatGrid.addEventListener('click', function (ev) {
        var it = ev.target && ev.target.closest ? ev.target.closest('.cp-cat-item') : null;
        if (!it || !it.dataset.catId) return;
        showCardCatDetail(it.dataset.catId);
      });
    }
  }

  function cancelDodgeCard() {
    if (!Dodge.open || Dodge.burning) return false;
    var i = Dodge.i;
    var sheet = dodgeCurSheet();
    var ogrid = dodgeCurGrid();
    var entry = (sheet.hand || [])[i];
    var at = Math.round(syncServerNow());
    /* v25: 큰 카드의 [↩️ 취소]도 카드를 뒤집지 않고 깨끗한 앞면으로 돌려놓습니다 */
    var keepFront = !!(entry && !entry.used && dodgeEntryState(entry) === 'ready');
    closeDodgeCard();
    if (keepFront) {
      entry.revealed = 1;
      entry.acts = 0;
      saveDodge();
      var cell = ogrid && ogrid.children[i];
      paintDodgeActions(cell, entry, i);
    }
    Dodge.ev = { kind: 'cancel', i: i, at: at, sheet: sheet.id };
    Dodge.lastEvAt = at;
    Sfx.tap();
    publishNow();
    return true;
  }

  function dodgeSyncPayload() {
    var d = App.dodge;
    return {
      id: d.id, title: d.title, drawCount: d.drawCount, hand: d.hand,
      sheets: App.dodgeStore.sheets, vs: App.dodgeStore.vs,
      /* v44: 지운 팀 시트 기록 + 아직 손대지 않은 기본 두 팀인지 */
      deletedIds: C.normalizeDeletedIds(App.dodgeStore.deletedIds),
      pristine: C.dodgeStorePristine(App.dodgeStore) ? 1 : 0,
      /* v30: ⏱ 경기 타이머 상태도 함께 (폰↔PC 100% 동일) */
      matchTimer: matchEnsure(),
      ev: Dodge.ev || { kind: '', i: 0, at: 0 }
    };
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
    /* v65: 줄넘기 카드도 그림이 있는 8종목은 이름(위) + 4컷 애니메이션 일러스트 · 그림 없는 줄넘기 종목은 기존 큰 글씨 그대로 */
    var ropeArt = rope && !!EX_FRAMES[c.id];
    var stage = rope
      ? '<div class="bstage' + (ropeArt ? ' has-art' : '') + '"><div class="rname' + nameLenClass(c.name) + '">' + esc(c.name) + '</div>' + (ropeArt ? exerciseArt(c) : '') + '</div>'
      : '<div class="bstage">' + exerciseArt(c) + '</div>';
    var foot = '<div class="bfoot">' +
        '<div class="brow">' +
          (rope ? '' : '<div class="bname">' + esc(c.name) + '</div>') +
          target +
        '</div>' +
        '<div class="btip">' + esc(c.tip) + '</div>' +
      '</div>';
    var face = rope ? ' rope' + (ropeArt ? ' rope-art' : '') : '';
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
        preloadVisibleFrames();   /* v61: 뽑힌 카드 컷만 즉시 미리 받기 */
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
    /* Patch 1.0.78: 누른 그 순간(0ms) 방으로 보내 — TV/PC도 760ms 기다리지 않고 바로 섞기 연출을 시작합니다 */
    publishNow();

    var token = ++App.drawToken;
    setTimeout(function () {
      if (token !== App.drawToken) return;
      App.phase = 'dealing';
      renderStage();
      dealCards(token);
      /* v77 (Patch 1.0.77): 카드가 날아가기 시작하는 바로 그 순간 방으로 보내 —
         TV/PC도 같은 박자에 딜링 연출을 시작합니다 (예전엔 딜링이 다 끝난 뒤 보내 ~1.7초 늦었음) */
      publishNow();
    }, App.reduced ? 180 : 760);
  }

  /* 가운데 덱에서 카드가 한 장씩 날아가 자리를 잡습니다. */
  function dealCards(token) {
    var nodes = $$('.card', el.grid);
    if (!nodes.length) {
      App.phase = 'dealt';
      renderStage(true);
      publishSoon();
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
                /* v77: 딜링 시작 때 publishNow 로 이미 카드를 보냈고 내용이 그대로라 다시 보내지 않습니다 */
              }, App.reduced ? 30 : 300);
            }, fly + 30);
          }
        }, i * step);
      });
    });
  }

  /* v77 (Patch 1.0.77): 수신 기기(PC/TV)의 딜링 연출 —
     폰이 카드를 뽑아 날아가기 시작하는 순간과 같은 박자에 가운데 덱에서 짧고 또렷하게(320ms) 날아옵니다.
     소리는 remoteSfxDeal 이 맡고, 여기서는 화면 모션만 그립니다 (방으로 다시 보내지 않음 · 에코 0). */
  function remoteDealFly(token) {
    var nodes = $$('.card', el.grid);
    if (App.mode === 'tabata' || App.view !== 'play' || !nodes.length) {
      if (token === App.drawToken) { App.phase = 'dealt'; renderStage(); }
      return;
    }
    layout();
    if (el.slabel) el.slabel.style.opacity = '0';
    var deck = el.sdeck ? el.sdeck.getBoundingClientRect() : null;
    var stage = el.stage.getBoundingClientRect();
    var cx = deck && deck.width ? deck.left + deck.width / 2 : stage.left + stage.width / 2;
    var cy = deck && deck.height ? deck.top + deck.height / 2 : stage.top + stage.height / 2;
    var step = App.reduced ? 16 : 55;
    var fly = App.reduced ? 20 : 320;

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
          node.style.transition = 'transform ' + fly + 'ms cubic-bezier(.2,.85,.3,1), opacity 220ms ease-out';
          node.style.transform = 'translate(0,0) scale(1) rotate(0deg)';
          node.style.opacity = '1';
          if (i === nodes.length - 1) {
            setTimeout(function () {
              if (token !== App.drawToken) return;
              nodes.forEach(function (n) { n.style.transform = ''; n.style.transition = ''; n.style.opacity = ''; });
              if (el.shuffle) el.shuffle.classList.add('fade');
              setTimeout(function () {
                if (token !== App.drawToken) return;
                if (el.shuffle) el.shuffle.classList.remove('fade');
                App.phase = 'dealt';
                renderStage(true);
                requestAnimationFrame(layout);
              }, App.reduced ? 30 : 180);
            }, fly + 20);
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
    /* v77 (Patch 1.0.77): 뒤집기는 곧바로 보내 — 120ms 디바운스 때문에 PC가 한 박자 늦게 넘어가던 문제 */
    if (!silent) publishNow(); else publishSoon();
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
      publishSoon();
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
    if (!Timer.quiet) { if (wasWork) Sfx.stationEnd(); else Sfx.restEnd(); }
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
    /* 고른 노래 (우리 도장 노래 목록) */
    songId: '',
    songDuration: 0,
    /* 🎧 v42 — 기본 비트 10곡이 지금 배경음악인지 (MP3·도장 노래·유튜브와는 하나만) */
    beatOn: false,
    /* 🔗 v41 — 유튜브 링크 재생 (YouTube IFrame Player API · 링크를 넣을 때만 지연 로드) */
    yt: {
      videoId: '', player: null, ready: false, creating: false, createdId: '',
      apiLoading: false, apiWaiters: [], duration: 0, time: 0, vol: 0.7, muted: false,
      error: '', errorCode: 0, pendingPlay: false, pendingSeek: null,
      seekTarget: null, seekAt: 0, playerState: -1,
      calls: { play: 0, pause: 0, seek: 0, lastSeek: -1, vol: 0, lastVol: -1, mute: 0, lastMute: false, cue: 0, lastCue: '' }
    },
    /* 마지막 재생 위치 이동 (초 · 서버 시각) — 폰↔PC 같은 영상의 같은 위치 */
    ytSeek: { pos: 0, at: 0 },
    ytSeekAt: 0,
    duckTok: 0,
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
    a.muted = !App.sound;
    a.addEventListener('loadedmetadata', function () { renderMusicSeek(); });
    a.addEventListener('durationchange', function () { renderMusicSeek(); });
    /* 🎧 v42 — 기본 비트: 한 곡이 끝나면 자동으로 다음 곡(셔플이면 무작위) */
    a.addEventListener('ended', function () { onBeatEnded(); });
    a.addEventListener('error', function () { onBeatError(); });
    Tab.audio = a;
    return a;
  }

  /* ---------- 🎧 기본 비트 10곡 (v42) ---------- */
  /* 저장된 선택 — {idx, auto, shuffle, on} */
  function beatState() { return C.normalizeBeat(App.tabata.beat); }
  function beatSave(next) {
    App.tabata.beat = C.normalizeBeat(next);
    saveTabata();
    return App.tabata.beat;
  }

  /* 기본 비트를 배경음악으로 (MP3·도장 노래·유튜브는 자동으로 내려감) */
  function loadBeatSource(n, opts) {
    opts = opts || {};
    var b = beatState();
    var idx = C.normalizeBeat({ idx: n }).idx;
    var a = ensureAudio();
    if (Tab.yt.videoId) clearYouTube(true);
    if (Tab.songId) Tab.songId = '';
    Tab.beatOn = true;
    Tab.songDuration = 0;
    Tab.startAt = 0;
    Tab.fileName = C.beatTitle(idx);
    Tab.url = C.beatFile(idx);
    /* 자동 다음 곡이 꺼져 있으면 고른 한 곡만 반복, 켬이면 곡이 끝날 때 다음 곡 */
    a.loop = !b.auto;
    if (a.getAttribute('src') !== Tab.url) {
      a.src = Tab.url;
      try { a.load(); } catch (e) {}
    }
    a.volume = App.tabata.volume;
    a.muted = !App.sound;
    if (opts.autoplay) {
      try { var p = a.play(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
    }
    renderTabataSettings();
    renderBeatUI();
    renderMusicSeek();
    renderTabataLive();
  }

  /* 기본 비트를 켜고 고르기 — 지금 타바타가 달리는 중이면 그 자리에서 바로 바꿔 틉니다 */
  function pickBeat(n, opts) {
    opts = opts || {};
    var b = beatState();
    var idx = C.normalizeBeat({ idx: n }).idx;
    beatSave({ idx: idx, auto: b.auto, shuffle: b.shuffle, on: true });
    loadBeatSource(idx, { autoplay: (Tab.running && !Tab.paused) });
    if (!opts.quiet) Sfx.tap();
    publishSoon();
  }

  /* 기본 비트 켜기/끄기 (✕ 로 끄면 타이머·코치만으로 진행) */
  function setBeatOn(on, opts) {
    opts = opts || {};
    var b = beatState();
    beatSave({ idx: b.idx, auto: b.auto, shuffle: b.shuffle, on: !!on });
    if (on) {
      loadBeatSource(b.idx, { autoplay: (Tab.running && !Tab.paused) });
    } else {
      if (Tab.beatOn) { stopMusic(true); Tab.beatOn = false; Tab.url = ''; Tab.fileName = ''; }
      Tab.startAt = 0;
      renderTabataSettings();
      renderBeatUI();
      renderMusicSeek();
      renderTabataLive();
    }
    if (!opts.quiet) Sfx.tap();
    publishSoon();
  }

  function playBeat() {
    var b = beatState();
    if (!Tab.beatOn || !C.isBeatFile(Tab.url)) { loadBeatSource(b.idx, { autoplay: true }); return; }
    var a = ensureAudio();
    a.loop = !b.auto;
    a.volume = App.tabata.volume;
    a.muted = !App.sound;
    try { var p = a.play(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
  }

  /* 한 곡이 끝났을 때 — 자동 다음 곡이 켜져 있으면 이어서, 꺼져 있으면 같은 곡을 처음부터 (loop) */
  function onBeatEnded() {
    if (!Tab.beatOn || Tab.yt.videoId) return;
    var b = beatState();
    if (!b.auto) return;
    var live = !!(Tab.running && !Tab.paused);
    var nx = C.beatNext(b.idx, b.shuffle);
    beatSave({ idx: nx, auto: b.auto, shuffle: b.shuffle, on: true });
    loadBeatSource(nx, { autoplay: live });
    publishSoon();
  }

  /* 비트 파일을 못 받았을 때 (인터넷 끊김 등) — 한 번만 조용히 안내 */
  function onBeatError() {
    if (!Tab.beatOn || !C.isBeatFile(Tab.url)) return;
    if (App._beatErrShown) return;
    App._beatErrShown = true;
    toast('🎧 기본 비트를 불러오지 못했어요 — 인터넷 연결을 확인해 주세요', 3200);
    setTimeout(function () { App._beatErrShown = false; }, 20000);
  }

  /* 기본 비트 선택 줄 그리기 (1~10 목록 · 🔁 자동 다음 곡 · 🔀 셔플) */
  function renderBeatUI() {
    var b = beatState();
    if (el.tabBeatSel && !el.tabBeatSel.options.length) {
      el.tabBeatSel.innerHTML = C.BEATS.map(function (x) {
        return '<option value="' + x.n + '">' + esc(C.beatTitle(x.n)) + '</option>';
      }).join('');
    }
    if (el.tabBeatSel && el.tabBeatSel.value !== String(b.idx)) el.tabBeatSel.value = String(b.idx);
    if (el.tabBeatRow) {
      el.tabBeatRow.classList.toggle('on', !!Tab.beatOn);
      el.tabBeatRow.classList.toggle('auto', !!b.auto);
      el.tabBeatRow.classList.toggle('shuf', !!b.shuffle);
    }
    if (el.tabBeatAuto) {
      el.tabBeatAuto.classList.toggle('on', !!b.auto);
      el.tabBeatAuto.setAttribute('aria-checked', b.auto ? 'true' : 'false');
    }
    if (el.tabBeatShuffle) {
      el.tabBeatShuffle.classList.toggle('on', !!b.shuffle);
      el.tabBeatShuffle.setAttribute('aria-checked', b.shuffle ? 'true' : 'false');
    }
    if (el.tabBeatNow) {
      var txt = Tab.beatOn ? '🎧 기본 비트' : '🎧 기본 비트 꺼짐';
      if (el.tabBeatNow.textContent !== txt) el.tabBeatNow.textContent = txt;
      el.tabBeatNow.classList.toggle('playing', !!Tab.beatOn);
    }
  }

  /* ---------- 노래 시작·이동 슬라이더 ---------- */
  /* 배경음악 소스는 하나만 — 🎧 기본 비트 또는 MP3/도장 노래 또는 🔗 유튜브 */
  function musicKind() {
    if (Tab.yt.videoId) return 'yt';
    if (Tab.beatOn) return 'beat';
    return (Tab.url && Tab.fileName) ? 'mp3' : '';
  }
  function musicDuration() {
    if (Tab.yt.videoId) {
      var y = Tab.yt, yd = 0;
      if (y.ready && y.player && y.player.getDuration) { try { yd = Number(y.player.getDuration()) || 0; } catch (e) {} }
      if (!(isFinite(yd) && yd > 0.5)) yd = Number(y.duration) || 0;
      return (isFinite(yd) && yd > 0.5) ? yd : 0;
    }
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

  function ytRawTime() {
    var y = Tab.yt;
    if (y.ready && y.player && y.player.getCurrentTime) {
      try { var t = Number(y.player.getCurrentTime()); if (isFinite(t) && t >= 0) return t; } catch (e) {}
    }
    return Number(y.time) || 0;
  }

  function musicPos() {
    var y = Tab.yt;
    if (y.videoId) {
      var t = ytRawTime();
      /* 유튜브 seekTo 는 비동기라, 실제 위치가 따라올 때까지 옮긴 위치를 바로 보여 줍니다 */
      if (y.seekTarget != null) {
        if (Math.abs(t - y.seekTarget) < 0.9 || (Date.now() - (y.seekAt || 0)) > 1400) {
          y.seekTarget = null;
          t = ytRawTime();
        } else {
          t = y.seekTarget;
        }
      }
      return (isFinite(t) && t > 0) ? t : 0;
    }
    var a = Tab.audio;
    if (!a) return 0;
    var tt = Number(a.currentTime);
    return (isFinite(tt) && tt > 0) ? tt : 0;
  }

  function musicSeekValue() {
    var d = musicDuration();
    var v = Tab.seekDrag ? num(el.tabSeek.value, 0) : musicPos();
    return Math.max(0, Math.min(d, v));
  }

  function seekMusic(v, remember) {
    var d = musicDuration();
    var x = Math.max(0, Number(v) || 0);
    if (d > 0) x = Math.min(d, x);
    if (Tab.yt.videoId) {
      ytSeekTo(x);
      if (remember) {
        Tab.startAt = x;
        publishSoon();
      } else {
        /* 달리는 중 위치 이동도 다른 기기에 전달 */
        Tab.ytSeek = { pos: Math.round(x * 10) / 10, at: Math.round(syncServerNow()) };
        Tab.ytSeekAt = Tab.ytSeek.at;
        publishSoon();
      }
      renderMusicSeek();
      renderTabataLive();
      return;
    }
    if (Tab.audio) { try { Tab.audio.currentTime = x; } catch (e) {} }
    /* 출발 전(또는 일시정지)에 고른 지점은 '시작 위치'로 기억 */
    if (remember) { Tab.startAt = x; publishSoon(); }
    renderMusicSeek();
    renderTabataLive();
  }

  function renderMusicSeek() {
    if (!el.tabSeekWrap || !el.tabSeek) return;
    var d = musicDuration();
    var on = !!musicKind() && d > 0;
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

  /* v40 — 타바타 진행 중 상단 흰색 설정 바 안의 한 줄 조절 바
     · 🎵 음악 볼륨(0~100%) : 설정 화면의 #tabVol 과 같은 값(App.tabata.volume · 기기별 localStorage)
     · ⏩ 노래 타이밍(시크바) : 진행·일시정지 중 모두 audio.currentTime 을 즉시 옮깁니다
     · 🎚️ v43 — ⚙️ 설정이 열려 있으면 이 바는 숨깁니다(아래 배경음악 슬라이더와 중복 방지) */
  function renderTabataLive() {
    if (!el.tabLive) return;
    var active = C.tabataLiveShown({ running: Tab.running, paused: Tab.paused, cfgOpen: tabCfgOpen() });
    if (el.tabLive.hidden === active) el.tabLive.hidden = !active;
    if (!active) return;
    var pct = Math.round(Math.max(0, Math.min(1, num(App.tabata.volume, 0.7))) * 100);
    if (el.tabLiveVol && !Tab.liveVolDrag) {
      var vp = String(pct);
      if (el.tabLiveVol.value !== vp) el.tabLiveVol.value = vp;
    }
    if (el.tabLiveVolVal) {
      var vt = pct + '%';
      if (el.tabLiveVolVal.textContent !== vt) el.tabLiveVolVal.textContent = vt;
    }
    var d = musicDuration();
    var on = !!musicKind() && d > 0;
    /* 🎧 v42 — 진행 중에도 지금 나오는 곡(기본 비트·MP3·유튜브)을 한 줄로 보여 주고, 곡이 바뀌면 바로 갱신 */
    if (el.tabLiveSong) {
      var kind = musicKind();
      var sname = '';
      if (kind === 'beat') sname = '🎧 ' + C.beatTitle(beatState().idx);
      else if (kind === 'mp3') sname = '🎵 ' + C.songTitle(Tab.fileName, Tab.songDuration || d);
      else if (kind === 'yt') sname = '🔗 유튜브';
      if (el.tabLiveSong.hidden === !!sname) el.tabLiveSong.hidden = !sname;
      if (sname && el.tabLiveSong.textContent !== sname) el.tabLiveSong.textContent = sname;
    }
    if (el.tabLiveSeekRow) {
      if (el.tabLiveSeekRow.hidden === on) el.tabLiveSeekRow.hidden = !on;
    }
    if (!on) return;
    var max = String(Math.max(1, Math.round(d)));
    if (el.tabLiveSeek.max !== max) el.tabLiveSeek.max = max;
    var cur = Tab.liveSeekDrag ? num(el.tabLiveSeek.value, 0) : musicPos();
    cur = Math.max(0, Math.min(d, cur));
    if (!Tab.liveSeekDrag) {
      var sv = String(Math.round(cur));
      if (el.tabLiveSeek.value !== sv) el.tabLiveSeek.value = sv;
    }
    var txt = fmtTime(cur) + ' / ' + fmtTime(d);
    if (el.tabLiveTime.textContent !== txt) el.tabLiveTime.textContent = txt;
  }
  function syncTabVolInputs() {
    var v = String(Math.round(Math.max(0, Math.min(1, App.tabata.volume)) * 100));
    if (el.tabVol && el.tabVol.value !== v) el.tabVol.value = v;
    renderTabataLive();
  }

  function ytSetOutVolume(v) {
    v = Math.max(0, Math.min(1, Number(v) || 0));
    var y = Tab.yt;
    y.vol = v;
    if (y.ready && y.player && y.player.setVolume) {
      var n = Math.round(v * 100);
      try { y.player.setVolume(n); y.calls.vol++; y.calls.lastVol = n; } catch (e) {}
    }
  }
  function ytSetMuted(m) {
    var y = Tab.yt;
    y.muted = !!m;
    if (y.ready && y.player) {
      try { if (m) y.player.mute(); else y.player.unMute(); y.calls.mute++; y.calls.lastMute = !!m; } catch (e) {}
    }
  }

  function fadeVolume(level, ms) {
    var kind = musicKind();
    if (!kind) return;
    var target = Math.max(0, Math.min(1, App.tabata.volume * level));
    clearInterval(Tab.volTimer);
    var from = kind === 'yt' ? Tab.yt.vol : (Tab.audio ? Tab.audio.volume : target);
    var dur = ms == null ? 170 : ms;
    if (dur <= 0 || Math.abs(target - from) < 0.008) {
      if (kind === 'yt') ytSetOutVolume(target);
      else if (Tab.audio) Tab.audio.volume = target;
      return;
    }
    var t0 = Date.now();
    Tab.volTimer = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / dur);
      var v = from + (target - from) * k;
      if (kind === 'yt') ytSetOutVolume(v);
      else if (Tab.audio) Tab.audio.volume = v;
      if (k >= 1) clearInterval(Tab.volTimer);
    }, 28);
  }

  function playMusic() {
    /* 📱 v46 — 화면이 숨은 동안(연동 중)에는 이 기기에서 소리를 내지 않습니다 */
    if (Vis.syncedHidden) return;
    if (Tab.beatOn) { playBeat(); return; }
    if (Tab.yt.videoId) {
      var y = Tab.yt;
      if (y.error) return;
      y.pendingPlay = true;
      if (y.ready && y.player && y.player.playVideo) {
        y.pendingPlay = false;
        ytSetOutVolume(App.tabata.volume);
        ytSetMuted(!App.sound);
        try { y.player.playVideo(); y.calls.play++; } catch (e) {}
      } else {
        ytEnsurePlayer();
      }
      return;
    }
    if (!Tab.url) return;
    var a = ensureAudio();
    a.volume = App.tabata.volume;
    try {
      var p = a.play();
      if (p && p.catch) p.catch(function () {});
    } catch (e) {}
  }

  function stopMusic(rewind) {
    if (Tab.yt.videoId) {
      var y = Tab.yt;
      fadeVolume(1, 0);
      y.pendingPlay = false;
      if (y.ready && y.player && y.player.pauseVideo) { try { y.player.pauseVideo(); y.calls.pause++; } catch (e) {} }
      try { if (y.ready && y.player && y.player.getCurrentTime) y.time = Number(y.player.getCurrentTime()) || y.time; } catch (e) {}
      if (rewind) ytSeekTo(Tab.startAt || 0);
      return;
    }
    if (!Tab.audio) return;
    fadeVolume(1, 0);
    try { Tab.audio.pause(); } catch (e) {}
    if (rewind) { try { Tab.audio.currentTime = Tab.startAt || 0; } catch (e) {} }
  }

  function setMusicFile(file) {
    if (file) { addSongFile(file); return; }
    clearSong(false);
  }

  function setVolume(v) {
    App.tabata.volume = Math.max(0, Math.min(1, v));
    if (Tab.audio) Tab.audio.volume = App.tabata.volume;
    if (Tab.yt.videoId) ytSetOutVolume(App.tabata.volume);
    saveTabata();
    syncTabVolInputs();
  }

  /* =========================================================
   * 🔗 v41 — 유튜브 링크 재생 (YouTube IFrame Player API)
   *   · 링크를 적용할 때만 iframe_api 를 지연 로드 (안 쓰면 요청 0)
   *   · 작은 미리보기 플레이어(playsinline=1)로 재생 · 볼륨 · 시크 · 더킹
   * ======================================================= */
  var YT_EMBED_ERR = '외부 재생이 막힌 영상이라 다른 유튜브 링크나 MP3를 써 주세요';

  function ytStatus(msg, isErr) {
    if (!el.tabYtMsg) return;
    if (!msg) {
      el.tabYtMsg.hidden = true;
      el.tabYtMsg.textContent = '';
      el.tabYtMsg.classList.remove('err');
      return;
    }
    el.tabYtMsg.hidden = false;
    el.tabYtMsg.textContent = msg;
    el.tabYtMsg.classList.toggle('err', !!isErr);
  }

  function ytFlushApi() {
    var y = Tab.yt;
    if (!(window.YT && window.YT.Player)) return;
    y.apiLoading = false;
    var w = y.apiWaiters || [];
    y.apiWaiters = [];
    w.forEach(function (fn) { try { fn(null); } catch (e) {} });
  }

  function ytLoadApi(cb) {
    var y = Tab.yt;
    if (window.YT && window.YT.Player) { cb(null); return; }
    y.apiWaiters.push(cb);
    if (y.apiLoading) return;
    y.apiLoading = true;
    var prev = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = function () {
      if (typeof prev === 'function') { try { prev(); } catch (e) {} }
      ytFlushApi();
    };
    var failAll = function () {
      if (!y.apiLoading) return;
      y.apiLoading = false;
      var w = y.apiWaiters || [];
      y.apiWaiters = [];
      w.forEach(function (fn) { try { fn(new Error('yt api load failed')); } catch (e) {} });
    };
    var s = document.createElement('script');
    s.id = 'ytIframeApi';
    s.src = 'https://www.youtube.com/iframe_api';
    s.async = true;
    s.onerror = failAll;
    document.head.appendChild(s);
    var tries = 0;
    var iv = setInterval(function () {
      tries++;
      if (window.YT && window.YT.Player) { clearInterval(iv); ytFlushApi(); }
      else if (tries > 120) { clearInterval(iv); failAll(); }
    }, 100);
  }

  function ytDestroy() {
    var y = Tab.yt;
    try { if (y.player && y.player.destroy) y.player.destroy(); } catch (e) {}
    y.player = null;
    y.ready = false;
    y.creating = false;
    y.createdId = '';
    y.playerState = -1;
  }

  function ytEnsurePlayer() {
    var y = Tab.yt;
    if (!y.videoId || y.player || y.creating) return;
    y.creating = true;
    ytLoadApi(function (err) {
      if (err || !(window.YT && window.YT.Player)) {
        y.creating = false;
        ytFail('유튜브를 불러오지 못했어요 — 인터넷 연결을 확인하거나 MP3를 써 주세요');
        return;
      }
      if (!Tab.yt.videoId || Tab.yt.player) { Tab.yt.creating = false; return; }
      var mount = document.getElementById('tabYtMount');
      if (!mount) { Tab.yt.creating = false; return; }
      mount.innerHTML = '<div id="tabYtPlayer"></div>';
      var y2 = Tab.yt;
      y2.createdId = y2.videoId;
      try {
        y2.player = new YT.Player('tabYtPlayer', {
          videoId: y2.videoId,
          playerVars: {
            playsinline: 1, controls: 0, disablekb: 1, modestbranding: 1, rel: 0, fs: 0,
            iv_load_policy: 3, autoplay: 0, enablejsapi: 1, origin: window.location.origin
          },
          events: {
            onReady: function (ev) { ytOnReady(ev); },
            onStateChange: function (ev) { ytOnState(ev); },
            onError: function (ev) { ytOnError(ev); }
          }
        });
      } catch (e) {
        y2.creating = false;
        ytFail(YT_EMBED_ERR);
      }
    });
  }

  function ytOnReady() {
    var y = Tab.yt;
    y.creating = false;
    y.ready = true;
    if (!y.videoId) return;
    y.vol = App.tabata.volume;
    ytSetOutVolume(App.tabata.volume);
    ytSetMuted(!App.sound);
    if (y.createdId && y.videoId !== y.createdId) {
      try { y.player.cueVideoById({ videoId: y.videoId, startSeconds: Number(y.pendingSeek) || 0 }); y.calls.cue++; y.calls.lastCue = y.videoId; } catch (e) {}
    }
    var pos = (y.pendingSeek != null) ? Number(y.pendingSeek) : (Number(Tab.startAt) || 0);
    if (pos > 0 && y.player && y.player.seekTo) {
      try { y.player.seekTo(pos, true); y.calls.seek++; y.calls.lastSeek = Math.round(pos * 10) / 10; } catch (e) {}
      y.seekTarget = pos;
      y.seekAt = Date.now();
    }
    y.pendingSeek = null;
    var dur = 0;
    try { dur = Number(y.player.getDuration()) || 0; } catch (e) {}
    if (dur > 0.5) y.duration = dur;
    ytStatus(y.error || '', !!y.error);
    renderTabataSettings();
    renderMusicSeek();
    renderTabataLive();
    if (y.pendingPlay) {
      y.pendingPlay = false;
      try { y.player.playVideo(); y.calls.play++; } catch (e) {}
    }
  }

  function ytOnState(ev) {
    var y = Tab.yt;
    var st = ev && typeof ev.data === 'number' ? ev.data : -1;
    y.playerState = st;
    try {
      if (st === 1 || st === 2 || st === 0) {
        var t = Number(y.player.getCurrentTime());
        if (isFinite(t) && t >= 0) y.time = t;
      }
      if (st === 1) {
        var d = Number(y.player.getDuration());
        if (isFinite(d) && d > 0.5) y.duration = d;
      }
    } catch (e) {}
    if (st === 0 && Tab.running && !Tab.paused && App.view === 'tabata') {
      /* 끝나면 처음 위치로 돌아가 이어서 (타바타 배경음악은 계속 흘러야 함) */
      try {
        y.player.seekTo(Number(Tab.startAt) || 0, true);
        y.player.playVideo();
        y.calls.seek++; y.calls.lastSeek = Number(Tab.startAt) || 0;
        y.calls.play++;
      } catch (e) {}
    }
  }

  function ytOnError(ev) {
    var code = ev && Number(ev.data) ? Number(ev.data) : 0;
    ytFail(YT_EMBED_ERR, code);
  }

  function ytFail(msg, code) {
    var y = Tab.yt;
    y.error = msg || YT_EMBED_ERR;
    y.errorCode = code || y.errorCode || 0;
    y.pendingPlay = false;
    ytDestroy();
    var mount = document.getElementById('tabYtMount');
    if (mount) mount.innerHTML = '<div id="tabYtPlayer"></div>';
    ytStatus(y.error, true);
    toast('🔗 ' + y.error, 3800);
    renderTabataSettings();
  }

  function ytSeekTo(x) {
    var y = Tab.yt;
    x = Math.max(0, Number(x) || 0);
    y.time = x;
    y.seekTarget = x;
    y.seekAt = Date.now();
    if (y.ready && y.player && y.player.seekTo) {
      try { y.player.seekTo(x, true); y.calls.seek++; y.calls.lastSeek = Math.round(x * 10) / 10; } catch (e) {}
    } else {
      y.pendingSeek = x;
    }
  }

  function ytStopInternal(hard) {
    var y = Tab.yt;
    y.pendingPlay = false;
    try { if (y.ready && y.player && y.player.pauseVideo) { y.player.pauseVideo(); y.calls.pause++; } } catch (e) {}
    if (hard) {
      y.pendingSeek = null;
      y.seekTarget = null;
      y.duration = 0;
      y.time = 0;
      y.error = '';
      y.errorCode = 0;
      y.playerState = -1;
    } else {
      try { if (y.ready && y.player && y.player.getCurrentTime) y.time = Number(y.player.getCurrentTime()) || y.time; } catch (e) {}
    }
  }

  /* MP3 · 도장 공유 노래를 조용히 내립니다 (유튜브로 바꿀 때) */
  function mp3ClearRaw(stop) {
    if (stop && Tab.audio) { try { Tab.audio.pause(); } catch (e) {} }
    clearInterval(Tab.volTimer);
    if (Tab.url && Tab.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(Tab.url); } catch (e) {} }
    Tab.url = '';
    Tab.fileName = '';
    Tab.songId = '';
    Tab.songDuration = 0;
    /* 🎧 v42: 기본 비트도 함께 내립니다 (유튜브·도장 노래와 하나만) */
    Tab.beatOn = false;
    if (Tab.audio) { try { Tab.audio.removeAttribute('src'); Tab.audio.load(); } catch (e) {} }
  }

  /* 링크 적용 — id(11자) · startAt(시작 초) · align(달리는 중이면 지금 위치) */
  function applyYouTubeLink(id, opts) {
    opts = opts || {};
    var y = Tab.yt;
    id = C.normalizeYouTubeId(id);
    if (!id) return false;
    if (Tab.url || Tab.fileName || Tab.songId) mp3ClearRaw(true);
    var same = (y.videoId === id && !y.error);
    if (!same) {
      ytStopInternal(true);
      ytDestroy();
    } else {
      ytStopInternal(false);
    }
    y.videoId = id;
    y.error = '';
    y.errorCode = 0;
    if (!same) { y.duration = 0; y.time = 0; y.seekTarget = null; }
    var start = opts.startAt != null ? Math.max(0, Number(opts.startAt) || 0) : (same ? (Tab.startAt || 0) : 0);
    var align = opts.align != null ? Number(opts.align) : NaN;
    var pos = (isFinite(align) && align > 0) ? align : start;
    if (opts.keepStart !== true) Tab.startAt = start;
    if (!opts.remote) {
      Tab.ytSeek = { pos: 0, at: 0 };
      Tab.ytSeekAt = 0;
    }
    y.pendingSeek = pos > 0 ? pos : null;
    y.vol = App.tabata.volume;
    y.muted = !App.sound;
    if (opts.quiet) {
      ytStatus(y.error || '', !!y.error);
    } else {
      ytStatus('유튜브 영상을 불러오는 중…', false);
      if (el.tabYtUrl) el.tabYtUrl.value = 'https://youtu.be/' + id;
      toast('🔗 유튜브 링크를 연결했어요' + (start > 0 ? (' (' + fmtTime(start) + '부터)') : ''));
    }
    if (el.tabYtBox) el.tabYtBox.hidden = false;
    renderTabataSettings();
    renderMusicSeek();
    renderTabataLive();
    if (y.player && y.ready && !y.error) {
      try {
        if (!same) {
          y.pendingSeek = null;
          y.player.cueVideoById({ videoId: id, startSeconds: pos });
          y.calls.cue++; y.calls.lastCue = id;
          if (pos > 0) { y.seekTarget = pos; y.seekAt = Date.now(); }
        } else if (pos > 0) {
          ytSeekTo(pos);
          y.pendingSeek = null;
        }
        ytSetMuted(!App.sound);
        ytSetOutVolume(App.tabata.volume);
      } catch (e) {}
    } else {
      ytEnsurePlayer();
    }
    if (opts.play) {
      y.pendingPlay = true;
      playMusic();
    }
    if (!opts.quiet && !opts.remote) publishSoon();
    return true;
  }

  function applyYouTubeFromInput() {
    if (!el.tabYtUrl) return;
    var parsed = C.parseYouTubeUrl(el.tabYtUrl.value);
    if (!parsed) {
      ytStatus('유튜브 링크를 알아볼 수 없어요 — https://youtu.be/... 또는 youtube.com/watch?v=... 주소를 붙여넣어 주세요', true);
      toast('🔗 유튜브 링크를 확인해 주세요', 2600);
      try { el.tabYtUrl.focus(); } catch (e) {}
      return;
    }
    Sfx.tap();
    applyYouTubeLink(parsed.id, {
      startAt: parsed.start,
      play: !!(Tab.running && !Tab.paused && App.view === 'tabata')
    });
  }

  function clearYouTube(silent) {
    var y = Tab.yt;
    var had = !!y.videoId || !!y.player;
    if (!had) { renderTabataSettings(); return; }
    ytStopInternal(true);
    ytDestroy();
    y.videoId = '';
    y.error = '';
    y.errorCode = 0;
    y.duration = 0;
    y.time = 0;
    y.pendingSeek = null;
    y.seekTarget = null;
    y.pendingPlay = false;
    Tab.startAt = 0;
    Tab.ytSeek = { pos: 0, at: 0 };
    Tab.ytSeekAt = 0;
    if (el.tabYtUrl) el.tabYtUrl.value = '';
    ytStatus('');
    if (el.tabYtBox) el.tabYtBox.hidden = true;
    renderTabataSettings();
    renderMusicSeek();
    renderTabataLive();
    if (!silent) {
      if (had) toast('🔗 유튜브 링크를 해제했어요');
      publishSoon();
    }
  }

  /* 미리보기 접기/펼치기 — 접어도 iframe 은 살아 있어 소리가 끊기지 않습니다 */
  function setYtPreviewOpen(open) {
    if (!el.tabYtBox) return;
    el.tabYtBox.classList.toggle('collapsed', !open);
    if (el.tabYtToggle) {
      el.tabYtToggle.textContent = open ? '접기' : '펼치기';
      el.tabYtToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    Tab.ytPreviewOpen = !!open;
  }

  function renderYtUI() {
    var y = Tab.yt;
    if (el.tabYtClear) el.tabYtClear.disabled = !y.videoId;
    if (el.tabYtBox) {
      el.tabYtBox.hidden = !y.videoId;
      if (y.videoId) el.tabYtBox.classList.toggle('collapsed', !Tab.ytPreviewOpen);
    }
    if (el.tabYtToggle) {
      var open = !!Tab.ytPreviewOpen;
      el.tabYtToggle.textContent = open ? '접기' : '펼치기';
      el.tabYtToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    if (el.tabYtTitle && y.videoId) {
      el.tabYtTitle.textContent = y.error ? '🚫 재생 불가' : (y.ready ? '🎬 유튜브 재생 중' : '⏳ 유튜브 불러오는 중…');
    }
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

  /* 코치 목소리가 나는 동안 배경음악을 확 낮춥니다(0.12 = -18dB). 말이 끝나면 부드럽게 복귀. */
  var DUCK_LEVEL = 0.12;

  function duck() {
    clearTimeout(Tab.duckTimer);
    Tab.duckTok = (Tab.duckTok || 0) + 1;
    fadeVolume(DUCK_LEVEL, 110);
  }

  function restoreMusic() {
    var tok = Tab.duckTok || 0;
    clearTimeout(Tab.duckTimer);
    /* 더 새로운 멘트가 이미 시작됐으면(토큰이 바뀌었으면) 음량을 되돌리지 않습니다 */
    Tab.duckTimer = setTimeout(function () {
      if (tok === (Tab.duckTok || 0)) fadeVolume(1, 240);
    }, 150);
  }

  /* ---------- 영어 코치 (미리 받아 둔 목소리 → 없으면 TTS) + 음악 더킹 ---------- */
  /* audio/<이름>.mp3 — 띵 소리와 같은 순간에 0ms로 시작하는 코치 목소리 */
  /* 운동→휴식에는 "Stop!" 멘트가 없으므로 stop.wav 는 미리 받지 않습니다 */
  var VOICE_CLIPS = ['ready', '5', '4', '3', '2', '1', 'start', 'rest', 'done', 'halfway', 'complete'];

  function preloadVoice() {
    if (!App.sound || !Sfx.loadClips) return;
    Sfx.loadClips(VOICE_CLIPS);
  }

  var Voice = { busyUntil: 0, timer: 0, cur: null };

  function voiceClear() {
    clearTimeout(Voice.timer);
    Voice.timer = 0;
    if (Voice.cur && Voice.cur.stop) { try { Voice.cur.stop(); } catch (e) {} }
    Voice.cur = null;
    Voice.busyUntil = 0;
  }

  function startVoiceClip(clip) {
    var play = Sfx.playClip(clip);
    if (!play) return false;
    var ms = Math.max(120, Math.round(play.duration * 1000));
    Voice.cur = play;
    Voice.busyUntil = Date.now() + ms;
    duck();
    play.onended(function () {
      if (Voice.cur === play) { Voice.cur = null; Voice.busyUntil = 0; }
      restoreMusic();
    });
    /* onended가 안 와도 음악은 돌아오게 (안전장치) */
    clearTimeout(Tab.speakTimer);
    Tab.speakTimer = setTimeout(restoreMusic, ms + 220);
    return true;
  }

  /* 앞말이 거의 끝나가면(0.7초 안) 살짝 기다렸다가 말하고, 아니면 새 말로 바꿉니다.
     마지막 "Done!" 뒤에 "Workout complete! Great job!"이 겹치지 않게 합니다. */
  function playVoiceClip(clip) {
    var wait = Voice.busyUntil - Date.now();
    if (wait > 700) { voiceClear(); wait = 0; }
    if (wait > 40) {
      clearTimeout(Voice.timer);
      var at = Voice.busyUntil;
      Voice.timer = setTimeout(function () {
        if (Voice.busyUntil > at + 30) return;
        startVoiceClip(clip);
      }, wait + 10);
      return;
    }
    startVoiceClip(clip);
  }

  /* 미리 받아 둔 클립이 있으면 그것으로, 없으면 브라우저 TTS로 읽습니다. */
  function speak(text, clip) {
    if (!text) return;
    Tab.spoken.push(text);
    if (Tab.spoken.length > 40) Tab.spoken.shift();
    Tab.last = { text: text, lang: 'en-US' };
    if (!App.sound) return;
    if (clip && Sfx.hasClip(clip)) { playVoiceClip(clip); return; }
    if (clip && Sfx.loadClips) Sfx.loadClips([clip]);
    synthSpeak(text);
  }

  /* 예비: 브라우저 TTS (클립을 못 받았을 때만) */
  function synthSpeak(text) {
    var synth = window.speechSynthesis;
    if (!synth) return;
    var u;
    try { u = new SpeechSynthesisUtterance(text); } catch (e) { return; }
    u.lang = 'en-US';
    /* 숫자·짧은 멘트는 조금 빠르게 — 화면 초보다 늦게 끝나지 않도록 */
    u.rate = text.length <= 6 ? 1.15 : 1.02;
    u.pitch = 1;
    u.volume = 1;
    var v = pickVoice();
    if (v) { try { u.voice = v; } catch (e) {} }
    u.onstart = duck;
    u.onend = restoreMusic;
    u.onerror = restoreMusic;
    /* 밀려 있던 앞 멘트를 지워, 말이 화면보다 1초 이상 늦게 따라가는 일을 막습니다 */
    var queued = !!(synth.speaking || synth.pending);
    try { synth.cancel(); } catch (e) {}
    duck();
    var go = function () { try { synth.speak(u); } catch (e) { restoreMusic(); } };
    /* Chrome은 cancel() 직후 같은 호출에서 speak() 하면 멘트를 건너뛰는 경우가 있어 한 박자 쉬어 갑니다 */
    if (queued) setTimeout(go, 0); else go();
    /* onend가 안 와도 음악은 돌아오게 (안전장치) */
    clearTimeout(Tab.speakTimer);
    Tab.speakTimer = setTimeout(restoreMusic, Math.max(880, 320 + text.length * 90));
  }

  function fireCue(c) {
    if (c.sfx === 'ready') Sfx.tabataReady();
    else if (c.sfx === 'tick') Sfx.tabataTick();
    else if (c.sfx === 'workStart') Sfx.tabataWork();
    else if (c.sfx === 'workEnd') Sfx.tabataStop();
    else if (c.sfx === 'restStart') Sfx.tabataRest();
    else if (c.sfx === 'finish') Sfx.tabataFinish();
    else if (c.sfx === 'complete') Sfx.fanfare();
    /* 띵 소리와 같은 호출에서 목소리도 출발 → 화면 숫자까지 같은 프레임에 맞습니다 */
    if (c.text) speak(c.text, c.clip);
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
    preloadVoice();
    if (Tab.paused) {
      Tab.paused = false;
      Tab.startedAt = Date.now() - Tab.elapsed * 1000;
      playMusic();
      loopTabata();
      renderTabataDisplay();
      Tab.cfgOpen = null;
      applyTabataChrome();
      publishSoon();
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
    publishSoon();
  }

  function tabataPause() {
    if (!Tab.running || Tab.paused) return;
    Tab.elapsed = Math.min(Tab.timeline.total, (Date.now() - Tab.startedAt) / 1000);
    Tab.paused = true;
    cancelAnimationFrame(Tab.raf);
    stopMusic(false);
    voiceClear();
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    restoreMusic();
    renderTabataDisplay();
    Tab.cfgOpen = null;
    applyTabataChrome();
    publishSoon();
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
    voiceClear();
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    stopMusic(true);
    tabataPrepare();
    renderTabataDisplay();
    Tab.cfgOpen = null;
    applyTabataChrome();
    publishSoon();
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
    publishSoon();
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

  /* =========================================================
   * 📱 v46 — 화면이 숨겨졌다 돌아올 때 (폰 홈·카메라·다른 앱)
   *   · 폰↔PC 연동 중: 교실 PC/TV 는 '절대' 멈추지 않습니다 (일시정지 발행 금지).
   *     숨은 동안 이 기기만 소리·그리기를 멈추고, 돌아오면 벽시계(startedAt)로
   *     지나간 시간을 따라잡습니다 — 방에는 아무것도 보내지 않습니다.
   *   · 단독(연동 없음): 예전처럼 이 기기의 타이머를 일시정지합니다.
   * ======================================================= */
  var Vis = { syncedHidden: false };

  function hiddenWhileSynced() {
    Vis.syncedHidden = true;
    if (Tab.running) {
      /* 이 기기 소리만 잠깐 끕니다 — Tab.running·Tab.paused·방 상태는 그대로 */
      cancelAnimationFrame(Tab.raf);
      clearTimeout(Tab.speakTimer);
      clearTimeout(Tab.duckTimer);
      voiceClear();
      try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
      stopMusic(false);
    }
    if (Timer.running) cancelAnimationFrame(Timer.raf);
    /* Wg.timer 는 endsAt 기준이라 숨은 동안에도 시간이 그대로 흐릅니다 — 일시정지하지 않습니다 */
  }

  function visibleWhileSynced() {
    Vis.syncedHidden = false;
    /* 방에서 받은 running/paused 는 건드리지 않고, 이 기기 화면만 지금 시각으로 맞춥니다 */
    if (Tab.running && !Tab.paused) tabataCatchUpLocal();
    else if (Tab.running || Tab.paused || Tab.done) renderTabataDisplay();
    if (Timer.running) timerCatchUpLocal();
    wordBgmSync();
  }

  /* 숨은 동안 흐른 시간만큼 다시 맞추고 이어서 그립니다 (일시정지 발행 없음) */
  function tabataCatchUpLocal() {
    if (!Tab.timeline) { renderTabataDisplay(); return; }
    var total = Tab.timeline.total || 0;
    var at = Tab.startedAt ? (Date.now() - Tab.startedAt) / 1000 : Tab.elapsed;
    if (!isFinite(at)) at = Tab.elapsed;
    at = Math.max(0, Math.min(total, at));
    Tab.elapsed = at;
    /* 숨은 동안 지나간 구령은 다시 울리지 않고 건너뜁니다 */
    Tab.cueIdx = 0;
    while (Tab.cueIdx < Tab.cues.length && Tab.cues[Tab.cueIdx].at <= at - 0.001) Tab.cueIdx++;
    if (at >= total) { tabataFinishLocal(); return; }
    playMusic();
    loopTabata();
    renderTabataDisplay();
  }

  /* 다 끝난 뒤에 돌아왔을 때 — 방에는 알리지 않고 이 기기 화면만 완료로 */
  function tabataFinishLocal() {
    Tab.elapsed = Tab.timeline ? Tab.timeline.total : Tab.elapsed;
    Tab.cueIdx = Tab.cues.length;
    Tab.done = true;
    Tab.running = false;
    Tab.paused = false;
    cancelAnimationFrame(Tab.raf);
    clearTimeout(Tab.speakTimer);
    clearTimeout(Tab.duckTimer);
    voiceClear();
    stopMusic(false);
    renderTabataDisplay();
    Tab.cfgOpen = null;
    applyTabataChrome();
  }

  /* 서킷 타이머도 벽시계(endAt)로 지나간 구간을 건너뛰며 따라잡습니다 */
  function timerCatchUpLocal() {
    var guard = 0;
    while (Timer.running && !Timer.paused && Timer.endAt - Date.now() <= 0 && guard++ < 600) {
      var over = Date.now() - Timer.endAt;
      /* 오래 지나간 구간은 소리를 몰아서 내지 않고 조용히 넘깁니다 */
      Timer.quiet = over > 1200;
      advanceStation();
      if (!Timer.running) { Timer.quiet = false; return; }
      if (over > 0) Timer.endAt -= over;
    }
    Timer.quiet = false;
    if (!Timer.running) return;
    renderTimerBar();
    loopTimer();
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
    publishSoon();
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
    if (el.tabSongLabel) {
      el.tabSongLabel.textContent = Tab.yt.videoId
        ? (Tab.yt.error ? '🔗 유튜브 재생 불가' : '🔗 유튜브 재생 중')
        : (Tab.beatOn
          ? '노래 고르기'
          : (Tab.fileName
            ? C.songTitle(Tab.fileName, Tab.songDuration || musicDuration())
            : '노래 고르기'));
    }
    if (el.tabMusicBtn) {
      el.tabMusicBtn.title = Tab.yt.videoId
        ? '유튜브 링크로 재생 중 — 눌러서 도장 노래 목록 보기'
        : (Tab.beatOn
          ? ('지금 기본 비트: ' + C.beatTitle(beatState().idx) + ' — 눌러서 우리 도장 노래 목록 보기')
          : (Tab.fileName
            ? ('지금 노래: ' + C.songTitle(Tab.fileName, Tab.songDuration || musicDuration()) + ' — 눌러서 바꾸기')
            : '우리 도장 노래 목록에서 고르기'));
    }
    el.tabMusicClear.disabled = !(Tab.fileName || Tab.beatOn);
    el.tabVol.value = String(Math.round(App.tabata.volume * 100));
    renderBeatUI();
    renderYtUI();
    renderLapsChips();
    renderMusicSeek();
    syncTabVolInputs();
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
    renderTabataLive();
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
    publishSoon();
    if (silent) return;
    Sfx.tap();
    toast(next === 'stations'
      ? '🚩 구역별 전체 — 1번부터 모든 고깔을 한눈에'
      : '👤 다같이 — 지금 동작만 크게');
  }

  /* 구역 카드 한 장 (번호 배지 + 그림 + 이름 + 목표) */
  function stationCardHTML(ex, i) {
    var rope = isRopeExercise(ex);
    var src = rope ? '' : artSrcOf(ex.id);
    var art = rope
      ? '<span class="st-bigword" style="--n:' + wordEm(ex.name) + '">' + esc(ex.name) + '</span>'
      : (src
        ? '<img src="' + src + '"' + frameAttr(ex.id) + ' alt="' + esc(ex.name) + '" width="512" height="512" decoding="async" draggable="false">'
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
      var tsrc = rope ? '' : artSrcOf(ex.id);
      el.tabExArt.innerHTML = rope
        ? '<span class="tab-ex-word" style="--n:' + wordEm(ex.name) + '">' + esc(ex.name) + '</span>'
        : (tsrc
          ? '<img src="' + tsrc + '"' + frameAttr(ex.id) + ' alt="' + esc(ex.name) + '" width="512" height="512" decoding="async" draggable="false">'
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
    publishSoon();
    toast('🔥 ' + queue.length + '개 동작 연결 완료', 2600);
  }

  function clearTabataQueue(silent) {
    App.tabataQueue = [];
    Tab.uiQueueIdx = -1;
    Tab.stationsSig = '';
    renderTabataQueue();
    renderLapsChips();
    renderTabataDisplay();
    publishSoon();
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
    /* 준비 첫 1초는 숫자 대신 READY — 1초 뒤부터 5·4·3·2·1 */
    var readyWord = !!st.readyBanner;
    var countTxt = readyWord ? 'READY' : String(st.count);
    if (el.tabCount.textContent !== countTxt) el.tabCount.textContent = countTxt;
    if (el.tabCount.classList.contains('ready-word') !== readyWord) {
      el.tabCount.classList.toggle('ready-word', readyWord);
    }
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
    renderTabataLive();
  }

  /* =========================================================
   * 📡 폰 ↔ PC(TV) 연동 · 🎵 우리 도장 노래 목록
   *   · 같은 방 번호(dojangs/cp_0000)를 보는 기기끼리 화면·카드·타바타를 함께 맞춥니다.
   *   · 노래는 이 기기 IndexedDB(cp_songs_db)에 저장하고, 연동 중이면 방에도 올립니다.
   * ======================================================= */
  var SYNC_KEYS = { room: 'cp_sync_room_v1', sender: 'cp_sync_sender_v1' };
  var FB_SDK = [
    'https://www.gstatic.com/firebasejs/9.23.0/firebase-app-compat.js',
    'https://www.gstatic.com/firebasejs/9.23.0/firebase-database-compat.js'
  ];

  var Sync = {
    room: '', connected: false, online: false, loading: false,
    senderId: '', db: null, stateRef: null, metaRef: null, offset: 0,
    lastRemoteAt: 0, lastKey: '', applying: false, timer: 0,
    /* v39: 이 기기의 단조 증가 스냅샷 번호 · 마지막 로컬 조작 시각(서버 기준 ms) */
    seq: 0, lastLocalAt: 0,
    /* v40: 원격 효과음 — 연결한 시각(서버 기준 ms). 이보다 오래된 스냅샷(최초 입장·옛 상태)은 조용히 건너뜁니다 */
    sfxArmedAt: 0, sfxToken: 0,
    songs: [],        /* 방(songmeta)의 노래 목록 */
    local: [],        /* 이 기기(IndexedDB)의 노래 */
    idbPromise: null
  };

  function syncServerNow() { return Date.now() + (Sync.offset || 0); }

  /* v39: 이 기기에서 조작한 시각을 기록 — 이보다 먼저 만들어진 원격 스냅샷은 적용하지 않습니다 */
  function markLocalAction() {
    var now = syncServerNow();
    if (now > (Sync.lastLocalAt || 0)) Sync.lastLocalAt = now;
    return now;
  }
  /* v39: 화면·모드·도구를 옮긴 시각 (내비게이션 보호) */
  function markNav() {
    var now = markLocalAction();
    App.viewAt = now;
    return now;
  }

  function readSyncSaved() {
    var room = C.SYNC.DEFAULT_ROOM, on = false;
    try {
      var o = JSON.parse(safeGet(SYNC_KEYS.room) || '{}') || {};
      if (o && o.room) room = C.normalizeRoomCode(o.room);
      on = !!(o && o.on);
    } catch (e) {}
    return { room: room, on: on };
  }
  function saveSyncSaved(room, on) {
    safeSet(SYNC_KEYS.room, JSON.stringify({ room: C.normalizeRoomCode(room), on: !!on }));
  }
  function syncSender() {
    var id = safeGet(SYNC_KEYS.sender);
    if (!id || !/^d[0-9a-z]{6,}$/.test(id)) {
      id = 'd' + Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
      safeSet(SYNC_KEYS.sender, id);
    }
    return id;
  }

  /* ---------- 상단 📡 알약 · 연동 모달 ---------- */
  function syncPill() {
    if (!el.syncPill) return;
    var txt = Sync.loading ? '⏳ 연결 중' : (Sync.connected ? '🟢 ' + Sync.room : '⚪ 단독');
    if (el.syncPill.textContent !== txt) el.syncPill.textContent = txt;
    if (el.syncBtn) {
      el.syncBtn.classList.toggle('on', !!Sync.connected);
      el.syncBtn.classList.toggle('wait', !!Sync.loading && !Sync.connected);
      el.syncBtn.title = Sync.connected
        ? ('TV/폰 연동 — ' + Sync.room + ' 방에 연결됨 (눌러서 바꾸기)')
        : 'TV/폰 연동 — 같은 방 번호로 폰과 PC를 잇기';
    }
  }

  function syncStatus(msg, cls) {
    if (!el.syncStatus) return;
    el.syncStatus.textContent = msg;
    el.syncStatus.className = 'sync-status' + (cls ? ' ' + cls : '');
  }

  function syncModalUI() {
    var on = !!Sync.connected;
    syncStatus(
      Sync.loading ? '⏳ 연결하는 중…'
        : (on ? ('🟢 ' + Sync.room + ' 방에 연결됨 — 폰에서 뽑고 시작한 게 이 화면에 그대로 떠요.')
          : '⚪ 아직 연결 안 됨 — 이 기기에서만 써요.'),
      on ? 'on' : ''
    );
    if (el.syncConnect) el.syncConnect.disabled = !!Sync.loading;
    if (el.syncDisconnect) el.syncDisconnect.disabled = !on;
    if (el.syncRoom && document.activeElement !== el.syncRoom) {
      var want = on ? Sync.room : (readSyncSaved().room || C.SYNC.DEFAULT_ROOM);
      if (el.syncRoom.value !== want) el.syncRoom.value = want;
    }
  }

  function openSync() {
    if (el.syncRoom && !el.syncRoom.value) el.syncRoom.value = readSyncSaved().room || C.SYNC.DEFAULT_ROOM;
    syncModalUI();
    cpDisarmExit();
    el.syncModal.classList.add('show');
    pushAux();
    setTimeout(function () { try { el.syncRoom.focus(); el.syncRoom.select(); } catch (e) {} }, 60);
  }

  /* ---------- 모달 뒤로가기 ---------- */
  function pushAux() {
    try {
      cpDisarmExit();
      var st = navState(App.view);
      st.md = 1;
      st.d = stateDepth() + 1;
      history.pushState(st, '');
    } catch (e) {}
  }
  function auxModal(id) {
    if (id === 'sync') return el.syncModal;
    if (id === 'song') return el.songModal;
    if (id === 'snd') return el.sndModal;
    if (id === 'drawcfg') return el.drawCfgModal;
    return null;
  }
  function closeAux(id, fromHistory) {
    var m = auxModal(id);
    if (!m || !m.classList.contains('show')) return;
    m.classList.remove('show');
    if (!fromHistory) {
      try {
        if (history.state && history.state.md) {
          Nav.skipNext = true;
          history.back();
        }
      } catch (e) { Nav.skipNext = false; }
    }
  }
  function closeAuxFromHistory() {
    ['sync', 'song', 'snd', 'drawcfg'].forEach(function (id) {
      var m = auxModal(id);
      if (m && m.classList.contains('show')) m.classList.remove('show');
    });
    if (el.drawCfgBtn) el.drawCfgBtn.setAttribute('aria-expanded', 'false');
  }

  /* =========================================================
   * 🔊 소리 설정 팝업 (v37) — 스마트킥과 같은 모양의 팝업
   *   · 🔔 효과음  : ON/OFF + 볼륨 슬라이더(Sfx 마스터 게인에 곱해집니다)
   *   · 🎵 배경음악 : ON/OFF + 볼륨 슬라이더(단어 게임에서만 흐릅니다) + 지금 곡/다른 곡
   *   · 설정은 cp_settings_v1(localStorage)에 저장 → 게임 중·재접속에도 그대로
   * ======================================================= */
  function sndPct(v) {
    return Math.round(Math.min(1, Math.max(0, num(v, 0))) * 100);
  }

  /* ---------- 🎵 모드별 최적 볼륨 (v37.1) ----------
   * \"각 항목별로 들어가면 자동으로 최적의 볼륨\" · \"취향이 있으니 최대까지\"
   *   · 몸으로 말해요   40%  → 신나는 퀴즈쇼 분위기
   *   · 단어 맞추기 25% · 스무고개 25% → 사범님 힌트·아이들 목소리가 묻히지 않게 은은하게
   *   · 게임 안에서 슬라이더를 직접 움직이면 그 모드만 내 취향으로 기억합니다
   *     (localStorage: cp_bgm_vol_charades · cp_bgm_vol_guess · cp_bgm_vol_quiz)
   *   · 한 번도 만진 적 없는 모드는 들어갈 때마다 위 기본값이 자동으로 들어갑니다.
   */
  var BGM_MODE_DEFAULT = { charades: 0.40, guess: 0.25, quiz: 0.25 };
  var BGM_MODE_LABEL = { charades: '🤸 몸으로 말해요', guess: '🔤 단어 맞추기', quiz: '❓ 스무고개' };

  function bgmModeKey(mode) { return 'cp_bgm_vol_' + mode; }

  /* 지금 화면이 단어 게임 '플레이' 중이면 그 모드, 아니면 '' */
  function bgmScreenMode() {
    if (Wg.screen === 'charade') return 'charades';
    if (Wg.screen === 'quiz') return 'quiz';
    if (Wg.screen === 'guess') return 'guess';
    return '';
  }
  function bgmActiveMode() {
    if (App.view !== 'dice' || App.tool !== 'word' || document.hidden) return '';
    return bgmScreenMode();
  }
  /* 이 모드에 실제로 적용할 볼륨 — 내가 맞춘 적 있으면 그 값, 없으면 최적 기본값 */
  function bgmModeVolume(mode) {
    if (!mode) return Math.min(1, Math.max(0, num(App.bgmVolume, 0.25)));
    var raw = safeGet(bgmModeKey(mode));
    if (raw !== null && raw !== '' && isFinite(Number(raw))) {
      return Math.min(1, Math.max(0, Number(raw)));
    }
    return BGM_MODE_DEFAULT[mode] == null ? 0.25 : BGM_MODE_DEFAULT[mode];
  }
  function bgmHasCustom(mode) {
    if (!mode) return false;
    var raw = safeGet(bgmModeKey(mode));
    return !!(raw !== null && raw !== '' && isFinite(Number(raw)));
  }
  function bgmSaveModeVolume(mode, v) {
    if (!mode) return;
    safeSet(bgmModeKey(mode), String(Math.min(1, Math.max(0, v))));
  }
  function bgmClearModeVolume(mode) {
    if (!mode) return;
    try { localStorage.removeItem(bgmModeKey(mode)); } catch (e) {}
  }

  function sndRender() {
    if (!el.sndModal) return;
    var sfxOn = !!App.sound;
    var bgmOn = !!App.bgmOn;

    if (el.sndSfxSw) {
      el.sndSfxSw.classList.toggle('on', sfxOn);
      el.sndSfxSw.setAttribute('aria-checked', sfxOn ? 'true' : 'false');
    }
    if (el.sndSfxRow) el.sndSfxRow.classList.toggle('off', !sfxOn);
    if (el.sndSfxVol) el.sndSfxVol.value = String(sndPct(App.sfxVolume));
    if (el.sndSfxVal) el.sndSfxVal.textContent = sndPct(App.sfxVolume) + '%';

    if (el.sndBgmSw) {
      el.sndBgmSw.classList.toggle('on', bgmOn);
      el.sndBgmSw.setAttribute('aria-checked', bgmOn ? 'true' : 'false');
    }
    if (el.sndBgmRow) el.sndBgmRow.classList.toggle('off', !bgmOn);
    if (el.sndBgmVol) el.sndBgmVol.value = String(sndPct(App.bgmVolume));
    if (el.sndBgmVal) el.sndBgmVal.textContent = sndPct(App.bgmVolume) + '%';

    /* 지금 이 팝업이 어느 모드의 볼륨을 만지고 있는지 */
    var mode = bgmActiveMode();
    if (el.sndBgmModeTxt) {
      if (mode) {
        var custom = bgmHasCustom(mode);
        el.sndBgmModeTxt.innerHTML = '🎮 지금 <b>' + BGM_MODE_LABEL[mode] + '</b> — ' +
          (custom ? '내가 맞춘 <b>' + sndPct(App.bgmVolume) + '%</b>' : '최적 기본 <b>' + sndPct(BGM_MODE_DEFAULT[mode]) + '%</b>');
      } else {
        el.sndBgmModeTxt.innerHTML = '🎮 게임을 시작하면 모드별 <b>최적 볼륨</b>이 자동으로 맞춰져요' +
          ' <span style="color:#94a3b8">(몸으로 말해요 40% · 단어 맞추기·스무고개 25%)</span>';
      }
    }
    if (el.sndBgmReset) {
      el.sndBgmReset.disabled = false;
      el.sndBgmReset.title = mode
        ? (BGM_MODE_LABEL[mode] + ' 최적 ' + sndPct(BGM_MODE_DEFAULT[mode]) + '% · 효과음 100%로 되돌리기')
        : '효과음 100% · 배경음악 25%로 되돌리기';
    }

    if (el.sndBgmTrack) {
      el.sndBgmTrack.textContent = (typeof Bgm !== 'undefined' && Bgm.trackNo())
        ? (Bgm.trackName() + ' (' + Bgm.trackNo() + '/' + Bgm.state().trackCount + ')')
        : '— 3곡 중 1곡';
    }
  }

  function openSnd() {
    Sfx.unlock();
    sndRender();
    cpDisarmExit();
    el.sndModal.classList.add('show');
    pushAux();
  }
  function closeSnd(fromHistory) { closeAux('snd', fromHistory); }

  /* 검증용 — 소리 설정·배경음악 상태 */
  function sndState() {
    var mode = bgmActiveMode();
    var mi = Sfx.masterInfo ? Sfx.masterInfo() : {};
    return {
      open: !!(el.sndModal && el.sndModal.classList.contains('show')),
      sfxOn: !!App.sound,
      sfxVolume: App.sfxVolume,
      sfxGain: mi.effectiveGain,
      sfxLiveGain: mi.liveGain,
      bgmOn: !!App.bgmOn,
      bgmVolume: App.bgmVolume,
      bgmMode: mode,
      bgmModeDefault: mode ? BGM_MODE_DEFAULT[mode] : null,
      bgmCustom: mode ? bgmHasCustom(mode) : false,
      applied: App.bgmModeApplied || '',
      bgm: (typeof Bgm !== 'undefined') ? Bgm.state() : null
    };
  }

  /* ---------- Firebase SDK (처음 연결할 때만 받아옵니다) ---------- */
  function loadScript(src, cb) {
    var s = document.createElement('script');
    var done = false;
    var fin = function (err) { if (done) return; done = true; cb(err); };
    s.src = src;
    s.async = true;
    s.onload = function () { fin(null); };
    s.onerror = function () { fin(new Error('sdk load failed')); };
    document.head.appendChild(s);
    setTimeout(function () { fin(new Error('sdk load timeout')); }, 15000);
  }
  function loadFirebase(cb) {
    if (window.firebase && window.firebase.database) return cb(null);
    loadScript(FB_SDK[0], function (e1) {
      if (e1) return cb(e1);
      if (window.firebase && window.firebase.database) return cb(null);
      loadScript(FB_SDK[1], function (e2) {
        if (e2) return cb(e2);
        if (!window.firebase || !window.firebase.database) return cb(new Error('sdk missing'));
        cb(null);
      });
    });
  }
  function firebaseApp() {
    var app = null;
    (window.firebase.apps || []).forEach(function (a) { if (a && a.name === 'circuitpick') app = a; });
    if (!app) app = window.firebase.initializeApp({ databaseURL: C.SYNC.DB_URL, projectId: C.SYNC.PROJECT }, 'circuitpick');
    return app;
  }

  /* ---------- 연결 · 끊기 ---------- */
  function syncTeardown(keepRoom) {
    try { if (Sync.stateRef) Sync.stateRef.off(); } catch (e) {}
    try { if (Sync.metaRef) Sync.metaRef.off(); } catch (e) {}
    Sync.stateRef = null;
    Sync.metaRef = null;
    Sync.connected = false;
    Sync.songs = [];
    Sync.lastRemoteAt = 0;
    Sync.lastKey = '';
    Sync.lastLocalAt = 0;
    Sync.seq = 0;
    Sync.sfxArmedAt = 0;
    Sync.sfxToken++;
    Sync.applying = false;
    clearTimeout(Sync.timer);
    if (!keepRoom) Sync.room = '';
  }

  function syncConnect(rawRoom, auto) {
    /* v40: 방 입장 버튼 클릭(사용자 제스처) 안에서 PC 브라우저의 오디오 잠금을 확실히 풉니다 */
    try { Sfx.unlock(); } catch (e) {}
    var room = C.normalizeRoomCode(rawRoom == null ? '' : rawRoom);
    if (!String(rawRoom == null ? '' : rawRoom).replace(/[^0-9]/g, '')) {
      syncStatus('⚠ 방 번호 4자리를 넣어 주세요', 'err');
      toast('방 번호 4자리를 넣어 주세요');
      return;
    }
    if (Sync.connected && Sync.room === room) { syncModalUI(); return; }
    if (Sync.loading) return;
    syncTeardown();
    Sync.room = room;
    Sync.loading = true;
    syncPill();
    syncStatus('⏳ ' + room + ' 방에 연결하는 중…');
    loadFirebase(function (err) {
      if (err) {
        Sync.loading = false;
        Sync.room = '';
        syncPill();
        syncStatus('⚠ 연결하지 못했어요 — 인터넷을 확인하고 다시 눌러 주세요', 'err');
        /* 앱을 열 때 자동으로 다시 연결하려던 것이면 조용히 단독으로 돌아갑니다 */
        if (!auto) toast('📡 연동 실패 — 인터넷 연결을 확인해 주세요', 3000);
        return;
      }
      try {
        var app = firebaseApp();
        Sync.db = app.database();
        Sync.db.ref('.info/serverTimeOffset').on('value', function (s) { Sync.offset = num(s.val(), 0); });
        Sync.db.ref('.info/connected').on('value', function (s) { Sync.online = !!s.val(); });
        var stateRef = Sync.db.ref(C.syncStatePath(room));
        var metaRef = Sync.db.ref(C.syncSongMetaPath(room));
        stateRef.once('value').then(function (snap) {
          Sync.loading = false;
          var st = snap && snap.val();
          Sync.stateRef = stateRef;
          Sync.metaRef = metaRef;
          Sync.connected = true;
          saveSyncSaved(room, true);
          /* 연결 뒤에 뽑은 것만 이 화면에서 연출합니다 */
          Draw.armedAt = syncServerNow();
          Draw.lastEvAt = 0;
          Dodge.armedAt = syncServerNow();
          Dodge.lastEvAt = 0;
          /* v40: 이 시각 이후에 만들어진 원격 변화만 수신 기기에서 효과음으로 재생 (최초 입장 스냅샷은 조용히) */
          Sync.sfxArmedAt = syncServerNow();
          Sync.sfxToken++;
          /* v39: 새 연결에서는 방의 기존 화면을 일단 그대로 따라갑니다 (내 화면 시각을 0으로) */
          Sync.lastRemoteAt = 0;
          Sync.lastLocalAt = 0;
          Sync.lastKey = '';
          if (st && C.shouldApplyRemote(st, Sync.senderId, 0)) {
            App.viewAt = 0;
            applyRemoteState(st);
          } else publishNow();
          stateRef.on('value', function (s2) { applyRemoteState(s2.val()); }, function () {});
          metaRef.on('value', function (s3) { applyRemoteSongMeta(s3.val()); }, function () {});
          syncPill();
          syncModalUI();
          renderSongList();
          syncStatus('🟢 ' + room + ' 방에 연결됨 — 폰에서 뽑고 시작한 게 이 화면에 그대로 떠요.', 'on');
          toast('🟢 ' + room + ' 방 연결', 2000);
        }).catch(function () {
          Sync.loading = false;
          syncTeardown();
          syncPill();
          syncStatus('⚠ ' + room + ' 방에 들어가지 못했어요 — 방 번호를 확인해 주세요', 'err');
        });
      } catch (e) {
        Sync.loading = false;
        syncTeardown();
        syncPill();
        syncStatus('⚠ 연결하지 못했어요 — 잠시 뒤 다시 눌러 주세요', 'err');
      }
    });
  }

  function syncDisconnect() {
    syncTeardown();
    saveSyncSaved(readSyncSaved().room, false);
    syncPill();
    syncModalUI();
    renderSongList();
    syncStatus('🔌 연결을 끊었어요 — 이 기기에서만 써요.', '');
    toast('🔌 연동을 끊었어요');
  }

  /* ---------- 보내기 ---------- */
  function syncSnapshot() {
    var t = App.tabata;
    var elapsed = Tab.elapsed;
    if (Tab.running && !Tab.paused && Tab.startedAt) elapsed = (Date.now() - Tab.startedAt) / 1000;
    /* v77: 같은 밀리초에 연속 발행(빠르게 연달아 뒤집기 등)해도 updatedAt 이 겹쳐
       수신 기기가 한 장을 놓치지 않도록, 이 기기의 발행 시각은 항상 1ms 이상 증가하게 */
    var sentAt = syncServerNow();
    if (sentAt <= (Sync.lastSentAt || 0)) sentAt = (Sync.lastSentAt || 0) + 1;
    Sync.lastSentAt = sentAt;
    return C.buildSyncState({
      view: App.view,
      mode: App.mode === 'tabata' ? (App.tabataReturnMode || 'circuit') : App.mode,
      count: App.count,
      difficulty: App.difficulty,
      /* Patch 1.0.78: '카드 뽑기 시작!' 을 누른 0ms 에 섞기(shuffling) 스냅샷을 보내 — TV/PC도 바로 같은 타이밍에 섞기 시작 */
      cards: (App.phase === 'dealt' || App.phase === 'dealing' || App.phase === 'shuffling') ? App.cards : [],
      drawPhase: App.phase === 'shuffling' ? 'shuffling' : (App.phase === 'dealing' ? 'dealing' : 'dealt'),
      queue: App.tabataQueue,
      tabata: {
        workout: t.workout, rest: t.rest, rounds: t.rounds, display: t.display,
        running: Tab.running, paused: Tab.paused, done: Tab.done,
        elapsed: elapsed, songId: Tab.songId || '', offset: Tab.startAt || 0,
        /* 🔗 v41: 유튜브 영상 id + 마지막 재생 위치 이동 — 폰↔PC 같은 유튜브 */
        ytVideoId: Tab.yt.videoId || '',
        ytSeek: Tab.ytSeek ? { pos: Tab.ytSeek.pos || 0, at: Tab.ytSeek.at || 0 } : { pos: 0, at: 0 },
        /* 🎧 v42: 기본 비트 — 고른 곡·자동 다음 곡·셔플·켜짐이 폰↔PC 같이 움직임 */
        beat: (function () { var b = beatState(); return { idx: b.idx, auto: b.auto, shuffle: b.shuffle, on: !!Tab.beatOn }; })()
      },
      dice: { value: App.dice.value, min: App.dice.min, max: App.dice.max, at: App.dice.at, rolling: App.dice.rolling },
      tool: App.tool,
      /* ✏️ v38: 바꾼 종목 이름 — 같은 방의 폰·PC가 같은 이름을 봅니다 */
      names: App.names,
      /* 지금 시트의 판 + 시트 목록 전체 (PC/TV에서도 시트를 바꿀 수 있게) */
      draw: drawSyncPayload(),
      /* ⚡ 초능력 피구: 지금 팀의 손패·소각 + 팀 시트 목록 + 마지막 연출 */
      dodge: dodgeSyncPayload(),
      /* v39: 단조 증가 번호 + 마지막 화면 이동 시각 */
      seq: ++Sync.seq,
      navAt: App.viewAt || 0
    }, Sync.senderId, sentAt);
  }

  function drawSyncPayload() {
    var d = App.draw;
    return {
      theme: d.theme, names: d.names, counts: d.counts, board: d.board, open: d.open, ev: d.ev,
      sheetId: d.id, sheetTitle: d.title, sheets: App.drawStore.sheets,
      /* v44: 지운 시트 기록 + 아직 손대지 않은 기본 한 장인지 — 받는 기기가 시트를 지키는 데 씁니다 */
      deletedIds: C.normalizeDeletedIds(App.drawStore.deletedIds),
      pristine: C.drawStorePristine(App.drawStore) ? 1 : 0
    };
  }

  function publishNow() {
    if (!Sync.connected || !Sync.stateRef) return;
    /* v68 — 📖 튜토리얼이 도는 동안에는 방으로 보내지 않습니다 (교실 TV·다른 기기 화면을 바꾸지 않음) */
    if (window.__cpTourQuiet) return;
    /* v39: 내가 지금 상태를 보냈으니, 이 시각보다 먼저 만들어진 원격 스냅샷은 무시 */
    if (!Sync.applying) markLocalAction();
    try { Sync.stateRef.set(syncSnapshot()); } catch (e) {}
  }
  function publishSoon() {
    if (!Sync.connected || Sync.applying || !Sync.stateRef) return;
    /* v68 — 📖 튜토리얼이 도는 동안에는 방으로 보내지 않습니다 */
    if (window.__cpTourQuiet) return;
    /* v39: 디바운스로 늦게 보내더라도 '누른 시각'을 남겨 둡니다 */
    markLocalAction();
    clearTimeout(Sync.timer);
    Sync.timer = setTimeout(function () {
      Sync.timer = 0;
      if (!Sync.applying) publishNow();
    }, 120);
  }

  /* v44: 방의 시트·판이 '아직 손대지 않은 새 기기' 것으로 바뀌었을 때,
     쓰던 이 기기가 자기 상태를 다시 올려 방을 채웁니다 (기기마다 3초에 한 번만) */
  function scheduleSyncHeal() {
    if (!Sync.connected || !Sync.stateRef) return;
    var now = Date.now();
    if (Draw.healAt && now - Draw.healAt < 3000) return;
    Draw.healAt = now;
    clearTimeout(Draw.healTimer);
    Draw.healTimer = setTimeout(function () {
      Draw.healTimer = 0;
      if (Sync.connected && !Sync.applying) publishNow();
    }, 500);
  }

  /* ---------- 받기 ---------- */
  function syncCardObj(c) {
    return {
      id: String(c.id || ''),
      name: String(c.name || ''),
      emoji: c.emoji || '',
      cat: C.CATEGORIES[c.cat] ? c.cat : (c.cat === 'rope' ? 'rope' : 'cardio'),
      catLabel: c.catLabel || '',
      catIcon: c.catIcon || '',
      amount: num(c.amount, 0),
      unit: c.unit || '회',
      target: c.target || '',
      tip: c.tip || '',
      boss: !!c.boss,
      custom: !!c.custom,
      tier: c.tier || null,
      flipped: !!c.flipped
    };
  }

  function applyRemoteState(raw) {
    if (!Sync.db || !Sync.room) return;
    /* v68 — 📖 튜토리얼이 도는 동안에는 다른 기기의 상태로 화면을 바꾸지 않습니다 */
    if (window.__cpTourQuiet) return;
    /* v39: 내가 방금 누른 시각(또는 이미 반영한 시각)보다 오래된 스냅샷은 절대 적용하지 않습니다 */
    if (!C.shouldApplyRemote(raw, Sync.senderId, Sync.lastRemoteAt, Sync.lastLocalAt)) return;
    var n = C.normalizeSyncState(raw);
    if (!n) return;
    /* 같은 스냅샷이 두 번(once + on 첫 전달) 와도 화면을 두 번 바꾸지 않음 */
    var key = String(n.senderId || '') + ':' + String(n.updatedAt || 0);
    if (key === Sync.lastKey) return;
    Sync.lastKey = key;
    Sync.lastRemoteAt = Math.max(Sync.lastRemoteAt, n.updatedAt || 0);
    /* 더 새로운 원격 상태를 받았으니, 남아 있던 내 발행 예약은 취소 (옛 내 화면으로 되돌려 보내지 않게) */
    clearTimeout(Sync.timer);
    Sync.timer = 0;
    Sync.applying = true;
    try {
      applyRemoteNames(n);
      applyRemoteSettings(n);
      applyRemoteView(n);
      applyRemoteCards(n);
      applyRemoteTabata(n);
      applyRemoteDice(n);
      applyRemoteDraw(n);
      applyRemoteDodge(n);
    } catch (e) {
    } finally {
      Sync.applying = false;
    }
  }

  /* ✏️ v38: 방에서 받은 바꾼 이름을 이 기기에도 반영 (다르면 저장 + 화면 갱신) */
  function applyRemoteNames(n) {
    var names = C.normalizeNameMap(n && n.names);
    if (namesSig(names) === namesSig(App.names)) return;
    App.names = names;
    saveNames();
    App.editId = '';
    refreshVisibleNames();
    if (el.mgrModal && el.mgrModal.classList.contains('show')) renderManager();
  }

  function namesSig(names) {
    var o = names || {};
    return Object.keys(o).sort().map(function (k) { return k + '=' + o[k]; }).join('|');
  }

  function applyRemoteSettings(n) {
    var t = n.tabata;
    var changed = App.tabata.workout !== t.workout || App.tabata.rest !== t.rest ||
      App.tabata.rounds !== t.rounds || App.tabata.display !== t.display;
    App.count = C.clampCount(n.count);
    App.difficulty = C.normalizeDifficulty(n.difficulty);
    App.tabata.workout = t.workout;
    App.tabata.rest = t.rest;
    App.tabata.rounds = t.rounds;
    App.tabata.display = t.display;
    if (changed) { saveTabata(); App._syncTabSig = ''; }
    saveSettings();
    updateHeader();
    renderTabataSettings();
  }

  /* v39: 원격으로 따라간 화면을 이 기기의 뒤로가기 기록에도 반영합니다.
     · 다른 화면으로 따라가면 기록을 하나 쌓아 → 뒤로가기 한 번에 직전 화면(홈)으로
     · 원격이 홈으로 돌아가면 쌓인 기록만큼 한 번에 뒤로 → 홈에서 뒤로가기는 평소처럼 앱을 나감
     (예전에는 replaceState 라서 따라온 기기에서 뒤로가기가 앱을 벗어나거나 씹혔습니다) */
  function syncHistoryToView(wantView) {
    var cur = null;
    try { cur = history.state; } catch (e) {}
    var curView = (cur && cur.cp && cur.v) ? cur.v : null;
    var curD = (cur && typeof cur.d === 'number' && cur.d >= 0) ? cur.d : 0;
    if (wantView === 'home') {
      if (curView === 'home' && curD <= 0) return;
      if (curD > 0) {
        try { history.go(-curD); }
        catch (e) { try { history.replaceState(navState('home'), ''); } catch (e2) {} }
      } else {
        try { history.replaceState(navState('home'), ''); } catch (e) {}
      }
      return;
    }
    if (curView === wantView) {
      /* 같은 화면(모드·도구만 바뀐 경우) — 지금 기록의 화면 정보만 맞춥니다 */
      try {
        var same = navState(wantView);
        if (cur && cur.md) same.md = cur.md;
        history.replaceState(same, '');
      } catch (e) {}
      return;
    }
    try {
      var st = navState(wantView);
      st.d = curD + 1;
      history.pushState(st, '');
    } catch (e) {}
  }

  function applyRemoteView(n) {
    var wantView = n.view === 'tabata' ? 'tabata' : (n.view === 'play' ? 'play' : (n.view === 'dice' ? 'dice' : 'home'));
    var wantMode = n.mode === 'rope' ? 'rope' : 'circuit';
    var wantTool = normalizeTool(n.tool);
    /* v39: 화면·모드·도구는 '더 새로운 내비게이션'만 따릅니다.
       다른 기기가 카드만 뒤집거나 난이도만 바꾼 스냅샷은 예전 navAt 을 그대로 싣고 오므로
       내가 방금 누른 뒤로가기·모드 버튼·탭 이동을 되돌리지 못합니다 */
    var rNav = Number(n.navAt) || 0;
    if (!rNav) rNav = Number(n.updatedAt) || 0;   /* navAt 이 없던 v38 이하 스냅샷 */
    if (App.viewAt && rNav && rNav <= App.viewAt) return;
    App.viewAt = rNav || App.viewAt;
    var changed = (App.view !== wantView) || (App.mode !== (wantView === 'tabata' ? 'tabata' : wantMode));
    /* 🧰 도구: 폰에서 열어 둔 도구(주사위/뽑기)도 같이 따라갑니다 */
    if (wantView === 'dice' && wantTool !== App.tool) {
      App.tool = wantTool;
      saveTool();
      changed = true;
    }
    if (wantView === 'tabata') {
      App.tabataReturnMode = wantMode;
      App.tabataReturnTo = 'play';
      App.mode = 'tabata';
    } else {
      App.mode = wantMode;
      App.tabataReturnMode = '';
      App.tabataReturnTo = '';
    }
    App.view = wantView;
    if (!changed) {
      syncHistoryToView(wantView);
      return;
    }
    if (wantView !== 'tabata') stopRemoteTabataSound();
    saveSettings();
    applyView();
    updateHeader();
    if (wantView === 'play') {
      renderStage();
      requestAnimationFrame(layout);
    } else if (wantView === 'dice') {
      renderToolsBar();
      renderToolPanes();
      diceReset();
      requestAnimationFrame(drawLayout);
      requestAnimationFrame(dodgeLayout);
    }
    syncHistoryToView(wantView);
  }

  /* 폰에서 굴린 주사위 결과를 이 화면(PC/TV)에서도 같은 숫자로 보여 줍니다 */
  /* v40 — 원격 효과음: 방에 연결된 뒤 새로 만들어진 스냅샷인지 */
  function remoteSfxFresh(n) {
    var at = Number(n && n.updatedAt) || 0;
    return at > (Sync.sfxArmedAt || 0);
  }

  /* Patch 1.0.78: 수신 기기의 섞기 소리 — 폰이 '카드 뽑기 시작!' 을 누른 순간 한 번만 (riffle 중복 0) */
  function remoteSfxShuffle() {
    Sync.sfxToken++;
    Sfx.unlock();
    Sfx.riffle();
  }

  /* Patch 1.0.78: 수신 기기가 섞기(760ms) 뒤 딜링으로 넘어갈 때 카드 놓는 소리만 (riffle 없음) */
  function remoteSfxDealCards(cards) {
    var tok = ++Sync.sfxToken;
    Sfx.unlock();
    var step = App.reduced ? 16 : 55;
    (cards || []).forEach(function (c, i) {
      setTimeout(function () {
        if (tok !== Sync.sfxToken) return;
        Sfx.dealCard(i);
      }, 20 + i * step);
    });
  }

  /* 카드 딜링 소리: 촤라락 → 카드가 한 장씩 놓이는 소리 (수신 기기도 같은 박자로) */
  function remoteSfxDeal(cards) {
    var tok = ++Sync.sfxToken;
    Sfx.unlock();
    Sfx.riffle();
    /* v77: 수신 딜링 연출(remoteDealFly)과 같은 박자 — 55ms 간격 · 320ms 날아오기 */
    var step = App.reduced ? 16 : 55;
    (cards || []).forEach(function (c, i) {
      setTimeout(function () {
        if (tok !== Sync.sfxToken) return;
        Sfx.dealCard(i);
      }, 20 + i * step);
    });
  }

  function flashBossRemote() {
    if (!el.flash || App.view !== 'play') return;
    el.flash.classList.remove('on');
    void el.flash.offsetWidth;
    el.flash.classList.add('on');
    if (navigator.vibrate) { try { navigator.vibrate([30, 40, 70]); } catch (e) {} }
  }

  /* 원격에서 바뀐 카드 내용을 보고 알맞은 효과음을 고릅니다 (수신 기기의 음소거·볼륨 설정은 Sfx 가 그대로 따름) */
  function playRemoteCardSfx(prev, next) {
    var prevN = prev.length, nextN = next.length;
    var shared = 0;
    next.forEach(function (c) { prev.forEach(function (p) { if (p.id === c.id) shared++; }); });
    /* 새로 뽑기(딜링): 카드가 없었다가 생겼거나, 구성이 절반 넘게 바뀜 */
    var newDeal = prevN === 0 || prevN !== nextN || shared < Math.min(prevN, nextN) / 2;
    if (newDeal) { remoteSfxDeal(next); return; }
    var rerolled = 0, flips = [];
    next.forEach(function (c, i) {
      var p = prev[i];
      if (!p) return;
      if (p.id !== c.id) { rerolled++; return; }
      if (!p.flipped && c.flipped) flips.push(i);
    });
    if (rerolled) { Sfx.unlock(); Sfx.reroll(); }
    if (!flips.length) return;
    if (flips.length === 1) {
      var only = next[flips[0]];
      Sfx.unlock();
      Sfx.flip(only.boss);
      if (only.boss) flashBossRemote();
      /* v77: 전체 뒤집기가 카드마다 바로바로 오므로, 마지막 카드까지 뒤집혀 모두 앞면이 되면 팡파르 */
      var allDone = next.every(function (c) { return c.flipped; });
      var hadBack = prev.some(function (p) { return !p.flipped; });
      if (allDone && hadBack && next.length >= 2) {
        var ftok = (Sync.fanTok = (Sync.fanTok || 0) + 1);
        clearTimeout(Sync.fanTimer);
        Sync.fanTimer = setTimeout(function () {
          if (ftok !== Sync.fanTok) return;
          Sfx.fanfare();
        }, App.reduced ? 0 : 260);
      }
      return;
    }
    /* 여러 장 한꺼번에(전체 뒤집기) — 120ms 간격으로 짠! → 다 뒤집히면 팡파르 */
    var tok = ++Sync.sfxToken;
    flips.forEach(function (idx, k) {
      setTimeout(function () {
        if (tok !== Sync.sfxToken) return;
        Sfx.unlock();
        Sfx.flip(next[idx].boss);
        if (next[idx].boss) flashBossRemote();
      }, k * 120);
    });
    var allFlipped = next.every(function (c) { return c.flipped; });
    if (allFlipped && flips.length >= 2) {
      setTimeout(function () {
        if (tok !== Sync.sfxToken) return;
        Sfx.fanfare();
      }, flips.length * 120 + 260);
    }
  }

  function applyRemoteDice(n) {
    var d = n.dice || {};
    /* 숫자 범위도 같이 맞춥니다 (폰에서 1~10으로 바꾸면 PC도 1~10) */
    var mn = Number(d.min), mx = Number(d.max);
    if (isFinite(mn) && isFinite(mx) && mn >= Dice.MIN && mx >= mn && mx <= Dice.MAX) {
      if (App.dice.min !== mn || App.dice.max !== mx) {
        App.dice.min = mn;
        App.dice.max = mx;
        saveDiceRange();
        renderDiceRange();
      }
    }
    var val = Number(d.value) || 0;
    if (val < 1) return;
    var at = Number(d.at) || 0;
    if (at && App.dice.at && at <= App.dice.at) return;
    App.dice.at = at || App.dice.at;
    if (App.view !== 'dice') return;
    /* v40: 연결 직후 최초 스냅샷의 옛 굴림은 소리 없이 결과만 맞춥니다 */
    var fresh = at > (Sync.sfxArmedAt || 0);
    rollDice(val, at || App.dice.at, !fresh);
  }

  /* 폰에서 뽑은 칸·새 뽑기판·테마·시트를 이 화면(PC/TV)에도 그대로 */
  function applyRemoteDraw(n) {
    var d = n.draw;
    if (!d || typeof d !== 'object') return;
    var sfxF = remoteSfxFresh(n);
    /* 예전 버전(v18 이하)이 보낸 스냅샷에는 draw 가 없습니다 — 이 기기의 뽑기판을 지우지 않습니다 */
    if (!n.raw || !n.raw.draw || typeof n.raw.draw !== 'object') return;
    var sheets = (d.sheets && d.sheets.length) ? d.sheets : null;
    var sheetSig = sheets ? sheets.map(function (s) {
      return [s.id, s.title, s.theme, s.board, s.open, (s.names || []).join('/'), (s.counts || []).join('/')].join(':');
    }).join('|') : '';
    /* v44: 지운 시트 기록·기본값 여부도 서명에 넣어, 시트를 지우기만 한 스냅샷도 반영합니다 */
    var delSig = C.normalizeDeletedIds(d.deletedIds).join(',');
    var sig = d.theme + '|' + d.board + '|' + d.open + '|' + d.names.join(',') + '|' + d.counts.join(',') +
      '|' + (d.sheetId || '') + '|' + (d.sheetTitle || '') + '|' + sheetSig +
      '|del:' + delSig + '|pr:' + (d.pristine ? 1 : 0);
    var boardChanged = String(d.board) !== String(App.draw.board);
    var sheetChanged = !!d.sheetId && d.sheetId !== App.draw.id;
    if (sig !== (App._syncDrawSig || '')) {
      App._syncDrawSig = sig;
      var wasPristine = C.drawStorePristine(App.drawStore);
      if (d.sheetId) {
        /* v44: 방의 시트를 이 기기 시트와 id 로 합칩니다 — 쓰던 시트·시트 목록을 통째로 덜어내지 않습니다 */
        App.drawStore = C.drawStoreMerge(App.drawStore, {
          sheets: sheets,
          sheetId: d.sheetId, sheetTitle: d.sheetTitle,
          theme: d.theme, names: d.names, counts: d.counts,
          board: d.board, open: d.open, ev: d.ev,
          deletedIds: d.deletedIds, pristine: d.pristine
        });
        bindActiveDraw();
      } else {
        /* v20 이하: 시트 정보 없이 판만 옵니다 — 지금 시트에 그대로 적용 */
        App.draw.theme = d.theme;
        App.draw.names = d.names.slice();
        App.draw.counts = d.counts.slice();
        App.draw.board = d.board;
        App.draw.open = d.open;
        App.draw.ev = d.ev;
      }
      saveDraw();
      /* v44: 손대지 않은 새 기기의 스냅샷에 방의 뽑기 상태가 덮였으면, 쓰던 이 기기가 방을 다시 채웁니다 */
      if (d.pristine && !wasPristine) scheduleSyncHeal();
      /* v40: 다른 기기에서 새 뽑기판을 만들면 수신 기기에서도 섞는 소리 */
      if (sfxF && boardChanged && !sheetChanged) { Sfx.unlock(); Sfx.riffle(); }
      if (boardChanged || sheetChanged) {
        Draw.gridSig = '';
        /* 시트를 바꿔 온 경우 그 시트에 남아 있던 지난 당첨은 다시 띄우지 않습니다 */
        Draw.lastEvAt = sheetChanged ? (Number(d.ev && d.ev.at) || 0) : 0;
        Draw.evLocal = false;
        Draw.remoteOpen = false;
        closeDrawPrize(true);
      }
      renderDrawSheets();
      renderDrawTheme();
      renderDrawSettings();
      if (App.view === 'dice' && App.tool === 'draw') {
        renderDrawGrid(true);
        requestAnimationFrame(drawLayout);
      }
    }
    var ev = d.ev;
    if (!ev || !(ev.i >= 1)) {
      /* 뽑은 기기에서 오버레이를 닫으면 이 화면도 같이 닫힙니다 */
      if (Draw.remoteOpen) closeDrawPrize(true);
      return;
    }
    var at = Number(ev.at) || 0;
    if (at > (Draw.lastEvAt || 0) && at > (Draw.armedAt || 0)) {
      Draw.lastEvAt = at;
      if (App.view === 'dice' && App.tool === 'draw') {
        markDrawCell(ev.i - 1);
        showDrawPrize(ev.i, ev.r, true);
      }
    } else if (at > (Draw.lastEvAt || 0)) {
      /* 연결하기 전의 옛 당첨은 다시 틀지 않습니다 */
      Draw.lastEvAt = at;
    }
  }

  /* 폰에서 뽑은 초능력 카드·사용·팀 시트를 이 화면(PC/TV)에도 그대로 (v29: 소각 목록는 없음) */
  function applyRemoteDodge(n) {
    var d = n.dodge;
    if (!d || typeof d !== 'object') return;
    var sfxF = remoteSfxFresh(n);
    /* 예전 버전이 보낸 스냅샷에는 dodge 가 없습니다 — 이 기기의 손패를 지우지 않습니다 */
    if (!n.raw || !n.raw.dodge || typeof n.raw.dodge !== 'object') return;

    function handSig(list) {
      return (list || []).map(function (h) {
        return h.id + (h.used ? '*' : '') + (h.endsAt ? '@' + h.endsAt : '') + (h.paused ? '|p' + (h.pausedLeftMs || 0) : '');
      }).join(',');
    }
    var sheetSig = (d.sheets || []).map(function (sh) {
      return [sh.id, sh.title, sh.drawCount, handSig(sh.hand)].join(':');
    }).join('|');
    var vsSig = (d.vs && typeof d.vs === 'object') ? [d.vs.on ? 1 : 0, d.vs.a || '', d.vs.b || ''].join(',') : '';
    /* v44: 지운 팀 시트 기록·기본값 여부도 서명에 */
    var delSig = C.normalizeDeletedIds(d.deletedIds).join(',');
    var sig = (d.sheetId || '') + '|' + handSig(d.hand) +
      '|' + (d.drawCount || '') + '|' + sheetSig + '|vs:' + vsSig +
      '|del:' + delSig + '|pr:' + (d.pristine ? 1 : 0);

    /* v28: 받은 스냅샷을 '마지막으로 받은 값'이 아니라 '지금 이 기기 값'과 비교합니다.
       (이 기기에서 VS 보기를 껐다 켜는 등 로컬 변경 뒤에 같은 스냅샷이 다시 와도
        반드시 반영되도록 — 옛 캐시(_syncDodgeSig)는 로컬 변경을 몰랐습니다) */
    var localSheetSig = (App.dodgeStore.sheets || []).map(function (sh) {
      return [sh.id, sh.title, sh.drawCount, handSig(sh.hand)].join(':');
    }).join('|');
    var lvs = App.dodgeStore.vs || {};
    var localSig = (App.dodge.id || '') + '|' + handSig(App.dodge.hand) +
      '|' + (App.dodge.drawCount || '') + '|' + localSheetSig + '|vs:' +
      [lvs.on ? 1 : 0, lvs.a || '', lvs.b || ''].join(',');

    if (sig !== localSig) {
      var wasPristineD = C.dodgeStorePristine(App.dodgeStore);
      if (d.sheetId) {
        /* v44: 방의 팀 시트를 이 기기 시트와 id 로 합칩니다 — 쓰던 팀·손패를 통째로 덜어내지 않습니다 */
        App.dodgeStore = C.dodgeStoreMerge(App.dodgeStore, {
          sheets: (d.sheets && d.sheets.length) ? d.sheets : null,
          sheetId: d.sheetId, sheetTitle: d.sheetTitle,
          drawCount: d.drawCount, hand: d.hand, vs: d.vs,
          deletedIds: d.deletedIds, pristine: d.pristine
        });
        bindActiveDodge();
      } else {
        /* 아주 옛 스냅샷: 지금 팀에 그대로 적용 */
        App.dodge.hand = C.normalizeDodgeHand(d.hand);
        if (d.drawCount) App.dodge.drawCount = C.normalizeDodgeSheet({ drawCount: d.drawCount }, 0).drawCount;
      }
      saveDodge();
      /* v44: 손대지 않은 새 기기의 스냅샷에 방의 팀 시트·손패가 덮였으면, 쓰던 이 기기가 방을 다시 채웁니다 */
      if (d.pristine && !wasPristineD) scheduleSyncHeal();
      Dodge.gridSig = '';
      renderDodgeSheets();
      renderDodgeCounts();
      renderDodgeSum();
      if (dodgePaneOpen()) renderDodgeGrid(true);
      requestAnimationFrame(dodgeLayout);
      /* 다시 뽑기 등으로 손패가 바뀌면 옛 카드를 띄운 오버레이는 닫습니다 */
      if (Dodge.open) {
        var cur = (dodgeCurSheet().hand || [])[Dodge.i];
        if (!cur || cur.used || cur.id !== Dodge.cardId) closeDodgeCard(true);
      }
    }

    var ev = d.ev || {};
    var at = Number(ev.at) || 0;

    /* v30: ⏱ 피구 경기 타이머도 이 화면(TV)에 그대로 — 이 기기 값보다 나중에 바뀐 것만 받습니다 */
    if (d.matchTimer && typeof d.matchTimer === 'object') {
      var mt = C.normalizeMatchTimer(d.matchTimer);
      var lm = C.normalizeMatchTimer(App.match);
      var mountChanged = mt.at > lm.at;
      /* 경기 타이머가 멈추면서 함께 얼린 카드도 이 화면에 그대로 (손패의 paused · pausedLeftMs) */
      if (mountChanged) {
        var prevMStatus = lm.status;
        App.match = mt;
        renderDodgeMatch(true);
        /* v40: 다른 기기에서 시작/일시정지/종료/초기화한 경기 타이머 소리도 이 기기에서 */
        if (sfxF && mt.status !== prevMStatus) {
          Sfx.unlock();
          if (mt.status === 'running') Sfx.matchStart();
          else if (mt.status === 'paused') Sfx.matchPause();
          else if (mt.status === 'ended') Sfx.matchEnd();
          else if (mt.status === 'idle') Sfx.tap();
        }
      }
    }
    /* 뒤집힘은 손패 신호에 넣지 않고 따로 맞춥니다 — 카드가 3D로 돌아가는 모습이 보이게
       v28: VS 보기에서는 두 팀 카드 모두 맞춥니다 */
    var srcSheets = (d.sheets && d.sheets.length) ? d.sheets : [{ id: d.sheetId, hand: d.hand }];
    srcSheets.forEach(function (ss) {
      var local = ss && ss.id ? C.dodgeStoreSheet(App.dodgeStore, ss.id) : null;
      if (!local || local.id !== ss.id) return;
      var g = dodgeGridFor(local.id);
      if (!g) return;
      var srcHand = ss.hand || [];
      (local.hand || []).forEach(function (h, idx) {
        var src = srcHand[idx];
        var same = !!(src && src.id === h.id);
        var want = (same && src.revealed) ? 1 : 0;
        /* v25: 상대 기기에서 [사용]/[취소]를 열고 닫은 것도 그림 그대로 따라갑니다 */
        var wantActs = (same && src.revealed && src.acts && !src.used) ? 1 : 0;
        if (h.revealed === want && h.acts === wantActs) return;
        h.revealed = want;
        h.acts = wantActs;
        saveDodge();
        paintDodgeActions(g.children[idx], h, idx);
      });
    });
    if (!at || !ev.kind) return;
    if (at <= (Dodge.lastEvAt || 0) || at <= (Dodge.armedAt || 0)) return;
    Dodge.lastEvAt = at;
    if (!dodgePaneOpen()) return;
    var i = Math.max(0, Math.round(Number(ev.i) || 0));
    /* v28: 연출이 난 팀(ev.sheet)의 카드·그리드에 적용 */
    var evSheet = ev.sheet ? C.dodgeStoreSheet(App.dodgeStore, ev.sheet) : App.dodge;
    if (!evSheet || (ev.sheet && evSheet.id !== ev.sheet)) evSheet = App.dodge;
    var evGrid = dodgeGridFor(evSheet.id) || el.dodgeGrid;
    var evCtx = { sheet: evSheet, grid: evGrid };
    if (ev.kind === 'deal') {
      Dodge.gridSig = '';
      renderDodgeGrid(true);
      Sfx.unlock();
      Sfx.riffle();
      Sfx.dodgeDeal();
      dealDodgeCards(evSheet.id);
    } else if (ev.kind === 'reveal') {
      var re = (evSheet.hand || [])[i];
      if (re) { re.revealed = 1; re.acts = 0; }
      var rc = evGrid && evGrid.children[i];
      paintDodgeActions(rc, re, i);
      Sfx.unlock();
      Sfx.dodgeFlip();
    } else if (ev.kind === 'actions') {
      /* 다른 기기에서 앞면을 한 번 더 눌러 [사용]/[취소]가 뜸 */
      var ae = (evSheet.hand || [])[i];
      if (ae && !ae.used && dodgeEntryState(ae) === 'ready') { ae.revealed = 1; ae.acts = 1; }
      var ac = evGrid && evGrid.children[i];
      paintDodgeActions(ac, ae, i);
      Sfx.unlock();
      Sfx.tap();
    } else if (ev.kind === 'hide') {
      var he = (evSheet.hand || [])[i];
      if (he && dodgeEntryState(he) !== 'active') { he.revealed = 0; he.acts = 0; }
      var hc = evGrid && evGrid.children[i];
      paintDodgeActions(hc, he, i);
      if (Dodge.open) closeDodgeCard(true);
      Sfx.unlock();
      Sfx.tap();
    } else if (ev.kind === 'flip') {
      Dodge.ctx = evCtx;
      showDodgeCard(i, true);
      Sfx.unlock();
      Sfx.dodgeFlip();
    } else if (ev.kind === 'start') {
      /* 다른 기기에서 시간제 카드를 발동 — 이 화면 카드에도 타이머가 돕니다 */
      if (Dodge.open && Dodge.i === i && dodgeCurSheet().id === evSheet.id) closeDodgeCard(true);
      Dodge.gridSig = '';
      renderDodgeGrid(true);
      Sfx.unlock();
      Sfx.dodgeStart();
    } else if (ev.kind === 'burn') {
      var cell = evGrid && evGrid.children[i];
      if (cell) {
        cell.classList.add('just-burned');
        setTimeout(function () { cell.classList.remove('just-burned'); }, 640);
      }
      Sfx.unlock();
      Sfx.dodgeEnd();
      var openId = (dodgeCurSheet().hand || [])[Dodge.i] ? dodgeCurSheet().hand[Dodge.i].id : '';
      var burnId = (evSheet.hand || [])[i] ? evSheet.hand[i].id : '';
      if (Dodge.open && dodgeCurSheet().id === evSheet.id && (Dodge.i === i || (openId && openId === burnId))) {
        if (el.dodgeOv) el.dodgeOv.classList.add('charred');
        setTimeout(function () { closeDodgeCard(); }, 700);
      }
    } else if (ev.kind === 'use') {
      Sfx.unlock();
      Sfx.dodgeBurn();
      if (Dodge.open && Dodge.i === i && dodgeCurSheet().id === evSheet.id) {
        Dodge.burning = true;
        if (el.dodgeOv) el.dodgeOv.classList.add('burning');
        spawnDodgeEmbers(48);
        setTimeout(function () { if (el.dodgeOv) el.dodgeOv.classList.add('charred'); }, 480);
        setTimeout(function () { closeDodgeCard(); }, 1150);
      }
    } else if (ev.kind === 'revive') {
      /* v29: 다른 기기에서 소각된 카드를 되살림 — 이 화면 카드도 깨끗한 앞면으로 */
      Dodge.gridSig = '';
      renderDodgeGrid(true);
      var vc = evGrid && evGrid.children[i];
      if (vc) {
        vc.classList.add('just-revived');
        setTimeout(function () { vc.classList.remove('just-revived'); }, 620);
      }
      Sfx.unlock();
      Sfx.dodgeFlip();
    } else if (ev.kind === 'reroll') {
      Dodge.gridSig = '';
      renderDodgeGrid(true);
      var rcell = evGrid && evGrid.children[i];
      if (rcell) {
        rcell.classList.add('just-rerolled');
        setTimeout(function () { rcell.classList.remove('just-rerolled'); }, 520);
      }
      Sfx.unlock();
      Sfx.reroll();
    } else if (ev.kind === 'cancel') {
      var ce = (evSheet.hand || [])[i];
      if (ce && !ce.used && ce.acts) {
        ce.acts = 0;
        var ccell = evGrid && evGrid.children[i];
        paintDodgeActions(ccell, ce, i);
      }
      if (Dodge.open) closeDodgeCard(true);
      Sfx.unlock();
      Sfx.tap();
    }
  }

  function stopRemoteTabataSound() {
    if (!Tab.running && !Tab.paused) return;
    Tab.running = false;
    Tab.paused = false;
    cancelAnimationFrame(Tab.raf);
    clearTimeout(Tab.speakTimer);
    clearTimeout(Tab.duckTimer);
    voiceClear();
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    stopMusic(false);
    restoreMusic();
  }

  function applyRemoteCards(n) {
    var cards = (n.cards || []).map(syncCardObj);
    var sig = cards.map(function (c) { return c.id + (c.flipped ? '*' : ''); }).join('|');
    var drawPhase = n.drawPhase || (cards.length ? 'dealt' : 'idle');
    if (sig === (App._syncCardSig || '')) {
      /* Patch 1.0.78: 섞는 중인데 폰의 '딜링 시작(dealing)' 스냅샷이 같은 카드로 먼저 오면
         남은 타이머를 기다리지 않고 그 박자에 바로 딜링으로 넘어갑니다 (소리·모션 한 번만 · riffle 중복 0) */
      if (drawPhase === 'dealing' && App.phase === 'shuffling' &&
          App.mode !== 'tabata' && App.view === 'play') {
        var dTok = ++App.drawToken;
        App.phase = 'dealing';
        renderStage();
        remoteSfxDealCards(cards);
        requestAnimationFrame(function () { remoteDealFly(dTok); });
      }
      return;
    }
    var prev = (App.cards || []).map(function (c) {
      return { id: String(c.id || ''), boss: !!c.boss, flipped: !!c.flipped };
    });
    var fresh = remoteSfxFresh(n);
    var prevIds = prev.map(function (c) { return c.id; }).join('|');
    var nextIds = cards.map(function (c) { return c.id; }).join('|');
    var sameDeck = cards.length > 0 && prev.length === cards.length && prevIds === nextIds;
    App._syncCardSig = sig;

    /* Patch 1.0.78: 폰이 '카드 뽑기 시작!' 을 누른 0ms 에 오는 섞기(shuffling) 스냅샷 —
       TV/PC도 바로 섞기 화면으로 들어가고, 폰과 같은 760ms 뒤에 딜링(remoteDealFly)으로 넘어갑니다.
       (760ms 뒤 같은 카드의 'dealing' 스냅샷은 sig 가 같아 위에서 잘리니 두 번 섞거나 두 번 울리지 않음) */
    if (drawPhase === 'shuffling' && fresh && cards.length > 0 &&
        cards.every(function (c) { return !c.flipped; }) &&
        App.mode !== 'tabata' && App.view === 'play') {
      var shTok = ++App.drawToken;
      App.flipToken++;
      App.cards = cards;
      App.phase = 'shuffling';
      if (el.shuffle) el.shuffle.classList.remove('fade');
      renderStage();
      remoteSfxShuffle();
      setTimeout(function () {
        if (shTok !== App.drawToken) return;
        if (App.phase !== 'shuffling') return;
        App.phase = 'dealing';
        renderStage();
        remoteSfxDealCards(cards);
        requestAnimationFrame(function () { remoteDealFly(shTok); });
      }, App.reduced ? 180 : 760);
      return;
    }

    /* v77 (Patch 1.0.77): 같은 덱이면 DOM 을 부수지 않고 제자리에서 뒤집습니다 —
       카드 노드가 그대로 남아 CSS 3D 뒤집기(.ci rotateY · .just-flipped) 모션이 TV에서도 보입니다.
       (예전엔 renderStage() 로 통째로 다시 그려 뒤집기가 순간이동했음)
       연결 직후·옛 스냅샷(!fresh)은 모션·소리 없이 지금 상태만 바로 그립니다. */
    if (sameDeck && fresh && (App.phase === 'dealt' || App.phase === 'dealing') &&
        App.mode !== 'tabata' && App.view === 'play' &&
        el.grid.querySelectorAll('.card').length === cards.length) {
      App.flipToken++;
      App.cards = cards;
      var changed = false;
      cards.forEach(function (c, i) { if (prev[i].flipped !== c.flipped) changed = true; });
      if (changed) {
        /* 새로 붙는 .flipped 가 확실히 transition 되게 현재 스타일을 한 번 확정 */
        void el.grid.offsetWidth;
        cards.forEach(function (c, i) {
          if (prev[i].flipped === c.flipped) return;
          var node = el.grid.querySelector('.card[data-i="' + i + '"]');
          if (!node) return;
          node.classList.toggle('flipped', c.flipped);
          if (c.flipped) {
            node.classList.add('just-flipped');
            (function (nd) { setTimeout(function () { nd.classList.remove('just-flipped'); }, 420); })(node);
            node.setAttribute('aria-label', (i + 1) + '번 카드 · ' + c.name + ' ' + c.target);
          } else {
            node.classList.remove('just-flipped');
            node.setAttribute('aria-label', (i + 1) + '번 카드 · 눌러서 뒤집기');
          }
        });
        playRemoteCardSfx(prev, cards);
      }
      updateBottom();
      renderTimerBar();
      return;
    }

    var drawTok = ++App.drawToken;
    App.flipToken++;
    App.cards = cards;
    var brandNew = !sameDeck;
    var animateDeal = brandNew && fresh && cards.length > 0 &&
      cards.every(function (c) { return !c.flipped; }) &&
      App.mode !== 'tabata' && App.view === 'play';
    /* v40: 연결된 뒤 원격에서 바뀐 카드만 수신 기기에서도 효과음 재생 (최초 스냅샷은 조용히) */
    if (cards.length && fresh) playRemoteCardSfx(prev, cards);
    if (animateDeal) {
      /* v77: 새로 뽑은 카드가 도착하면 TV도 뒷면 카드를 깔고 딜링 연출을 재생 */
      App.phase = 'dealing';
      if (el.shuffle) el.shuffle.classList.remove('fade');
      renderStage();
      requestAnimationFrame(function () { remoteDealFly(drawTok); });
      return;
    }
    App.phase = cards.length ? 'dealt' : 'idle';
    if (App.mode !== 'tabata') {
      renderStage();
      requestAnimationFrame(layout);
    }
  }

  function applyRemoteTabata(n) {
    var t = n.tabata;
    var q = (n.queue || []).slice();
    var qsig = q.map(function (e) { return e.id + ':' + e.name; }).join('|');
    if (qsig !== (App._syncQueueSig || '')) {
      App._syncQueueSig = qsig;
      App.tabataQueue = q;
      Tab.uiQueueIdx = -1;
      Tab.stationsSig = '';
    }
    tabataPrepare();
    var total = Tab.timeline ? Tab.timeline.total : 0;
    var ahead = (t.running && !t.paused) ? Math.max(0, (syncServerNow() - (n.updatedAt || 0)) / 1000) : 0;
    var at = Math.max(0, Math.min(total, (t.elapsed || 0) + ahead));
    cancelAnimationFrame(Tab.raf);
    clearTimeout(Tab.speakTimer);
    clearTimeout(Tab.duckTimer);
    voiceClear();
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    Tab.elapsed = at;
    Tab.startedAt = Date.now() - at * 1000;
    Tab.cueIdx = 0;
    while (Tab.cueIdx < Tab.cues.length && Tab.cues[Tab.cueIdx].at <= at - 0.001) Tab.cueIdx++;
    Tab.running = !!t.running;
    Tab.paused = !!t.paused;
    Tab.done = !!t.done;
    Tab.startAt = t.offset || 0;
    var live = Tab.running && !Tab.paused && App.view === 'tabata' && !Vis.syncedHidden;
    /* 🔗 v41: 같은 방의 폰↔PC 가 같은 유튜브 영상을 세팅·제어 (볼륨·음소거는 기기별 독립) */
    var ytId = C.normalizeYouTubeId(t.ytVideoId);
    var ys = (t.ytSeek && typeof t.ytSeek === 'object') ? t.ytSeek : {};
    var ysAt = Math.max(0, Math.round(Number(ys.at) || 0));
    var ysPos = Math.max(0, Number(ys.pos) || 0);
    if (ytId) {
      if (Tab.songId || Tab.url || Tab.fileName) { stopMusic(true); mp3ClearRaw(false); }
      if (ytId !== Tab.yt.videoId) {
        remoteLoadYouTube(ytId, t.offset || 0, at, live, ysAt, ysPos);
      } else if (ysAt > (Tab.ytSeekAt || 0)) {
        Tab.ytSeekAt = ysAt;
        Tab.ytSeek = { pos: Math.round(ysPos * 10) / 10, at: ysAt };
        if (live) ytSeekTo(ysPos + Math.max(0, (syncServerNow() - ysAt) / 1000));
        else ytSeekTo(ysPos);
      } else if (!live) {
        /* 같은 영상에서 폰이 시작 위치를 옮기면 이 기기의 슬라이더도 같이 */
        ytSeekTo(t.offset || 0);
      }
      Tab.startAt = t.offset || 0;
    } else {
      if (Tab.yt.videoId) clearYouTube(true);
      if (t.songId) {
        /* 도장 공유 노래가 고르져 있으면 노래가 우선 — 기본 비트는 내립니다 */
        Tab.beatOn = false;
        if (t.songId !== Tab.songId) {
          remoteLoadSong(t.songId, t.offset || 0, at);
        } else if (!live && Tab.songId && Tab.audio) {
          /* 같은 곡에서 폰이 시작 위치를 옮기면 이 기기의 슬라이더도 같이 */
          var md = musicDuration();
          if (md > 0) { try { Tab.audio.currentTime = Math.min(md, t.offset || 0); } catch (e) {} }
        }
      } else {
        /* 🎧 v42: 기본 비트 — 다른 기기에서 고른 곡·자동 다음 곡·셔플·켜짐을 그대로 따름 */
        var rb = C.normalizeBeat(t.beat);
        var cb = beatState();
        var beatChanged = (rb.idx !== cb.idx) || (rb.auto !== cb.auto) || (rb.shuffle !== cb.shuffle) || (!!rb.on !== !!Tab.beatOn);
        if (Tab.songId) clearSong(true);
        App.tabata.beat = { idx: rb.idx, auto: rb.auto, shuffle: rb.shuffle, on: rb.on };
        saveTabata();
        Tab.beatOn = !!rb.on;
        if (rb.on) {
          if (beatChanged || !C.isBeatFile(Tab.url)) loadBeatSource(rb.idx, { autoplay: false });
        } else if (Tab.url && C.isBeatFile(Tab.url)) {
          /* 기본 비트도 안 쓰고 노래도 없으면 음악은 소리 없이 */
          stopMusic(true);
          Tab.url = '';
          Tab.fileName = '';
        }
      }
      Tab.startAt = t.offset || 0;
    }
    if (live) {
      playMusic();
      loopTabata();
    } else {
      stopMusic(false);
    }
    renderTabataSettings();
    renderTabataQueue();
    renderTabataDisplay();
    applyTabataChrome();
  }

  function remoteLoadSong(id, offset, elapsed) {
    var hit = findLocalSong(id);
    if (hit) { applySongSource(hit, { align: offset + elapsed, quiet: true }); return; }
    if (!Sync.connected || !Sync.db) return;
    Sync.db.ref(C.syncSongPath(Sync.room, id)).once('value').then(function (snap) {
      var rec = C.joinDataUrlChunks(snap && snap.val());
      if (!rec || !rec.dataUrl) return;
      Sync.local = C.mergeSongs([rec], []).concat(Sync.local.filter(function (s) { return s.id !== rec.id; }));
      idbPutSong(rec).then(function () { return idbAllSongs(); }).then(function (all) {
        Sync.local = all;
        renderSongList();
      });
      applySongSource(rec, { align: (offset || 0) + (elapsed || 0), quiet: true });
    }).catch(function () {});
  }

  /* 다른 기기가 유튜브 링크를 적용 — 같은 영상으로 세팅하고 (달리는 중이면) 같은 위치에서 재생 */
  function remoteLoadYouTube(id, offset, elapsed, live, ysAt, ysPos) {
    applyYouTubeLink(id, {
      startAt: offset || 0,
      align: live ? ((offset || 0) + (elapsed || 0)) : null,
      quiet: true,
      remote: true,
      play: !!live
    });
    Tab.ytSeekAt = ysAt || 0;
    Tab.ytSeek = (ysAt > 0) ? { pos: Math.round(ysPos * 10) / 10, at: ysAt } : { pos: 0, at: 0 };
    if (ysAt > 0) {
      if (live) ytSeekTo(ysPos + Math.max(0, (syncServerNow() - ysAt) / 1000));
      else ytSeekTo(ysPos);
    }
    Tab.startAt = offset || 0;
  }

  function applyRemoteSongMeta(raw) {
    raw = raw || {};
    var list = Object.keys(raw).map(function (k) { return C.normalizeSong(raw[k]); }).filter(function (s) { return !!s; });
    var alive = {};
    list.forEach(function (s) { alive[s.id] = true; });
    /* 이 기기가 방에서 보던 노래가 방에서 사라졌으면(다른 기기에서 지움) 로컬 캐시도 같이 정리 */
    var gone = (Sync.songs || []).filter(function (s) { return !alive[s.id]; }).map(function (s) { return s.id; });
    Sync.songs = list;
    if (gone.length) {
      Sync.local = (Sync.local || []).filter(function (s) { return gone.indexOf(s.id) < 0; });
      gone.forEach(function (id) { idbDelSong(id); });
      if (gone.indexOf(Tab.songId) >= 0) clearSong(true);
    }
    renderSongList();
  }

  /* ---------- IndexedDB (cp_songs_db) ---------- */
  function idbOpen() {
    if (Sync.idbPromise) return Sync.idbPromise;
    Sync.idbPromise = new Promise(function (resolve) {
      try {
        if (!window.indexedDB) return resolve(null);
        var req = indexedDB.open('cp_songs_db', 1);
        req.onupgradeneeded = function () {
          var db = req.result;
          if (db && !db.objectStoreNames.contains('songs')) db.createObjectStore('songs', { keyPath: 'id' });
        };
        req.onsuccess = function () { resolve(req.result); };
        req.onerror = function () { resolve(null); };
        req.onblocked = function () { resolve(null); };
      } catch (e) { resolve(null); }
    });
    return Sync.idbPromise;
  }

  function idbAllSongs() {
    return idbOpen().then(function (db) {
      if (!db) return [];
      return new Promise(function (resolve) {
        try {
          var rq = db.transaction('songs', 'readonly').objectStore('songs').getAll();
          rq.onsuccess = function () { resolve((rq.result || []).map(function (r) { return C.normalizeSong(r); }).filter(function (r) { return !!r; })); };
          rq.onerror = function () { resolve([]); };
        } catch (e) { resolve([]); }
      });
    });
  }

  function idbPutSong(rec) {
    return idbOpen().then(function (db) {
      if (!db) return null;
      return new Promise(function (resolve) {
        try {
          var tx = db.transaction('songs', 'readwrite');
          tx.objectStore('songs').put(rec);
          tx.oncomplete = function () { resolve(rec); };
          tx.onerror = function () { resolve(null); };
        } catch (e) { resolve(null); }
      });
    });
  }

  function idbDelSong(id) {
    return idbOpen().then(function (db) {
      if (!db) return null;
      return new Promise(function (resolve) {
        try {
          var tx = db.transaction('songs', 'readwrite');
          tx.objectStore('songs').delete(id);
          tx.oncomplete = function () { resolve(true); };
          tx.onerror = function () { resolve(null); };
        } catch (e) { resolve(null); }
      });
    });
  }

  function findLocalSong(id) {
    var hit = null;
    (Sync.local || []).forEach(function (s) { if (s.id === id) hit = s; });
    return hit;
  }

  /* ---------- 노래 목록 화면 ---------- */
  function songStatusMsg(msg, cls) {
    if (!el.songStatus) return;
    el.songStatus.textContent = msg || '';
    el.songStatus.className = 'song-status' + (cls ? ' ' + cls : '');
  }

  function renderSongList() {
    if (el.songDesc) {
      el.songDesc.textContent = Sync.connected
        ? ('📡 ' + Sync.room + ' 방 노래 — 이 도장의 모든 기기에 바로 보여요. (파일 25MB까지)')
        : '한 번 올려 둔 노래는 다음 수업에도 그대로 써요. (파일 25MB까지 · 📡 연동하면 도장 전체가 함께 써요)';
    }
    if (!el.songList) return;
    var list = C.mergeSongs(Sync.local, Sync.songs);
    if (!list.length) { el.songList.innerHTML = ''; return; }
    el.songList.innerHTML = list.map(function (s) {
      var on = s.id === Tab.songId;
      var where = s.shared ? '📡 도장 공유' : '이 기기';
      return '<div class="song-row' + (on ? ' on' : '') + '" data-sid="' + esc(s.id) + '">' +
        '<span class="song-ico">🎵</span>' +
        '<div class="song-main"><b>' + esc(s.name) + '</b><small>' +
          C.formatSongTime(s.duration) + ' · ' + where + (on ? ' · 지금 선택됨' : '') +
        '</small></div>' +
        '<button class="pick" type="button" data-pick="' + esc(s.id) + '">' + (on ? '선택됨' : '선택') + '</button>' +
        '<button class="sdel" type="button" data-sdel="' + esc(s.id) + '" title="이 노래 지우기" aria-label="' + esc(s.name) + ' 지우기">🗑️</button>' +
      '</div>';
    }).join('');
  }

  function openSongs() {
    renderSongList();
    songStatusMsg(Sync.connected
      ? ('📡 ' + Sync.room + ' 방에 올리면 다른 기기에도 바로 보여요')
      : '올린 노래는 이 기기에 저장돼요');
    cpDisarmExit();
    el.songModal.classList.add('show');
    pushAux();
  }

  /* ---------- 노래 넣기 / 고르기 / 지우기 ---------- */
  function applySongSource(rec, opts) {
    opts = opts || {};
    if (Tab.yt.videoId) clearYouTube(true);
    stopMusic(true);
    Tab.beatOn = false;
    if (Tab.url && Tab.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(Tab.url); } catch (e) {} }
    var a = ensureAudio();
    a.loop = true;
    Tab.songId = rec.id;
    Tab.fileName = rec.name;
    Tab.songDuration = rec.duration || 0;
    Tab.url = rec.dataUrl;
    Tab.startAt = opts.offset || 0;
    a.src = rec.dataUrl;
    try { a.load(); } catch (e) {}
    if (opts.align) seekWhenLoaded(a, opts.align);
    renderTabataSettings();
    renderMusicSeek();
    renderSongList();
  }

  function seekWhenLoaded(a, pos) {
    var put = function () {
      try {
        var d = Number(a.duration);
        a.currentTime = (isFinite(d) && d > 0) ? (pos % d) : pos;
      } catch (e) {}
      a.removeEventListener('loadedmetadata', put);
    };
    if (a.readyState >= 1) put();
    else a.addEventListener('loadedmetadata', put);
  }

  function clearSong(silent) {
    var had = !!Tab.fileName;
    var ytOn = !!Tab.yt.videoId;
    if (ytOn) {
      /* 유튜브 재생 중에는 MP3 쪽만 조용히 정리 (유튜브는 그대로) */
      mp3ClearRaw(false);
    } else {
      stopMusic(true);
      mp3ClearRaw(false);
    }
    if (!ytOn) Tab.startAt = 0;
    /* 🎧 v42: ✕ 는 기본 비트도 끕니다 — 노래 없이 타이머·영어 코치만으로 진행 */
    if (!ytOn && beatState().on) beatSave({ idx: beatState().idx, auto: beatState().auto, shuffle: beatState().shuffle, on: false });
    renderTabataSettings();
    renderMusicSeek();
    renderSongList();
    if (!silent) {
      if (had) toast('노래를 뺐어요 — 노래 없이 진행합니다');
      publishSoon();
    }
  }

  function probeDuration(dataUrl, cb) {
    var done = false;
    var a = new Audio();
    var fin = function (d) {
      if (done) return;
      done = true;
      try { a.removeAttribute('src'); } catch (e) {}
      cb(isFinite(d) && d > 0 ? Math.round(d) : 0);
    };
    var tm = setTimeout(function () { fin(0); }, 8000);
    a.preload = 'metadata';
    a.addEventListener('loadedmetadata', function () { clearTimeout(tm); fin(Number(a.duration)); });
    a.addEventListener('error', function () { clearTimeout(tm); fin(0); });
    try { a.src = dataUrl; } catch (e) { clearTimeout(tm); fin(0); }
  }

  function addSongFile(file) {
    if (!file) return;
    var big = C.songSizeError(file.size);
    if (big) {
      songStatusMsg('⚠ ' + big, 'err');
      toast(big, 3400);
      return;
    }
    songStatusMsg('⏳ 노래를 읽는 중…');
    var reader = new FileReader();
    reader.onerror = function () { songStatusMsg('⚠ 파일을 읽지 못했어요 — 다른 파일로 해 보세요', 'err'); };
    reader.onload = function () {
      var dataUrl = String(reader.result || '');
      if (!dataUrl) { songStatusMsg('⚠ 파일을 읽지 못했어요', 'err'); return; }
      if (dataUrl.length > C.SYNC.SONG_MAX_CHARS) {
        songStatusMsg('⚠ 노래 파일이 너무 커요 (최대 25MB)', 'err');
        toast('노래 파일이 너무 커요 (최대 25MB)', 3200);
        return;
      }
      var name = C.songNameFromFile(file.name);
      probeDuration(dataUrl, function (dur) {
        var now = Date.now();
        var rec = {
          id: C.songId(name + '|' + (file.size || 0) + '|' + now),
          name: name,
          duration: dur,
          dataUrl: dataUrl,
          createdAt: now
        };
        idbPutSong(rec).then(function () { return idbAllSongs(); }).then(function (all) {
          Sync.local = all.length ? all : [rec];
          applySongSource(rec, {});
          publishSoon();
          if (Sync.connected && Sync.db) {
            songStatusMsg('⏳ 노래 올리는 중…');
            uploadSongToRoom(rec, function (shared) {
              if (shared) {
                songStatusMsg('✅ "' + name + '" 올림 — ' + Sync.room + ' 방 전체에 공유됐어요');
              } else {
                songStatusMsg('⚠ "' + name + '" 은 이 기기에만 저장됐어요 — 잠시 뒤 다시 올려 주세요', 'err');
              }
            });
          } else {
            songStatusMsg('✅ "' + name + '" 올림 — 이 기기에 저장했어요');
          }
          toast('🎵 ' + name + ' 준비 완료');
          renderSongList();
        });
      });
    };
    reader.readAsDataURL(file);
  }

  /* 노래 한 곡을 방(RTDB)에 올림 — 2MB가 넘으면 chunks/{i} 로 나눠 올려 25MB까지 됩니다 */
  function uploadSongToRoom(rec, cb) {
    cb = cb || function () {};
    var path = C.syncSongPath(Sync.room, rec.id);
    var meta = C.songMeta(rec);
    var dataUrl = String(rec.dataUrl || '');
    var base = { id: rec.id, name: rec.name, duration: rec.duration, createdAt: rec.createdAt };
    var chunks = dataUrl.length > C.SYNC.SONG_CHUNK_CHARS
      ? C.splitDataUrlChunks(dataUrl, C.SYNC.SONG_CHUNK_CHARS) : null;
    var done = function (ok) {
      try { Sync.db.ref(C.syncSongMetaPath(Sync.room) + '/' + rec.id).set(meta); } catch (e) {}
      cb(!!ok);
    };
    var job;
    try {
      if (!chunks) {
        base.dataUrl = dataUrl;
        job = Sync.db.ref(path).set(base);
      } else {
        base.chunkCount = chunks.length;
        job = Sync.db.ref(path).set(base).then(function () {
          var chain = Promise.resolve();
          chunks.forEach(function (part, i) {
            chain = chain.then(function () {
              var n = i + 1;
              var t = '⏳ 노래 올리는 중… (' + n + '/' + chunks.length + ')';
              songStatusMsg(t);
              if (n === 1) toast(t, 1800);
              return Sync.db.ref(path + '/chunks/' + i).set(part);
            });
          });
          return chain;
        });
      }
    } catch (e) {
      done(false);
      return;
    }
    if (!job || typeof job.then !== 'function') { done(false); return; }
    job.then(function () { done(true); }).catch(function () { done(false); });
  }

  function selectSong(id) {
    var hit = findLocalSong(id);
    if (hit) {
      applySongSource(hit, {});
      publishSoon();
      closeAux('song');
      toast('🎵 ' + C.songTitle(hit.name, hit.duration) + ' 선택', 2000);
      return;
    }
    if (!Sync.connected || !Sync.db) {
      toast('이 기기에 없는 노래예요 — 📡 연동으로 방에 들어가면 받을 수 있어요', 3000);
      return;
    }
    songStatusMsg('⏳ 도장 노래를 받는 중…');
    Sync.db.ref(C.syncSongPath(Sync.room, id)).once('value').then(function (snap) {
      var rec = C.joinDataUrlChunks(snap && snap.val());
      if (!rec || !rec.dataUrl) { songStatusMsg('⚠ 노래를 받지 못했어요', 'err'); return; }
      idbPutSong(rec).then(function () { return idbAllSongs(); }).then(function (all) {
        Sync.local = all;
        applySongSource(rec, {});
        publishSoon();
        renderSongList();
        songStatusMsg('✅ "' + rec.name + '" 받았어요');
      });
      closeAux('song');
      toast('🎵 ' + C.songTitle(rec.name, rec.duration) + ' 선택', 2000);
    }).catch(function () { songStatusMsg('⚠ 노래를 받지 못했어요', 'err'); });
  }

  function deleteSong(id) {
    var rec = findLocalSong(id) || (Sync.songs || []).filter(function (s) { return s.id === id; })[0];
    Sync.local = (Sync.local || []).filter(function (s) { return s.id !== id; });
    if (el.songList) {
      var row = el.songList.querySelector('.song-row[data-sid="' + id.replace(/"/g, '') + '"]');
      if (row) row.remove();
    }
    if (Tab.songId === id) clearSong(true);
    idbDelSong(id);
    if (Sync.connected && Sync.db) {
      try {
        Sync.db.ref(C.syncSongPath(Sync.room, id)).remove();
        Sync.db.ref(C.syncSongMetaPath(Sync.room) + '/' + id).remove();
      } catch (e) {}
    }
    Sync.songs = (Sync.songs || []).filter(function (s) { return s.id !== id; });
    renderSongList();
    songStatusMsg('🗑️ ' + (rec ? '"' + rec.name + '" ' : '') + '지웠어요');
    toast('🗑️ 노래를 지웠어요');
  }

  function armSongDelete(btn) {
    var id = btn.getAttribute('data-sdel');
    if (App.armSong !== id) {
      App.armSong = id;
      btn.classList.add('arm');
      btn.textContent = '정말?';
      clearTimeout(App._armSongTm);
      App._armSongTm = setTimeout(function () {
        App.armSong = null;
        if (btn.isConnected) { btn.classList.remove('arm'); btn.textContent = '🗑️'; }
      }, 2600);
      return;
    }
    App.armSong = null;
    deleteSong(id);
  }

  function initSync() {
    Sync.senderId = syncSender();
    syncPill();
    idbAllSongs().then(function (all) { Sync.local = all; renderSongList(); });
    var saved = readSyncSaved();
    if (el.syncRoom) el.syncRoom.value = saved.room;
    renderSongList();
    if (saved.on && saved.room) syncConnect(saved.room, true);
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

  /* ✏️ v38 — 종목 이름 바꾸기 도우미 */
  function nameOf(id, base) {
    var n = App.names[String(id)];
    return n || base;
  }
  function isRenamed(id) { return !!App.names[String(id)]; }

  /* 이름 고치는 줄: 줄 전체를 입력칸으로 바꿔 좁은 화면에서도 안 넘칩니다 */
  function editingRowHTML(id, name, attr) {
    return '<div class="mrow editing" ' + attr + '>' +
      '<div class="rmain editing">' +
        '<input class="rname" type="text" maxlength="' + C.NAME_MAX + '" value="' + esc(name) + '"' +
          ' placeholder="' + esc(name) + '" aria-label="종목 이름 수정" autocomplete="off" enterkeyhint="done" spellcheck="false">' +
        '<div class="redit">' +
          '<button class="rbtn ok" data-nsave="' + esc(id) + '" title="저장 (Enter)" aria-label="이름 저장">✔</button>' +
          '<button class="rbtn" data-ncancel="' + esc(id) + '" title="취소 (Esc)" aria-label="이름 수정 취소">✕</button>' +
          (isRenamed(id) ? '<button class="rbtn undo" data-nrestore="' + esc(id) + '" title="원래 이름으로" aria-label="원래 이름으로">↺</button>' : '') +
        '</div>' +
      '</div>' +
      '</div>';
  }

  /* 평소 줄의 이름 칸 (바꾼 이름이면 ✏️ 표시) */
  function nameMain(id, name, small) {
    return '<div class="rmain"><b>' + esc(name) +
      (isRenamed(id) ? ' <i class="rnmark" title="이름을 바꿨습니다">✏️</i>' : '') +
      '</b>' + small + '</div>';
  }

  function penBtn(id, name) {
    return '<button class="pen" data-edit="' + esc(id) + '" title="이름 수정" aria-label="' + esc(name) + ' 이름 수정">✏️</button>';
  }

  function renderManager() {
    var myC = myCustom();
    var off = myDisabled();
    var hid = myHidden();
    /* 기본 종목도 바꾼 이름으로 보여 줍니다 (그림·난이도는 그대로) */
    var base = C.applyNames(C.baseDeck(App.mode), App.names);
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
    renderRenamedBar();
    renderFormChips();
    markForm();

    /* 내 종목 */
    if (!myC.length) {
      el.customList.innerHTML = '';
    } else {
      el.customList.innerHTML = myC.map(function (c) {
        var cat = C.categoryById(c.cat);
        var name = nameOf(c.id, c.name);
        if (App.editId === String(c.id)) return editingRowHTML(c.id, name, 'data-cid="' + esc(c.id) + '"');
        return '<div class="mrow" data-cid="' + esc(c.id) + '">' +
          (App.mode === 'rope' ? '' : '<span class="remoji">' + esc(c.emoji || '🥋') + '</span>') +
          nameMain(c.id, name, '<small>' + (c.boss ? '<span class="bossmark">🔥BOSS</span> · ' : '') + cat.icon + ' ' + cat.label + ' · ' + esc(c.target) + (c.scale ? ' (난이도 자동 조정)' : '') + ' · ' + tierLine(c) + '</small>') +
          penBtn(c.id, name) +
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
        if (App.editId === String(e.id)) { html += editingRowHTML(e.id, e.name, 'data-bid="' + e.id + '"'); return; }
        html += '<div class="mrow" data-bid="' + e.id + '">' +
          (App.mode === 'rope' ? '' : '<span class="remoji">' + exerciseThumb(e.id, e.emoji) + '</span>') +
          nameMain(e.id, e.name, '<small>' + (e.boss ? '<span class="bossmark">🔥BOSS</span> · ' : '') + builtinLine(e) + '</small>') +
          penBtn(e.id, e.name) +
          '<button class="toggle' + (on ? ' on' : '') + '" data-toggle="' + e.id + '">' + (on ? '사용 중' : '꺼짐') + '</button>' +
          '<button class="del ico" data-bdel="' + e.id + '" title="목록에서 지우기" aria-label="' + esc(e.name) + ' 목록에서 지우기">🗑️</button>' +
          '</div>';
      });
    });
    el.builtinList.innerHTML = html || '<div class="mrow"><div class="rmain"><small>검색 결과가 없어요</small></div></div>';
  }

  /* ✏️ v38 — 이름 바꾸기: 요약 줄 · 편집 시작/저장/취소/원래대로 */
  function renderRenamedBar() {
    if (!el.renamedBar) return;
    var n = C.nameMapSize(App.names);
    el.renamedBar.hidden = !n;
    if (el.renamedCount) el.renamedCount.textContent = n;
  }

  function startEditName(id) {
    App.editId = String(id);
    App.armDel = null;
    renderManager();
    var inp = el.mgrModal ? el.mgrModal.querySelector('.mrow.editing .rname') : null;
    if (inp) { try { inp.focus(); inp.select(); } catch (e) {} }
    Sfx.tap();
  }

  function stopEditName() {
    if (!App.editId) return;
    App.editId = '';
    renderManager();
  }

  /* 종목 id의 원래 이름 (기본 종목은 둘 다 뒤져 봅니다 · 내 종목 포함) */
  function originalNameOf(id) {
    id = String(id);
    var modes = ['circuit', 'rope'];
    for (var i = 0; i < modes.length; i++) {
      var b = C.baseDeck(modes[i]).filter(function (e) { return String(e.id) === id; })[0];
      if (b) return b.name;
      var c = (App.custom[modes[i]] || []).filter(function (x) { return String(x.id) === id; })[0];
      if (c) return c.name;
    }
    return '';
  }

  /* 저장 — 원래 이름과 같아지면 저장값을 지워 '바꿈 없음'으로 돌립니다 */
  function saveName(id) {
    id = String(id);
    var inp = el.mgrModal ? el.mgrModal.querySelector('.mrow.editing .rname') : null;
    var res = C.checkExerciseName(inp ? inp.value : '');
    var orig = originalNameOf(id);
    if (!res.ok) {
      toast('⚠ ' + res.error);
      if (inp) { try { inp.focus(); } catch (e) {} }
      return;
    }
    if (!orig) { App.editId = ''; renderManager(); return; }
    if (res.name === orig) delete App.names[id];
    else App.names[id] = res.name;
    App.editId = '';
    saveNames();
    renderManager();
    refreshVisibleNames();
    updateHeader();
    toast(res.name === orig ? '↩️ "' + orig + '" 원래 이름으로 돌아왔어요' : '✏️ 이름을 바꿨어요 — ' + res.name, 2400);
    Sfx.tap();
  }

  function restoreName(id) {
    id = String(id);
    delete App.names[id];
    App.editId = '';
    saveNames();
    renderManager();
    refreshVisibleNames();
    updateHeader();
    Sfx.tap();
    toast('↩️ 원래 이름으로 돌아왔어요');
  }

  function restoreAllNames() {
    if (!C.nameMapSize(App.names)) return;
    App.names = {};
    App.editId = '';
    saveNames();
    renderManager();
    refreshVisibleNames();
    updateHeader();
    Sfx.tap();
    toast('↩️ 종목 이름을 모두 원래대로 돌렸어요', 2400);
  }

  /* 지금 화면에 떠 있는 카드·타바타 이름도 바로 바꿉니다 (그림은 id 그대로) */
  function deckNameMap() {
    var map = {};
    ['circuit', 'rope'].forEach(function (m) {
      C.applyNames(C.baseDeck(m), App.names).forEach(function (e) { map[e.id] = e.name; });
      (App.custom[m] || []).forEach(function (c) { map[c.id] = nameOf(c.id, c.name); });
    });
    return map;
  }
  function refreshVisibleNames() {
    var map = deckNameMap();
    (App.cards || []).forEach(function (c) { if (c && map[c.id]) c.name = map[c.id]; });
    var q = App.tabataQueue || [];
    var qChanged = false;
    q.forEach(function (e) {
      if (e && map[e.id] && e.name !== map[e.id]) { e.name = map[e.id]; qChanged = true; }
    });
    if (App.phase === 'dealt' || App.phase === 'dealing') {
      renderStage();
      requestAnimationFrame(function () { layout(); });
    }
    if (qChanged) {
      Tab.stationsSig = '';
      if (el.tabExArt) el.tabExArt.dataset.ex = '';
      renderTabataQueue();
      if (App.view === 'tabata') renderTabataDisplay();
    }
  }

  /* 목록 안의 ✏️·✔·✕·↺ 클릭 (내 종목·기본 종목 공통) */
  function managerNameClick(e) {
    var t = e.target;
    if (!t || !t.closest) return false;
    var ed = t.closest('[data-edit]');
    if (ed) { startEditName(ed.getAttribute('data-edit')); return true; }
    var sv = t.closest('[data-nsave]');
    if (sv) { saveName(sv.getAttribute('data-nsave')); return true; }
    if (t.closest('[data-ncancel]')) { stopEditName(); return true; }
    var rs = t.closest('[data-nrestore]');
    if (rs) { restoreName(rs.getAttribute('data-nrestore')); return true; }
    return false;
  }

  function managerNameKey(e) {
    if (!App.editId) return;
    if (e.key === 'Enter') { e.preventDefault(); saveName(App.editId); }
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
    cpDisarmExit();
    el.mgrModal.classList.add('show');
    if (!fromHistory) pushNav('play');
    setTimeout(function () { try { el.fName.focus(); } catch (e) {} }, 60);
  }
  function closeManager(fromHistory) {
    var wasOpen = el.mgrModal.classList.contains('show');
    el.mgrModal.classList.remove('show');
    App.armDel = null;
    App.editId = '';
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
   * 📝 단어 게임 (v31) — 🔤 단어 맞추기 · 🤸 몸으로 말해요
   *   · 메인 메뉴 → 주제 선택(과일·동물·물건·랜덤) → 설정 → 인게임 → 순위
   *   · 카드 3D 뒤집기 · 구름 힌트 ①~④ · 글자수 ○ · 팀 점수
   *   · 몸으로 말해요: 팀 선택 → 3·2·1 → 카드 뒤집기(그림+단어) · 타이머 · 정답/패스
   * ======================================================= */
  var Wg = {
    screen: 'menu',
    questions: [],
    qi: 0,
    qstate: [],
    counting: false,
    countTok: 0,
    countTimer: 0,
    finishTimer: 0,
    lastElapsed: 0,
    timer: { status: 'idle', leftMs: 0, endsAt: 0, loop: 0, lastSec: -1 },
    turnTeam: '', usedIds: {},
    doneTeams: [],
    prevRanks: null,
    roundEnded: false,
    rankKind: '',
    solved: 0,
    catalogTopic: 'fruit',
    catalogDiff: 'all'
  };

  var WG_SCREENS = ['menu', 'catalog', 'topics', 'setup', 'guess', 'quiz', 'charpick', 'charade'];

  function loadWord() {
    var raw = null;
    try { raw = JSON.parse(safeGet(LS.word) || 'null'); } catch (e) {}
    var st = C.wordNormalizeStore(raw);
    App.word = {
      mode: wordNormalizeMode((raw && raw.mode) || 'guess'),
      topic: st.topic, diff: st.diff, count: st.count, time: st.time, teamless: !!st.teamless,
      teams: st.teams.map(function (t) { return { id: t.id, name: t.name, score: 0 }; })
    };
  }

  function saveWord() {
    var w = App.word;
    if (!w) return;
    safeSet(LS.word, JSON.stringify({
      v: 1, mode: w.mode, topic: w.topic, diff: w.diff, count: w.count, teamless: !!w.teamless,
      teams: (w.teams || []).map(function (t) { return { name: t.name }; }),
      time: { on: !!w.time.on, sec: w.time.sec }
    }));
  }

  /* 팀 없이 (점수·순위표 없이) 즐기기 */
  function wordTeamless() { return !!(App.word && App.word.teamless); }

  function wordModeLabel(mode) {
    return mode === 'charades' ? '🤸 몸으로 말해요' : (mode === 'quiz' ? '❓ 스무고개' : '🔤 단어 맞추기');
  }
  function wordNormalizeMode(m) {
    return m === 'charades' ? 'charades' : (m === 'quiz' ? 'quiz' : 'guess');
  }
  function wordTopicLabel(topic) {
    if (topic === 'random') return '🎲 랜덤';
    var t = C.wordTopic(topic);
    return t ? (t.emoji + ' ' + t.label) : '';
  }
  function wordDiffLabel(diff) {
    var d = C.wordDiff(diff);
    return d ? (d.emoji + ' ' + d.label) : '';
  }
  function wordFreshState() { return { revealed: false, chars: false, hints: 0, answer: false, awarded: '', flip: false }; }
  function wordCur() { return Wg.questions[Wg.qi] || null; }
  function wordCurState() { return Wg.qstate[Wg.qi] || null; }
  function wordTeamById(id) {
    return (App.word.teams || []).filter(function (t) { return t.id === id; })[0] || null;
  }

  /* ---------- 화면 전환 ---------- */
  function wordSetScreen(name) {
    Wg.screen = name;
    var map = { menu: el.wgMenu, catalog: el.wgCatalog, topics: el.wgTopics, setup: el.wgSetup, guess: el.wgGuess, quiz: el.wgQuiz, charpick: el.wgCharPick, charade: el.wgCharade };
    WG_SCREENS.forEach(function (k) { if (map[k]) map[k].hidden = (k !== name); });
    if (el.viewWord) el.viewWord.dataset.screen = name;
    renderWord();
  }

  /* =========================================================
   * 🎵 단어 게임 배경음악 (v37)
   *   · 흐르는 곳: 🔤 단어 맞추기 · ❓ 스무고개 · 🤸 몸으로 말해요 (도구 › 단어 게임)
   *   · 멈추는 곳: 메뉴·주제 고르기·설정·팀 선택, 게임이 끝나 순위/완료 창이 뜰 때,
   *              메인메뉴로 나갈 때, 바탕화면·다른 앱으로 전환할 때(즉시)
   *   · 들어갈 때 그 모드의 '최적 볼륨'(몸으로 말해요 40% · 나머지 25%)을 자동으로 넣고,
   *     내가 직접 맞춘 모드는 그 값을 그대로 씁니다.
   *   · 자주 불러도 안전합니다(이미 흐르면 그대로).
   * ======================================================= */
  function wordBgmSync() {
    if (typeof Bgm === 'undefined') return;
    var mode = bgmActiveMode();
    var modalOpen = (el.wgRankModal && !el.wgRankModal.hidden) || (el.wgScoreModal && !el.wgScoreModal.hidden);
    var play = !!mode && !Wg.roundEnded && !modalOpen;
    if (!play) {
      App.bgmModeApplied = '';
      Bgm.stop();
      return;
    }
    if (App.bgmModeApplied !== mode) {
      App.bgmModeApplied = mode;
      App.bgmVolume = bgmModeVolume(mode);
      Bgm.setVolume(App.bgmVolume);
    }
    Bgm.start();
  }

  /* 효과음·카운트다운·자명종·정답 소리 동안 배경음악만 잠깐 낮추기 (덕킹) */
  function wordDuck(ms) {
    if (typeof Bgm === 'undefined') return;
    if (Bgm.state().playing) Bgm.duck(ms);
  }

  function renderWord() {
    if (!el.viewWord) return;
    if (App.view !== 'dice' || App.tool !== 'word') return;
    if (Wg.screen === 'setup') renderWordSetup();
    else if (Wg.screen === 'catalog') renderWordCatalog();
    else if (Wg.screen === 'topics') el.wgTopicsMode.textContent = wordModeLabel(App.word.mode);
    else if (Wg.screen === 'guess') renderWordGuess();
    else if (Wg.screen === 'quiz') renderWordQuiz();
    else if (Wg.screen === 'charpick') renderWordCharPick();
    else if (Wg.screen === 'charade') renderWordCharade();
    wordBgmSync();
  }

  /* ---------- 📚 단어 종류 (300개 그림 도감) ---------- */
  function wordCatalogCard(item) {
    var art = item.art || (C.wordArt ? C.wordArt(item.word) : '');
    var d = C.wordDiff(item.diff) || { emoji: '', label: item.diff || '' };
    var pic = art
      ? '<img class="word-art-img wg-cat-art" src="' + esc(art) + '" alt="' + esc(item.word) + '" loading="lazy" decoding="async" draggable="false">'
      : '<span class="wg-cat-emoji" role="img" aria-label="' + esc(item.word) + '">' + esc(item.emoji) + '</span>';
    return '<div class="wg-cat-card" data-word="' + esc(item.word) + '" data-diff="' + esc(item.diff) + '">' +
      '<span class="wg-cat-pic' + (art ? ' has-art' : '') + '">' + pic + '</span>' +
      '<b class="wg-cat-word">' + esc(item.word) + '</b>' +
      '<span class="wg-cat-diff ' + esc(item.diff) + '">' + esc(d.emoji + ' ' + d.label) + '</span>' +
      '</div>';
  }

  function renderWordCatalog() {
    if (!el.wgCatalog) return;
    var topic = Wg.catalogTopic || 'fruit';
    var diff = Wg.catalogDiff || 'all';
    var all = C.WORD_ITEMS || [];
    var list = all.filter(function (x) { return x.topic === topic && (diff === 'all' || x.diff === diff); });
    $$('#wgCatalogTabs .wg-cat-tab').forEach(function (b) {
      var on = b.dataset.topic === topic;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    $$('#wgCatalogDiffs .wg-cat-diff-chip').forEach(function (b) {
      b.classList.toggle('on', b.dataset.diff === diff);
    });
    if (el.wgCatalogCount) el.wgCatalogCount.textContent = (diff === 'all' ? topicLabelCount(topic) + '개' : list.length + '개');
    if (el.wgCatalogGrid) el.wgCatalogGrid.innerHTML = list.map(wordCatalogCard).join('');
  }
  function topicLabelCount(topic) {
    return (C.WORD_ITEMS || []).filter(function (x) { return x.topic === topic; }).length;
  }

  function wordCancelCountdown() {
    Wg.countTok++;
    clearTimeout(Wg.countTimer);
    Wg.counting = false;
    if (el.wgCount) el.wgCount.hidden = true;
  }

  /* 남은 타이머·카운트다운·모달 정리 (도구 화면을 떠날 때) */
  function wordHush() {
    wordCancelCountdown();
    clearTimeout(Wg.finishTimer);
    if (Wg.timer.status === 'running') {
      Wg.timer.leftMs = Math.max(0, Wg.timer.endsAt - Date.now());
      Wg.timer.status = 'paused';
    }
    clearTimeout(Wg.timer.loop);
    if (el.wgScoreModal) el.wgScoreModal.hidden = true;
    if (el.wgRankModal) el.wgRankModal.hidden = true;
    /* 🎵 도구 화면을 떠나면 배경음악은 바로 끔니다 */
    App.bgmModeApplied = '';
    if (typeof Bgm !== 'undefined') Bgm.hardStop();
  }

  function wordGoMenu() {
    wordCancelCountdown();
    clearTimeout(Wg.finishTimer);
    clearTimeout(Wg.timer.loop);
    Wg.timer.status = 'idle'; Wg.timer.leftMs = 0; Wg.timer.endsAt = 0; Wg.timer.lastSec = -1;
    Wg.questions = []; Wg.qstate = []; Wg.qi = 0;
    Wg.turnTeam = ''; Wg.doneTeams = []; Wg.prevRanks = null; Wg.roundEnded = false; Wg.rankKind = ''; Wg.usedIds = {};
    if (el.wgScoreModal) el.wgScoreModal.hidden = true;
    if (el.wgRankModal) el.wgRankModal.hidden = true;
    wordSetScreen('menu');
  }

  function wordPickMode(mode) {
    App.word.mode = wordNormalizeMode(mode);
    saveWord();
    wordSetScreen('topics');
  }

  function wordPickTopic(topic) {
    App.word.topic = C.wordNormalizeTopic(topic);
    saveWord();
    wordSetScreen('setup');
  }

  /* ---------- 설정 화면 ---------- */
  function renderWordSetup() {
    var w = App.word;
    el.wgSetupInfo.textContent = wordModeLabel(w.mode) + ' · ' + wordTopicLabel(w.topic);
    el.wgCountVal.value = String(w.count);
    el.wgCountMinus.disabled = w.count <= C.WORD_COUNT_MIN;
    el.wgCountPlus.disabled = w.count >= C.WORD_COUNT_MAX;
    $$('#wgDiffChips button').forEach(function (b) { b.classList.toggle('on', b.dataset.diff === w.diff); });
    var teams = w.teams || [];
    var off = wordTeamless();
    el.wgTeamList.innerHTML = teams.map(function (t) {
      return '<div class="wg-team-row" data-team="' + esc(t.id) + '">' +
        '<input type="text" maxlength="' + C.WORD_TEAM_NAME_MAX + '" value="' + esc(t.name) + '" aria-label="팀 이름" autocomplete="off" spellcheck="false">' +
        '<button type="button" class="wg-team-del" aria-label="' + esc(t.name) + ' 삭제"' + (teams.length <= C.WORD_TEAM_MIN ? ' disabled' : '') + '>✕</button>' +
        '</div>';
    }).join('');
    el.wgTeamList.classList.toggle('off', off);
    el.wgTeamAdd.disabled = off || teams.length >= C.WORD_TEAM_MAX;
    if (el.wgTeamNone) {
      el.wgTeamNone.classList.toggle('on', off);
      el.wgTeamNone.setAttribute('aria-pressed', off ? 'true' : 'false');
      el.wgTeamNone.textContent = off ? '🚫 팀 없이 하는 중' : '🚫 팀 없음 (개인전)';
    }
    if (el.wgTeamNoneHint) el.wgTeamNoneHint.hidden = !off;
    el.wgTimeCard.hidden = w.mode !== 'charades';
    var parts = C.wordTimeParts(w.time.sec);
    el.wgTimeMin.value = String(parts.min);
    el.wgTimeSec.value = String(parts.sec);
    el.wgTimeNone.checked = !w.time.on;
    el.wgTimeNoneWrap.classList.toggle('on', !w.time.on);
    el.wgTimeRow.classList.toggle('off', !w.time.on);
  }

  function wordNudgeCount(d) {
    App.word.count = C.wordNormalizeCount((App.word.count || 0) + d);
    saveWord(); Sfx.tap(); renderWordSetup();
  }

  /* 문제 개수 숫자를 직접 입력 (3 ~ 100) */
  function wordSetCountInput(raw) {
    App.word.count = C.wordNormalizeCount(raw);
    saveWord();
    if (el.wgCountVal) el.wgCountVal.value = String(App.word.count);
    el.wgCountMinus.disabled = App.word.count <= C.WORD_COUNT_MIN;
    el.wgCountPlus.disabled = App.word.count >= C.WORD_COUNT_MAX;
  }

  function wordToggleTeamless() {
    App.word.teamless = !wordTeamless();
    saveWord(); Sfx.tap();
    renderWordSetup();
  }

  function wordSetDiff(diff) {
    App.word.diff = C.wordNormalizeDiff(diff);
    saveWord(); Sfx.tap(); renderWordSetup();
  }

  function wordTeamAdd() {
    var next = C.wordAddTeam(App.word.teams);
    if (next.length === App.word.teams.length) return;
    App.word.teams = next; saveWord(); Sfx.tap(); renderWordSetup();
  }

  function wordTeamDel(id) {
    var next = C.wordRemoveTeam(App.word.teams, id);
    if (next.length === App.word.teams.length) return;
    App.word.teams = next; saveWord(); Sfx.tap(); renderWordSetup();
  }

  function wordTeamRename(id, name, commit) {
    var next = (App.word.teams || []).map(function (t) {
      return t.id === id ? { id: t.id, name: String(name == null ? '' : name).slice(0, C.WORD_TEAM_NAME_MAX), score: t.score } : t;
    });
    App.word.teams = next;
    if (commit) {
      App.word.teams = C.wordNormalizeTeams(App.word.teams);
      renderWordSetup();
    }
    saveWord();
  }

  function wordTimeFromInputs() {
    var sec = C.wordParseMinSec(el.wgTimeMin.value, el.wgTimeSec.value);
    App.word.time = { on: !el.wgTimeNone.checked, sec: sec };
    saveWord();
  }

  function wordSetTimeNone(off) {
    App.word.time = { on: !off, sec: App.word.time.sec };
    saveWord();
    renderWordSetup();
  }

  /* ---------- 게임 시작 · 카운트다운 ---------- */
  function wordBuildQuestions() {
    Wg.questions = C.pickWordQuestions(App.word.topic, App.word.diff, App.word.count, Math.random);
    Wg.qstate = Wg.questions.map(function () { return wordFreshState(); });
    Wg.qi = 0;
  }

  function wordResetScores() {
    App.word.teams = C.wordNormalizeTeams(App.word.teams).map(function (t) {
      return { id: t.id, name: t.name, score: 0 };
    });
    App.word.teams = C.wordNormalizeTeams(App.word.teams);
  }

  function wordStart() {
    Sfx.unlock();
    App.word.teams = C.wordNormalizeTeams(App.word.teams);
    saveWord();
    wordCancelCountdown();
    clearTimeout(Wg.finishTimer);
    clearTimeout(Wg.timer.loop);
    Wg.timer.status = 'idle'; Wg.timer.lastSec = -1;
    wordResetScores();
    Wg.usedIds = {};
    wordBuildQuestions();
    Wg.turnTeam = ''; Wg.doneTeams = []; Wg.prevRanks = null; Wg.roundEnded = false; Wg.rankKind = '';
    if (el.wgScoreModal) el.wgScoreModal.hidden = true;
    if (el.wgRankModal) el.wgRankModal.hidden = true;
    if (!Wg.questions.length) { toast('이 주제·난이도에는 단어가 없어요'); return; }
    if (App.word.mode === 'charades') {
      if (wordTeamless()) {
        /* 개인전: 팀 선택 건너뛰고 바로 시작 */
        wordStartTurn('');
      } else {
        wordSetScreen('charpick');
      }
    } else if (App.word.mode === 'quiz') {
      wordSetScreen('quiz');
      renderWordQuiz(true);
    } else {
      wordSetScreen('guess');
      wordCountdown();
      renderWordGuess();
    }
  }

  function wordCountdown(done) {
    wordCancelCountdown();
    var tok = Wg.countTok = Wg.countTok + 1;
    Wg.counting = true;
    el.wgCount.hidden = false;
    el.wgCount.classList.remove('go');
    /* 배경음악은 카운트다운 동안 잠깐 작게 (시작! 소리와 겹치지 않게) */
    wordDuck(2900);
    var seq = ['3', '2', '1', '시작!'];
    var hold = [700, 700, 700, 620];
    var i = 0;
    function paint(d) {
      el.wgCountNum.textContent = d;
      el.wgCount.classList.toggle('go', d === '시작!');
      el.wgCountNum.style.animation = 'none';
      void el.wgCountNum.offsetWidth;
      el.wgCountNum.style.animation = '';
    }
    function step() {
      if (tok !== Wg.countTok) return;
      if (i >= seq.length) {
        el.wgCount.hidden = true;
        Wg.counting = false;
        if (typeof done === 'function') done();
        renderWord();
        return;
      }
      paint(seq[i]);
      if (seq[i] === '시작!') Sfx.wordReveal(); else Sfx.countdown();
      Wg.lastElapsed = hold[i];
      i++;
      Wg.countTimer = setTimeout(step, hold[i - 1]);
    }
    step();
  }

  /* ---------- 🔤 단어 맞추기 ---------- */
  /* 문제를 바꿀 때는 애니메이션 없이 바로 뒷면으로 (다음 단어가 절대 보이지 않게) */
  /* 카드 앞면 그림 — 3D 일러스트(assets/word-art/*.webp)가 있으면 이미지로, 없으면 이모지로 */
  function wordArtInto(node, q) {
    if (!node || !q) return;
    var art = q.art || (C.wordArt ? C.wordArt(q.word) : '');
    if (art) {
      if (node.getAttribute('data-art') !== art) {
        node.innerHTML = '';
        var img = document.createElement('img');
        img.className = 'word-art-img';
        img.src = art;
        img.alt = q.word;
        img.draggable = false;
        img.decoding = 'async';
        node.appendChild(img);
        node.setAttribute('data-art', art);
      }
      node.classList.add('has-art');
    } else {
      node.textContent = q.emoji;
      node.removeAttribute('data-art');
      node.classList.remove('has-art');
    }
  }

  function wordSnapCard(node) {
    if (!node) return;
    node.classList.add('snap');
    void node.offsetWidth;
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { node.classList.remove('snap'); });
    });
  }

  function renderWordGuess(instant) {
    var q = wordCur(), st = wordCurState();
    if (!q || !st) return;
    var w = App.word;
    var teamless = wordTeamless();
    el.wgGuessMeta.textContent = wordTopicLabel(w.topic) + ' · ' + wordDiffLabel(w.diff);
    el.wgGuessProg.textContent = (Wg.qi + 1) + ' / ' + Wg.questions.length;
    var wasOpen = el.wgGuessCard.classList.contains('open');
    if (instant || (!st.revealed && wasOpen)) wordSnapCard(el.wgGuessCard);
    el.wgGuessCard.classList.toggle('open', !!st.revealed);
    el.wgGuessCard.classList.toggle('busy', Wg.counting);
    el.wgGuessTopicTag.textContent = wordTopicLabel(q.topic);
    wordArtInto(el.wgGuessEmoji, q);
    var n = C.wordCharCount(q.word);
    // 글자수 동그라미 — 최대 3개 (4글자 이상은 3개 + …)
    el.wgGuessChars.style.setProperty('--n', n);
    if (st.chars) {
      var dots = '';
      C.wordCircles(q.word).forEach(function () { dots += '<span></span>'; });
      if (C.wordCircleMore(q.word)) dots += '<span class="wg-more">…</span>';
      el.wgGuessChars.innerHTML = dots;
      el.wgGuessChars.hidden = false;
    } else {
      el.wgGuessChars.innerHTML = '';
      el.wgGuessChars.hidden = true;
    }
    // 정답 단어
    el.wgGuessAnswer.textContent = q.word;
    el.wgGuessAnswer.style.setProperty('--n', n);
    el.wgGuessAnswer.hidden = !st.answer;
    el.wgGuessTip.textContent = st.revealed ? '' : '카드를 눌러 그림을 열어요';
    // 버튼 상태
    var lock = !st.revealed || Wg.counting;
    el.wgCharsBtn.disabled = lock;
    el.wgHintBtn.disabled = lock || st.hints >= q.hints.length;
    el.wgAnswerBtn.disabled = lock || !!st.answer;
    el.wgCharsBtn.classList.toggle('on', !!st.chars);
    el.wgHintBtn.textContent = st.hints >= q.hints.length ? '☁️ 힌트 끝' : '☁️ 힌트';
    el.wgAnswerBtn.classList.toggle('on', !!st.answer);
    // 구름 힌트 ①~④ (① 오른쪽 위 → ② 오른쪽 아래 → ③ 왼쪽 위 → ④ 왼쪽 아래)
    $$('#wgGuessStage .wg-cloud').forEach(function (c) {
      var slot = Number(c.dataset.slot);
      var show = !!st.revealed && st.hints >= slot;
      c.hidden = !show;
      var p = c.querySelector('p');
      if (p) p.textContent = show ? (q.hints[slot - 1] || '') : '';
      var badge = c.querySelector('i');
      if (badge) badge.textContent = String(slot);
    });
    // 점수 현황 버튼 · 정답 팀 버튼 (팀 없이 할 때는 둘 다 없음)
    if (el.wgGuessScoreBtn) el.wgGuessScoreBtn.hidden = teamless;
    if (st.answer && !teamless) {
      el.wgTeamAward.hidden = false;
      el.wgTeamAward.innerHTML = (App.word.teams || []).map(function (t) {
        return '<button type="button" class="wg-award-btn' + (st.awarded === t.id ? ' on' : '') + '" data-team="' + esc(t.id) + '">' +
          esc(t.name) + ' <b>+1</b></button>';
      }).join('');
    } else {
      el.wgTeamAward.hidden = true;
      el.wgTeamAward.innerHTML = '';
    }
    el.wgGuessPrev.disabled = Wg.counting || Wg.qi <= 0;
    el.wgGuessNext.disabled = Wg.counting;
    el.wgGuessNext.textContent = Wg.qi >= Wg.questions.length - 1 ? (teamless ? '끝 ▶' : '결과 보기 ▶') : '다음 ▶';
    el.viewWord.dataset.card = st.revealed ? 'open' : 'closed';
  }

  function wordGuessFlip() {
    if (Wg.counting) return;
    var st = wordCurState();
    if (!st || st.revealed) return;
    st.revealed = true;
    Sfx.wordFlip();
    renderWordGuess();
  }

  function wordGuessChars() {
    var st = wordCurState();
    if (!st || !st.revealed || Wg.counting) return;
    st.chars = !st.chars;
    Sfx.tap();
    renderWordGuess();
  }

  function wordGuessHint() {
    var q = wordCur(), st = wordCurState();
    if (!q || !st || !st.revealed || Wg.counting) return;
    if (st.hints >= q.hints.length) return;
    st.hints++;
    Sfx.wordHint();
    renderWordGuess();
  }

  function wordGuessAnswer() {
    var st = wordCurState();
    if (!st || !st.revealed || st.answer || Wg.counting) return;
    st.answer = true;
    Sfx.wordReveal();
    wordDuck(1400);
    renderWordGuess();
  }

  function wordGuessAward(teamId) {
    if (wordTeamless()) return;
    var st = wordCurState();
    if (!st || !st.answer) return;
    if (!wordTeamById(teamId)) return;
    clearTimeout(Wg.finishTimer);
    if (st.awarded !== teamId) {
      if (st.awarded) App.word.teams = C.wordAddScore(App.word.teams, st.awarded, -1);
      App.word.teams = C.wordAddScore(App.word.teams, teamId, 1);
      st.awarded = teamId;
      Sfx.wordCorrect();
    }
    renderWordGuess();
    /* 점수를 주면 확인 연출 0.45초 뒤 자동으로 다음 문제 (마지막 문제면 결과) */
    var at = Wg.qi;
    Wg.finishTimer = setTimeout(function () {
      if (Wg.screen !== 'guess' || Wg.qi !== at) return;
      if (Wg.qi >= Wg.questions.length - 1) wordEndGuess();
      else wordGuessNav(1);
    }, 450);
  }

  function wordGuessNav(d) {
    if (Wg.counting) return;
    clearTimeout(Wg.finishTimer);
    var next = Wg.qi + d;
    if (next < 0) return;
    if (next >= Wg.questions.length) {
      wordEndGuess();
      return;
    }
    Wg.qi = next;
    /* 문제마다 상태를 깨끗하게 — 앞 문제의 정답·힌트가 따라오지 않게 */
    Wg.qstate[Wg.qi] = wordFreshState();
    Sfx.tap();
    renderWordGuess(true);
  }

  /* 모든 문제가 끝났을 때 — 팀이 있으면 순위표, 없으면 완료 화면 */
  function wordEndGuess() {
    if (wordTeamless()) wordShowDone('guess');
    else wordShowRank('guess');
  }

  /* ---------- ❓ 스무고개 ---------- */
  function wordConfetti(host) {
    if (!host) return;
    var old = host.querySelector('.wg-confetti');
    if (old && old.parentNode) old.parentNode.removeChild(old);
    var box = document.createElement('div');
    box.className = 'wg-confetti';
    var colors = ['#fbbf24','#ef4444','#22c55e','#3b82f6','#a855f7','#f97316','#06b6d4'];
    for (var i = 0; i < 28; i++) {
      var s = document.createElement('i');
      s.style.left = (3 + Math.random() * 94).toFixed(1) + '%';
      s.style.background = colors[i % colors.length];
      s.style.animationDelay = (Math.random() * 0.28).toFixed(2) + 's';
      box.appendChild(s);
    }
    host.appendChild(box);
    setTimeout(function () { if (box.parentNode) box.parentNode.removeChild(box); }, 2200);
  }

  function renderWordQuiz(instant) {
    var q = wordCur(), st = wordCurState();
    if (!q || !st) return;
    var w = App.word, teamless = wordTeamless();
    var list = C.wordQuizHints(q, App.word.topic === 'random');
    var shown = Math.min(st.hints || 0, list.length);
    el.wgQuizMeta.textContent = wordTopicLabel(w.topic) + ' · ' + wordDiffLabel(w.diff);
    el.wgQuizProg.textContent = (Wg.qi + 1) + ' / ' + Wg.questions.length;
    if (el.wgQuizScoreBtn) el.wgQuizScoreBtn.hidden = teamless;
    el.wgQuizTopicTag.textContent = wordTopicLabel(q.topic);
    wordArtInto(el.wgQuizEmoji, q);
    el.wgQuizAnswer.textContent = q.word;
    el.wgQuizAnswer.style.setProperty('--n', C.wordCharCount(q.word));
    if (st.answer) {
      /* 정답 공개: 힌트는 사라지고 카드가 뒷면 → 앞면 */
      el.wgQuizHints.hidden = true;
      el.wgQuizHints.innerHTML = '';
      el.wgQuizEmpty.hidden = true;
      el.wgQuizStage.hidden = false;
      el.wgQuizCard.hidden = false;
      if (!st.flip) {
        el.wgQuizCard.classList.remove('open');
        wordSnapCard(el.wgQuizCard);
      } else {
        el.wgQuizCard.classList.add('open');
      }
    } else {
      el.wgQuizHints.hidden = false;
      el.wgQuizStage.hidden = true;
      el.wgQuizCard.hidden = true;
      el.wgQuizCard.classList.remove('open');
      el.wgQuizEmpty.hidden = shown > 0;
      el.wgQuizHints.innerHTML = list.slice(0, shown).map(function (h, i) {
        return '<div class="wg-quiz-hint' + (i === shown - 1 ? ' new' : '') + '" role="listitem">' +
          '<b>' + (i + 1) + '.</b><span>' + esc(h) + '</span></div>';
      }).join('');
    }
    el.wgQuizHintBtn.disabled = !!st.answer || shown >= list.length;
    el.wgQuizHintBtn.textContent = shown >= list.length ? '💡 힌트 끝' : ('💡 힌트 ' + shown + '/' + list.length);
    el.wgQuizAnswerBtn.disabled = !!st.answer;
    el.wgQuizAnswerBtn.classList.toggle('on', !!st.answer);
    if (st.answer && !teamless) {
      el.wgQuizAward.hidden = false;
      el.wgQuizAward.innerHTML = (App.word.teams || []).map(function (t) {
        return '<button type="button" class="wg-award-btn' + (st.awarded === t.id ? ' on' : '') + '" data-team="' + esc(t.id) + '">' +
          esc(t.name) + ' <b>+1</b></button>';
      }).join('');
    } else {
      el.wgQuizAward.hidden = true;
      el.wgQuizAward.innerHTML = '';
    }
    el.wgQuizPrev.disabled = Wg.qi <= 0;
    el.wgQuizNext.disabled = false;
    el.wgQuizNext.textContent = Wg.qi >= Wg.questions.length - 1 ? (teamless ? '끝 ▶' : '결과 보기 ▶') : '다음 ▶';
    el.viewWord.dataset.card = st.answer ? 'open' : 'closed';
  }

  function wordQuizHint() {
    var q = wordCur(), st = wordCurState();
    if (!q || !st || st.answer) return;
    var list = C.wordQuizHints(q, App.word.topic === 'random');
    if ((st.hints || 0) >= list.length) return;
    st.hints = (st.hints || 0) + 1;
    Sfx.wordHint();
    renderWordQuiz();
    /* v36: 새 힌트가 맨 아래에 붙으면 최신 힌트가 보이도록 부드럽게 내려갑니다 */
    if (el.wgQuizHints) {
      var hb = el.wgQuizHints;
      try {
        if (hb.scrollTo) hb.scrollTo({ top: hb.scrollHeight, behavior: 'smooth' });
        else hb.scrollTop = hb.scrollHeight;
      } catch (e) { hb.scrollTop = hb.scrollHeight; }
    }
  }

  function wordQuizAnswer() {
    var st = wordCurState();
    if (!st || st.answer) return;
    st.answer = true;
    st.flip = false;
    renderWordQuiz(true);
    var at = Wg.qi;
    /* 카드 뒷면이 잠깐 나타난 뒤 3D로 빙글 돌아 앞면 공개 + 축하 이펙트 */
    setTimeout(function () {
      var s2 = wordCurState();
      if (Wg.screen !== 'quiz' || Wg.qi !== at || !s2 || !s2.answer) return;
      s2.flip = true;
      el.wgQuizCard.classList.add('open');
      Sfx.wordReveal();
      wordDuck(1500);
      wordConfetti(el.wgQuizStage);
      setTimeout(function () { if (Wg.screen === 'quiz' && Wg.qi === at) Sfx.wordCorrect(); }, 380);
    }, 240);
  }

  function wordQuizNav(d) {
    clearTimeout(Wg.finishTimer);
    var next = Wg.qi + d;
    if (next < 0) return;
    if (next >= Wg.questions.length) { wordEndQuiz(); return; }
    Wg.qi = next;
    Wg.qstate[Wg.qi] = wordFreshState();
    Sfx.tap();
    renderWordQuiz(true);
  }

  function wordEndQuiz() {
    if (wordTeamless()) wordShowDone('quiz');
    else wordShowRank('quiz');
  }

  function wordQuizAward(teamId) {
    if (wordTeamless()) return;
    var st = wordCurState();
    if (!st || !st.answer) return;
    if (!wordTeamById(teamId)) return;
    clearTimeout(Wg.finishTimer);
    if (st.awarded !== teamId) {
      if (st.awarded) App.word.teams = C.wordAddScore(App.word.teams, st.awarded, -1);
      App.word.teams = C.wordAddScore(App.word.teams, teamId, 1);
      st.awarded = teamId;
      Sfx.wordCorrect();
    }
    renderWordQuiz();
    var at = Wg.qi;
    Wg.finishTimer = setTimeout(function () {
      if (Wg.screen !== 'quiz' || Wg.qi !== at) return;
      if (Wg.qi >= Wg.questions.length - 1) wordEndQuiz();
      else wordQuizNav(1);
    }, 450);
  }

  /* ---------- 점수 현황 모달 (실시간 순위 점수표) ---------- */
  var WORD_TEAM_COLORS = ['#2563eb', '#dc2626', '#059669', '#d97706', '#7c3aed', '#0891b2', '#db2777', '#475569'];
  function wordScoreOpen() {
    if (Wg.screen !== 'guess' && Wg.screen !== 'charade' && Wg.screen !== 'quiz') return;
    if (wordTeamless()) return;
    if (Wg.timer.status === 'running') wordTimerToggle(); /* 타이머는 멈춰 두고 점수 고치기 */
    var wasScoreOpen = !el.wgScoreModal.hidden;
    el.wgScoreModal.hidden = false;
    wordRenderScore();
    if (!wasScoreOpen) ovPush('wgscore');
  }
  function wordScoreClose(fromHistory) {
    el.wgScoreModal.hidden = true;
    if (!fromHistory) ovPopHistory('wgscore');
  }
  function wordRenderScore() {
    if (!el.wgScoreList) return;
    var teamless = wordTeamless();
    el.wgScoreSub.textContent = Wg.screen === 'charade'
      ? '지금 순위예요 · 잘못 줬으면 − / + 로 바로 고칠 수 있어요 (타이머는 멈춰 있어요)'
      : '지금 순위예요 · 잘못 줬으면 − / + 로 바로 고칠 수 있어요';
    if (el.wgScoreHead) el.wgScoreHead.hidden = teamless;
    if (teamless) {
      el.wgScoreList.innerHTML = '<div class="wg-score-empty">🚫 팀 없음 (개인전)이라 점수가 없어요</div>';
      return;
    }
    var teams = App.word.teams || [];
    var colorOf = {};
    teams.forEach(function (t, i) { colorOf[t.id] = WORD_TEAM_COLORS[i % WORD_TEAM_COLORS.length]; });
    var ranking = C.wordRanking(teams);
    el.wgScoreList.innerHTML = ranking.map(function (t, i) {
      var medalTxt = t.medal === 'gold' ? '🥇' : (t.medal === 'silver' ? '🥈' : (t.medal === 'bronze' ? '🥉' : String(t.rank)));
      var cls = 'wg-score-row' + (t.medal ? ' ' + t.medal : '') + (i === 0 ? ' top' : '');
      return '<div class="' + cls + '" data-team="' + esc(t.id) + '" data-rank="' + t.rank + '">' +
        '<span class="wg-sr-rank">' + medalTxt + '</span>' +
        '<span class="wg-sr-name"><i class="wg-sr-chip" style="background:' + colorOf[t.id] + '"></i>' +
          (t.rank === 1 && t.score > 0 ? '👑 ' : '') + esc(t.name) +
          (t.tied ? '<span class="wg-rk-tag">공동 ' + t.rank + '등</span>' : '') + '</span>' +
        '<b class="wg-sr-val">' + t.score + '<small>점</small></b>' +
        '<span class="wg-sr-edit">' +
          '<button type="button" class="wg-sr-step minus" data-delta="-1" aria-label="' + esc(t.name) + ' 점수 줄이기"' + (t.score <= 0 ? ' disabled' : '') + '>−</button>' +
          '<button type="button" class="wg-sr-step plus" data-delta="1" aria-label="' + esc(t.name) + ' 점수 늘리기">+</button>' +
        '</span>' +
        '</div>';
    }).join('');
  }
  function wordScoreStep(teamId, delta) {
    App.word.teams = C.wordAddScore(App.word.teams, teamId, delta);
    Sfx.tap();
    wordRenderScore();
    if (Wg.screen === 'guess') renderWordGuess(); else if (Wg.screen === 'charade') renderWordCharade(); else if (Wg.screen === 'quiz') renderWordQuiz();
    if (el.wgRankModal && !el.wgRankModal.hidden && Wg.rankKind !== 'done') wordShowRank(Wg.rankKind || 'guess');
  }

  /* ---------- 🎉 완료 (팀 없음 · 개인전) ---------- */
  function wordShowDone(kind) {
    Wg.rankKind = 'done';
    var wasDoneOpen = !el.wgRankModal.hidden;
    el.wgRankModal.hidden = false;
    if (!wasDoneOpen) ovPush('wgrank');
    el.wgRankIco.textContent = '🎉';
    el.wgRankIco.classList.remove('shake');
    el.wgRankTitle.textContent = '🎉 완료!';
    if (kind === 'charade') {
      el.wgRankSub.textContent = '이번 차례 끝! 수고했어요';
      el.wgRankList.innerHTML = '<div class="wg-done-box">' +
        '<span class="wg-done-big">' + (Wg.solved || 0) + '개</span>' +
        '<span class="wg-done-line">맞힌 개수예요</span>' +
        '</div>';
    } else {
      el.wgRankSub.textContent = '모든 문제를 다 풀었어요! 수고했어요';
      el.wgRankList.innerHTML = '<div class="wg-done-box">' +
        '<span class="wg-done-big">' + Wg.questions.length + '문제</span>' +
        '<span class="wg-done-line">끝까지 풀었어요</span>' +
        '</div>';
    }
    el.wgRankGuessActs.hidden = true;
    el.wgRankCharActs.hidden = false;
    el.wgRankNextTeam.hidden = true;
    el.wgRankHomeChar.hidden = false;
    el.wgRankHomeChar.textContent = '🏠 메인메뉴로';
    Sfx.wordEnd();
    wordBgmSync();   /* 완료 = 게임 종료 → 배경음악 정지 */
  }

  /* ---------- 🏆 순위표 (최종 · 라운드 종료) ---------- */
  function wordShowRank(kind) {
    var teams = App.word.teams || [];
    var ranking = C.wordRanking(teams);
    var prevMap = (kind === 'charade') ? Wg.prevRanks : null;
    var diffs = {};
    C.wordRankDiff(prevMap, teams).forEach(function (d) { diffs[d.id] = d; });
    Wg.rankKind = kind;
    var wasRankOpen = !el.wgRankModal.hidden;
    el.wgRankModal.hidden = false;
    if (!wasRankOpen) ovPush('wgrank');
    if (kind === 'guess' || kind === 'quiz') {
      el.wgRankIco.textContent = '🏆';
      el.wgRankIco.classList.remove('shake');
      el.wgRankTitle.textContent = '🏆 최종 점수표';
      el.wgRankSub.textContent = '모든 문제가 끝났어요! 수고했어요';
      el.wgRankGuessActs.hidden = false;
      el.wgRankCharActs.hidden = true;
      Sfx.wordEnd();
    } else {
      var allDone = teams.every(function (t) { return Wg.doneTeams.indexOf(t.id) >= 0; });
      var t = wordTeamById(Wg.turnTeam) || { name: '' };
      var endedByTime = (Wg.timer.status === 'ended');
      if (endedByTime) {
        el.wgRankIco.textContent = '⏰';
        el.wgRankIco.classList.add('shake');
        el.wgRankTitle.textContent = '⏰ 시간 종료!';
      } else {
        el.wgRankIco.textContent = allDone ? '🏆' : '🎉';
        el.wgRankIco.classList.remove('shake');
        el.wgRankTitle.textContent = allDone ? '🏆 최종 순위' : '🎉 라운드 종료!';
      }
      el.wgRankSub.textContent = allDone
        ? (t.name + '까지 모두 끝났어요!')
        : (t.name + ' 차례 끝! 다음 팀을 불러 주세요');
      el.wgRankGuessActs.hidden = true;
      el.wgRankCharActs.hidden = false;
      el.wgRankNextTeam.hidden = allDone;
      el.wgRankHomeChar.hidden = !allDone;
      if (!endedByTime) Sfx.wordEnd();
    }
    el.wgRankList.innerHTML = ranking.map(function (r, i) {
      var d = diffs[r.id] || null;
      var cls = 'wg-rank-row' + (r.medal ? ' ' + r.medal : '') +
        (kind === 'charade' && r.id === Wg.turnTeam ? ' current' : '');
      var medalTxt = r.medal === 'gold' ? '🥇' : (r.medal === 'silver' ? '🥈' : (r.medal === 'bronze' ? '🥉' : String(r.rank)));
      var delta = '';
      if (kind === 'charade' && d && d.prev != null) {
        var delay = (0.12 + i * 0.07).toFixed(2);
        if (d.delta > 0) delta = '<span class="wg-delta up" style="animation-delay:' + delay + 's">▲' + d.delta + '</span>';
        else if (d.delta < 0) delta = '<span class="wg-delta down" style="animation-delay:' + delay + 's">▼' + (-d.delta) + '</span>';
        else delta = '<span class="wg-delta same" style="animation-delay:' + delay + 's">−</span>';
      }
      return '<div class="' + cls + '" data-team="' + esc(r.id) + '" data-rank="' + r.rank + '">' +
        '<span class="wg-rk-medal">' + medalTxt + '</span>' +
        '<span class="wg-rk-name">' + esc(r.name) + (r.tied ? '<span class="wg-rk-tag">공동 ' + r.rank + '등</span>' : '') + '</span>' +
        delta +
        '<span class="wg-rk-rank">' + r.rank + '등</span>' +
        '<span class="wg-rk-score">' + r.score + '<small>점</small></span>' +
        '</div>';
    }).join('');
    wordBgmSync();   /* 순위/라운드 종료 창이 뚴면 배경음악 정지 */
  }

  function wordRankClose(fromHistory) {
    el.wgRankModal.hidden = true;
    if (!fromHistory) ovPopHistory('wgrank');
  }

  /* ---------- 🤸 몸으로 말해요: 팀 선택 ---------- */
  function renderWordCharPick() {
    el.wgCharPickStep.textContent = wordModeLabel('charades') + ' · ' + wordTopicLabel(App.word.topic);
    var remain = (App.word.teams || []).filter(function (t) { return Wg.doneTeams.indexOf(t.id) < 0; });
    el.wgCharPickSub.textContent = remain.length
      ? '팀을 고르면 3, 2, 1 카운트다운 뒤 시작해요'
      : '모든 팀이 끝났어요';
    el.wgCharTeams.innerHTML = (App.word.teams || []).map(function (t) {
      var done = Wg.doneTeams.indexOf(t.id) >= 0;
      return '<button type="button" class="wg-char-team" data-team="' + esc(t.id) + '"' + (done ? ' disabled' : '') + '>' +
        '<span class="wg-ct-name">🤸 ' + esc(t.name) + '</span>' +
        (done ? '<span class="wg-ct-done">완료</span>' : '') +
        '<span class="wg-ct-score">' + t.score + '점</span>' +
        '</button>';
    }).join('');
  }

  function wordStartTurn(teamId) {
    var teamless = wordTeamless();
    if (teamless) teamId = '';
    var t = teamless ? null : wordTeamById(teamId);
    if (!teamless && (!t || Wg.doneTeams.indexOf(teamId) >= 0)) return;
    Wg.turnTeam = teamId;
    Wg.solved = 0;
    Wg.qi = 0;
    /* 🤸 몸으로 말해요 — 팀이 바뀌면 아직 안 나온 단어부터 새로 뽑습니다 */
    if (App.word.mode === 'charades') {
      Wg.questions = C.pickWordQuestions(App.word.topic, App.word.diff, App.word.count, Math.random, Wg.usedIds);
      Wg.questions.forEach(function (q) { Wg.usedIds[q.id] = 1; });
    }
    Wg.qstate = Wg.questions.map(function () { return wordFreshState(); });
    /* 이번 턴이 끝난 뒤 '이전 턴 대비' 등수 변동을 보여 주려고 시작 전 순위를 기억 (첫 턴은 없음) */
    Wg.prevRanks = (!teamless && Wg.doneTeams.length) ? C.wordRankMap(App.word.teams) : null;
    Wg.roundEnded = false;
    Wg.rankKind = '';
    clearTimeout(Wg.finishTimer);
    if (el.wgRankModal) el.wgRankModal.hidden = true;
    if (el.wgScoreModal) el.wgScoreModal.hidden = true;
    wordTimerReset();
    wordSetScreen('charade');
    /* 3·2·1·시작! 이 끝나자마자 타이머가 저절로 흐릅니다 */
    wordCountdown(function () {
      if (Wg.roundEnded || Wg.screen !== 'charade') return;
      if (wordTimerTotalMs() > 0) wordTimerStart();
    });
    renderWordCharade();
  }

  /* ---------- 🤸 몸으로 말해요: 타이머 ---------- */
  function wordTimerTotalMs() {
    var t = C.wordNormalizeTime(App.word.time);
    return (t.on && t.sec > 0) ? t.sec * 1000 : 0;
  }
  function wordTimerLeftMs() {
    var t = Wg.timer;
    if (t.status === 'running') return Math.max(0, t.endsAt - Date.now());
    return Math.max(0, t.leftMs);
  }
  function wordTimerReset() {
    clearTimeout(Wg.timer.loop);
    Wg.timer.status = 'idle';
    Wg.timer.leftMs = wordTimerTotalMs();
    Wg.timer.endsAt = 0;
    Wg.timer.lastSec = -1;
  }
  function wordTimerPaint() {
    if (!el.wgTimerRow) return;
    var active = wordTimerTotalMs() > 0;
    el.wgTimerRow.hidden = !active;
    if (!active) return;
    var ms = wordTimerLeftMs();
    var sec = Math.ceil(ms / 1000);
    el.wgTimerClock.textContent = C.wordClockText(sec);
    var st = Wg.timer.status;
    var urgent = (st === 'running') && ms > 0 && sec <= 5;
    el.wgTimerRow.classList.toggle('urgent', urgent);
    el.wgTimerRow.classList.toggle('ended', st === 'ended');
    el.wgTimerToggle.textContent = st === 'running' ? '⏸ 정지' : (st === 'paused' ? '▶ 계속' : '▶ 시작');
    el.wgTimerToggle.classList.toggle('pause', st === 'running');
    el.wgTimerToggle.disabled = (st === 'ended') || Wg.roundEnded || Wg.counting;
    el.wgTimerReset.disabled = Wg.roundEnded;
    if (urgent && sec !== Wg.timer.lastSec) {
      Wg.timer.lastSec = sec;
      Sfx.wordUrgent();
    }
  }
  function wordTimerLoop() {
    if (Wg.timer.status !== 'running') return;
    if (Date.now() >= Wg.timer.endsAt) {
      Wg.timer.leftMs = 0;
      Wg.timer.status = 'ended';
      wordTimerPaint();
      Sfx.wordAlarm();
      wordDuck(1900);      /* 자명종이 울리는 동안 배경음악은 낮춥니다 */
      wordEndRound();
      return;
    }
    wordTimerPaint();
    Wg.timer.loop = setTimeout(wordTimerLoop, 100);
  }
  function wordTimerStart() {
    var t = Wg.timer;
    if (Wg.roundEnded || wordTimerTotalMs() <= 0) return;
    var ms = (t.status === 'paused' && t.leftMs > 0) ? t.leftMs : wordTimerTotalMs();
    t.leftMs = ms;
    t.endsAt = Date.now() + ms;
    t.status = 'running';
    t.lastSec = -1;
    wordTimerPaint();
    Sfx.timerStart(false);
    wordTimerLoop();
  }
  function wordTimerToggle() {
    var t = Wg.timer;
    if (Wg.roundEnded || Wg.counting) return;
    if (wordTimerTotalMs() <= 0) return;
    if (t.status === 'running') {
      t.leftMs = Math.max(0, t.endsAt - Date.now());
      clearTimeout(t.loop);
      t.status = 'paused';
      el.wgTimerRow.classList.remove('urgent');
      wordTimerPaint();
      Sfx.tap();
    } else {
      wordTimerStart();
    }
  }
  function wordTimerResetClick() {
    if (Wg.roundEnded) return;
    wordTimerReset();
    wordTimerPaint();
    Sfx.tap();
  }

  /* ---------- 🤸 몸으로 말해요: 인게임 ---------- */
  /* 카드 크기 — 무대의 남는 높이(무대 - 정답/패스 줄 - 간격)에 맞춰 줄입니다.
     (1280×720 같은 낮은 노트북 화면에서 타이머·이전/다음 버튼과 절대 겹치지 않게) */
  function wordFitCharadeCard() {
    if (!el.wgCharCard || !el.wgCharStage || !el.wgCharade || el.wgCharade.hidden) return;
    var stageH = el.wgCharStage.clientHeight;
    if (!stageH) return;
    var wrap = el.wgCharCard.parentElement;
    var under = wrap ? wrap.querySelector('.wg-under') : null;
    var extra = 9;
    if (under) {
      var cr = el.wgCharCard.getBoundingClientRect();
      var ur = under.getBoundingClientRect();
      extra = Math.max(0, ur.top - cr.bottom) + under.offsetHeight;
    }
    var avail = stageH - extra - 2;
    var cw = Math.min(window.innerWidth * 0.82, el.wgCharStage.clientWidth * 0.9, avail / 1.2, 470);
    cw = Math.max(96, Math.floor(cw));
    el.wgCharCard.style.setProperty('--cw', cw + 'px');
  }

  function renderWordCharade() {
    var q = wordCur(), st = wordCurState();
    if (!q || !st) return;
    var teamless = wordTeamless();
    var t = teamless ? null : (wordTeamById(Wg.turnTeam) || { name: '', score: 0 });
    if (el.wgCharTeam) el.wgCharTeam.hidden = teamless;
    if (el.wgCharScoreBtn) el.wgCharScoreBtn.hidden = teamless;
    el.wgCharTeam.textContent = '🤸 ' + (t ? t.name : '');
    el.wgCharScore.textContent = teamless ? ('⭕ ' + (Wg.solved || 0) + '개') : (t.score + '점');
    el.wgCharProg.textContent = (Wg.qi + 1) + ' / ' + Wg.questions.length;
    if (!st.revealed && el.wgCharCard.classList.contains('open')) wordSnapCard(el.wgCharCard);
    el.wgCharCard.classList.toggle('open', !!st.revealed);
    var lock = Wg.counting || Wg.roundEnded;
    el.wgCharCard.classList.toggle('busy', lock);
    el.wgCharTopicTag.textContent = wordTopicLabel(q.topic);
    wordArtInto(el.wgCharEmoji, q);
    el.wgCharWord.textContent = q.word;
    el.wgCharWord.style.setProperty('--n', C.wordCharCount(q.word));
    el.wgCharTip.textContent = st.revealed ? '' : '카드를 눌러 단어를 열어요';
    el.wgCharCorrect.disabled = lock;
    el.wgCharPass.disabled = lock;
    el.wgCharPrev.disabled = lock || Wg.qi <= 0;
    el.wgCharNext.disabled = lock;
    el.wgCharNext.textContent = Wg.qi >= Wg.questions.length - 1 ? '라운드 끝 ▶' : '다음 ▶';
    el.viewWord.dataset.card = st.revealed ? 'open' : 'closed';
    wordTimerPaint();
    wordFitCharadeCard();
  }

  function wordCharFlip() {
    if (Wg.counting || Wg.roundEnded) return;
    var st = wordCurState();
    if (!st || st.revealed) return;
    st.revealed = true;
    Sfx.wordFlip();
    renderWordCharade();
  }

  function wordCharAdvance() {
    if (Wg.qi >= Wg.questions.length - 1) { wordEndRound(); return; }
    Wg.qi++;
    Wg.qstate[Wg.qi] = wordFreshState(); /* 다음 문제는 뒤집힌 채로 */
    wordSnapCard(el.wgCharCard);
    renderWordCharade();
  }

  function wordCharCorrect() {
    if (Wg.counting || Wg.roundEnded) return;
    wordDuck(700);
    if (wordTeamless()) {
      Wg.solved = (Wg.solved || 0) + 1;
      Sfx.wordCorrect();
      wordCharAdvance();
      return;
    }
    if (!Wg.turnTeam) return;
    App.word.teams = C.wordAddScore(App.word.teams, Wg.turnTeam, 1);
    Sfx.wordCorrect();
    wordCharAdvance();
  }

  function wordCharPass() {
    if (Wg.counting || Wg.roundEnded) return;
    Sfx.tap();
    wordCharAdvance();
  }

  function wordCharNav(d) {
    if (Wg.counting || Wg.roundEnded) return;
    var next = Wg.qi + d;
    if (next < 0) return;
    if (next >= Wg.questions.length) { wordEndRound(); return; }
    Wg.qi = next;
    Wg.qstate[Wg.qi] = wordFreshState();
    wordSnapCard(el.wgCharCard);
    Sfx.tap();
    renderWordCharade();
  }

  /* 라운드 종료: 시간 종료 또는 설정 문제 수 모두 완료 */
  function wordEndRound() {
    if (Wg.roundEnded) return;
    if (!Wg.turnTeam && !wordTeamless()) return;
    Wg.roundEnded = true;
    clearTimeout(Wg.timer.loop);
    if (Wg.timer.status === 'running') {
      Wg.timer.leftMs = Math.max(0, Wg.timer.endsAt - Date.now());
      Wg.timer.status = 'ended';
    }
    wordCancelCountdown();
    if (Wg.turnTeam && Wg.doneTeams.indexOf(Wg.turnTeam) < 0) Wg.doneTeams.push(Wg.turnTeam);
    renderWordCharade();
    wordTimerPaint();
    wordBgmSync();   /* 라운드 종료 → 배경음악 멈춤 */
    if (wordTeamless()) wordShowDone('charade');
    else wordShowRank('charade');
  }

  function wordRankNext() {
    wordRankClose();
    wordSetScreen('charpick');
  }

  /* ---------- 이벤트 연결 ---------- */
  function bindWord() {
    if (!el.viewWord) return;
    $$('#wgMenu .wg-big-card').forEach(function (b) {
      b.addEventListener('click', function () { Sfx.unlock(); Sfx.tap(); wordPickMode(b.dataset.wordMode); });
    });
    /* 📚 단어 종류 (300개 그림 도감) */
    if (el.wgCatalogBtn) el.wgCatalogBtn.addEventListener('click', function () {
      Sfx.unlock(); Sfx.tap();
      Wg.catalogTopic = ['fruit', 'animal', 'thing'].indexOf(App.word.topic) >= 0 ? App.word.topic : 'fruit';
      Wg.catalogDiff = 'all';
      wordSetScreen('catalog');
      if (el.wgCatScroll) el.wgCatScroll.scrollTop = 0;
    });
    if (el.wgCatalogBack) el.wgCatalogBack.addEventListener('click', function () { Sfx.tap(); wordSetScreen('menu'); });
    if (el.wgCatalogTabs) el.wgCatalogTabs.addEventListener('click', function (ev) {
      var b = ev.target.closest('.wg-cat-tab');
      if (!b) return;
      Sfx.tap();
      Wg.catalogTopic = b.dataset.topic;
      renderWordCatalog();
      if (el.wgCatScroll) el.wgCatScroll.scrollTop = 0;
    });
    if (el.wgCatalogDiffs) el.wgCatalogDiffs.addEventListener('click', function (ev) {
      var b = ev.target.closest('.wg-cat-diff-chip');
      if (!b) return;
      Sfx.tap();
      Wg.catalogDiff = b.dataset.diff;
      renderWordCatalog();
      if (el.wgCatScroll) el.wgCatScroll.scrollTop = 0;
    });
    if (el.wgTopicsBack) el.wgTopicsBack.addEventListener('click', function () { Sfx.tap(); wordSetScreen('menu'); });
    $$('#wgTopicGrid .wg-topic-card').forEach(function (b) {
      b.addEventListener('click', function () { Sfx.unlock(); Sfx.tap(); wordPickTopic(b.dataset.topic); });
    });
    if (el.wgSetupBack) el.wgSetupBack.addEventListener('click', function () { Sfx.tap(); wordSetScreen('topics'); });
    if (el.wgCountMinus) el.wgCountMinus.addEventListener('click', function () { wordNudgeCount(-1); });
    if (el.wgCountPlus) el.wgCountPlus.addEventListener('click', function () { wordNudgeCount(1); });
    if (el.wgCountVal) {
      el.wgCountVal.addEventListener('change', function () { wordSetCountInput(el.wgCountVal.value); });
      el.wgCountVal.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') { ev.preventDefault(); wordSetCountInput(el.wgCountVal.value); el.wgCountVal.blur(); }
      });
      el.wgCountVal.addEventListener('blur', function () { el.wgCountVal.value = String(App.word.count); });
    }
    if (el.wgTeamNone) el.wgTeamNone.addEventListener('click', function () { wordToggleTeamless(); });
    $$('#wgDiffChips button').forEach(function (b) {
      b.addEventListener('click', function () { wordSetDiff(b.dataset.diff); });
    });
    if (el.wgTeamList) {
      el.wgTeamList.addEventListener('input', function (ev) {
        var inp = ev.target.closest('input');
        if (!inp) return;
        var row = inp.closest('.wg-team-row');
        if (row) wordTeamRename(row.dataset.team, inp.value, false);
      });
      el.wgTeamList.addEventListener('change', function (ev) {
        var inp = ev.target.closest('input');
        if (!inp) return;
        var row = inp.closest('.wg-team-row');
        if (row) wordTeamRename(row.dataset.team, inp.value, true);
      });
      el.wgTeamList.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' && ev.target.closest('input')) { ev.preventDefault(); ev.target.blur(); }
      });
      el.wgTeamList.addEventListener('click', function (ev) {
        var del = ev.target.closest('.wg-team-del');
        if (!del) return;
        var row = del.closest('.wg-team-row');
        if (row) wordTeamDel(row.dataset.team);
      });
    }
    if (el.wgTeamAdd) el.wgTeamAdd.addEventListener('click', function () { wordTeamAdd(); });
    if (el.wgTimeMin) el.wgTimeMin.addEventListener('change', function () { wordTimeFromInputs(); renderWordSetup(); });
    if (el.wgTimeSec) el.wgTimeSec.addEventListener('change', function () { wordTimeFromInputs(); renderWordSetup(); });
    if (el.wgTimeNone) el.wgTimeNone.addEventListener('change', function () { wordSetTimeNone(el.wgTimeNone.checked); });
    if (el.wgStartBtn) el.wgStartBtn.addEventListener('click', function () { wordStart(); });

    /* 🔤 단어 맞추기 */
    if (el.wgGuessBack) el.wgGuessBack.addEventListener('click', function () { wordCancelCountdown(); clearTimeout(Wg.finishTimer); Sfx.tap(); wordSetScreen('setup'); });
    if (el.wgGuessCard) el.wgGuessCard.addEventListener('click', wordGuessFlip);
    if (el.wgCharsBtn) el.wgCharsBtn.addEventListener('click', wordGuessChars);
    if (el.wgHintBtn) el.wgHintBtn.addEventListener('click', wordGuessHint);
    if (el.wgAnswerBtn) el.wgAnswerBtn.addEventListener('click', wordGuessAnswer);
    if (el.wgTeamAward) el.wgTeamAward.addEventListener('click', function (ev) {
      var b = ev.target.closest('.wg-award-btn');
      if (b) { Sfx.unlock(); wordGuessAward(b.dataset.team); }
    });
    if (el.wgGuessPrev) el.wgGuessPrev.addEventListener('click', function () { wordGuessNav(-1); });
    if (el.wgGuessNext) el.wgGuessNext.addEventListener('click', function () { wordGuessNav(1); });
    if (el.wgGuessScoreBtn) el.wgGuessScoreBtn.addEventListener('click', function () { Sfx.unlock(); wordScoreOpen(); });

    /* ❓ 스무고개 */
    if (el.wgQuizBack) el.wgQuizBack.addEventListener('click', function () { clearTimeout(Wg.finishTimer); Sfx.tap(); wordSetScreen('setup'); });
    if (el.wgQuizHintBtn) el.wgQuizHintBtn.addEventListener('click', function () { Sfx.unlock(); wordQuizHint(); });
    if (el.wgQuizAnswerBtn) el.wgQuizAnswerBtn.addEventListener('click', function () { Sfx.unlock(); wordQuizAnswer(); });
    if (el.wgQuizAward) el.wgQuizAward.addEventListener('click', function (ev) {
      var b = ev.target.closest('.wg-award-btn');
      if (b) { Sfx.unlock(); wordQuizAward(b.dataset.team); }
    });
    if (el.wgQuizPrev) el.wgQuizPrev.addEventListener('click', function () { wordQuizNav(-1); });
    if (el.wgQuizNext) el.wgQuizNext.addEventListener('click', function () { wordQuizNav(1); });
    if (el.wgQuizScoreBtn) el.wgQuizScoreBtn.addEventListener('click', function () { Sfx.unlock(); wordScoreOpen(); });

    /* 🤸 몸으로 말해요 */
    if (el.wgCharPickBack) el.wgCharPickBack.addEventListener('click', function () { Sfx.tap(); wordSetScreen('setup'); });
    if (el.wgCharTeams) el.wgCharTeams.addEventListener('click', function (ev) {
      var b = ev.target.closest('.wg-char-team');
      if (!b || b.disabled) return;
      Sfx.unlock(); Sfx.tap(); wordStartTurn(b.dataset.team);
    });
    if (el.wgCharadeBack) el.wgCharadeBack.addEventListener('click', function () {
      wordCancelCountdown();
      clearTimeout(Wg.timer.loop);
      if (Wg.timer.status === 'running') {
        Wg.timer.leftMs = Math.max(0, Wg.timer.endsAt - Date.now());
        Wg.timer.status = 'paused';
      }
      Sfx.tap();
      if (!Wg.roundEnded && (Wg.turnTeam || wordTeamless())) {
        /* 이번 턴을 그만두고 팀 선택으로 (완료 팀으로 넣지 않음) */
        Wg.roundEnded = true;
      }
      wordSetScreen(wordTeamless() ? 'setup' : 'charpick');
    });
    if (el.wgCharScoreBtn) el.wgCharScoreBtn.addEventListener('click', function () { Sfx.unlock(); wordScoreOpen(); });
    if (el.wgTimerToggle) el.wgTimerToggle.addEventListener('click', function () { Sfx.unlock(); wordTimerToggle(); });
    if (el.wgTimerReset) el.wgTimerReset.addEventListener('click', function () { wordTimerResetClick(); });
    if (el.wgCharCard) el.wgCharCard.addEventListener('click', wordCharFlip);
    if (el.wgCharCorrect) el.wgCharCorrect.addEventListener('click', function () { Sfx.unlock(); wordCharCorrect(); });
    if (el.wgCharPass) el.wgCharPass.addEventListener('click', function () { wordCharPass(); });
    if (el.wgCharPrev) el.wgCharPrev.addEventListener('click', function () { wordCharNav(-1); });
    if (el.wgCharNext) el.wgCharNext.addEventListener('click', function () { wordCharNav(1); });

    /* 📊 점수 현황 모달 */
    if (el.wgScoreClose) el.wgScoreClose.addEventListener('click', function () { Sfx.tap(); wordScoreClose(); });
    if (el.wgScoreOk) el.wgScoreOk.addEventListener('click', function () { Sfx.tap(); wordScoreClose(); });
    if (el.wgScoreModal) el.wgScoreModal.addEventListener('click', function (ev) { if (ev.target === el.wgScoreModal) wordScoreClose(); });
    if (el.wgScoreList) el.wgScoreList.addEventListener('click', function (ev) {
      var b = ev.target.closest('.wg-sr-step');
      if (!b || b.disabled) return;
      var row = b.closest('.wg-score-row');
      if (row) wordScoreStep(row.dataset.team, Number(b.dataset.delta) || 0);
    });

    /* 🏆 순위 모달 */
    if (el.wgRankNextTeam) el.wgRankNextTeam.addEventListener('click', function () { Sfx.tap(); wordRankNext(); });
    if (el.wgRankHomeChar) el.wgRankHomeChar.addEventListener('click', function () { Sfx.tap(); wordGoMenu(); });
    if (el.wgRankHome) el.wgRankHome.addEventListener('click', function () { Sfx.tap(); wordGoMenu(); });
    if (el.wgRankEdit) el.wgRankEdit.addEventListener('click', function () { Sfx.tap(); el.wgScoreModal.hidden = false; wordRenderScore(); });
  }

  function wordDebug() {
    var q = wordCur(), st = wordCurState();
    var clouds = $$('#wgGuessStage .wg-cloud').map(function (c) {
      var r = c.getBoundingClientRect();
      return {
        slot: Number(c.dataset.slot), shown: !c.hidden,
        text: (c.querySelector('p') || {}).textContent || '',
        rect: { x: r.x, y: r.y, w: r.width, h: r.height }
      };
    });
    return {
      screen: Wg.screen, mode: App.word.mode, teamless: wordTeamless(),
      topic: App.word.topic, diff: App.word.diff, count: App.word.count,
      countInput: el.wgCountVal ? el.wgCountVal.value : '',
      solved: Wg.solved || 0,
      time: { on: !!App.word.time.on, sec: App.word.time.sec, active: C.wordTimeActive(App.word.time) },
      teams: (App.word.teams || []).map(function (t) { return { id: t.id, name: t.name, score: t.score }; }),
      questions: Wg.questions.map(function (x) { return x.word; }),
      qi: Wg.qi, total: Wg.questions.length,
      q: q ? { id: q.id, word: q.word, emoji: q.emoji, topic: q.topic, diff: q.diff, hints: q.hints.slice() } : null,
      qstate: st ? { revealed: !!st.revealed, chars: !!st.chars, hints: st.hints, answer: !!st.answer, awarded: st.awarded || '', flip: !!st.flip } : null,
      counting: Wg.counting,
      countShown: !!(el.wgCount && !el.wgCount.hidden),
      countText: el.wgCountNum ? el.wgCountNum.textContent : '',
      cardOpen: !!(el.wgGuessCard && el.wgGuessCard.classList.contains('open')),
      charCardOpen: !!(el.wgCharCard && el.wgCharCard.classList.contains('open')),
      clouds: clouds,
      charsShown: !!(el.wgGuessChars && !el.wgGuessChars.hidden),
      chars: el.wgGuessChars ? el.wgGuessChars.textContent : '',
      charsN: el.wgGuessChars ? el.wgGuessChars.querySelectorAll('span:not(.wg-more)').length : 0,
      charsMore: !!(el.wgGuessChars && el.wgGuessChars.querySelector('.wg-more')),
      quiz: {
        hintCount: el.wgQuizHints ? el.wgQuizHints.children.length : 0,
        hints: el.wgQuizHints ? $$('#wgQuizHints .wg-quiz-hint span').map(function (s) { return s.textContent; }) : [],
        hintTotal: q ? C.wordQuizHints(q, App.word.topic === 'random').length : 0,
        hintBtn: el.wgQuizHintBtn ? el.wgQuizHintBtn.textContent : '',
        emptyShown: !!(el.wgQuizEmpty && !el.wgQuizEmpty.hidden),
        cardShown: !!(el.wgQuizCard && !el.wgQuizCard.hidden),
        cardOpen: !!(el.wgQuizCard && el.wgQuizCard.classList.contains('open')),
        answerShown: !!(el.wgQuizAnswer && !el.wgQuizAnswer.closest('.wg-quiz-card').hidden),
        answerText: el.wgQuizAnswer ? el.wgQuizAnswer.textContent : '',
        awardShown: !!(el.wgQuizAward && !el.wgQuizAward.hidden),
        awardTeams: $$('#wgQuizAward .wg-award-btn').map(function (b) { return { team: b.dataset.team, on: b.classList.contains('on') }; }),
        scoreBtnShown: !!(el.wgQuizScoreBtn && !el.wgQuizScoreBtn.hidden),
        confetti: $$('#wgQuizStage .wg-confetti i').length,
        prog: el.wgQuizProg ? el.wgQuizProg.textContent : ''
      },
      answerShown: !!(el.wgGuessAnswer && !el.wgGuessAnswer.hidden),
      answerText: el.wgGuessAnswer ? el.wgGuessAnswer.textContent : '',
      awardShown: !!(el.wgTeamAward && !el.wgTeamAward.hidden),
      awardTeams: $$('#wgTeamAward .wg-award-btn').map(function (b) { return { team: b.dataset.team, on: b.classList.contains('on'), text: b.textContent.trim() }; }),
      prog: (Wg.screen === 'charade' ? (el.wgCharProg && el.wgCharProg.textContent) : (el.wgGuessProg && el.wgGuessProg.textContent)) || '',
      meta: el.wgGuessMeta ? el.wgGuessMeta.textContent : '',
      charTeam: el.wgCharTeam ? el.wgCharTeam.textContent : '',
      charScore: el.wgCharScore ? el.wgCharScore.textContent : '',
      charWord: el.wgCharWord ? el.wgCharWord.textContent : '',
      scoreModal: {
        shown: !!(el.wgScoreModal && !el.wgScoreModal.hidden),
        rows: $$('#wgScoreList .wg-score-row').map(function (r) {
          return {
            team: r.dataset.team, rank: Number(r.dataset.rank || 0), cls: r.className,
            medal: (r.querySelector('.wg-sr-rank') || {}).textContent || '',
            name: (r.querySelector('.wg-sr-name') || {}).textContent || '',
            score: parseInt(((r.querySelector('.wg-sr-val') || {}).textContent || '0'), 10) || 0
          };
        })
      },
      rank: {
        kind: Wg.rankKind || '', shown: !!(el.wgRankModal && !el.wgRankModal.hidden),
        title: el.wgRankTitle ? el.wgRankTitle.textContent : '', sub: el.wgRankSub ? el.wgRankSub.textContent : '',
        rows: $$('#wgRankList .wg-rank-row').map(function (r) {
          var elD = r.querySelector('.wg-delta');
          return {
            team: r.dataset.team, rank: Number(r.dataset.rank), cls: r.className,
            name: (r.querySelector('.wg-rk-name') || {}).textContent || '',
            score: (r.querySelector('.wg-rk-score') || {}).textContent || '',
            medal: (r.querySelector('.wg-rk-medal') || {}).textContent || '',
            delta: elD ? elD.textContent : ''
          };
        }),
        guessActs: !!(el.wgRankGuessActs && !el.wgRankGuessActs.hidden),
        charActs: !!(el.wgRankCharActs && !el.wgRankCharActs.hidden),
        nextShown: !!(el.wgRankNextTeam && !el.wgRankNextTeam.hidden),
        homeShown: !!(el.wgRankHomeChar && !el.wgRankHomeChar.hidden),
        homeText: el.wgRankHomeChar ? el.wgRankHomeChar.textContent : ''
      },
      timer: {
        status: Wg.timer.status, leftMs: wordTimerLeftMs(),
        clock: el.wgTimerClock ? el.wgTimerClock.textContent : '',
        rowShown: !!(el.wgTimerRow && !el.wgTimerRow.hidden),
        urgent: !!(el.wgTimerRow && el.wgTimerRow.classList.contains('urgent')),
        ended: !!(el.wgTimerRow && el.wgTimerRow.classList.contains('ended')),
        toggle: el.wgTimerToggle ? el.wgTimerToggle.textContent : ''
      },
      turnTeam: Wg.turnTeam, doneTeams: Wg.doneTeams.slice(), roundEnded: Wg.roundEnded,
      prevRanks: Wg.prevRanks,
      screens: {
        menu: !!(el.wgMenu && !el.wgMenu.hidden), catalog: !!(el.wgCatalog && !el.wgCatalog.hidden),
        topics: !!(el.wgTopics && !el.wgTopics.hidden),
        setup: !!(el.wgSetup && !el.wgSetup.hidden), guess: !!(el.wgGuess && !el.wgGuess.hidden),
        charpick: !!(el.wgCharPick && !el.wgCharPick.hidden), charade: !!(el.wgCharade && !el.wgCharade.hidden)
      },
      catalog: {
        topic: Wg.catalogTopic || 'fruit', diff: Wg.catalogDiff || 'all',
        shown: el.wgCatalogGrid ? el.wgCatalogGrid.children.length : 0,
        imgs: el.wgCatalogGrid ? $$('#wgCatalogGrid img.wg-cat-art').length : 0,
        countText: el.wgCatalogCount ? el.wgCatalogCount.textContent : ''
      },
      screenAttr: el.viewWord ? (el.viewWord.dataset.screen || '') : ''
    };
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

    /* 🧰 도구 — 서브 탭 */
    $$('#toolsTabs .tool-tab').forEach(function (b) {
      b.addEventListener('click', function () {
        Sfx.unlock();
        setTool(b.dataset.tool);
      });
    });

    /* 📝 단어 게임 (v31) */
    bindWord();

    /* 🎟️ 추억의 뽑기 */
    if (el.drawThemes) {
      $$('#drawThemes .draw-theme').forEach(function (b) {
        b.addEventListener('click', function () { Sfx.unlock(); setDrawTheme(b.dataset.theme); });
      });
    }
    if (el.drawPickForm) {
      el.drawPickForm.addEventListener('submit', function (ev) {
        ev.preventDefault();
        Sfx.unlock();
        drawPickFromInput();
      });
    }
    if (el.drawCfgBtn) {
      el.drawCfgBtn.addEventListener('click', function () { Sfx.unlock(); openDrawCfg(); });
    }
    /* 시트 칩 줄 — 다른 시트로 전환 · ＋ 새 시트 */
    if (el.drawSheets) {
      el.drawSheets.addEventListener('click', function (ev) {
        var b = ev.target && ev.target.closest ? ev.target.closest('.draw-sheet') : null;
        if (!b) return;
        Sfx.unlock();
        if (b.classList.contains('add')) addDrawSheet();
        else switchDrawSheet(b.dataset.sheet);
      });
    }
    /* ⚙️ 설정 안: 시트 이름 · 새 시트 · 이 시트 삭제 */
    if (el.drawSheetTitle) {
      el.drawSheetTitle.addEventListener('input', function () { renameDrawSheet(el.drawSheetTitle.value, true); });
      el.drawSheetTitle.addEventListener('change', function () { renameDrawSheet(el.drawSheetTitle.value); });
      el.drawSheetTitle.addEventListener('blur', function () {
        renameDrawSheet(el.drawSheetTitle.value);
        el.drawSheetTitle.value = App.draw.title;
      });
    }
    if (el.drawSheetNewBtn) {
      el.drawSheetNewBtn.addEventListener('click', function () { Sfx.unlock(); addDrawSheet(); });
    }
    if (el.drawSheetDelBtn) {
      el.drawSheetDelBtn.addEventListener('click', function () {
        Sfx.unlock();
        if (removeDrawSheet()) {
          if (drawCfgOpen()) renderDrawSettings();
        }
      });
    }
    if (el.drawCfgClose) el.drawCfgClose.addEventListener('click', function () { closeDrawCfg(); });
    if (el.drawCfgBack) el.drawCfgBack.addEventListener('click', function () { closeDrawCfg(); });
    if (el.drawNewBtn) {
      el.drawNewBtn.addEventListener('click', function () { Sfx.unlock(); newDrawBoard(); });
    }
    [0, 1, 2, 3, 4].forEach(function (r) {
      var nameEl = el['drawName' + r];
      var cntEl = el['drawCnt' + r];
      if (nameEl) {
        nameEl.addEventListener('change', function () { setDrawName(r, nameEl.value); });
        nameEl.addEventListener('blur', function () {
          setDrawName(r, nameEl.value);
          nameEl.value = App.draw.names[r];
        });
      }
      if (cntEl) {
        cntEl.addEventListener('change', function () { setDrawCount(r, cntEl.value); cntEl.value = App.draw.counts[r]; });
        cntEl.addEventListener('blur', function () { setDrawCount(r, cntEl.value); cntEl.value = App.draw.counts[r]; });
      }
      $$('.dcg-step[data-rank="' + r + '"]').forEach(function (b) {
        b.addEventListener('click', function () {
          Sfx.unlock();
          setDrawCount(r, App.draw.counts[r] + num(b.dataset.step, 0));
        });
      });
    });
    /* 뽑기판 칸 터치 → 뽑기 (이미 뽑힌 칸은 무시하되 안내) */
    if (el.drawGrid) {
      el.drawGrid.addEventListener('click', function (ev) {
        var cell = ev.target && ev.target.closest ? ev.target.closest('.draw-cell') : null;
        if (!cell) return;
        Sfx.unlock();
        drawPick(num(cell.dataset.i, 0) + 1);
      });
    }
    if (el.drawOvOk) el.drawOvOk.addEventListener('click', function () { closeDrawPrize(); });
    if (el.drawOv) {
      el.drawOv.addEventListener('click', function (ev) {
        if (ev.target === el.drawOv || (el.drawOvCard && !el.drawOvCard.contains(ev.target))) closeDrawPrize();
      });
    }

    /* ⚡ 초능력 피구 */
    if (el.dodgeSheets) {
      el.dodgeSheets.addEventListener('click', function (ev) {
        var b = ev.target && ev.target.closest ? ev.target.closest('.dodge-sheet') : null;
        if (!b || b.disabled) return;
        Sfx.unlock();
        if (b.id === 'dodgeSheetAdd') addDodgeSheet();
        else if (b.id === 'dodgeSheetEdit') openDodgeRename();
        else if (b.id === 'dodgeSheetDel') removeDodgeSheet();
        else if (b.dataset.sheet) switchDodgeSheet(b.dataset.sheet);
      });
    }
    if (el.dodgeRenameOk) el.dodgeRenameOk.addEventListener('click', function () { Sfx.unlock(); commitDodgeRename(); });
    if (el.dodgeRenameCancel) el.dodgeRenameCancel.addEventListener('click', function () { Sfx.unlock(); closeDodgeRename(); });
    if (el.dodgeRenameInput) {
      el.dodgeRenameInput.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') { ev.preventDefault(); commitDodgeRename(); }
        else if (ev.key === 'Escape') { ev.preventDefault(); closeDodgeRename(); }
      });
    }
    if (el.dodgeCounts) {
      $$('#dodgeCounts .dodge-cnt').forEach(function (b) {
        b.addEventListener('click', function () { Sfx.unlock(); setDodgeCount(b.dataset.n); });
      });
    }
    if (el.dodgeDrawBtn) el.dodgeDrawBtn.addEventListener('click', function () { Sfx.unlock(); dodgeDraw(); });
    if (el.dodgeGrid) {
      el.dodgeGrid.addEventListener('click', function (ev) { dodgeCardClick(el.dodgeGrid, ev); });
    }
    /* ⚔️ VS 보기 — 두 팀 패널 안의 뽑기·장수·카드 터치 (v29: ♻️ 덱 되살리기 없음) */
    if (el.dodgeVs) {
      el.dodgeVs.addEventListener('click', function (ev) {
        var t = ev.target;
        var closest = function (sel) { return t && t.closest ? t.closest(sel) : null; };
        var db = closest('.dvs-draw');
        if (db) { ev.preventDefault(); Sfx.unlock(); dodgeDraw(db.dataset.draw); return; }
        var grid = closest('.dvs-grid');
        if (grid) { dodgeCardClick(grid, ev); return; }
      });
      el.dodgeVs.addEventListener('change', function (ev) {
        var t = ev.target;
        if (!t || !t.classList || !t.classList.contains('dvs-cnt')) return;
        Sfx.unlock();
        setDodgeSheetCount(t.dataset.cnt, t.value);
      });
    }
    if (el.dodgeVsToggle) {
      el.dodgeVsToggle.addEventListener('click', function () {
        Sfx.unlock();
        setDodgeVs(!dodgeVsOn());
      });
    }
    if (el.dodgeVsDrawAll) {
      el.dodgeVsDrawAll.addEventListener('click', function () { Sfx.unlock(); dodgeDrawBoth(); });
    }
    if (el.dodgeVsPickA) {
      el.dodgeVsPickA.addEventListener('change', function () { Sfx.unlock(); setDodgeVsPick('a', el.dodgeVsPickA.value); });
    }
    if (el.dodgeVsPickB) {
      el.dodgeVsPickB.addEventListener('change', function () { Sfx.unlock(); setDodgeVsPick('b', el.dodgeVsPickB.value); });
    }
    /* v30: ⏱ 경기 타이머 — ▶ 시작/⏸ 일시정지/▶ 계속 · ↺ 초기화 · 분:초 입력 · 프리셋 */
    if (el.dodgeMatchStart) {
      el.dodgeMatchStart.addEventListener('click', function () { Sfx.unlock(); matchToggle(); });
    }
    if (el.dodgeMatchReset) {
      el.dodgeMatchReset.addEventListener('click', function () { Sfx.unlock(); resetMatch(); });
    }
    if (el.dodgeMatchSet) {
      el.dodgeMatchSet.addEventListener('click', function (ev2) {
        var b = ev2.target && ev2.target.closest ? ev2.target.closest('.dm-preset') : null;
        if (!b) return;
        Sfx.unlock();
        setMatchDuration(Number(b.dataset.sec) || C.DODGE.MATCH.DEFAULT);
      });
    }
    [el.dodgeMatchMin, el.dodgeMatchSec].forEach(function (inp) {
      if (!inp) return;
      inp.addEventListener('input', function () {
        clearTimeout(Match.inputTimer);
        Match.inputTimer = setTimeout(function () { commitMatchInputs(); }, 220);
      });
      inp.addEventListener('change', function () {
        clearTimeout(Match.inputTimer);
        commitMatchInputs();
      });
      inp.addEventListener('keydown', function (ev2) {
        if (ev2.key === 'Enter') { ev2.preventDefault(); clearTimeout(Match.inputTimer); commitMatchInputs(); }
      });
    });
    /* v30: 📖 카드 설명(도감) — 28장 목록 ↔ 카드 하나 크게 */
    if (el.dodgeCatBtn) el.dodgeCatBtn.addEventListener('click', function () { openDodgeCatalog(); });
    if (el.dodgeCatClose) el.dodgeCatClose.addEventListener('click', function () { Sfx.unlock(); closeDodgeCatalog(); });
    if (el.dodgeCatBack) el.dodgeCatBack.addEventListener('click', function () { Sfx.unlock(); Cat.id = ''; renderDodgeCatalog(); });
    if (el.dodgeCatBody) {
      el.dodgeCatBody.addEventListener('click', function (ev2) {
        var chip = ev2.target && ev2.target.closest ? ev2.target.closest('.dcat-chip') : null;
        if (chip) { showDodgeCatalogCard(chip.dataset.id); return; }
        var pk = ev2.target && ev2.target.closest ? ev2.target.closest('.dcat-detail') : null;
        if (pk && ev2.target === el.dodgeCatBody) { Cat.id = ''; renderDodgeCatalog(); }
      });
    }
    if (el.dodgeCat) {
      el.dodgeCat.addEventListener('click', function (ev2) {
        if (ev2.target === el.dodgeCat) closeDodgeCatalog();
      });
    }
    /* v73: 📋 전체 보기 (카드 도감) */
    bindCardCat();
    if (el.dodgeGrid) {
      el.dodgeGrid.addEventListener('keydown', function (ev) { dodgeCardKey(el.dodgeGrid, ev); });
    }
    if (el.dodgeVs) {
      el.dodgeVs.addEventListener('keydown', function (ev) {
        var t = ev.target;
        var closest = function (sel) { return t && t.closest ? t.closest(sel) : null; };
        var grid = closest('.dvs-grid');
        if (grid) dodgeCardKey(grid, ev);
      });
    }
    if (el.dodgeUseBtn) el.dodgeUseBtn.addEventListener('click', function () { Sfx.unlock(); useDodgeCard(); });
    if (el.dodgeCancelBtn) el.dodgeCancelBtn.addEventListener('click', function () { Sfx.unlock(); cancelDodgeCard(); });
    if (el.dodgeOv) {
      el.dodgeOv.addEventListener('click', function (ev) {
        /* 카드 바깥(어두운 배경)을 눌러도 취소와 똑같이 닫힙니다 */
        if (ev.target === el.dodgeOv) cancelDodgeCard();
      });
    }

    /* 🎲 주사위 */
    el.diceRollBtn.addEventListener('click', function () { Sfx.unlock(); rollDice(); });
    /* 주사위 숫자 범위: 빠른 칩 · 직접 설정 */
    $$('#diceRange .dice-chip[data-max]').forEach(function (b) {
      b.addEventListener('click', function () {
        setDiceRange(num(b.dataset.min, 1), num(b.dataset.max, 6), false);
      });
    });
    el.diceCustomBtn.addEventListener('click', function () {
      if (App.dice.rolling) return;
      App.dice.custom = true;
      saveDiceRange();
      renderDiceRange();
      Sfx.tap();
    });
    el.diceMinMinus.addEventListener('click', function () { nudgeDiceRange('min', -1); });
    el.diceMinPlus.addEventListener('click', function () { nudgeDiceRange('min', 1); });
    el.diceMaxMinus.addEventListener('click', function () { nudgeDiceRange('max', -1); });
    el.diceMaxPlus.addEventListener('click', function () { nudgeDiceRange('max', 1); });

    /* 패치 배지 — 서비스 워커 캐시만 비우고 새로고침 (localStorage·IndexedDB·Firebase 데이터는 그대로) */
    if (el.patchRefresh) {
      var patchGo = function () {
        toast('최신 버전 불러오는 중…');
        var done = false;
        var finish = function () {
          if (done) return;
          done = true;
          var u = new URL(location.href);
          u.searchParams.set('_r', Date.now());
          location.replace(u.toString());
        };
        var tasks = [];
        try {
          if ('caches' in window) {
            tasks.push(caches.keys().then(function (ks) {
              return Promise.all(ks.map(function (k) { return caches.delete(k); }));
            }));
          }
          if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
            tasks.push(navigator.serviceWorker.getRegistrations().then(function (regs) {
              return Promise.all(regs.map(function (r) { return r.update().catch(function () {}); }));
            }));
          }
        } catch (e) {}
        /* 안내 문구가 보이도록 최소 0.25초는 두고, 늦어도 0.9초 안에 새로고침 */
        var afterTasks = function () { setTimeout(finish, 250); };
        Promise.all(tasks).then(afterTasks, afterTasks);
        setTimeout(finish, 900);
      };
      el.patchRefresh.addEventListener('click', patchGo);
      el.patchRefresh.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); patchGo(); }
      });
    }

    /* 안드로이드 하드웨어/제스처 뒤로가기 · 브라우저 뒤로가기 */
    window.addEventListener('popstate', function (e) {
      cpTourConsumed = false;
      try {
        var T = window.CircuitPickTour;
        if (T) {
          if (T.isActive && T.isActive()) { try { T.skip(); } catch (e1) {} cpTourConsumed = true; }
          else if (T.isPickerOpen && T.isPickerOpen()) { try { T.closePicker(); } catch (e2) {} cpTourConsumed = true; }
          else if (T.introShown && T.introShown()) { try { T.dismissIntro(); } catch (e3) {} cpTourConsumed = true; }
        }
      } catch (err) {}
      Nav.applying = true;
      try { applyNavState(e.state); } finally { Nav.applying = false; }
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
    el.tabMusicBtn.addEventListener('click', function () { openSongs(); });
    el.tabMusicFile.addEventListener('change', function () {
      var f = el.tabMusicFile.files && el.tabMusicFile.files[0];
      if (f) addSongFile(f);
      el.tabMusicFile.value = '';
    });
    el.tabMusicClear.addEventListener('click', function () { setMusicFile(null); });
    /* 🎧 v42 — 기본 비트 10곡: 골라서 바로 틀기 · ◀▶ 로 한 곡씩 · 🔁 자동 다음 곡 · 🔀 셔플 */
    if (el.tabBeatSel) el.tabBeatSel.addEventListener('change', function () {
      pickBeat(num(el.tabBeatSel.value, 1));
    });
    if (el.tabBeatPrev) el.tabBeatPrev.addEventListener('click', function () {
      var b = beatState();
      pickBeat(b.idx <= 1 ? C.BEATS.length : b.idx - 1);
    });
    if (el.tabBeatNext) el.tabBeatNext.addEventListener('click', function () {
      var b = beatState();
      pickBeat(b.idx >= C.BEATS.length ? 1 : b.idx + 1);
    });
    if (el.tabBeatAuto) el.tabBeatAuto.addEventListener('click', function () {
      var b = beatState();
      beatSave({ idx: b.idx, auto: !b.auto, shuffle: b.shuffle, on: b.on });
      if (Tab.beatOn) { ensureAudio().loop = !beatState().auto; }
      renderBeatUI();
      Sfx.tap();
      publishSoon();
    });
    if (el.tabBeatShuffle) el.tabBeatShuffle.addEventListener('click', function () {
      var b = beatState();
      beatSave({ idx: b.idx, auto: b.auto, shuffle: !b.shuffle, on: b.on });
      renderBeatUI();
      Sfx.tap();
      publishSoon();
    });
    /* 🔗 v41 — 유튜브 링크 적용 · 해제 · 미리보기 접기/펼치기 */
    if (el.tabYtApply) el.tabYtApply.addEventListener('click', function () { applyYouTubeFromInput(); });
    if (el.tabYtUrl) el.tabYtUrl.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); applyYouTubeFromInput(); }
    });
    if (el.tabYtClear) el.tabYtClear.addEventListener('click', function () { clearYouTube(false); Sfx.tap(); });
    if (el.tabYtToggle) el.tabYtToggle.addEventListener('click', function () {
      setYtPreviewOpen(!Tab.ytPreviewOpen);
      Sfx.tap();
    });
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
    /* v40: 타바타 진행 화면 한 줄 조절 바 — 음악 볼륨 · 노래 타이밍 */
    if (el.tabLiveVol) {
      el.tabLiveVol.addEventListener('input', function () {
        Tab.liveVolDrag = true;
        setVolume(num(el.tabLiveVol.value, 70) / 100);
      });
      el.tabLiveVol.addEventListener('change', function () {
        Tab.liveVolDrag = false;
        setVolume(num(el.tabLiveVol.value, 70) / 100);
      });
    }
    if (el.tabLiveSeek) {
      el.tabLiveSeek.addEventListener('input', function () {
        Tab.liveSeekDrag = true;
        seekMusic(num(el.tabLiveSeek.value, 0), !(Tab.running && !Tab.paused));
      });
      el.tabLiveSeek.addEventListener('change', function () {
        Tab.liveSeekDrag = false;
        seekMusic(num(el.tabLiveSeek.value, 0), !(Tab.running && !Tab.paused));
      });
    }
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
      /* v37 — 음소거 대신 소리 설정 팝업 (배경음악·효과음 따로) */
      openSnd();
    });
    el.fullBtn.addEventListener('click', toggleFull);

    /* =========================================================
     * 🔊 v37 — 소리 설정 팝업 (스마트킥과 같은 모양)
     *   🔔 효과음 ON/OFF + 볼륨 · 🎵 배경음악 ON/OFF + 볼륨 + 지금 곡/다른 곡
     * ======================================================= */
    if (el.sndClose) el.sndClose.addEventListener('click', function () { closeSnd(); });
    if (el.sndDone) el.sndDone.addEventListener('click', function () { closeSnd(); });
    if (el.sndModal) el.sndModal.addEventListener('click', function (ev) { if (ev.target === el.sndModal) closeSnd(); });

    if (el.sndSfxSw) el.sndSfxSw.addEventListener('click', function () {
      App.sound = !App.sound;
      Sfx.setEnabled(App.sound);
      if (Tab.audio) Tab.audio.muted = !App.sound;
      if (Tab.yt.videoId) ytSetMuted(!App.sound);
      if (!App.sound) { voiceClear(); try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {} }
      preloadVoice();
      saveSettings(); updateHeader(); sndRender();
      if (App.sound) { Sfx.unlock(); Sfx.tap(); }
    });
    if (el.sndSfxVol) {
      el.sndSfxVol.addEventListener('input', function () {
        App.sfxVolume = Math.min(1, Math.max(0, num(el.sndSfxVol.value, 100) / 100));
        Sfx.unlock();
        Sfx.setVolume(App.sfxVolume);
        if (el.sndSfxVal) el.sndSfxVal.textContent = el.sndSfxVol.value + '%';
      });
      el.sndSfxVol.addEventListener('change', function () {
        saveSettings(); sndRender();
        if (App.sound) Sfx.tap();
      });
    }

    if (el.sndBgmSw) el.sndBgmSw.addEventListener('click', function () {
      App.bgmOn = !App.bgmOn;
      if (typeof Bgm !== 'undefined') {
        Bgm.setOn(App.bgmOn);
        if (App.bgmOn) wordBgmSync();
      }
      saveSettings(); updateHeader(); sndRender();
      if (App.sound) Sfx.tap();
    });
    if (el.sndBgmVol) {
      el.sndBgmVol.addEventListener('input', function () {
        App.bgmVolume = Math.min(1, Math.max(0, num(el.sndBgmVol.value, 25) / 100));
        /* 게임 안에서 직접 맞추면 그 모드만 '내 취향'으로 기억 */
        var mode = bgmActiveMode();
        if (mode) bgmSaveModeVolume(mode, App.bgmVolume);
        if (typeof Bgm !== 'undefined') Bgm.setVolume(App.bgmVolume);
        if (el.sndBgmVal) el.sndBgmVal.textContent = el.sndBgmVol.value + '%';
      });
      el.sndBgmVol.addEventListener('change', function () { saveSettings(); sndRender(); });
    }
    /* 🎯 적정 볼륨 — 지금 모드의 최적값(몸으로 말해요 40% · 나머지 25%) + 효과음 100%로 즉시 원상복구 */
    if (el.sndBgmReset) el.sndBgmReset.addEventListener('click', function () {
      var mode = bgmActiveMode();
      if (mode) {
        bgmClearModeVolume(mode);
        App.bgmVolume = BGM_MODE_DEFAULT[mode];
      } else {
        ['charades', 'guess', 'quiz'].forEach(function (m) { bgmClearModeVolume(m); });
        App.bgmVolume = 0.25;
      }
      App.sfxVolume = 1;
      Sfx.setVolume(App.sfxVolume);
      if (typeof Bgm !== 'undefined') Bgm.setVolume(App.bgmVolume);
      App.bgmModeApplied = mode || '';
      saveSettings(); sndRender(); updateHeader();
      if (App.sound) { Sfx.unlock(); Sfx.tap(); }
      toast('🎯 ' + (mode
        ? (BGM_MODE_LABEL[mode] + ' 최적 ' + sndPct(App.bgmVolume) + '%')
        : '효과음 100% · 배경음악 25%') + '로 맞췄어요');
    });
    /* 🎶 다른 곡 */
    if (el.sndNextTrack) el.sndNextTrack.addEventListener('click', function () {
      if (typeof Bgm === 'undefined') return;
      var was = Bgm.state().playing;
      Bgm.next();
      if (!was) wordBgmSync();
      sndRender(); updateHeader();
      if (App.sound) Sfx.tap();
    });

    /* 📡 TV/폰 연동 */
    el.syncBtn.addEventListener('click', openSync);
    el.syncClose.addEventListener('click', function () { closeAux('sync'); });
    el.syncModal.addEventListener('click', function (e) {
      if (e.target === el.syncModal) closeAux('sync');
    });
    el.syncConnect.addEventListener('click', function () { syncConnect(el.syncRoom.value); });
    el.syncDisconnect.addEventListener('click', function () { syncDisconnect(); });
    el.syncRoom.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); syncConnect(el.syncRoom.value); }
    });
    el.syncRoom.addEventListener('input', function () {
      var v = String(el.syncRoom.value || '').replace(/[^0-9]/g, '').slice(0, 4);
      if (el.syncRoom.value !== v) el.syncRoom.value = v;
    });

    /* 🎵 우리 도장 노래 목록 */
    el.songClose.addEventListener('click', function () { closeAux('song'); });
    el.songModal.addEventListener('click', function (e) {
      if (e.target === el.songModal) closeAux('song');
    });
    el.songUploadBtn.addEventListener('click', function () { try { el.songFile.click(); } catch (e) {} });
    el.songFile.addEventListener('change', function () {
      var f = el.songFile.files && el.songFile.files[0];
      if (f) addSongFile(f);
      el.songFile.value = '';
    });
    el.songList.addEventListener('click', function (e) {
      var del = e.target.closest ? e.target.closest('[data-sdel]') : null;
      if (del) { armSongDelete(del); return; }
      var pick = e.target.closest ? e.target.closest('[data-pick]') : null;
      if (pick) selectSong(pick.getAttribute('data-pick'));
    });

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
      if (managerNameClick(e)) return;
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
      /* 지운 종목의 바꾼 이름도 같이 지웁니다 (같은 id가 되살아나도 이름이 붙지 않게) */
      if (App.names[id]) { delete App.names[id]; saveNames(); renderRenamedBar(); }
      App.armDel = null;
      saveCustom(); renderManager(); updateHeader();
      toast('🗑️ 종목을 삭제했어요');
    });

    el.customList.addEventListener('keydown', managerNameKey);

    el.builtinList.addEventListener('click', function (e) {
      if (managerNameClick(e)) return;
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

    el.builtinList.addEventListener('keydown', managerNameKey);

    el.mSearch.addEventListener('input', renderManager);
    if (el.namesReset) el.namesReset.addEventListener('click', restoreAllNames);
    el.allOn.addEventListener('click', function () {
      App.disabled[App.mode] = [];
      App.hidden[App.mode] = [];
      saveDisabled(); saveHidden(); renderManager(); updateHeader();
      toast('↩️ 기본 종목을 모두 되살렸어요');
    });

    /* Patch 1.0.80 — 하단 조작 줄의 30·40·50초 서킷 타이머 버튼 줄을 제거했습니다.
       타바타 타이머(🔥 타바타로 이어하기)는 그대로이고, timerBar 코드는 남겨 둡니다. */
    el.tbPause.addEventListener('click', togglePause);
    el.tbStop.addEventListener('click', stopTimer);

    window.addEventListener('resize', function () {
      clearTimeout(App._rz);
      App._rz = setTimeout(function () { layout(); applyTabataChrome(); wordFitCharadeCard(); }, 90);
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
        /* ✏️ 이름 고치는 중이면 그 칸만 닫기 (관리 창은 그대로) */
        if (App.editId) { stopEditName(); e.preventDefault(); return; }
        if (CardCat.open) { closeCardCat(); e.preventDefault(); return; }
        if (Cat.open) { closeDodgeCatalog(); e.preventDefault(); }
        else if (drawPrizeOpen()) { closeDrawPrize(); e.preventDefault(); }
        else if (el.syncModal && el.syncModal.classList.contains('show')) { closeAux('sync'); e.preventDefault(); }
        else if (el.songModal && el.songModal.classList.contains('show')) { closeAux('song'); e.preventDefault(); }
        else if (drawCfgOpen()) { closeDrawCfg(); e.preventDefault(); }
        else if (el.mgrModal.classList.contains('show')) { closeManager(); e.preventDefault(); }
        else if (App.view !== 'home') { goBack(); e.preventDefault(); }
        return;
      }
      if (typing || CardCat.open || el.mgrModal.classList.contains('show') ||
        (el.syncModal && el.syncModal.classList.contains('show')) ||
        (el.songModal && el.songModal.classList.contains('show')) ||
        drawCfgOpen()) return;

      /* 🔊 v37 — 어느 화면에서든 S = 소리 설정 팝업 (홈 포함) */
      if (e.key === 's' || e.key === 'S') {
        e.preventDefault();
        openSnd();
        return;
      }

      /* 홈: 1·2·3·4 로 모드 선택 */
      if (App.view === 'home') {
        if (/^[1-4]$/.test(e.key)) {
          e.preventDefault();
          enterMode(['circuit', 'rope', 'tabata', 'dice'][num(e.key, 1) - 1]);
        }
        return;
      }

      /* 🧰 도구: 주사위 탭에서만 Space·Enter 로 굴리기 */
      if (App.view === 'dice') {
        if (App.tool !== 'dice') return;
        if (e.key === ' ' || e.key === 'Enter') {
          if (tag === 'button') return;
          e.preventDefault();
          rollDice();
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
      } else if (e.key === 'f' || e.key === 'F') {
        e.preventDefault(); toggleFull();
      } else if (e.key === 'e' || e.key === 'E') {
        e.preventDefault(); openManager();
      } else if (/^[1-8]$/.test(e.key)) {
        flipCard(parseInt(e.key, 10) - 1);
      }
    });

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        /* 🔊 v37 — 바탕화면·다른 앱·다른 탭으로 나가면 단어 게임 배경음악을 '즉시' 멈춥니다 */
        if (typeof Bgm !== 'undefined') Bgm.hardStop();
        /* 📱 v46 — 폰↔PC 연동 중에는 이 기기가 숨는다고 방의 타이머를 멈추지 않습니다.
           (사진 찍으려고 홈으로 나가는 순간 교실 PC/TV 의 타바타까지 멈추던 문제)
           이 기기의 소리·그리기만 잠깐 멈추고 running/paused 와 방 상태는 그대로 둡니다. */
        if (Sync.connected) { hiddenWhileSynced(); return; }
        if (Timer.running && !Timer.paused) togglePause();
        if (Tab.running && !Tab.paused) tabataPause();
        if (Wg.timer.status === 'running') wordTimerToggle();
        return;
      }
      /* 연동 중에 숨었다 돌아오면 방의 벽시계에 이 기기 화면만 맞춥니다 (아무것도 보내지 않음) */
      if (Vis.syncedHidden) { visibleWhileSynced(); return; }
      /* 돌아오면 단어 게임 중일 때만 다시 흐릅니다 */
      wordBgmSync();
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
    el.viewTools = $('#viewTools');
    el.toolsTabs = $('#toolsTabs');
    el.toolsNote = $('#toolsNote');
    el.viewDice = $('#viewDice');
    el.viewDraw = $('#viewDraw');
    el.viewDodge = $('#viewDodge');
    /* v31: 📝 단어 게임 */
    el.viewWord = $('#viewWord');
    el.wgMenu = $('#wgMenu'); el.wgCatalog = $('#wgCatalog'); el.wgTopics = $('#wgTopics'); el.wgSetup = $('#wgSetup');
    el.wgCatalogBtn = $('#wgCatalogBtn'); el.wgCatalogBack = $('#wgCatalogBack'); el.wgCatalogTabs = $('#wgCatalogTabs');
    el.wgCatalogDiffs = $('#wgCatalogDiffs'); el.wgCatalogGrid = $('#wgCatalogGrid'); el.wgCatalogCount = $('#wgCatalogCount'); el.wgCatScroll = $('#wgCatScroll');
    el.wgGuess = $('#wgGuess'); el.wgCharPick = $('#wgCharPick'); el.wgCharade = $('#wgCharade');
    el.wgTopicsBack = $('#wgTopicsBack'); el.wgTopicsMode = $('#wgTopicsMode'); el.wgTopicGrid = $('#wgTopicGrid');
    el.wgSetupBack = $('#wgSetupBack'); el.wgSetupInfo = $('#wgSetupInfo');
    el.wgCountMinus = $('#wgCountMinus'); el.wgCountVal = $('#wgCountVal'); el.wgCountPlus = $('#wgCountPlus');
    el.wgDiffChips = $('#wgDiffChips'); el.wgTeamList = $('#wgTeamList'); el.wgTeamAdd = $('#wgTeamAdd');
    el.wgTimeCard = $('#wgTimeCard'); el.wgTimeRow = $('#wgTimeRow'); el.wgTimeMin = $('#wgTimeMin'); el.wgTimeSec = $('#wgTimeSec');
    el.wgTimeNone = $('#wgTimeNone'); el.wgTimeNoneWrap = $('#wgTimeNoneWrap'); el.wgStartBtn = $('#wgStartBtn');
    el.wgGuessBack = $('#wgGuessBack'); el.wgGuessMeta = $('#wgGuessMeta'); el.wgGuessProg = $('#wgGuessProg');
    el.wgGuessScoreBtn = $('#wgGuessScoreBtn'); el.wgGuessStage = $('#wgGuessStage'); el.wgGuessCard = $('#wgGuessCard');
    el.wgGuessTopicTag = $('#wgGuessTopicTag'); el.wgGuessEmoji = $('#wgGuessEmoji'); el.wgGuessChars = $('#wgGuessChars');
    el.wgGuessAnswer = $('#wgGuessAnswer'); el.wgGuessTip = $('#wgGuessTip');
    el.wgCharsBtn = $('#wgCharsBtn'); el.wgHintBtn = $('#wgHintBtn'); el.wgAnswerBtn = $('#wgAnswerBtn'); el.wgTeamAward = $('#wgTeamAward');
    el.wgGuessPrev = $('#wgGuessPrev'); el.wgGuessNext = $('#wgGuessNext');
    el.wgCharPickBack = $('#wgCharPickBack'); el.wgCharPickStep = $('#wgCharPickStep'); el.wgCharPickSub = $('#wgCharPickSub'); el.wgCharTeams = $('#wgCharTeams');
    el.wgCharadeBack = $('#wgCharadeBack'); el.wgCharTeam = $('#wgCharTeam'); el.wgCharScore = $('#wgCharScore'); el.wgCharProg = $('#wgCharProg'); el.wgCharScoreBtn = $('#wgCharScoreBtn');
    el.wgTimerRow = $('#wgTimerRow'); el.wgTimerClock = $('#wgTimerClock'); el.wgTimerToggle = $('#wgTimerToggle'); el.wgTimerReset = $('#wgTimerReset');
    el.wgCharStage = $('#wgCharStage'); el.wgCharCard = $('#wgCharCard'); el.wgCharTopicTag = $('#wgCharTopicTag'); el.wgCharEmoji = $('#wgCharEmoji');
    el.wgCharWord = $('#wgCharWord'); el.wgCharTip = $('#wgCharTip');
    el.wgCharCorrect = $('#wgCharCorrect'); el.wgCharPass = $('#wgCharPass'); el.wgCharPrev = $('#wgCharPrev'); el.wgCharNext = $('#wgCharNext');
    el.wgCount = $('#wgCount'); el.wgCountNum = $('#wgCountNum');
    el.wgScoreModal = $('#wgScoreModal'); el.wgScoreTitle = $('#wgScoreTitle'); el.wgScoreClose = $('#wgScoreClose'); el.wgScoreSub = $('#wgScoreSub'); el.wgScoreList = $('#wgScoreList'); el.wgScoreOk = $('#wgScoreOk');
    el.wgRankModal = $('#wgRankModal'); el.wgRankCard = $('#wgRankCard'); el.wgRankIco = $('#wgRankIco'); el.wgRankTitle = $('#wgRankTitle'); el.wgRankSub = $('#wgRankSub'); el.wgRankList = $('#wgRankList');
    el.wgRankGuessActs = $('#wgRankGuessActs'); el.wgRankEdit = $('#wgRankEdit'); el.wgRankHome = $('#wgRankHome');
    el.wgRankCharActs = $('#wgRankCharActs'); el.wgRankNextTeam = $('#wgRankNextTeam'); el.wgRankHomeChar = $('#wgRankHomeChar');
    el.wgTeamNone = $('#wgTeamNone'); el.wgTeamNoneHint = $('#wgTeamNoneHint');
    el.wgQuiz = $('#wgQuiz'); el.wgQuizBack = $('#wgQuizBack'); el.wgQuizMeta = $('#wgQuizMeta'); el.wgQuizProg = $('#wgQuizProg');
    el.wgQuizScoreBtn = $('#wgQuizScoreBtn'); el.wgQuizTitle = $('.wg-quiz-title'); el.wgQuizBody = $('.wg-quiz-body');
    el.wgQuizHints = $('#wgQuizHints'); el.wgQuizEmpty = $('#wgQuizEmpty'); el.wgQuizStage = $('#wgQuizStage'); el.wgQuizCard = $('#wgQuizCard');
    el.wgQuizTopicTag = $('#wgQuizTopicTag'); el.wgQuizEmoji = $('#wgQuizEmoji'); el.wgQuizAnswer = $('#wgQuizAnswer');
    el.wgQuizHintBtn = $('#wgQuizHintBtn'); el.wgQuizAnswerBtn = $('#wgQuizAnswerBtn'); el.wgQuizAward = $('#wgQuizAward');
    el.wgQuizPrev = $('#wgQuizPrev'); el.wgQuizNext = $('#wgQuizNext');
    el.dodgeBoard = $('#dodgeBoard');
    el.dodgeGrid = $('#dodgeGrid');
    el.dodgeEmpty = $('#dodgeEmpty');
    el.dodgeSheets = $('#dodgeSheets');
    el.dodgeSheetName = $('#dodgeSheetName');
    el.dodgeRename = $('#dodgeRename');
    el.dodgeRenameInput = $('#dodgeRenameInput');
    el.dodgeRenameOk = $('#dodgeRenameOk');
    el.dodgeRenameCancel = $('#dodgeRenameCancel');
    el.dodgeCounts = $('#dodgeCounts');
    el.dodgeDrawBtn = $('#dodgeDrawBtn');
    el.dodgeSum = $('#dodgeSum');
    /* v28: ⚔️ VS 보기 */
    el.dodgeVsBar = $('#dodgeVsBar');
    el.dodgeVsToggle = $('#dodgeVsToggle');
    el.dodgeVsPicks = $('#dodgeVsPicks');
    el.dodgeVsPickA = $('#dodgeVsPickA');
    el.dodgeVsPickB = $('#dodgeVsPickB');
    el.dodgeVsDrawAll = $('#dodgeVsDrawAll');
    el.dodgeVs = $('#dodgeVs');
    /* v30: ⏱ 경기 타이머 + 📖 카드 설명 */
    el.dodgeMatch = $('#dodgeMatch');
    el.dodgeMatchLeft = $('#dodgeMatchLeft');
    el.dodgeMatchBadge = $('#dodgeMatchBadge');
    el.dodgeMatchSet = $('#dodgeMatchSet');
    el.dodgeMatchMin = $('#dodgeMatchMin');
    el.dodgeMatchSec = $('#dodgeMatchSec');
    el.dodgeMatchStart = $('#dodgeMatchStart');
    el.dodgeMatchReset = $('#dodgeMatchReset');
    el.dodgeCatBtn = $('#dodgeCatBtn');
    el.dodgeCat = $('#dodgeCat');
    el.dodgeCatBody = $('#dodgeCatBody');
    el.dodgeCatTitle = $('#dodgeCatTitle');
    el.dodgeCatBack = $('#dodgeCatBack');
    el.dodgeCatClose = $('#dodgeCatClose');
    /* v73: 📋 전체 보기 (카드 도감) */
    el.catOpenBtn = $('#catOpenBtn');
    el.cpCatalog = $('#cpCatalog');
    el.cpCatTitle = $('#cpCatTitle');
    el.cpCatBack = $('#cpCatBack');
    el.cpCatClose = $('#cpCatClose');
    el.cpCatTabs = $('#cpCatTabs');
    el.cpCatScroll = $('#cpCatScroll');
    el.cpCatGrid = $('#cpCatGrid');
    el.dodgeOv = $('#dodgeOv');
    el.dodgeOvCard = $('#dodgeOvCard');
    el.dodgeOvPoke = $('#dodgeOvPoke');
    el.dodgeOvTime = $('#dodgeOvTime');
    el.dodgeOvStars = $('#dodgeOvStars');
    el.dodgeOvName = $('#dodgeOvName');
    el.dodgeOvArt = $('#dodgeOvArt');
    el.dodgeOvSkill = $('#dodgeOvSkill');
    el.dodgeUseBtn = $('#dodgeUseBtn');
    el.dodgeCancelBtn = $('#dodgeCancelBtn');
    el.dodgeBurn = $('#dodgeBurn');
    el.dodgeOvTimer = $('#dodgeOvTimer');
    el.dodgeOvLeft = $('#dodgeOvLeft');
    el.dodgeOvBarFill = $('#dodgeOvBarFill');
    el.dodgeOvHint = $('#dodgeOvHint');
    el.drawBoard = $('#drawBoard');
    el.drawGrid = $('#drawGrid');
    el.drawSum = $('#drawSum');
    el.drawThemes = $('#drawThemes');
    el.drawPickForm = $('#drawPickForm');
    el.drawPickNo = $('#drawPickNo');
    el.drawPickBtn = $('#drawPickBtn');
    el.drawCfgBtn = $('#drawCfgBtn');
    el.drawCfgModal = $('#drawCfgModal');
    el.drawCfgClose = $('#drawCfgClose');
    el.drawCfgBack = $('#drawCfgBack');
    el.drawTitle = $('#drawTitle');
    el.drawSheets = $('#drawSheets');
    el.drawSheetName = $('#drawSheetName');
    el.drawSheetTitle = $('#drawSheetTitle');
    el.drawSheetNewBtn = $('#drawSheetNewBtn');
    el.drawSheetDelBtn = $('#drawSheetDelBtn');
    el.drawSheetHint = $('#drawSheetHint');
    el.drawNewBtn = $('#drawNewBtn');
    el.drawTotal = $('#drawTotal');
    el.drawName0 = $('#drawName0');
    el.drawName1 = $('#drawName1');
    el.drawName2 = $('#drawName2');
    el.drawName3 = $('#drawName3');
    el.drawName4 = $('#drawName4');
    el.drawCnt0 = $('#drawCnt0');
    el.drawCnt1 = $('#drawCnt1');
    el.drawCnt2 = $('#drawCnt2');
    el.drawCnt3 = $('#drawCnt3');
    el.drawCnt4 = $('#drawCnt4');
    el.drawOv = $('#drawOv');
    el.drawFx = $('#drawFx');
    el.drawOvCard = $('#drawOvCard');
    el.drawOvRank = $('#drawOvRank');
    el.drawOvTitle = $('#drawOvTitle');
    el.drawOvPrize = $('#drawOvPrize');
    el.drawOvNo = $('#drawOvNo');
    el.drawOvOk = $('#drawOvOk');
    el.diceScene = $('#diceScene');
    el.diceToss = $('#diceToss');
    el.diceCube = $('#diceCube');
    el.diceShadow = $('#diceShadow');
    el.diceResult = $('#diceResult');
    el.diceNum = $('#diceNum');
    el.diceRollBtn = $('#diceRollBtn');
    el.diceRange = $('#diceRange');
    el.diceRangeEdit = $('#diceRangeEdit');
    el.diceCustomBtn = $('#diceCustomBtn');
    el.diceMinVal = $('#diceMinVal');
    el.diceMaxVal = $('#diceMaxVal');
    el.diceMinMinus = $('#diceMinMinus');
    el.diceMinPlus = $('#diceMinPlus');
    el.diceMaxMinus = $('#diceMaxMinus');
    el.diceMaxPlus = $('#diceMaxPlus');
    el.diceHint = $('#diceHint');
    el.hubCards = $('#hubCards');
    el.patchRefresh = $('#patchRefresh');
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
    /* 🔊 v37 — 소리 설정 팝업 */
    el.sndModal = $('#sndModal');
    el.sndClose = $('#sndClose');
    el.sndDone = $('#sndDone');
    el.sndSfxRow = $('#sndSfxRow');
    el.sndSfxSw = $('#sndSfxSw');
    el.sndSfxVol = $('#sndSfxVol');
    el.sndSfxVal = $('#sndSfxVal');
    el.sndBgmRow = $('#sndBgmRow');
    el.sndBgmSw = $('#sndBgmSw');
    el.sndBgmVol = $('#sndBgmVol');
    el.sndBgmVal = $('#sndBgmVal');
    el.sndBgmTrack = $('#sndBgmTrack');
    el.sndBgmModeTxt = $('#sndBgmModeTxt');
    el.sndBgmReset = $('#sndBgmReset');
    el.sndNextTrack = $('#sndNextTrack');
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
    el.renamedBar = $('#renamedBar');
    el.renamedCount = $('#renamedCount');
    el.namesReset = $('#namesReset');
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
    el.tabSongLabel = $('#tabSongLabel');
    el.tabMusicBtn = $('#tabMusicBtn');
    el.tabMusicFile = $('#tabMusicFile');
    el.tabMusicClear = $('#tabMusicClear');
    /* 🎧 v42 — 기본 비트 10곡 */
    el.tabBeatRow = $('#tabBeatRow');
    el.tabBeatSel = $('#tabBeatSel');
    el.tabBeatPrev = $('#tabBeatPrev');
    el.tabBeatNext = $('#tabBeatNext');
    el.tabBeatAuto = $('#tabBeatAuto');
    el.tabBeatShuffle = $('#tabBeatShuffle');
    el.tabBeatNow = $('#tabBeatNow');
    el.syncBtn = $('#syncBtn');
    el.syncPill = $('#syncPill');
    el.syncModal = $('#syncModal');
    el.syncClose = $('#syncClose');
    el.syncRoom = $('#syncRoom');
    el.syncConnect = $('#syncConnect');
    el.syncDisconnect = $('#syncDisconnect');
    el.syncStatus = $('#syncStatus');
    el.songModal = $('#songModal');
    el.songClose = $('#songClose');
    el.songDesc = $('#songDesc');
    el.songUploadBtn = $('#songUploadBtn');
    el.songFile = $('#songFile');
    el.songStatus = $('#songStatus');
    el.songList = $('#songList');
    el.tabVol = $('#tabVol');
    el.tabSeek = $('#tabSeek');
    el.tabSeekWrap = $('#tabSeekWrap');
    el.tabSeekTime = $('#tabSeekTime');
    el.tabYtUrl = $('#tabYtUrl');
    el.tabYtApply = $('#tabYtApply');
    el.tabYtClear = $('#tabYtClear');
    el.tabYtNote = $('#tabYtNote');
    el.tabYtMsg = $('#tabYtMsg');
    el.tabYtBox = $('#tabYtBox');
    el.tabYtTitle = $('#tabYtTitle');
    el.tabYtToggle = $('#tabYtToggle');
    el.tabYtFrame = $('#tabYtFrame');
    el.tabYtMount = $('#tabYtMount');
    el.tabLive = $('#tabLive');
    el.tabLiveVol = $('#tabLiveVol');
    el.tabLiveVolVal = $('#tabLiveVolVal');
    el.tabLiveSeekRow = $('#tabLiveSeekRow');
    el.tabLiveSeek = $('#tabLiveSeek');
    el.tabLiveTime = $('#tabLiveTime');
    el.tabLiveSong = $('#tabLiveSong');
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
    loadDiceRange();
    loadTool();
    loadDraw();
    loadDodge();
    loadWord();
    setInterval(dodgeTick, 250);
    Sfx.setEnabled(App.sound);
    Sfx.setVolume(App.sfxVolume);
    /* 🎵 v37 — 배경음악 설정 복원 (게임에 들어갈 때 모드별 최적 볼륨이 자동 적용됩니다) */
    if (typeof Bgm !== 'undefined') {
      Bgm.setOn(App.bgmOn);
      Bgm.setVolume(App.bgmVolume);
    }
    /* 코치 목소리 mp3는 첫 화면에서 미리 받아 둡니다
       (탭하기 전에도 받기 시작 → 시작 버튼에서 바로, 0ms로 재생) */
    preloadVoice();
    /* v40: PC(TV)가 한 번도 화면을 누르지 않은 채 실시간 연동만 보고 있어도
       첫 사용자 제스처(터치·마우스·키)에서 AudioContext 잠금을 확실히 풀어 둡니다.
       듣기 전용(수신) 중에도 같은 함수가 불리므로 {once} 없이 항상 깨워 둡니다. */
    var wakeAudio = function () { Sfx.unlock(); preloadVoice(); };
    document.addEventListener('pointerdown', wakeAudio, { capture: true, passive: true });
    document.addEventListener('touchstart', wakeAudio, { capture: true, passive: true });
    document.addEventListener('keydown', wakeAudio, true);

    el.fEmoji.innerHTML = C.PRESET_EMOJI.map(function (e) {
      return '<button type="button">' + e + '</button>';
    }).join('');

    Form.cat = App.mode === 'rope' ? 'rope_basic' : 'taekwondo';
    renderFormChips();
    bind();
    /* 앱은 항상 홈에서 시작 — 하드웨어 뒤로가기가 헛돌지 않게 현재 기록을 홈으로 */
    try { history.replaceState({ cp: 1, v: 'home', m: '', mgr: 0, d: 0 }, ''); } catch (e) {}
    cpPushGuard();
    updateHeader();
    tabataPrepare();
    renderTabataView();
    renderTabataSettings();
    renderTabataDisplay();
    applyTabataChrome();
    applyView();
    renderStage();
    layout();
    renderDiceRange();
    renderToolsBar();
    renderWord();
    renderDrawTheme();
    renderDrawSettings();
    renderDrawGrid(true);
    window.addEventListener('resize', function () { requestAnimationFrame(drawLayout); requestAnimationFrame(dodgeLayout); });
    window.addEventListener('orientationchange', function () { setTimeout(drawLayout, 120); setTimeout(dodgeLayout, 150); });

  /* 검증용: 그리드 안 카드들의 화면 상태 — 1팀 보기와 VS 보기가 같은 모양으로 씁니다 */
  function dodgeCardsDebug(grid, sheet, now) {
    if (!grid) return [];
    var hand = (sheet && sheet.hand) || [];
    return Array.prototype.slice.call(grid.children).map(function (b) {

      var r = b.getBoundingClientRect();
      var tm = b.querySelector('.dc-timer');
      var bar = b.querySelector('.dc-bar i');
      var ent = hand[Number(b.dataset.i)] || {};
      var lf = C.dodgeLeft(ent, now);
      return {
        i: Number(b.dataset.i),
        burned: b.classList.contains('burned'),
        open: b.classList.contains('open'),
        active: b.classList.contains('active'),
        revealed: !!ent.revealed,
        star: (C.dodgeCard(ent.id) || {}).star || 0,
        skill: (b.querySelector('.dc-skill') || {}).textContent || '',
        stars: (b.querySelector('.dc-stars') || {}).textContent || '',
        time: (b.querySelector('.dp-time') || {}).textContent || '',
        acts: !!b.querySelector('.dc-acts'),
        actsRect: b.querySelector('.dc-acts') ? (function (q) { return { x: q.x, y: q.y, w: q.width, h: q.height }; })(b.querySelector('.dc-acts').getBoundingClientRect()) : null,
        useRect: b.querySelector('.dc-cancel') ? (function (q) { return { x: q.x, y: q.y, w: q.width, h: q.height }; })(b.querySelector('.dc-use').getBoundingClientRect()) : null,
        cancelRect: b.querySelector('.dc-cancel') ? (function (q) { return { x: q.x, y: q.y, w: q.width, h: q.height }; })(b.querySelector('.dc-cancel').getBoundingClientRect()) : null,
        left: lf ? lf.left : 0,
        pct: lf ? Math.round(lf.pct * 1000) / 1000 : 0,
        w: Math.round(r.width * 10) / 10,
        h: Math.round(r.height * 10) / 10,
        name: (b.querySelector('.dc-name') || {}).textContent || '',
        canReroll: !!b.querySelector('.dc-re'),
        rerollTop: b.querySelector('.dc-re') ? b.querySelector('.dc-re').getBoundingClientRect().top : 0,
        canRerollFront: !!b.querySelector('.dc-re2'),
        reFront: b.querySelector('.dc-re2') ? (function (q) { return { x: q.x, y: q.y, w: q.width, h: q.height }; })(b.querySelector('.dc-re2').getBoundingClientRect()) : null,
        timer: tm ? tm.textContent : '',
        bar: bar ? bar.style.width : '',
        live: (b.querySelector('.dc-live') || {}).textContent || '',
        transform: b.style.transform || ''
      };
    });
  }

  /* 검증용: 손패 한 장의 상태 */
  function dodgeHandDebug(sheet, now) {
    return ((sheet && sheet.hand) || []).map(function (h) {
      var c = C.dodgeCard(h.id) || {};
      var lf = C.dodgeLeft(h, now);
      return {
        id: h.id, name: c.name || '', star: c.star || 0, used: !!h.used,
        revealed: !!h.revealed, acts: !!h.acts,
        durationSec: C.dodgeDuration(h.id),
        startedAt: h.startedAt || 0, endsAt: h.endsAt || 0,
        paused: !!h.paused, pausedLeftMs: h.pausedLeftMs || 0,
        state: dodgeEntryState(h, now),
        left: lf ? lf.left : 0, pct: lf ? Math.round(lf.pct * 1000) / 1000 : 0
      };
    });
  }

    /* 자동 검증용 상태 노출 (테스트 스크립트에서만 사용) */
    window.CircuitPickTest = {
      state: function () {
        var st = Tab.timeline ? C.tabataStateAt(Tab.timeline, Tab.elapsed) : null;
        return {
          view: App.view,
          snd: sndState(),
          audio: Sfx.audioState ? Sfx.audioState() : null,
          backLabel: backLabel(),
          tabataReturnTo: App.tabataReturnTo || '',
          mode: App.mode,
          /* ✏️ v38 — 이름 바꾸기: 저장된 이름 · 지금 덱 · 화면의 카드 */
          names: (function () { var o = {}; Object.keys(App.names).forEach(function (k) { o[k] = App.names[k]; }); return o; })(),
          editId: App.editId || '',
          deck: activeDeck().map(function (e) { return { id: e.id, name: e.name, art: artSrcOf(e.id), frames: EX_FRAMES[e.id] || [] }; }),
          cards: (App.cards || []).map(function (c) { return { id: c.id, name: c.name, flipped: !!c.flipped }; }),
          /* 📋 v73 — 전체 보기 (카드 도감) */
          cardCatalog: (function () {
            var items = $$('#cpCatGrid .cp-cat-item').map(function (b) {
              var img = b.querySelector('img.cp-cat-img');
              var nm = b.querySelector('.cp-cat-name');
              var tg = b.querySelector('.cp-cat-target');
              var tp = b.querySelector('.cp-cat-tip');
              var r = b.getBoundingClientRect();
              return {
                id: b.dataset.catId || '', tier: b.dataset.catTier || '',
                tiers: $$('.cp-cat-tier', b).map(function (t) { return t.textContent.trim(); }),
                name: nm ? nm.textContent.trim() : '',
                target: tg ? tg.textContent.replace(/\s+/g, '') : '',
                tip: tp ? tp.textContent.trim() : '',
                boss: b.classList.contains('boss'),
                ropeText: !!b.querySelector('.cp-cat-stage.rope-text'),
                art: img ? img.getAttribute('src') : '',
                frames: img ? (img.getAttribute('data-frames') || '').split('|').filter(Boolean) : [],
                fms: img ? (img.getAttribute('data-fms') || '') : '',
                vis: img ? !!img._cpCatVis : false,
                loaded: img ? !!(img.complete && img.naturalWidth > 0) : null,
                nw: img ? img.naturalWidth : 0,
                scroll: [b.scrollWidth - b.clientWidth, b.scrollHeight - b.clientHeight],
                rect: { l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) }
              };
            });
            var tabs = $$('#cpCatTabs .cp-cat-tab').map(function (b) {
              return {
                diff: b.dataset.catDiff || '',
                text: b.textContent.replace(/\s+/g, ' ').trim(),
                n: Number((b.querySelector('b') || {}).textContent || 0),
                on: b.classList.contains('on')
              };
            });
            var box = el.cpCatalog ? el.cpCatalog.querySelector('.cp-cat-card') : null;
            var br = box ? box.getBoundingClientRect() : null;
            return {
              open: CardCat.open, shown: !!(el.cpCatalog && !el.cpCatalog.hidden),
              mode: CardCat.mode || '', diff: CardCat.diff, detailId: CardCat.detailId || '',
              hasTimer: !!CardCat.timer, hasIo: !!CardCat.io,
              title: el.cpCatTitle ? el.cpCatTitle.textContent.trim() : '',
              backShown: !!(el.cpCatBack && !el.cpCatBack.hidden),
              btnShown: !!(el.catOpenBtn && el.catOpenBtn.offsetParent !== null),
              itemCount: items.length, tabs: tabs,
              gridCols: el.cpCatGrid ? getComputedStyle(el.cpCatGrid).gridTemplateColumns.split(' ').filter(Boolean).length : 0,
              gridScroll: el.cpCatGrid ? [el.cpCatGrid.scrollWidth - el.cpCatGrid.clientWidth, el.cpCatGrid.scrollHeight - el.cpCatGrid.clientHeight] : null,
              gridOverflowX: el.cpCatGrid ? (el.cpCatGrid.scrollWidth - el.cpCatGrid.clientWidth) : 0,
              docOverflowX: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
              cardRect: br ? { l: Math.round(br.left), t: Math.round(br.top), r: Math.round(br.right), b: Math.round(br.bottom), w: Math.round(br.width), h: Math.round(br.height) } : null,
              items: items
            };
          })(),
          renamedBar: (el.renamedBar && !el.renamedBar.hidden) ? (el.renamedCount ? el.renamedCount.textContent : '') : '',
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
            return img ? { src: img.getAttribute('src'), frames: img.getAttribute('data-frames') || '', idx: img._cpFrame || 0, loaded: !!(img.complete && img.naturalWidth > 0) } : null;
          })(),
          music: {
            kind: musicKind(),
            name: Tab.fileName,
            loaded: !!musicKind(),
            duration: musicDuration(),
            startAt: Tab.startAt,
            seekVisible: !!(el.tabSeekWrap && !el.tabSeekWrap.hidden),
            playing: musicKind() === 'yt'
              ? !!(Tab.yt.ready && Tab.yt.player && Tab.yt.playerState === 1)
              : !!(Tab.audio && Tab.url && !Tab.audio.paused),
            volume: musicKind() === 'yt' ? Tab.yt.vol : (Tab.audio ? Tab.audio.volume : 0),
            duckLevel: DUCK_LEVEL,
            ducking: musicKind() === 'yt'
              ? (Tab.yt.vol <= DUCK_LEVEL * App.tabata.volume + 0.03)
              : !!(Tab.audio && Tab.url && Tab.audio.volume <= DUCK_LEVEL * App.tabata.volume + 0.03),
            time: musicPos(),
            ytVideoId: Tab.yt.videoId || '',
            ytReady: !!Tab.yt.ready,
            ytError: Tab.yt.error || '',
            ytErrorCode: Tab.yt.errorCode || 0,
            ytMuted: !!Tab.yt.muted,
            ytPlayerState: Tab.yt.playerState,
            ytHasPlayer: !!Tab.yt.player,
            ytSeek: Tab.ytSeek ? { pos: Tab.ytSeek.pos || 0, at: Tab.ytSeek.at || 0 } : null,
            ytCalls: Tab.yt.calls ? { play: Tab.yt.calls.play, pause: Tab.yt.calls.pause, seek: Tab.yt.calls.seek, lastSeek: Tab.yt.calls.lastSeek, vol: Tab.yt.calls.vol, lastVol: Tab.yt.calls.lastVol, mute: Tab.yt.calls.mute, lastMute: Tab.yt.calls.lastMute, cue: Tab.yt.calls.cue, lastCue: Tab.yt.calls.lastCue } : null,
            ytBoxShown: !!(el.tabYtBox && !el.tabYtBox.hidden),
            ytBoxCollapsed: !!(el.tabYtBox && el.tabYtBox.classList.contains('collapsed')),
            ytStatus: el.tabYtMsg ? el.tabYtMsg.textContent : '',
            liveShown: !!(el.tabLive && !el.tabLive.hidden),
            liveVol: el.tabLiveVol ? el.tabLiveVol.value : '',
            liveVolLabel: el.tabLiveVolVal ? el.tabLiveVolVal.textContent : '',
            liveSeek: el.tabLiveSeek ? el.tabLiveSeek.value : '',
            liveSeekMax: el.tabLiveSeek ? el.tabLiveSeek.max : '',
            liveSeekRow: !!(el.tabLiveSeekRow && !el.tabLiveSeekRow.hidden),
            liveTime: el.tabLiveTime ? el.tabLiveTime.textContent : '',
            liveSong: el.tabLiveSong ? el.tabLiveSong.textContent : '',
            liveSongShown: !!(el.tabLiveSong && !el.tabLiveSong.hidden),
            settingsVol: el.tabVol ? el.tabVol.value : '',
            /* 🎧 v42 — 기본 비트 10곡 */
            beat: (function () {
              var b = beatState();
              return {
                idx: b.idx, auto: b.auto, shuffle: b.shuffle, on: !!Tab.beatOn,
                title: C.beatTitle(b.idx), file: C.beatFile(b.idx),
                isBeatUrl: C.isBeatFile(Tab.url), loop: Tab.audio ? !!Tab.audio.loop : null,
                select: el.tabBeatSel ? el.tabBeatSel.value : '',
                selectOptions: el.tabBeatSel ? $$('#tabBeatSel option').map(function (o) { return o.textContent; }) : [],
                autoOn: !!(el.tabBeatAuto && el.tabBeatAuto.classList.contains('on')),
                shuffleOn: !!(el.tabBeatShuffle && el.tabBeatShuffle.classList.contains('on')),
                now: el.tabBeatNow ? el.tabBeatNow.textContent : '',
                rowOn: !!(el.tabBeatRow && el.tabBeatRow.classList.contains('on'))
              };
            })()
          },
          voice: Sfx.voiceInfo ? Sfx.voiceInfo() : { gain: 1, limiter: false },
          spoken: Tab.spoken.slice(),
          last: Tab.last,
          song: {
            id: Tab.songId || '',
            name: Tab.fileName || '',
            duration: Tab.songDuration || musicDuration(),
            label: el.tabSongLabel ? el.tabSongLabel.textContent : ''
          },
          songs: {
            local: (Sync.local || []).length,
            room: (Sync.songs || []).length,
            list: C.mergeSongs(Sync.local, Sync.songs).map(function (s) { return s.name; })
          },
          sync: {
            room: Sync.room,
            connected: !!Sync.connected,
            loading: !!Sync.loading,
            senderId: Sync.senderId,
            lastRemoteAt: Sync.lastRemoteAt,
            lastLocalAt: Sync.lastLocalAt,
            offset: Sync.offset,
            seq: Sync.seq,
            sfxArmedAt: Sync.sfxArmedAt,
            viewAt: App.viewAt,
            navAt: history.state && history.state.d,
            pill: el.syncPill ? el.syncPill.textContent : ''
          },
          /* 📱 v46 — 화면이 숨었다 돌아올 때: 이 기기 상태·연동 상태 */
          vis: {
            hidden: !!document.hidden,
            syncedHidden: !!Vis.syncedHidden
          },
          timer: {
            running: !!Timer.running,
            paused: !!Timer.paused,
            idx: Timer.idx,
            rounds: Timer.rounds,
            total: Timer.total,
            leftMs: Timer.running ? (Timer.paused ? Timer.remain : Math.max(0, Timer.endAt - Date.now())) : 0,
            bar: el.timerBar ? !el.timerBar.hidden : false,
            clock: el.tbTime ? el.tbTime.textContent : ''
          },
          wordTimerStatus: Wg.timer.status,
          dice: {
            value: App.dice.value,
            min: App.dice.min,
            max: App.dice.max,
            pip: dicePipMode(),
            landFace: App.dice.landFace || 0,
            at: App.dice.at,
            rolling: App.dice.rolling,
            lastMs: App.dice.lastMs,
            shown: el.diceNum ? el.diceNum.textContent : '',
            resultShown: !!(el.diceResult && el.diceResult.classList.contains('show')),
            numMode: !!(el.diceCube && el.diceCube.classList.contains('num-mode')),
            faceLabels: $$('#diceCube .dice-face .dnum').map(function (b) { return b.textContent; }),
            cube: el.diceCube ? (el.diceCube.style.transform || '') : ''
          },
          tool: App.tool,
          word: wordDebug(),
          draw: (function () {
            var d = App.draw;
            var rem = C.drawRemaining(d);
            var opened = [];
            for (var k = 0; k < d.open.length; k++) if (d.open.charAt(k) === '1') opened.push(k + 1);
            var cells = $$('#drawGrid .draw-cell').map(function (c) {
              var no = c.querySelector('.dc-no');
              var cs = no ? window.getComputedStyle(no) : null;
              return {
                no: no ? no.textContent : '',
                opened: c.classList.contains('opened'),
                rank: c.dataset.rank,
                prize: (c.querySelector('.dc-prize') || {}).textContent || '',
                fs: cs ? Math.round(parseFloat(cs.fontSize) * 10) / 10 : 0,
                color: cs ? cs.color : '',
                w: Math.round(c.getBoundingClientRect().width * 10) / 10
              };
            });
            return {
              theme: d.theme,
              themeAttr: el.viewDraw ? el.viewDraw.dataset.theme : '',
              /* v21: 시트(판) 여러 장 */
              sheetId: d.id || '',
              sheetTitle: d.title || '',
              sheetCount: App.drawStore.sheets.length,
              sheetName: el.drawSheetName ? el.drawSheetName.textContent : '',
              sheets: $$('#drawSheets .draw-sheet').map(function (b) {
                return { id: b.dataset.sheet || '', title: b.textContent.trim(), on: b.classList.contains('on'), add: b.classList.contains('add') };
              }),
              sheetStore: App.drawStore.sheets.map(function (s) {
                var rr = C.drawRemaining(s);
                return { id: s.id, title: s.title, theme: s.theme, n: s.board.length, left: rr.left, counts: s.counts.slice(), names: s.names.slice() };
              }),
              delArmed: !!Draw.delArm,
              delShown: el.drawSheetDelBtn ? !el.drawSheetDelBtn.hidden : false,
              names: d.names.slice(),
              counts: d.counts.slice(),
              n: d.board.length,
              board: d.board,
              open: d.open,
              opened: opened,
              remaining: rem.ranks,
              picked: rem.picked,
              totals: rem.totals,
              left: rem.left,
              pickedAll: rem.pickedAll,
              /* v22: 요약 줄 — 등수 칩마다 남은 수·뽑힌 수가 다 보이는지 */
              sum: (function () {
                if (!el.drawSum) return null;
                var box = el.drawSum.getBoundingClientRect();
                var chips = $$('.ds', el.drawSum).map(function (c) {
                  var r2 = c.getBoundingClientRect();
                  var l = c.querySelector('.ds-l b'), p = c.querySelector('.ds-p b');
                  return {
                    rank: (c.querySelector('.ds-rank') || {}).textContent || '',
                    left: l ? Number(l.textContent) : null,
                    pick: p ? Number(p.textContent) : null,
                    on: c.classList.contains('has'),
                    w: Math.round(r2.width * 10) / 10,
                    h: Math.round(r2.height * 10) / 10,
                    cut: c.scrollWidth - c.clientWidth,
                    inside: r2.left >= box.left - 1 && r2.right <= box.right + 1
                  };
                });
                return {
                  text: el.drawSum.innerText || el.drawSum.textContent || '',
                  chips: chips,
                  rows: (function () {
                    var ys = $$('.ds', el.drawSum).map(function (c) { return Math.round(c.getBoundingClientRect().top); });
                    return ys.filter(function (y, i) { return ys.indexOf(y) === i; }).length;
                  })(),
                  w: Math.round(box.width * 10) / 10,
                  h: Math.round(box.height * 10) / 10,
                  cut: el.drawSum.scrollWidth - el.drawSum.clientWidth
                };
              })(),
              cols: Draw.cols,
              cfgOpen: drawCfgOpen(),
              gridCells: cells.length,
              cells: cells,
              overlay: {
                shown: drawPrizeOpen(),
                rank: el.drawOvRank ? el.drawOvRank.textContent : '',
                prize: el.drawOvPrize ? el.drawOvPrize.textContent : '',
                no: el.drawOvNo ? el.drawOvNo.textContent : '',
                title: el.drawOvTitle ? el.drawOvTitle.textContent : '',
                fx: el.drawOv ? (el.drawOv.className || '') : '',
                confetti: el.drawFx ? el.drawFx.children.length : 0
              },
              lastSfx: Draw.lastSfx,
              lastFx: Draw.lastFx,
              lastPrize: Draw.lastPrize,
              input: el.drawPickNo ? el.drawPickNo.value : ''
            };
          })(),
          dodge: (function () {
            var d = App.dodge;
            /* v29: 덱이 말라 버리는 일이 없어졌으니 '남은 카드'는 늘 28장 전체입니다 */
            var deckTotal = C.DODGE.CARDS.length;
            var nowD = syncServerNow();
            var hand = dodgeHandDebug(d, nowD);
            var cards = dodgeCardsDebug(el.dodgeGrid, App.dodge, nowD);
            return {
              sheetId: d.id || '',
              sheetTitle: d.title || '',
              sheetName: el.dodgeSheetName ? el.dodgeSheetName.textContent : '',
              sheetCount: (App.dodgeStore.sheets || []).length,
              sheets: $$('#dodgeSheets .dodge-sheet').map(function (b) {
                return { title: b.textContent.trim(), on: b.classList.contains('on'), id: b.dataset.sheet || '', disabled: !!b.disabled };
              }),
              sheetStore: (App.dodgeStore.sheets || []).map(function (sh) {
                return {
                  id: sh.id, title: sh.title, drawCount: sh.drawCount,
                  hand: (sh.hand || []).map(function (h) { return h.id + (h.used ? '*' : ''); }),
                  used: (sh.hand || []).filter(function (h) { return h.used; }).length
                };
              }),
              drawCount: d.drawCount,
              hand: hand,
              handIds: hand.map(function (h) { return h.id; }),
              remaining: deckTotal,
              total: deckTotal,
              used: hand.filter(function (h) { return h.used; }).length,
              cards: cards,
              gridN: el.dodgeGrid ? Number(el.dodgeGrid.dataset.n || 0) : 0,
              cols: Dodge.cols,
              emptyShown: el.dodgeEmpty ? el.dodgeEmpty.classList.contains('show') : false,
              sumText: el.dodgeSum ? (el.dodgeSum.innerText || el.dodgeSum.textContent || '') : '',
              resetShown: !!(el.dodgeSum && el.dodgeSum.querySelector('#dodgeReset')),
              /* v28: ⚔️ VS 보기 — 토글·팀 고르기·두 팀 패널 */
              vs: (function () {
                var ids = dodgeVsIds() || [];
                var wrap = el.dodgeVs ? el.dodgeVs.getBoundingClientRect() : null;
                var panels = dodgeVsPanels().map(function (p) {
                  var pr = p.panel.getBoundingClientRect();
                  var sr = p.stage ? p.stage.getBoundingClientRect() : null;
                  var gr = p.grid ? p.grid.getBoundingClientRect() : null;
                  var sum = p.panel.querySelector('.dvs-sum');
                  var drw = p.panel.querySelector('.dvs-draw');
                  var sel = p.panel.querySelector('.dvs-cnt');
                  return {
                    slot: p.slot, team: p.sheet.id, title: p.sheet.title, drawCount: p.sheet.drawCount,
                    titleText: (p.panel.querySelector('.dvs-title') || {}).textContent || '',
                    sumText: sum ? (sum.innerText || sum.textContent || '') : '',
                    sumRect: sum ? (function (q) { return { x: q.x, y: q.y, w: q.width, h: q.height }; })(sum.getBoundingClientRect()) : null,
                    drawText: drw ? drw.textContent.trim() : '',
                    drawShown: !!drw,
                    countValue: sel ? sel.value : '',
                    handIds: (p.sheet.hand || []).map(function (h) { return h.id; }),
                    hand: dodgeHandDebug(p.sheet, nowD),
                    cards: dodgeCardsDebug(p.grid, p.sheet, nowD),
                    gridN: p.grid ? Number(p.grid.dataset.n || 0) : 0,
                    cols: p.grid ? Number(p.grid.style.getPropertyValue('--cols') || 0) : 0,
                    cw: p.grid ? parseFloat(p.grid.style.getPropertyValue('--cw') || 0) : 0,
                    ch: p.grid ? parseFloat(p.grid.style.getPropertyValue('--ch') || 0) : 0,
                    emptyShown: p.empty ? p.empty.classList.contains('show') : false,
                    rect: { x: pr.x, y: pr.y, w: pr.width, h: pr.height },
                    stageRect: sr ? { x: sr.x, y: sr.y, w: sr.width, h: sr.height } : null,
                    gridRect: gr ? { x: gr.x, y: gr.y, w: gr.width, h: gr.height } : null,
                    deckTotal: deckTotal,
                    used: (p.sheet.hand || []).filter(function (h) { return h.used; }).length
                  };
                });
                var div = el.dodgeVs ? el.dodgeVs.querySelector('.dvs-div') : null;
                return {
                  on: dodgeVsOn(), a: ids[0] || '', b: ids[1] || '',
                  store: { on: (App.dodgeStore.vs || {}).on || 0, a: (App.dodgeStore.vs || {}).a || '', b: (App.dodgeStore.vs || {}).b || '' },
                  shown: !!(el.viewDodge && el.viewDodge.classList.contains('vs-on')),
                  toggleShown: !!(el.dodgeVsToggle && !el.dodgeVsToggle.hidden),
                  toggleText: el.dodgeVsToggle ? el.dodgeVsToggle.textContent.trim() : '',
                  pressed: el.dodgeVsToggle ? (el.dodgeVsToggle.getAttribute('aria-pressed') || '') : '',
                  drawAllShown: !!(el.dodgeVsDrawAll && !el.dodgeVsDrawAll.hidden),
                  picksShown: !!(el.dodgeVsPicks && !el.dodgeVsPicks.hidden),
                  picks: [el.dodgeVsPickA ? el.dodgeVsPickA.value : '', el.dodgeVsPickB ? el.dodgeVsPickB.value : ''],
                  heroShown: !!(el.viewDodge && !el.viewDodge.classList.contains('vs-on')),
                  dividerText: div ? div.textContent.trim() : '',
                  dividerRect: div ? (function (q) { return { x: q.x, y: q.y, w: q.width, h: q.height }; })(div.getBoundingClientRect()) : null,
                  wrapRect: wrap ? { x: wrap.x, y: wrap.y, w: wrap.width, h: wrap.height } : null,
                  flexDir: el.dodgeVs ? getComputedStyle(el.dodgeVs).flexDirection : '',
                  panels: panels
                };
              })(),
              renameOpen: Dodge.renameOpen && el.dodgeRename ? !el.dodgeRename.hidden : false,
              delArmed: !!Dodge.delArm,
              overlay: {
                shown: !!(el.dodgeOv && !el.dodgeOv.hidden),
                burning: !!(el.dodgeOv && el.dodgeOv.classList.contains('burning')),
                charred: !!(el.dodgeOv && el.dodgeOv.classList.contains('charred')),
                name: el.dodgeOvName ? el.dodgeOvName.textContent : '',
                stars: el.dodgeOvStars ? el.dodgeOvStars.textContent : '',
                time: el.dodgeOvTime ? el.dodgeOvTime.textContent : '',
                pokeStar: el.dodgeOvPoke ? el.dodgeOvPoke.dataset.star : '',
                star: el.dodgeOv ? Number(el.dodgeOv.dataset.star || 0) : 0,
                skill: el.dodgeOvSkill ? el.dodgeOvSkill.textContent : '',
                art: el.dodgeOvArt ? el.dodgeOvArt.getAttribute('src') : '',
                artOk: !!(el.dodgeOvArt && el.dodgeOvArt.complete && el.dodgeOvArt.naturalWidth > 0),
                mode: el.dodgeOv ? (el.dodgeOv.dataset.mode || '') : '',
                i: Dodge.i,
                cardId: Dodge.cardId || '',
                timerShown: !!(el.dodgeOvTimer && !el.dodgeOvTimer.hidden),
                left: el.dodgeOvLeft ? el.dodgeOvLeft.textContent : '',
                bar: el.dodgeOvBarFill ? el.dodgeOvBarFill.style.width : '',
                useText: el.dodgeUseBtn ? el.dodgeUseBtn.textContent : '',
                cancelText: el.dodgeCancelBtn ? el.dodgeCancelBtn.textContent : '',
                hint: el.dodgeOvHint ? el.dodgeOvHint.textContent : '',
                embers: el.dodgeBurn ? el.dodgeBurn.children.length : 0,
                useBtn: el.dodgeUseBtn ? el.dodgeUseBtn.getBoundingClientRect().top : 0,
                cancelBtn: el.dodgeCancelBtn ? el.dodgeCancelBtn.getBoundingClientRect().top : 0,
                useRect: el.dodgeUseBtn ? (function (r) { return { x: r.x, y: r.y, w: r.width, h: r.height }; })(el.dodgeUseBtn.getBoundingClientRect()) : null,
                cancelRect: el.dodgeCancelBtn ? (function (r) { return { x: r.x, y: r.y, w: r.width, h: r.height }; })(el.dodgeCancelBtn.getBoundingClientRect()) : null,
                cardRect: el.dodgeOvCard ? (function (r) { return { x: r.x, y: r.y, w: r.width, h: r.height, bottom: r.bottom }; })(el.dodgeOvCard.getBoundingClientRect()) : null
              },
              ev: { kind: Dodge.ev.kind, i: Dodge.ev.i, at: Dodge.ev.at },
              /* v30: ⏱ 경기 타이머 · 📖 카드 설명 */
              match: (function () {
                var m = matchEnsure();
                var lf = C.matchLeftMs(m, nowD);
                return {
                  durationSec: m.durationSec, status: m.status, endsAt: m.endsAt,
                  pausedLeftMs: m.pausedLeftMs, at: m.at,
                  leftMs: lf, left: C.matchClockText(lf),
                  clockText: el.dodgeMatchLeft ? el.dodgeMatchLeft.textContent : '',
                  statusAttr: el.dodgeMatch ? (el.dodgeMatch.dataset.status || '') : '',
                  startText: el.dodgeMatchStart ? el.dodgeMatchStart.textContent.trim() : '',
                  badge: el.dodgeMatchBadge ? (el.dodgeMatchBadge.hidden ? '' : el.dodgeMatchBadge.textContent.trim()) : '',
                  setShown: !!(el.dodgeMatchSet && !el.dodgeMatchSet.hidden),
                  minValue: el.dodgeMatchMin ? el.dodgeMatchMin.value : '',
                  secValue: el.dodgeMatchSec ? el.dodgeMatchSec.value : '',
                  presets: $$('#dodgeMatchSet .dm-preset').map(function (b) {
                    return { sec: Number(b.dataset.sec), on: b.classList.contains('on'), text: b.textContent.trim() };
                  }),
                  anyPaused: C.dodgeAnyPaused(App.dodgeStore.sheets),
                  countPaused: (App.dodgeStore.sheets || []).reduce(function (n, sh) {
                    return n + (sh.hand || []).filter(function (h) { return h.paused; }).length;
                  }, 0)
                };
              })(),
              catalog: (function () {
                var secs = $$('#dodgeCatBody .dcat-sec').map(function (s) {
                  return {
                    star: Number(s.dataset.star), count: s.querySelectorAll('.dcat-chip').length,
                    title: (s.querySelector('h4') || {}).textContent || ''
                  };
                });
                var chips = $$('#dodgeCatBody .dcat-chip').map(function (b) {
                  var img = b.querySelector('img');
                  return {
                    id: b.dataset.id || '', star: Number(b.dataset.star),
                    name: (b.querySelector('.dcat-name') || {}).textContent || '',
                    time: (b.querySelector('.dcat-time') || {}).textContent || '',
                    art: img ? img.getAttribute('src') : '',
                    loaded: img ? !!(img.complete && img.naturalWidth > 0) : false
                  };
                });
                var det = el.dodgeCatBody ? el.dodgeCatBody.querySelector('.dcat-detail') : null;
                return {
                  open: Cat.open,
                  shown: !!(el.dodgeCat && !el.dodgeCat.hidden),
                  cardId: Cat.id || '',
                  title: el.dodgeCatTitle ? el.dodgeCatTitle.textContent.trim() : '',
                  backShown: !!(el.dodgeCatBack && !el.dodgeCatBack.hidden),
                  chipCount: chips.length, sections: secs, chips: chips,
                  detail: det ? {
                    name: (det.querySelector('.dv-name') || {}).textContent || '',
                    stars: (det.querySelector('.dv-stars') || {}).textContent || '',
                    time: (det.querySelector('.dv-time') || {}).textContent || '',
                    skill: (det.querySelector('.dv-skill') || {}).textContent || '',
                    star: det.querySelector('.dvpoke') ? Number(det.querySelector('.dvpoke').dataset.star) : 0,
                    art: (det.querySelector('.dvp-frame img') || {}).src || '',
                    artOk: !!(det.querySelector('.dvp-frame img') && det.querySelector('.dvp-frame img').complete && det.querySelector('.dvp-frame img').naturalWidth > 0)
                  } : null
                };
              })(),
              artList: C.DODGE.CARDS.map(function (c) { return C.dodgeArt(c.id); })
            };
          })()
        };
      },
      /* 검증용: 지정한 카드 id로 손패를 바꿉니다 (카드 모양·문구 확인) */
      dodgeSetHand: function (ids) {
        var hand = (ids || []).map(function (id) {
          return { id: String(id), used: 0, revealed: 0, acts: 0, startedAt: 0, endsAt: 0 };
        });
        App.dodge.hand = C.normalizeDodgeHand(hand);
        App.dodge.drawCount = Math.max(1, Math.min(C.DODGE.HAND_MAX, App.dodge.hand.length));
        saveDodge();
        Dodge.gridSig = '';
        renderDodgeSheets();
        renderDodgeCounts();
        renderDodgeGrid(true);
        publishNow();
        return this.state();
      },
      /* 검증용(v28): VS 보기에서 특정 팀의 손패를 바꿉니다 */
      dodgeSetHandFor: function (teamId, ids) {
        var sh = C.dodgeStoreSheet(App.dodgeStore, teamId);
        if (!sh) return null;
        sh.hand = C.normalizeDodgeHand((ids || []).map(function (id) {
          return { id: String(id), used: 0, revealed: 0, acts: 0, startedAt: 0, endsAt: 0 };
        }));
        saveDodge();
        Dodge.gridSig = '';
        renderDodgeGrid(true);
        publishNow();
        return this.state().dodge;
      },
      /* 검증용(v28): VS 보기로 볼 팀 두 개를 바로 지정 */
      dodgeSetVs: function (on, a, b) {
        App.dodgeStore.vs = C.dodgeVsPair({ on: on ? 1 : 0, a: a, b: b }, App.dodgeStore.sheets);
        saveDodge();
        Dodge.gridSig = '';
        applyDodgeVsUI();
        renderDodgeGrid(true);
        requestAnimationFrame(dodgeLayout);
        publishNow();
        return this.state().dodge;
      },
      /* 검증용: 발동 중 카드를 '지금부터 ms 뒤'에 끝나게 당깁니다 (실제 타이머 경로 그대로 확인) */
      dodgeWarp: function (ms) {
        var now = Math.round(syncServerNow());
        (App.dodgeStore.sheets || []).forEach(function (sh) {
          (sh.hand || []).forEach(function (h) {
            if (h.used || !h.endsAt) return;
            h.startedAt = Math.max(1, now - 1000);
            h.endsAt = now + Math.max(0, Math.round(Number(ms) || 0));
          });
        });
        saveDodge();
        Dodge.gridSig = '';
        renderDodgeGrid(true);
        publishNow();
        return this.state();
      },
      /* 검증용: 발동 중 카드를 전부 즉시 만료시킵니다 */
      dodgeExpireNow: function () {
        var now = Math.round(syncServerNow());
        (App.dodgeStore.sheets || []).forEach(function (sh) {
          (sh.hand || []).forEach(function (h) { if (!h.used && h.endsAt) h.endsAt = now - 1; });
        });
        dodgeTick();
        return this.state();
      },
      /* 검증용(v30): ⏱ 경기 타이머 — 시간 정하기 / ▶ 시작 / ⏸ 일시정지 / ↺ 초기화 */
      dodgeMatchSet: function (sec) {
        App.match = C.matchReset(App.match, matchNowMs());
        setMatchDuration(Number(sec), { silent: true });
        return this.state().dodge.match;
      },
      dodgeMatchStart: function () { startMatch(); return this.state().dodge.match; },
      dodgeMatchPause: function () { pauseMatch(); return this.state().dodge.match; },
      dodgeMatchReset: function () { resetMatch(); return this.state().dodge.match; },
      /* 검증용(v30): 경기 남은 시간을 '지금부터 ms 뒤'로 당깁니다 (00:00 종료 경로 확인) */
      dodgeMatchWarp: function (ms) {
        var m = matchEnsure();
        if (m.status !== 'running') return this.state().dodge.match;
        var now = matchNowMs();
        App.match = C.normalizeMatchTimer({
          durationSec: m.durationSec, status: 'running',
          endsAt: now + Math.max(0, Math.round(Number(ms) || 0)), at: m.at
        });
        renderDodgeMatch(true);
        return this.state().dodge.match;
      },
      /* 검증용(v30): 📖 카드 설명(도감) 열기·카드 하나·목록·닫기 */
      dodgeCatOpen: function () { openDodgeCatalog(); return this.state().dodge.catalog; },
      dodgeCatPick: function (id) { showDodgeCatalogCard(id); return this.state().dodge.catalog; },
      dodgeCatList: function () { Cat.id = ''; renderDodgeCatalog(); return this.state().dodge.catalog; },
      dodgeCatClose: function () { closeDodgeCatalog(); return this.state().dodge.catalog; },
      /* 검증용(v73): 📋 전체 보기 (카드 도감) 열기·닫기·탭·카드 하나 */
      cardCatOpen: function () { openCardCat(); return this.state().cardCatalog; },
      cardCatClose: function () { closeCardCat(); return this.state().cardCatalog; },
      cardCatDiff: function (diff) { CardCat.diff = C.normalizeDifficulty(diff || 'all'); CardCat.detailId = ''; renderCardCat(); return this.state().cardCatalog; },
      cardCatPick: function (id) { showCardCatDetail(id); return this.state().cardCatalog; },
      cardCatList: function () { CardCat.detailId = ''; renderCardCat(); return this.state().cardCatalog; },
      /* 검증용(v31): 몸으로 말해요 타이머를 '지금부터 ms 뒤'로 당깁니다 (임박·종료 경로 확인) */
      wordWarpTimer: function (ms) {
        if (Wg.timer.status !== 'running') return null;
        Wg.timer.endsAt = Date.now() + Math.max(0, Math.round(Number(ms) || 0));
        wordTimerPaint();
        return wordDebug();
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
      },
      /* 검증용(v41): 유튜브 임베드 불가(101/150 등) 오류를 실제 onError 경로로 발생시킵니다 */
      ytSimulateError: function (code) {
        ytOnError({ data: Number(code) || 150 });
        return this.state().music;
      },
      /* 검증용(v42): 기본 비트 10곡 목록 (번호·제목·파일) */
      beatList: function () {
        return C.BEATS.map(function (b) {
          return { n: b.n, title: C.beatTitle(b.n), file: C.beatFile(b.n), bpm: b.bpm };
        });
      },
      /* 검증용(v42): 곡이 끝난 상황(ended)을 실제 이벤트 경로로 발생시킵니다 */
      beatEnd: function () {
        if (!Tab.audio) return this.state().music;
        try { Tab.audio.dispatchEvent(new Event('ended')); } catch (e) {}
        return this.state().music;
      },
      /* 검증용(v61): 프레임 미리받기 현황 (부팅 폭격 제거 확인) */
      framePreload: function () { return framePreloadStats(); },
      /* 검증용(v42): 현재 <audio> 상태(소스·재생 중·위치·길이) */
      beatAudio: function () {
        var a = Tab.audio;
        return a ? {
          src: a.getAttribute('src') || '', currentSrc: a.currentSrc || '',
          paused: !!a.paused, loop: !!a.loop, volume: Math.round(a.volume * 100) / 100,
          time: Math.round((Number(a.currentTime) || 0) * 10) / 10,
          duration: Math.round((Number(a.duration) || 0) * 10) / 10
        } : null;
      }
    };

    if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
      navigator.serviceWorker.register('sw.js').catch(function () {});
    }
    initSync();
  }

  init();
})();
