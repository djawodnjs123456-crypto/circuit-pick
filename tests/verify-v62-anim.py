#!/usr/bin/env python3
"""
CIRCUIT PICK v62 (Patch 1.0.62) — bicycle(자전거 복근 운동) 진짜 양발 교차 페달링 2컷
=====================================================================================
  1) 버전: Patch 1.0.62 · sw circuitpick-v62 · ?v=62 · sw 문법 · 프리캐시 쉼표 정상 · bicycle_3 제거
  2) 부팅 최적화(v61) 유지: 홈 첫 로드 img/ex 요청 load 전 0장 · load+1s ≤32장 · 미리받기 총 147장 · 유휴 4장씩 · 결국 147장
  3) bicycle_1·_2: HTTP 200 image/webp · 480×480 RGBA · 로컬 동일 · 서로 다른 그림 · bicycle_3 404
     · hair_x 114.50 (Δ0.00) · hair_top 183 · floor_y 450 · Δscale ≤1.5%
  4) 카드: bicycle data-frames 2컷 [bicycle_1, bicycle_2] · 480ms 마다 교대 · layout shift 0 · 깨진 이미지 0
  5) 390×844 · 360×800 · 1280×720: 가로 넘침 0 · 홈 요소 화면 안
  6) SW 등록·활성 · 캐시 circuitpick-v62 적재(bicycle_1·_2 · app.js?v=62) · 옛 v61 캐시 없음 · 패치 배지 · 콘솔 오류 0
  7) 덱: 애니 65세트 · 고유 프레임 147장 · deadbug 4컷 유지
실행:
  python3 tests/verify-v62-anim.py                              # 로컬 (127.0.0.1:8862)
  python3 tests/verify-v62-anim.py https://.../circuit-pick/     # 라이브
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
PORT = 8862
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []
BIC_FRAMES = ["img/ex/bicycle_1.webp", "img/ex/bicycle_2.webp"]
OLD_MD5 = {"bicycle_1.webp": "2b3d0e3c51c307e632b1fe1e43565602", "bicycle_2.webp": "50a3d53ba6d07b34f537e82bf33a32b2"}
TOTAL_UNIQUE_FRAMES = 147


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v62 = _load("v62", "make-ex-art-v62.py")
v56 = v62.v56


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


def band(pg):
    return pg.evaluate("""() => {
      const vh = innerHeight, vw = innerWidth;
      const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
      return {
        vw, vh,
        header: r('header.top'), patch: r('.patch-row'), head: r('.hub-head'),
        cards: Array.from(document.querySelectorAll('#hubCards .hub-card')).map(b => { const q = b.getBoundingClientRect(); return {top: Math.round(q.top), bottom: Math.round(q.bottom), left: Math.round(q.left), right: Math.round(q.right)}; }),
        overflowX: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        scrollY: document.documentElement.scrollHeight - document.documentElement.clientHeight
      };
    }""")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.62 · circuitpick-v62 · ?v=62)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    appsrc = fetch("js/app.js")
    check("sw.js CACHE = circuitpick-v62", "const CACHE = 'circuitpick-v62';" in sw)
    check("sw.js 스크립트 ?v=62 (v61 잔여 0)", all(f"./js/{n}.js?v=62" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]) and "?v=61" not in sw)
    check("sw.js 프리캐시에 bicycle_1·_2 포함 · bicycle_3 제거", "./img/ex/bicycle_1.webp" in sw and "./img/ex/bicycle_2.webp" in sw and "./img/ex/bicycle_3.webp" not in sw)
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=62 · v61 잔여 0", "js/app.js?v=62" in idx and "js/core.js?v=62" in idx and "?v=61" not in idx)
    check("index.html Patch 1.0.62 배지 · 1.0.61 잔여 0", "Patch 1.0.62" in idx and "Patch 1.0.61" not in idx)
    check("app.js EX_FRAMES.bicycle = [bicycle_1, bicycle_2] 2컷 (bicycle_3 참조 없음)",
          "bicycle: ['img/ex/bicycle_1.webp', 'img/ex/bicycle_2.webp']," in appsrc and "bicycle_3" not in appsrc)
    check("app.js v61 부팅 최적화 유지 (일괄 Image 폭격 없음 · FRAME_URLS · preloadVisibleFrames · requestIdleCallback · 4장)",
          "EX_FRAMES[id].forEach(function (u) { var im = new Image(); im.src = u; });" not in appsrc
          and "FRAME_URLS" in appsrc and "preloadVisibleFrames" in appsrc and "requestIdleCallback" in appsrc and "FRAME_LAZY_BATCH = 4" in appsrc)

    # =====================================================================
    section("2. 부팅 폭격 제거 유지 — 홈 첫 로드 img/ex/*.webp 요청 수 (147장 유휴 4장씩)")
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
    check("load+1s img/ex/*.webp 요청 ≤ 32장 — 폭격 없음", len(ex_1s) <= 32, f"1s={len(ex_1s)}")
    check("프레임 미리받기 총 147장 (bicycle_3 삭제 · 중복 제거 고유 URL)", stats0["total"] == TOTAL_UNIQUE_FRAMES, str(stats0))
    check("유휴 시간 4장씩 천천히 (lazyStarted · requested ≤ 32 at +1s)", stats0["lazyStarted"] and stats0["requested"] <= 32, str(stats0))
    cnt_a = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    pg.wait_for_timeout(250)
    cnt_b = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    check("유휴 대기열 250ms 당 최대 8장 이하 (4장 배치)", cnt_b - cnt_a <= 8, f"{cnt_a} → {cnt_b}")
    try:
        pg.wait_for_function("() => CircuitPickTest.framePreload().pending === 0", timeout=40000)
        done = True
    except Exception:
        done = False
    stats1 = pg.evaluate("() => CircuitPickTest.framePreload()")
    check("유휴 시간 동안 나머지도 결국 147장 전부 미리받음 (pending 0)", done and stats1["pending"] == 0 and stats1["requested"] == 147, str(stats1))
    pg.close()
    ctx.close()

    # =====================================================================
    section("3. bicycle_1·_2.webp — 새 그림 · 잠금값 (hair_x 114.50 · hair_top 183 · floor_y 450)")
    arrs = {}
    for n in ["bicycle_1", "bicycle_2"]:
        code, ctype, data = get_bytes(f"img/ex/{n}.webp")
        local = open(os.path.join(ROOT, "img", "ex", n + ".webp"), "rb").read()
        md5 = hashlib.md5(data).hexdigest() if data else ""
        check(f"{n}.webp HTTP 200 · image/webp · 로컬 바이트 동일", code == 200 and "image/webp" in ctype and data == local, f"{code} {ctype} {len(data)}")
        check(f"{n}.webp 새 해시 (v56 이전 md5 {OLD_MD5[n + '.webp'][:8]}… 아님)", md5 == hashlib.md5(local).hexdigest() and md5 != OLD_MD5[n + ".webp"], f"md5={md5}")
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        arrs[n] = np.array(im)
        check(f"{n}.webp 480×480 RGBA · 15KB 이상", arrs[n].shape == (480, 480, 4) and len(data) >= 15000, f"{arrs[n].shape} {len(data)}")
    code3, _, _ = get_bytes("img/ex/bicycle_3.webp")
    check("bicycle_3.webp 404 (삭제 확인)", code3 == 404, f"code={code3}")

    def bm(name):
        a = arrs[name]
        m = v56.measure_v56(a, k=480 / 1024.0)
        ys, xs = np.where(a[..., 3] > 40)
        return dict(cx=round(float(m["hair_cx"]), 2), sqrtA=round(float(m["sqrtA"]), 2), top=int(m["hair_top"]),
                    bottom=int(ys.max()), w=int(m["hair_w"]), x0=int(xs.min()), x1=int(xs.max()))

    ms = {n: bm(n) for n in arrs}
    for n, m in ms.items():
        print(f"   {n}  hair_x={m['cx']:.2f}  √A={m['sqrtA']}  hair_w={m['w']}  top={m['top']}  bottom={m['bottom']}  x={m['x0']}~{m['x1']}")
    check("bicycle 2컷 모두 hair_x = 114.50px (Δ0.00)", all(m["cx"] == 114.5 for m in ms.values()), str({k: v["cx"] for k, v in ms.items()}))
    check("bicycle 2컷 모두 hair_top = 183 · floor_y = 450", all(m["top"] == 183 and m["bottom"] == 450 for m in ms.values()), str({k: (v["top"], v["bottom"]) for k, v in ms.items()}))
    sc = [m["sqrtA"] for m in ms.values()]
    dscale = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
    check(f"Δscale(√A) {dscale:.2f}% ≤ 1.5%", dscale <= 1.5, f"{sc}")
    check("bicycle_1 ≠ bicycle_2 — 무릎 접힘·뻗은 다리가 서로 다른 그림", not np.array_equal(arrs["bicycle_1"], arrs["bicycle_2"]))
    diff = np.abs(arrs["bicycle_1"].astype(int) - arrs["bicycle_2"].astype(int)).max(axis=2)
    dpx = int((diff > 40).sum())
    check(f"두 컷 다리 영역 차이 뚜렷 (diff>40 픽셀 {dpx}개 ≥ 12000)", dpx >= 12000, f"dpx={dpx}")
    check("두 컷 모두 화면 밖으로 잘림 없음 (x 5~475 · y ≥ 8)", all(m["x0"] >= 5 and m["x1"] <= 475 and m["top"] >= 8 for m in ms.values()), str(ms))

    # =====================================================================
    section("4. 카드 뽑기 — bicycle 2컷 [_1 → _2] 480ms 교대 · layout shift 0")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "cards")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    disabled = [i for i in ids if i not in ("bicycle", "plank")]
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
    req2.clear()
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
      const name = card.querySelector('.bname');
      return { frames: img ? (img.getAttribute('data-frames') || '') : '', loaded: img ? !!(img.complete && img.naturalWidth > 0) : false, badge: badge ? badge.textContent : '', name: name ? name.textContent.trim() : '' };
    })""")
    fi = [c for c in info if c["frames"]]
    check("bicycle 카드 data-frames 2컷 [bicycle_1, bicycle_2] · 로드 · 이모지 배지 없음 · 이름 유지",
          len(fi) == 1 and fi[0]["frames"].split("|") == BIC_FRAMES and fi[0]["loaded"] and not fi[0]["badge"] and fi[0]["name"] == "자전거 복근 운동", str(info))
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("카드 깨진 이미지 0", broke == 0, f"broken={broke}")
    fast = pg.evaluate("() => CircuitPickTest.framePreload()")
    check("뽑자마자 보이는 bicycle_1·_2 가 미리받기 목록에 있음 (즉시 요청)",
          all(any(r.endswith(f) for r in req2) for f in BIC_FRAMES), f"{fast}")
    seq = []
    for _ in range(48):
        cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? im.getAttribute('src') : ''; }")
        name = cur.split("/")[-1]
        if not seq or seq[-1][1] != name:
            seq.append((time.time(), name))
        pg.wait_for_timeout(80)
    names = [s for _, s in seq]
    base = ["bicycle_1.webp", "bicycle_2.webp"]
    rot_ok = False
    for r in range(2):
        cand = base[r:] + base[:r]
        if names[:6] == (cand * 3)[:6]:
            rot_ok = True
            break
    diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 7))]
    per = sum(diffs) / len(diffs) * 1000.0 if diffs else 0
    check("bicycle 2컷 교대 [_1↔_2] 480ms 간격 (420~540ms)", rot_ok and 420 <= per <= 540, f"rot={rot_ok} per={per:.0f} names={names[:8]}")
    before = pg.evaluate("() => document.querySelector('#grid img[data-frames]').getBoundingClientRect().toJSON()")
    pg.wait_for_timeout(1200)
    after = pg.evaluate("() => document.querySelector('#grid img[data-frames]').getBoundingClientRect().toJSON()")
    shift = max(abs(after[k] - before[k]) for k in ("x", "y", "width", "height"))
    check("프레임이 바뀌어도 카드 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"shift={shift:.2f}px")
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v62-bicycle-cards.png"))
    pg.close()
    ctx.close()

    # =====================================================================
    section("5. 390×844 · 360×800 · 1280×720 — 가로 넘침 0 · 홈 요소 화면 안")
    for w, h, sat, sab in ((390, 844, 59, 34), (360, 800, 47, 34), (1280, 720, 0, 0)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook(pg, f"{w}x{h}")
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        pg.wait_for_timeout(250)
        if sat or sab:
            pg.add_style_tag(content=f":root{{--sat:{sat}px !important; --sab:{sab}px !important}}")
            pg.wait_for_timeout(200)
        mm = band(pg)
        ok_home = (len(mm["cards"]) == 4 and mm["head"]["top"] >= mm["header"]["bottom"] - 1 and mm["patch"]["bottom"] <= h - sab
                   and all(c["top"] >= mm["header"]["bottom"] - 2 and c["bottom"] <= h - sab and c["left"] >= 0 and c["right"] <= w for c in mm["cards"])
                   and mm["overflowX"] <= 1 and mm["scrollY"] <= 0)
        check(f"{w}×{h}: 홈 4장 카드·패치 배지 화면 안(safe-area {sat}/{sab}) · 가로 넘침 0 · 세로 스크롤 0", ok_home,
              f"ox={mm['overflowX']} sy={mm['scrollY']} head={mm['head']['top']} patch={mm['patch']['bottom']} hdr={mm['header']['bottom']} cards={mm['cards']}")
        if w == 390:
            pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v62-home-390.png"))
        pg.close()
        ctx.close()

    # =====================================================================
    section("6. 덱 · SW 등록·캐시 · 패치 배지 · 콘솔 오류")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "sw")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.62", "Patch 1.0.62" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱: 애니메이션 65세트 · 고유 프레임 147장 유지", len(anim_deck) == 65 and len(set(f for fs in anim_deck.values() for f in fs)) == TOTAL_UNIQUE_FRAMES,
          f"anim={len(anim_deck)} uniq={len(set(f for fs in anim_deck.values() for f in fs))}")
    check("덱: bicycle 2컷 배열 [bicycle_1, bicycle_2]", anim_deck.get("bicycle") == BIC_FRAMES, str(anim_deck.get("bicycle")))
    check("덱: deadbug 4컷 배열 [_1,_2,_1,_3] 유지",
          anim_deck.get("deadbug") == ["img/ex/deadbug_1.webp", "img/ex/deadbug_2.webp", "img/ex/deadbug_1.webp", "img/ex/deadbug_3.webp"], str(anim_deck.get("deadbug")))
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let a = null, b = null, c = null, d = null, old = null;
        try {
          const ca = await caches.open('circuitpick-v62');
          a = !!(await ca.match('img/ex/bicycle_1.webp'));
          b = !!(await ca.match('img/ex/bicycle_2.webp'));
          c = !!(await ca.match('js/app.js?v=62'));
          d = !(await ca.match('img/ex/bicycle_3.webp'));
          old = keys.find(k => k === 'circuitpick-v61') || null;
        } catch (e) {}
        return {ok:true, keys, a, b, c, d, old, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v62 에 bicycle_1·_2 · app.js?v=62 적재 · bicycle_3 없음 · 옛 v61 캐시 없음",
          swreg.get("ok") and "circuitpick-v62" in (swreg.get("keys") or []) and swreg.get("a") and swreg.get("b") and swreg.get("c") and swreg.get("d") and not swreg.get("old"),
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
