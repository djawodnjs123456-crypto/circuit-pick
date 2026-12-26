#!/usr/bin/env python3
"""
CIRCUIT PICK v55 (Patch 1.0.55) — 뒤로 대각선 런지(reverselunge) 6컷 순환 업그레이드
==============================================================================
  1) 버전: Patch 1.0.55 · sw circuitpick-v55 · ?v=55
  2) sw.js 프리캐시: reverselunge_1~5 + 스크립트 ?v=55
  3) reverselunge 5장 HTTP 200 · image/webp · 8KB 이상 · 480×480 RGBA WebP
  4) 6컷 순환 배열: [_1, _2, _3, _1, _4, _5] · 4번째 컷 = _1 재사용
  5) 미러 정확도: _4 == flip(_2) · _5 == flip(_3) (x=240 정확 반전, WebP 오차만)
  6) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니 65세트 (변화 없음)
  7) 카드 1:1 data-frames 6컷 일치 · 480ms 순환 순서 [1→2→3→1→4→5] · layout shift 0
  8) 종목 관리: 76줄 · 애니 썸네일 65 · 깨진 <img> 0
  9) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0 · 깨진 이미지 0
실행:
  python3 tests/verify-v55-anim.py                      # 로컬 (127.0.0.1:8855)
  python3 tests/verify-v55-anim.py https://.../circuit-pick/   # 라이브
"""
import functools, http.server, io, mimetypes, os, socketserver, sys, threading, time, urllib.error, urllib.request
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ.get("LD_LIBRARY_PATH")) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")
PORT = 8855
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

RL_FRAMES = ["img/ex/reverselunge_1.webp", "img/ex/reverselunge_2.webp", "img/ex/reverselunge_3.webp",
             "img/ex/reverselunge_1.webp", "img/ex/reverselunge_4.webp", "img/ex/reverselunge_5.webp"]
RL_FILES = ["reverselunge_1.webp", "reverselunge_2.webp", "reverselunge_3.webp", "reverselunge_4.webp", "reverselunge_5.webp"]
V54_ANIM_COUNT = 65
TOTAL_UNIQUE_FRAMES = 138  # v54 135 + v55 새 3장(_3·_4·_5)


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


def get_bytes(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=25) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, str(e), b""
    except Exception as e:
        return 0, str(e), b""


def hook(pg, label):
    pg.on("console", lambda m: CONSOLE.append(f"{label}: {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def open_circuit(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    if not pg.is_visible("#hubCards .hub-card[data-mode='circuit']"):
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=12000)
    pg.wait_for_timeout(200)


def set_only(pg, keep):
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    disabled = [i for i in ids if i not in keep]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: d, rope: []}))", disabled)


def set_count(pg, n):
    for _ in range(12):
        cur = pg.inner_text("#cntVal")
        digits = "".join(ch for ch in cur if ch.isdigit())
        if digits and int(digits) == n:
            return
        pg.click("#cntMinus" if (digits and int(digits) > n) else "#cntPlus")
        pg.wait_for_timeout(60)


def choose_diff(pg, d):
    pg.click(f"#diffs .diff[data-diff='{d}']")
    pg.wait_for_timeout(120)


def draw_and_flip(pg):
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(350)
    for i in range(len(pg.query_selector_all("#grid .card"))):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(80)
    pg.wait_for_timeout(700)


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.55 · circuitpick-v55 · ?v=55)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v55", "const CACHE = 'circuitpick-v55';" in sw)
    check("sw.js 스크립트 ?v=55", all(f"./js/{n}.js?v=55" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js reverselunge_1~5 프리캐시", all(f"./img/ex/{f}" in sw for f in RL_FILES),
          str([f for f in RL_FILES if f"./img/ex/{f}" not in sw]))
    check("index.html 스크립트 ?v=55", "js/core.js?v=55" in idx and "js/app.js?v=55" in idx)
    check("index.html Patch 1.0.55 배지", "Patch 1.0.55" in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. reverselunge 5장 (HTTP 200 · WebP · 480×480 RGBA · 8KB+) · 미러 정확도")
    bad = []
    arrs = {}
    for f in RL_FILES:
        code, ctype, data = get_bytes("img/ex/" + f)
        headb = data[:12]
        ok = code == 200 and "image/webp" in ctype and len(data) >= 8000 and headb[:4] == b"RIFF" and headb[8:12] == b"WEBP"
        if not ok:
            bad.append((f, code, ctype, len(data)))
        if data:
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            if im.size != (480, 480):
                bad.append((f, "size", im.size))
            arrs[f] = np.array(im).astype(int)
    check("reverselunge 5장 모두 200 · image/webp · 480×480 · 8KB 이상", len(arrs) == 5 and not bad, f"bad={bad}")
    if len(arrs) == 5:
        d4 = np.abs(arrs["reverselunge_4.webp"] - arrs["reverselunge_2.webp"][:, ::-1]).mean()
        d5 = np.abs(arrs["reverselunge_5.webp"] - arrs["reverselunge_3.webp"][:, ::-1]).mean()
        check("_4 == _2 좌우 반전 (x=240 정확 미러)", d4 < 1.0, f"mean diff {d4:.3f}")
        check("_5 == _3 좌우 반전 (x=240 정확 미러)", d5 < 1.0, f"mean diff {d5:.3f}")
        # 반전을 뒤집었을 때 1px 밀림도 없음
        d4s = np.abs(arrs["reverselunge_4.webp"] - np.roll(arrs["reverselunge_2.webp"][:, ::-1], 1, axis=1)).mean()
        check("미러 1px 밀림 없음 (shift 0)", d4s > d4 * 3, f"flip {d4:.3f} vs flip+1px {d4s:.3f}")
        # upside: _1·_2·_3 은 서로 다른 그림 · _3 은 _1 보다 낮게 앉음 (바닥 같은데 머리 꼭대기 더 아래)
        top1 = np.where((arrs["reverselunge_1.webp"][..., 3] > 40).any(axis=1))[0].min()
        top3 = np.where((arrs["reverselunge_3.webp"][..., 3] > 40).any(axis=1))[0].min()
        check("깊은 런지(_3)는 서기(_1)보다 머리 꼭대기가 아래 (깊게 앉음)", top3 > top1 + 15, f"top1={top1} top3={top3}")

    # =====================================================================
    section("3. 덱 · 애니메이션 65세트 · reverselunge 6컷 배열")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.55", "Patch 1.0.55" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트 유지", len(anim_deck) == V54_ANIM_COUNT, str(len(anim_deck)))
    check("reverselunge 6컷 순환 배열 [_1,_2,_3,_1,_4,_5]", anim_deck.get("reverselunge") == RL_FRAMES, str(anim_deck.get("reverselunge")))
    uniq = set(f for fs in anim_deck.values() for f in fs)
    check(f"프레임 고유 파일 {TOTAL_UNIQUE_FRAMES}장 유지 (v54 135 + v55 3)", len(uniq) == TOTAL_UNIQUE_FRAMES, str(len(uniq)))
    pg.close()

    # =====================================================================
    section("4. 카드 1:1 — reverselunge 카드 · 480ms 6컷 순환 순서 · shift 0 · 깨진 이미지 0")
    pg2 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg2, "anim")
    pg2.goto(BASE, wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    set_only(pg2, ["reverselunge", "plank"])
    pg2.reload(wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg2)
    choose_diff(pg2, "all")
    set_count(pg2, 2)
    draw_and_flip(pg2)
    info = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
      const img = card.querySelector('img.ex-art');
      const badge = card.querySelector('.ex-badge');
      return { name: card.querySelector('.bname') ? card.querySelector('.bname').textContent : '',
               src: img ? img.getAttribute('src') : '',
               frames: img ? (img.getAttribute('data-frames') || '') : '',
               badge: badge ? badge.textContent : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false };
    })""")
    rl = [c for c in info if c["frames"]]
    check("reverselunge 카드 data-frames = 6컷 [_1|_2|_3|_1|_4|_5]",
          len(rl) == 1 and rl[0]["frames"].split("|") == RL_FRAMES and rl[0]["loaded"] and not rl[0]["badge"],
          str(info)[:400])
    broken = pg2.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("카드 화면 깨진 이미지 0", broken == 0, str(broken))

    # 480ms 순환 순서 관찰 (100ms 간격 샘플 → 연속 중복 제거)
    before = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => i.getBoundingClientRect().toJSON())""")
    seq = []
    for _ in range(70):   # 7.0s
        cur = pg2.evaluate("""() => { const img = document.querySelector('#grid .card img[data-frames]'); const i = Array.from(document.querySelectorAll('#grid .card img.ex-art')).indexOf(img); return {i, src: img ? img.getAttribute('src') : ''}; }""")
        if not seq or seq[-1][1] != cur["src"]:
            seq.append((time.time(), cur["src"]))
        pg2.wait_for_timeout(100)
    names = [s.split("/")[-1] for _, s in seq]
    # 순환 패턴 확인: 6주기 [1,2,3,1,4,5] 의 회전과 일치하는지
    core6 = names[:18]
    idx1 = [i for i, n in enumerate(core6) if n == "reverselunge_1.webp"]
    pat_ok = False
    order_vals = []
    if len(core6) >= 12:
        # 6주기 회전 검사
        base = ["reverselunge_1.webp", "reverselunge_2.webp", "reverselunge_3.webp", "reverselunge_1.webp", "reverselunge_4.webp", "reverselunge_5.webp"]
        for r in range(6):
            rot = base[r:] + base[:r]
            if core6[:12] == (rot * 2)[:12]:
                pat_ok = True
                order_vals = rot
                break
    check("480ms 순환 순서 [서기→중간→깊은→서기→미러중간→미러깊은] 패턴", pat_ok, str(names[:18]))
    # 평균 간격이 480ms 인지 (순환 한 바퀴 6컷 시간 / 6)
    if pat_ok and len(seq) >= 8:
        t_first = next(t for t, s in seq if s.split("/")[-1] == order_vals[0])
        k = 0
        t_last = None
        for t, s in seq:
            if s.split("/")[-1] == order_vals[0] and t > t_first + 1.0:
                t_last = t
                break
        if t_last:
            per = (t_last - t_first) / 6.0 * 1000
            check("프레임 간격 ≈ 480ms", 410 <= per <= 560, f"{per:.0f}ms")
        else:
            check("프레임 간격 ≈ 480ms", False, "second cycle not seen")
    after = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => i.getBoundingClientRect().toJSON())""")
    shift = max(max(abs(a[k] - b[k]) for k in ("x", "y", "width", "height")) for b, a in zip(before, after))
    check("프레임이 바뀌어도 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"max shift {shift}")
    shot = "cp-v55-live-cards.png" if LIVE else "cp-v55-cards.png"
    pg2.screenshot(path=os.path.join(DOWNLOADS, shot))
    check("스크린샷 " + shot + " 저장", os.path.getsize(os.path.join(DOWNLOADS, shot)) > 10000)
    pg2.close()

    # =====================================================================
    section("5. 종목 관리 미리보기 · 깨진 <img> 0")
    pg3 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg3, "mgr")
    pg3.goto(BASE, wait_until="load")
    pg3.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg3)
    pg3.click("#mgrBtn")
    pg3.wait_for_selector("#mgrModal.show", timeout=6000)
    pg3.wait_for_timeout(500)
    mgr = pg3.evaluate("""() => {
      const rows = Array.from(document.querySelectorAll('#builtinList .mrow'));
      const imgs = Array.from(document.querySelectorAll('#builtinList .mrow img'));
      const anim = imgs.filter(i => i.getAttribute('data-frames'));
      return { rows: rows.length, imgs: imgs.length, anim: anim.length,
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length };
    }""")
    check("종목 관리: 기본 76줄", mgr["rows"] == 76, str(mgr))
    check("종목 관리: 애니메이션 썸네일 65개", mgr["anim"] == 65, str(mgr))
    check("종목 관리: 그림 썸네일 76개", mgr["imgs"] == 76, str(mgr))
    check("종목 관리: 그림 있는 줄 모두 로드 · 깨진 <img> 0", mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    pg3.screenshot(path=os.path.join(DOWNLOADS, "cp-v55-mgr.png"))
    pg3.close()

    # =====================================================================
    section("6. 폰 화면 가로 넘침 없음 · 콘솔 오류")
    pg4 = browser.new_page(viewport={"width": 390, "height": 844})
    hook(pg4, "phone")
    pg4.goto(BASE, wait_until="load")
    pg4.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg4)
    ov = pg4.evaluate("() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")
    check("폰(390px) 가로 넘침 없음", ov <= 1, f"overflow {ov}")
    pg4.close()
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
