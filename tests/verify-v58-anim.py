#!/usr/bin/env python3
"""
CIRCUIT PICK v58 (Patch 1.0.58) — heeltouch 2컷 반복 · reverselunge 4컷 순환
================================================================================================
  1) 버전: Patch 1.0.58 · sw circuitpick-v58 · ?v=58
  2) sw.js 문법 정상 · 프리캐시에 쓰는 프레임만(heeltouch_1·_2 / reverselunge_1·_3·_5) · 뺀 프레임(heeltouch_3 · reverselunge_2·_4) 없음 · 쉼표 정상
  3) 서비스워커 등록·활성 · 캐시 circuitpick-v58 적재 (heeltouch_2 · reverselunge_3 있고 heeltouch_3 없음)
  4) 프레임 5장 HTTP 200 · image/webp · 480×480 RGBA WebP · 라이브 바이트 == 로컬 바이트
  5) heeltouch 2컷: _1 ≠ _2 · 팔·뒤꿈치 영역 변경 픽셀 충분(움직임 뚜렷) · 드리프트 Δhair_x 0.00px · Δfloor_y 0px · Δscale ≤1%
  6) reverselunge 4컷: ④(_5) = ②(_3) x=240 정확 미러(shift 0) · 드리프트 Δhead_x 0.00px · Δfloor_y 0px · Δscale ≤1%
  7) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니 65세트 · 고유 프레임 140장 · EX_FRAMES.heeltouch [_1,_2] · EX_FRAMES.reverselunge [_1,_3,_1,_5]
  8) 카드 1:1 heeltouch — data-frames 2컷 [_1|_2] · 로드 · 480ms ①↔② 순환 · layout shift 0 · 깨진 이미지 0
  9) 카드 1:1 reverselunge — data-frames 4컷 [_1|_3|_1|_5] · 로드 · 480ms ①→②→③→④ 순환 · layout shift 0 · 깨진 이미지 0
 10) 종목 관리: 76줄 · 그림 76 · 애니 65 · 4컷 썸네일 1개(reverselunge) · 2컷 썸네일 1개(heeltouch) · 깨진 <img> 0
 11) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v58-anim.py                              # 로컬 (127.0.0.1:8858)
  python3 tests/verify-v58-anim.py https://.../circuit-pick/     # 라이브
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
PORT = 8858
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

HT_FRAMES = ["img/ex/heeltouch_1.webp", "img/ex/heeltouch_2.webp"]
RL_FRAMES = ["img/ex/reverselunge_1.webp", "img/ex/reverselunge_3.webp",
             "img/ex/reverselunge_1.webp", "img/ex/reverselunge_5.webp"]
FRAME_FILES = ["heeltouch_1.webp", "heeltouch_2.webp", "reverselunge_1.webp", "reverselunge_3.webp", "reverselunge_5.webp"]
REMOVED = ["heeltouch_3.webp", "reverselunge_2.webp", "reverselunge_4.webp"]
ANIM_COUNT = 65
TOTAL_UNIQUE_FRAMES = 140  # v57 143 − heeltouch_3 · reverselunge_2 · reverselunge_4


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v56 = _load("v56", "make-ex-art-v56.py")
v57 = _load("v57", "make-ex-art-v57.py")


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
    for _ in range(14):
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


def observe_cycle(pg, expect_files, n_samples=72, gap_ms=100):
    """480ms 순환을 100ms 간격으로 샘플 → (회전 일치 여부, 회전 배열, 평균 간격 ms, 관측 이름 목록)"""
    seq = []
    for _ in range(n_samples):
        cur = pg.evaluate("() => { const img = document.querySelector('#grid img[data-frames]'); return img ? img.getAttribute('src') : ''; }")
        name = cur.split("/")[-1]
        if not seq or seq[-1][1] != name:
            seq.append((time.time(), name))
        pg.wait_for_timeout(gap_ms)
    names = [s for _, s in seq]
    base = [f.split("/")[-1] for f in expect_files]
    m = len(base)
    rot_ok = False
    rot = None
    if len(names) >= 2 * m:
        for r in range(m):
            cand = base[r:] + base[:r]
            if names[:2 * m] == (cand * 2)[:2 * m]:
                rot_ok = True
                rot = cand
                break
    per = None
    if rot_ok and len(seq) >= 5:
        diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, len(seq) - 1)]
        if diffs:
            per = sum(diffs) / len(diffs) * 1000.0
    return rot_ok, rot, per, names[:14]


def card_check(browser, keep_id, keep_other, expect_frames, label, shot_name, six_or_four_count, browser_label):
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, label)
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    set_only(pg, [keep_id, keep_other])
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg)
    choose_diff(pg, "all")
    set_count(pg, 2)
    draw_and_flip(pg)
    info = pg.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
      const img = card.querySelector('img.ex-art');
      const badge = card.querySelector('.ex-badge');
      return { frames: img ? (img.getAttribute('data-frames') || '') : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false,
               badge: badge ? badge.textContent : '' };
    })""")
    fi = [c for c in info if c["frames"]]
    ok = len(fi) == 1 and fi[0]["frames"].split("|") == expect_frames and fi[0]["loaded"] and not fi[0]["badge"]
    check(f"{label} 카드 data-frames {len(expect_frames)}컷 [{ '|'.join(f.split('/')[-1] for f in expect_frames) }] · 로드 · 이모지 배지 없음", ok, str(info))
    broken = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check(f"{label} 카드 깨진 이미지 0", broken == 0, f"broken={broken}")
    before = pg.evaluate("() => { const i = document.querySelector('#grid img[data-frames]'); return i.getBoundingClientRect().toJSON(); }")
    rot_ok, rot, per, names = observe_cycle(pg, expect_frames, n_samples=72, gap_ms=100)
    after = pg.evaluate("() => { const i = document.querySelector('#grid img[data-frames]'); return i.getBoundingClientRect().toJSON(); }")
    shift = max(abs(after[k] - before[k]) for k in ("x", "y", "width", "height"))
    print(f"   순환 {rot} · 간격 {per if per is None else round(per)}ms · shift {shift:.2f}px · 관측 {names}")
    seq_txt = "→".join(f.split("_")[-1].replace(".webp", "") for f in expect_frames)
    check(f"{label} {len(expect_frames)}컷 순환 순서 [{seq_txt}] 일치", rot_ok, str(names))
    check(f"{label} 컷 전환 간격 420~540ms (480ms 순환)", per is not None and 420 <= per <= 540, f"per={per}")
    check(f"{label} 프레임이 바뀌어도 카드 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"shift={shift:.2f}px")
    pg.screenshot(path=os.path.join(DOWNLOADS, shot_name))
    pg.close()


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.58 · circuitpick-v58 · ?v=58)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v58", "const CACHE = 'circuitpick-v58';" in sw)
    check("sw.js 스크립트 ?v=58", all(f"./js/{n}.js?v=58" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 쓰는 프레임 포함 (heeltouch_1·_2 · reverselunge_1·_3·_5)", all(f"./img/ex/{f}" in sw for f in FRAME_FILES),
          str([f for f in FRAME_FILES if f"./img/ex/{f}" not in sw]))
    check("sw.js 뺀 프레임 없음 (heeltouch_3 · reverselunge_2 · reverselunge_4)", all(f"./img/ex/{f}" not in sw for f in REMOVED),
          str([f for f in REMOVED if f"./img/ex/{f}" in sw]))
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception as e:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=58", "js/core.js?v=58" in idx and "js/app.js?v=58" in idx and "js/app.js?v=57" not in idx)
    check("index.html Patch 1.0.58 배지", "Patch 1.0.58" in idx and "Patch 1.0.57" not in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. 프레임 5장 WebP (HTTP 200 · image/webp · 480×480 RGBA · 라이브=로컬 바이트)")
    bad = []
    arrs = {}
    for f in FRAME_FILES:
        code, ctype, data = get_bytes("img/ex/" + f)
        local = open(os.path.join(ROOT, "img", "ex", f), "rb").read()
        headb = data[:12]
        minb = 8000 if f.startswith("heeltouch") else 15000
        ok = code == 200 and "image/webp" in ctype and len(data) >= minb and headb[:4] == b"RIFF" and headb[8:12] == b"WEBP"
        if not ok:
            bad.append((f, code, ctype, len(data)))
        if data and hashlib.sha256(data).hexdigest() != hashlib.sha256(local).hexdigest():
            bad.append((f, "live!=local"))
        if data:
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            if im.size != (480, 480):
                bad.append((f, "size", im.size))
            arrs[f] = np.array(im).astype(int)
    check("5장 모두 200 · image/webp · 480×480 · 로컬 바이트 동일", len(arrs) == 5 and not bad, f"bad={bad}")

    # =====================================================================
    section("3. heeltouch 2컷 — 같은쪽 손→같은쪽 뒤꿈치 움직임 · 드리프트")
    if len(arrs) == 5:
        a = arrs["heeltouch_1.webp"]
        b = arrs["heeltouch_2.webp"]
        d = np.abs(a - b).max(axis=2)
        moved = d > 80
        main = moved.copy()
        main[:, :260] = False
        main[:340, :] = False
        ys, xs = np.where(main)
        print(f"   heeltouch ①→② 변경 픽셀 {int(moved.sum())}px · 팔·뒤꿈치 영역 {int(main.sum())}px · bbox x {xs.min()}~{xs.max()} · y {ys.min()}~{ys.max()}")
        check("heeltouch ①·② 서로 다른 그림 (움직임 있음)", not np.array_equal(a, b))
        check("heeltouch ①→② 움직임 뚜렷: 팔·뒤꿈치 영역 변경 픽셀 ≥ 1,500px", int(main.sum()) >= 1500, f"{int(main.sum())}px")
        # 같은쪽 손→같은쪽 뒤꿈치: 몸통·머리(위쪽 y<330)는 거의 그대로
        upper = d[:330, :] > 120
        check("heeltouch 머리·몸통 고정 (y<330 변경 픽셀 < 300px)", int(upper.sum()) < 300, f"{int(upper.sum())}px")
        # 손→뒤꿈치 이동 구간(x 300~420, 허리 옆 → 같은쪽 뒤꿈치)에 변경 집중
        band = int(main[:, 300:420].sum())
        print(f"   팔·뒤꿈치 이동 구간 x 300~420 변경 픽셀: {band}px")
        check("heeltouch 손→뒤꿈치 이동 구간(x 300~420) 변경 픽셀 ≥ 1,500px", band >= 1500, f"{band}px")
    ms = [v56.measure_saved("heeltouch_1"), v56.measure_saved("heeltouch_2")]
    for m in ms:
        print(f"   {m['name']:14s} hair_x={m['hair_cx']:7.2f}  √A={m['sqrtA']:6.2f}  hair_w={m['hair_w']}  top={m['top']}  bottom={m['bottom']}")
    hx = [m["hair_cx"] for m in ms]
    hs = [m["sqrtA"] for m in ms]
    hdx = max(hx) - min(hx)
    hdsc = (max(hs) - min(hs)) / (sum(hs) / len(hs)) * 100.0
    hdfl = max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms)
    check("heeltouch Δhair_x = 0.00px (머리카락 중심 X=90 고정)", round(hdx, 2) == 0.0, f"{hdx:.2f}px")
    check("heeltouch Δfloor_y = 0px (바닥선 450 고정)", hdfl == 0, f"{hdfl}px")
    check("heeltouch 머리 크기 Δscale ≤ 1%", hdsc <= 1.0, f"{hdsc:.2f}%")

    # =====================================================================
    section("4. reverselunge 4컷 — ④ = ② 정확 미러 · 드리프트")
    if len(arrs) == 5:
        r3 = arrs["reverselunge_3.webp"]
        r5 = arrs["reverselunge_5.webp"]
        r1 = arrs["reverselunge_1.webp"]
        d5 = np.abs(r5 - r3[:, ::-1]).mean()
        check("④ reverselunge_5 = ② reverselunge_3 x=240 정확 미러 (mean diff < 1.0)", d5 < 1.0, f"mean diff {d5:.3f}")
        shifts = []
        fl = r3[:, ::-1]
        best = min((np.abs(np.roll(fl, sh, axis=1) - r5).mean(), abs(sh)) for sh in (-2, -1, 0, 1, 2))[1]
        if best != 0:
            shifts.append(best)
        check("미러 컷 1px 밀림 없음 (shift 0)", not shifts, str(shifts))
        check("① 서기 ≠ ② 런지 (서로 다른 그림)", np.abs(r1 - r3).mean() > 5.0, f"{np.abs(r1 - r3).mean():.2f}")
    per = {q["name"]: q for q in v57.drift()["per"]}
    sel = [per["reverselunge_1"], per["reverselunge_3"], per["reverselunge_5"]]
    for q in sel:
        print(f"   {q['name']:18s} head_x={q['cx']:7.2f}  √A={q['sqrtA']:6.2f}  top={q['top']}  bottom={q['bottom']}")
    rx = [q["cx"] for q in sel]
    rs = [q["sqrtA"] for q in sel]
    rdx = max(rx) - min(rx)
    rdsc = (max(rs) - min(rs)) / (sum(rs) / len(rs)) * 100.0
    rdfl = max(q["bottom"] for q in sel) - min(q["bottom"] for q in sel)
    check("reverselunge Δhead_x = 0.00px (머리 중심 X=240 고정)", rdx == 0.0, f"{rdx:.2f}px")
    check("reverselunge Δfloor_y = 0px (바닥선 450 고정)", rdfl == 0, f"{rdfl}px")
    check("reverselunge 머리 크기 Δscale ≤ 1%", rdsc <= 1.0, f"{rdsc:.2f}%")
    bbox_ok = True
    for f in ["heeltouch_1.webp", "heeltouch_2.webp", "reverselunge_1.webp", "reverselunge_3.webp", "reverselunge_5.webp"]:
        al = np.array(Image.open(os.path.join(ROOT, "img", "ex", f)).convert("RGBA"))[..., 3] > 40
        xs = np.where(al.any(axis=0))[0]
        ys = np.where(al.any(axis=1))[0]
        if not (1 <= xs.min() and 1 <= ys.min() and xs.max() <= 478 and ys.max() <= 478):
            bbox_ok = False
    check("프레임 5장 모두 화면(480×480) 밖으로 안 잘림", bbox_ok)

    # =====================================================================
    section("5. 덱 65세트 · 2컷/4컷 배열 · SW 등록·캐시")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.58", "Patch 1.0.58" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트 유지", len(anim_deck) == ANIM_COUNT, str(len(anim_deck)))
    check("heeltouch 2컷 배열 [heeltouch_1, heeltouch_2]", anim_deck.get("heeltouch") == HT_FRAMES, str(anim_deck.get("heeltouch")))
    check("reverselunge 4컷 배열 [reverselunge_1, _3, _1, _5]", anim_deck.get("reverselunge") == RL_FRAMES, str(anim_deck.get("reverselunge")))
    uniq = set(f for fs in anim_deck.values() for f in fs)
    check(f"프레임 고유 파일 {TOTAL_UNIQUE_FRAMES}장 (143 → 3장 빠짐)", len(uniq) == TOTAL_UNIQUE_FRAMES, str(len(uniq)))
    ht_entry = [e for e in deck if e["id"] == "heeltouch"]
    rl_entry = [e for e in deck if e["id"] == "reverselunge"]
    check("heeltouch 이름 '누워서 발뒤꿈치 터치' · reverselunge 이름 '뒤로 대각선 런지' 유지",
          bool(ht_entry) and ht_entry[0]["name"] == "누워서 발뒤꿈치 터치" and bool(rl_entry) and rl_entry[0]["name"] == "뒤로 대각선 런지")
    # SW 등록 · 캐시 적재
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let has = null, has3 = null, hasRl = null;
        try {
          const c = await caches.open('circuitpick-v58');
          has = !!(await c.match('img/ex/heeltouch_2.webp'));
          has3 = !!(await c.match('img/ex/heeltouch_3.webp'));
          hasRl = !!(await c.match('img/ex/reverselunge_3.webp'));
        } catch (e) {}
        return {ok:true, keys, has, has3, hasRl, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v58 에 heeltouch_2·reverselunge_3 적재 · heeltouch_3 없음",
          swreg.get("ok") and "circuitpick-v58" in (swreg.get("keys") or []) and swreg.get("has") and swreg.get("hasRl") and swreg.get("has3") is False,
          str(swreg))
    pg.close()

    # =====================================================================
    section("6. 카드 1:1 — heeltouch 2컷 · reverselunge 4컷 · 480ms 순환 · layout shift 0")
    card_check(browser, "heeltouch", "plank", HT_FRAMES, "heeltouch", "cp-v58-cards.png" if not LIVE else "cp-v58-live-cards.png", 2, "ht")
    card_check(browser, "reverselunge", "plank", RL_FRAMES, "reverselunge", "cp-v58-reverselunge-cards.png" if not LIVE else "cp-v58-reverselunge-live-cards.png", 4, "rl")

    # =====================================================================
    section("7. 종목 관리 미리보기 · 깨진 <img> 0")
    pg3 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg3, "mgr")
    pg3.goto(BASE, wait_until="load")
    pg3.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg3)
    pg3.click("#mgrBtn")
    pg3.wait_for_selector("#mgrModal.show", timeout=6000)
    pg3.wait_for_timeout(300)
    try:
        pg3.wait_for_function("() => { const im = Array.from(document.querySelectorAll('#builtinList .mrow img')); return im.length >= 76 && im.every(i => i.naturalWidth > 0); }", timeout=8000)
    except Exception:
        pass
    mgr = pg3.evaluate("""() => {
      const rows = Array.from(document.querySelectorAll('#builtinList .mrow'));
      const imgs = Array.from(document.querySelectorAll('#builtinList .mrow img'));
      const anim = imgs.filter(i => i.getAttribute('data-frames'));
      const six = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 6);
      const four = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 4);
      const two = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 2);
      const ht = imgs.find(i => (i.getAttribute('data-frames') || '').startsWith('img/ex/heeltouch_1.webp|'));
      const rl = imgs.find(i => (i.getAttribute('data-frames') || '').startsWith('img/ex/reverselunge_1.webp|'));
      return { rows: rows.length, imgs: imgs.length, anim: anim.length, six: six.length, four: four.length, two: two.length,
               ht: ht ? ht.getAttribute('data-frames').split('|') : [], rl: rl ? rl.getAttribute('data-frames').split('|') : [],
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length };
    }""")
    check("종목 관리: 기본 76줄 · 그림 썸네일 76 · 깨진 <img> 0", mgr["rows"] == 76 and mgr["imgs"] == 76 and mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    check("종목 관리: 애니메이션 썸네일 65개 · 6컷 0개 · 4컷 7개 · 2컷 55개 (v56의 4컷 4종목 유지)", mgr["anim"] == 65 and mgr["six"] == 0 and mgr["four"] == 7 and mgr["two"] == 55, str(mgr))
    check("종목 관리: heeltouch 썸네일 2컷 · reverselunge 썸네일 4컷", mgr["ht"] == HT_FRAMES and mgr["rl"] == RL_FRAMES, f"ht={mgr.get('ht')} rl={mgr.get('rl')}")
    pg3.screenshot(path=os.path.join(DOWNLOADS, "cp-v58-mgr.png"))
    pg3.close()

    # =====================================================================
    section("8. 폰 화면 가로 넘침 없음 · 콘솔 오류")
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
