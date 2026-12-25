#!/usr/bin/env python3
"""
CIRCUIT PICK v47 (Patch 1.0.47) · 90개 구조(초급·중급·상급 30/30/30) + 2~3컷 캐릭터 애니메이션
================================================================================
  1) 버전: Patch 1.0.47 · sw circuitpick-v47 · ?v=47 · 애니메이션 프레임 sw 자산
  2) 홈: 74종목 · 난이도 라벨 초급 / 중급 / 상급 (고급 없음)
  3) 서킷: 초급 30 · 중급 30 · 상급 30 · 랜덤(ALL) 74
  4) 카드: 버피(4단계)·점프 스쿼트(2컷)·발끝 톡톡(2컷) data-frames <img> · 깨진 그림 0
  5) 480ms 자동 순환 · 프레임 바뀌어도 크기·위치 그대로 (layout shift 0)
  6) 타바타 다같이(지금/다음 동작) · 구역별 전체 카드도 같은 애니메이션
  7) 종목 관리 미리보기: 애니메이션 썸네일 · 새 종목(그림 없음)은 이모지 배지로 (깨진 <img> 없음)
  8) 콘솔/JS 오류 0
실행:
  python3 tests/verify-v47-anim.py                  # 로컬 (127.0.0.1:8847)
  python3 tests/verify-v47-anim.py https://.../     # 라이브
"""
import functools, http.server, mimetypes, os, socketserver, sys, threading, time, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")
PORT = 8847
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

results = []
T0 = time.time()
CONSOLE = []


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


def hook(pg, label):
    pg.on("console", lambda m: CONSOLE.append(f"{label}: {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def st(pg):
    return pg.evaluate("() => window.CircuitPickTest ? CircuitPickTest.state() : null")


def open_circuit(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    if not pg.is_visible("#hubCards .hub-card[data-mode='circuit']"):
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=12000)
    pg.wait_for_timeout(200)


def set_only(pg, keep):
    """기본 덱 중 keep 만 켜 두고 나머지는 끔 (localStorage)"""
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


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.47 · circuitpick-v47 · ?v=47)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    check("sw.js CACHE = circuitpick-v47", "const CACHE = 'circuitpick-v47';" in sw)
    check("sw.js 스크립트 ?v=47", all(f"./js/{n}.js?v=47" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]))
    check("sw.js 애니메이션 프레임 자산", all(f"./img/ex/{f}" in sw for f in ["burpee_1.webp", "burpee_2.webp", "burpee_3.webp", "jumpsquat_1.webp", "toetap_1.webp", "toetap_2.webp"]))
    check("index.html 스크립트 ?v=47", "js/core.js?v=47" in idx and "js/app.js?v=47" in idx)
    check("index.html Patch 1.0.47 배지", "Patch 1.0.47" in idx)
    check("index.html 난이도 라벨 상급 (고급 없음)", ">고급<" not in idx and ">상급<" in idx)

    # =====================================================================
    section("2. 홈 · 난이도 라벨 · 30/30/30 풀")
    pg = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg, "main")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    hub = pg.inner_text("#hubCards")
    check("홈: 74종목 문구", "74종목" in hub, hub[:100].replace("\n", " "))
    check("패치 배지 Patch 1.0.47", "Patch 1.0.47" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_circuit(pg)

    labels = pg.eval_on_selector_all("#diffs .diff span", "els => els.map(e => e.textContent.trim())")
    check("서킷 난이도 라벨 = 초급/중급/상급 (+랜덤)", labels[:3] == ["초급", "중급", "상급"] and "고급" not in labels, str(labels))
    counts = {}
    for d in ["beginner", "intermediate", "advanced", "all"]:
        choose_diff(pg, d)
        counts[d] = pg.inner_text("#poolCount").strip()
    check("풀: 초급 30 · 중급 30 · 상급 30 · 랜덤 74", counts == {"beginner": "30", "intermediate": "30", "advanced": "30", "all": "74"}, str(counts))
    choose_diff(pg, "advanced")
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v47-picker.png"))
    check("스크린샷 cp-v47-picker.png 저장", os.path.getsize(os.path.join(DOWNLOADS, "cp-v47-picker.png")) > 10000)

    deck_info = pg.evaluate("""() => {
      const C = window.CircuitCore;
      const f = C.deckFor;
      return { b: f('beginner').length, i: f('intermediate').length, a: f('advanced').length, all: C.DECK.length };
    }""")
    check("CircuitCore 덱: b=30 i=30 a=30 total=74", deck_info == {"b": 30, "i": 30, "a": 30, "all": 74}, str(deck_info))
    pg.close()

    # =====================================================================
    section("3. 3세트 애니메이션 카드 (버피·점프 스쿼트·발끝 톡톡)")
    pg2 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg2, "anim")
    pg2.goto(BASE, wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    set_only(pg2, ["burpee", "jumpsquat", "toetap"])
    pg2.reload(wait_until="load")
    pg2.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg2)
    choose_diff(pg2, "all")
    set_count(pg2, 3)
    draw_and_flip(pg2)

    cards = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
      const img = card.querySelector('img.ex-art');
      return { id: card.querySelector('.bname') ? card.querySelector('.bname').textContent : '',
               src: img ? img.getAttribute('src') : '', frames: img ? (img.getAttribute('data-frames') || '') : '',
               loaded: img ? !!(img.complete && img.naturalWidth > 0) : false,
               rect: img ? (r => ({x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}))(img.getBoundingClientRect()) : null };
    })""")
    ids = sorted(c["id"] for c in cards)
    check("3장 모두 애니메이션 그림 (팔벌려·버피·점프)", len(cards) == 3 and all(c["loaded"] and c["frames"] for c in cards), str(cards)[:300])
    frames_map = {c["id"]: c["frames"].split("|") for c in cards}
    check("버피 4단계 [1,2,1,3]", any(v == ["img/ex/burpee_1.webp", "img/ex/burpee_2.webp", "img/ex/burpee_1.webp", "img/ex/burpee_3.webp"] for v in frames_map.values()), str(frames_map))
    check("점프 스쿼트 2컷", any(v == ["img/ex/jumpsquat_1.webp", "img/ex/jumpsquat.webp"] for v in frames_map.values()), str(frames_map))
    check("발끝 톡톡 2컷", any(v == ["img/ex/toetap_1.webp", "img/ex/toetap_2.webp"] for v in frames_map.values()), str(frames_map))

    # 480ms 순환 확인 + layout shift 0
    before = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => ({src:i.getAttribute('src'), r:i.getBoundingClientRect().toJSON()}))""")
    seen = {i: set() for i in range(len(before))}
    src_log = []
    for _ in range(11):
        now = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => ({src:i.getAttribute('src'), r:i.getBoundingClientRect().toJSON()}))""")
        for i, x in enumerate(now):
            seen[i].add(x["src"])
        src_log.append([x["src"].split("/")[-1] for x in now])
        pg2.wait_for_timeout(240)
    check("480ms 자동 순환: 모든 카드가 2개 이상 프레임", all(len(s) >= 2 for s in seen.values()), str({k: sorted(v) for k, v in seen.items()}))
    after = pg2.evaluate("""() => Array.from(document.querySelectorAll('#grid .card img.ex-art')).map(i => i.getBoundingClientRect().toJSON())""")
    shift = max(max(abs(a[k] - b["r"][k]) for k in ("x", "y", "width", "height")) for b, a in zip(before, after))
    check("프레임이 바뀌어도 위치·크기 그대로 (layout shift 0)", shift < 0.5, f"max shift {shift}")
    pg2.screenshot(path=os.path.join(DOWNLOADS, "cp-v47-animated-cards.png"))
    check("스크린샷 cp-v47-animated-cards.png 저장", os.path.getsize(os.path.join(DOWNLOADS, "cp-v47-animated-cards.png")) > 10000)

    # =====================================================================
    section("4. 타바타 다같이 · 구역별 전체 애니메이션")
    pg2.click("#tabataLinkBtn")
    pg2.wait_for_function("() => CircuitPickTest.state().view === 'tabata'", timeout=12000)
    pg2.wait_for_timeout(500)
    ti = pg2.evaluate("""() => { const i = document.querySelector('#tabExArt img'); return i ? {src:i.getAttribute('src'), frames:i.getAttribute('data-frames')||'', loaded:!!(i.complete && i.naturalWidth>0)} : null; }""")
    check("타바타 지금 동작: 애니메이션 <img>", bool(ti and ti["loaded"] and ti["frames"]), str(ti))
    f1 = pg2.evaluate("() => document.querySelector('#tabExArt img').getAttribute('src')")
    pg2.wait_for_timeout(700)
    f2 = pg2.evaluate("() => document.querySelector('#tabExArt img').getAttribute('src')")
    check("타바타 지금 동작: 프레임이 바뀜", f1 != f2, f"{f1} → {f2}")
    pg2.screenshot(path=os.path.join(DOWNLOADS, "cp-v47-tabata.png"))
    check("스크린샷 cp-v47-tabata.png 저장", os.path.getsize(os.path.join(DOWNLOADS, "cp-v47-tabata.png")) > 10000)

    pg2.click("#tabView button[data-view='stations']")
    pg2.wait_for_timeout(500)
    st_cards = pg2.evaluate("""() => Array.from(document.querySelectorAll('#tabStationGrid .st-card')).map(c => {
      const i = c.querySelector('img'); const e = c.querySelector('.tab-ex-emoji');
      return { name: c.querySelector('.st-name') ? c.querySelector('.st-name').textContent : '', frames: i ? (i.getAttribute('data-frames')||'') : '', loaded: i ? !!(i.complete && i.naturalWidth>0) : false, emoji: e ? e.textContent : '' };
    })""")
    check("구역별 전체: 3장 모두 애니메이션 <img>", len(st_cards) == 3 and all(c["frames"] and c["loaded"] for c in st_cards), str(st_cards)[:300])
    s1 = pg2.evaluate("() => Array.from(document.querySelectorAll('#tabStationGrid img')).map(i => i.getAttribute('src'))")
    pg2.wait_for_timeout(600)
    s2 = pg2.evaluate("() => Array.from(document.querySelectorAll('#tabStationGrid img')).map(i => i.getAttribute('src'))")
    check("구역별 전체: 프레임이 바뀜", s1 != s2, f"{s1} → {s2}")
    pg2.screenshot(path=os.path.join(DOWNLOADS, "cp-v47-tabata-zone.png"))
    pg2.close()

    # =====================================================================
    section("5. 종목 관리 미리보기 · 그림 없는 종목 폴백")
    pg3 = browser.new_page(viewport={"width": 1280, "height": 800})
    hook(pg3, "mgr")
    pg3.goto(BASE, wait_until="load")
    pg3.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg3)
    pg3.click("#mgrBtn")
    pg3.wait_for_selector("#mgrModal.show", timeout=6000)
    pg3.wait_for_timeout(400)
    mgr = pg3.evaluate("""() => {
      const rows = Array.from(document.querySelectorAll('#builtinList .mrow'));
      const imgs = Array.from(document.querySelectorAll('#builtinList .mrow img'));
      const anim = imgs.filter(i => i.getAttribute('data-frames'));
      return { rows: rows.length,
               imgs: imgs.length,
               anim: anim.length,
               loaded: imgs.every(i => i.complete && i.naturalWidth > 0),
               broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length,
               fallbackEmoji: rows.filter(r => !r.querySelector('img') && (r.querySelector('.remoji')||{}).textContent.trim()).length };
    }""")
    check("종목 관리: 기본 74줄", mgr["rows"] == 74, str(mgr))
    check("종목 관리: 애니메이션 썸네일 3개 (버피·점프 스쿼트·발끝 톡톡)", mgr["anim"] == 3, str(mgr))
    check("종목 관리: 그림 있는 줄 모두 로드 · 깨진 <img> 0", mgr["loaded"] and mgr["broken"] == 0, str(mgr))
    check("종목 관리: 그림 없는 종목은 이모지 폴백", mgr["fallbackEmoji"] >= 40, str(mgr))
    pg3.click("#mgrClose")
    pg3.wait_for_timeout(200)

    # 그림 없는 종목(무릎 높이 들기) 카드 폴백
    set_only(pg3, ["highknee_slow", "toetap"])
    pg3.reload(wait_until="load")
    pg3.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg3)
    choose_diff(pg3, "all")
    set_count(pg3, 2)
    draw_and_flip(pg3)
    fb = pg3.evaluate("""() => Array.from(document.querySelectorAll('#grid .card')).map(c => ({
      name: c.querySelector('.bname') ? c.querySelector('.bname').textContent : '',
      img: c.querySelectorAll('img.ex-art').length, badge: c.querySelector('.ex-badge') ? c.querySelector('.ex-badge').textContent : '',
      broken: Array.from(c.querySelectorAll('img')).filter(i => i.complete && i.naturalWidth === 0).length }))""")
    hk = [c for c in fb if "무릎" in c["name"]]
    check("그림 없는 신규 종목: 이모지 배지로 표시 · 깨진 <img> 0", len(hk) == 1 and hk[0]["img"] == 0 and hk[0]["badge"] and hk[0]["broken"] == 0, str(fb))
    check("같은 카드 중 발끝 톡톡은 애니메이션 <img>", any(c["img"] == 1 for c in fb), str(fb))
    pg3.close()

    # =====================================================================
    section("6. 폰 화면 가로 넘침 없음")
    pg4 = browser.new_page(viewport={"width": 390, "height": 844})
    hook(pg4, "phone")
    pg4.goto(BASE, wait_until="load")
    pg4.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    open_circuit(pg4)
    ov = pg4.evaluate("() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")
    check("폰(390px) 가로 넘침 없음", ov <= 1, f"overflow {ov}")
    pg4.close()

    section("7. 콘솔 · JS 오류")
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
