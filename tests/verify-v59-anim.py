#!/usr/bin/env python3
"""
CIRCUIT PICK v59 (Patch 1.0.59) — 와이드 스쿼트 · 플랭크 어깨 터치 4컷 · 누워서 팔다리 교차 4컷
================================================================================================
  1) 버전: Patch 1.0.59 · sw circuitpick-v59 · ?v=59
  2) sw.js 문법 정상 · 프리캐시에 shouldertap_1·_2·_3 · deadbug_1·_2·_3 · sumo_1·_2 포함 · 쉼표 정상
  3) 프레임 8장 HTTP 200 · image/webp · 480×480 RGBA WebP · 라이브 바이트 == 로컬 바이트
  4) sumo: ① 서기 ↔ ② 깊은 앉기 — 머리 꼭대기 79px 하강(50~95px) · Δhead_x 0.00px · Δfloor_y 0px · Δscale ≤1.5%
  5) shouldertap 4컷: ① 양 손 바닥(바닥 닿은 픽셀 2손) ↔ ② 한 손만 바닥 ↔ ④ 반대 한 손만 바닥 · Δhead_x 0 · Δhead_top 0 · Δscale ≤1.5%
  6) deadbug 4컷: ② 앞다리·먼팔 / ④ 뒷다리·가까운팔 — 다리 영역 변경 픽셀 충분 · Δhair_x 0.00px · Δtop 0 · Δfloor_y 0
  7) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니 65세트 · 고유 프레임 141장 · EX_FRAMES.shouldertap [_1,_2,_1,_3] · deadbug [_1,_2,_1,_3] · sumo [_1,_2]
  8) SW 등록·활성 · 캐시 circuitpick-v59 에 shouldertap_3·deadbug_2·sumo_1 적재
  9) 카드 1:1 — sumo 2컷 · shouldertap 4컷 · deadbug 4컷 · 480ms 순환 · layout shift 0 · 깨진 이미지 0
 10) 종목 관리: 76줄 · 그림 76 · 애니 65 · 4컷 8개 · 2컷 54개 · 3컷 3개 · 깨진 <img> 0
 11) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v59-anim.py                              # 로컬 (127.0.0.1:8859)
  python3 tests/verify-v59-anim.py https://.../circuit-pick/     # 라이브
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
PORT = 8859
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

SU_FRAMES = ["img/ex/sumo_1.webp", "img/ex/sumo_2.webp"]
ST_FRAMES = ["img/ex/shouldertap_1.webp", "img/ex/shouldertap_2.webp", "img/ex/shouldertap_1.webp", "img/ex/shouldertap_3.webp"]
DB_FRAMES = ["img/ex/deadbug_1.webp", "img/ex/deadbug_2.webp", "img/ex/deadbug_1.webp", "img/ex/deadbug_3.webp"]
FRAME_FILES = ["sumo_1.webp", "sumo_2.webp", "shouldertap_1.webp", "shouldertap_2.webp", "shouldertap_3.webp",
               "deadbug_1.webp", "deadbug_2.webp", "deadbug_3.webp"]
ANIM_COUNT = 65
TOTAL_UNIQUE_FRAMES = 141


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v54 = _load("v54", "make-ex-art-v54.py")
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


def card_check(browser, keep_id, keep_other, expect_frames, label, shot_name):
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
    n_samples = 44 if len(expect_frames) == 2 else 72
    rot_ok, rot, per, names = observe_cycle(pg, expect_frames, n_samples=n_samples, gap_ms=100)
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
    section("1. 배포 파일 · 버전 (Patch 1.0.59 · circuitpick-v59 · ?v=59)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v59", "const CACHE = 'circuitpick-v59';" in sw)
    check("sw.js 스크립트 ?v=59", all(f"./js/{n}.js?v=59" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 쓰는 프레임 포함 (sumo_1·_2 · shouldertap_1·_2·_3 · deadbug_1·_2·_3)", all(f"./img/ex/{f}" in sw for f in FRAME_FILES),
          str([f for f in FRAME_FILES if f"./img/ex/{f}" not in sw]))
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=59", "js/core.js?v=59" in idx and "js/app.js?v=59" in idx and "js/app.js?v=58" not in idx)
    check("index.html Patch 1.0.59 배지", "Patch 1.0.59" in idx and "Patch 1.0.58" not in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. 프레임 8장 WebP (HTTP 200 · image/webp · 480×480 RGBA · 라이브=로컬 바이트)")
    bad = []
    arrs = {}
    for f in FRAME_FILES:
        code, ctype, data = get_bytes("img/ex/" + f)
        local = open(os.path.join(ROOT, "img", "ex", f), "rb").read()
        headb = data[:12]
        ok = code == 200 and "image/webp" in ctype and len(data) >= 15000 and headb[:4] == b"RIFF" and headb[8:12] == b"WEBP"
        if not ok:
            bad.append((f, code, ctype, len(data)))
        if data and hashlib.sha256(data).hexdigest() != hashlib.sha256(local).hexdigest():
            bad.append((f, "live!=local"))
        if data:
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            if im.size != (480, 480):
                bad.append((f, "size", im.size))
            arrs[f] = np.array(im).astype(int)
    check("8장 모두 200 · image/webp · 480×480 · 로컬 바이트 동일", len(arrs) == 8 and not bad, f"bad={bad}")

    def m54(name):
        a = arrs[name + ".webp"].astype(np.uint8)
        m = v54.measure_head_v54(a)
        bx = np.where((a[..., 3] > 40))
        return dict(cx=m["head_cx"], sqrtA=m["sqrtA"], top=m["head_top"], bottom=int(bx[0].max()), top_px=int(bx[0].min()))

    def m56(name):
        a = arrs[name + ".webp"].astype(np.uint8)
        m = v56.measure_v56(a, k=480 / 1024.0)
        ys = np.where(a[..., 3] > 40)[0]
        return dict(cx=m["hair_cx"], sqrtA=m["sqrtA"], w=int(m["hair_w"]), top=m["head_top"], bottom=int(ys.max()))

    # =====================================================================
    section("3. sumo (와이드 스쿼트) — 서기 ↔ 깊은 앉기 · 머리 79px 하강 · 드리프트")
    if len(arrs) == 8:
        s1, s2 = m54("sumo_1"), m54("sumo_2")
        for nm, m in (("sumo_1", s1), ("sumo_2", s2)):
            print(f"   {nm:10s} head_x={m['cx']:7.2f}  √A={m['sqrtA']:6.2f}  head_top={m['top']:3d}  bbox_top={m['top_px']:3d}  bottom={m['bottom']}")
        dtop = s2["top"] - s1["top"]
        dx = abs(s1["cx"] - s2["cx"])
        dsc = abs(s1["sqrtA"] - s2["sqrtA"]) / ((s1["sqrtA"] + s2["sqrtA"]) / 2) * 100.0
        dfloor = abs(s1["bottom"] - s2["bottom"])
        check("sumo 머리 꼭대기 하강 55~95px (서기↔깊은 앉기, 뚜렷한 높이 차)", 55 <= dtop <= 95, f"{dtop}px")
        check("sumo 높이 차 60px 이상 (서기 bbox 높이 ↔ 앉기 bbox 높이)", (s1["bottom"] - s1["top_px"]) - (s2["bottom"] - s2["top_px"]) >= 60,
              f"{(s1['bottom'] - s1['top_px']) - (s2['bottom'] - s2['top_px'])}px")
        check("sumo Δhead_x = 0.00px (머리 중심 X=240 고정)", round(dx, 2) == 0.0, f"{dx:.2f}px")
        check("sumo Δfloor_y = 0px (바닥선 450 고정)", dfloor == 0, f"{dfloor}px")
        check("sumo 머리 크기 Δscale ≤ 1.5%", dsc <= 1.5, f"{dsc:.2f}%")
        d = (np.abs(arrs["sumo_1.webp"] - arrs["sumo_2.webp"]).max(axis=2) > 80)
        check("sumo ①↔② 서로 다른 그림 (변경 픽셀 ≥ 30,000px)", int(d.sum()) >= 30000, f"{int(d.sum())}px")
        # 두 컷 모두 좌우 대칭 아님(자세 자체는 다름) · 화면 밖 안 잘림
        box_ok = all((a[..., 3] > 40).any() for a in [arrs["sumo_1.webp"], arrs["sumo_2.webp"]])
        xs1 = np.where(arrs["sumo_1.webp"][..., 3] > 40)[1]
        xs2 = np.where(arrs["sumo_2.webp"][..., 3] > 40)[1]
        check("sumo 두 컷 모두 화면 안 (x 5~475)", xs1.min() >= 5 and xs1.max() <= 475 and xs2.min() >= 5 and xs2.max() <= 475,
              f"{xs1.min()}~{xs1.max()} / {xs2.min()}~{xs2.max()}")

    # =====================================================================
    section("4. shouldertap (플랭크 어깨 터치) 4컷 — 중립(양 손 바닥) ↔ 한 손씩 어깨 터치 · 드리프트")
    if len(arrs) == 8:
        st = [m54("shouldertap_1"), m54("shouldertap_2"), m54("shouldertap_3")]
        for nm, m in zip(["shouldertap_1", "shouldertap_2", "shouldertap_3"], st):
            print(f"   {nm:14s} head_x={m['cx']:7.2f}  √A={m['sqrtA']:6.2f}  head_top={m['top']:3d}  bottom={m['bottom']}")
        dx = max(m["cx"] for m in st) - min(m["cx"] for m in st)
        dtop = max(m["top"] for m in st) - min(m["top"] for m in st)
        dsc = (max(m["sqrtA"] for m in st) - min(m["sqrtA"] for m in st)) / (sum(m["sqrtA"] for m in st) / 3) * 100.0
        check("shouldertap Δhead_x = 0.00px (머리 중심 X=335.5 고정)", round(dx, 2) == 0.0, f"{dx:.2f}px")
        check("shouldertap Δhead_top = 0px (머리 꼭대기 y=16 그대로 — 위아래 흔들림 0)", dtop == 0, f"{dtop}px")
        check("shouldertap 머리 크기 Δscale ≤ 1.5%", dsc <= 1.5, f"{dsc:.2f}%")
        # 바닥에 닿은 손: y>=420 띠 픽셀 수 — 중립=양 손(≈2.4k) · ②는 먼 손만(≈0.7k) · ④는 가까운 손만(≈1.7k)
        band = {}
        for nm in ["shouldertap_1", "shouldertap_2", "shouldertap_3"]:
            al = arrs[nm + ".webp"][..., 3] > 40
            band[nm] = dict(all=int(al[420:].sum()),
                            near=int(al[420:, 220:330].sum()),
                            far=int(al[420:, 340:450].sum()))
            print(f"   {nm:14s} 바닥 띠(y≥420) 픽셀 전체 {band[nm]['all']} · 가까운손(220~330) {band[nm]['near']} · 먼손(340~450) {band[nm]['far']}")
        b1, b2, b3 = band["shouldertap_1"], band["shouldertap_2"], band["shouldertap_3"]
        check("① 중립: 두 손 모두 바닥 (가까운손·먼손 띠 픽셀 모두 ≥ 500)", b1["near"] >= 500 and b1["far"] >= 500, str(b1))
        check("② 오른손 터치: 가까운 손이 들려 바닥에서 빠짐 (가까운손 띠 < 80)", b2["near"] < 80 and b2["far"] >= 500, str(b2))
        check("④ 왼손 터치: 반대로 먼 손이 들려 바닥에서 빠짐 (먼손 띠 < 80)", b3["far"] < 80 and b3["near"] >= 500, str(b3))
        for nm, m in zip(["shouldertap_1", "shouldertap_2", "shouldertap_3"], st):
            pass
        d12 = (np.abs(arrs["shouldertap_1.webp"] - arrs["shouldertap_2.webp"]).max(axis=2) > 80)
        d13 = (np.abs(arrs["shouldertap_1.webp"] - arrs["shouldertap_3.webp"]).max(axis=2) > 80)
        d23 = (np.abs(arrs["shouldertap_2.webp"] - arrs["shouldertap_3.webp"]).max(axis=2) > 80)
        check("①↔② (오른손 터치) 변경 픽셀 ≥ 8,000px", int(d12.sum()) >= 8000, f"{int(d12.sum())}px")
        check("①↔④ (왼손 터치) 변경 픽셀 ≥ 8,000px", int(d13.sum()) >= 8000, f"{int(d13.sum())}px")
        check("②↔④ 서로 다른 손 터치 (변경 픽셀 ≥ 15,000px)", int(d23.sum()) >= 15000, f"{int(d23.sum())}px")
        check("②↔④ 상체(어깨·팔) 영역 변경 집중 (y 140~420 ≥ 60%)", int(d23[140:420].sum()) >= int(d23.sum()) * 0.60,
              f"{int(d23[140:420].sum())}/{int(d23.sum())}")
        # ②·④ 모두 머리·얼굴 영역(y<140)은 거의 그대로
        check("②·④ 어깨 터치 중 머리·얼굴(y<140) 변경 < 300px", int(d12[:140].sum()) < 300 and int(d13[:140].sum()) < 300,
              f"12:{int(d12[:140].sum())} 13:{int(d13[:140].sum())}")
        ys, xs = np.where(arrs["shouldertap_1.webp"][..., 3] > 40)
        check("shouldertap 3장 모두 화면 안 (x 5~475 · y ≥ 8)", xs.min() >= 5 and xs.max() <= 475 and ys.min() >= 8, f"x{xs.min()}~{xs.max()} y{ys.min()}")

    # =====================================================================
    section("5. deadbug (누워서 팔다리 교차) 4컷 — ② 앞다리 ↓·먼팔 / ④ 뒷다리 ↓·가까운팔 · 드리프트")
    if len(arrs) == 8:
        db = [m56("deadbug_1"), m56("deadbug_2"), m56("deadbug_3")]
        for nm, m in zip(["deadbug_1", "deadbug_2", "deadbug_3"], db):
            print(f"   {nm:10s} hair_x={m['cx']:7.2f}  hair_w={m['w']:3d}  √A={m['sqrtA']:6.2f}  hair_top={m['top']:3d}  bottom={m['bottom']}")
        dx = max(m["cx"] for m in db) - min(m["cx"] for m in db)
        dtop = max(m["top"] for m in db) - min(m["top"] for m in db)
        dfloor = max(m["bottom"] for m in db) - min(m["bottom"] for m in db)
        check("deadbug Δhair_x = 0.00px (머리카락 중심 X=90 고정)", round(dx, 2) == 0.0, f"{dx:.2f}px")
        check("deadbug Δhair_top = 0px (머리카락 꼭대기 y=330 그대로)", dtop == 0, f"{dtop}px")
        check("deadbug Δfloor_y = 0px (바닥선 450 고정)", dfloor == 0, f"{dfloor}px")
        check("deadbug 중립↔② 머리 크기 √A Δ ≤ 1.5% (같은 캔버스 공유 변환)", abs(db[0]["sqrtA"] - db[1]["sqrtA"]) / db[0]["sqrtA"] * 100 <= 1.5,
              f"{(db[0]['sqrtA'] - db[1]['sqrtA']) / db[0]['sqrtA'] * 100:.2f}%")
        d12 = (np.abs(arrs["deadbug_1.webp"] - arrs["deadbug_2.webp"]).max(axis=2) > 80)
        d13 = (np.abs(arrs["deadbug_1.webp"] - arrs["deadbug_3.webp"]).max(axis=2) > 80)
        d23 = (np.abs(arrs["deadbug_2.webp"] - arrs["deadbug_3.webp"]).max(axis=2) > 80)
        print(f"   변경 픽셀 1→2: {int(d12.sum())} (팔 y<340 {int(d12[:340].sum())} · 다리 y≥340 {int(d12[340:].sum())}) · "
              f"1→3: {int(d13.sum())} (팔 {int(d13[:340].sum())} · 다리 {int(d13[340:].sum())}) · 2↔3: {int(d23.sum())}")
        check("deadbug ①↔②: 앞다리 영역(y≥340) 변경 ≥ 8,000px (앞다리가 확실히 내려옴)", int(d12[340:].sum()) >= 8000, f"{int(d12[340:].sum())}px")
        check("deadbug ①↔④: 뒷다리 영역(y≥340) 변경 ≥ 8,000px (반대 다리 내려옴)", int(d13[340:].sum()) >= 8000, f"{int(d13[340:].sum())}px")
        check("deadbug ①↔②: 팔 영역(y<340) 변경 ≥ 3,000px (먼팔이 머리 위로)", int(d12[:340].sum()) >= 3000, f"{int(d12[:340].sum())}px")
        check("deadbug ①↔④: 팔 영역(y<340) 변경 ≥ 3,000px (가까운팔이 머리 위로)", int(d13[:340].sum()) >= 3000, f"{int(d13[:340].sum())}px")
        check("deadbug ②↔④ 서로 다른 다리·팔 (변경 픽셀 ≥ 15,000px)", int(d23.sum()) >= 15000, f"{int(d23.sum())}px")
        xs = np.where(arrs["deadbug_3.webp"][..., 3] > 40)[1]
        check("deadbug ④(가장 넓은 컷) 화면 안 (x 5~475)", xs.min() >= 5 and xs.max() <= 475, f"x{xs.min()}~{xs.max()}")

    # =====================================================================
    section("6. 덱 65세트 · 배열 · SW 등록·캐시")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.59", "Patch 1.0.59" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트 유지", len(anim_deck) == ANIM_COUNT, str(len(anim_deck)))
    check("sumo 2컷 배열 [sumo_1, sumo_2]", anim_deck.get("sumo") == SU_FRAMES, str(anim_deck.get("sumo")))
    check("shouldertap 4컷 배열 [shouldertap_1, _2, _1, _3]", anim_deck.get("shouldertap") == ST_FRAMES, str(anim_deck.get("shouldertap")))
    check("deadbug 4컷 배열 [deadbug_1, _2, _1, _3]", anim_deck.get("deadbug") == DB_FRAMES, str(anim_deck.get("deadbug")))
    uniq = set(f for fs in anim_deck.values() for f in fs)
    check(f"프레임 고유 파일 {TOTAL_UNIQUE_FRAMES}장 (v58 140 + shouldertap_3)", len(uniq) == TOTAL_UNIQUE_FRAMES, str(len(uniq)))
    su_entry = [e for e in deck if e["id"] == "sumo"]
    st_entry = [e for e in deck if e["id"] == "shouldertap"]
    db_entry = [e for e in deck if e["id"] == "deadbug"]
    check("이름 유지: 와이드 스쿼트 · 플랭크 어깨 터치 · 누워서 팔다리 교차",
          bool(su_entry) and su_entry[0]["name"] == "와이드 스쿼트" and bool(st_entry) and st_entry[0]["name"] == "플랭크 어깨 터치"
          and bool(db_entry) and db_entry[0]["name"] == "누워서 팔다리 교차")
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let hasSt3 = null, hasDb2 = null, hasSu1 = null, hasOld = null;
        try {
          const c = await caches.open('circuitpick-v59');
          hasSt3 = !!(await c.match('img/ex/shouldertap_3.webp'));
          hasDb2 = !!(await c.match('img/ex/deadbug_2.webp'));
          hasSu1 = !!(await c.match('img/ex/sumo_1.webp'));
          hasOld = !!(await c.match('img/ex/shouldertap_old.webp'));
        } catch (e) {}
        return {ok:true, keys, hasSt3, hasDb2, hasSu1, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v59 에 shouldertap_3·deadbug_2·sumo_1 적재",
          swreg.get("ok") and "circuitpick-v59" in (swreg.get("keys") or []) and swreg.get("hasSt3") and swreg.get("hasDb2") and swreg.get("hasSu1"),
          str(swreg))
    pg.close()

    # =====================================================================
    section("7. 카드 1:1 — sumo 2컷 · shouldertap 4컷 · deadbug 4컷 · 480ms 순환 · layout shift 0")
    sfx = "-live" if LIVE else ""
    card_check(browser, "sumo", "plank", SU_FRAMES, "sumo", f"cp-v59{sfx}-sumo-cards.png")
    card_check(browser, "shouldertap", "plank", ST_FRAMES, "shouldertap", f"cp-v59{sfx}-shouldertap-cards.png")
    card_check(browser, "deadbug", "plank", DB_FRAMES, "deadbug", f"cp-v59{sfx}-deadbug-cards.png")

    # =====================================================================
    section("8. 종목 관리 미리보기 · 깨진 <img> 0")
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
      const four = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 4);
      const three = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 3);
      const two = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 2);
      const st = imgs.find(i => (i.getAttribute('data-frames') || '').startsWith('img/ex/shouldertap_1.webp|'));
      const db = imgs.find(i => (i.getAttribute('data-frames') || '').startsWith('img/ex/deadbug_1.webp|'));
      const su = imgs.find(i => (i.getAttribute('data-frames') || '').startsWith('img/ex/sumo_1.webp|'));
      return { rows: rows.length, imgs: imgs.length, anim: anim.length, four: four.length, three: three.length, two: two.length,
               st: st ? st.getAttribute('data-frames').split('|') : [], db: db ? db.getAttribute('data-frames').split('|') : [],
               su: su ? su.getAttribute('data-frames').split('|') : [],
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length };
    }""")
    check("종목 관리: 기본 76줄 · 그림 썸네일 76 · 깨진 <img> 0", mgr["rows"] == 76 and mgr["imgs"] == 76 and mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    check("종목 관리: 애니메이션 65개 · 4컷 8개 · 3컷 3개 · 2컷 54개 (shouldertap 2→4컷)", mgr["anim"] == 65 and mgr["four"] == 8 and mgr["three"] == 3 and mgr["two"] == 54, str(mgr))
    check("종목 관리: shouldertap 4컷 · deadbug 4컷 · sumo 2컷 썸네일", mgr["st"] == ST_FRAMES and mgr["db"] == DB_FRAMES and mgr["su"] == SU_FRAMES,
          f"st={mgr.get('st')} db={mgr.get('db')} su={mgr.get('su')}")
    pg3.screenshot(path=os.path.join(DOWNLOADS, f"cp-v59{sfx}-mgr.png"))
    pg3.close()

    # =====================================================================
    section("9. 폰 화면 가로 넘침 없음 · 콘솔 오류")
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
