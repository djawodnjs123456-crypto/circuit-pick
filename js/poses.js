/*!
 * CIRCUIT PICK - 동작 애니메이션 (SVG 도복 입은 선수 캐릭터)
 * 외부 이미지 없이 SVG 도형 + CSS keyframes로만 움직입니다.
 * 굵은 캡슐형 팔·다리 + 앞/뒤 깊이 음영 + 바닥 그림자로 입체감을 냅니다.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Poses = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  /* 사용할 수 있는 동작 */
  var TYPES = [
    'jack', 'run', 'step', 'squat', 'lunge', 'jump', 'balance', 'wallsit', 'calf',
    'pushup', 'plank', 'core', 'bicycle', 'plankjack', 'bridge',
    'armcircle', 'stance', 'kick_front', 'kick_round', 'kick_side', 'kick_back', 'burpee'
  ];

  /* 기본 종목 id → 동작 */
  var BY_ID = {
    /* 유산소 */
    jog: 'run', jumpingjack: 'jack', kneeup: 'run', steptouch: 'step', sideskip: 'step',
    shadowrun: 'run', shuttle: 'step', burpee: 'burpee',
    /* 하체 */
    squat: 'squat', lunge: 'lunge', wallsit: 'wallsit', calf: 'calf', sumo: 'squat',
    flamingo: 'balance', bridge: 'bridge', stairs: 'step', tigerjump: 'jump', jumpsquat: 'jump',
    /* 상체 */
    pushup: 'pushup', wallpush: 'pushup', shouldertap: 'plank', armcircle: 'armcircle',
    towelrow: 'armcircle', superman: 'bridge', clappush: 'pushup',
    /* 코어 */
    plank: 'plank', crunch: 'core', bicycle: 'bicycle', russian: 'core', legraise: 'core',
    sideplank: 'plank', deadbug: 'core', plankjack: 'plankjack', vup: 'core',
    /* 태권도 */
    frontkick: 'kick_front', roundkick: 'kick_round', sidekick: 'kick_side', backkick: 'kick_back',
    fastkick: 'kick_front', poomsae: 'stance', stance: 'stance', footstep: 'step', spin360: 'jump'
  };

  /* 아이콘으로 고르기 (내 종목) */
  var BY_EMOJI = {
    '🥋': 'stance', '🦵': 'kick_front', '🔥': 'burpee', '⚡': 'run',
    '🏃': 'run', '💪': 'pushup', '🤸': 'jump', '🥊': 'kick_round'
  };

  /* 분류로 고르기 (내 종목에 아이콘이 없을 때) */
  var BY_CAT = {
    cardio: 'run', lower: 'squat', upper: 'pushup', core: 'core', taekwondo: 'kick_front'
  };

  var GROUND = ['pushup', 'plank', 'core', 'bicycle', 'plankjack', 'bridge'];
  var SIDE = ['wallsit', 'kick_front', 'kick_round', 'kick_side', 'kick_back'];

  /* ---------- 부품 ---------- */
  /* 다리: 허벅지 + 정강이(신발) — side는 '앞/뒤' 깊이 구분 */
  function leg(cls, side, thigh, shin, shoe) {
    return '<g class="leg ' + cls + '">' +
      '<g transform="' + thigh.off + '">' +
        '<line class="limb ' + side + '" x1="' + thigh.x1 + '" y1="' + thigh.y1 + '" x2="' + thigh.x2 + '" y2="' + thigh.y2 + '"/>' +
        '<g class="shin ' + cls.replace('l-', 's-') + '">' +
          '<line class="limb ' + side + '" x1="' + shin.x1 + '" y1="' + shin.y1 + '" x2="' + shin.x2 + '" y2="' + shin.y2 + '"/>' +
          '<path class="shoe ' + side + '" d="' + shoe + '"/>' +
        '</g>' +
      '</g>' +
    '</g>';
  }

  /* 팔: 캡슐 + 손 (팔꿈치 굽힘은 keyframes가 담당) */
  function arm(cls, side, off, x1, y1, x2, y2, hand) {
    return '<g class="arm ' + cls + '">' +
      '<g transform="' + off + '">' +
        '<line class="limb ' + side + '" x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '"/>' +
        '<circle class="hand ' + side + '" cx="' + hand[0] + '" cy="' + hand[1] + '" r="' + hand[2] + '"/>' +
      '</g>' +
    '</g>';
  }

  /* 신발: 발끝이 바깥으로 살짝 나온 둥근 사각형 */
  function shoeShape(cx, top, w, h) {
    var x = cx - w / 2;
    return 'M' + x + ',' + top + ' h' + w + ' a' + (h / 2) + ',' + (h / 2) + ' 0 0 1 0,' + h +
      ' h-' + w + ' a' + (h / 2) + ',' + (h / 2) + ' 0 0 1 0,-' + h + ' z';
  }

  /* 바닥 그림자 */
  function shadow(cx, cy, rx, ry) {
    return '<ellipse class="shadow" cx="' + cx + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '"/>';
  }

  /* ---------- 서 있는 자세 (정면) ---------- */
  var FIG_FRONT =
    '<g class="fig">' +
      leg('l-l', 'far', { off: 'translate(-4.6,0)', x1: 50, y1: 56, x2: 50, y2: 71 },
                        { x1: 50, y1: 71, x2: 50, y2: 86.4 }, shoeShape(50, 86.4, 7.4, 5)) +
      leg('l-r', 'near', { off: 'translate(4.6,0)', x1: 50, y1: 56, x2: 50, y2: 71 },
                        { x1: 50, y1: 71, x2: 50, y2: 86.4 }, shoeShape(50, 86.4, 7.4, 5)) +
      '<g class="torso">' +
        arm('a-l', 'far', 'translate(-9.4,0)', 50, 34, 50, 47, [50, 47.8, 3.1]) +
        '<line class="torso-out" x1="50" y1="33" x2="50" y2="52"/>' +
        '<line class="torso-in" x1="50" y1="33" x2="50" y2="52"/>' +
        '<path class="trim" d="M45.2,26.6 L50,37.4 L54.8,26.6"/>' +
        '<line class="belt" x1="43.2" y1="49" x2="56.8" y2="49"/>' +
        '<rect class="beknot" x="48.2" y="46.6" width="3.6" height="5" rx="1.5"/>' +
        arm('a-r', 'near', 'translate(9.4,0)', 50, 34, 50, 47, [50, 47.8, 3.1]) +
        '<circle class="head" cx="50" cy="18.4" r="6.6"/>' +
        '<path class="hair" d="M43.7,18 a6.3,6.6 0 0 1 12.6,0 z"/>' +
        '<rect class="band" x="43.9" y="15.6" width="12.2" height="2.6" rx="1.3"/>' +
      '</g>' +
    '</g>';

  /* ---------- 옆모습 (벽 앉기·차기) ---------- */
  var FIG_SIDE =
    '<g class="fig">' +
      leg('l-l', 'far', { off: 'translate(-4.8,0)', x1: 46, y1: 56, x2: 46, y2: 71 },
                        { x1: 46, y1: 71, x2: 46, y2: 86.4 }, shoeShape(47, 86.4, 8, 5)) +
      leg('l-r', 'near', { off: 'translate(4.8,0)', x1: 46, y1: 56, x2: 46, y2: 71 },
                        { x1: 46, y1: 71, x2: 46, y2: 86.4 }, shoeShape(45, 86.4, 8, 5)) +
      '<g class="torso">' +
        arm('a-l', 'far', 'translate(-7.6,1)', 45, 34, 44, 47, [44, 48, 3]) +
        '<line class="torso-out" x1="45.4" y1="33" x2="46.4" y2="52"/>' +
        '<line class="torso-in" x1="45.4" y1="33" x2="46.4" y2="52"/>' +
        '<path class="trim" d="M41.4,26.8 L45.2,35.6 L49.2,26.4"/>' +
        '<line class="belt" x1="39.6" y1="48.6" x2="53.2" y2="49.4"/>' +
        '<rect class="beknot" x="45.2" y="46.4" width="3.4" height="4.8" rx="1.4"/>' +
        arm('a-r', 'near', 'translate(7.2,-1)', 48, 34, 49, 47, [49, 48, 3]) +
        '<circle class="head" cx="43.4" cy="18.4" r="6.6"/>' +
        '<path class="hair" d="M37.1,18 a6.3,6.6 0 0 1 12.6,0 z"/>' +
        '<rect class="band" x="37.3" y="15.6" width="12.2" height="2.6" rx="1.3"/>' +
      '</g>' +
    '</g>';

  /* ---------- 누운 자세 (플랭크·코어) ---------- */
  var FIG_GROUND =
    '<g class="fig">' +
      leg('l-l', 'far', { off: 'translate(0,-2.6)', x1: 64, y1: 64, x2: 79, y2: 70 },
                        { x1: 79, y1: 70, x2: 85, y2: 84.6 }, shoeShape(85.6, 84.4, 7, 4.6)) +
      leg('l-r', 'near', { off: 'translate(0,2.6)', x1: 64, y1: 64, x2: 77, y2: 73 },
                        { x1: 77, y1: 73, x2: 83.6, y2: 86 }, shoeShape(84.2, 85.8, 7, 4.6)) +
      '<g class="torso">' +
        arm('a-l', 'far', 'translate(-2.6,0)', 34, 62, 31, 84, [31, 84.4, 3]) +
        '<line class="torso-out" x1="33" y1="61.6" x2="64" y2="64"/>' +
        '<line class="torso-in" x1="33" y1="61.6" x2="64" y2="64"/>' +
        '<line class="belt" x1="55.6" y1="62.6" x2="64" y2="63.2"/>' +
        '<rect class="beknot" x="58.4" y="59.8" width="3.4" height="4.4" rx="1.4" transform="rotate(7 60 62)"/>' +
        arm('a-r', 'near', 'translate(2.6,0)', 36, 62, 36, 84, [36, 84.4, 3]) +
        '<circle class="head" cx="23" cy="59" r="6.6"/>' +
        '<path class="hair" d="M16.7,58.4 a6.3,6.6 0 0 1 12.6,0 z"/>' +
        '<rect class="band" x="16.9" y="55.8" width="12.2" height="2.6" rx="1.3"/>' +
      '</g>' +
    '</g>';

  function typeFor(ex) {
    if (!ex) return 'jack';
    if (ex.anim && TYPES.indexOf(ex.anim) >= 0) return ex.anim;
    if (ex.id && BY_ID[ex.id]) return BY_ID[ex.id];
    if (ex.emoji && BY_EMOJI[ex.emoji]) return BY_EMOJI[ex.emoji];
    if (ex.cat && BY_CAT[ex.cat]) return BY_CAT[ex.cat];
    return 'jack';
  }

  function svg(type) {
    var t = TYPES.indexOf(type) >= 0 ? type : 'jack';
    var base = GROUND.indexOf(t) >= 0 ? 'ground' : (SIDE.indexOf(t) >= 0 ? 'side' : 'stand');
    var fig = base === 'ground' ? FIG_GROUND : (base === 'side' ? FIG_SIDE : FIG_FRONT);
    var sh = base === 'ground'
      ? shadow(53, 90.4, 33, 3.2)
      : (base === 'side' ? shadow(46, 92.4, 20, 3.2) : shadow(50, 92.4, 19, 3.2));
    return '<svg class="pose p-' + t + ' ' + base + '" viewBox="0 0 100 100" data-type="' + t + '" ' +
      'aria-hidden="true" focusable="false">' + sh + fig + '</svg>';
  }

  return { TYPES: TYPES, BY_ID: BY_ID, BY_EMOJI: BY_EMOJI, BY_CAT: BY_CAT, typeFor: typeFor, svg: svg };
});
