#!/usr/bin/env python3
"""
CIRCUIT PICK v50 (Patch 1.0.50) · 17종 애니메이션 '위치·크기 0px 고정' (Pixel-Perfect Anchor & Scale Lock)
================================================================================
  1) 버전: Patch 1.0.50 · sw circuitpick-v50 · ?v=50
  2) sw.js 프리캐시: 17세트 프레임 35장 (파일 이름 그대로, 픽셀만 새로 정렬)
  3) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니메이션 17세트 (프레임 배열 v49 와 동일)
  4) 17세트 35장 모두 HTTP 200 · image/webp · 8KB 이상 · 480×480 RGBA WebP
  5) 플랭크·정적 홀드 6종은 1컷 <img> (data-frames 없음)
  6) 17세트 모두 data-frames <img> · 480ms 순환 · layout shift 0 · 깨진 그림 0
  7) 타바타 다같이 · 구역별 전체 애니메이션
  8) 종목 관리 미리보기: 기본 76줄 · 애니메이션 썸네일 17개 · 깨진 <img> 0
  9) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v50-anim.py                  # 로컬 (127.0.0.1:8848)
  python3 tests/verify-v50-anim.py https://.../     # 라이브
"""
import functools, http.server, io, mimetypes, os, socketserver, sys, threading, time, urllib.error, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")
PORT = 8848
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

V49_STATIC = ["horsestance", "kneeplank", "onelegbalance", "deephold", "kickhold", "chestlift"]
V49_ANIM = {
    "highknee_slow": ["img/ex/highknee_slow_1.webp", "img/ex/highknee_slow_2.webp"],
    "spotpunch": ["img/ex/spotpunch_1.webp", "img/ex/spotpunch_2.webp"],
    "lowblock": ["img/ex/lowblock_1.webp", "img/ex/lowblock_2.webp"],
    "midblock": ["img/ex/midblock_1.webp", "img/ex/midblock_2.webp"],
    "highblock": ["img/ex/highblock_1.webp", "img/ex/highblock_2.webp"],
}
V48_NEW = {
    "jog": ["img/ex/jog.webp", "img/ex/jog_1.webp"],
    "jumpingjack": ["img/ex/jumpingjack_1.webp", "img/ex/jumpingjack.webp"],
    "steptouch": ["img/ex/steptouch_1.webp", "img/ex/steptouch.webp"],
    "squat": ["img/ex/squat_1.webp", "img/ex/squat.webp"],
    "calf": ["img/ex/calf_1.webp", "img/ex/calf.webp"],
    "bridge": ["img/ex/bridge_1.webp", "img/ex/bridge.webp"],
    "superman": ["img/ex/superman_1.webp", "img/ex/superman.webp"],
    "crunch": ["img/ex/crunch_1.webp", "img/ex/crunch.webp"],
    "frontkick": ["img/ex/frontkick_1.webp", "img/ex/frontkick.webp"],
}
V47_OLD = {
    "burpee": ["img/ex/burpee_1.webp", "img/ex/burpee_2.webp", "img/ex/burpee_1.webp", "img/ex/burpee_3.webp"],
    "jumpsquat": ["img/ex/jumpsquat_1.webp", "img/ex/jumpsquat.webp"],
    "toetap": ["img/ex/toetap_1.webp", "img/ex/toetap_2.webp"],
}
ALL_ANIM = {}
ALL_ANIM.update(V47_OLD)
ALL_ANIM.update(V48_NEW)
ALL_ANIM.update(V49_ANIM)
ALL_FRAME_FILES = sorted(set(
    [f for fs in ALL_ANIM.values() for f in fs]
))
FRAME_NAMES = [os.path.basename(f) for f in ALL_FRAME_FILES]
STATIC7 = ["plank"] + V49_STATIC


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


def head(path):
    try:
        req = urllib.request.Request(BASE + path, method="GET")
        with urllib.request.urlopen(req, timeout=25) as r:
            data = r.read()
            return r.status, r.headers.get("Content-Type", ""), len(data), data[:12]
    except urllib.error.HTTPError as e:
        return e.code, str(e), 0, b""
    except Exception as e:
        return 0, str(e), 0, b""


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


def cards_info(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
      const img = card.querySelector('img.ex-art');
      return { name: card.querySelector('.bname') ? card.querySelector('.bname').textContent : '',
               src: img ? img.getAttribute('src') : '', frames: img ? (img.getAttribute('data-frames') || '') : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false };
    })""")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.50 · circuitpick-v50 · ?v=50)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v50", "const CACHE = 'circuitpick-v50';" in sw)
    check("sw.js 스크립트 ?v=50", all(f"./js/{n}.js?v=50" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 애니메이션 17세트 프레임 35장 프리캐시", all(f"./img/ex/{f}" in sw for f in FRAME_NAMES), str([f for f in FRAME_NAMES if f"./img/ex/{f}" not in sw]))
    check("sw.js plank_1.webp 프리캐시 없음", "./img/ex/plank_1.webp" not in sw)
    check("index.html 스크립트 ?v=50", "js/core.js?v=50" in idx and "js/app.js?v=50" in idx)
    check("index.html Patch 1.0.50 배지", "Patch 1.0.50" in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. 17세트 프레임 35장 (HTTP 200 · WebP · 480×480 RGBA)")
    bad = []
    for f in FRAME_NAMES:
        code, ctype, size, headb = head("img/ex/" + f)
        ok = code == 200 and "image/webp" in ctype and size >= 8000 and headb[:4] == b"RIFF" and headb[8:12] == b"WEBP"
        if not ok:
            bad.append((f, code, ctype, size))
    check("17세트 프레임 35장 모두 200 · image/webp · 8KB 이상 · RIFF/WEBP 헤더", not bad, str(bad))
    bad_dim = []
    for f in FRAME_NAMES:
        req = urllib.request.Request(BASE + "img/ex/" + f, method="GET")
        with urllib.request.urlopen(req, timeout=25) as r:
            data = r.read()
        im = Image.open(io.BytesIO(data))
        if im.size != (480, 480) or im.mode != "RGBA":
            bad_dim.append((f, im.size, im.mode))
    check("35장 모두 480×480 RGBA (v50 전 컷 480 캔버스 통일)", not bad_dim, str(bad_dim))
    code, ctype, size, headb = head("img/ex/plank_1.webp")
    check("plank_1.webp 삭제됨 (404)", code == 404, f"{code}")

    # =====================================================================
    section("3. 덱 · 애니메이션 17세트 · 풀 32/30/30/76")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.50", "Patch 1.0.50" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 17세트", set(anim_deck) == set(ALL_ANIM), str(sorted(anim_deck)))
    check("v49 동적 5세트 프레임 배열 정확 (2컷)", all(anim_deck.get(k) == v for k, v in V49_ANIM.items()),
          str({k: anim_deck.get(k) for k in V49_ANIM if anim_deck.get(k) != V49_ANIM[k]}))
    check("v48 초급 9종목 프레임 배열 유지 (플랭크 제외)",
          all(anim_deck.get(k) == v for k, v in V48_NEW.items()),
          str({k: anim_deck.get(k) for k in V48_NEW if anim_deck.get(k) != V48_NEW[k]}))
    check("v47 3세트 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V47_OLD.items()))
    check("플랭크는 애니메이션 아님 (frames 없음)", "plank" not in anim_deck)
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    check("spotblock 없음 · 아래막기·몸통막기·얼굴막기 있음",
          "spotblock" not in ids and all(x in ids for x in ["lowblock", "midblock", "highblock"]),
          str([x for x in ["spotblock", "lowblock", "midblock", "highblock"] if (x in ids) == (x == "spotblock")]))
    names = pg.evaluate("() => Object.fromEntries(CircuitCore.DECK.map(e => [e.id, e.name]))")
    check("막기 3종 이름 정확", [names.get(k) for k in ["lowblock", "midblock", "highblock"]] == ["아래막기", "몸통막기", "얼굴막기"], str({k: names.get(k) for k in ["lowblock", "midblock", "highblock"]}))
    pg.close()

    # =====================================================================
    section("4. 카드 17세트: data-frames · 480ms 순환 · layout shift 0 · 정적 1컷 · 깨진 그림 0")
    pg2 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg2, "anim")
    pg2.goto(BASE, wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    set_only(pg2, list(ALL_ANIM))
    pg2.reload(wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg2)
    choose_diff(pg2, "all")
    # 17세트 1:1 확인: 종목 하나 + 그림 없는 보조 종목 1개로 2장 뽑아 카드의 data-frames 확인
    mism = []
    loaded_all = True
    broken_total = 0
    for x, want in ALL_ANIM.items():
        set_only(pg2, [x, "birddog"])
        pg2.reload(wait_until="load")
        pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        open_circuit(pg2)
        choose_diff(pg2, "all")
        set_count(pg2, 2)
        draw_and_flip(pg2)
        info = cards_info(pg2)
        broken_total += pg2.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
        fr = [tuple(c["frames"].split("|")) for c in info if c["frames"]]
        if any(not c["loaded"] for c in info if c["frames"]):
            loaded_all = False
        if len(info) != 2 or len(fr) != 1 or fr[0] != tuple(want):
            mism.append((x, info))
    check("17세트 모두 카드에서 1:1 data-frames <img> 로드 (종목별 2장 뽑기)", not mism, str(mism[:3]))
    check("카드 화면 깨진 그림 0", loaded_all and broken_total == 0, f"loaded={loaded_all} broken={broken_total}")

    # 플랭크 + 정적 홀드 6종: 1컷 정적 <img> (data-frames 없음) · 로드 OK
    set_only(pg2, STATIC7)
    pg2.reload(wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg2)
    choose_diff(pg2, "all")
    set_count(pg2, 7)
    draw_and_flip(pg2)
    st = cards_info(pg2)
    expected_src = {"plank": "img/ex/plank.webp"}
    for sid in V49_STATIC:
        expected_src[sid] = f"img/ex/{sid}.webp"
    st_ok = len(st) == 7 and all(c["loaded"] and not c["frames"] for c in st)
    got_srcs = sorted(c["src"] for c in st)
    check("플랭크·정적 홀드 6종: data-frames 없는 1컷 <img> 로드", st_ok and got_srcs == sorted(expected_src.values()),
          f"{st} / {got_srcs}")
    pg2.screenshot(path=os.path.join(DOWNLOADS, "cp-v50-static.png"))

    # 480ms 순환 · layout shift 0: 17세트 모두 켜고 8장 뽑기
    set_only(pg2, list(ALL_ANIM))
    pg2.reload(wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg2)
    choose_diff(pg2, "all")
    set_count(pg2, 8)
    draw_and_flip(pg2)
    all_cards = cards_info(pg2)
    check("8장 무작위 뽑기: 모두 애니메이션 <img> 로드", len(all_cards) == 8 and all(c["frames"] and c["loaded"] for c in all_cards), str(all_cards)[:200])

    # 480ms 순환 + layout shift 0 (지금 뽑혀 있는 8장 카드로)
    before = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => ({src:i.getAttribute('src'), r:i.getBoundingClientRect().toJSON()}))""")
    seen = {i: set() for i in range(len(before))}
    for _ in range(11):
        now = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => ({src:i.getAttribute('src'), r:i.getBoundingClientRect().toJSON()}))""")
        for i, x in enumerate(now):
            seen[i].add(x["src"])
        pg2.wait_for_timeout(240)
    check("480ms 자동 순환: 카드 8장 모두 2개 이상 프레임", len(before) == 8 and all(len(s) >= 2 for s in seen.values()), str({k: sorted(v) for k, v in seen.items()}))
    after = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => i.getBoundingClientRect().toJSON())""")
    shift = max(max(abs(a[k] - b["r"][k]) for k in ("x", "y", "width", "height")) for b, a in zip(before, after))
    check("프레임이 바뀌어도 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"max shift {shift}")
    broken = pg2.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("카드 화면 깨진 이미지 0", broken == 0, str(broken))
    cards_shot = "cp-v50-live-cards.png" if LIVE else "cp-v50-cards.png"
    pg2.screenshot(path=os.path.join(DOWNLOADS, cards_shot))
    check("스크린샷 " + cards_shot + " 저장", os.path.getsize(os.path.join(DOWNLOADS, cards_shot)) > 10000)

    # =====================================================================
    section("5. 타바타 다같이 · 구역별 전체 애니메이션")
    pg2.click("#tabataLinkBtn")
    pg2.wait_for_function("() => CircuitPickTest.state().view === 'tabata'", timeout=12000)
    pg2.wait_for_timeout(500)
    ti = pg2.evaluate("""() => { const i = document.querySelector('#tabExArt img'); return i ? {src:i.getAttribute('src'), frames:i.getAttribute('data-frames')||'', loaded:!!(i.complete && i.naturalWidth>0)} : null; }""")
    check("타바타 지금 동작: 애니메이션 <img>", bool(ti and ti["loaded"] and ti["frames"]), str(ti))
    tf = set()
    for _ in range(8):
        tf.add(pg2.evaluate("() => document.querySelector('#tabExArt img').getAttribute('src')"))
        pg2.wait_for_timeout(240)
    check("타바타 지금 동작: 프레임이 바뀜 (480ms 순환)", len(tf) >= 2, str(sorted(tf)))
    pg2.click("#tabView button[data-view='stations']")
    pg2.wait_for_timeout(500)
    st_cards = pg2.evaluate("""() => Array.from(document.querySelectorAll('#tabStationGrid .st-card')).map(c => {
      const i = c.querySelector('img');
      return { name: c.querySelector('.st-name') ? c.querySelector('.st-name').textContent : '', frames: i ? (i.getAttribute('data-frames')||'') : '', loaded: i ? !!(i.complete && i.naturalWidth>0) : false };
    })""")
    check("구역별 전체: 카드 모두 애니메이션 <img> 로드", len(st_cards) == 8 and all(c["frames"] and c["loaded"] for c in st_cards), str(st_cards)[:300])
    s1 = pg2.evaluate("() => Array.from(document.querySelectorAll('#tabStationGrid img')).map(i => i.getAttribute('src'))")
    pg2.wait_for_timeout(600)
    s2 = pg2.evaluate("() => Array.from(document.querySelectorAll('#tabStationGrid img')).map(i => i.getAttribute('src'))")
    check("구역별 전체: 프레임이 바뀜", s1 != s2, f"{s1} → {s2}")
    pg2.screenshot(path=os.path.join(DOWNLOADS, "cp-v50-tabata-zone.png"))
    pg2.close()

    # =====================================================================
    section("6. 종목 관리 미리보기 · 깨진 <img> 0")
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
    check("종목 관리: 애니메이션 썸네일 17개 (3 + 9 + 5)", mgr["anim"] == 17, str(mgr))
    check("종목 관리: 그림 썸네일 44개 (39 + 동적 5)", mgr["imgs"] == 44, str(mgr))
    check("종목 관리: 그림 있는 줄 모두 로드 · 깨진 <img> 0", mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    pg3.screenshot(path=os.path.join(DOWNLOADS, "cp-v50-mgr.png"))
    pg3.close()

    # =====================================================================
    section("7. 폰 화면 가로 넘침 없음 · 콘솔 오류")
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
