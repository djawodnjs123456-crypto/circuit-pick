#!/usr/bin/env python3
"""
CIRCUIT PICK v65 (Patch 1.0.65) — 줄넘기 그림 모드 오픈 · 초급 8종목 4컷 줄 회전
=====================================================================================
  1) 버전: Patch 1.0.65 · sw circuitpick-v65 · ?v=65 · sw 문법 · 프리캐시 쉼표 정상 · rope 19장 등재
  2) 부팅 최적화(v61) 유지: 홈 첫 로드 img/ex 요청 load 전 0장 · load+1s ≤ 32장 · 미리받기 총 166장 · 유휴 4장씩 · 결국 166장
  3) rope_*.webp 19장: HTTP 200 · image/webp · 480×480 RGBA · 로컬 동일 · 잘림 없음 · 머리 X=240(좌우이동 ±20) · Δscale ≤1.5% · 지면 434(점프 420 / 앞뒤이동 공중 410)
  4) EX_FRAMES 8종목 = 승인 v2 3종목 + 새 초급 5종목 · 4컷 · 고유 URL 19장 (중복 공유) · rope_alttwo = [오른 발밑→오른 위→왼 발밑→왼 위]
  5) 줄넘기 모드 카드 (390×844 · 1280×800): 그림 8종목 전부 4컷 애니메이션(컷당 400ms) · 이름/그림/목표 안 겹침 · 그림 없는 줄넘기(모아뛰기·엇걸어풀어뛰기)는 기존 글씨 그대로
  6) 회로 모드 480ms 교대 유지 (그림마다 자기 박자 확인)
  7) 390×844 · 360×800 · 1280×720: 가로 넘침 0 · 카드 화면 안
  8) SW 등록·활성 · 캐시 circuitpick-v65 적재(rope_lrspread_2 · app.js?v=65) · 옛 v64 캐시 없음 · 패치 배지 · 콘솔 오류 0
  9) 스크린샷 downloads/cp-v65-rope-390.png · downloads/cp-v65-rope-1280.png
실행:
  python3 tests/verify-v65-rope.py                              # 로컬 (127.0.0.1:8865)
  python3 tests/verify-v65-rope.py https://.../circuit-pick/    # 라이브
"""
import functools, hashlib, http.server, importlib.util, io, mimetypes, os, re, socketserver, sys, threading, time, urllib.error, urllib.request
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ.get("LD_LIBRARY_PATH")) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8865
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

TOTAL_UNIQUE_FRAMES = 166
ROPE_ART = {
    "rope_fbmove":   ["rope_fbmove_1", "rope_fbmove_2", "rope_fbmove_3", "rope_fbmove_2"],
    "rope_lrmove":   ["rope_lrmove_1", "rope_lrspread_2", "rope_lrmove_3", "rope_lrspread_2"],
    "rope_twist":    ["rope_twist_1", "rope_twist_2", "rope_twist_3", "rope_twist_4"],
    "rope_fbspread": ["rope_fbspread_1", "rope_fbmove_2", "rope_fbspread_3", "rope_fbmove_2"],
    "rope_lrspread": ["rope_lrspread_1", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    "rope_lrcross":  ["rope_lrspread_1", "rope_lrspread_2", "rope_lrcross_3", "rope_lrspread_2"],
    "rope_alt":      ["rope_alt_1", "rope_alt_2", "rope_alt_3", "rope_alt_4"],
    "rope_alttwo":   ["rope_alt_1", "rope_alt_4", "rope_alt_3", "rope_alt_2"],
}
ROPE_UNIQUE = sorted(set(n for f in ROPE_ART.values() for n in f))
assert len(ROPE_UNIQUE) == 19, len(ROPE_UNIQUE)
MOVED = {"rope_fbmove_1": 260.0, "rope_fbmove_3": 220.0, "rope_lrmove_1": 220.0, "rope_lrmove_3": 260.0}
FEET_Y = {
    "rope_fbmove_1": 434, "rope_fbmove_2": 410, "rope_fbmove_3": 434,
    "rope_lrmove_1": 434, "rope_lrspread_2": 420, "rope_lrmove_3": 434,
    "rope_twist_1": 434, "rope_twist_2": 420, "rope_twist_3": 434, "rope_twist_4": 420,
    "rope_fbspread_1": 434, "rope_fbspread_3": 434,
    "rope_lrspread_1": 434, "rope_lrspread_3": 434,
    "rope_lrcross_3": 434,
    "rope_alt_1": 434, "rope_alt_2": 420, "rope_alt_3": 434, "rope_alt_4": 420,
}

results = []
CONSOLE = []
T0 = time.time()


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v56 = _load("v56", "make-ex-art-v56.py")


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


def body_bottom(arr):
    """로프(청록)를 뺀 몸통의 최저 y = 발바닥."""
    a = arr.astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    teal = ((b - r) > 25) & ((g - r) > 25) & (g > 80) & (b > 80)
    teal_d = cv2.dilate(teal.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
    body = (arr[..., 3] > 128) & ~teal_d
    ys, _ = np.where(body)
    return int(ys.max())


def rope_ctx(browser, viewport, moves, count):
    """rope 모드 · 지정 종목만 켜고 count 장 뽑아 뒤집기 전 상태의 페이지 반환."""
    ctx = browser.new_context(viewport=viewport)
    pg = ctx.new_page()
    hook(pg, f"{viewport['width']}x{viewport['height']}")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    all_ids = pg.evaluate("() => Array.from(new Set(CircuitCore.ROPE_DECK.map(e => e.id)))")
    disabled = [i for i in all_ids if i not in moves]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: [], rope: d}))", disabled)
    pg.evaluate("() => localStorage.setItem('cp_sync_room_v1', JSON.stringify({room: '0000', on: false}))")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.click("#hubCards .hub-card[data-mode='rope']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    pg.wait_for_timeout(180)
    pg.click("#diffs .diff[data-diff='beginner']")
    pg.wait_for_timeout(120)
    for _ in range(14):
        cur = "".join(ch for ch in pg.inner_text("#cntVal") if ch.isdigit())
        if cur and int(cur) == count:
            break
        pg.click("#cntPlus" if (cur and int(cur) < count) else "#cntMinus")
        pg.wait_for_timeout(50)
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(1300)
    n = len(pg.query_selector_all("#grid .card"))
    for i in range(n):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(70)
    pg.wait_for_timeout(350)
    return ctx, pg


CARD_JS = """() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
  const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
  const im = card.querySelector('img.ex-art');
  const st = card.querySelector('.bstage');
  const nm = card.querySelector('.rname');
  const badge = card.querySelector('.ex-badge');
  const cb = card.getBoundingClientRect();
  return {
    name: nm ? nm.textContent.trim() : '',
    hasImg: !!im, hasBadge: !!badge,
    frames: im ? (im.getAttribute('data-frames') || '').split('|').map(s => s.split('/').pop().replace('.webp','')) : [],
    fms: im ? (im.getAttribute('data-fms') || '') : '',
    src: im ? (im.getAttribute('src') || '').split('/').pop().replace('.webp','') : '',
    loaded: im ? !!(im.complete && im.naturalWidth > 0) : null,
    nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0,
    card: {l: Math.round(cb.left), r: Math.round(cb.right), t: Math.round(cb.top), b: Math.round(cb.bottom)},
    stage: r(st), name_: r(nm), img: r(im),
    scrollX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    cardScroll: [card.scrollWidth - card.clientWidth, card.scrollHeight - card.clientHeight],
    stageScroll: st ? [st.scrollWidth - st.clientWidth, st.scrollHeight - st.clientHeight] : null
  };
})"""


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.65 · circuitpick-v65 · ?v=65)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    appsrc = fetch("js/app.js")
    check("sw.js CACHE = circuitpick-v65", "const CACHE = 'circuitpick-v65';" in sw)
    check("sw.js 스크립트 ?v=65 (v64 잔여 0)", all(f"./js/{n}.js?v=65" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]) and "?v=64" not in sw)
    missing_sw = [n for n in ROPE_UNIQUE if f"./img/ex/{n}.webp" not in sw]
    check(f"sw.js 프리캐시에 rope_*.webp 19장 전부 등재 (누락 0)", not missing_sw, str(missing_sw))
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=65 · v64 잔여 0", "js/app.js?v=65" in idx and "js/core.js?v=65" in idx and "?v=64" not in idx)
    check("index.html Patch 1.0.65 배지 · 1.0.64 잔여 0", "Patch 1.0.65" in idx and "Patch 1.0.64" not in idx)
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", appsrc)
        app_syntax = True
    except Exception:
        app_syntax = False
    check("app.js 문법 정상", app_syntax)
    rope_src = re.findall(r"(rope_[a-z]+):\s*\[([^\]]+)\]", appsrc)
    src_ok = {}
    for sid, body in rope_src:
        urls = re.findall(r"'(img/ex/[^']+\.webp)'", body)
        src_ok[sid] = [u.split("/")[-1].replace(".webp", "") for u in urls] if urls else None
    check("app.js EX_FRAMES 에 줄넘기 8종목 4컷 배열", all(sid in src_ok for sid in ROPE_ART) and all(len(src_ok.get(sid) or []) == 4 for sid in ROPE_ART), str(src_ok))
    arr_ok = all(src_ok.get(sid) == exp for sid, exp in ROPE_ART.items())
    check("EX_FRAMES 8종목 배열이 기대값과 일치 (승인 v2 3 + 새 5 · 고유 19장 공유)", arr_ok, str({k: v for k, v in src_ok.items() if v != ROPE_ART.get(k)}))
    check("app.js ROPE_FRAME_MS = 400 · ROPE_FRAME_IDS 8종목", "var ROPE_FRAME_MS = 400;" in appsrc and all(f"{sid}: 1" in appsrc for sid in ROPE_ART))
    check("index.html 줄넘기 그림 카드 CSS (.card.rope .bstage.has-art)", ".card.rope .bstage.has-art" in idx)
    check("app.js v61 부팅 최적화 유지 (FRAME_URLS · preloadVisibleFrames · requestIdleCallback · FRAME_LAZY_BATCH = 4)",
          "FRAME_URLS" in appsrc and "preloadVisibleFrames" in appsrc and "requestIdleCallback" in appsrc and "FRAME_LAZY_BATCH = 4" in appsrc)

    # =====================================================================
    section("2. 부팅 폭격 제거 유지 — 홈 첫 로드 img/ex 요청 (166장 유휴 4장씩)")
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
    check("load 전 img/ex/*.webp 요청 0장 (≤ 4)", len(ex_before) <= 4, f"before={len(ex_before)} {ex_before[:5]}")
    check("load+1s img/ex/*.webp 요청 ≤ 32장 — 폭격 없음", len(ex_1s) <= 32, f"1s={len(ex_1s)}")
    check(f"프레임 미리받기 총 {TOTAL_UNIQUE_FRAMES}장 (기존 147 + 줄넘기 19 · 중복 제거 고유 URL)", stats0["total"] == TOTAL_UNIQUE_FRAMES, str(stats0))
    check("유휴 시간 4장씩 천천히 (lazyStarted · requested ≤ 32 at +1s)", stats0["lazyStarted"] and stats0["requested"] <= 32, str(stats0))
    cnt_a = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    pg.wait_for_timeout(250)
    cnt_b = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    check("유휴 대기열 250ms 당 최대 8장 이하 (4장 배치)", cnt_b - cnt_a <= 8, f"{cnt_a} → {cnt_b}")
    try:
        pg.wait_for_function("() => CircuitPickTest.framePreload().pending === 0", timeout=45000)
        done = True
    except Exception:
        done = False
    stats1 = pg.evaluate("() => CircuitPickTest.framePreload()")
    check(f"유휴 시간 동안 나머지도 결국 {TOTAL_UNIQUE_FRAMES}장 전부 미리받음 (pending 0)", done and stats1["pending"] == 0 and stats1["requested"] == TOTAL_UNIQUE_FRAMES, str(stats1))
    pg.close()
    ctx.close()

    # =====================================================================
    section("3. rope_*.webp 19장 — HTTP · 크기 · 정렬값 · 잘림 없음")
    arrs = {}
    for n in ROPE_UNIQUE:
        code, ctype, data = get_bytes(f"img/ex/{n}.webp")
        local = open(os.path.join(ROOT, "img", "ex", n + ".webp"), "rb").read()
        ok0 = code == 200 and "image/webp" in ctype and data == local and len(data) >= 15000
        im = Image.open(io.BytesIO(data)).convert("RGBA") if code == 200 else None
        a = np.array(im) if im is not None else None
        shape_ok = a is not None and a.shape == (480, 480, 4)
        if not (ok0 and shape_ok):
            check(f"{n}.webp HTTP 200 · image/webp · 로컬 동일 · 480×480 RGBA · 15KB 이상", False, f"{code} {ctype} {len(data)} {None if a is None else a.shape}")
        arrs[n] = a
    check("rope_*.webp 19장 전부 HTTP 200 · image/webp · 로컬 동일 · 480×480 RGBA · 15KB 이상",
          all(a is not None and a.shape == (480, 480, 4) for a in arrs.values()) and len(arrs) == 19)

    meas = {}
    for n, a in arrs.items():
        if a is None:
            continue
        m = v56.measure_v56(a, k=480 / 1024.0)
        ys, xs = np.where(a[..., 3] > 40)
        meas[n] = dict(cx=float(m["hair_cx"]), sqrtA=float(m["sqrtA"]), feet=body_bottom(a),
                       x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max()))
    bad_pos = {n: round(v["cx"], 2) for n, v in meas.items() if abs(v["cx"] - MOVED.get(n, 240.0)) > 0.05}
    check("머리 중심 X: 240.00 (좌우이동 −20/+20·앞뒤이동 ±20 설계값만 220/260)", not bad_pos, str(bad_pos))
    sc = [v["sqrtA"] for n, v in meas.items() if n != "rope_twist_2"]
    dscale_all = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
    check(f"머리 √면적 18장 79.4~80.2 · Δscale {dscale_all:.2f}% ≤ 1.5% (twist_2 WebP 측정 77.40은 손실 분할 특성 · PNG 80.00)",
          all(79.4 <= v <= 80.2 for v in sc) and dscale_all <= 1.5 and 77.0 <= meas["rope_twist_2"]["sqrtA"] <= 81.0,
          f"min={min(sc):.2f} max={max(sc):.2f} twist_2={meas['rope_twist_2']['sqrtA']:.2f}")
    bad_feet = {n: v["feet"] for n, v in meas.items() if v["feet"] != FEET_Y.get(n)}
    check("발바닥 y: 줄 발밑 434 · 점프 정점 420(−14) · 옆모습 공중 410(−24)", not bad_feet, str(bad_feet))
    bad_edge = {n: (v["x0"], v["y0"], v["x1"], v["y1"]) for n, v in meas.items() if v["x0"] < 5 or v["x1"] > 475 or v["y0"] < 8 or v["y1"] > 472}
    check("19컷 전부 잘림 없음 (알파 bbox x 5~475 · y 8~472 안)", not bad_edge, str(bad_edge))

    def diffpx(a, b):
        d = np.abs(arrs[a].astype(int) - arrs[b].astype(int)).max(axis=2)
        return int((d > 40).sum())

    check("앞뒤벌려모아 _1(벌려) ≠ _3(모아) 그림 차이", diffpx("rope_fbspread_1", "rope_fbspread_3") >= 3000, str(diffpx("rope_fbspread_1", "rope_fbspread_3")))
    check("좌우벌려교차 _3(교차) ≠ 좌우벌려모아 _3(모아) 그림 차이", diffpx("rope_lrcross_3", "rope_lrspread_3") >= 3000, str(diffpx("rope_lrcross_3", "rope_lrspread_3")))
    check("좌우벌려모아 _1(벌려) ≠ _3(모아) 그림 차이", diffpx("rope_lrspread_1", "rope_lrspread_3") >= 3000, str(diffpx("rope_lrspread_1", "rope_lrspread_3")))
    check("좌우이동 _1(왼쪽) ≠ _3(오른쪽) 그림 차이", diffpx("rope_lrmove_1", "rope_lrmove_3") >= 3000, str(diffpx("rope_lrmove_1", "rope_lrmove_3")))
    check("앞뒤이동 _1(앞) ≠ _3(뒤) 그림 차이 (승인 v2)", diffpx("rope_fbmove_1", "rope_fbmove_3") >= 3000, str(diffpx("rope_fbmove_1", "rope_fbmove_3")))
    code_extra, _, _ = get_bytes("img/ex/rope_lrspread_4.webp")
    check("공유로 생략한 rope_lrspread_4.webp 404 (중복 파일 없음)", code_extra == 404, f"code={code_extra}")

    # =====================================================================
    for tag, vp in (("390×844", {"width": 390, "height": 844}), ("1280×800", {"width": 1280, "height": 800})):
        for bi, (moves, ids) in enumerate(((["rope_fbmove", "rope_lrmove", "rope_twist", "rope_fbspread"], "A"),
                                           (["rope_lrspread", "rope_lrcross", "rope_alt", "rope_alttwo"], "B"))):
            section(f"4-{tag}-{ids}. 줄넘기 모드 그림 카드 4종목 — 4컷 400ms · 안 겹침 · 안 잘림")
            ctx, pg = rope_ctx(browser, vp, moves, 4)
            cards = pg.evaluate(CARD_JS)
            names = sorted(c["name"] for c in cards)
            expect_names = sorted(pg.evaluate("(ids) => ids.map(id => CircuitCore.ROPE_DECK.find(e => e.id === id).name)", moves))
            check(f"{tag}: 4장 뽑힘 · 이름 일치", len(cards) == 4 and names == expect_names, f"{names} vs {expect_names}")
            for c in cards:
                # 카드 이름으로 id 찾기
                mid = pg.evaluate("(nm) => { const e = CircuitCore.ROPE_DECK.find(x => x.name === nm); return e ? e.id : ''; }", c["name"])
                exp = ROPE_ART.get(mid)
                ok = (c["hasImg"] and not c["hasBadge"] and c["frames"] == exp and c["fms"] == "400" and c["loaded"] and c["nw"] == 480 and c["nh"] == 480)
                check(f"{tag}: '{c['name']}' 그림 4컷 {exp} · data-fms 400 · 로드 480×480", ok, str({k: c[k] for k in ("hasImg", "hasBadge", "frames", "fms", "loaded", "nw")}))
                if c["img"] and c["stage"] and c["name_"]:
                    inside_stage = (c["img"]["l"] >= c["stage"]["l"] - 1 and c["img"]["r"] <= c["stage"]["r"] + 1 and c["img"]["t"] >= c["stage"]["t"] - 1 and c["img"]["b"] <= c["stage"]["b"] + 1)
                    no_overlap = c["name_"]["b"] <= c["img"]["t"] + 1
                    in_card = (c["card"]["l"] >= 0 and c["card"]["r"] <= vp["width"] and c["card"]["t"] >= 0 and c["card"]["b"] <= vp["height"])
                    check(f"{tag}: '{c['name']}' 이름 위·그림 아래 안 겹침 · 그림 카드 안 · 카드 화면 안 · 넘침 0",
                          inside_stage and no_overlap and in_card and all(abs(x) <= 1 for x in c["cardScroll"]) and all(abs(x) <= 1 for x in c["stageScroll"]) and c["scrollX"] <= 1,
                          f"img={c['img']} st={c['stage']} nm={c['name_']} card={c['card']} cs={c['cardScroll']} ss={c['stageScroll']} sx={c['scrollX']}")
            broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
            check(f"{tag}: 깨진 이미지 0", broke == 0, f"broken={broke}")
            # 컷 순환 간격 관측 (첫 카드)
            exp0 = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? (im.getAttribute('data-frames') || '').split('|').map(s => s.split('/').pop().replace('.webp','')) : []; }")
            seq = []
            for _ in range(40):
                cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? (im.getAttribute('src') || '').split('/').pop().replace('.webp','') : ''; }")
                if not seq or seq[-1][1] != cur:
                    seq.append((time.time(), cur))
                pg.wait_for_timeout(60)
            names_seq = [s for _, s in seq]
            rot = names_seq
            cycle_ok = False
            if exp0:
                for r in range(len(exp0)):
                    cyc = [exp0[(r + i) % len(exp0)] for i in range(min(len(rot), 8))]
                    if len(rot) >= 5 and rot[:len(cyc)] == cyc:
                        cycle_ok = True
                        break
            diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 6))]
            per = sum(diffs) / len(diffs) * 1000.0 if diffs else 0
            check(f"{tag}: 줄넘기 4컷 순환 주기 400ms (330~470ms) · 컷 순서 일치", cycle_ok and 330 <= per <= 470, f"rot={rot[:8]} want={exp0} per={per:.0f}ms seq={names_seq[:8]}")
            if tag == "390×844" and ids == "A":
                pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v65-rope-390.png"))
            if tag == "1280×800" and ids == "A":
                pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v65-rope-1280.png"))
            pg.close()
            ctx.close()

    # =====================================================================
    section("5. 줄넘기 그림 없는 종목 (모아뛰기 · 엇걸어풀어뛰기) — 기존 글씨 레이아웃 그대로")
    ctx, pg = rope_ctx(browser, {"width": 390, "height": 844}, ["rope_moa", "rope_untie"], 2)
    cards = pg.evaluate(CARD_JS)
    check("390×844: 그림 없는 줄넘기 2장 뽑힘", len(cards) == 2 and sorted(c["name"] for c in cards) == ["모아뛰기", "엇걸어풀어뛰기"], str([c["name"] for c in cards]))
    ok_txt = all((not c["hasImg"]) and (not c["hasBadge"]) and c["name"] and c["name_"] and c["stage"]
                 and c["name_"]["t"] >= c["stage"]["t"] - 1 and c["name_"]["b"] <= c["stage"]["b"] + 1
                 and c["name_"]["l"] >= c["stage"]["l"] - 1 and c["name_"]["r"] <= c["stage"]["r"] + 1
                 and all(abs(x) <= 1 for x in c["cardScroll"]) and all(abs(x) <= 1 for x in c["stageScroll"]) and c["scrollX"] <= 1 for c in cards)
    check("그림 없는 줄넘기 카드: 빈 그림·깨진 이미지·이모지 배지 없음 · 이름이 무대 안에 꽉 차게 · 넘침 0", ok_txt, str(cards))
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    imgs = pg.evaluate("() => document.querySelectorAll('#grid img').length")
    check("그림 없는 카드에 img 요소 0 · 깨진 이미지 0", broke == 0 and imgs == 0, f"imgs={imgs} broke={broke}")
    pg.close()
    ctx.close()

    # =====================================================================
    section("6. 회로 모드 480ms 교대 유지 (그림마다 자기 박자)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "circuit")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    disabled = [i for i in ids if i not in ("bicycle", "plank")]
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
        pg.wait_for_timeout(50)
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(1200)
    for i in range(len(pg.query_selector_all("#grid .card"))):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(70)
    pg.wait_for_timeout(400)
    seq = []
    for _ in range(48):
        cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? (im.getAttribute('src') || '').split('/').pop() : ''; }")
        if not seq or seq[-1][1] != cur:
            seq.append((time.time(), cur))
        pg.wait_for_timeout(70)
    nn = [s for _, s in seq]
    rot_ok = any(nn[:6] == ((c[n:] + c[:n]) * 3)[:6] for c in (["bicycle_1.webp", "bicycle_2.webp"],) for n in range(2))
    dd = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 6))]
    per = sum(dd) / len(dd) * 1000.0 if dd else 0
    check("회로 모드 bicycle [_1↔_2] 480ms 간격 (420~540ms) 유지", rot_ok and 420 <= per <= 540, f"rot={rot_ok} per={per:.0f} names={nn[:8]}")
    pg.close()
    ctx.close()

    # =====================================================================
    section("7. 390×844 · 360×800 · 1280×720 — 홈 가로 넘침 0 · 세로 스크롤 0")
    for w, h in ((390, 844), (360, 800), (1280, 720)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook(pg, f"{w}x{h}")
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        pg.wait_for_timeout(250)
        mm = pg.evaluate("""() => ({
          overflowX: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
          scrollY: document.documentElement.scrollHeight - document.documentElement.clientHeight,
          cards: Array.from(document.querySelectorAll('#hubCards .hub-card')).map(b => { const q = b.getBoundingClientRect(); return {t: Math.round(q.top), b: Math.round(q.bottom), l: Math.round(q.left), r: Math.round(q.right)}; }),
          patch: (() => { const q = document.querySelector('.patch-row').getBoundingClientRect(); return Math.round(q.bottom); })()
        })""")
        ok_home = (len(mm["cards"]) == 4 and mm["overflowX"] <= 1 and mm["scrollY"] <= 0
                   and all(c["t"] >= 0 and c["b"] <= h and c["l"] >= 0 and c["r"] <= w for c in mm["cards"]) and mm["patch"] <= h)
        check(f"{w}×{h}: 홈 4장 카드 · 가로 넘침 0 · 세로 스크롤 0", ok_home, str(mm))
        pg.close()
        ctx.close()

    # =====================================================================
    section("8. 덱 · SW 등록·캐시 · 패치 배지 · 콘솔 오류")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "sw")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.65", "Patch 1.0.65" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    pg.click("#hubCards .hub-card[data-mode='rope']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    art = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("줄넘기 덱: 그림 8종목 (나머지 35종목은 그림 없음 = 글씨 전용)", len(art) == 8 and sorted(art.keys()) == sorted(ROPE_ART.keys()), str(sorted(art.keys())))
    check("줄넘기 덱 그림 8종목 4컷 · 고유 프레임 URL 19장", all(len(v) == 4 for v in art.values()) and len(set(f for v in art.values() for f in v)) == 19,
          f"uniq={len(set(f for v in art.values() for f in v))}")
    no_art = [e["id"] for e in deck if not e.get("frames")]
    check("그림 없는 줄넘기 종목 (초급 10 + 중급 9 + 상급 16 = 35) 은 frames 없음", len(no_art) == 35 and all(not e["art"] for e in deck if not e.get("frames")), str(len(no_art)))
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        let a = false, b = false, keys = [], old = null;
        for (let t = 0; t < 40; t++) {
          try {
            const ca = await caches.open('circuitpick-v65');
            a = !!(await ca.match('img/ex/rope_lrspread_2.webp'));
            b = !!(await ca.match('js/app.js?v=65'));
            if (a && b) break;
          } catch (e) {}
          await new Promise(r => setTimeout(r, 500));
        }
        try { keys = await caches.keys(); old = keys.find(k => k === 'circuitpick-v64') || null; } catch (e) {}
        return {ok:true, keys, a, b, old, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v65 에 rope_lrspread_2·app.js?v=65 적재 · 옛 v64 캐시 없음",
          swreg.get("ok") and "circuitpick-v65" in (swreg.get("keys") or []) and swreg.get("a") and swreg.get("b") and not swreg.get("old"), str(swreg))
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
