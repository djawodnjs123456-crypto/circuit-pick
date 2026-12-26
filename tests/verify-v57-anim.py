#!/usr/bin/env python3
"""
CIRCUIT PICK v57 (Patch 1.0.57) — 뒤로 대각선 런지(reverselunge) ②↔③ 무릎 각도 자연스럽게 수정
================================================================================================
  1) 버전: Patch 1.0.57 · sw circuitpick-v57 · ?v=57
  2) sw.js 문법 정상 + 프리캐시 reverselunge 5장 · 서비스워커 등록·캐시 적재 확인
  3) 5장 HTTP 200 · image/webp · 15KB+ · 480×480 RGBA WebP · 라이브 바이트 == 로컬 바이트
  4) 6컷 배열 [_1, _2, _3, _1, _4, _5] 유지 · 미러 ⑤=②·⑥=③ x=240 정확 반전 · 컷 서로 다름
  5) 정렬 드리프트(저장 WebP 재측정): Δhead_x 0.00px · Δfloor_y 0.00px · Δscale ≤2% · bbox 안 잘림
  6) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니 65세트 · 고유 프레임 143장
  7) 카드 1:1 — reverselunge data-frames 6컷 일치 · 로드 · 480ms 순환 순서 · layout shift 0 · 깨진 이미지 0
  8) 종목 관리: 76줄 · 애니 썸네일 65 · 깨진 <img> 0 · reverselunge 썸네일 6컷
  9) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v57-anim.py                              # 로컬 (127.0.0.1:8857)
  python3 tests/verify-v57-anim.py https://.../circuit-pick/     # 라이브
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
PORT = 8857
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

RL_FILES = [f"reverselunge_{i}.webp" for i in (1, 2, 3, 4, 5)]
RL_FRAMES = [f"img/ex/{f}" for f in ["reverselunge_1.webp", "reverselunge_2.webp", "reverselunge_3.webp",
                                     "reverselunge_1.webp", "reverselunge_4.webp", "reverselunge_5.webp"]]
ANIM_COUNT = 65
TOTAL_UNIQUE_FRAMES = 143  # v56 과 동일 (새 파일 없이 _1·_2·_3·_4·_5 내용만 교체)


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.57 · circuitpick-v57 · ?v=57)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v57", "const CACHE = 'circuitpick-v57';" in sw)
    check("sw.js 스크립트 ?v=57", all(f"./js/{n}.js?v=57" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js reverselunge 5장 프리캐시", all(f"./img/ex/{f}" in sw for f in RL_FILES),
          str([f for f in RL_FILES if f"./img/ex/{f}" not in sw]))
    check("index.html 스크립트 ?v=57", "js/core.js?v=57" in idx and "js/app.js?v=57" in idx)
    check("index.html Patch 1.0.57 배지", "Patch 1.0.57" in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. reverselunge 5장 WebP (HTTP 200 · image/webp · 480×480 RGBA · 15KB+) · 라이브=로컬 바이트 · 미러 정확도")
    bad = []
    arrs = {}
    for f in RL_FILES:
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
    check("5장 모두 200 · image/webp · 480×480 · 15KB 이상 · 로컬 바이트 동일", len(arrs) == 5 and not bad, f"bad={bad}")
    if len(arrs) == 5:
        same = []
        for a, b in [("reverselunge_1.webp", "reverselunge_2.webp"), ("reverselunge_1.webp", "reverselunge_3.webp"),
                     ("reverselunge_2.webp", "reverselunge_3.webp")]:
            if np.abs(arrs[a] - arrs[b]).mean() < 0.5:
                same.append(f"{a}=={b}")
        check("①서기·②중간·③런지 세 컷이 서로 다른 그림", not same, str(same))
        d4 = np.abs(arrs["reverselunge_4.webp"] - arrs["reverselunge_2.webp"][:, ::-1]).mean()
        d5 = np.abs(arrs["reverselunge_5.webp"] - arrs["reverselunge_3.webp"][:, ::-1]).mean()
        check("⑤ = ②의 x=240 정확 미러 (mean diff < 1.0)", d4 < 1.0, f"mean diff {d4:.3f}")
        check("⑥ = ③의 x=240 정확 미러 (mean diff < 1.0)", d5 < 1.0, f"mean diff {d5:.3f}")
        # 1px 밀림 확인: shift 0 이 최소여야 함
        shifts = []
        for src, mir in [("reverselunge_2.webp", "reverselunge_4.webp"), ("reverselunge_3.webp", "reverselunge_5.webp")]:
            fl = arrs[src][:, ::-1]
            best = min((np.abs(np.roll(fl, sh, axis=1) - arrs[mir]).mean(), abs(sh)) for sh in (-2, -1, 0, 1, 2))[1]
            if best != 0:
                shifts.append((src, best))
        check("미러 컷 1px 밀림 없음 (shift 0)", not shifts, str(shifts))

    # =====================================================================
    section("3. 정렬 드리프트 (저장 WebP 재측정) · 덱 65세트 · 6컷 배열")
    dr = v57.drift()
    for q in dr["per"]:
        print(f"   {q['name']:16s} head_cx={q['cx']:7.2f}  √A={q['sqrtA']:6.2f}  top={q['top']:3d}  bottom={q['bottom']:3d}")
    check("Δhead_x = 0.00px (머리 중심 X=240 고정)", dr["dx"] == 0.0, f"{dr['dx']:.2f}px")
    check("Δfloor_y = 0.00px (바닥선 450 고정)", dr["dfloor"] == 0.0, f"{dr['dfloor']:.2f}px")
    check("머리 크기 Δscale ≤ 1%", dr["dscale"] <= 1.0, f"{dr['dscale']:.2f}%")
    bbox_ok = True
    for i in (1, 2, 3, 4, 5):
        a = np.array(Image.open(os.path.join(ROOT, "img", "ex", f"reverselunge_{i}.webp")).convert("RGBA"))[..., 3] > 40
        xs = np.where(a.any(axis=0))[0]
        ys = np.where(a.any(axis=1))[0]
        if not (1 <= xs.min() and 1 <= ys.min() and xs.max() <= 478 and ys.max() <= 478):
            bbox_ok = False
    check("5장 모두 화면(480×480) 밖으로 안 잘림", bbox_ok)

    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.57", "Patch 1.0.57" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트 유지", len(anim_deck) == ANIM_COUNT, str(len(anim_deck)))
    check("reverselunge 6컷 배열 [_1,_2,_3,_1,_4,_5] 유지", anim_deck.get("reverselunge") == RL_FRAMES, str(anim_deck.get("reverselunge")))
    uniq = set(f for fs in anim_deck.values() for f in fs)
    check(f"프레임 고유 파일 {TOTAL_UNIQUE_FRAMES}장 유지", len(uniq) == TOTAL_UNIQUE_FRAMES, str(len(uniq)))
    rl_entry = [e for e in deck if e["id"] == "reverselunge"]
    check("reverselunge 이름 '뒤로 대각선 런지' 유지", bool(rl_entry) and rl_entry[0]["name"] == "뒤로 대각선 런지", str(rl_entry))

    # SW 등록 · 캐시 적재 (sw.js 문법 오류도 여기서 걸러짐)
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        const keys = await caches.keys();
        let has = null;
        try { const c = await caches.open('circuitpick-v57'); has = !!(await c.match('img/ex/reverselunge_3.webp')); } catch (e) {}
        return {ok:true, keys, has, count: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v57 에 reverselunge_3 적재", swreg.get("ok") and "circuitpick-v57" in (swreg.get("keys") or []) and swreg.get("has"),
          str(swreg))
    pg.close()

    # =====================================================================
    section("4. 카드 1:1 (reverselunge) — data-frames 6컷 · 480ms 순환 · layout shift 0 · 깨진 이미지 0")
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
      return { frames: img ? (img.getAttribute('data-frames') || '') : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false,
               badge: badge ? badge.textContent : '' };
    })""")
    fi = [c for c in info if c["frames"]]
    ok = len(fi) == 1 and fi[0]["frames"].split("|") == RL_FRAMES and fi[0]["loaded"] and not fi[0]["badge"]
    check("reverselunge 카드 data-frames 6컷 [_1|_2|_3|_1|_4|_5] · 로드 · 이모지 배지 없음", ok, str(info))
    broken = pg2.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("카드 깨진 이미지 0", broken == 0, f"broken={broken}")
    before = pg2.evaluate("() => { const i = document.querySelector('#grid img[data-frames]'); return i.getBoundingClientRect().toJSON(); }")
    rot_ok, rot, per, names = observe_cycle(pg2, RL_FRAMES, n_samples=72, gap_ms=100)
    after = pg2.evaluate("() => { const i = document.querySelector('#grid img[data-frames]'); return i.getBoundingClientRect().toJSON(); }")
    shift = max(abs(after[k] - before[k]) for k in ("x", "y", "width", "height"))
    print(f"   순환 {rot} · 간격 {per if per is None else round(per)}ms · shift {shift:.2f}px · 관측 {names}")
    check("6컷 순환 순서 [①→②→③→①→⑤→⑥] 일치", rot_ok, str(names))
    check("컷 전환 간격 420~540ms (480ms 순환)", per is not None and 420 <= per <= 540, f"per={per}")
    check("프레임이 바뀌어도 카드 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"shift={shift:.2f}px")
    shot = "cp-v57-live-cards.png" if LIVE else "cp-v57-cards.png"
    pg2.screenshot(path=os.path.join(DOWNLOADS, shot))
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
      const six = imgs.filter(i => (i.getAttribute('data-frames') || '').split('|').length === 6);
      return { rows: rows.length, imgs: imgs.length, anim: anim.length, six: six.length,
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length };
    }""")
    check("종목 관리: 기본 76줄 · 그림 썸네일 76 · 깨진 <img> 0", mgr["rows"] == 76 and mgr["imgs"] == 76 and mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    check("종목 관리: 애니메이션 썸네일 65개 · 6컷 썸네일 1개(reverselunge)", mgr["anim"] == 65 and mgr["six"] == 1, str(mgr))
    pg3.screenshot(path=os.path.join(DOWNLOADS, "cp-v57-mgr.png"))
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
