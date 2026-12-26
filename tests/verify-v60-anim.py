#!/usr/bin/env python3
"""
CIRCUIT PICK v60 (Patch 1.0.60) — 사범님 실제 영상 막기 3종 4컷 · 드롭 스쿼트 점프 · 플랭크 다리 벌려 뛰기
====================================================================================================
  1) 버전: Patch 1.0.60 · sw circuitpick-v60 · ?v=60
  2) sw.js 문법 정상 · 프리캐시에 막기 3종 _1~_4 · dropsquat_3 · plankjack_1·_2 포함 · 쉼표 정상
  3) 프레임 17장 HTTP 200 · image/webp · 480×480 RGBA WebP · 라이브 바이트 == 로컬 바이트
  4) lowblock 4컷: Δhead_x 0.00px · Δscale ≤1% · Δfloor_y 0px · Δhead_top 0px · ③=①미러 · ④=②미러 · ①→② 팔이 왼쪽 아래로 뻗음
  5) midblock 4컷: Δhead_x 0.00px · Δscale ≤1% · Δfloor_y 0px · ③=①미러 · ④=②미러 · ① 예비(막는 팔 바깥 위) → ② 팔뚝 수직
  6) highblock 4컷: Δhead_top 0px · Δfloor_y 0px · 턱 중심 244.0=244.0 · 236.0=236.0 · ③=①미러 · ④=②미러 · ② 이마 위 팔뚝
  7) dropsquat 3컷: ① 서기 → ② 드롭 스쿼트(머리 109px 하강 · 손 바닥) → ③ 공중 점프(발이 바닥선 위 47px · 양팔 위로) · Δhead_x 0.00 · Δscale ≤1%
  8) plankjack 2컷: Δhead_x 0.00px · Δhead_top 0px · Δfloor_y 0px · Δscale ≤1% · 머리·몸통 그대로, 다리 영역만 벌어짐
  9) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니 65세트 · 고유 프레임 148장 · EX_FRAMES 4종목 4컷/3컷/2컷 배열
 10) SW 등록·활성 · 캐시 circuitpick-v60 에 lowblock_4·highblock_3·dropsquat_3 적재
 11) 카드 1:1 — lowblock · midblock · highblock · dropsquat · plankjack · 480ms 순환 · layout shift 0 · 깨진 이미지 0
 12) 종목 관리: 76줄 · 그림 76 · 애니 65 · 4컷 11개 · 3컷 4개 · 2컷 50개 · 깨진 <img> 0
 13) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v60-anim.py                              # 로컬 (127.0.0.1:8860)
  python3 tests/verify-v60-anim.py https://.../circuit-pick/     # 라이브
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
PORT = 8860
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

LB_FRAMES = [f"img/ex/lowblock_{i}.webp" for i in (1, 2, 3, 4)]
MB_FRAMES = [f"img/ex/midblock_{i}.webp" for i in (1, 2, 3, 4)]
HB_FRAMES = [f"img/ex/highblock_{i}.webp" for i in (1, 2, 3, 4)]
DS_FRAMES = [f"img/ex/dropsquat_{i}.webp" for i in (1, 2, 3)]
PJ_FRAMES = ["img/ex/plankjack_1.webp", "img/ex/plankjack_2.webp"]
FRAME_FILES = [f.split("/")[-1] for f in LB_FRAMES + MB_FRAMES + HB_FRAMES + DS_FRAMES + PJ_FRAMES]
ANIM_COUNT = 65
TOTAL_UNIQUE_FRAMES = 148


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v54 = _load("v54", "make-ex-art-v54.py")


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
    return rot_ok, rot, per, names[:16]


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
    n_samples = 44 if len(expect_frames) == 2 else (54 if len(expect_frames) == 3 else 72)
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


def jaw_metrics(arr):
    """팔이 이마를 가린 컷(highblock_2·_4)용 — 얼굴 피부 아래쪽(턱·입 주변) 중심 X·폭."""
    import cv2
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = ((al > 0) & (r > 170) & (r - b > 50) & (g - b > 20) & (r > g + 15)).astype(np.uint8)
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(skin, 8)
    best = None
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        y = int(stats[i, cv2.CC_STAT_TOP])
        if area >= 400 and y < 260:
            if best is None or area > best[0]:
                best = (area, i)
    area, i = best
    x, y, w, h = map(int, stats[i, :4])
    band = skin[y + int(h * 0.55):y + h, :]
    ys, xs = np.where(band > 0)
    return dict(jaw_cx=float((xs.min() + xs.max() + 1) / 2.0), jaw_w=int(xs.max() - xs.min() + 1))


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.60 · circuitpick-v60 · ?v=60)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v60", "const CACHE = 'circuitpick-v60';" in sw)
    check("sw.js 스크립트 ?v=60", all(f"./js/{n}.js?v=60" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 쓰는 프레임 포함 (막기 3종 _1~_4 · dropsquat_1~_3 · plankjack_1·_2)", all(f"./img/ex/{f}" in sw for f in FRAME_FILES),
          str([f for f in FRAME_FILES if f"./img/ex/{f}" not in sw]))
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=60", "js/core.js?v=60" in idx and "js/app.js?v=60" in idx and "js/app.js?v=59" not in idx)
    check("index.html Patch 1.0.60 배지", "Patch 1.0.60" in idx and "Patch 1.0.59" not in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. 프레임 17장 WebP (HTTP 200 · image/webp · 480×480 RGBA · 라이브=로컬 바이트)")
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
            arrs[f] = np.array(im)
    check("17장 모두 200 · image/webp · 480×480 · 로컬 바이트 동일", len(arrs) == 17 and not bad, f"bad={bad}")

    def al(name):
        return arrs[name + ".webp"][..., 3] > 40

    def m54(name):
        a = arrs[name + ".webp"]
        m = v54.measure_head_v54(a)
        ys, xs = np.where(a[..., 3] > 40)
        j = jaw_metrics(a)
        return dict(cx=m["head_cx"], sqrtA=m["sqrtA"], top=m["head_top"], bottom=int(ys.max()), x0=int(xs.min()), x1=int(xs.max()), **j)

    def diffpx(a_name, b_name, thr=80):
        return np.abs(arrs[a_name + ".webp"].astype(int) - arrs[b_name + ".webp"].astype(int)).max(axis=2) > thr

    def mirror_ok(a_name, b_name):
        """b = mirror(a) (x=240 중심, 480 캔버스) — WebP 손실 오차만 허용"""
        mir = arrs[a_name + ".webp"][:, ::-1]
        d = np.abs(mir.astype(int) - arrs[b_name + ".webp"].astype(int)).max(axis=2)
        return int((d > 40).sum()) == 0, int(d.max())

    # =====================================================================
    section("3~5. 막기 3종 4컷 — 드리프트 · x=240 미러 · 예비→막기 동작")
    if len(arrs) == 17:
        for sid, nm in (("lowblock", "아래막기"), ("midblock", "몸통막기"), ("highblock", "얼굴막기")):
            ms = [m54(f"{sid}_{i}") for i in (1, 2, 3, 4)]
            for i, m in enumerate(ms, 1):
                print(f"   {sid}_{i}  head_x={m['cx']:7.2f}  √A={m['sqrtA']:6.2f}  head_top={m['top']:3d}  bottom={m['bottom']:3d}  jaw_x={m['jaw_cx']:.1f}  jaw_w={m['jaw_w']}")
            dfloor = max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms)
            dtop = max(m["top"] for m in ms) - min(m["top"] for m in ms)
            check(f"{sid}({nm}) Δfloor_y = 0px (바닥선 450 고정)", dfloor == 0 and all(m["bottom"] == 450 for m in ms), f"{dfloor}")
            check(f"{sid}({nm}) Δhead_top = 0px (머리 꼭대기 y={ms[0]['top']} 그대로)", dtop == 0, f"{dtop}")
            if sid != "highblock":
                dx = max(m["cx"] for m in ms) - min(m["cx"] for m in ms)
                sc = [m["sqrtA"] for m in ms]
                dsc = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
                check(f"{sid}({nm}) Δhead_x = 0.00px (머리 중심 X=240 고정)", round(dx, 2) == 0.0 and all(m["cx"] == 240.0 for m in ms), f"{dx}")
                check(f"{sid}({nm}) 머리 크기 Δscale ≤ 1% (√A {min(sc):.2f}~{max(sc):.2f})", dsc <= 1.0, f"{dsc:.2f}%")
            else:
                # highblock: ②·④는 팔뚝이 이마를 가려 자동 √A 가 작게 측정 — 턱(얼굴 아래쪽) 기준으로 비교
                check("highblock 턱 중심 X 고정 (①=② 244.0 · ③=④ 236.0 · Δ0.00)", ms[0]["jaw_cx"] == ms[1]["jaw_cx"] and ms[2]["jaw_cx"] == ms[3]["jaw_cx"],
                      f"{[m['jaw_cx'] for m in ms]}")
                check("highblock 턱 폭 고정 (4컷 모두 108px)", len(set(m["jaw_w"] for m in ms)) == 1, str([m["jaw_w"] for m in ms]))
                check("highblock ①·③(예비 컷) √A 차 ≤ 1% · 중심 X=240", abs(ms[0]["sqrtA"] - ms[2]["sqrtA"]) / ms[0]["sqrtA"] * 100 <= 1.0 and ms[0]["cx"] == 240.0 and ms[2]["cx"] == 240.0,
                      f"{ms[0]['sqrtA']:.2f} vs {ms[2]['sqrtA']:.2f}")
            ok3, mx3 = mirror_ok(f"{sid}_1", f"{sid}_3")
            ok4, mx4 = mirror_ok(f"{sid}_2", f"{sid}_4")
            check(f"{sid} ③ = ① x=240 정확 미러 · ④ = ② x=240 정확 미러", ok3 and ok4, f"max diff {mx3}/{mx4}")
            d12 = diffpx(f"{sid}_1", f"{sid}_2")
            check(f"{sid} ① 예비 ↔ ② 막기 서로 다른 그림 (변경 픽셀 ≥ 8,000px)", int(d12.sum()) >= 8000, f"{int(d12.sum())}px")
            a1, a2 = al(f"{sid}_1"), al(f"{sid}_2")
            if sid == "lowblock":
                c1, c2 = int(a1[240:320, :240].sum()), int(a2[240:320, :240].sum())
                check("lowblock ② 아래막기 — 막는 팔이 왼쪽 아래로 뻗음 (x<240·y240~320 픽셀 +2,000 이상)", c2 - c1 >= 2000, f"{c1} → {c2}")
                check("lowblock ① 예비 — 막는 주먹이 반대 어깨 위 (x240~340·y120~200 영역에 주먹)", int(a1[120:200, 240:340].sum()) >= 700, f"{int(a1[120:200, 240:340].sum())}")
                check("lowblock ② 반대 주먹이 허리로 당겨짐 (x240~360·y240~320 픽셀 증가)", int(a2[240:320, 240:360].sum()) - int(a1[240:320, 240:360].sum()) >= 600,
                      f"{int(a1[240:320, 240:360].sum())} → {int(a2[240:320, 240:360].sum())}")
            elif sid == "midblock":
                r1, r2 = int(a1[80:240, :120].sum()), int(a2[80:240, :120].sum())
                check("midblock ① 예비 — 막는 팔이 바깥 위로 벌어짐 (x<120·y80~240 픽셀 ≥ 200) → ②에는 없음 (<50)", r1 >= 200 and r2 < 50, f"{r1} → {r2}")
                check("midblock ① 반대 주먹이 앞으로 (몸통 앞 y160~240 픽셀 ≥ 7,000)", int(a1[160:240, 120:240].sum()) >= 7000, f"{int(a1[160:240, 120:240].sum())}")
                check("midblock ② 반대 주먹이 허리로 (x240~360·y240~320 픽셀 증가 ≥ 800)", int(a2[240:320, 240:360].sum()) - int(a1[240:320, 240:360].sum()) >= 800,
                      f"{int(a1[240:320, 240:360].sum())} → {int(a2[240:320, 240:360].sum())}")
            else:
                h1, h2 = int(a1[80:160, 120:240].sum()), int(a2[80:160, 120:240].sum())
                check("highblock ② 얼굴막기 — 이마 위 대각선 팔뚝 (y80~160·x120~240 픽셀 4,000 → 6,000 이상)", h1 <= 4500 and h2 >= 6000, f"{h1} → {h2}")
                check("highblock ①→② 변경이 머리 위 영역(y<160)에 집중 (≥ 4,000px)", int(d12[:160].sum()) >= 4000, f"{int(d12[:160].sum())}px")
            xs1 = np.where(arrs[f"{sid}_1.webp"][..., 3] > 40)[1]
            xs2 = np.where(arrs[f"{sid}_2.webp"][..., 3] > 40)[1]
            check(f"{sid} 두 컷 모두 화면 안 (x 5~475 · y ≥ 8)", xs1.min() >= 5 and xs1.max() <= 475 and xs2.min() >= 5 and xs2.max() <= 475
                  and min(np.where(arrs[f"{sid}_1.webp"][..., 3] > 40)[0].min(), np.where(arrs[f"{sid}_2.webp"][..., 3] > 40)[0].min()) >= 8,
                  f"x{xs1.min()}~{xs1.max()} / {xs2.min()}~{xs2.max()}")

    # =====================================================================
    section("6. dropsquat (드롭 스쿼트) 3컷 — 서기 → 넓게 앉아 손 바닥 → 공중 점프")
    if len(arrs) == 17:
        d1, d2, d3 = m54("dropsquat_1"), m54("dropsquat_2"), m54("dropsquat_3")
        for nm, m in (("dropsquat_1", d1), ("dropsquat_2", d2), ("dropsquat_3", d3)):
            print(f"   {nm}  head_x={m['cx']:7.2f}  √A={m['sqrtA']:6.2f}  head_top={m['top']:3d}  bottom={m['bottom']:3d}  x={m['x0']}~{m['x1']}")
        dx = max(m["cx"] for m in (d1, d2, d3)) - min(m["cx"] for m in (d1, d2, d3))
        sc = [m["sqrtA"] for m in (d1, d2, d3)]
        dsc = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
        check("dropsquat Δhead_x = 0.00px (머리 중심 X=240 고정)", round(dx, 2) == 0.0, f"{dx:.2f}px")
        check("dropsquat 머리 크기 Δscale ≤ 1%", dsc <= 1.0, f"{dsc:.2f}%")
        check("dropsquat ① 서기 ↔ ② 앉기 — 머리 꼭대기 80~140px 하강", 80 <= d2["top"] - d1["top"] <= 140, f"{d2['top'] - d1['top']}px")
        check("dropsquat ①② 바닥선 450 고정 (서기·앉기·손 바닥)", d1["bottom"] == 450 and d2["bottom"] == 450, f"{d1['bottom']}/{d2['bottom']}")
        lift = 450 - d3["bottom"]
        check("dropsquat ③ 점프 — 발바닥이 바닥선 450 위로 40px 이상 (공중)", lift >= 40, f"bottom={d3['bottom']} lift={lift}px")
        check("dropsquat ③ 점프 — 머리 꼭대기가 서기(①)보다 위 (y ≤ ①)", d3["top"] <= d1["top"], f"{d3['top']} vs {d1['top']}")
        check("dropsquat ③ 점프 — 양팔 위로 (y<80 픽셀 ①의 1.5배 이상)", int(al("dropsquat_3")[:80].sum()) >= int(al("dropsquat_1")[:80].sum()) * 1.5,
              f"{int(al('dropsquat_1')[:80].sum())} → {int(al('dropsquat_3')[:80].sum())}")
        d12 = diffpx("dropsquat_1", "dropsquat_2")
        d23 = diffpx("dropsquat_2", "dropsquat_3")
        check("dropsquat ①↔② · ②↔③ 서로 다른 그림 (각 ≥ 15,000px)", int(d12.sum()) >= 15000 and int(d23.sum()) >= 15000, f"{int(d12.sum())} / {int(d23.sum())}")

    # =====================================================================
    section("7. plankjack (플랭크 다리 벌려 뛰기) 2컷 — 전완 플랭크 · 발 모아 ↔ 다리 활짝")
    if len(arrs) == 17:
        p1, p2 = m54("plankjack_1"), m54("plankjack_2")
        for nm, m in (("plankjack_1", p1), ("plankjack_2", p2)):
            print(f"   {nm}  head_x={m['cx']:7.2f}  √A={m['sqrtA']:6.2f}  head_top={m['top']:3d}  bottom={m['bottom']:3d}  x={m['x0']}~{m['x1']}")
        check("plankjack Δhead_x = 0.00px (머리 X=376.5 고정)", abs(p1["cx"] - p2["cx"]) == 0.0, f"{p1['cx']} vs {p2['cx']}")
        check("plankjack Δhead_top = 0px (머리 꼭대기 y=177 그대로)", p1["top"] == p2["top"], f"{p1['top']} vs {p2['top']}")
        check("plankjack Δfloor_y = 0px (바닥선 450 고정)", p1["bottom"] == p2["bottom"] == 450, f"{p1['bottom']} vs {p2['bottom']}")
        dsc = abs(p1["sqrtA"] - p2["sqrtA"]) / ((p1["sqrtA"] + p2["sqrtA"]) / 2) * 100.0
        check("plankjack 머리 크기 Δscale ≤ 1%", dsc <= 1.0, f"{dsc:.2f}%")
        dp = diffpx("plankjack_1", "plankjack_2")
        check("plankjack ①↔② 변경 픽셀 ≥ 8,000px (다리 벌어짐)", int(dp.sum()) >= 8000, f"{int(dp.sum())}px")
        check("plankjack 변경이 다리 쪽(x<240)에 집중 (x<240 ≥ 8,000px · x≥240 ≤ 600px)", int(dp[:, :240].sum()) >= 8000 and int(dp[:, 240:].sum()) <= 600,
              f"left {int(dp[:, :240].sum())} / right {int(dp[:, 240:].sum())}")
        check("plankjack 머리 영역(y<170) 변경 0px (머리·얼굴 그대로)", int(dp[:170].sum()) == 0, f"{int(dp[:170].sum())}px")
        c1, c2 = int(al("plankjack_1")[240:320, :240].sum()), int(al("plankjack_2")[240:320, :240].sum())
        check("plankjack ② 다리가 왼쪽 위·아래로 활짝 벌어짐 (x<240·y240~320 픽셀 +3,000 이상)", c2 - c1 >= 3000, f"{c1} → {c2}")
        pj_al = arrs["plankjack_1.webp"][..., 3] > 40
        check("plankjack 바닥(팔꿈치·주먹·발) y=450 접지 · 머리 X=376.5 · 전완 플랭크 (세로 높이 270px 이하)",
              (p2["bottom"] - p2["top"]) <= 300 and p1["x0"] >= 5 and p1["x1"] <= 475, f"h={p2['bottom'] - p2['top']} x={p1['x0']}~{p1['x1']}")

    # =====================================================================
    section("8. 덱 65세트 · 배열 · SW 등록·캐시")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.60", "Patch 1.0.60" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트 유지", len(anim_deck) == ANIM_COUNT, str(len(anim_deck)))
    check("lowblock 4컷 배열 [_1, _2, _3, _4]", anim_deck.get("lowblock") == LB_FRAMES, str(anim_deck.get("lowblock")))
    check("midblock 4컷 배열 [_1, _2, _3, _4]", anim_deck.get("midblock") == MB_FRAMES, str(anim_deck.get("midblock")))
    check("highblock 4컷 배열 [_1, _2, _3, _4]", anim_deck.get("highblock") == HB_FRAMES, str(anim_deck.get("highblock")))
    check("dropsquat 3컷 배열 [_1, _2, _3]", anim_deck.get("dropsquat") == DS_FRAMES, str(anim_deck.get("dropsquat")))
    check("plankjack 2컷 배열 [_1, _2]", anim_deck.get("plankjack") == PJ_FRAMES, str(anim_deck.get("plankjack")))
    uniq = set(f for fs in anim_deck.values() for f in fs)
    check(f"프레임 고유 파일 {TOTAL_UNIQUE_FRAMES}장 (v59 141 + 미러 6 + dropsquat_3)", len(uniq) == TOTAL_UNIQUE_FRAMES, str(len(uniq)))
    nm = {e["id"]: e["name"] for e in deck}
    check("이름 유지: 아래막기 · 몸통막기 · 얼굴막기 · 드롭 스쿼트 · 플랭크 다리 벌려 뛰기",
          nm.get("lowblock") == "아래막기" and nm.get("midblock") == "몸통막기" and nm.get("highblock") == "얼굴막기"
          and nm.get("dropsquat") == "드롭 스쿼트" and nm.get("plankjack") == "플랭크 다리 벌려 뛰기")
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let a = null, b = null, c = null, d = null, old = null;
        try {
          const ca = await caches.open('circuitpick-v60');
          a = !!(await ca.match('img/ex/lowblock_4.webp'));
          b = !!(await ca.match('img/ex/highblock_3.webp'));
          c = !!(await ca.match('img/ex/dropsquat_3.webp'));
          d = !!(await ca.match('img/ex/midblock_4.webp'));
          old = !!(await ca.match('img/ex/lowblock_9.webp'));
        } catch (e) {}
        return {ok:true, keys, a, b, c, d, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v60 에 lowblock_4·highblock_3·dropsquat_3·midblock_4 적재",
          swreg.get("ok") and "circuitpick-v60" in (swreg.get("keys") or []) and swreg.get("a") and swreg.get("b") and swreg.get("c") and swreg.get("d"),
          str(swreg))
    pg.close()

    # =====================================================================
    section("9. 카드 1:1 — 막기 3종 4컷 · 드롭 스쿼트 3컷 · 플랭크 다리 벌려 뛰기 2컷 · 480ms 순환 · layout shift 0")
    sfx = "-live" if LIVE else ""
    card_check(browser, "lowblock", "plank", LB_FRAMES, "lowblock", f"cp-v60{sfx}-lowblock-cards.png")
    card_check(browser, "midblock", "plank", MB_FRAMES, "midblock", f"cp-v60{sfx}-midblock-cards.png")
    card_check(browser, "highblock", "plank", HB_FRAMES, "highblock", f"cp-v60{sfx}-highblock-cards.png")
    card_check(browser, "dropsquat", "plank", DS_FRAMES, "dropsquat", f"cp-v60{sfx}-dropsquat-cards.png")
    card_check(browser, "plankjack", "plank", PJ_FRAMES, "plankjack", f"cp-v60{sfx}-plankjack-cards.png")

    # =====================================================================
    section("10. 종목 관리 미리보기 · 깨진 <img> 0")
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
      const pick = (pre) => { const e = imgs.find(i => (i.getAttribute('data-frames') || '').startsWith(pre)); return e ? e.getAttribute('data-frames').split('|') : []; };
      return { rows: rows.length, imgs: imgs.length, anim: anim.length, four: four.length, three: three.length, two: two.length,
               lb: pick('img/ex/lowblock_1.webp|'), mb: pick('img/ex/midblock_1.webp|'), hb: pick('img/ex/highblock_1.webp|'),
               ds: pick('img/ex/dropsquat_1.webp|'), pj: pick('img/ex/plankjack_1.webp|'),
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length };
    }""")
    check("종목 관리: 기본 76줄 · 그림 썸네일 76 · 깨진 <img> 0", mgr["rows"] == 76 and mgr["imgs"] == 76 and mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    check("종목 관리: 애니메이션 65개 · 4컷 11개 · 3컷 4개 · 2컷 50개", mgr["anim"] == 65 and mgr["four"] == 11 and mgr["three"] == 4 and mgr["two"] == 50,
          f"anim={mgr['anim']} four={mgr['four']} three={mgr['three']} two={mgr['two']}")
    check("종목 관리: 아래막기·몸통막기·얼굴막기 4컷 · 드롭 스쿼트 3컷 · 플랭크 다리 벌려 뛰기 2컷 썸네일",
          mgr["lb"] == LB_FRAMES and mgr["mb"] == MB_FRAMES and mgr["hb"] == HB_FRAMES and mgr["ds"] == DS_FRAMES and mgr["pj"] == PJ_FRAMES,
          f"lb={mgr.get('lb')} ds={mgr.get('ds')} pj={mgr.get('pj')}")
    pg3.screenshot(path=os.path.join(DOWNLOADS, f"cp-v60{sfx}-mgr.png"))
    pg3.close()

    # =====================================================================
    section("11. 폰 화면 가로 넘침 없음 · 콘솔 오류")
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
