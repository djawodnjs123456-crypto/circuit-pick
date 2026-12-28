#!/usr/bin/env python3
"""
CIRCUIT PICK v78 (Patch 1.0.78) · 📡 '카드 뽑기 시작!' 누른 0ms 에 TV/PC 즉시 섞기 시작 검증
================================================================================
가짜 Firebase(tools/fake-firebase · localStorage 로 탭끼리 동기화)로 실제 도장 DB 없이 검증
  - 버전: Patch 1.0.78 · sw circuitpick-v78 · ?v=78 · tour 1.0.78
  A) 카드 뽑기(딜링) 동기화 — 폰이 '카드 뽑기 시작!' 을 누른 0ms 에 섞기(shuffling) 스냅샷을 보내
     PC(수신)가 <50ms 안에 섞기 화면(#shuffle on · riffle 소리 1회)으로 들어가고, 약 760ms 뒤
     딜링(remoteDealFly 320ms)으로 넘어감 · riffle 중복 0 · dealing 스냅샷으로 다시 섞지 않음 · 에코 0
  B) 카드 한 장 뒤집기 — PC의 '같은 DOM 노드'가 그대로 남아 .flipped + .just-flipped (CSS 3D 0.62s) · <50ms
  C) 전체 뒤집기 — 카드마다 ~120ms 간격으로 순서대로 뒤집히고 팡파르 · 에코 0
  D) 처음 입장(옛 스냅샷) — 이미 뒤집힌 카드가 있어도 모션·소리 없이 그 상태만 즉시 표시
  E) 튜토리얼 조용한 가드(window.__cpTourQuiet) — 발행 0 · 수신 무시
  F) 회귀 — 로컬 뽑기/뒤집기 · 주사위/뽑기/피구/타바타 화면 연동 · 콘솔 오류 0 · 실제 Firebase 요청 0

실행:
  python3 tests/verify-v78-sync-shuffle.py
"""
import functools, http.server, mimetypes, os, socketserver, sys, threading, time, json, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
FAKE = os.path.join(WS, "tools", "fake-firebase")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8898
BASE = f"http://127.0.0.1:{PORT}/"
ROOM = "7700"
STATE_PATH = f"dojangs/cp_{ROOM}/state"

results = []
T0 = time.time()


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


def section(t):
    print(f"\n[{time.time() - T0:5.1f}s] " + "=" * 72 + "\n" + t + "\n" + "=" * 72)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


handler = functools.partial(Quiet, directory=ROOT)
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

FB_RE = re.compile(r"firebasejs")
CONSOLE = []
REAL_FB = []


def route_fb(route, request):
    url = request.url
    if "firebase-app-compat" in url:
        route.fulfill(path=os.path.join(FAKE, "fb-app.js"), content_type="application/javascript")
    elif "firebase-database-compat" in url:
        route.fulfill(path=os.path.join(FAKE, "fb-db.js"), content_type="application/javascript")
    else:
        route.fulfill(status=204, body="")


def hook_console(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))

    def on_req(r):
        if re.search(r"firebasedatabase|firebaseio\.com", r.url):
            REAL_FB.append(r.url)
    pg.on("request", on_req)


# 계측(init script) — 이 페이지의 가짜 DB 쓰기 시각 · 클릭 시각 · 폰의 grid phase 기록
TELEM = r"""
(function () {
  if (window.__cpInstalled) return;
  window.__cpInstalled = true;
  window.__fbWrites = 0;
  window.__fbWriteLog = [];
  window.__fbLastWriteAt = 0;
  window.__lastClickAt = 0;
  window.__phonePhaseLog = [];
  try {
    var orig = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) {
      var r = orig.apply(this, arguments);
      if (k === '__fakefb_tree_v1') {
        window.__fbWrites++;
        window.__fbLastWriteAt = Date.now();
        window.__fbWriteLog.push(window.__fbLastWriteAt);
      }
      return r;
    };
  } catch (e) {}
  window.addEventListener('click', function () { window.__lastClickAt = Date.now(); }, true);
  function goPhase() {
    var g = document.getElementById('grid');
    if (!g) { setTimeout(goPhase, 50); return; }
    new MutationObserver(function () {
      window.__phonePhaseLog.push({ t: Date.now(), ph: g.dataset.phase || '' });
    }).observe(g, { attributes: true, attributeFilter: ['data-phase'] });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', goPhase);
  else goPhase();
})();
"""

# PC 쪽 카드 DOM 변화 관찰 + 애니메이션 프레임 샘플러
OBS_JS = r"""
() => {
  if (window.__cpObsInstalled) return true;
  window.__cpObsInstalled = true;
  window.__obsEv = [];
  window.__obsSamples = [];
  window.__pcFlipAt = {};
  window.__pcCardsAddedAt = 0;
  var stage = document.getElementById('stage');
  var mo = new MutationObserver(function (muts) {
    var t = Date.now();
    muts.forEach(function (m) {
      if (m.type === 'attributes') {
        var el = m.target;
        if (el.id === 'grid') {
          window.__obsEv.push({ t: t, k: 'grid-attr', attr: m.attributeName, val: el.dataset.phase || '' });
        } else if (el.id === 'shuffle') {
          window.__obsEv.push({ t: t, k: 'shuffle', cls: el.className });
        } else if (el.classList && el.classList.contains('card')) {
          window.__obsEv.push({
            t: t, k: 'card-attr', i: Number(el.dataset.i), attr: m.attributeName,
            cls: el.className, sttr: el.style.transform || '', sttrn: el.style.transition || ''
          });
          if (m.attributeName === 'class' && el.classList.contains('flipped')) {
            var i = el.dataset.i;
            if (window.__pcFlipAt[i] == null) window.__pcFlipAt[i] = t;
          }
        }
      } else if (m.type === 'childList') {
        var add = 0, rem = 0;
        if (m.addedNodes) m.addedNodes.forEach(function (n) { if (n.nodeType === 1 && n.classList.contains('card')) add++; });
        if (m.removedNodes) m.removedNodes.forEach(function (n) { if (n.nodeType === 1 && n.classList.contains('card')) rem++; });
        if (add || rem) {
          window.__obsEv.push({ t: t, k: 'grid-kids', add: add, rem: rem, total: document.querySelectorAll('#grid .card').length });
          if (add && !window.__pcCardsAddedAt) window.__pcCardsAddedAt = t;
        }
      }
    });
  });
  mo.observe(stage, { attributes: true, attributeFilter: ['class', 'style', 'data-phase'], subtree: true, childList: true });
  window.__cpReset = function () {
    window.__obsEv = []; window.__obsSamples = []; window.__pcFlipAt = {}; window.__pcCardsAddedAt = 0;
  };
  window.__cpFrames = function (ms) {
    ms = ms || 2500;
    window.__obsSamples = [];
    var t0 = performance.now();
    function tick() {
      var grid = document.getElementById('grid');
      var cards = grid ? Array.prototype.slice.call(grid.querySelectorAll('.card')) : [];
      var shf = document.getElementById('shuffle');
      window.__obsSamples.push({
        t: Date.now(),
        ph: grid ? (grid.dataset.phase || '') : '',
        sh: shf ? shf.className : '',
        c: cards.map(function (n) {
          var ci = n.querySelector('.ci');
          return {
            fl: n.classList.contains('flipped'),
            jf: n.classList.contains('just-flipped'),
            tr: getComputedStyle(n).transform,
            ctr: ci ? getComputedStyle(ci).transform : '',
            sttr: n.style.transform || '',
            sttrn: n.style.transition || '',
            op: n.style.opacity || ''
          };
        })
      });
      if (performance.now() - t0 < ms) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  };
  return true;
}
"""

SFX_HOOK = r"""
() => {
  if (window.__sfxHooked) return;
  window.__sfxHooked = true;
  window.__sfx = [];
  ['riffle','dealTick','dealCard','flip','fanfare','reroll','diceRoll','diceLand','diceResult',
   'drawTear','drawPrize','dodgeDeal','dodgeFlip','dodgeBurn','dodgeStart','dodgeEnd',
   'matchStart','matchPause','matchEnd','tabataReady','tabataTick','tabataWork','tabataStop','tabataRest','tabataFinish','tap']
    .forEach(function (k) {
      var orig = Sfx[k];
      if (typeof orig !== 'function') return;
      Sfx[k] = function () {
        var args = Array.prototype.slice.call(arguments).map(function (x) { return (typeof x === 'object' || x === undefined) ? null : x; });
        window.__sfx.push({ k: k, a: args, t: Date.now() });
        return orig.apply(Sfx, arguments);
      };
    });
  window.__sfxClear = function () { window.__sfx = []; };
}
"""


def hook_sfx(pg):
    pg.evaluate(SFX_HOOK)


def install_obs(pg):
    pg.evaluate(OBS_JS)


def st(pg):
    return pg.evaluate("""() => {
      const s = window.CircuitPickTest.state();
      const grid = document.getElementById('grid');
      const cards = grid ? [...grid.querySelectorAll('.card')] : [];
      return {
        view: s.view, mode: s.mode, tool: s.tool,
        cards: (s.cards || []).map(c => ({ id: c.id, flipped: c.flipped })),
        sync: s.sync, dice: s.dice,
        dom: cards.map(n => ({
          i: Number(n.dataset.i), cls: n.className,
          sttr: n.style.transform || '', sttrn: n.style.transition || '',
          ctr: getComputedStyle(n.querySelector('.ci') || n).transform,
          trc: getComputedStyle(n).transform,
          label: n.getAttribute('aria-label') || ''
        })),
        gridPhase: grid ? (grid.dataset.phase || '') : '',
        flipAllTxt: (document.getElementById('flipAllBtn') || {}).textContent || '',
        flipAllDis: !!(document.getElementById('flipAllBtn') || {}).disabled,
        fbWrites: window.__fbWrites || 0,
        fbWriteLog: (window.__fbWriteLog || []).slice(),
        fbLastWriteAt: window.__fbLastWriteAt || 0,
        lastClickAt: window.__lastClickAt || 0,
        phaseLog: (window.__phonePhaseLog || []).slice(),
        obsEv: (window.__obsEv || []).slice(),
        samples: (window.__obsSamples || []).slice(),
        pcCardsAddedAt: window.__pcCardsAddedAt || 0,
        pcFlipAt: window.__pcFlipAt || {},
        sfx: (window.__sfx || []).map(e => e.k),
        sfxEv: (window.__sfx || []).slice(),
        nodesSame: null
      };
    }""")


def cards_of(pg):
    return [(c["id"], c["flipped"]) for c in st(pg)["cards"]]


def reset_writes(pg):
    pg.evaluate("() => { window.__fbWrites = 0; window.__fbWriteLog = []; window.__fbLastWriteAt = 0; window.__lastClickAt = 0; }")


def distinct(vals):
    out = []
    for v in vals:
        if v not in out:
            out.append(v)
    return out


def is_intermediate_matrix(v):
    """초기/최종 행렬이 아닌 '중간값' 행렬인지 (회전 중이면 matrix3d 의 성분이 0/±1 이 아닌 값이 있다)"""
    if not v or v == "none":
        return False
    m = re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", v)
    if len(m) < 6:
        return False
    vals = [float(x) for x in m]
    # 정수 0, ±1 로만 이뤄진 행렬이면 시작/끝 상태 — 그 외 소수 성분이 있으면 회전/변형 '중간' 프레임
    return any(abs(x - round(x)) > 1e-4 for x in vals)


def has_translate_matrix(v):
    """computed transform 이 translate/scale 로 '중간' 위치에 있는지"""
    if not v or v == "none":
        return False
    m = re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", v)
    if len(m) < 6:
        return False
    vals = [float(x) for x in m]
    if v.startswith("matrix3d"):
        # matrix3d(m11,m12,m13,m14, m21,m22,m23,m24, m31.., m41,m42,m43,m44) — 이동은 12,13,14 인덱스(0-based)
        tx, ty = vals[12], vals[13]
        sx = vals[0]
        sy = vals[5]
        return abs(tx) > 0.5 or abs(ty) > 0.5 or abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01
    tx, ty, sx, sy = vals[4], vals[5], vals[0], vals[3]
    return abs(tx) > 0.5 or abs(ty) > 0.5 or abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="ko-KR")

    section("0. 준비 — 버전 · 가짜 Firebase(실제 DB 0건) · 폰↔PC 연결")

    boot = ctx.new_page()
    boot.route(FB_RE, route_fb)
    boot.goto(BASE, wait_until="domcontentloaded")
    boot.evaluate("() => { try { localStorage.clear(); } catch (e) {} }")
    boot.close()

    phone = ctx.new_page()
    phone.set_viewport_size({"width": 390, "height": 844})
    phone.add_init_script("try { localStorage.setItem('cp_sync_sender_v1', 'dphoneaaa1111'); } catch (e) {}")
    phone.add_init_script(TELEM)
    hook_console(phone, "phone")
    phone.route(FB_RE, route_fb)
    phone.goto(BASE, wait_until="load")
    phone.wait_for_function("() => window.CircuitPickTest", timeout=20000)
    hook_sfx(phone)

    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.78 배지", "Patch 1.0.78" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("index.html 스크립트 ?v=78 ×6 (core·app·tour)", all(f"{n}.js?v=78" in " ".join(scripts) for n in ["word-art", "core", "sfx", "bgm", "app", "tour"]), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js CACHE circuitpick-v78 · ?v=78 ×6", "const CACHE = 'circuitpick-v78';" in swtxt and swtxt.count("?v=78") == 6 and "circuitpick-v77" not in swtxt)
    tourtxt = phone.evaluate("() => fetch('tour.js').then(r => r.text())")
    check("tour.js VERSION 1.0.78", "var VERSION = '1.0.78';" in tourtxt)
    appjs = phone.evaluate("() => fetch('js/app.js').then(r => r.text())")
    check("app.js v78 수정 반영(0ms 셔플 발행 · remoteSfxShuffle · drawPhase shuffling 수신 · v77 유지)",
          all(k in appjs for k in ["function remoteDealFly", "Patch 1.0.78", "function remoteSfxShuffle", "drawPhase === 'shuffling'", "if (!silent) publishNow(); else publishSoon();"]))
    corejs = phone.evaluate("() => fetch('js/core.js').then(r => r.text())")
    check("core.js v78 drawPhase 정규화", all(k in corejs for k in ["drawPhase: drawPhase", "src.drawPhase === 'shuffling'", "drawPhase: raw.drawPhase"]))

    # 폰 연결
    phone.click("#syncBtn")
    phone.wait_for_timeout(200)
    phone.fill("#syncRoom", ROOM)
    phone.click("#syncConnect")
    phone.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=20000)
    if phone.is_visible("#syncModal.show"):
        phone.click("#syncClose")
        phone.wait_for_timeout(150)

    # PC — 자동 연결(저장된 방) 또는 수동 연결
    pc = ctx.new_page()
    pc.set_viewport_size({"width": 1280, "height": 720})
    pc.add_init_script("try { localStorage.setItem('cp_sync_sender_v1', 'dpcbbbbbb2222'); } catch (e) {}")
    pc.add_init_script(TELEM)
    hook_console(pc, "pc")
    pc.route(FB_RE, route_fb)
    pc.goto(BASE, wait_until="load")
    pc.wait_for_function("() => window.CircuitPickTest", timeout=20000)
    pc.wait_for_timeout(800)
    if not pc.evaluate("() => CircuitPickTest.state().sync.connected === true"):
        pc.click("#syncBtn")
        pc.wait_for_timeout(200)
        pc.fill("#syncRoom", ROOM)
        pc.click("#syncConnect")
    pc.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=20000)
    if pc.is_visible("#syncModal.show"):
        pc.click("#syncClose")
        pc.wait_for_timeout(150)
    hook_sfx(pc)
    install_obs(pc)
    pc.wait_for_timeout(600)

    sp, sc = st(phone), st(pc)
    check("폰·PC 같은 방(" + ROOM + ") 연결", sp["sync"]["connected"] and sc["sync"]["connected"] and sp["sync"]["room"] == ROOM)
    check("서로 다른 기기 번호(senderId)", sp["sync"]["senderId"] != sc["sync"]["senderId"], f"{sp['sync']['senderId']} / {sc['sync']['senderId']}")
    check("폰·PC 둘 다 view home 에서 시작", sp["view"] == "home" and sc["view"] == "home", f"{sp['view']} / {sc['view']}")
    check("PC 첫 연결 발행 0 (에코 없음)", sc["fbWrites"] == 0, f"pc writes={sc['fbWrites']}")
    reset_writes(phone); reset_writes(pc)

    section("A. 카드 뽑기 — 클릭 0ms 발행 · PC <50ms 안에 shuffling · 760ms 뒤 딜링 날아오기 · 중복 0")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    phone.wait_for_function("() => CircuitPickTest.state().view === 'play'")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'play'", timeout=8000)
    phone.wait_for_timeout(350)
    check("폰이 서킷 진입 → PC play 따라옴", st(pc)["view"] == "play")

    reset_writes(phone); reset_writes(pc)
    pc.evaluate("() => { window.__cpReset(); window.__sfxClear && window.__sfxClear(); window.__cpFrames(3600); }")
    phone.evaluate("() => { window.__phonePhaseLog = []; }")
    phone.click("#startBtn")

    # 폰: 누른 즉시 shuffling → 0ms 발행 / PC: 바로 shuffling 들어오는지 관찰
    phone.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt'", timeout=8000)
    pc.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt'", timeout=8000)
    phone.wait_for_timeout(150)
    pc.wait_for_timeout(1000)

    sp, sc = st(phone), st(pc)
    n = len(sp["cards"])
    check("폰 카드 뽑힘 (기본 4장 · 전부 뒷면)", n == 4 and all(not f for _, f in cards_of(phone)), str(cards_of(phone)))
    check("PC도 같은 카드 순서·장수로 도착", cards_of(pc) == cards_of(phone), f"pc={cards_of(pc)} phone={cards_of(phone)}")

    click_at = sp["lastClickAt"]
    writes = sorted(t for t in sp["fbWriteLog"] if t >= click_at)
    first_write = writes[0] if writes else 0
    shuf_ev = [e for e in sp["phaseLog"] if e["ph"] == "shuffling"]
    deal_ev = [e for e in sp["phaseLog"] if e["ph"] == "dealing"]
    phone_shuf_at = shuf_ev[0]["t"] if shuf_ev else 0
    phone_dealing_at = deal_ev[0]["t"] if deal_ev else 0
    check("폰: '카드 뽑기 시작!' 클릭 → 첫 발행(섞기 스냅샷) <50ms (0ms 즉시 publishNow)",
          bool(first_write) and 0 <= (first_write - click_at) < 50, f"click={click_at} write={first_write} diff={first_write - click_at if first_write else 'n/a'}")
    check("폰: 클릭 → 0.76초 셔플 뒤 phase 'dealing' 진입", bool(deal_ev) and 600 <= (phone_dealing_at - click_at) <= 1100,
          f"dealingAt-click={phone_dealing_at - click_at if deal_ev else 'n/a'}ms")
    check("폰: 발행 2회 — 섞기(0ms) + 딜링 시작(760ms), 딜링 끝 중복 발행 없음",
          len(writes) == 2 and abs(writes[1] - phone_dealing_at) <= 30,
          f"writes={writes} click={click_at} dealingAt={phone_dealing_at}")

    pc_shuf_ev = [e for e in sc["obsEv"] if e["k"] == "grid-attr" and e["attr"] == "data-phase" and e["val"] == "shuffling"]
    pc_deal_ev = [e for e in sc["obsEv"] if e["k"] == "grid-attr" and e["attr"] == "data-phase" and e["val"] == "dealing"]
    pc_shuf_at = pc_shuf_ev[0]["t"] if pc_shuf_ev else 0
    pc_dealing_at = pc_deal_ev[0]["t"] if pc_deal_ev else 0
    check("PC: 모의 스냅샷 쓰기 → shuffling 진입 <50ms (누른 순간 바로 — 760ms 기다리지 않음)",
          0 <= (pc_shuf_at - first_write) < 50 if pc_shuf_at and first_write else False,
          f"write={first_write} pcShuf={pc_shuf_at} diff={pc_shuf_at - first_write if pc_shuf_at and first_write else 'n/a'}")
    check("PC: 클릭 → shuffling 진입 <100ms (예전 ~820ms 지연 해소)",
          0 <= (pc_shuf_at - click_at) < 100 if pc_shuf_at and click_at else False,
          f"click={click_at} pcShuf={pc_shuf_at} diff={pc_shuf_at - click_at if pc_shuf_at and click_at else 'n/a'}")
    print(f"   · 지표(뽑기 시작): 클릭→폰 발행 {first_write - click_at if first_write else 'n/a'}ms · 발행→PC shuffling {pc_shuf_at - first_write if pc_shuf_at and first_write else 'n/a'}ms · 클릭→PC shuffling {pc_shuf_at - click_at if pc_shuf_at and click_at else 'n/a'}ms")

    check("PC: 'shuffling' 진입은 딱 1번 (760ms 뒤 dealing 스냅샷으로 다시 섞지 않음)", len(pc_shuf_ev) == 1, f"{len(pc_shuf_ev)}회")
    check("PC: shuffling → dealing 약 760ms 뒤 (700~1050ms)",
          700 <= (pc_dealing_at - pc_shuf_at) <= 1050 if pc_dealing_at and pc_shuf_at else False,
          f"{pc_dealing_at - pc_shuf_at if pc_dealing_at and pc_shuf_at else 'n/a'}ms")
    adds = [e for e in sc["obsEv"] if e["k"] == "grid-kids" and e["add"] > 0]
    check("PC: 카드 DOM 생성은 딜링 때 1번뿐 (섞기 중 빈 그리드 → dealing 에 4장, 중복 재생성 0)",
          len(adds) == 1 and adds[0]["add"] == n, f"adds={[(e['add'], e['rem']) for e in adds]}")

    samples = sc["samples"]
    shuf_frames = [s for s in samples if s["ph"] == "shuffling"]
    shuf_on_frames = [s for s in shuf_frames if "on" in (s["sh"] or "").split()]
    check("PC: 섞기 단계(shuffling) 프레임 관찰 · 그동안 섞기 덱 오버레이(#shuffle.on) 표시",
          len(shuf_frames) >= 5 and len(shuf_on_frames) >= 5, f"shufFrames={len(shuf_frames)} shuffleOn={len(shuf_on_frames)}")
    fly_conf = [s for s in samples if any("transform 320ms" in (c["sttrn"] or "") for c in s["c"])]
    moved = [s for s in samples if any(has_translate_matrix(c["tr"]) for c in s["c"])]
    trans_vals = distinct([c["tr"] for s in samples for c in s["c"]])
    mid_vals = [v for v in trans_vals if has_translate_matrix(v)]
    check("PC: 딜링 날아오기 transition 'transform 320ms' 설정 프레임 관찰", len(fly_conf) >= 3, f"{len(fly_conf)} frames")
    check("PC: 카드가 덱 중앙에서 날아오는 중간 위치 프레임 관찰 (transform 변화 ≥3단계)",
          len(moved) >= 3 and len(mid_vals) >= 3, f"movedFrames={len(moved)} midVals={len(mid_vals)}")
    check("PC: 딜링 끝나면 phase dealt · 카드 인라인 transform 정리", sc["gridPhase"] == "dealt" and all(c["sttr"] == "" for c in sc["dom"]),
          f"phase={sc['gridPhase']} sttr={[c['sttr'] for c in sc['dom']][:2]}")

    sfx_ev = sc["sfxEv"]
    names = [e["k"] for e in sfx_ev]
    riffles = [e["t"] for e in sfx_ev if e["k"] == "riffle"]
    check("PC: riffle 소리 정확히 1회 (섞기 시작 때 · dealing 때 중복 없음)", names.count("riffle") == 1, str(names))
    check("PC: riffle 소리가 shuffling 진입과 같은 박자 (<100ms)",
          bool(riffles) and -100 <= (riffles[0] - pc_shuf_at) < 100 if riffles and pc_shuf_at else False,
          f"riffle={riffles[:1]} pcShuf={pc_shuf_at}")
    deal_ticks = [e["t"] for e in sfx_ev if e["k"] == "dealCard"]
    check("PC: 카드 놓는 소리 dealCard×N 이 dealing 이후 (섞기 중에는 0)", names.count("dealCard") == n and bool(deal_ticks) and all(t >= pc_dealing_at - 5 for t in deal_ticks),
          f"names={names}")
    check("PC: 수신 중 방으로 재발행 0 (에코 없음)", sc["fbWrites"] == 0, f"pc writes={sc['fbWrites']}")
    check("폰: 로컬 뽑기 정상 — phase dealt · 모두 뒷면 유지", sp["gridPhase"] == "dealt" and cards_of(phone) == cards_of(pc))

    section("B. 카드 한 장 뒤집기 — 같은 DOM 노드 유지 · .flipped+.just-flipped · 3D 뒤집기 transition · <50ms")
    pc.evaluate("""() => {
      window.__cpReset();
      window.__sfxClear && window.__sfxClear();
      window.__node0 = document.querySelector('#grid .card[data-i="0"]');
      window.__ci0 = window.__node0 ? window.__node0.querySelector('.ci') : null;
      window.__ci0_before = window.__ci0 ? getComputedStyle(window.__ci0).transform : '';
      window.__ci0_tr = window.__ci0 ? getComputedStyle(window.__ci0).transition : '';
      window.__cpFrames(1800);
    }""")
    reset_writes(phone); reset_writes(pc)
    phone.click(".card[data-i='0']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[0] && CircuitPickTest.state().cards[0].flipped === true", timeout=5000)
    phone.wait_for_timeout(700)
    pc.wait_for_timeout(500)

    sp, sc = st(phone), st(pc)
    flip_click = sp["lastClickAt"]
    flip_write = next((t for t in sp["fbWriteLog"] if t >= flip_click), 0)
    pc_flip_at = sc["pcFlipAt"].get("0", 0)
    check("폰: 카드 0 뒤집힘", cards_of(phone)[0] == (cards_of(phone)[0][0], True))
    check("폰: 클릭 즉시 방으로 발행 (120ms 디바운스 제거 — 클릭→쓰기 <50ms)",
          flip_click and flip_write and (flip_write - flip_click) < 50, f"click={flip_click} write={flip_write} diff={flip_write - flip_click if flip_write else 'n/a'}")
    check("PC: 모의 스냅샷 쓰기 → flipped 클래스 적용 <50ms", 0 <= (pc_flip_at - flip_write) < 50, f"{pc_flip_at - flip_write if pc_flip_at and flip_write else 'n/a'}ms")
    check("PC: 클릭 → 반영 전체 지연 <100ms", 0 <= (pc_flip_at - flip_click) < 100, f"{pc_flip_at - flip_click if pc_flip_at and flip_click else 'n/a'}ms")
    print(f"   · 지표(한 장 뒤집기): 클릭→발행 {flip_write - flip_click if flip_write and flip_click else 'n/a'}ms · 발행→PC flipped {pc_flip_at - flip_write if pc_flip_at and flip_write else 'n/a'}ms · 클릭→PC flipped {pc_flip_at - flip_click if pc_flip_at and flip_click else 'n/a'}ms")

    ident = pc.evaluate("""() => ({
      sameNode: window.__node0 === document.querySelector('#grid .card[data-i="0"]'),
      connected: !!(window.__node0 && window.__node0.isConnected),
      sameCi: window.__ci0 === document.querySelector('#grid .card[data-i="0"] .ci'),
      hasFlipped: window.__node0 ? window.__node0.classList.contains('flipped') : false,
      hasJustNow: window.__node0 ? window.__node0.classList.contains('just-flipped') : true,
      aria: window.__node0 ? window.__node0.getAttribute('aria-label') : '',
      ci_transition: window.__ci0 ? getComputedStyle(window.__ci0).transition : '',
      ci_before: window.__ci0_before || '',
      ci_after: window.__ci0 ? getComputedStyle(window.__ci0).transform : ''
    })""")
    check("PC: '같은 DOM 노드' 그대로 (재생성 아님 — sameNode)", ident["sameNode"] and ident["connected"] and ident["sameCi"], str(ident))
    check("PC: .flipped 붙음 · .just-flipped 는 420ms 뒤 제거됨", ident["hasFlipped"] and not ident["hasJustNow"], str(ident))
    jf_ev = [e for e in sc["obsEv"] if e["k"] == "card-attr" and e["i"] == 0 and e["attr"] == "class" and "just-flipped" in (e["cls"] or "")]
    check("PC: .just-flipped(pop) 가 실제로 붙는 순간 관찰됨", len(jf_ev) >= 1, f"{len(jf_ev)} events")

    ci_tr_vals = distinct([s["c"][0]["ctr"] for s in sc["samples"] if s["c"]])
    ci_mid = [v for v in ci_tr_vals if is_intermediate_matrix(v)]
    check("PC: .ci 3D 뒤집기 CSS transition 설정 (.62s transform)", "transform" in ident["ci_transition"] and "0.62s" in ident["ci_transition"], ident["ci_transition"])
    check("PC: .ci rotateY 가 중간 프레임 ≥3개를 그리며 돈다 (순간이동 아님)", len(ci_mid) >= 3 and ident["ci_before"] != ident["ci_after"],
          f"distinct={len(ci_tr_vals)} mid={len(ci_mid)} before={ident['ci_before'][:40]} after={ident['ci_after'][:40]}")
    print(f"   · 지표(3D 뒤집기): .ci transform 샘플 {len(ci_tr_vals)}종(중간 프레임 {len(ci_mid)}종) · just-flipped 프레임 {len([s for s in sc['samples'] if s['c'] and s['c'][0]['jf']])}개 · .ci transition '{ident['ci_transition']}'")
    jf_frame = [s for s in sc["samples"] if s["c"] and s["c"][0]["jf"]]
    check("PC: 뒤집는 동안 카드에 just-flipped(pop) 프레임 관찰", len(jf_frame) >= 1, f"{len(jf_frame)} frames")
    names = sc["sfx"]
    check("PC: 뒤집기 소리 flip 1회", names.count("flip") == 1, str(names))
    check("PC: 뒤집은 뒤 하단 버튼 갱신 ('전체 뒤집기 (3)')", "(3)" in sc["flipAllTxt"] or "전체 뒤집기" in sc["flipAllTxt"], sc["flipAllTxt"])
    check("PC: 반영 중 재발행 0 (에코 없음)", sc["fbWrites"] == 0, f"pc writes={sc['fbWrites']}")

    section("C. 전체 뒤집기 — 남은 카드마다 ~120ms 간격으로 같은 노드가 순서대로 · 팡파르 · 에코 0")
    pc.evaluate("""() => {
      window.__cpReset();
      window.__sfxClear && window.__sfxClear();
      window.__allNodes = [...document.querySelectorAll('#grid .card')];
      window.__cpFrames(2200);
    }""")
    reset_writes(phone); reset_writes(pc)
    phone.click("#flipAllBtn")
    pc.wait_for_function("() => CircuitPickTest.state().cards.length && CircuitPickTest.state().cards.every(c => c.flipped)", timeout=8000)
    pc.wait_for_timeout(1400)
    phone.wait_for_timeout(200)

    sp, sc = st(phone), st(pc)
    check("폰·PC 모두 모든 카드 앞면", all(f for _, f in cards_of(phone)) and all(f for _, f in cards_of(pc)), f"phone={cards_of(phone)} pc={cards_of(pc)}")
    same_all = pc.evaluate("() => window.__allNodes.map((n, i) => n === document.querySelector('#grid .card[data-i=\"' + i + '\"]') && n.isConnected)")
    check("PC: 전체 뒤집기도 카드 노드 전부 그대로 (재생성 0)", all(same_all) and len(same_all) == 4, str(same_all))

    flips = sorted(int(k) for k, v in sc["pcFlipAt"].items() if v)
    t_flips = [sc["pcFlipAt"][k] for k in sc["pcFlipAt"]]
    # 이미 B에서 카드 0 이 뒤집혀 있었으므로 새로 뒤집힌 카드 = 3장
    new_flip_times = sorted(sc["pcFlipAt"][str(i)] for i in (1, 2, 3) if str(i) in sc["pcFlipAt"])
    check("PC: 남은 카드 3장이 각각 순간에 뒤집힘 (한꺼번에 X)", all(str(i) in sc["pcFlipAt"] for i in (1, 2, 3)), str(sc["pcFlipAt"]))
    spread = (new_flip_times[-1] - new_flip_times[0]) if len(new_flip_times) == 3 else 0
    gaps = [new_flip_times[i + 1] - new_flip_times[i] for i in range(len(new_flip_times) - 1)]
    check("PC: 카드 사이 ~120ms 간격 (전체 200~400ms 사이에 순서대로)", 150 <= spread <= 450 and all(70 <= g for g in gaps), f"spread={spread}ms gaps={gaps}")
    print(f"   · 지표(전체 뒤집기): PC 카드별 뒤집힘 시각 간격 {gaps}ms (전체 {spread}ms) · 3D 중간프레임 카드 {sum(1 for i in (1,2,3) if len([v for v in distinct([s['c'][i]['ctr'] for s in sc['samples'] if len(s['c']) > i]) if is_intermediate_matrix(v)]) >= 2)}/3")

    multi_mid = 0
    for i in (1, 2, 3):
        vals = distinct([s["c"][i]["ctr"] for s in sc["samples"] if len(s["c"]) > i])
        mid = [v for v in vals if is_intermediate_matrix(v)]
        if len(mid) >= 2:
            multi_mid += 1
    check("PC: 전체 뒤집기 카드들도 3D 뒤집기 중간 프레임 그리며 돎 (≥2장 확인)", multi_mid >= 2, f"{multi_mid}/3 cards")
    names = sc["sfx"]
    check("PC: flip 소리 3회 (남은 카드 수만큼)", names.count("flip") == 3, str(names))
    check("PC: 전체 뒤집기 팡파르 fanfare", "fanfare" in names, str(names))
    check("PC: 전체 뒤집기 후 하단 버튼 '✨ 모두 뒤집힘' · 비활성", "모두 뒤집힘" in sc["flipAllTxt"] and sc["flipAllDis"] is True, f"{sc['flipAllTxt']} dis={sc['flipAllDis']}")
    check("PC: 전체 뒤집기 동안 재발행 0 (에코 루프 없음)", sc["fbWrites"] == 0, f"pc writes={sc['fbWrites']}")
    check("폰: 전체 뒤집기 뒤에도 그대로 유지(되돌림 없음)", all(f for _, f in cards_of(phone)) and st(phone)["gridPhase"] == "dealt")

    section("D. 새로 뽑기 → 일부만 뒤집힌 상태에서 '처음 입장(옛 스냅샷)' — 모션·소리 없이 즉시 표시")
    reset_writes(phone); reset_writes(pc)
    prev_ids = [i for i, _ in cards_of(pc)]
    phone.click("#startBtn")
    phone.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt'", timeout=8000)
    pc.wait_for_function("(prev) => { const c = CircuitPickTest.state().cards; return c.length && c.map(x => x.id).join('|') !== prev && document.getElementById('grid').dataset.phase === 'dealt'; }", arg="|".join(prev_ids), timeout=8000)
    phone.wait_for_timeout(150)
    phone.click(".card[data-i='1']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[1] && CircuitPickTest.state().cards[1].flipped === true", timeout=5000)
    phone.wait_for_timeout(400)
    new_cards = cards_of(phone)
    check("새 덱에서 폰이 1번 카드만 뒤집음 → PC도 같은 상태", cards_of(pc) == new_cards and [f for _, f in new_cards] == [False, True, False, False], str(new_cards))

    # 공유 localStorage의 저장된 방을 잠깐 off 로 → 새 기기(pc2)가 자동 연결하지 않고 수동 연결하게
    phone.evaluate("() => { try { const o = JSON.parse(localStorage.getItem('cp_sync_room_v1') || '{}'); o.on = false; localStorage.setItem('cp_sync_room_v1', JSON.stringify(o)); } catch (e) {} }")
    pc2 = ctx.new_page()
    pc2.set_viewport_size({"width": 1280, "height": 720})
    pc2.add_init_script("try { localStorage.setItem('cp_sync_sender_v1', 'dpc2cccc3333'); } catch (e) {}")
    pc2.add_init_script(TELEM)
    hook_console(pc2, "pc2")
    pc2.route(FB_RE, route_fb)
    pc2.goto(BASE, wait_until="load")
    pc2.wait_for_function("() => window.CircuitPickTest", timeout=20000)
    pc2.wait_for_timeout(500)
    check("pc2: 자동 연결 안 됨(방 off 저장)", pc2.evaluate("() => CircuitPickTest.state().sync.connected === false"))
    hook_sfx(pc2)
    install_obs(pc2)
    pc2.evaluate("() => { window.__cpReset(); window.__cpFrames(1600); }")
    reset_writes(pc2)
    pc2.click("#syncBtn")
    pc2.wait_for_timeout(200)
    pc2.fill("#syncRoom", ROOM)
    pc2.click("#syncConnect")
    pc2.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=20000)
    if pc2.is_visible("#syncModal.show"):
        pc2.click("#syncClose")
    pc2.wait_for_timeout(700)
    sc2 = st(pc2)
    check("pc2: 첫 스냅샷대로 view play · 카드 4장(1번만 앞면) 그대로 표시", sc2["view"] == "play" and cards_of(pc2) == new_cards, f"{sc2['view']} {cards_of(pc2)}")
    check("pc2: 첫 입장 소리 0 (riffle·dealCard·flip 없음)", len(sc2["sfx"]) == 0, str(sc2["sfx"]))
    jf2 = [e for e in sc2["obsEv"] if e["k"] == "card-attr" and "just-flipped" in (e["cls"] or "")]
    check("pc2: just-flipped(뒤집기 모션) 0 · 인라인 딜링 transform 0", len(jf2) == 0 and all(c["sttr"] == "" for c in sc2["dom"]), f"jf={len(jf2)} sttr={[c['sttr'] for c in sc2['dom']]}")
    ph2 = [s["ph"] for s in sc2["samples"]]
    check("pc2: dealing 단계 없음 (딜링 모션 없이 dealt 로 바로 표시)", "dealing" not in ph2 and sc2["gridPhase"] == "dealt", str(distinct(ph2)))
    check("pc2: 첫 입장에서 방으로 재발행 0", sc2["fbWrites"] == 0, f"writes={sc2['fbWrites']}")

    section("E. 튜토리얼 조용한 가드 — window.__cpTourQuiet (발행 0 · 수신 무시)")
    phone.evaluate("() => { window.__cpTourQuiet = true; window.__fbWriteLog = []; }")
    before_pc = cards_of(pc)
    phone.click(".card[data-i='0']")   # 로컬에선 뒤집히지만 조용히
    phone.wait_for_timeout(500)
    sp = st(phone)
    check("폰: 조용한 중에도 로컬 뒤집기 자체는 동작", cards_of(phone)[0][1] is True)
    check("폰: __cpTourQuiet 중 방으로 발행 0", len([t for t in sp["fbWriteLog"]]) == 0, str(sp["fbWriteLog"]))
    check("PC: 튜토리얼 중 폰 조작이 TV에 안 옴", cards_of(pc) == before_pc and cards_of(pc)[0][1] is False, str(cards_of(pc)))
    phone.evaluate("() => { window.__cpTourQuiet = false; }")
    # 이제 정상 발행 → PC 따라옴
    phone.click(".card[data-i='2']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[0] && CircuitPickTest.state().cards[0].flipped && CircuitPickTest.state().cards[2].flipped", timeout=5000)
    check("조용한 모드 해제 뒤 다음 조작으로 PC가 최신 상태로 따라옴", cards_of(pc) == cards_of(phone), f"{cards_of(pc)} vs {cards_of(phone)}")

    # PC 쪽 조용한 가드: PC가 __cpTourQuiet 이면 원격 반영을 무시
    pc.evaluate("() => { window.__cpTourQuiet = true; }")
    phone.click(".card[data-i='3']")
    phone.wait_for_timeout(400)
    check("PC: __cpTourQuiet 이면 원격 스냅샷을 무시(카드 3 그대로 뒷면)", cards_of(pc)[3][1] is False, str(cards_of(pc)))
    pc.evaluate("() => { window.__cpTourQuiet = false; }")
    phone.click("#startBtn")
    pc.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt' && CircuitPickTest.state().cards.length > 0 && CircuitPickTest.state().cards.every(c => !c.flipped)", timeout=8000)
    phone.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt'", timeout=8000)
    phone.wait_for_timeout(200)
    check("PC 조용한 모드 해제 뒤 새 뽑기 정상 반영", cards_of(pc) == cards_of(phone), f"{cards_of(pc)} vs {cards_of(phone)}")

    section("F. 회귀 — 도구(주사위·뽑기·피구)·타바타 화면 연동 · 로컬 뽑기/뒤집기 · 콘솔 오류 0")
    phone.click("#backBtn")
    phone.wait_for_function("() => CircuitPickTest.state().view === 'home'")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=8000)
    check("뒤로가기 → 둘 다 home", st(phone)["view"] == "home" and st(pc)["view"] == "home")

    phone.click("#hubCards .hub-card[data-mode='dice']")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    phone.wait_for_timeout(300)
    reset_writes(pc)
    phone.click("#diceRollBtn")
    pc.wait_for_function("(v) => CircuitPickTest.state().dice.value === v || CircuitPickTest.state().dice.value > 0", arg=0, timeout=8000)
    phone.wait_for_timeout(1600)
    phone.wait_for_function("() => CircuitPickTest.state().dice.value > 0", timeout=6000)
    pc.wait_for_function("(v) => CircuitPickTest.state().dice.value === v", arg=st(phone)["dice"]["value"], timeout=6000)
    check("주사위 굴리기: PC도 같은 숫자로 동기화", st(pc)["dice"]["value"] == st(phone)["dice"]["value"] and st(pc)["dice"]["value"] > 0, f"pc={st(pc)['dice']['value']} phone={st(phone)['dice']['value']}")
    check("주사위 동기화 중 PC 재발행 0", st(pc)["fbWrites"] == 0, f"pc writes={st(pc)['fbWrites']}")

    phone.click("#toolsTabs .tool-tab[data-tool='draw']")
    pc.wait_for_function("() => CircuitPickTest.state().tool === 'draw'", timeout=8000)
    check("도구 탭 뽑기 → PC tool draw", st(pc)["tool"] == "draw")
    phone.click("#toolsTabs .tool-tab[data-tool='dodge']")
    pc.wait_for_function("() => CircuitPickTest.state().tool === 'dodge'", timeout=8000)
    check("도구 탭 피구 → PC tool dodge", st(pc)["tool"] == "dodge")

    phone.click("#backBtn")
    phone.wait_for_function("() => CircuitPickTest.state().view === 'home'")
    phone.wait_for_timeout(150)
    phone.click("#hubCards .hub-card[data-mode='tabata']")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'tabata'", timeout=8000)
    check("타바타 진입 → PC view tabata", st(pc)["view"] == "tabata")

    phone.click("#backBtn")
    phone.wait_for_function("() => CircuitPickTest.state().view === 'home'")
    phone.wait_for_timeout(150)
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'play'", timeout=8000)
    phone.wait_for_timeout(300)
    reset_writes(pc)
    phone.click("#startBtn")
    phone.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt'", timeout=8000)
    pc.wait_for_function("() => document.getElementById('grid').dataset.phase === 'dealt' && CircuitPickTest.state().cards.every(c => !c.flipped)", timeout=8000)
    phone.click(".card[data-i='0']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[0] && CircuitPickTest.state().cards[0].flipped === true", timeout=5000)
    check("최종 회귀: 로컬 뽑기 → 같은 카드 · 카드 0 뒤집기 PC 반영", cards_of(pc) == cards_of(phone) and cards_of(pc)[0][1] is True)
    check("최종 회귀: PC 재발행 0", st(pc)["fbWrites"] == 0, f"pc writes={st(pc)['fbWrites']}")

    check("실제 Firebase(dojang DB) 요청 0건 — 가짜 Firebase만 사용", len(REAL_FB) == 0, str(REAL_FB[:3]))
    check("콘솔 오류 0 (phone·pc·pc2)", len(CONSOLE) == 0, str(CONSOLE[:5]))

    browser.close()
httpd.shutdown()

section("결과")
passed = sum(1 for _, ok, _ in results if ok)
print(f"\n총 {passed} / {len(results)} 통과" + ("" if passed == len(results) else "  — 실패 있음"))
if passed != len(results):
    for n, ok, d in results:
        if not ok:
            print("  ✗", n, "|", d)
sys.exit(0 if passed == len(results) else 1)
