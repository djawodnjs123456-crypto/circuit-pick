/* ==========================================================================
   서킷픽 v33 — 📝 단어 게임 그림 도감 (js/word-art.js)
   이모지가 없거나, 이모지가 겹쳐서 그림만 보고 단어를 알 수 없는 것들은
   여기서 직접 그린 SVG 로 그립니다. (카드 앞면 크기 1em)
   · 모든 그림은 100×100 좌표계 · 둥근 외곽선(#2e2118) · 단순한 색면
   ========================================================================== */
(function (global) {
  'use strict';

  var K = ' stroke="#2e2118" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"';
  var NO = ' stroke="none"';
  var HL = ' fill="#ffffff" opacity="0.45" stroke="none"';
  var LEAF_FILL = '#5aa845';
  var STEM = '#4a7a2e';

  function G(inner) { return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">' + inner + '</svg>'; }
  function C(cx, cy, r, fill, extra) {
    return '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + fill + '"' + (extra === undefined ? K : extra) + '/>';
  }
  function E(cx, cy, rx, ry, fill, extra) {
    return '<ellipse cx="' + cx + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '" fill="' + fill + '"' + (extra === undefined ? K : extra) + '/>';
  }
  function RO(x, y, deg, inner) { return '<g transform="translate(' + x + ' ' + y + ') rotate(' + (deg || 0) + ')">' + inner + '</g>'; }
  function P(d, fill, extra) { return '<path d="' + d + '" fill="' + fill + '"' + (extra === undefined ? K : extra) + '/>'; }
  function LN(d, w, col) {
    return '<path d="' + d + '" fill="none" stroke="' + (col || STEM) + '" stroke-width="' + (w || 3.2) + '" stroke-linecap="round" stroke-linejoin="round"/>';
  }
  function LEAF(x, y, deg, fill, sc) {
    var s = sc || 1;
    return '<g transform="translate(' + x + ' ' + y + ') rotate(' + (deg || 0) + ') scale(' + s + ')">' +
      P('M0 0 C 9 -11 24 -13 32 -3 C 23 8 8 9 0 0 Z', fill || LEAF_FILL) +
      LN('M2 0 L 27 -3', 1.6, '#3f7d35') + '</g>';
  }
  /* 송이 (포도처럼 위에서 아래로 좁아지는 알 묶음) */
  function BUNCH(cx, cy, r, fill, rows, gapX, gapY) {
    var out = '', g = rows || 4, i, j, n, y, x;
    var gx = (gapX || 1.85) * r, gy = (gapY || 1.55) * r;
    for (i = 0; i < g; i++) {
      n = g - i;
      y = cy + i * gy;
      for (j = 0; j < n; j++) {
        x = cx + (j - (n - 1) / 2) * gx;
        out += C(x, y, r, fill);
      }
    }
    return out;
  }
  /* 열매 다발 (산딸기·블랙베리처럼 알갱이가 모인 열매) */
  function DOME(cx, cy, r, fill, rows, gapX, gapY) {
    var out = '', g = rows || 3, i, j, n, y, x;
    var gx = (gapX || 1.8) * r, gy = (gapY || 1.5) * r;
    for (i = 0; i < g; i++) {
      n = 4 + i;
      y = cy - (g - 1 - i) * gy;
      for (j = 0; j < n; j++) {
        x = cx + (j - (n - 1) / 2) * gx;
        out += C(x, y, r, fill);
      }
    }
    return out;
  }
  /* 갈라진 단면 (반으로 자른 과일) */
  function HALF(cx, cy, rx, ry, skin, flesh) {
    return E(cx, cy, rx, ry, skin) + E(cx, cy + ry * 0.08, rx * 0.76, ry * 0.74, flesh, K);
  }
  function SEEDS(cx, cy, n, r, fill, rad) {
    var out = '', i, a;
    for (i = 0; i < n; i++) {
      a = (Math.PI * 2 * i) / n;
      out += C(cx + Math.cos(a) * (rad || r * 2.1), cy + Math.sin(a) * (rad || r * 2.1) * 0.9, r, fill, NO);
    }
    return out;
  }

  var ART = {};

  /* ============================ 🍎 과일 ============================ */

  ART['오렌지'] = G(
    C(50, 55, 31, '#ff9d2e') +
    E(39, 43, 10, 6, '#fff', HL) +
    LN('M50 24 L50 14') + LEAF(51, 20, -28) +
    C(61, 62, 2.4, '#e07d16', NO) + C(67, 57, 2, '#e07d16', NO) + C(64, 69, 1.8, '#e07d16', NO)
  );

  ART['감'] = G(
    E(50, 56, 31, 27, '#f4742a') +
    E(39, 45, 9, 5.5, '#ffd0a6', HL) +
    P('M50 30 l -13 -3 l 4 -8 l 9 5 l 9 -5 l 4 8 Z', '#4e8a3a') +
    LN('M50 20 L50 12', 4, '#5a3a22')
  );

  ART['자두'] = G(
    RO(50, 55, 12, E(0, 0, 24, 29, '#7d3c8e') + E(-8, -9, 6, 9, '#b57ac4', HL)) +
    LN('M50 26 L48 14') + LEAF(49, 18, -34) +
    P('M50 30 C 44 44 44 62 50 82', '#000', ' fill="none" stroke="#4d1f5c" stroke-width="2.2" stroke-linecap="round"')
  );

  ART['살구'] = G(
    C(50, 55, 26, '#f9a63f') +
    E(41, 45, 8, 5, '#ffd8a8', HL) +
    P('M50 30 C 45 44 45 64 50 80', '#000', ' fill="none" stroke="#d97f18" stroke-width="2.2" stroke-linecap="round"') +
    LN('M50 29 L52 17') + LEAF(53, 21, -26)
  );

  ART['무화과'] = G(
    /* 무화과 — 자주색 껍질에 초록 꼭지, 반쯤 갈라진 단면 */
    P('M46 78 C 26 76 18 58 26 42 C 32 30 40 25 46 24 C 52 25 58 30 62 40 L60 78 Z', '#6b4a8f') +
    P('M62 40 C 70 48 74 62 70 72 C 68 78 64 80 60 80 L60 40 Z', '#e8b8c8') +
    C(58, 54, 3.4, '#c22a4a', NO) + C(64, 64, 3.4, '#c22a4a', NO) + C(58, 72, 3, '#c22a4a', NO) +
    C(66, 48, 2.8, '#c22a4a', NO) +
    E(34, 46, 6, 8, '#b58fd0', HL) +
    LN('M46 26 L46 14', 4.2, STEM) + LEAF(48, 20, -30)
  );

  ART['석류'] = G(
    C(50, 56, 28, '#cf3b2b') +
    P('M40 32 l 3 -9 l 5 6 l 4 -8 l 4 8 l 5 -6 l 3 9 Z', '#c0301f') +
    E(40, 47, 8, 5, '#ff8b7a', HL) +
    /* 반 갈라진 단면 — 루비빛 알갱이 */
    E(50, 58, 15, 15, '#f2e3c8') +
    C(43, 52, 4, '#c31f36', NO) + C(51, 49, 4, '#d9243f', NO) + C(59, 53, 4, '#c31f36', NO) +
    C(45, 61, 4, '#d9243f', NO) + C(54, 60, 4, '#c31f36', NO) + C(48, 68, 3.6, '#b8172d', NO) +
    C(57, 68, 3.6, '#d9243f', NO)
  );

  ART['대추'] = G(
    LEAF(30, 34, 18, LEAF_FILL, 0.9) +
    LN('M58 26 C 46 34 44 44 48 54', 3) +
    E(48, 60, 16, 21, '#9c3a1c', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(-14 48 60)"') +
    E(43, 52, 5, 8, '#c86a44', HL)
  );

  ART['앵두'] = G(
    LN('M50 18 C 44 28 34 30 28 34', 3) + LN('M50 18 C 52 30 60 36 66 40', 3) + LN('M50 18 L 52 30', 3) +
    C(28, 44, 13, '#e0283c') + C(52, 40, 13, '#f03549') + C(68, 48, 12, '#e0283c') +
    C(24, 39, 4, '#ffb3ba', HL) + C(48, 35, 4, '#ffb3ba', HL) + C(64, 43, 3.5, '#ffb3ba', HL) +
    LEAF(50, 14, -20)
  );

  ART['매실'] = G(
    C(50, 55, 27, '#8fbf45') +
    E(40, 45, 8, 5, '#e8ffc0', HL) +
    LN('M50 28 L50 16') + LEAF(52, 21, -28) +
    P('M50 30 C 45 44 45 66 50 81', '#000', ' fill="none" stroke="#6b9430" stroke-width="2.2" stroke-linecap="round"')
  );

  ART['유자'] = G(
    P('M50 24 C 68 24 80 36 80 54 C 80 72 68 84 50 84 C 32 84 20 72 20 54 C 20 36 32 24 50 24 Z', '#e2c437') +
    C(36, 42, 3, '#c9a921', NO) + C(58, 38, 2.6, '#c9a921', NO) + C(66, 60, 3, '#c9a921', NO) +
    C(34, 64, 2.6, '#c9a921', NO) + C(50, 74, 2.6, '#c9a921', NO) +
    E(40, 40, 7, 4.5, '#fff8c0', HL) +
    LN('M50 24 L50 14') + LEAF(52, 19, -28)
  );

  ART['오디'] = G(
    /* 뽕나무 열매 — 길쭉하게 알이 붙은 모양 */
    LN('M58 16 C 50 26 46 36 46 44', 3) + LEAF(54, 18, -20, LEAF_FILL, 0.95) +
    C(46, 48, 7.6, '#4a1f52') + C(46, 61, 7.6, '#562565') + C(46, 74, 7.2, '#4a1f52') +
    C(38, 54, 7.2, '#3f1a46') + C(54, 54, 7.2, '#5c2a6d') +
    C(38, 67, 7.2, '#4a1f52') + C(54, 67, 7.2, '#562565') + C(46, 85, 6.2, '#3f1a46') +
    C(42, 51, 2.6, '#8a6f9a', HL)
  );

  ART['방울토마토'] = G(
    LN('M50 16 C 40 26 30 30 24 34', 2.8) + LN('M50 16 C 60 28 70 34 76 40', 2.8) + LN('M50 16 L 50 28', 2.8) +
    C(28, 46, 14, '#e33a2b') + C(50, 42, 14, '#ef4a34') + C(72, 50, 13, '#e33a2b') +
    C(24, 40, 4, '#ffb2a6', HL) + C(46, 36, 4, '#ffb2a6', HL) + C(68, 44, 3.6, '#ffb2a6', HL) +
    P('M28 33 l -6 -4 l 6 -2 l -1 -6 l 5 4 l 5 -4 l -2 6 l 6 3 l -7 1 Z', '#4e8a3a') +
    P('M72 37 l -6 -4 l 6 -2 l -1 -6 l 5 4 l 5 -4 l -2 6 l 6 3 l -7 1 Z', '#4e8a3a')
  );

  ART['한라봉'] = G(
    P('M50 26 C 55 26 57 32 57 36 C 70 40 79 48 79 58 C 79 74 66 84 50 84 C 34 84 21 74 21 58 C 21 48 30 40 43 36 C 43 32 45 26 50 26 Z', '#ff8f38') +
    E(39, 54, 9, 6, '#ffd2a8', HL) +
    LN('M50 26 L50 14', 3.6) + LEAF(54, 18, -24)
  );

  ART['청포도'] = G(
    LN('M50 16 L50 30', 3.4) + LEAF(52, 22, -40, '#6cbb4a') +
    BUNCH(50, 38, 7.2, '#b8e05c', 4) +
    E(44, 34, 3.4, 2.2, '#fff', ' fill="#fff" opacity="0.5" stroke="none"')
  );

  ART['샤인머스캣'] = G(
    LN('M50 14 L50 26', 3.4) + LEAF(52, 18, -38, '#7cc24a') +
    BUNCH(50, 34, 6.6, '#d5e88c', 5, 1.7, 1.42) +
    BUNCH(50, 34, 6.6, '#d5e88c', 1, 1)
  );

  ART['자몽'] = G(
    C(50, 56, 30, '#e6dd6a') +
    E(39, 44, 9, 5.5, '#fff8b8', HL) +
    LN('M50 26 L50 15') + LEAF(53, 20, -26, '#63a83f') +
    P('M50 40 C 44 52 44 68 50 80', '#000', ' fill="none" stroke="#cfc44f" stroke-width="2" stroke-linecap="round"')
  );

  ART['라임'] = G(
    C(46, 52, 26, '#7ac943') +
    E(37, 44, 8, 5, '#d6ffa8', HL) +
    LEAF(48, 24, -30) +
    /* 단면 조각 */
    RO(74, 70, 18,
      P('M0 0 A 17 17 0 0 1 34 0 Z', '#a8dc63') +
      LN('M0 0 L 34 0', 2, '#5e9b2f') + LN('M17 0 L 12 15', 2, '#5e9b2f') + LN('M17 0 L 23 15', 2, '#5e9b2f'))
  );

  ART['산딸기'] = G(
    LN('M50 22 C 44 30 40 34 34 38', 3) + LEAF(46, 24, 30, '#4f8f42', 0.85) +
    DOME(50, 60, 7, '#cf2a3a', 3) +
    P('M50 26 l -10 -2 l 3 -7 l 7 4 l 7 -4 l 3 7 l -10 2 Z', '#4f8f42')
  );

  ART['거봉'] = G(
    LN('M50 14 L50 28', 3.4) + LEAF(52, 20, -38, '#5aa845') +
    BUNCH(50, 36, 8.4, '#46215c', 4)
  );

  ART['복분자'] = G(
    LN('M52 20 C 48 30 44 38 44 46', 3) + LEAF(50, 20, -18, '#4f8f42', 0.9) +
    DOME(48, 62, 7.6, '#b02a5b', 3) + C(45, 52, 3, '#e2748f', HL)
  );

  ART['머루'] = G(
    LN('M54 12 C 50 22 46 30 44 38', 3.2) +
    P('M56 24 C 66 18 76 22 74 30 C 66 34 58 30 56 24 Z', '#4f8f42') +
    BUNCH(48, 42, 5.4, '#3b2140', 5, 1.75, 1.42)
  );

  ART['다래'] = G(
    LN('M50 18 C 42 30 34 38 28 44', 3) + LN('M50 18 C 56 30 64 40 70 48', 3) + LN('M50 18 L 50 34', 3) +
    LEAF(50, 14, -20, '#5aa845', 0.9) +
    E(28, 54, 12, 14, '#8fbf4a') + E(50, 46, 12, 14, '#9ccc57') + E(70, 58, 12, 14, '#8fbf4a') +
    C(24, 50, 2.2, '#6b9430', NO) + C(31, 57, 2.2, '#6b9430', NO) + C(48, 43, 2.2, '#6b9430', NO) + C(67, 54, 2.2, '#6b9430', NO)
  );

  ART['야자'] = G(
    /* 야자나무 — 줄기와 잎, 열매 */
    LN('M46 92 C 50 74 52 56 56 40', 5, '#8a6238') +
    P('M56 38 C 40 24 26 24 14 32 C 30 30 42 34 52 40 Z', '#3f8f45') +
    P('M56 38 C 70 22 84 22 94 32 C 78 28 66 32 58 40 Z', '#3f8f45') +
    P('M56 38 C 46 22 46 14 52 8 C 54 18 56 28 60 36 Z', '#3f8f45') +
    C(44, 46, 9, '#7b5330') + C(60, 50, 9, '#8c6238') +
    C(41, 43, 3, '#a67c4a', HL)
  );

  ART['파파야'] = G(
    HALF(50, 54, 22, 30, '#e2a13a', '#f08a2e') +
    SEEDS(50, 54, 8, 3.2, '#2e2118', 10) +
    E(42, 40, 5, 8, '#fff', HL)
  );

  ART['구아바'] = G(
    E(50, 56, 27, 29, '#a8c94a') +
    E(50, 70, 20, 12, '#d8d94a', ' fill="#d8d94a" opacity="0.75" stroke="none"') +
    E(40, 46, 8, 5, '#e6ffb0', HL) +
    LN('M50 28 L50 16') + LEAF(53, 21, -28)
  );

  ART['두리안'] = G(
    C(50, 54, 26, '#b7c04a') +
    /* 가시 */
    (function () {
      var out = '', i, a, x1, y1, x2, y2, x3, y3;
      for (i = 0; i < 16; i++) {
        a = (Math.PI * 2 * i) / 16;
        x1 = 50 + Math.cos(a - 0.12) * 25; y1 = 54 + Math.sin(a - 0.12) * 25;
        x2 = 50 + Math.cos(a) * 38; y2 = 54 + Math.sin(a) * 38;
        x3 = 50 + Math.cos(a + 0.12) * 25; y3 = 54 + Math.sin(a + 0.12) * 25;
        out += '<path d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) + ' L' + x2.toFixed(1) + ' ' + y2.toFixed(1) +
          ' L' + x3.toFixed(1) + ' ' + y3.toFixed(1) + ' Z" fill="#9aa53a" stroke="#2e2118" stroke-width="2" stroke-linejoin="round"/>';
      }
      return out;
    })() +
    E(42, 46, 7, 4.5, '#e6ec9a', HL) +
    LN('M50 22 L50 12', 4)
  );

  ART['망고스틴'] = G(
    C(50, 56, 27, '#5f2a6b') +
    E(40, 47, 8, 5, '#a86bb5', HL) +
    /* 초록 별 모양 꼭지 */
    P('M50 32 l 5 -7 l 5 7 l 8 -2 l -3 8 l 8 3 l -8 3 l 3 8 l -8 -2 l -5 7 l -5 -7 l -8 2 l 3 -8 l -8 -3 l 8 -3 l -3 -8 Z', '#4f8f42') +
    LN('M50 26 L50 14', 3.6)
  );

  ART['용과'] = G(
    E(50, 54, 24, 28, '#e8356e') +
    /* 비늘 잎 */
    P('M28 40 C 18 34 14 40 20 46 C 24 42 28 42 30 44 Z', '#4fbf5a') +
    P('M72 44 C 84 38 88 44 81 51 C 76 47 72 47 70 48 Z', '#4fbf5a') +
    P('M32 70 C 22 76 24 84 32 80 C 32 74 34 72 36 72 Z', '#4fbf5a') +
    P('M68 68 C 80 74 78 84 70 79 C 70 73 68 71 66 71 Z', '#4fbf5a') +
    P('M40 28 C 36 18 44 14 48 22 C 44 26 42 28 42 30 Z', '#4fbf5a') +
    E(42, 44, 7, 4.5, '#ffb0c8', HL)
  );

  ART['패션프루트'] = G(
    C(50, 54, 27, '#6b3f8c') +
    E(50, 56, 18, 18, '#f2c14a') +
    SEEDS(50, 56, 7, 3, '#3a2a1c', 11) +
    E(38, 44, 6, 4, '#c9a6e0', HL) +
    LN('M50 28 L50 16')
  );

  ART['크랜베리'] = G(
    LN('M50 20 C 44 30 36 36 30 42', 2.8) + LN('M50 20 C 58 32 64 40 70 46', 2.8) +
    LEAF(50, 16, -20, '#4f8f42', 0.9) +
    C(30, 52, 13, '#c4152c') + C(70, 56, 13, '#d81f36') + C(50, 44, 13, '#c4152c') +
    C(25, 47, 4, '#f4a0ac', HL) + C(65, 51, 4, '#f4a0ac', HL) + C(45, 39, 4, '#f4a0ac', HL)
  );

  ART['블랙베리'] = G(
    LN('M52 22 C 46 30 42 36 40 42', 3) + LEAF(48, 22, -24, '#4f8f42', 0.9) +
    DOME(48, 62, 7.6, '#2b2130', 3) + C(42, 52, 3.2, '#6b5f73', HL)
  );

  ART['람부탄'] = G(
    C(50, 56, 24, '#c9243f') +
    (function () {
      var out = '', i, a, x1, y1, x2, y2;
      for (i = 0; i < 14; i++) {
        a = (Math.PI * 2 * i) / 14;
        x1 = 50 + Math.cos(a) * 20; y1 = 56 + Math.sin(a) * 20;
        x2 = 50 + Math.cos(a + 0.1) * 33; y2 = 56 + Math.sin(a + 0.1) * 33;
        out += '<path d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) + ' L' + x2.toFixed(1) + ' ' + y2.toFixed(1) +
          '" stroke="#4f8f42" stroke-width="3" stroke-linecap="round"/>';
      }
      return out;
    })() +
    E(41, 47, 7, 4.5, '#f090a0', HL)
  );

  ART['홍시'] = G(
    /* 얼려 먹는 물렁한 감 — 진한 붉은빛에 반질반질 */
    E(50, 60, 31, 24, '#b8291b') +
    E(47, 64, 22, 15, '#d63a24', ' fill="#d63a24" stroke="none" opacity="0.85"') +
    P('M50 38 l -10 -2 l 3 -7 l 7 4 l 7 -4 l 3 7 Z', '#3f6b2e') +
    LN('M50 27 L50 16', 4, '#5a3a22') +
    E(38, 53, 9, 4.2, '#ffb9a0', ' fill="#ffb9a0" stroke="none" opacity="0.8"') +
    C(66, 70, 2.6, '#f8d8cc', NO) + C(58, 74, 2, '#f8d8cc', NO) + C(72, 62, 1.8, '#f8d8cc', NO)
  );

  ART['곶감'] = G(
    LN('M50 8 L50 20', 2.4, '#8a6238') +
    E(50, 52, 24, 26, '#c9702c') +
    P('M38 34 C 50 42 50 62 38 70', '#000', ' fill="none" stroke="#a4551b" stroke-width="2.4" stroke-linecap="round"') +
    P('M62 34 C 50 42 50 62 62 70', '#000', ' fill="none" stroke="#a4551b" stroke-width="2.4" stroke-linecap="round"') +
    E(44, 46, 6, 4, '#f0b57a', HL)
  );

  ART['금귤'] = G(
    LN('M50 16 L50 30', 2.6) + LEAF(52, 20, -34) +
    E(32, 52, 12, 15, '#f5a623') + E(52, 42, 12, 15, '#ffb733') + E(70, 58, 11, 14, '#f5a623') +
    C(28, 47, 3.4, '#ffe0a8', HL) + C(48, 37, 3.4, '#ffe0a8', HL) + C(66, 53, 3, '#ffe0a8', HL)
  );

  ART['모과'] = G(
    P('M50 26 C 58 18 72 22 76 34 C 82 44 80 60 70 72 C 62 82 38 82 30 72 C 20 60 18 44 24 34 C 28 22 42 18 50 26 Z', '#e3d04a') +
    C(36, 44, 2.6, '#c2ae35', NO) + C(60, 40, 2.4, '#c2ae35', NO) + C(66, 62, 2.6, '#c2ae35', NO) + C(40, 68, 2.4, '#c2ae35', NO) +
    E(40, 44, 7, 4.5, '#fffbc0', HL) +
    LN('M50 24 L50 12', 4.2, '#6b5a22')
  );

  ART['탱자'] = G(
    LN('M50 20 C 44 30 36 38 30 44', 2.6, '#6b5a22') +
    LEAF(52, 20, -22, '#4f8f42', 0.85) +
    C(46, 58, 22, '#a8b23c') +
    C(36, 48, 2.4, '#8b9630', NO) + C(56, 50, 2.2, '#8b9630', NO) + C(48, 70, 2.2, '#8b9630', NO) +
    E(38, 50, 6, 4, '#e0e88a', HL)
  );

  ART['비파'] = G(
    LN('M50 16 C 40 28 30 34 22 38', 2.8) + LN('M50 16 C 60 28 70 34 78 40', 2.8) +
    /* 큰 잎 */
    P('M14 28 C 26 16 44 18 46 30 C 34 38 20 38 14 28 Z', '#3f7d35') +
    P('M86 30 C 74 18 58 20 56 32 C 68 40 80 40 86 30 Z', '#4f8f42') +
    E(28, 56, 12, 14, '#f3b13c') + E(50, 48, 12, 14, '#f9c14a') + E(72, 58, 12, 14, '#f3b13c') +
    C(24, 51, 3.2, '#ffe0a8', HL) + C(46, 43, 3.2, '#ffe0a8', HL)
  );

  ART['아로니아'] = G(
    LN('M52 20 C 48 30 44 38 42 44', 3) + LEAF(50, 20, -20, '#4f8f42', 0.9) +
    C(40, 54, 6, '#2a1630') + C(52, 50, 6, '#33193a') + C(64, 54, 6, '#2a1630') +
    C(46, 64, 6, '#33193a') + C(58, 64, 6, '#2a1630') + C(50, 74, 6, '#33193a') +
    C(36, 46, 2.4, '#7a5f8a', HL)
  );

  ART['블랙커런트'] = G(
    LN('M50 12 L50 88', 2.4, '#6b5a22') +
    C(50, 22, 7, '#241a2b') + C(36, 32, 7, '#2e2137') + C(64, 32, 7, '#241a2b') +
    C(50, 44, 7, '#2e2137') + C(36, 56, 7, '#241a2b') + C(64, 56, 7, '#2e2137') +
    C(50, 68, 7, '#241a2b') + C(50, 80, 6.4, '#2e2137') +
    C(44, 18, 2.4, '#8a7a96', HL) + C(30, 28, 2.4, '#8a7a96', HL)
  );

  ART['은행'] = G(
    /* 은행잎 */
    P('M50 26 C 34 26 20 40 26 52 C 34 62 46 52 50 40 C 54 52 66 62 74 52 C 80 40 66 26 50 26 Z', '#e6c84a') +
    LN('M50 40 L50 30', 2, '#b89b28') +
    E(36, 66, 10, 12, '#f2c94c') + E(64, 66, 10, 12, '#e8bf3f') + E(50, 76, 10, 11, '#f2c94c') +
    E(33, 62, 3.4, 4, '#fff3b0', HL)
  );

  ART['대추야자'] = G(
    LN('M50 14 C 44 26 42 36 42 44', 3, '#8a6238') +
    LN('M50 14 C 56 26 60 36 62 44', 3, '#8a6238') +
    E(34, 52, 8, 13, '#7a4b21') + E(66, 52, 8, 13, '#8a5a28') +
    E(26, 66, 8, 13, '#6b3f1b') + E(46, 62, 8, 13, '#7a4b21') + E(68, 68, 8, 13, '#6b3f1b') +
    E(42, 76, 8, 12, '#8a5a28') +
    E(32, 47, 2.6, 5, '#c99a63', HL)
  );

  ART['키위베리'] = G(
    LN('M50 18 C 44 28 36 34 28 40', 2.6) + LN('M50 18 C 58 30 66 36 72 42', 2.6) +
    LEAF(50, 16, -20, '#4f8f42', 0.85) +
    E(28, 52, 11, 13, '#7cb342') + E(50, 44, 11, 13, '#8bc34a') + E(72, 54, 11, 13, '#7cb342') +
    C(28, 52, 5, '#d8ecb0', NO) + C(28, 52, 1.6, '#2e2118', NO) +
    C(24, 47, 3, '#d8ffb0', HL)
  );

  ART['허니듀'] = G(
    E(48, 56, 29, 26, '#cfe0a0') +
    E(38, 46, 9, 5.5, '#f2ffd0', HL) +
    LN('M48 30 L48 18', 3) +
    /* 단면 */
    RO(76, 74, 16, P('M0 0 A 16 16 0 0 1 32 0 Z', '#dff0b0') + LN('M0 0 L32 0', 2, '#a8bd74'))
  );

  ART['노니'] = G(
    C(50, 56, 27, '#dfe3b8') +
    C(40, 46, 4, '#c3c89a', NO) + C(58, 44, 3.4, '#c3c89a', NO) + C(64, 60, 4, '#c3c89a', NO) +
    C(36, 64, 3.4, '#c3c89a', NO) + C(50, 74, 3.6, '#c3c89a', NO) + C(46, 36, 3.2, '#c3c89a', NO) +
    E(40, 46, 7, 4, '#f6f8e0', HL) +
    LEAF(50, 26, -34, '#4f8f42', 0.9)
  );

  ART['브레드프루트'] = G(
    C(50, 56, 28, '#8fae4a') +
    C(40, 44, 4.2, '#7a963c', NO) + C(58, 48, 3.6, '#7a963c', NO) + C(44, 62, 3.6, '#7a963c', NO) +
    C(62, 66, 3.4, '#7a963c', NO) + C(50, 38, 3.2, '#7a963c', NO) + C(34, 56, 3.2, '#7a963c', NO) +
    E(40, 44, 7, 4.5, '#d6e8a0', HL) +
    LN('M50 28 L50 16', 4, '#6b5a22') + LEAF(52, 20, -30, '#4f8f42', 0.8)
  );

  ART['황도'] = G(
    E(50, 58, 30, 24, '#f0a83a') +
    E(50, 58, 22, 17, '#ffc94a', K) +
    C(50, 58, 7, '#a8341c') +
    E(36, 46, 6, 4, '#fff0c0', HL) +
    LN('M50 34 L50 22', 3) + LEAF(52, 26, -28)
  );

  ART['백도'] = G(
    E(50, 58, 30, 24, '#f7d9cd') +
    E(50, 58, 22, 17, '#fff2ea', K) +
    C(50, 58, 7, '#b0402a') +
    E(36, 46, 6, 4, '#fff', HL) +
    LN('M50 34 L50 22', 3) + LEAF(52, 26, -28)
  );

  ART['카카오'] = G(
    E(50, 56, 20, 32, '#d9772a', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(-12 50 56)"') +
    P('M50 24 C 56 40 56 72 50 88', '#000', ' fill="none" stroke="#b45a18" stroke-width="2.4" stroke-linecap="round"') +
    P('M38 30 C 44 48 44 66 38 82', '#000', ' fill="none" stroke="#b45a18" stroke-width="2" stroke-linecap="round"') +
    P('M62 30 C 56 48 56 66 62 82', '#000', ' fill="none" stroke="#b45a18" stroke-width="2" stroke-linecap="round"') +
    LN('M50 22 L50 12', 4, '#6b5a22')
  );

  ART['아사이베리'] = G(
    P('M18 52 C 18 76 34 88 50 88 C 66 88 82 76 82 52 Z', '#e8e0d0') +
    C(34, 52, 8, '#3a1946') + C(50, 48, 8, '#4a2156') + C(66, 52, 8, '#3a1946') +
    C(42, 62, 8, '#4a2156') + C(58, 62, 8, '#3a1946') + C(50, 72, 7, '#4a2156') +
    C(30, 46, 2.6, '#7a5f8a', HL)
  );

  ART['타마릴로'] = G(
    E(50, 56, 22, 30, '#d8402f') +
    E(40, 46, 7, 10, '#f08b7a', HL) +
    P('M50 28 l -11 -6 l 5 -6 l 6 6 l 6 -6 l 5 6 l -11 6 Z', '#4f8f42') +
    LN('M50 24 L50 14', 3.4, '#6b5a22')
  );

  ART['으름'] = G(
    LN('M50 14 C 44 24 40 32 40 38', 3, '#6b5a22') +
    P('M40 40 C 26 44 22 60 30 74 C 36 84 46 82 48 72 C 50 60 48 48 40 40 Z', '#8a5a8f') +
    P('M56 40 C 70 44 74 60 66 74 C 60 84 50 82 48 72 C 46 60 48 48 56 40 Z', '#9b6a9f') +
    /* 벌어진 속살 */
    E(48, 62, 3.6, 12, '#f4ecd0', NO) +
    C(48, 54, 1.8, '#2e2118', NO) + C(48, 64, 1.8, '#2e2118', NO) + C(48, 74, 1.8, '#2e2118', NO)
  );

  ART['돌배'] = G(
    C(50, 60, 22, '#b8a04a') +
    C(48, 42, 15, '#a89040') +
    C(38, 50, 2.6, '#8a7430', NO) + C(58, 56, 2.4, '#8a7430', NO) + C(48, 70, 2.4, '#8a7430', NO) +
    E(42, 52, 6, 4, '#e8dc9a', HL) +
    LN('M50 28 L50 16', 4, '#6b5a22') + LEAF(53, 21, -28, '#6b8f3a', 0.85)
  );

  ART['산사'] = G(
    LN('M50 16 C 42 28 34 36 28 42', 2.6, '#6b5a22') + LN('M50 16 C 58 30 66 38 72 44', 2.6, '#6b5a22') +
    P('M20 30 l 8 -2 l 3 7 l -8 3 Z', '#4f8f42') +
    C(28, 54, 12, '#c8202e') + C(50, 46, 12, '#d92b38') + C(72, 56, 12, '#c8202e') +
    C(24, 49, 3.4, '#f4a0a8', HL) + C(46, 41, 3.4, '#f4a0a8', HL)
  );

  ART['개복숭아'] = G(
    LN('M50 24 C 44 32 38 36 32 40', 2.8, '#6b5a22') + LEAF(46, 28, -18, '#4f8f42', 0.8) +
    C(48, 58, 21, '#c9552e') +
    E(48, 58, 13, 11, '#e8a06a', ' fill="#e8a06a" opacity="0.6" stroke="none"') +
    P('M48 38 C 43 50 43 66 48 78', '#000', ' fill="none" stroke="#9b3d1c" stroke-width="2" stroke-linecap="round"') +
    E(41, 50, 5, 4, '#f0c090', HL)
  );

  ART['꾸지뽕'] = G(
    LN('M50 16 C 44 28 40 36 38 44', 3, '#6b5a22') +
    P('M52 22 l 10 -2 l -1 8 l -9 0 Z', '#4f8f42') +
    DOME(48, 64, 7, '#c0303f', 3, 1.7, 1.45) +
    LN('M24 34 l 8 -6', 2.4, '#6b5a22') + LN('M22 44 l 9 -3', 2.4, '#6b5a22')
  );

  ART['잭프루트'] = G(
    E(50, 56, 26, 32, '#9aa83c') +
    (function () {
      var out = '', i, j, x, y;
      for (i = 0; i < 5; i++) {
        for (j = 0; j < 4; j++) {
          x = 34 + i * 8 + (j % 2) * 3;
          y = 34 + j * 12;
          out += C(x, y, 3.2, '#84922f', NO);
        }
      }
      return out;
    })() +
    E(40, 44, 7, 4.5, '#d2dc8a', HL) +
    LN('M50 26 L50 14', 4.4, '#6b5a22')
  );

  ART['스타프루트'] = G(
    /* 별 모양 단면 */
    P('M50 12 C 55 26 58 30 72 30 C 62 40 60 44 64 58 C 54 50 50 50 42 58 C 46 44 40 38 30 36 C 42 32 46 26 50 12 Z', '#f0d032') +
    P('M50 24 C 54 34 58 38 68 40 C 60 46 58 50 60 60 C 54 54 50 54 44 60 C 46 50 42 44 34 42 C 44 38 48 34 50 24 Z', '#f8e06a', K) +
    SEEDS(50, 42, 5, 2, '#c9a91c', 6)
  );

  ART['사포테'] = G(
    E(50, 58, 24, 26, '#8a6238') +
    P('M50 30 C 54 22 50 18 44 16 C 48 22 48 26 46 30 Z', '#6b4a28') +
    LN('M48 26 L44 14', 3.4, '#6b5a22') +
    C(40, 50, 2.6, '#6b4a28', NO) + C(58, 62, 2.4, '#6b4a28', NO) +
    E(42, 48, 6, 4, '#c9a878', HL)
  );

  ART['롱안'] = G(
    LN('M50 14 L50 30', 3, '#6b5a22') + LN('M50 22 C 40 30 34 36 30 42', 3, '#6b5a22') + LN('M50 22 C 60 32 66 38 70 44', 3, '#6b5a22') +
    C(30, 56, 14, '#b08a4a') + C(54, 46, 14, '#c39a5a') + C(70, 60, 13, '#b08a4a') +
    C(26, 50, 4, '#e8d0a8', HL) + C(50, 40, 4, '#e8d0a8', HL)
  );

  ART['체리모야'] = G(
    LN('M50 18 C 46 26 44 32 44 38', 3, '#6b5a22') +
    P('M50 78 C 24 76 20 54 32 40 C 40 30 60 30 68 40 C 80 54 76 76 50 78 Z', '#7cae4a') +
    P('M46 42 C 38 52 38 68 46 76', '#000', ' fill="none" stroke="#5f8f35" stroke-width="2" stroke-linecap="round"') +
    P('M54 42 C 62 52 62 68 54 76', '#000', ' fill="none" stroke="#5f8f35" stroke-width="2" stroke-linecap="round"') +
    E(38, 48, 6, 4, '#cfe8a0', HL)
  );

  ART['포멜로'] = G(
    E(50, 58, 33, 30, '#d8d96a') +
    E(38, 46, 9, 6, '#f6f8c0', HL) +
    C(50, 48, 2.6, '#b8b84a', NO) + C(44, 64, 2.6, '#b8b84a', NO) + C(60, 66, 2.4, '#b8b84a', NO) +
    LN('M50 28 L50 16', 4) + LEAF(53, 21, -26, '#5aa845', 1.05)
  );

  ART['페피노'] = G(
    E(50, 56, 24, 31, '#7b3f9e') +
    P('M40 32 C 34 44 34 68 40 80', '#000', ' fill="none" stroke="#e8d24a" stroke-width="4" stroke-linecap="round"') +
    P('M52 30 C 46 44 46 70 52 82', '#000', ' fill="none" stroke="#e8d24a" stroke-width="4" stroke-linecap="round"') +
    P('M64 34 C 60 46 60 68 64 78', '#000', ' fill="none" stroke="#e8d24a" stroke-width="3.6" stroke-linecap="round"') +
    LN('M50 26 L50 14', 3.6, '#6b5a22') + E(40, 44, 6, 4, '#c9a0e0', HL)
  );

  ART['그라비올라'] = G(
    LN('M50 16 L50 28', 3.6, '#6b5a22') + LEAF(54, 20, -30, '#4f8f42', 0.8) +
    P('M50 78 C 24 76 18 54 30 40 C 38 30 62 30 70 40 C 82 54 76 76 50 78 Z', '#6ba84a') +
    (function () {
      var out = '', i, a, x1, y1, x2, y2;
      for (i = 0; i < 12; i++) {
        a = (Math.PI * 2 * i) / 12;
        x1 = 50 + Math.cos(a) * 22; y1 = 58 + Math.sin(a) * 20;
        x2 = 50 + Math.cos(a) * 31; y2 = 58 + Math.sin(a) * 28;
        out += '<path d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) + ' L' + x2.toFixed(1) + ' ' + y2.toFixed(1) +
          '" stroke="#4f8f42" stroke-width="3.4" stroke-linecap="round"/>';
      }
      return out;
    })() +
    E(38, 48, 6, 4, '#cfe8a0', HL)
  );

  ART['살락'] = G(
    LN('M50 14 C 46 22 44 28 44 34', 3.4, '#6b5a22') +
    E(50, 58, 22, 28, '#8a6238') +
    P('M36 44 C 48 52 52 52 64 44', '#000', ' fill="none" stroke="#5f4020" stroke-width="2.4" stroke-linecap="round"') +
    P('M34 56 C 48 64 52 64 66 56', '#000', ' fill="none" stroke="#5f4020" stroke-width="2.4" stroke-linecap="round"') +
    P('M36 68 C 48 76 52 76 64 68', '#000', ' fill="none" stroke="#5f4020" stroke-width="2.4" stroke-linecap="round"') +
    P('M38 34 C 48 41 52 41 62 34', '#000', ' fill="none" stroke="#5f4020" stroke-width="2.4" stroke-linecap="round"') +
    E(42, 44, 5, 3.4, '#c9a878', HL)
  );

  ART['랑삿'] = G(
    LN('M50 14 C 46 22 44 28 44 34', 3.2, '#6b5a22') +
    C(50, 58, 24, '#ddd0a0') +
    P('M50 34 C 38 40 34 56 40 70', '#000', ' fill="none" stroke="#b8a476" stroke-width="2.4" stroke-linecap="round"') +
    P('M50 34 C 62 40 66 56 60 70', '#000', ' fill="none" stroke="#b8a476" stroke-width="2.4" stroke-linecap="round"') +
    P('M50 34 L50 80', '#000', ' fill="none" stroke="#b8a476" stroke-width="2.4" stroke-linecap="round"') +
    P('M38 46 C 46 52 54 52 62 46', '#000', ' fill="none" stroke="#b8a476" stroke-width="2" stroke-linecap="round"') +
    E(40, 46, 6, 4, '#f4efd0', HL)
  );

  ART['아세롤라'] = G(
    LN('M50 16 C 44 26 38 32 32 38', 2.8, '#6b5a22') + LN('M50 16 C 56 26 62 34 68 40', 2.8, '#6b5a22') +
    LEAF(50, 14, -20, '#4f8f42', 0.9) +
    C(30, 52, 13, '#d0202c') + C(54, 44, 13, '#e02b36') + C(70, 58, 12, '#d0202c') +
    C(26, 47, 3.6, '#f4a0a8', HL) + C(50, 39, 3.6, '#f4a0a8', HL) + C(66, 53, 3.2, '#f4a0a8', HL)
  );

  ART['쿠푸아수'] = G(
    LN('M50 12 C 46 20 44 26 44 32', 4, '#6b5a22') +
    E(50, 58, 22, 30, '#8a5f2e') +
    P('M42 30 C 34 46 34 70 42 86', '#000', ' fill="none" stroke="#6b4420" stroke-width="2.6" stroke-linecap="round"') +
    P('M58 30 C 66 46 66 70 58 86', '#000', ' fill="none" stroke="#6b4420" stroke-width="2.6" stroke-linecap="round"') +
    P('M50 28 L50 88', '#000', ' fill="none" stroke="#6b4420" stroke-width="2.4" stroke-linecap="round"') +
    E(40, 44, 5, 3.4, '#c9a06a', HL)
  );

  ART['아몬드'] = G(
    E(36, 56, 12, 17, '#d9a05a', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(-20 36 56)"') +
    E(58, 46, 12, 17, '#c98f4a', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(14 58 46)"') +
    E(66, 68, 12, 17, '#d9a05a', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(28 66 68)"') +
    P('M30 48 C 34 52 34 62 30 66', '#000', ' fill="none" stroke="#a87234" stroke-width="2" stroke-linecap="round"') +
    P('M52 38 C 56 42 56 52 52 56', '#000', ' fill="none" stroke="#a87234" stroke-width="2" stroke-linecap="round"')
  );

  ART['골드키위'] = G(
    C(50, 56, 28, '#8a6a3a') +
    E(50, 56, 20, 20, '#e8d24a') +
    E(50, 56, 7, 7, '#f4ecb0', NO) +
    SEEDS(50, 56, 8, 2, '#3a2a1c', 12) +
    E(38, 44, 5, 3.6, '#c9a878', HL)
  );

  ART['산수유'] = G(
    LN('M50 14 C 44 26 40 34 36 42', 2.8, '#6b5a22') + LN('M50 14 C 56 26 62 34 68 42', 2.8, '#6b5a22') +
    LEAF(50, 12, -20, '#4f8f42', 0.8) +
    E(34, 56, 9, 13, '#d0202c') + E(52, 48, 9, 13, '#e02b36') + E(70, 58, 9, 13, '#d0202c') +
    E(52, 74, 9, 12, '#c81c28') +
    E(31, 51, 2.6, 4, '#f4a0a8', HL) + E(49, 43, 2.6, 4, '#f4a0a8', HL)
  );

  ART['오미자'] = G(
    LN('M50 16 C 44 28 38 36 32 44', 2.6, '#6b5a22') + LN('M50 16 C 56 28 64 36 70 44', 2.6, '#6b5a22') +
    C(32, 54, 9, '#d0202c') + C(50, 46, 9, '#e02b36') + C(70, 56, 9, '#d0202c') +
    C(42, 68, 9, '#c81c28') + C(60, 70, 9, '#e02b36') + C(50, 80, 8, '#d0202c') +
    C(29, 50, 2.6, '#f4a0a8', HL) + C(47, 42, 2.6, '#f4a0a8', HL)
  );

  ART['구기자'] = G(
    LN('M50 16 C 44 28 40 36 36 44', 2.6, '#6b5a22') + LN('M50 16 C 58 28 64 36 70 46', 2.6, '#6b5a22') +
    P('M50 22 C 58 16 68 18 70 26 C 62 30 54 28 50 22 Z', '#4f8f42') +
    E(34, 58, 8, 12, '#e05a1c') + E(52, 50, 8, 12, '#f06a1c') + E(70, 60, 8, 12, '#e05a1c') +
    E(44, 74, 8, 11, '#f06a1c') + E(62, 76, 8, 11, '#e05a1c') +
    E(31, 53, 2.4, 3.6, '#ffb07a', HL)
  );

  ART['참외'] = G(
    E(50, 56, 28, 25, '#f0d24a') +
    P('M30 38 C 38 48 38 66 30 74', '#000', ' fill="none" stroke="#f8f4c0" stroke-width="5" stroke-linecap="round"') +
    P('M50 32 C 56 44 56 68 50 80', '#000', ' fill="none" stroke="#f8f4c0" stroke-width="5" stroke-linecap="round"') +
    P('M70 38 C 62 48 62 66 70 74', '#000', ' fill="none" stroke="#f8f4c0" stroke-width="5" stroke-linecap="round"') +
    E(40, 44, 7, 4.5, '#fff8c0', HL) +
    LN('M50 32 L50 20', 3.4) + LEAF(53, 24, -26)
  );

  /* ============================ 🐾 동물 ============================ */

  ART['두꺼비'] = G(
    /* 갈색에 혹이 난 몸통 */
    E(50, 66, 30, 22, '#9c7b4a') +
    C(34, 44, 11, '#a8864f') + C(66, 44, 11, '#a8864f') +
    C(34, 44, 6, '#fff') + C(66, 44, 6, '#fff') +
    C(34, 45, 3, '#2e2118', NO) + C(66, 45, 3, '#2e2118', NO) +
    P('M34 70 C 44 78 56 78 66 70', '#000', ' fill="none" stroke="#5f4420" stroke-width="3" stroke-linecap="round"') +
    C(30, 58, 3, '#7a5c30', NO) + C(44, 76, 3, '#7a5c30', NO) + C(60, 78, 3, '#7a5c30', NO) + C(70, 62, 2.6, '#7a5c30', NO) +
    P('M26 84 L20 92', '#000', ' fill="none" stroke="#9c7b4a" stroke-width="6" stroke-linecap="round"') +
    P('M74 84 L80 92', '#000', ' fill="none" stroke="#9c7b4a" stroke-width="6" stroke-linecap="round"')
  );

  ART['자라'] = G(
    /* 자라 — 납작한 등껍질 · 긴 목 · 코끝 숨관 */
    E(52, 60, 28, 18, '#8a6a44') +
    E(52, 58, 20, 12, '#a8864f', ' fill="#a8864f" stroke="#2e2118" stroke-width="2"') +
    P('M30 60 C 20 58 12 48 10 40', '#000', ' fill="none" stroke="#9c7b4a" stroke-width="9" stroke-linecap="round"') +
    C(10, 38, 6.5, '#9c7b4a') +
    C(8, 36, 1.8, '#2e2118', NO) +
    P('M70 74 L82 80', '#000', ' fill="none" stroke="#8a6a44" stroke-width="6" stroke-linecap="round"') +
    P('M34 74 L26 80', '#000', ' fill="none" stroke="#8a6a44" stroke-width="6" stroke-linecap="round"') +
    C(46, 54, 2.6, '#6b4f2e', NO) + C(60, 54, 2.6, '#6b4f2e', NO) + C(53, 64, 2.6, '#6b4f2e', NO)
  );

  ART['순록'] = G(
    /* 사슴 뿔 + 목에 방울 */
    P('M44 30 C 34 22 28 12 30 6', '#000', ' fill="none" stroke="#8a6238" stroke-width="3.4" stroke-linecap="round"') +
    P('M34 18 L24 14', '#000', ' fill="none" stroke="#8a6238" stroke-width="3" stroke-linecap="round"') +
    P('M56 30 C 66 22 72 12 70 6', '#000', ' fill="none" stroke="#8a6238" stroke-width="3.4" stroke-linecap="round"') +
    P('M66 18 L76 14', '#000', ' fill="none" stroke="#8a6238" stroke-width="3" stroke-linecap="round"') +
    E(50, 40, 16, 13, '#8a6238') +
    P('M50 52 L50 78', '#000', ' fill="none" stroke="#8a6238" stroke-width="18" stroke-linecap="round"') +
    E(50, 40, 8, 6, '#e8d0a8', NO) +
    C(50, 62, 4.6, '#f2c230') +
    C(44, 36, 2, '#2e2118', NO) + C(56, 36, 2, '#2e2118', NO)
  );

  ART['카멜레온'] = G(
    /* 청록 카멜레온 — 나뭇가지에 매달린 모습 */
    LN('M12 80 C 34 74 60 78 88 70', 5, '#8a6238') +
    E(50, 50, 20, 13, '#3fbfa0') +
    P('M32 48 C 24 42 20 34 24 28', '#000', ' fill="none" stroke="#3fbfa0" stroke-width="10" stroke-linecap="round"') +
    C(24, 26, 9, '#4fd0b0') +
    C(24, 23, 5, '#fff') + C(24, 23, 2.4, '#2e2118', NO) +
    P('M68 56 C 80 60 84 70 76 76 C 70 80 64 74 68 70 C 72 66 74 60 68 56 Z', '#3fbfa0') +
    P('M40 62 L34 78', '#000', ' fill="none" stroke="#3fbfa0" stroke-width="6" stroke-linecap="round"') +
    P('M60 62 L66 78', '#000', ' fill="none" stroke="#3fbfa0" stroke-width="6" stroke-linecap="round"') +
    C(52, 46, 2.6, '#2b8f78', NO) + C(60, 52, 2.4, '#2b8f78', NO)
  );

  ART['라마'] = G(
    /* 긴 목의 라마 — 알파카보다 크고 귀가 바나나 모양 */
    P('M58 16 C 56 6 60 2 64 4 C 62 10 64 14 68 16 Z', '#a87f4a') +
    P('M40 16 C 38 6 42 2 46 4 C 44 10 46 14 50 16 Z', '#a87f4a') +
    E(54, 22, 13, 12, '#c39a6a') +
    E(48, 22, 4, 3, '#e8d0a8', NO) +
    P('M54 32 L54 62', '#000', ' fill="none" stroke="#c39a6a" stroke-width="19" stroke-linecap="round"') +
    E(52, 70, 24, 18, '#c39a6a') +
    E(52, 74, 15, 10, '#e0c69a', ' fill="#e0c69a" stroke="none"') +
    C(49, 20, 2.2, '#2e2118', NO) + C(59, 20, 2.2, '#2e2118', NO) +
    P('M40 86 L38 94', '#000', ' fill="none" stroke="#a87f4a" stroke-width="6" stroke-linecap="round"') +
    P('M48 88 L47 94', '#000', ' fill="none" stroke="#a87f4a" stroke-width="6" stroke-linecap="round"') +
    P('M62 88 L63 94', '#000', ' fill="none" stroke="#a87f4a" stroke-width="6" stroke-linecap="round"') +
    C(54, 30, 2.6, '#8a6238', NO)
  );

  ART['불가사리'] = G(
    /* 둥글둥글한 다섯 팔 불가사리 */
    (function () {
      var out = '', i, a, x, y;
      for (i = 0; i < 5; i++) {
        a = (Math.PI * 2 * i) / 5 - Math.PI / 2;
        x = 50 + Math.cos(a) * 24; y = 52 + Math.sin(a) * 24;
        out += E(x, y, 13, 9, '#f0803a', ' stroke="#2e2118" stroke-width="2.4" transform="rotate(' + ((a * 180) / Math.PI + 90).toFixed(0) + ' ' + x.toFixed(1) + ' ' + y.toFixed(1) + ')"');
      }
      return out;
    })() +
    C(50, 52, 17, '#f7904a') +
    C(50, 44, 2.6, '#ffd0a0', NO) + C(44, 56, 2.4, '#ffd0a0', NO) + C(57, 56, 2.4, '#ffd0a0', NO) +
    C(50, 60, 2.2, '#ffd0a0', NO) + C(41, 44, 2.2, '#ffd0a0', NO) + C(59, 44, 2.2, '#ffd0a0', NO) +
    C(50, 52, 2.6, '#ffd0a0', NO)
  );

  /* ============================ 🎒 물건 ============================ */

  ART['저금통'] = G(
    /* 동전 넣는 틈이 있는 저금통 */
    E(50, 62, 30, 22, '#f090a8') +
    E(50, 60, 22, 15, '#f8a8bc', ' fill="#f8a8bc" stroke="none" opacity="0.7"') +
    E(62, 44, 5, 3, '#c9586f', NO) +
    P('M40 42 L64 42', '#000', ' fill="none" stroke="#8a2f44" stroke-width="3.4" stroke-linecap="round"') +
    C(34, 48, 4, '#f090a8') + C(34, 48, 1.6, '#2e2118', NO) +
    C(38, 86, 5, '#c9586f') + C(62, 86, 5, '#c9586f') +
    P('M78 62 C 88 60 90 70 82 74', '#000', ' fill="none" stroke="#f090a8" stroke-width="5" stroke-linecap="round"')
  );

  ART['옷장'] = G(
    /* 옷장 — 두 짝 문과 손잡이, 옷걸이 */
    P('M24 20 C 24 14 28 10 34 10 L66 10 C 72 10 76 14 76 20 L76 92 L24 92 Z', '#c9a06a') +
    P('M50 12 L50 92', '#000', ' fill="none" stroke="#8a6238" stroke-width="2.8" stroke-linecap="round"') +
    C(45, 54, 2.6, '#6b4420', NO) + C(55, 54, 2.6, '#6b4420', NO) +
    P('M32 30 L44 30 L44 36 L32 36 Z', '#e8d0a8', ' stroke="#8a6238" stroke-width="2"') +
    P('M56 30 L68 30 L68 36 L56 36 Z', '#e8d0a8', ' stroke="#8a6238" stroke-width="2"')
  );

  ART['냉장고'] = G(
    P('M26 12 C 26 8 30 6 34 6 L66 6 C 70 6 74 8 74 12 L74 92 L26 92 Z', '#dfe6ea') +
    P('M26 38 L74 38', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="2.8" stroke-linecap="round"') +
    P('M34 18 L34 32', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="4" stroke-linecap="round"') +
    P('M34 48 L34 66', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="4" stroke-linecap="round"') +
    C(66, 22, 4, '#6ab0e0', NO) + C(60, 22, 3.4, '#f0c24a', NO)
  );

  ART['세탁기'] = G(
    P('M18 18 C 18 12 22 8 28 8 L72 8 C 78 8 82 12 82 18 L82 90 L18 90 Z', '#eceff1') +
    C(50, 62, 20, '#cfd8dc') +
    C(50, 62, 14, '#8ecbe8') +
    C(44, 56, 5, '#e6f6ff', HL) +
    C(28, 22, 3.4, '#c9586f', NO) + C(38, 22, 3, '#6ab0e0', NO) +
    P('M50 20 L64 20', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="3" stroke-linecap="round"')
  );

  ART['전기밥솥'] = G(
    /* 전기밥솥 — 뚜껑 손잡이 · 증기 구멍 · 앞면 버튼 */
    P('M20 40 C 20 32 32 26 50 26 C 68 26 80 32 80 40 L78 80 C 78 88 66 92 50 92 C 34 92 22 88 22 80 Z', '#f4f6f8') +
    P('M20 40 C 20 32 32 26 50 26 C 68 26 80 32 80 40 L80 46 C 80 54 68 58 50 58 C 32 58 20 54 20 46 Z', '#dfe6ea') +
    P('M36 30 C 36 20 64 20 64 30', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="5.5" stroke-linecap="round"') +
    C(50, 38, 3.4, '#9aa8b0') +
    P('M28 68 L72 68', '#000', ' fill="none" stroke="#cfd8dc" stroke-width="2.4" stroke-linecap="round"') +
    C(36, 78, 5, '#c94a2a') + C(52, 78, 5, '#4aa86a') +
    P('M62 74 L74 74 L74 82 L62 82 Z', '#9aa8b0', ' fill="#9aa8b0" stroke="#2e2118" stroke-width="2"')
  );

  ART['전자레인지'] = G(
    P('M10 30 C 10 25 14 22 19 22 L81 22 C 86 22 90 25 90 30 L90 68 C 90 73 86 76 81 76 L19 76 C 14 76 10 73 10 68 Z', '#dfe6ea') +
    P('M18 32 L60 32 L60 66 L18 66 Z', '#7a5c30', ' stroke="#2e2118" stroke-width="2.4"') +
    C(42, 49, 10, '#f2c230', ' fill="#f2c230" stroke="#2e2118" stroke-width="2"') +
    C(74, 38, 3.4, '#9aa8b0', NO) + C(74, 50, 3.4, '#9aa8b0', NO) + C(74, 62, 3.4, '#9aa8b0', NO)
  );

  ART['선풍기'] = G(
    /* 선풍기 — 둥근 날개 망과 받침 */
    C(50, 40, 26, '#dfe6ea') +
    C(50, 40, 20, '#eef3f5') +
    (function () {
      var out = '', i, a;
      for (i = 0; i < 3; i++) {
        a = (Math.PI * 2 * i) / 3 - 0.5;
        out += E(50 + Math.cos(a) * 10, 40 + Math.sin(a) * 10, 9, 6, '#8ecbe8',
          ' fill="#8ecbe8" stroke="#2e2118" stroke-width="2" transform="rotate(' + ((a * 180) / Math.PI + 90).toFixed(1) + ' ' + (50 + Math.cos(a) * 10).toFixed(1) + ' ' + (40 + Math.sin(a) * 10).toFixed(1) + ')"');
      }
      return out;
    })() +
    C(50, 40, 4.6, '#9aa8b0') +
    P('M50 66 L50 82', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="6" stroke-linecap="round"') +
    E(50, 88, 20, 6, '#cfd8dc')
  );

  ART['팽이'] = G(
    /* 팽이 — 위는 둥글고 아래는 뾰족 */
    P('M50 14 C 68 14 76 30 72 48 C 68 66 58 78 50 88 C 42 78 32 66 28 48 C 24 30 32 14 50 14 Z', '#e04a4a') +
    P('M50 22 C 62 22 66 32 63 46 C 60 58 54 66 50 72 C 46 66 40 58 37 46 C 34 32 38 22 50 22 Z', '#f2c230', K) +
    LN('M50 12 L50 4', 3.6, '#6b5a22') +
    C(50, 40, 3.4, '#e04a4a', NO)
  );

  ART['훌라후프'] = G(
    /* 훌라후프 — 겹친 둥근 고리 */
    C(50, 54, 30, 'none', ' fill="none" stroke="#e04a8a" stroke-width="7"') +
    C(50, 54, 21, 'none', ' fill="none" stroke="#f2c230" stroke-width="5"') +
    C(50, 54, 13, 'none', ' fill="none" stroke="#4aa8e0" stroke-width="4"')
  );

  ART['지우개'] = G(
    P('M20 46 L62 32 L80 58 L38 72 Z', '#f090a8') +
    P('M62 32 L80 58 L74 60 L56 34 Z', '#dfe6ea') +
    P('M20 46 L30 42 L38 68 L28 71 Z', '#f8c0d0', ' fill="#f8c0d0" stroke="none"')
  );

  ART['필통'] = G(
    /* 지퍼 달린 필통 + 연필 */
    P('M58 18 L66 12 L82 34 L74 40 Z', '#f2c230') +
    P('M66 12 L70 9 L86 31 L82 34 Z', '#f0a0b8') +
    P('M16 46 C 16 40 22 36 30 36 L72 36 C 80 36 86 40 86 46 L86 74 C 86 80 80 84 72 84 L30 84 C 22 84 16 80 16 74 Z', '#4aa8e0') +
    P('M16 54 L86 54', '#000', ' fill="none" stroke="#2e6f9c" stroke-width="3" stroke-linecap="round"') +
    C(66, 54, 4, '#f2c230') +
    P('M74 54 L86 54', '#000', ' fill="none" stroke="#f2c230" stroke-width="3" stroke-linecap="round"')
  );

  ART['도마'] = G(
    /* 나무 도마 — 손잡이 구멍 */
    P('M18 26 C 18 22 22 20 26 20 L74 20 C 80 20 84 24 84 30 L84 76 C 84 82 80 86 74 86 L26 86 C 22 86 18 82 18 78 Z', '#d9b478') +
    P('M26 30 L76 30', '#000', ' fill="none" stroke="#b8905a" stroke-width="2.4" stroke-linecap="round"') +
    C(70, 36, 4.6, '#a8763a') +
    P('M32 50 L64 50', '#000', ' fill="none" stroke="#b8905a" stroke-width="2" stroke-linecap="round"') +
    P('M32 62 L56 62', '#000', ' fill="none" stroke="#b8905a" stroke-width="2" stroke-linecap="round"')
  );

  ART['물감'] = G(
    /* 짜는 물감 튜브 두 개와 붓 */
    RO(40, 56, -8, P('M8 0 L52 0 L52 22 L8 22 Z', '#e04a4a') + P('M52 4 L60 8 L60 14 L52 18 Z', '#c9c9c9', K) + P('M8 4 L2 11 L8 18 Z', '#2e2118')) +
    RO(48, 76, 6, P('M8 0 L52 0 L52 18 L8 18 Z', '#4aa8e0') + P('M52 3 L60 6 L60 12 L52 15 Z', '#c9c9c9', K) + P('M8 3 L2 9 L8 15 Z', '#2e2118')) +
    RO(70, 26, 20, P('M0 0 L6 0 L6 34 L3 40 L0 34 Z', '#d9b478') + P('M0 34 L6 34 L4 42 Z', '#2e2118'))
  );

  ART['계산기'] = G(
    P('M22 10 C 22 6 26 4 30 4 L70 4 C 74 4 78 6 78 10 L78 90 C 78 94 74 96 70 96 L30 96 C 26 96 22 94 22 90 Z', '#4a4f58') +
    P('M30 12 L70 12 L70 28 L30 28 Z', '#9ce0a8', ' stroke="#2e2118" stroke-width="2"') +
    (function () {
      var out = '', i, j;
      for (i = 0; i < 4; i++) {
        for (j = 0; j < 3; j++) {
          out += C(34 + j * 16, 42 + i * 14, 5, '#dfe6ea', ' fill="#dfe6ea" stroke="#2e2118" stroke-width="1.6"');
        }
      }
      return out;
    })()
  );

  ART['호루라기'] = G(
    /* 호루라기 — 둥근 몸통과 목걸이 끈 */
    E(46, 60, 20, 16, '#c9c9c9') +
    P('M64 52 L86 50 L86 62 L64 66 Z', '#c9c9c9') +
    C(46, 60, 6, '#2e2118', NO) +
    LN('M30 48 C 22 34 34 22 48 26', 3, '#e04a4a') +
    P('M64 56 L86 56', '#000', ' fill="none" stroke="#9aa8b0" stroke-width="3"')
  );

  ART['물병'] = G(
    /* 물병 — 뚜껑과 물이 든 투명 병 */
    P('M40 12 L60 12 L60 22 L40 22 Z', '#4aa8e0') +
    P('M40 24 C 30 32 26 44 26 58 L26 84 C 26 90 30 94 36 94 L64 94 C 70 94 74 90 74 84 L74 58 C 74 44 70 32 60 24 Z', '#cfe8f4') +
    P('M28 56 L72 56 L72 86 C 72 90 70 92 66 92 L34 92 C 30 92 28 90 28 86 Z', '#8ecbe8', ' fill="#8ecbe8" stroke="none"') +
    P('M26 60 L32 60 L32 84 L26 84 Z', '#e6f6ff', HL)
  );

  ART['빨대'] = G(
    /* 구부러진 빨대 */
    P('M34 12 C 34 8 40 8 40 12 L40 44 C 40 54 46 60 56 60 L70 60 C 74 60 74 68 70 68 L54 68 C 40 68 32 58 32 46 Z', '#f2c230') +
    P('M34 12 L40 12 L40 44 L34 44 Z', '#ffe08a', ' fill="#ffe08a" stroke="none"') +
    P('M52 60 L52 68', '#000', ' fill="none" stroke="#c9a01c" stroke-width="2" stroke-linecap="round"')
  );

  ART['치약'] = G(
    /* 치약 튜브 */
    RO(50, 52, -14, P('M6 0 L64 0 L64 24 L6 24 Z', '#e6f2f8') + P('M64 0 L74 12 L64 24 Z', '#4aa8e0') +
      P('M6 0 L-4 12 L6 24 Z', '#c9c9c9') +
      P('M20 6 L52 6 L52 18 L20 18 Z', '#4aa8e0', ' fill="#4aa8e0" stroke="none"')) +
    RO(30, 22, -14, P('M0 0 L10 0 L10 6 L0 6 Z', '#4aa8e0') + P('M10 0 L16 3 L10 6 Z', '#fff'))
  );

  ART['단추'] = G(
    C(50, 52, 28, '#4aa8e0') +
    C(50, 52, 21, '#7ac0ec', ' fill="#7ac0ec" stroke="#2e2118" stroke-width="2"') +
    C(41, 43, 4, '#2e2b33', NO) + C(59, 43, 4, '#2e2b33', NO) +
    C(41, 61, 4, '#2e2b33', NO) + C(59, 61, 4, '#2e2b33', NO) +
    LN('M41 43 L59 61', 2, '#2e6f9c') + LN('M59 43 L41 61', 2, '#2e6f9c')
  );

  ART['리치'] = G(
    /* 껍질이 울퉁불퉁한 리치 — 잎 두 장과 짧은 꼭지 */
    LN('M50 12 C 48 22 48 28 50 34', 3.2, '#6b5a22') +
    LEAF(48, 16, -34, '#4f8f42', 0.9) + LEAF(52, 20, 16, '#5aa845', 0.8) +
    C(50, 58, 24, '#c8202e') +
    C(40, 48, 3.4, '#a01522', NO) + C(58, 46, 3, '#a01522', NO) + C(64, 62, 3.2, '#a01522', NO) +
    C(36, 64, 3, '#a01522', NO) + C(50, 72, 3.2, '#a01522', NO) +
    E(41, 48, 6, 4, '#f0888f', HL)
  );

  ART['호두'] = G(
    /* 통 호두 + 깨진 반쪽 */
    C(38, 54, 22, '#b98246') +
    P('M38 33 C 44 44 44 64 38 75', '#000', ' fill="none" stroke="#8a5a28" stroke-width="2.6" stroke-linecap="round"') +
    P('M30 40 C 24 50 24 60 30 68', '#000', ' fill="none" stroke="#8a5a28" stroke-width="2" stroke-linecap="round"') +
    E(32, 46, 5, 3.4, '#e8c79a', HL) +
    P('M68 78 C 62 78 58 68 62 58 C 66 50 76 50 80 58 C 84 68 78 78 68 78 Z', '#c99a5a') +
    P('M64 62 C 68 66 72 66 76 62', '#000', ' fill="none" stroke="#8a5a28" stroke-width="2" stroke-linecap="round"') +
    P('M66 70 C 69 73 72 73 75 70', '#000', ' fill="none" stroke="#8a5a28" stroke-width="2" stroke-linecap="round"')
  );

  ART['도토리'] = G(
    /* 도토리 — 모자 같은 껍질 */
    P('M50 88 C 34 88 26 74 26 60 C 26 50 36 44 50 44 C 64 44 74 50 74 60 C 74 74 66 88 50 88 Z', '#c07a34') +
    P('M50 44 C 32 44 24 36 24 28 C 24 20 36 14 50 14 C 64 14 76 20 76 28 C 76 36 68 44 50 44 Z', '#8a5a28') +
    LN('M50 14 L50 6', 3, '#6b4420') +
    C(44, 24, 2.2, '#b08a5a', NO) + C(56, 22, 2, '#b08a5a', NO) + C(50, 32, 2, '#b08a5a', NO) +
    E(40, 62, 6, 4, '#e8b478', HL)
  );

  ART['구스베리'] = G(
    /* 줄무늬 껍질에 꼬리가 달린 구스베리 */
    LN('M50 12 C 46 20 44 26 44 32', 2.8, '#6b5a22') +
    LEAF(48, 16, -30, '#4f8f42', 0.8) +
    C(50, 56, 24, '#a8cc4a') +
    P('M34 44 C 40 56 40 70 34 80', '#000', ' fill="none" stroke="#8cbf35" stroke-width="2.6" stroke-linecap="round"') +
    P('M50 32 C 56 46 56 68 50 84', '#000', ' fill="none" stroke="#8cbf35" stroke-width="2.6" stroke-linecap="round"') +
    P('M66 44 C 60 56 60 70 66 80', '#000', ' fill="none" stroke="#8cbf35" stroke-width="2.6" stroke-linecap="round"') +
    P('M50 80 L50 88', '#000', ' fill="none" stroke="#6b9430" stroke-width="2.4" stroke-linecap="round"') +
    E(41, 46, 6, 4, '#e6ffa8', HL)
  );

  ART['피스타치오'] = G(
    /* 벌어진 껍질 사이로 연두색 알이 보이는 피스타치오 */
    E(36, 46, 15, 18, '#e2d8b0', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(-18 36 46)"') +
    E(36, 46, 7, 11, '#9ccb4a', ' stroke="#2e2118" stroke-width="2" transform="rotate(-18 36 46)"') +
    E(62, 58, 15, 18, '#e2d8b0', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(22 62 58)"') +
    E(62, 58, 7, 11, '#8cc03f', ' stroke="#2e2118" stroke-width="2" transform="rotate(22 62 58)"') +
    E(48, 78, 13, 15, '#e2d8b0', ' stroke="#2e2118" stroke-width="2.6" transform="rotate(6 48 78)"') +
    E(48, 78, 6, 9, '#9ccb4a', ' stroke="#2e2118" stroke-width="2" transform="rotate(6 48 78)"') +
    P('M26 36 C 30 32 34 34 33 40', '#000', ' fill="none" stroke="#c9bd90" stroke-width="2" stroke-linecap="round"')
  );

  global.WORD_ART = ART;
})(typeof window !== 'undefined' ? window : this);
