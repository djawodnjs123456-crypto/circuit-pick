#!/usr/bin/env python3
"""
CIRCUIT PICK v56 (Patch 1.0.56) — 5종목 2컷 → 4컷 순환 업그레이드 (bicycle·deadbug·heeltouch·russian·squatelbow)
==========================================================================================================
  1) 버전: Patch 1.0.56 · sw circuitpick-v56 · ?v=56
  2) sw.js 문법 정상(파싱) + 프리캐시: 새 _3 5장 + 스크립트 ?v=56 · 서비스워커 등록·캐시 적재 확인
  3) 15장 HTTP 200 · image/webp · 8KB 이상 · 480×480 RGBA WebP · 라이브 바이트 == 로컬 바이트
  4) 4컷 순환 배열 [_1, _2, _1, _3] (5종목) · 세 컷 서로 다른 그림 · 중립 _1 재사용
  5) 정렬 드리프트(저장 WebP 재측정): Δhead_x ≤0.5px · Δfloor_y ≤1px · 머리 크기 Δ≤2% (deadbug ② 가림은 너비 기준)
  6) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니 65세트 · 고유 프레임 143장 · armcircle 은 3컷 그대로
  7) 카드 1:1 — 5종목 각각 data-frames 4컷 일치 · 로드 · 480ms 순환 순서 [1→2→1→3] · layout shift 0 · 깨진 이미지 0
  8) 종목 관리: 76줄 · 애니 썸네일 65 · 그림 썸네일 76 · 깨진 <img> 0
  9) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v56-anim.py                              # 로컬 (127.0.0.1:8856)
  python3 tests/verify-v56-anim.py https://.../circuit-pick/     # 라이브
"""
import functools, hashlib, http.server, importlib.util, io, mimetypes, os, socketserver, sys, threading, time, urllib.error, urllib.request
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
PORT = 8856
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

V56_SETS = ["bicycle", "deadbug", "heeltouch", "russian", "squatelbow"]
V56_FRAMES = {s: [f"img/ex/{s}_1.webp", f"img/ex/{s}_2.webp", f"img/ex/{s}_1.webp", f"img/ex/{s}_3.webp"] for s in V56_SETS}
V56_FILES = [f"{s}_{i}.webp" for s in V56_SETS for i in (1, 2, 3)]
V56_NEW = [f"{s}_3.webp" for s in V56_SETS]
V57_BAD = ["armcircle"]
ANIM_COUNT = 65
TOTAL_UNIQUE_FRAMES = 143  # v55 138 + v56 새 _3 5장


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


def observe_cycle(pg, expect_files, n_samples=50, gap_ms=100):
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
    rot_ok = False
    rot = None
    if len(names) >= 8:
        for r in range(4):
            cand = base[r:] + base[:r]
            if names[:8] == (cand * 2)[:8]:
                rot_ok = True
                rot = cand
                break
    per = None
    if rot_ok and len(seq) >= 5:
        # 한 컷이 바뀐 간격들의 평균 (첫 칸은 관측 시작 시점과 겹쳐 빼고, 100ms 샘플링 잡음을 평균으로 덜어 냄)
        diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, len(seq) - 1)]
        if diffs:
            per = sum(diffs) / len(diffs) * 1000.0
    return rot_ok, rot, per, names[:12]


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.56 · circuitpick-v56 · ?v=56)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v56", "const CACHE = 'circuitpick-v56';" in sw)
    check("sw.js 스크립트 ?v=56", all(f"./js/{n}.js?v=56" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 새 _3 프레임 5장 프리캐시", all(f"./img/ex/{f}" in sw for f in V56_NEW),
          str([f for f in V56_NEW if f"./img/ex/{f}" not in sw]))
    check("sw.js 15장 모두 프리캐시", all(f"./img/ex/{f}" in sw for f in V56_FILES),
          str([f for f in V56_FILES if f"./img/ex/{f}" not in sw]))
    check("index.html 스크립트 ?v=56", "js/core.js?v=56" in idx and "js/app.js?v=56" in idx)
    check("index.html Patch 1.0.56 배지", "Patch 1.0.56" in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. 15장 WebP (HTTP 200 · image/webp · 480×480 RGBA · 8KB+) · 라이브=로컬 바이트 · 컷 서로 다름")
    bad = []
    arrs = {}
    for f in V56_FILES:
        code, ctype, data = get_bytes("img/ex/" + f)
        local = open(os.path.join(ROOT, "img", "ex", f), "rb").read()
        headb = data[:12]
        ok = code == 200 and "image/webp" in ctype and len(data) >= 8000 and headb[:4] == b"RIFF" and headb[8:12] == b"WEBP"
        if not ok:
            bad.append((f, code, ctype, len(data)))
        if data and hashlib.sha256(data).hexdigest() != hashlib.sha256(local).hexdigest():
            bad.append((f, "live!=local"))
        if data:
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            if im.size != (480, 480):
                bad.append((f, "size", im.size))
            arrs[f] = np.array(im).astype(int)
    check("15장 모두 200 · image/webp · 480×480 · 8KB 이상 · 로컬 바이트 동일", len(arrs) == 15 and not bad, f"bad={bad}")
    if len(arrs) == 15:
        same = []
        for s in V56_SETS:
            a, b, c = arrs[f"{s}_1.webp"], arrs[f"{s}_2.webp"], arrs[f"{s}_3.webp"]
            if np.abs(a - b).mean() < 0.5:
                same.append(s + ":_1==_2")
            if np.abs(a - c).mean() < 0.5:
                same.append(s + ":_1==_3")
            if np.abs(b - c).mean() < 0.5:
                same.append(s + ":_2==_3")
        check("5종목 각각 _1(중립)·_2·_3 세 컷이 서로 다른 그림", not same, str(same))
        # squash: squatelbow_2 와 _3 는 정확 미러 (x=240)
        d = np.abs(arrs["squatelbow_3.webp"] - arrs["squatelbow_2.webp"][:, ::-1]).mean()
        check("squatelbow _3 = _2 의 x=240 정확 미러", d < 1.0, f"mean diff {d:.3f}")
        # russian _2 · _3 는 서로 다른 비틀기 방향 (둘 다 중립과 다름)
        r1 = np.abs(arrs["russian_2.webp"] - arrs["russian_3.webp"]).mean()
        check("russian _2·_3 비틀기 방향이 서로 다름", r1 > 3.0, f"mean diff {r1:.2f}")

    # =====================================================================
    section("3. 정렬 드리프트 (저장 WebP 재측정) · 덱 65세트 · 4컷 배열")
    dr_all = {}
    for sd in v56.SETS:
        dr = v56.drift_set(sd)
        dr_all[sd["id"]] = dr
        print(f"   {sd['id']:11s} Δx={dr['dx']:.2f}px Δ√A={dr['dscale']:.2f}% Δhair_w={dr['dscale_w']:.2f}% Δfloor={dr['dfloor']:.2f}px Δtop={dr['dtop']:.0f}px")
    check("5세트 Δhead_x ≤ 0.5px (고정)", all(d["dx"] <= 0.5 for d in dr_all.values()), str({k: round(v["dx"], 2) for k, v in dr_all.items()}))
    check("5세트 Δfloor_y ≤ 1px (바닥선 450 고정)", all(d["dfloor"] <= 1 for d in dr_all.values()), str({k: v["dfloor"] for k, v in dr_all.items()}))
    check("5세트 머리카락 너비 Δ ≤ 2%", all(d["dscale_w"] <= 2.0 for d in dr_all.values()), str({k: round(v["dscale_w"], 2) for k, v in dr_all.items()}))
    ok_scale = all(d["dscale"] <= 2.0 for k, d in dr_all.items() if k != "deadbug")
    check("4세트 머리 √면적 Δ ≤ 2% (deadbug ② 는 팔 가림 → 너비 0% 로 확인)", ok_scale and dr_all["deadbug"]["dscale_w"] <= 0.5,
          str({k: round(v["dscale"], 2) for k, v in dr_all.items()}))
    check("프레임이 480×480 밖으로 안 잘림 (bbox 1..478)", all(
        1 <= p["bbox"][0] and 1 <= p["bbox"][1] and p["bbox"][2] <= 478 and p["bbox"][3] <= 478
        for d in dr_all.values() for p in d["per"]),
        str({p["name"]: p["bbox"] for d in dr_all.values() for p in d["per"] if p["bbox"][2] > 478}))

    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.56", "Patch 1.0.56" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트 유지", len(anim_deck) == ANIM_COUNT, str(len(anim_deck)))
    eqs = [s for s in V56_SETS if anim_deck.get(s) != V56_FRAMES[s]]
    check("5종목 4컷 배열 [_1,_2,_1,_3] 일치", not eqs, str({s: anim_deck.get(s) for s in eqs}))
    check("armcircle 은 손대지 않음 (3컷 그대로)", len(anim_deck.get("armcircle", [])) == 3, str(anim_deck.get("armcircle")))
    uniq = set(f for fs in anim_deck.values() for f in fs)
    check(f"프레임 고유 파일 {TOTAL_UNIQUE_FRAMES}장 (v55 138 + v56 새 _3 5장)", len(uniq) == TOTAL_UNIQUE_FRAMES, str(len(uniq)))

    # SW 등록 · 캐시 적재 (sw.js 문법 오류도 여기서 걸러짐)
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let has = null;
        try { const c = await caches.open('circuitpick-v56'); has = !!(await c.match('img/ex/bicycle_3.webp')); } catch (e) {}
        return {ok:true, keys, has, count: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v56 에 bicycle_3 적재", swreg.get("ok") and "circuitpick-v56" in (swreg.get("keys") or []) and swreg.get("has"),
          str(swreg))
    pg.close()

    # =====================================================================
    section("4. 카드 1:1 (5종목) — data-frames 4컷 · 480ms 순환 [1→2→1→3] · layout shift 0 · 깨진 이미지 0")
    pg2 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg2, "anim")
    df_bad = []
    cyc_bad = []
    shift_bad = []
    for sid in V56_SETS:
        pg2.goto(BASE, wait_until="load")
        pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        set_only(pg2, [sid, "plank"])
        pg2.reload(wait_until="load")
        pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        open_circuit(pg2)
        choose_diff(pg2, "all")
        set_count(pg2, 2)
        draw_and_flip(pg2)
        info = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
          const img = card.querySelector('img.ex-art');
          const badge = card.querySelector('.ex-badge');
          return { frames: img ? (img.getAttribute('data-frames') || '') : '',
                   loaded: img ? !!(img.complete && img.naturalWidth > 0) : false,
                   badge: badge ? badge.textContent : '' };
        })""")
        fi = [c for c in info if c["frames"]]
        ok = len(fi) == 1 and fi[0]["frames"].split("|") == V56_FRAMES[sid] and fi[0]["loaded"] and not fi[0]["badge"]
        if not ok:
            df_bad.append((sid, info))
        broken = pg2.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
        if broken:
            df_bad.append((sid, "broken", broken))
        before = pg2.evaluate("() => { const i = document.querySelector('#grid img[data-frames]'); return i.getBoundingClientRect().toJSON(); }")
        rot_ok, rot, per, names = observe_cycle(pg2, V56_FRAMES[sid], n_samples=48, gap_ms=100)
        after = pg2.evaluate("() => { const i = document.querySelector('#grid img[data-frames]'); return i.getBoundingClientRect().toJSON(); }")
        shift = max(abs(after[k] - before[k]) for k in ("x", "y", "width", "height"))
        if not rot_ok:
            cyc_bad.append((sid, "cycle", names))
        if per is None or not (420 <= per <= 540):
            cyc_bad.append((sid, "interval", per))
        if shift >= 0.5:
            shift_bad.append((sid, shift))
        print(f"   {sid:11s} data-frames 4컷 ok · 순환 {rot} · 간격 {per if per is None else round(per)}ms · shift {shift:.2f}px")
        if sid == "bicycle":
            shot = "cp-v56-live-cards.png" if LIVE else "cp-v56-cards.png"
            pg2.screenshot(path=os.path.join(DOWNLOADS, shot))
    check("5종목 카드 모두 data-frames 4컷 [_1|_2|_1|_3] · 로드 · 배지 없음 · 깨진 이미지 0", not df_bad, str(df_bad)[:600])
    check("5종목 모두 480ms 순환 순서 [중립→한쪽→중립→반대] · 간격 420~540ms", not cyc_bad, str(cyc_bad)[:400])
    check("프레임이 바뀌어도 카드 위치·크기 그대로 (layout shift 0)", not shift_bad, str(shift_bad))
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
      return { rows: rows.length, imgs: imgs.length, anim: anim.length, four: four.length,
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length,
               noWidth: imgs.filter(i => i.naturalWidth === 0).map(i => i.getAttribute('src')) };
    }""")
    check("종목 관리: 기본 76줄 · 그림 썸네일 76 · 깨진 <img> 0", mgr["rows"] == 76 and mgr["imgs"] == 76 and mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    check("종목 관리: 애니메이션 썸네일 65개 (4컷 = v56 5 + 기존 4컷 2 + 6컷 1)", mgr["anim"] == 65 and mgr["four"] == 7, str(mgr))
    pg3.screenshot(path=os.path.join(DOWNLOADS, "cp-v56-mgr.png"))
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
