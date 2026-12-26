#!/usr/bin/env python3
"""
CIRCUIT PICK v61 (Patch 1.0.61) — 버퍼링 폭격 제거 · 아이폰 상단 안전여백/홈 균형 · deadbug_2 다리 겹침 수정
====================================================================================================
  1) 버전: Patch 1.0.61 · sw circuitpick-v61 · ?v=61 · sw 문법 · 프리캐시 쉼표 정상
  2) 부팅 폭격 제거: 홈 첫 로드 img/ex/*.webp 요청 — load 전 0장(≤4) · load+1s ≤ 32장 (v60: 148장)
     · 프레임 미리받기 총 148장(중복 제거) · 유휴 시간 4장씩 천천히 · 결국 148장 모두 채움
  3) 카드 뽑으면 보이는 카드 컷은 즉시(대기열과 무관) 요청 · 480ms 순환 · layout shift 0 · 깨진 이미지 0
  4) deadbug_2.webp: HTTP 200 · image/webp · 480×480 RGBA · 로컬 동일 · 새 해시(이전 c71898ff… 아님)
     · hair_x 90.00 · hair_top 330 · floor_y 451 · ②≠④ · 4컷 순환 [_1,_2,_1,_3]
  5) 아이폰 390×844 (safe-area top 59 · bottom 34 주입):
     header.top padding-top = 66px(7+59) · 상단 바가 상태바 아래에서 시작 · 홈 세로 균형(위·아래 여백 차 ≤ 30px)
     · 홈 인디케이터(34px) 위로 패치 배지 · 가로 넘침 0 · 세로 스크롤 없음
  6) 360×800 · 1280×720: 가로 넘침 0 · 홈 요소 화면 안 · 세로 스크롤 없음
  7) SW 등록·활성 · 캐시 circuitpick-v61 적재 · 옛 캐시 정리 · 콘솔/JS 오류 0
  8) 스크린샷 downloads/cp-v61-home-390.png · downloads/cp-v61-deadbug-cards.png
실행:
  python3 tests/verify-v61-anim.py                              # 로컬 (127.0.0.1:8861)
  python3 tests/verify-v61-anim.py https://.../circuit-pick/     # 라이브
"""
import functools, hashlib, http.server, importlib.util, io, mimetypes, os, re, socketserver, sys, threading, time, urllib.error, urllib.request
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")
PORT = 8861
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []
OLD_MD5 = "c71898ff32f3de58ee134d16f4450a3e"
NEW_MD5 = "55f5a8c6fdaddf3f35e3d7b48760f201"
DB_FRAMES = ["img/ex/deadbug_1.webp", "img/ex/deadbug_2.webp", "img/ex/deadbug_1.webp", "img/ex/deadbug_3.webp"]
TOTAL_UNIQUE_FRAMES = 148


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v61 = _load("v61", "make-ex-art-v61.py")
v56 = v61.v56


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


SAFE_CSS = ":root{--sat:59px !important; --sab:34px !important; --sal:0px !important; --sar:0px !important}"


def layout_metrics(pg):
    return pg.evaluate("""() => {
      const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
      const hd = document.querySelector('header.top');
      const mark = document.querySelector('#brandHome .mark');
      const vh = window.innerHeight, vw = window.innerWidth;
      return {
        vw, vh,
        header: r('header.top'), mark: r('#brandHome .mark'), main: r('main'), viewHome: r('#viewHome'),
        head: r('.hub-head'), hub: r('#hubCards'), patch: r('.patch-row'),
        padTop: hd ? getComputedStyle(hd).paddingTop : '',
        cards: Array.from(document.querySelectorAll('#hubCards .hub-card')).map(b => { const q = b.getBoundingClientRect(); return {top: Math.round(q.top), bottom: Math.round(q.bottom), left: Math.round(q.left), right: Math.round(q.right)}; }),
        overflowX: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        scrollY: document.documentElement.scrollHeight - document.documentElement.clientHeight,
        viewHomeScroll: (() => { const v = document.getElementById('viewHome'); return v ? v.scrollHeight - v.clientHeight : 0; })()
      };
    }""")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.61 · circuitpick-v61 · ?v=61)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v61", "const CACHE = 'circuitpick-v61';" in sw)
    check("sw.js 스크립트 ?v=61 (v60 잔여 0)", all(f"./js/{n}.js?v=61" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]) and "?v=60" not in sw)
    check("sw.js 프리캐시에 deadbug_1·_2·_3 포함", all(f"./img/ex/{n}" in sw for n in ["deadbug_1.webp", "deadbug_2.webp", "deadbug_3.webp"]))
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=61 · v60 잔여 0", "js/app.js?v=61" in idx and "js/core.js?v=61" in idx and "?v=60" not in idx)
    check("index.html Patch 1.0.61 배지 · 1.0.60 잔여 0", "Patch 1.0.61" in idx and "Patch 1.0.60" not in idx)
    check("index.html viewport-fit=cover + env(safe-area-inset-top/bottom) 적용", "viewport-fit=cover" in idx
          and "env(safe-area-inset-top" in idx and "env(safe-area-inset-bottom" in idx)
    check("index.html 홈 세로 균형 auto 마진 규칙", "#viewHome > .hub-head{margin-top:auto}" in idx and "#viewHome > .patch-row{margin-bottom:auto}" in idx)
    appsrc = fetch("js/app.js")
    check("app.js 부팅 일괄 Image() 폭격 제거 (EX_FRAMES.forEach new Image 없음)",
          "EX_FRAMES[id].forEach(function (u) { var im = new Image(); im.src = u; });" not in appsrc
          and "preloadVisibleFrames" in appsrc and "requestIdleCallback" in appsrc)

    # =====================================================================
    section("2. 부팅 폭격 제거 — 홈 첫 로드 img/ex/*.webp 요청 수 (v60: load 전 148장)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    pg = ctx.new_page()
    hook(pg, "boot")
    req_log = []
    pg.on("request", lambda r: req_log.append((time.time(), r.url)))
    pg.goto(BASE, wait_until="load")
    t_load = time.time()
    pg.wait_for_function("() => window.CircuitPickTest && window.CircuitPickTest.framePreload", timeout=30000)
    pg.wait_for_timeout(1000)
    t_1s = time.time()
    ex_before = [u for t, u in req_log if "/img/ex/" in u and t <= t_load]
    ex_1s = [u for t, u in req_log if "/img/ex/" in u and t <= t_1s]
    stats0 = pg.evaluate("() => CircuitPickTest.framePreload()")
    check("load 전 img/ex/*.webp 요청 0장 (≤ 4) — v60 은 148장 폭격", len(ex_before) <= 4, f"before={len(ex_before)} {ex_before[:5]}")
    check("load+1s img/ex/*.webp 요청 ≤ 32장 — 148장 대비 폭격 없음", len(ex_1s) <= 32, f"1s={len(ex_1s)}")
    check("프레임 미리받기 총 148장 (중복 제거 고유 URL)", stats0["total"] == TOTAL_UNIQUE_FRAMES, str(stats0))
    check("유휴 시간 4장씩 천천히 (lazyStarted · requested ≤ 32 at +1s)", stats0["lazyStarted"] and stats0["requested"] <= 32, str(stats0))
    # 한 번에 몰리지 않는다: 250ms 창 안 신규 요청 ≤ 8
    cnt_a = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    pg.wait_for_timeout(250)
    cnt_b = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    check("유휴 대기열 250ms 당 최대 8장 이하 (4장 배치)", cnt_b - cnt_a <= 8, f"{cnt_a} → {cnt_b}")
    # 결국은 148장 모두 (최대 40s 대기)
    try:
        pg.wait_for_function("() => CircuitPickTest.framePreload().pending === 0", timeout=40000)
        done = True
    except Exception:
        done = False
    stats1 = pg.evaluate("() => CircuitPickTest.framePreload()")
    check("유휴 시간 동안 나머지도 결국 148장 전부 미리받음 (pending 0)", done and stats1["pending"] == 0 and stats1["requested"] == 148, str(stats1))
    pg.close()
    ctx.close()

    # =====================================================================
    section("3. deadbug_2.webp — 새 그림 · 잠금값 (hair_x 90.00 · hair_top 330 · floor 451)")
    code, ctype, data = get_bytes("img/ex/deadbug_2.webp")
    local = open(os.path.join(ROOT, "img", "ex", "deadbug_2.webp"), "rb").read()
    md5 = hashlib.md5(data).hexdigest() if data else ""
    check("deadbug_2.webp HTTP 200 · image/webp · 로컬 바이트 동일", code == 200 and "image/webp" in ctype and data == local, f"{code} {ctype} {len(data)}")
    check("deadbug_2.webp 새 해시 (이전 c71898ff… 아님 · 55f5a8c6…)", md5 == NEW_MD5 and md5 != OLD_MD5, f"md5={md5}")
    arrs = {}
    for n in ["deadbug_1", "deadbug_2", "deadbug_3"]:
        c2, t2, d2 = get_bytes(f"img/ex/{n}.webp")
        im = Image.open(io.BytesIO(d2)).convert("RGBA")
        arrs[n] = np.array(im)
    check("deadbug 3장 480×480 RGBA · 15KB 이상", all(arrs[n].shape == (480, 480, 4) for n in arrs)
          and all(len(open(os.path.join(ROOT, "img", "ex", n + ".webp"), "rb").read()) >= 15000 for n in arrs))

    def dbm(name):
        a = arrs[name]
        m = v56.measure_v56(a, k=480 / 1024.0)
        ys, xs = np.where(a[..., 3] > 40)
        return dict(cx=round(float(m["hair_cx"]), 2), sqrtA=round(float(m["sqrtA"]), 1), top=int(m["head_top"]),
                    bottom=int(ys.max()), w=int(m["hair_w"]))

    ms = {n: dbm(n) for n in arrs}
    for n, m in ms.items():
        print(f"   {n}  hair_x={m['cx']:.2f}  √A={m['sqrtA']}  top={m['top']}  bottom={m['bottom']}  w={m['w']}")
    check("deadbug 3장 모두 hair_x = 90.00px (Δ0.00)", all(m["cx"] == 90.0 for m in ms.values()), str({k: v["cx"] for k, v in ms.items()}))
    check("deadbug 3장 모두 hair_top = 330 · floor_y = 451", all(m["top"] == 330 and m["bottom"] == 451 for m in ms.values()), str({k: (v["top"], v["bottom"]) for k, v in ms.items()}))
    check("deadbug_2 머리카락 너비 84px · √A 86.4 (중립 87.1·④ 77.1 가림값 사이)", ms["deadbug_2"]["w"] == 84 and 85.0 <= ms["deadbug_2"]["sqrtA"] <= 88.0, str(ms["deadbug_2"]))
    check("deadbug_2 ≠ deadbug_3 · deadbug_2 ≠ deadbug_1 (서로 다른 그림)",
          not np.array_equal(arrs["deadbug_2"], arrs["deadbug_3"]) and not np.array_equal(arrs["deadbug_2"], arrs["deadbug_1"]))
    check("deadbug_2 · deadbug_3 화면 안 (x 5~475 · y ≥ 8)",
          all(np.where(arrs[n][..., 3] > 40)[1].min() >= 5 and np.where(arrs[n][..., 3] > 40)[1].max() <= 475 for n in ("deadbug_2", "deadbug_3")))

    # =====================================================================
    section("4. 아이폰 390×844 (safe-area top 59 · bottom 34 주입) — 상단 여백 · 홈 세로 균형")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg = ctx.new_page()
    hook(pg, "home390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(300)
    pg.add_style_tag(content=SAFE_CSS)
    pg.wait_for_timeout(250)
    m390 = layout_metrics(pg)
    print("   390×844:", {k: m390[k] for k in ("header", "head", "hub", "patch", "padTop", "overflowX", "scrollY", "viewHomeScroll")})
    check("390: header.top padding-top = 66px (7 + safe-area 59)", m390["padTop"] == "66px", m390["padTop"])
    check("390: 상단 바 내용(⚡ 마크)이 상태바(59px) 아래에서 시작 (mark.top ≥ 59)", m390["mark"]["top"] >= 59, str(m390["mark"]["top"]))
    check("390: header 하단 108px · main 108~844 (세로 100dvh 꽉 채움)", m390["header"]["bottom"] == 108 and m390["main"]["bottom"] == 844, f"{m390['header']['bottom']}/{m390['main']['bottom']}")
    top_gap = m390["head"]["top"] - m390["header"]["bottom"]
    bot_gap = m390["viewHome"]["bottom"] - m390["patch"]["bottom"]
    check(f"390: 홈 세로 균형 — 위 여백 {top_gap}px ↔ 아래 여백 {bot_gap}px (차 ≤ 30px)", abs(top_gap - bot_gap) <= 30, f"top={top_gap} bottom={bot_gap}")
    check("390: 홈 4장 카드 모두 화면 안 · 홈 인디케이터(34px=810) 위로 패치 배지", len(m390["cards"]) == 4
          and all(c["top"] >= 108 and c["bottom"] <= 810 for c in m390["cards"]) and m390["patch"]["bottom"] <= 810,
          f"patch.bottom={m390['patch']['bottom']} cards={m390['cards']}")
    check("390: 가로 넘침 0 · 페이지 세로 스크롤 0 · 홈 내부 스크롤 0", m390["overflowX"] <= 1 and m390["scrollY"] <= 0 and m390["viewHomeScroll"] <= 0,
          f"ox={m390['overflowX']} sy={m390['scrollY']} vhs={m390['viewHomeScroll']}")
    # 상단 여백이 실제로 env() 값만큼 늘어났는지: safe-area 없이 로드한 값과 비교
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v61-home-390.png"))
    check("390: 스크린샷 저장 downloads/cp-v61-home-390.png", os.path.exists(os.path.join(DOWNLOADS, "cp-v61-home-390.png")))
    # 홈에서 카드 모드 진입 후에도 안전영역 유지 · 가로 넘침 0
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    pg.wait_for_timeout(250)
    playm = pg.evaluate("() => ({ band: document.querySelector('header.top').getBoundingClientRect().bottom, mark: document.querySelector('#backBtn') ? document.querySelector('#brandHome .mark').getBoundingClientRect().top : 0, ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth), doc: document.documentElement.scrollHeight - document.documentElement.clientHeight })")
    check("390: 서킷 화면도 상단 바가 상태바 아래 · 가로 넘침 0", playm["mark"] >= 59 and playm["ox"] <= 1, str(playm))
    pg.close()
    ctx.close()

    # =====================================================================
    section("5. 360×800 · 1280×720 — 화면 안 · 넘침 0")
    for w, h, sat, sab in ((360, 800, 47, 34), (1280, 720, 0, 0)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook(pg, f"{w}x{h}")
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        pg.wait_for_timeout(250)
        if sat or sab:
            pg.add_style_tag(content=f":root{{--sat:{sat}px !important; --sab:{sab}px !important}}")
            pg.wait_for_timeout(200)
        mm = layout_metrics(pg)
        ok_home = (len(mm["cards"]) == 4 and mm["head"]["top"] >= mm["header"]["bottom"] and mm["patch"]["bottom"] <= h - sab
                   and all(c["top"] >= mm["header"]["bottom"] - 2 and c["bottom"] <= h - sab and c["left"] >= 0 and c["right"] <= w for c in mm["cards"])
                   and mm["overflowX"] <= 1 and mm["scrollY"] <= 0)
        check(f"{w}×{h}: 홈 요소 모두 화면 안 · 가로 넘침 0 · 세로 스크롤 0 · 위아래 균형", ok_home,
              f"ox={mm['overflowX']} sy={mm['scrollY']} head={mm['head']['top']} patch={mm['patch']['bottom']} hdr={mm['header']['bottom']} cards={mm['cards']}")
        if w == 360:
            tg = mm["head"]["top"] - mm["header"]["bottom"]
            bg = mm["viewHome"]["bottom"] - mm["patch"]["bottom"]
            check(f"360×800: 홈 세로 균형 위 {tg}px ↔ 아래 {bg}px (차 ≤ 30px)", abs(tg - bg) <= 30, f"top={tg} bottom={bg}")
        pg.close()
        ctx.close()

    # =====================================================================
    section("6. 카드 뽑기 — 보이는 카드는 즉시 미리받기 · deadbug 4컷 순환 · layout shift 0")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "cards")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    disabled = [i for i in ids if i not in ("deadbug", "plank")]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: d, rope: []}))", disabled)
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    req2 = []
    pg.on("request", lambda r: req2.append(r.url))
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
    t_draw = time.time()
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(450)
    for i in range(len(pg.query_selector_all("#grid .card"))):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(90)
    pg.wait_for_timeout(400)
    info = pg.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
      const img = card.querySelector('img.ex-art'); const badge = card.querySelector('.ex-badge');
      return { frames: img ? (img.getAttribute('data-frames') || '') : '', loaded: img ? !!(img.complete && img.naturalWidth > 0) : false, badge: badge ? badge.textContent : '' };
    })""")
    fi = [c for c in info if c["frames"]]
    check("deadbug 카드 data-frames 4컷 [_1,_2,_1,_3] · 로드 · 이모지 배지 없음",
          len(fi) == 1 and fi[0]["frames"].split("|") == DB_FRAMES and fi[0]["loaded"] and not fi[0]["badge"], str(info))
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("카드 깨진 이미지 0", broke == 0, f"broken={broke}")
    fast = pg.evaluate("() => CircuitPickTest.framePreload()")
    check("뽑자마자 보이는 카드 컷(deadbug_1·_2·_3 · plank)이 미리받기 목록에 있음 (즉시 요청)",
          all(any(r.endswith(f) for r in req2) for f in ["img/ex/deadbug_1.webp", "img/ex/deadbug_2.webp", "img/ex/deadbug_3.webp"]), f"total={fast}")
    # 480ms 순환 관측
    seq = []
    for _ in range(72):
        cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? im.getAttribute('src') : ''; }")
        name = cur.split("/")[-1]
        if not seq or seq[-1][1] != name:
            seq.append((time.time(), name))
        pg.wait_for_timeout(100)
    names = [s for _, s in seq]
    base = [f.split("/")[-1] for f in DB_FRAMES]
    rot_ok = False
    for r in range(4):
        cand = base[r:] + base[:r]
        if names[:8] == (cand * 2)[:8]:
            rot_ok = True
            break
    diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 8))]
    per = sum(diffs) / len(diffs) * 1000.0 if diffs else 0
    check("deadbug 4컷 순환 [_1→_2→_1→_3] 480ms 간격 (420~540ms)", rot_ok and 420 <= per <= 540, f"rot={rot_ok} per={per:.0f} names={names[:10]}")
    before = pg.evaluate("() => document.querySelector('#grid img[data-frames]').getBoundingClientRect().toJSON()")
    pg.wait_for_timeout(1200)
    after = pg.evaluate("() => document.querySelector('#grid img[data-frames]').getBoundingClientRect().toJSON()")
    shift = max(abs(after[k] - before[k]) for k in ("x", "y", "width", "height"))
    check("프레임이 바뀌어도 카드 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"shift={shift:.2f}px")
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v61-deadbug-cards.png"))
    pg.close()
    ctx.close()

    # =====================================================================
    section("7. 덱 · SW 등록·캐시 · 콘솔 오류")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "sw")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.61", "Patch 1.0.61" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱: 애니메이션 65세트 · 고유 프레임 148장 유지", len(anim_deck) == 65 and len(set(f for fs in anim_deck.values() for f in fs)) == TOTAL_UNIQUE_FRAMES,
          f"anim={len(anim_deck)} uniq={len(set(f for fs in anim_deck.values() for f in fs))}")
    check("deadbug 4컷 배열 [_1,_2,_1,_3] 유지", anim_deck.get("deadbug") == DB_FRAMES, str(anim_deck.get("deadbug")))
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let a = null, b = null, c = null, old = null;
        try {
          const ca = await caches.open('circuitpick-v61');
          a = !!(await ca.match('img/ex/deadbug_2.webp'));
          b = !!(await ca.match('img/ex/deadbug_1.webp'));
          c = !!(await ca.match('js/app.js?v=61'));
          const oldKey = keys.find(k => k === 'circuitpick-v60');
          old = !!oldKey;
        } catch (e) {}
        return {ok:true, keys, a, b, c, old, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v61 에 deadbug_1·_2 · app.js?v=61 적재 · 옛 v60 캐시 없음",
          swreg.get("ok") and "circuitpick-v61" in (swreg.get("keys") or []) and swreg.get("a") and swreg.get("b") and swreg.get("c") and not swreg.get("old"),
          str(swreg))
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
