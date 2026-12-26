#!/usr/bin/env python3
"""
CIRCUIT PICK v54 (Patch 1.0.54) — 남은 '움직이는' 정적 1컷 21종목 → 2~3컷 애니메이션 (애니 44 → 65세트)
================================================================================
  1) 버전: Patch 1.0.54 · sw circuitpick-v54 · ?v=54
  2) sw.js 프리캐시: 애니메이션 65세트 프레임 135장(고유) + 그림 76종목
  3) v54 파일 43장 모두 HTTP 200 · image/webp · 8KB 이상 · 480×480 RGBA WebP
  4) 덱: 초급 32 · 중급 30 · 상급 30 · 랜덤 76 · 애니메이션 65세트
     · 정적 홀드 11종목은 1컷 유지(프레임 없음) · 전체 일러스트 76/76 (남은 이모지 0)
  5) v54 새 21세트(2컷 20 + 3컷 팔 돌리기 1) 카드 data-frames 1:1 확인
  6) v54 21종목만으로 8장 뽑기: 모두 ex-art <img> 로드 · .ex-badge 0 · 480ms 순환 · layout shift 0
  7) 종목 관리: 기본 76줄 · 애니메이션 썸네일 65 · 그림 썸네일 76 · 깨진 <img> 0
  8) 폰(390px) 가로 넘침 0 · 콘솔/JS 오류 0
실행:
  python3 tests/verify-v54-anim.py                  # 로컬 (127.0.0.1:8854)
  python3 tests/verify-v54-anim.py https://.../     # 라이브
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
PORT = 8854
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []

V53_ANIM = {
    "halfburpee": ["img/ex/halfburpee_1.webp", "img/ex/halfburpee_2.webp"],
    "spiderclimber": ["img/ex/spiderclimber_1.webp", "img/ex/spiderclimber_2.webp"],
    "starjump": ["img/ex/starjump_1.webp", "img/ex/starjump_2.webp"],
    "frogjump": ["img/ex/frogjump_1.webp", "img/ex/frogjump_2.webp"],
    "widejumpsquat": ["img/ex/widejumpsquat_1.webp", "img/ex/widejumpsquat_2.webp"],
    "jumplunge": ["img/ex/jumplunge_1.webp", "img/ex/jumplunge_2.webp"],
    "tuckjump": ["img/ex/tuckjump_1.webp", "img/ex/tuckjump_2.webp"],
    "pistolsquat": ["img/ex/pistolsquat_1.webp", "img/ex/pistolsquat_2.webp"],
    "diamondpush": ["img/ex/diamondpush_1.webp", "img/ex/diamondpush_2.webp"],
    "pikepush": ["img/ex/pikepush_1.webp", "img/ex/pikepush_2.webp"],
    "slowpush": ["img/ex/slowpush_1.webp", "img/ex/slowpush_2.webp"],
    "jackknife": ["img/ex/jackknife_1.webp", "img/ex/jackknife_2.webp"],
    "doublefrontkick": ["img/ex/doublefrontkick_1.webp", "img/ex/doublefrontkick_2.webp"],
    "burpeefrontkick": ["img/ex/burpeefrontkick_1.webp", "img/ex/burpeefrontkick_2.webp", "img/ex/burpeefrontkick_3.webp"],
}
V54_ANIM = {
    "pushup": ["img/ex/pushup_1.webp", "img/ex/pushup_2.webp"],
    "clappush": ["img/ex/clappush_1.webp", "img/ex/clappush_2.webp"],
    "climber": ["img/ex/climber_1.webp", "img/ex/climber_2.webp"],
    "sprinter": ["img/ex/sprinter_1.webp", "img/ex/sprinter_2.webp"],
    "sumo": ["img/ex/sumo_1.webp", "img/ex/sumo_2.webp"],
    "lunge": ["img/ex/lunge_1.webp", "img/ex/lunge_2.webp"],
    "reverselunge": ["img/ex/reverselunge_1.webp", "img/ex/reverselunge_2.webp"],
    "dropsquat": ["img/ex/dropsquat_1.webp", "img/ex/dropsquat_2.webp"],
    "squatelbow": ["img/ex/squatelbow_1.webp", "img/ex/squatelbow_2.webp"],
    "shouldertap": ["img/ex/shouldertap_1.webp", "img/ex/shouldertap_2.webp"],
    "inchworm": ["img/ex/inchworm_1.webp", "img/ex/inchworm_2.webp"],
    "hindupush": ["img/ex/hindupush_1.webp", "img/ex/hindupush_2.webp"],
    "armcircle": ["img/ex/armcircle_1.webp", "img/ex/armcircle_2.webp", "img/ex/armcircle_3.webp"],
    "bicycle": ["img/ex/bicycle_1.webp", "img/ex/bicycle_2.webp"],
    "russian": ["img/ex/russian_1.webp", "img/ex/russian_2.webp"],
    "deadbug": ["img/ex/deadbug_1.webp", "img/ex/deadbug_2.webp"],
    "crossknee": ["img/ex/crossknee_1.webp", "img/ex/crossknee_2.webp"],
    "heeltouch": ["img/ex/heeltouch_1.webp", "img/ex/heeltouch_2.webp"],
    "legraise": ["img/ex/legraise_1.webp", "img/ex/legraise_2.webp"],
    "plankjack": ["img/ex/plankjack_1.webp", "img/ex/plankjack_2.webp"],
    "vup": ["img/ex/vup_1.webp", "img/ex/vup_2.webp"],
}
V54_HOLD = ["plank", "kneeplank", "sideplank", "horsestance", "onelegbalance", "deephold", "kickhold",
            "birddog", "singlebridge", "chestlift", "lyingkneetuck"]
V52_STATIC = ["singlebridge", "heeltouch"]
V52_ANIM = {
    "highknee_fast": ["img/ex/highknee_fast_1.webp", "img/ex/highknee_fast_2.webp"],
    "stepburpee": ["img/ex/stepburpee_1.webp", "img/ex/stepburpee_2.webp", "img/ex/stepburpee_3.webp"],
    "revlunge_straight": ["img/ex/revlunge_straight_1.webp", "img/ex/revlunge_straight_2.webp"],
    "squatpulse": ["img/ex/squatpulse_1.webp", "img/ex/squatpulse_2.webp"],
    "plankupdown": ["img/ex/plankupdown_1.webp", "img/ex/plankupdown_2.webp"],
    "highfrontkick": ["img/ex/highfrontkick_1.webp", "img/ex/highfrontkick_2.webp"],
}
V52_REDESIGN = {
    "fastfeet": ["img/ex/fastfeet_1.webp", "img/ex/fastfeet_2.webp"],
    "scissorhop": ["img/ex/scissorhop_1.webp", "img/ex/scissorhop_2.webp"],
}
V51_ANIM = {
    "buttkick": ["img/ex/buttkick_1.webp", "img/ex/buttkick_2.webp"],
    "shouldermarch": ["img/ex/shouldermarch_1.webp", "img/ex/shouldermarch_2.webp"],
    "changestep": ["img/ex/changestep_1.webp", "img/ex/changestep_2.webp"],
    "flutterkick": ["img/ex/flutterkick_1.webp", "img/ex/flutterkick_2.webp"],
    "kneepushup": ["img/ex/kneepushup_1.webp", "img/ex/kneepushup_2.webp"],
}
STEPTOUCH = ["img/ex/steptouch_1.webp", "img/ex/steptouch_2.webp", "img/ex/steptouch_1.webp", "img/ex/steptouch_3.webp"]
V47_OLD = {
    "burpee": ["img/ex/burpee_1.webp", "img/ex/burpee_2.webp", "img/ex/burpee_1.webp", "img/ex/burpee_3.webp"],
    "jumpsquat": ["img/ex/jumpsquat_1.webp", "img/ex/jumpsquat.webp"],
    "toetap": ["img/ex/toetap_1.webp", "img/ex/toetap_2.webp"],
}
V48_KEEP = {
    "jog": ["img/ex/jog.webp", "img/ex/jog_1.webp"],
    "jumpingjack": ["img/ex/jumpingjack_1.webp", "img/ex/jumpingjack.webp"],
    "squat": ["img/ex/squat_1.webp", "img/ex/squat.webp"],
    "calf": ["img/ex/calf_1.webp", "img/ex/calf.webp"],
    "bridge": ["img/ex/bridge_1.webp", "img/ex/bridge.webp"],
    "superman": ["img/ex/superman_1.webp", "img/ex/superman.webp"],
    "crunch": ["img/ex/crunch_1.webp", "img/ex/crunch.webp"],
    "frontkick": ["img/ex/frontkick_1.webp", "img/ex/frontkick.webp"],
}
V49_ANIM = {
    "highknee_slow": ["img/ex/highknee_slow_1.webp", "img/ex/highknee_slow_2.webp"],
    "spotpunch": ["img/ex/spotpunch_1.webp", "img/ex/spotpunch_2.webp"],
    "lowblock": ["img/ex/lowblock_1.webp", "img/ex/lowblock_2.webp"],
    "midblock": ["img/ex/midblock_1.webp", "img/ex/midblock_2.webp"],
    "highblock": ["img/ex/highblock_1.webp", "img/ex/highblock_2.webp"],
}
ALL_ANIM = {}
for d in (V47_OLD, V48_KEEP, V49_ANIM, V51_ANIM, V52_REDESIGN, V52_ANIM, V53_ANIM, V54_ANIM):
    ALL_ANIM.update(d)
ALL_ANIM["steptouch"] = STEPTOUCH
ALL_FRAME_FILES = sorted(set(f for fs in ALL_ANIM.values() for f in fs))
FRAME_NAMES = [os.path.basename(f) for f in ALL_FRAME_FILES]
NEW_FILES = sorted(set(os.path.basename(f) for fs in V54_ANIM.values() for f in fs))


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
      const badge = card.querySelector('.ex-badge');
      return { name: card.querySelector('.bname') ? card.querySelector('.bname').textContent : '',
               src: img ? img.getAttribute('src') : '',
               frames: img ? (img.getAttribute('data-frames') || '') : '',
               badge: badge ? badge.textContent : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false };
    })""")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.54 · circuitpick-v54 · ?v=54)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v54", "const CACHE = 'circuitpick-v54';" in sw)
    check("sw.js 스크립트 ?v=54", all(f"./js/{n}.js?v=54" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 애니메이션 65세트 프레임 135장(고유) 프리캐시", len(FRAME_NAMES) == 135 and all(f"./img/ex/{f}" in sw for f in FRAME_NAMES), str([f for f in FRAME_NAMES if f"./img/ex/{f}" not in sw]))
    check("sw.js v54 새 43장 프리캐시", all(f"./img/ex/{f}" in sw for f in NEW_FILES), str([f for f in NEW_FILES if f"./img/ex/{f}" not in sw]))
    check("index.html 스크립트 ?v=54", "js/core.js?v=54" in idx and "js/app.js?v=54" in idx)
    check("index.html Patch 1.0.54 배지", "Patch 1.0.54" in idx)
    check("index.html 홈 종목 수 76종목", "76종목 랜덤 카드 뽑기" in idx)

    # =====================================================================
    section("2. v54 그림 43장 (HTTP 200 · WebP · 480×480 RGBA)")
    bad = []
    for f in NEW_FILES:
        code, ctype, size, headb = head("img/ex/" + f)
        ok = code == 200 and "image/webp" in ctype and size >= 8000 and headb[:4] == b"RIFF" and headb[8:12] == b"WEBP"
        if not ok:
            bad.append((f, code, ctype, size))
    check("v54 파일 43장 모두 200 · image/webp · 8KB 이상 · RIFF/WEBP", len(NEW_FILES) == 43 and not bad, f"n={len(NEW_FILES)} bad={bad}")
    bad_dim = []
    for f in NEW_FILES:
        req = urllib.request.Request(BASE + "img/ex/" + f, method="GET")
        with urllib.request.urlopen(req, timeout=25) as r:
            data = r.read()
        im = Image.open(io.BytesIO(data))
        if im.size != (480, 480) or im.mode != "RGBA":
            bad_dim.append((f, im.size, im.mode))
    check("v54 파일 43장 모두 480×480 RGBA", not bad_dim, str(bad_dim))

    # =====================================================================
    section("3. 덱 · 애니메이션 65세트 · 풀 32/30/30/76 · 정적 홀드 11 · 이모지 0 (76/76)")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.54", "Patch 1.0.54" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 32 · 중급 30 · 상급 30 · 랜덤 76", counts == {"beginner": "32", "intermediate": "30", "advanced": "30", "all": "76"}, str(counts))
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    anim_deck = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("덱 애니메이션 65세트", set(anim_deck) == set(ALL_ANIM), str(sorted(set(anim_deck) ^ set(ALL_ANIM))))
    check("v54 새 21세트 프레임 배열 정확 (팔 돌리기 3컷)", all(anim_deck.get(k) == v for k, v in V54_ANIM.items()),
          str({k: anim_deck.get(k) for k in V54_ANIM if anim_deck.get(k) != V54_ANIM[k]}))
    check("v53 상급 14세트 프레임 배열 유지 (버피+앞차기 3컷)", all(anim_deck.get(k) == v for k, v in V53_ANIM.items()),
          str({k: anim_deck.get(k) for k in V53_ANIM if anim_deck.get(k) != V53_ANIM[k]}))
    check("v52 중급 6세트 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V52_ANIM.items()))
    check("v52 잔발·가위뛰기 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V52_REDESIGN.items()))
    check("v51 5세트 + steptouch 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V51_ANIM.items()) and anim_deck.get("steptouch") == STEPTOUCH)
    check("v49 동적 5세트 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V49_ANIM.items()))
    check("v48 초급 8종목 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V48_KEEP.items()))
    check("v47 3세트 프레임 배열 유지", all(anim_deck.get(k) == v for k, v in V47_OLD.items()))
    info = pg.evaluate("""() => {
      const st = CircuitPickTest.state().deck; const m = {}; st.forEach(e => m[e.id] = e);
      const beg = CircuitCore.deckFor('beginner').map(e => e.id);
      const mid = CircuitCore.deckFor('intermediate').map(e => e.id);
      const adv = CircuitCore.deckFor('advanced').map(e => e.id);
      const all = st.filter(e => CircuitCore.deckFor('all').some(x => x.id === e.id));
      const isEmoji = e => !e.art && !e.frames.length;
      return { begN: beg.length, begEmoji: beg.map(id => m[id]).filter(isEmoji).map(e => e.id),
               midN: mid.length, midEmoji: mid.map(id => m[id]).filter(isEmoji).map(e => e.id),
               advN: adv.length, advEmoji: adv.map(id => m[id]).filter(isEmoji).map(e => e.id),
               allN: all.length,
               illustrated: all.filter(e => e.art || e.frames.length).length,
               animSets: all.filter(e => e.frames.length).length,
               emoji: all.filter(isEmoji).map(e => e.id) };
    }""")
    check("초급 32종 전부 일러스트 — 이모지 0 (32/32)", info["begN"] == 32 and info["begEmoji"] == [], str(info))
    check("중급 30종 전부 일러스트 — 이모지 0 (30/30)", info["midN"] == 30 and info["midEmoji"] == [], str(info))
    check("상급 30종 전부 일러스트 — 이모지 0 (30/30)", info["advN"] == 30 and info["advEmoji"] == [], str(info))
    check("전체 76/76 종목 전부 일러스트 · 애니 65세트 · 남은 이모지 0",
          info["allN"] == 76 and info["illustrated"] == 76 and info["animSets"] == 65 and len(info["emoji"]) == 0,
          f"all={info['allN']} illus={info['illustrated']} anim={info['animSets']} emoji={info['emoji']}")
    hold_ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id).filter(id => !CircuitPickTest.state().deck.find(e => e.id === id).frames.length)")
    check("정적 홀드 11종목만 무프레임(1컷 유지) — 정확히 11", sorted(hold_ids) == sorted(V54_HOLD), str(sorted(hold_ids)))
    pg.close()

    # =====================================================================
    section("4. 카드 1:1 확인 — v54 새 21세트 · v54 21종 8장 뽑기 (이모지 0) · 순환 · shift 0")
    pg2 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg2, "anim")
    pg2.goto(BASE, wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    mism = []
    for x, want in list(V54_ANIM.items()):
        set_only(pg2, [x, "plank" if x != "plank" else "kneeplank"])
        pg2.reload(wait_until="load")
        pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        open_circuit(pg2)
        choose_diff(pg2, "all")
        set_count(pg2, 2)
        draw_and_flip(pg2)
        ci = cards_info(pg2)
        fr = [tuple(c["frames"].split("|")) for c in ci if c["frames"]]
        if len(ci) != 2 or len(fr) != 1 or fr[0] != tuple(want) or any(not c["loaded"] for c in ci if c["frames"]):
            mism.append((x, ci))
    check("v54 새 애니 21세트 카드 data-frames 1:1 일치", not mism, str(mism[:2]))

    # v54 새 21종목만 켜고 8장 뽑기 → 모두 ex-art · 이모지 배지 0 · 480ms 순환 · shift 0
    set_only(pg2, list(V54_ANIM.keys()))
    pg2.reload(wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg2)
    choose_diff(pg2, "all")
    set_count(pg2, 8)
    draw_and_flip(pg2)
    mc = cards_info(pg2)
    adv_ok = len(mc) == 8 and all(c["src"].startswith("img/ex/") and c["loaded"] and not c["badge"] for c in mc)
    check("v54 21종 8장 뽑기: 8장 모두 ex-art <img> 로드 · 이모지 배지 0", adv_ok, str(mc)[:300])
    broken = pg2.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("v54 카드 화면 깨진 이미지 0", broken == 0, str(broken))
    before = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => ({src:i.getAttribute('src'), r:i.getBoundingClientRect().toJSON()}))""")
    seen = {i: set() for i in range(len(before))}
    for _ in range(13):
        now = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => ({src:i.getAttribute('src'), r:i.getBoundingClientRect().toJSON()}))""")
        for i, x in enumerate(now):
            seen[i].add(x["src"])
        pg2.wait_for_timeout(240)
    anims = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => !!i.getAttribute('data-frames'))""")
    changed = [len(s) >= 2 for i, s in seen.items() if anims[i]]
    check("v54 카드 8장 모두 애니메이션: 480ms 프레임 순환", len(changed) == 8 and all(changed), str({k: sorted(v) for k, v in seen.items()}))
    after = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => i.getBoundingClientRect().toJSON())""")
    shift = max(max(abs(a[k] - b["r"][k]) for k in ("x", "y", "width", "height")) for b, a in zip(before, after))
    check("프레임이 바뀌어도 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"max shift {shift}")
    adv_shot = "cp-v54-live-cards.png" if LIVE else "cp-v54-cards.png"
    pg2.screenshot(path=os.path.join(DOWNLOADS, adv_shot))
    check("스크린샷 " + adv_shot + " 저장", os.path.getsize(os.path.join(DOWNLOADS, adv_shot)) > 10000)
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
    pg3.screenshot(path=os.path.join(DOWNLOADS, "cp-v54-mgr.png"))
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
