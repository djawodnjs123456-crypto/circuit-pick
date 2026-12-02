/*!
 * CIRCUIT PICK - 동작 애니메이션 (SVG 막대 인간)
 * 외부 이미지 없이 SVG 도형 + CSS keyframes로만 움직입니다.
 * 카드의 종목에 맞는 동작을 골라 그려 줍니다.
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

  /* ---------- 도형 ---------- */
  var GND = '<line class="gnd-line" x1="9" y1="89" x2="91" y2="89"/>';

  var FIG_FRONT =
    '<g class="fig">' +
      '<g class="torso">' +
        '<circle class="head" cx="50" cy="16.5" r="7"/>' +
        '<line class="spine" x1="50" y1="25" x2="50" y2="56"/>' +
        '<g class="arm a-l"><line x1="50" y1="33" x2="50" y2="48"/></g>' +
        '<g class="arm a-r"><line x1="50" y1="33" x2="50" y2="48"/></g>' +
      '</g>' +
      '<g class="leg l-l"><line x1="50" y1="56" x2="50" y2="71"/>' +
        '<g class="shin s-l"><line x1="50" y1="71" x2="50" y2="88"/></g></g>' +
      '<g class="leg l-r"><line x1="50" y1="56" x2="50" y2="71"/>' +
        '<g class="shin s-r"><line x1="50" y1="71" x2="50" y2="88"/></g></g>' +
    '</g>';

  var FIG_SIDE =
    '<g class="fig">' +
      '<g class="torso">' +
        '<circle class="head" cx="41" cy="16.5" r="7"/>' +
        '<line class="spine" x1="43" y1="25" x2="46" y2="56"/>' +
        '<g class="arm a-l"><line x1="44" y1="33" x2="53" y2="43"/></g>' +
        '<g class="arm a-r"><line x1="44" y1="33" x2="36" y2="44"/></g>' +
      '</g>' +
      '<g class="leg l-l"><line x1="46" y1="56" x2="52" y2="71"/>' +
        '<g class="shin s-l"><line x1="52" y1="71" x2="52" y2="88"/></g></g>' +
      '<g class="leg l-r"><line x1="46" y1="56" x2="40" y2="71"/>' +
        '<g class="shin s-r"><line x1="40" y1="71" x2="40" y2="88"/></g></g>' +
    '</g>';

  var FIG_GROUND =
    '<g class="fig">' +
      '<g class="torso">' +
        '<circle class="head" cx="21" cy="59" r="7"/>' +
        '<line class="spine" x1="28" y1="61" x2="64" y2="64"/>' +
        '<g class="arm a-l"><line x1="32" y1="62" x2="29" y2="86"/></g>' +
        '<g class="arm a-r"><line x1="37" y1="62" x2="35" y2="86"/></g>' +
      '</g>' +
      '<g class="leg l-l"><line x1="64" y1="64" x2="80" y2="70"/>' +
        '<g class="shin s-l"><line x1="80" y1="70" x2="86" y2="86"/></g></g>' +
      '<g class="leg l-r"><line x1="64" y1="64" x2="77" y2="74"/>' +
        '<g class="shin s-r"><line x1="77" y1="74" x2="84" y2="87"/></g></g>' +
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
    return '<svg class="pose p-' + t + ' ' + base + '" viewBox="0 0 100 100" data-type="' + t + '" ' +
      'aria-hidden="true" focusable="false">' + GND + fig + '</svg>';
  }

  return { TYPES: TYPES, BY_ID: BY_ID, BY_EMOJI: BY_EMOJI, BY_CAT: BY_CAT, typeFor: typeFor, svg: svg };
});
