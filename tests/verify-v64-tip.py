#!/usr/bin/env python3
"""
CIRCUIT PICK v64 (Patch 1.0.64) — 반버피(halfburpee) 설명 문구 수정 (엎드려 뻗쳐)
=====================================================================
  1) 버전: Patch 1.0.64 · sw circuitpick-v64 · ?v=64 · sw 문법 · sw/index 옛 v63 잔여 0
  2) core.js halfburpee tip = "손 짚고 쪼그리기 ↔ 엎드려 뻗쳐 반복" · 옛 문구 0 · 이름·분류·그림 그대로
  3) 브라우저: 패치 배지 Patch 1.0.64 · 뽑은 반버피 카드의 .btip 에 새 문구 표시 · 그림 2컷 로드 · 콘솔 오류 0
  4) SW 등록·활성 · 캐시 circuitpick-v64 적재(app.js?v=64) · 옛 v63 캐시 없음
실행:
  python3 tests/verify-v64-tip.py                              # 로컬 (127.0.0.1:8864)
  python3 tests/verify-v64-tip.py https://.../circuit-pick/    # 라이브
"""
import functools, http.server, os, re, socketserver, sys, threading, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ.get("LD_LIBRARY_PATH")) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

PORT = 8864
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

OLD_TIP = "손 짚고 쪼그리기 ↔ 플랭크 반복"
NEW_TIP = "손 짚고 쪼그리기 ↔ 엎드려 뻗쳐 반복"
results = []
CONSOLE = []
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


httpd = None
if not LIVE:
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def fetch(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=25) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        print("   (fetch 실패:", path, e, ")")
        return ""


def hook(pg, label):
    pg.on("console", lambda m: CONSOLE.append(f"{label}: {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    section("1. 배포 파일 · 버전 (Patch 1.0.64 · circuitpick-v64 · ?v=64)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    core = fetch("js/core.js")
    check("sw.js CACHE = circuitpick-v64", "const CACHE = 'circuitpick-v64';" in sw)
    check("sw.js 스크립트 ?v=64 (v63 잔여 0)", all(f"./js/{n}.js?v=64" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]) and "?v=63" not in sw)
    check("sw.js 프리캐시 쉼표 누락 없음", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상", sw_syntax)
    check("index.html 스크립트 ?v=64 · v63 잔여 0", "js/app.js?v=64" in idx and "js/core.js?v=64" in idx and "?v=63" not in idx)
    check("index.html Patch 1.0.64 배지 · 1.0.63 잔여 0", "Patch 1.0.64" in idx and "Patch 1.0.63" not in idx)
    check("core.js halfburpee 팁 = 새 문구 · 옛 문구 0", NEW_TIP in core and OLD_TIP not in core)
    check("core.js 반버피 이름·분류 유지 (cardio)", "{ id: 'halfburpee', name: '반버피', emoji: '💫', cat: 'cardio', tip: '" + NEW_TIP + "'" in core)

    section("2. 브라우저 — 반버피 카드 표시 · SW · 콘솔 오류")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.64", "Patch 1.0.64" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    deck_tip = pg.evaluate("() => { const e = CircuitCore.DECK.find(x => x.id === 'halfburpee'); return e ? { name: e.name, cat: e.cat, tip: e.tip } : null; }")
    check("덱 halfburpee 팁 = 새 문구 · 이름·분류 유지", deck_tip and deck_tip["name"] == "반버피" and deck_tip["cat"] == "cardio" and deck_tip["tip"] == NEW_TIP, str(deck_tip))
    check("덱 어디에도 옛 팁 없음 (v63 플랭크 반복 · v62 서기)", pg.evaluate("() => CircuitCore.DECK.every(e => { const t = String(e.tip || ''); return t.indexOf('플랭크 반복') < 0 && t.indexOf('엎드렸다 일어나 점프 없이') < 0; })"))

    # 반버피(+플랭크)만 남기고 뽑기 → 카드 뒤집기
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    disabled = [i for i in ids if i not in ("halfburpee", "plank")]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: d, rope: []}))", disabled)
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    pg.wait_for_timeout(150)
    pg.click("#diffs .diff[data-diff='all']")
    for _ in range(14):
        cur = "".join(ch for ch in pg.inner_text("#cntVal") if ch.isdigit())
        if cur and int(cur) == 2:
            break
        pg.click("#cntMinus" if (cur and int(cur) > 2) else "#cntPlus")
        pg.wait_for_timeout(60)
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(450)
    for i in range(len(pg.query_selector_all("#grid .card"))):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(90)
    pg.wait_for_timeout(400)
    info = pg.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
      const img = card.querySelector('img.ex-art');
      const name = card.querySelector('.bname');
      const tip = card.querySelector('.btip');
      return { name: name ? name.textContent.trim() : '', tip: tip ? tip.textContent.trim() : '',
               frames: img ? (img.getAttribute('data-frames') || '') : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false };
    })""")
    hb = [c for c in info if c["name"] == "반버피"]
    check("뽑힌 카드에 반버피 있음 (2장)", len(hb) == 1, str(info))
    check("반버피 카드 .btip 에 새 문구 표시", len(hb) == 1 and hb[0]["tip"] == NEW_TIP, str(hb))
    check("반버피 카드 그림 2컷 [halfburpee_1, halfburpee_2] 로드", len(hb) == 1 and hb[0]["frames"].split("|") == ["img/ex/halfburpee_1.webp", "img/ex/halfburpee_2.webp"] and hb[0]["loaded"], str(hb))
    check("화면의 어떤 카드에도 옛 문구 없음", all("플랭크 반복" not in c["tip"] and "엎드렸다 일어나 점프 없이" not in c["tip"] for c in info), str(info))
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("카드 깨진 이미지 0", broke == 0, f"broken={broke}")
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v64-halfburpee-card.png"))

    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        let a = false, keys = [], old = null;
        for (let t = 0; t < 40; t++) {
          try {
            const ca = await caches.open('circuitpick-v64');
            a = !!(await ca.match('js/app.js?v=64'));
            if (a) break;
          } catch (e) {}
          await new Promise(r => setTimeout(r, 500));
        }
        try {
          keys = await caches.keys();
          old = keys.find(k => k === 'circuitpick-v63') || null;
        } catch (e) {}
        return {ok:true, keys, a, old, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v64 에 app.js?v=64 적재 · 옛 v63 캐시 없음",
          swreg.get("ok") and "circuitpick-v64" in (swreg.get("keys") or []) and swreg.get("a") and not swreg.get("old"), str(swreg))
    pg.close()
    ctx.close()
    check("콘솔/JS 오류 0", not CONSOLE, str(CONSOLE[:5]))

    browser.close()

if httpd:
    httpd.shutdown()

print("\n--- 최종 ---")
passed = sum(1 for _, ok, _ in results if ok)
print(f"검증 {passed} / {len(results)} 통과")
for n, ok, d in results:
    if not ok:
        print("  ✗", n, "|", d)
sys.exit(0 if passed == len(results) else 1)
