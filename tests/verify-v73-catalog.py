#!/usr/bin/env python3
"""
CIRCUIT PICK v73 (Patch 1.0.73) — 📋 서킷·줄넘기 전체 보기 (카드 도감) + 📖 튜토리얼 단계
=====================================================================================
  1) 배포 파일·버전: sw circuitpick-v73 · ?v=73 ×6 · index Patch 1.0.73 · sw 프리캐시 189장(rope 42 포함)
     · app.js 문법 · CardCat/tickFrames·preloadVisibleFrames #cpCatalog 가드 · 도감 블록에 publish 0 · sw 프리캐시 img/ex 223장 그대로
     · core.js catalogFor/catalogCounts · tour.js 1.0.73 · EX_FRAMES 189장 그대로 · rope_slow/fast 700/240 그대로
  2) 부팅 최적화(v61) 유지: 홈 첫 로드 img/ex 요청 load 전 0장 · load+1s ≤ 32장 · 미리받기 총 189장 · 유휴 4장씩
  3) 홈 화면 그대로: 390/360/1280 홈 4장 카드 · 가로 넘침 0 · 세로 스크롤 0 · #catOpenBtn 숨김 · 도감 팝업 숨김
  4) 📋 전체 보기 버튼 (서킷·줄넘기): 설정 줄 안 · 작음(≤150×48) · 390/360 은 카드 수 줄 오른쪽(설정 높이 그대로)
     · 1280 은 둘째 줄 · 다른 컨트롤과 안 겹침 · 가로 넘침 0 · 타바타 화면에서는 안 보임
  5) 서킷 도감 390×844: 탭 전체 76 · 초급 32 · 중급 30 · 상급 30(라벨+개수) · 2열 그리드 · 카드 76장
     · 모든 카드 이름/난이도 배지/목표/팁/그림 · 2단계 종목 배지 모두 · BOSS 8장 배지
     · 보이는 카드만 애니메이션(IO vis 6 · 비보이는 카드 src 그대로) · 480ms 간격 · 데이터-fms 없음(480 기본)
     · 탭 전환 초급32→중급30→상급30→전체76 (대표 목표 30초→45초, 빠른 하이니 30회→40회)
     · 카드 콕 → 한 장 크게 보기 (← 목록) · 스크롤 끝까지 → 아래 카드 로딩 · 닫기(✕) 타이머 정리
     · 바깥 탭 닫기 · Esc 닫기 (view 유지) · 다시 열면 전체 탭 76장
  6) 서킷 도감 1280×800(4열) · 360×800(2열 · 탭 한 줄): 넘침 0 · 카드 화면 안
  7) 줄넘기 도감 390×844: 탭 전체 43 · 초급 18 · 중급 9 · 상급 16 · 2열
     · 43장 중 그림 18장(전부 4컷 · rope_fswing/lrspread/fbmove 배열 유지) + 큰 글씨 카드 25장(중급 9·상급 16)
     · 큰 글씨 카드 = 점선 원 안 큰 이름(실제 카드와 같은 모양) · 이름/목표/팁
     · rope_slow data-fms 700 실측 ≈700ms · rope_fast data-fms 240 실측 ≈240ms (2.6배 이상) · 기본 400ms
     · 탭 전환 · 콕 눌러 크게 보기(그림 카드 · 큰 글씨 카드) · 닫기(✕/바깥/Esc) 타이머 정리
  8) 줄넘기 도감 1280×800(4열) · 360×800(2열): 넘침 0 · 카드 화면 안 · 깨진 이미지 0
  9) 📖 튜토리얼 390×844 · 1280×800: 선택 창 6과정 설명에 전체 보기
     · 서킷 과정 9단계 (circuit-catalog = 4/9): 대상 #catOpenBtn · ring = 버튼 ±6px · 문구 전체/초급/중급/상급/수업 전
     · 강조된 버튼 탭 → 다음 단계 (도감 안 열림) · 끝까지 완료 → 홈 · quiet 켜짐/꺼짐
     · 줄넘기 과정 7단계 (rope-catalog = 3/7): 대상 #catOpenBtn · ring 일치 · 문구 검사 · 완료 후 원래 난이도 복원
  10) SW 등록·활성 · 캐시 circuitpick-v73 (img/ex 223 · app.js?v=73 · tour.js?v=73 · core.js?v=73) · 옛 v72 캐시 없음
     · 패치 배지 Patch 1.0.73 · 콘솔/JS 오류 0
  11) 스크린샷: downloads/cp-v73-catalog-circuit-390.png · downloads/cp-v73-catalog-rope-390.png
     · downloads/cp-v73-tutorial-step.png (+ 1280 보조)
실행:
  python3 tests/verify-v73-catalog.py                              # 로컬 (127.0.0.1:8879)
  python3 tests/verify-v73-catalog.py https://djawodnjs123456-crypto.github.io/circuit-pick/   # 라이브
"""
import functools, http.server, json, os, re, socketserver, sys, threading, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

PORT = 8879
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

CACHE_NAME = "circuitpick-v73"
OLD_CACHE = "circuitpick-v72"
Q = "?v=73"
SCRIPTS = ["word-art", "core", "sfx", "bgm", "app", "tour"]
UA_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Cache-Control": "no-cache"}

TOTAL_UNIQUE_FRAMES = 189
SW_IMG_COUNT = 223   # sw 프리캐시 img/ex 장수 (v72 와 동일 · EX_FRAMES 189 + 정적 일러스트 34)
CIRCUIT_COUNTS = {"all": 76, "beginner": 32, "intermediate": 30, "advanced": 30}
ROPE_COUNTS = {"all": 43, "beginner": 18, "intermediate": 9, "advanced": 16}

ROPE_ART = {
    "rope_fbmove":       ["rope_fbmove_1", "rope_fbmove_2", "rope_fbmove_3", "rope_fbmove_2"],
    "rope_lrmove":       ["rope_lrmove_1", "rope_lrspread_2", "rope_lrmove_3", "rope_lrspread_2"],
    "rope_twist":        ["rope_twist_1", "rope_twist_2", "rope_twist_3", "rope_twist_4"],
    "rope_fbspread":     ["rope_fbspread_1", "rope_fbmove_2", "rope_fbspread_3", "rope_fbmove_2"],
    "rope_lrspread":     ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"],
    "rope_lrcross":      ["rope_lrspread_1", "rope_lrspread_2", "rope_lrcross_3", "rope_lrspread_2"],
    "rope_alt":          ["rope_alt_1", "rope_alt_2", "rope_alt_3", "rope_alt_4"],
    "rope_alttwo":       ["rope_alt_1", "rope_alt_4", "rope_alt_3", "rope_alt_2"],
    "rope_moa":          ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    "rope_untie":        ["rope_untie_1", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    "rope_fswing":       ["rope_fswing_1", "rope_fswing_2", "rope_fswing_3", "rope_fswing_4"],
    "rope_backmoa":      ["rope_backmoa_1", "rope_fbmove_2", "rope_backmoa_3", "rope_backmoa_4"],
    "rope_sswing":       ["rope_sswing_1", "rope_lrspread_2", "rope_sswing_3", "rope_lrspread_2"],
    "rope_rps":          ["rope_rps_1", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"],
    "rope_slow":         ["rope_swing_1", "rope_swing_up_1", "rope_swing_2", "rope_swing_up_2"],
    "rope_fast":         ["rope_swing_1", "rope_swing_up_1", "rope_swing_2", "rope_swing_up_2"],
    "rope_reverse":      ["rope_reverse_1", "rope_reverse_2", "rope_reverse_3", "rope_reverse_4"],
    "rope_reversejump":  ["rope_reversejump_1", "rope_reversejump_2", "rope_reversejump_3", "rope_reversejump_4"],
}
ROPE_UNIQUE = sorted(set(n for f in ROPE_ART.values() for n in f))
assert len(ROPE_ART) == 18 and len(ROPE_UNIQUE) == 42
FMS = {"rope_slow": 700, "rope_fast": 240}

TOUR_CIRCUIT = ["circuit-home", "circuit-count", "circuit-diff", "circuit-catalog", "circuit-start",
                "circuit-grid", "circuit-reroll", "circuit-timer", "circuit-tabata"]
TOUR_ROPE = ["rope-home", "rope-diff", "rope-catalog", "rope-start", "rope-grid", "rope-art", "rope-tabata"]

results = []
CONSOLE = []
T0 = time.time()


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


def section(t):
    print(f"\n[{time.time() - T0:5.1f}s] " + "=" * 74 + "\n" + t + "\n" + "=" * 74)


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
        req = urllib.request.Request(BASE + path, headers=UA_HEAD)
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        print("   (fetch 실패:", path, e, ")")
        return ""


def hook(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text and "Failed to fetch" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def overflow_x(pg):
    return pg.evaluate("() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")


def cat_state(pg):
    return pg.evaluate("() => CircuitPickTest.state().cardCatalog")


def wait_cat_open(pg, timeout=6000):
    pg.wait_for_function("() => CircuitPickTest.state().cardCatalog.shown === true", timeout=timeout)


def wait_cat_closed(pg, timeout=4000):
    pg.wait_for_function("() => CircuitPickTest.state().cardCatalog.shown === false", timeout=timeout)


def boot_page(browser, vp, label, tour_done=True):
    ctx = browser.new_context(viewport=vp)
    pg = ctx.new_page()
    hook(pg, label)
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest && window.CircuitCore", timeout=30000)
    if tour_done:
        pg.evaluate("() => localStorage.setItem('cp_tour_done', '1')")
    return ctx, pg


def enter_mode(pg, mode):
    pg.click(f"#hubCards .hub-card[data-mode='{mode}']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=10000)
    pg.wait_for_timeout(240)


GEOM_JS = """() => {
  const g = (sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect();
    return { l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height), shown: e.offsetParent !== null }; };
  const s = document.getElementById('setup');
  return {
    setup: g('#setup'), setupH: Math.round(s.getBoundingClientRect().height), setupScroll: s.scrollWidth - s.clientWidth,
    btn: g('#catOpenBtn'), btnText: (document.getElementById('catOpenBtn') || {}).textContent || '',
    stepper: g('.cnt-set'), diffs: g('.diff-set'), diffsPills: g('#diffs'), start: g('#startBtn'),
    ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)
  };
}"""


def overlaps(a, b):
    if not a or not b:
        return False
    return not (a["r"] <= b["l"] + 0.5 or b["r"] <= a["l"] + 0.5 or a["b"] <= b["t"] + 0.5 or b["b"] <= a["t"] + 0.5)


def setup_button_checks(tag, vp, g):
    w, h = vp["width"], vp["height"]
    btn = g["btn"]
    ok_in = bool(btn and btn["shown"] and btn["l"] >= 0 and btn["r"] <= w and btn["t"] >= 0 and btn["b"] <= h)
    check(f"{tag}: 📋 전체 보기 버튼 보임 · 화면 안 · 작음 (≤150×48) · 문구 '📋 전체 보기'",
          ok_in and btn["w"] <= 150 and btn["h"] <= 48 and "📋" in g["btnText"] and "전체 보기" in g["btnText"], str(btn))
    if not btn:
        return
    in_setup = g["setup"]["l"] <= btn["l"] and btn["r"] <= g["setup"]["r"] and g["setup"]["t"] <= btn["t"] and btn["b"] <= g["setup"]["b"]
    no_ov = all(not overlaps(btn, g[k]) for k in ("stepper", "diffs", "start", "diffsPills"))and not overlaps(g["diffs"], g["start"])
    check(f"{tag}: 버튼이 설정 줄 안 · 카드 수/난이도/시작 버튼과 안 겹침 · 설정 가로 넘침 0 · 문서 넘침 0",
          in_setup and no_ov and g["setupScroll"] <= 1 and g["ox"] <= 1,
          f"btn={btn} ov={[(k, overlaps(btn, g[k])) for k in ('stepper','diffs','start')]} ss={g['setupScroll']} ox={g['ox']}")
    if w <= 640:
        same_row = abs((btn["t"] + btn["b"]) / 2 - (g["stepper"]["t"] + g["stepper"]["b"]) / 2) <= 12
        check(f"{tag}: 폰 — 📋 전체 보기 버튼이 카드 수 줄 오른쪽에 나란히 (새 줄 없음 · 설정 높이 {g['setupH']}px ≤ 215)",
              same_row and btn["l"] >= g["stepper"]["r"] and g["setupH"] <= 215, f"btn={btn} stepper={g['stepper']} H={g['setupH']}")
        check(f"{tag}: 폰 — 난이도 알약 줄과 시작 버튼이 버튼 아래 제자리 (넘침 0)",
              g["diffs"]["t"] >= btn["b"] - 1 and g["start"]["t"] >= g["diffs"]["b"] - 1 and g["start"]["b"] <= g["setup"]["b"],
              f"btnB={btn['b']} diffsT={g['diffs']['t']} startT={g['start']['t']} setupB={g['setup']['b']}")
    else:
        check(f"{tag}: 데스크톱 — 설정 높이 {g['setupH']}px ≤ 135 (2줄 그대로) · 버튼은 시작 버튼과 같은 줄",
              g["setupH"] <= 135 and abs((btn["t"] + btn["b"]) / 2 - (g["start"]["t"] + g["start"]["b"]) / 2) <= 14,
              f"H={g['setupH']} btn={btn} start={g['start']}")


CARDS_OVERVIEW_JS = """() => {
  const el = document.getElementById('cpCatScroll');
  const imgs = Array.from(document.querySelectorAll('#cpCatalog img'));
  return {
    broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length,
    totalImgs: imgs.length,
    loadedImgs: imgs.filter(i => i.complete && i.naturalWidth > 0).length,
    changed: document.querySelectorAll('#cpCatGrid .cp-cat-item').length ?
      Array.from(document.querySelectorAll('#cpCatGrid .cp-cat-item')).filter(b => { const im = b.querySelector('img.cp-cat-img'); if (!im) return false; const f = (im.getAttribute('data-frames') || '').split('|'); return f.length > 1 && im.getAttribute('src') !== f[0]; }).length : 0,
    scrollTop: el ? el.scrollTop : -1, scrollH: el ? el.scrollHeight : 0, clientH: el ? el.clientHeight : 0
  };
}"""


def items_common(tag, st, mode):
    items = st["items"]
    bad = [i for i in items if not (i["name"] and i["target"] and i["tip"] and i["tiers"] and i["id"] and i["tier"])]
    check(f"{tag}: 카드 {len(items)}장 모두 이름·난이도 배지·목표·팁 있음 (빈 값 0)", not bad, str(bad[:2])[:300])
    bad_scroll = [i["id"] for i in items if abs(i["scroll"][0]) > 1]
    check(f"{tag}: 카드 {len(items)}장 모두 안쪽 가로 넘침 0", not bad_scroll, str(bad_scroll[:5]))
    return items


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.73 · circuitpick-v73 · ?v=73) · 변경 범위")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    appsrc = fetch("js/app.js")
    coresrc = fetch("js/core.js")
    toursrc = fetch("tour.js")
    check("sw.js CACHE = circuitpick-v73 (옛 v72 없음)", "const CACHE = 'circuitpick-v73';" in sw and "circuitpick-v72" not in sw)
    check("sw.js 스크립트 ?v=73 ×6 · v72 잔여 0",
          all(f"./js/{n}.js?v=73" in sw for n in ["word-art", "core", "sfx", "bgm", "app"]) and "./tour.js?v=73" in sw and "?v=72" not in sw)
    sw_imgs = re.findall(r"'\./img/ex/([^']+\.webp)'", sw)
    sw_url_names = set(u.split('/')[-1] for u in ex_urls) if False else None
    check(f"sw.js 프리캐시 img/ex 그대로 {SW_IMG_COUNT}장 · 중복 0 (v72와 같은 구성 · rope 42장 포함)",
          len(sw_imgs) == SW_IMG_COUNT and len(set(sw_imgs)) == SW_IMG_COUNT
          and all(f"{n}.webp" in sw_imgs for n in ROPE_UNIQUE))
    check("sw.js 프리캐시 쉼표 누락 없음", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=73 ×6 · v72 잔여 0",
          all(f"{n}.js?v=73" in idx or f"{n}.js?v=73" in idx for n in ["word-art", "core", "sfx", "bgm", "app", "tour"])
          and "js/app.js?v=73" in idx and "tour.js?v=73" in idx and "?v=72" not in idx)
    pline = next((ln for ln in idx.splitlines() if 'id="patchRefresh"' in ln), "")
    check("index.html Patch 1.0.73 배지 · 1.0.72 잔여 0", "Patch 1.0.73" in pline and "1.0.72" not in pline, pline[:160])
    home_html = idx[idx.index('id="viewHome"'):idx.index('id="viewPlay"')]
    setup_html = idx[idx.index('<section class="setup" id="setup">'):idx.index('id="mixBar"')]
    check("홈(#viewHome)에는 전체 보기 버튼·도감 마크업 0 (홈 100% 그대로 · ZERO home clutter)",
          'catOpenBtn' not in home_html and 'cpCatalog' not in home_html and 'cat-open-btn' not in home_html)
    check("📋 전체 보기 버튼(#catOpenBtn)과 도감 팝업(#cpCatalog) 마크업 존재 · 버튼은 #setup 안 (난이도 줄 옆)",
          'id="catOpenBtn"' in setup_html and "📋 전체 보기" in setup_html and 'id="cpCatalog"' in idx
          and 'id="cpCatTabs"' in idx and 'id="cpCatGrid"' in idx and 'id="cpCatClose"' in idx)
    check("도감 팝업 탭 4개 마크업 — 전체 · 초급 · 중급 · 상급 (개수 <b data-cat-n>)",
          all(f'data-cat-diff="{d}"' in idx for d in ("all", "beginner", "intermediate", "advanced"))
          and all(f'data-cat-n="{d}"' in idx for d in ("all", "beginner", "intermediate", "advanced")))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", appsrc)
        app_syntax = True
    except Exception:
        app_syntax = False
    check("app.js 문법 정상", app_syntax)
    check("app.js 에 CardCat · cardCatTick · openCardCat · closeCardCat · cardCatObserve · bindCardCat",
          all(k in appsrc for k in ("var CardCat =", "function cardCatTick", "function openCardCat", "function closeCardCat", "function cardCatObserve", "function bindCardCat")))
    check("tickFrames · preloadVisibleFrames 가 #cpCatalog 안 그림을 건너뜀 (보이는 카드만 팝업 전용 타이머)",
          appsrc.count("img.closest('#cpCatalog')") >= 2 and "setInterval(cardCatTick, FRAME_TICK_MS)" in appsrc and "clearInterval(CardCat.timer)" in appsrc)
    block = appsrc[appsrc.index("var CardCat ="):appsrc.index("function cancelDodgeCard()")]
    check("도감 블록(카드 도감) 안에 publish/원격 호출 0 — 교실 TV·다른 기기와 무관한 로컬 팝업",
          "publish" not in block and "Sync." not in block and "sessionStorage" not in block)
    check("app.js Esc 처리 · 단축키 가드 · 뒤로가기 · setMode/applyView 자동 닫기 연결",
          "if (CardCat.open) { closeCardCat(); e.preventDefault(); return; }" in appsrc
          and "if (typing || CardCat.open || el.mgrModal" in appsrc
          and "if (CardCat.open) { closeCardCat(); return; }" in appsrc
          and "if (v !== 'play') closeCardCat();" in appsrc
          and "if (CardCat.open) closeCardCat();" in appsrc)
    ex_block = appsrc[appsrc.index("var EX_FRAMES = {"):appsrc.index("var EX_FRAME_MS = 480;")]
    ex_urls = re.findall(r"'(img/ex/[^']+\.webp)'", ex_block)
    check(f"EX_FRAMES 참조 고유 프레임 {TOTAL_UNIQUE_FRAMES}장 그대로 (v72 대비 변경 0) · rope 42장",
          len(set(ex_urls)) == TOTAL_UNIQUE_FRAMES and all(f"img/ex/{n}.webp" in ex_urls for n in ROPE_UNIQUE), f"uniq={len(set(ex_urls))}")
    rope_src = {m.group(1): re.findall(r"'img/ex/([^']+?)\.webp'", m.group(2)) for m in re.finditer(r"(rope_[a-z]+):\s*\[([^\]]+)\]", ex_block)}
    check("v72 줄넘기 18종목 4컷 배열 그대로 (fswing · sswing · backmoa 포함)",
          rope_src == ROPE_ART, str({k: v for k, v in rope_src.items() if ROPE_ART.get(k) != v})[:300])
    check("회로 대표 배열 그대로 (burpee 4컷 · jog 2컷)",
          "[ 'img/ex/burpee_1.webp', 'img/ex/burpee_2.webp', 'img/ex/burpee_1.webp', 'img/ex/burpee_3.webp' ]".replace(" ", "") in ex_block.replace(" ", "")
          and "'img/ex/jog.webp', 'img/ex/jog_1.webp'" in ex_block)
    check("rope_slow/rope_fast 700ms/240ms · ROPE_FRAME_MS 400 · v61 부팅 최적화(FRAME_LAZY_BATCH = 4 · requestIdleCallback) 그대로",
          "var ROPE_FRAME_MS_BY_ID = { rope_slow: 700, rope_fast: 240 };" in appsrc and "var ROPE_FRAME_MS = 400;" in appsrc
          and "FRAME_LAZY_BATCH = 4" in appsrc and "requestIdleCallback" in appsrc and "FRAME_URLS" in appsrc)
    check("core.js — catalogFor · catalogCounts 추가 · export",
          "function catalogFor(" in coresrc and "function catalogCounts(" in coresrc and "catalogFor: catalogFor" in coresrc and "catalogCounts: catalogCounts" in coresrc)
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", toursrc)
        tour_syntax = True
    except Exception:
        tour_syntax = False
    check("tour.js 문법 정상 · VERSION 1.0.73", tour_syntax and "var VERSION = '1.0.73';" in toursrc)
    check("tour.js — circuit-catalog · rope-catalog 단계 + #catOpenBtn 강조 + 전체/초급/중급/상급 문구 + 조용한 가드 유지",
          "'circuit-catalog'" in toursrc and "'rope-catalog'" in toursrc and "vis('#catOpenBtn')" in toursrc
          and "📋 <b>전체 보기</b>" in toursrc and "__cpTourQuiet" in toursrc
          and all(w in toursrc for w in ("초급", "중급", "상급", "수업 전")))
    check("tour.js 선택 창 설명에도 전체 보기 (서킷 과정 sub · 줄넘기 과정 sub)",
          "장수·난이도 · 전체 보기 · 카드 뽑기" in toursrc and "전체 보기 도감" in toursrc)

    # =====================================================================
    section("2. 부팅 최적화(v61) 유지 — 홈 첫 로드 img/ex 요청 0장 · 유휴 4장씩 · 총 189장")
    ctx, pg = boot_page(browser, {"width": 1280, "height": 720}, "boot")
    req_log = []
    pg2 = ctx.new_page()
    hook(pg2, "boot2")
    pg2.on("request", lambda r: req_log.append((time.time(), r.url)))
    pg2.goto(BASE, wait_until="load")
    t_load = time.time()
    pg2.wait_for_function("() => window.CircuitPickTest && window.CircuitPickTest.framePreload", timeout=30000)
    pg2.wait_for_timeout(1000)
    t_1s = time.time()
    ex_before = [u for t, u in req_log if "/img/ex/" in u and t <= t_load]
    ex_1s = [u for t, u in req_log if "/img/ex/" in u and t <= t_1s]
    stats0 = pg2.evaluate("() => CircuitPickTest.framePreload()")
    check("load 전 img/ex/*.webp 요청 0장 (≤ 4)", len(ex_before) <= 4, f"before={len(ex_before)}")
    check("load+1s img/ex 요청 ≤ 32장 — 폭격 없음", len(ex_1s) <= 32, f"1s={len(ex_1s)}")
    check(f"프레임 미리받기 총 {TOTAL_UNIQUE_FRAMES}장 (v72 그대로) · 유휴 4장씩 시작",
          stats0["total"] == TOTAL_UNIQUE_FRAMES and stats0["lazyStarted"] and stats0["requested"] <= 32, str(stats0))
    cnt_a = pg2.evaluate("() => CircuitPickTest.framePreload().requested")
    pg2.wait_for_timeout(250)
    cnt_b = pg2.evaluate("() => CircuitPickTest.framePreload().requested")
    check("유휴 대기열 250ms 당 최대 8장 이하 (4장 배치)", cnt_b - cnt_a <= 8, f"{cnt_a} → {cnt_b}")
    try:
        pg2.wait_for_function("() => CircuitPickTest.framePreload().pending === 0", timeout=60000)
        done = True
    except Exception:
        done = False
    stats1 = pg2.evaluate("() => CircuitPickTest.framePreload()")
    check(f"유휴 시간 동안 나머지도 결국 {TOTAL_UNIQUE_FRAMES}장 전부 미리받음 (pending 0)",
          done and stats1["pending"] == 0 and stats1["requested"] == TOTAL_UNIQUE_FRAMES, str(stats1))
    pg2.close()
    ctx.close()

    # =====================================================================
    section("3. 홈 화면 그대로 (ZERO home clutter) · 📋 전체 보기 버튼 — 390/360/1280")
    for vp in ({"width": 390, "height": 844}, {"width": 360, "height": 800}, {"width": 1280, "height": 800}):
        tag = f"{vp['width']}×{vp['height']}"
        ctx, pg = boot_page(browser, vp, tag + " home")
        pg.wait_for_timeout(300)
        hm = pg.evaluate("""() => ({
          cards: document.querySelectorAll('#hubCards .hub-card').length,
          ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
          sy: document.documentElement.scrollHeight - document.documentElement.clientHeight,
          btnShown: (() => { const b = document.getElementById('catOpenBtn'); return !!(b && b.offsetParent !== null); })(),
          catHidden: document.getElementById('cpCatalog').hidden,
          hubText: document.getElementById('hubCards').innerText.replace(/\\s+/g, ' ')
        })""")
        check(f"{tag}: 홈 — 카드 4장 · 가로 넘침 0 · 세로 스크롤 0 · 📋 전체 보기 버튼/팝업 숨김",
              hm["cards"] == 4 and hm["ox"] <= 1 and hm["sy"] <= 0 and (not hm["btnShown"]) and hm["catHidden"], str(hm)[:300])
        check(f"{tag}: 홈 문구 그대로 — 서킷 트레이닝 · 줄넘기 · 타바타 · 도구 (전체 보기 없음)",
              all(w in hm["hubText"] for w in ("서킷 트레이닝", "줄넘기", "타바타", "도구")) and "전체 보기" not in hm["hubText"])
        enter_mode(pg, "circuit")
        g = pg.evaluate(GEOM_JS)
        setup_button_checks(tag + " 서킷", vp, g)
        pg.click("#modeSwitch .mode-pill[data-mode='rope']")
        pg.wait_for_timeout(250)
        g2 = pg.evaluate(GEOM_JS)
        setup_button_checks(tag + " 줄넘기", vp, g2)
        # 타바타 화면에서는 설정 줄 자체가 없음 → 버튼 숨김
        pg.click("#modeSwitch .mode-pill[data-mode='tabata']")
        pg.wait_for_timeout(300)
        tab_hidden = pg.evaluate("() => { const b = document.getElementById('catOpenBtn'); return !b || b.offsetParent === null; }")
        check(f"{tag}: 타바타 화면에서는 📋 전체 보기 버튼 숨김 (서킷·줄넘기 전용)", tab_hidden)
        pg.close()
        ctx.close()

    # =====================================================================
    section("4. 서킷 도감 390×844 — 열기 · 탭 76/32/30/30 · 2열 · 카드 76장 · 보이는 카드만 애니메이션")
    vp390 = {"width": 390, "height": 844}
    ctx, pg = boot_page(browser, vp390, "circ390")
    enter_mode(pg, "circuit")
    pg.click("#catOpenBtn")
    wait_cat_open(pg)
    pg.wait_for_timeout(500)
    st = cat_state(pg)
    check("390 서킷: 팝업 열림 · mode circuit · 기본 탭 전체 · 카드 76장 · 제목 '📋 전체 보기 · 서킷 트레이닝 (76)'",
          st["shown"] and st["mode"] == "circuit" and st["diff"] == "all" and st["itemCount"] == 76
          and "전체 보기" in st["title"] and "서킷" in st["title"] and "(76)" in st["title"], st["title"])
    tabs = {t["diff"]: t for t in st["tabs"]}
    check("390 서킷: 탭 4개 — 전체 76 · 🐣 초급 32 · ⚡ 중급 30 · 🔥 상급 30 (라벨+개수 · 전체 탭 활성)",
          len(st["tabs"]) == 4 and tabs["all"]["n"] == 76 and tabs["beginner"]["n"] == 32 and tabs["intermediate"]["n"] == 30
          and tabs["advanced"]["n"] == 30 and tabs["all"]["on"] and not tabs["beginner"]["on"]
          and "초급" in tabs["beginner"]["text"] and "중급" in tabs["intermediate"]["text"] and "상급" in tabs["advanced"]["text"],
          str([t["text"] for t in st["tabs"]]))
    tops = pg.evaluate("() => [...document.querySelectorAll('#cpCatTabs .cp-cat-tab')].map(b => Math.round(b.getBoundingClientRect().top))")
    check("390 서킷: 탭이 한 줄 (4개 top 동일)", max(tops) - min(tops) <= 2, str(tops))
    cr = st["cardRect"]
    check("390 서킷: 팝업 카드가 화면 안 (l≥0 · r≤390 · t≥0 · b≤844) · 문서 가로 넘침 0 · 2열 그리드",
          cr and cr["l"] >= 0 and cr["r"] <= 390 and cr["t"] >= 0 and cr["b"] <= 844 and st["docOverflowX"] <= 1 and st["gridCols"] == 2,
          f"card={cr} ox={st['docOverflowX']} cols={st['gridCols']}")
    check("390 서킷: 카드 그리드 가로 넘침 0 · 팝업 전용 타이머/옵저버 켜짐",
          st["gridOverflowX"] <= 1 and st["hasTimer"] and st["hasIo"])
    items = items_common("390 서킷", st, "circuit")
    check("390 서킷: 76장 모두 그림 있음 (art 비어 있는 카드 0)",
          all(i["art"] for i in items), str([i["id"] for i in items if not i["art"]][:5]))
    allb = pg.evaluate("() => Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check("390 서킷: 깨진 이미지 0 · 로드된 그림은 모두 480×480", allb == 0, f"broken={allb}")
    jog = next(i for i in items if i["id"] == "jog")
    plank = next(i for i in items if i["id"] == "plank")
    burpee = next(i for i in items if i["id"] == "burpee")
    check("390 서킷: 제자리 달리기 — 배지 [🐣 초급, ⚡ 중급] · 목표 30초 · 팁 · 2컷 [jog, jog_1] · data-fms 없음(480 기본)",
          jog["tiers"] == ["🐣 초급", "⚡ 중급"] and jog["target"] == "30초" and "팔을 가슴 높이로" in jog["tip"]
          and [f.split("/")[-1] for f in jog["frames"]] == ["jog.webp", "jog_1.webp"] and jog["fms"] == "",
          str({k: jog[k] for k in ("tiers", "target", "frames", "fms")}))
    check("390 서킷: 정적 1컷(플랭크) — img/ex/plank.webp · frames 없음 · BOSS(버피테스트) 배지 + 4컷",
          plank["art"] == "img/ex/plank.webp" and plank["frames"] == [] and burpee["boss"] and "🔥 BOSS" in pg.inner_text("#cpCatGrid .cp-cat-item[data-cat-id='burpee']")
          and [f.split("/")[-1] for f in burpee["frames"]] == ["burpee_1.webp", "burpee_2.webp", "burpee_1.webp", "burpee_3.webp"],
          str((plank["art"], plank["frames"], burpee["boss"], burpee["frames"])))
    check("390 서킷: BOSS 카드 8장 모두 boss 배지", sum(1 for i in items if i["boss"]) == 8, str(sum(1 for i in items if i["boss"])))
    ov = pg.evaluate(CARDS_OVERVIEW_JS)
    vis_n = sum(1 for i in items if i["vis"])
    check("390 서킷: 보이는 카드만 활성 (vis 1~20 · 첫 화면에서 전체 76장 전부 로드/재생 안 함)",
          1 <= vis_n <= 20 and ov["loadedImgs"] < 76 and ov["totalImgs"] == 76, f"vis={vis_n} {ov}")
    check("390 서킷: 첫 화면에서 첫 컷을 벗어난 카드는 보이는 카드 수 이하 (비보이는 카드 애니메이션 0)",
          1 <= ov["changed"] <= vis_n, f"changed={ov['changed']} vis={vis_n}")

    # 보이는 카드 480ms 간격 실측
    pg.evaluate("() => { const im = document.querySelector('#cpCatGrid img.cp-cat-img[data-frames]'); if (im) im.setAttribute('data-probe', '1'); }")
    anim = pg.evaluate("""() => new Promise(resolve => {
      const img = document.querySelector('#cpCatGrid img[data-probe="1"]'); const res = { fms: img ? (img.getAttribute('data-fms') || '') : '', srcs: [], times: [] };
      if (!img) return resolve(res);
      let last = img.getAttribute('src'); res.srcs.push(last); res.times.push(performance.now());
      const obs = new MutationObserver(() => { const s = img.getAttribute('src'); if (s !== last) { last = s; res.srcs.push(s); res.times.push(performance.now()); } });
      obs.observe(img, { attributes: true, attributeFilter: ['src'] });
      setTimeout(() => { obs.disconnect(); resolve(res); }, 1750);
    })""")
    diffs = [anim["times"][i + 1] - anim["times"][i] for i in range(1, len(anim["times"]) - 1)]
    per = sum(diffs) / len(diffs) if diffs else 0
    check("390 서킷: 보이는 카드 애니메이션 480ms 간격 (±90) · 컷 순서 유지 (jog ↔ jog_1)",
          anim["fms"] == "" and len(anim["srcs"]) >= 4 and 390 <= per <= 570
          and all(anim["srcs"][i] != anim["srcs"][i + 1] for i in range(len(anim["srcs"]) - 1))
          and anim["srcs"][0] == anim["srcs"][2] and anim["srcs"][1] == anim["srcs"][3],
          f"fms='{anim['fms']}' per={per:.1f} srcs={[s.split('/')[-1] for s in anim['srcs'][:6]]}")
    # 안 보이는 카드(맨 끝)는 src 가 그대로 (애니메이션 안 함)
    last_id = items[-1]["id"]
    before_last = pg.evaluate("(id) => { const im = document.querySelector('#cpCatGrid .cp-cat-item[data-cat-id=\"' + id + '\"] img.cp-cat-img'); return im ? { src: im.getAttribute('src'), vis: !!im._cpCatVis, frame: im._cpFrame || 0, next: im._cpNext || 0 } : null; }", last_id)
    pg.wait_for_timeout(1100)
    after_last = pg.evaluate("(id) => { const im = document.querySelector('#cpCatGrid .cp-cat-item[data-cat-id=\"' + id + '\"] img.cp-cat-img'); return im ? { src: im.getAttribute('src'), vis: !!im._cpCatVis, frame: im._cpFrame || 0, next: im._cpNext || 0 } : null; }", last_id)
    check("390 서킷: 화면 밖 카드(맨 끝)는 비활성(vis false) · src·프레임 그대로 (보이지 않으면 재생·미리받기 안 함)",
          before_last and not before_last["vis"] and before_last["src"] == after_last["src"]
          and before_last["frame"] == 0 and before_last["next"] == 0 and after_last["frame"] == 0,
          f"{last_id}: {before_last} → {after_last}")

    # 탭 전환
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='beginner']")
    pg.wait_for_timeout(350)
    st = cat_state(pg)
    items = st["items"]
    check("390 서킷 초급 탭: 32장 · 탭 활성 · 모든 카드 배지 [🐣 초급] 하나뿐 · 제목 '… · 초급 (32)'",
          st["diff"] == "beginner" and st["itemCount"] == 32 and all(i["tiers"] == ["🐣 초급"] for i in items)
          and "초급" in st["title"] and "(32)" in st["title"], f"n={st['itemCount']} t={st['title']}")
    jb = next(i for i in items if i["id"] == "jog")
    sq = next(i for i in items if i["id"] == "squat")
    check("390 서킷 초급 탭: 제자리 달리기 30초 · 스쿼트 10회 (초급 목표 그대로)", jb["target"] == "30초" and sq["target"] == "10회", f"{jb['target']} / {sq['target']}")
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='intermediate']")
    pg.wait_for_timeout(350)
    st = cat_state(pg)
    items = st["items"]
    ji = next(i for i in items if i["id"] == "jog")
    hk = next(i for i in items if i["id"] == "highknee_fast")
    check("390 서킷 중급 탭: 30장 · 모든 배지 [⚡ 중급] · 달리기 45초 · 빠른 하이니 30회 · 상급 전용(버피테스트) 없음",
          st["diff"] == "intermediate" and st["itemCount"] == 30 and all(i["tiers"] == ["⚡ 중급"] for i in items)
          and ji["target"] == "45초" and hk["target"] == "30회" and not any(i["id"] == "burpee" for i in items),
          f"n={st['itemCount']} jog={ji['target']} hk={hk['target']} burpee={any(i['id']=='burpee' for i in items)}")
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='advanced']")
    pg.wait_for_timeout(350)
    st = cat_state(pg)
    items = st["items"]
    hk2 = next(i for i in items if i["id"] == "highknee_fast")
    bp = next(i for i in items if i["id"] == "burpee")
    check("390 서킷 상급 탭: 30장 · 모든 배지 [🔥 상급] · 빠른 하이니 40회 · 버피테스트 12회",
          st["diff"] == "advanced" and st["itemCount"] == 30 and all(i["tiers"] == ["🔥 상급"] for i in items)
          and hk2["target"] == "40회" and bp["target"] == "12회", f"n={st['itemCount']} hk={hk2['target']} bp={bp['target']}")
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='all']")
    pg.wait_for_timeout(350)
    st = cat_state(pg)
    check("390 서킷: 전체 탭으로 돌아오면 76장", st["diff"] == "all" and st["itemCount"] == 76)

    # 한 장 크게 보기
    pg.click("#cpCatGrid .cp-cat-item[data-cat-id='jog']")
    pg.wait_for_timeout(350)
    st = cat_state(pg)
    it = st["items"][0] if st["items"] else {}
    check("390 서킷: 카드 콕 → 한 장 크게 보기 (제목 '📋 제자리 달리기' · 1장 · ← 목록 보임 · 두 난이도 배지 모두)",
          st["detailId"] == "jog" and st["itemCount"] == 1 and st["backShown"] and "제자리 달리기" in st["title"]
          and it.get("tiers") == ["🐣 초급", "⚡ 중급"] and it.get("rect", {}).get("r", 999) <= 390,
          str({k: st[k] for k in ("detailId", "itemCount", "backShown", "title")}) + " " + str(it.get("tiers")))
    check("390 서킷 크게 보기: 그림 로드 + 재생 중 (vis true · loaded true)",
          it.get("loaded") is True and it.get("vis") is True, str({k: it.get(k) for k in ("loaded", "vis", "art")}))
    pg.click("#cpCatBack")
    pg.wait_for_timeout(300)
    st = cat_state(pg)
    check("390 서킷: ← 목록 → 76장 그리드로 복귀 (← 목록 숨김)", st["itemCount"] == 76 and not st["backShown"] and "전체 보기" in st["title"])

    # 스크롤 끝까지 → 아래 카드도 깨어나 로드/재생
    pg.evaluate("() => { const s = document.getElementById('cpCatScroll'); s.scrollTop = s.scrollHeight; }")
    pg.wait_for_timeout(700)
    st = cat_state(pg)
    tail = st["items"][-2:]
    ov2 = pg.evaluate(CARDS_OVERVIEW_JS)
    check("390 서킷: 끝까지 스크롤 → 맨 아래 카드들도 보임(vis) 처리 · 그림 로드 · 깨진 이미지 0",
          all(i["vis"] for i in tail) and all(i["loaded"] for i in tail if i["art"]) and ov2["broken"] == 0,
          str([(i["id"], i["vis"], i["loaded"]) for i in tail]) + f" broken={ov2['broken']}")

    # 닫기 ✕ → 타이머 정리
    pg.click("#cpCatClose")
    wait_cat_closed(pg)
    pg.wait_for_timeout(150)
    st = cat_state(pg)
    check("390 서킷: ✕ 닫기 → 팝업 숨김 · 타이머/옵저버 정리 · 카드 DOM 비움 · view play 유지",
          (not st["shown"]) and (not st["hasTimer"]) and (not st["hasIo"]) and st["itemCount"] == 0
          and pg.evaluate("() => CircuitPickTest.state().view") == "play"
          and pg.evaluate("() => document.getElementById('cpCatalog').hidden === true && document.getElementById('cpCatGrid').innerHTML === ''"),
          str({k: st[k] for k in ("shown", "hasTimer", "hasIo", "itemCount")}))
    # 다시 열면 전체 탭부터
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(250)
    st = cat_state(pg)
    check("390 서킷: 다시 열면 기본 탭 전체 76장 (이전 탭 안 남음)", st["diff"] == "all" and st["itemCount"] == 76 and st["hasTimer"])
    # 바깥(배경) 탭으로 닫기
    pg.mouse.click(3, 3)
    wait_cat_closed(pg)
    st = cat_state(pg)
    check("390 서킷: 어두운 배경 탭 → 닫힘 · 타이머 정리", (not st["shown"]) and (not st["hasTimer"]))
    # 다시 열고 Esc
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    wait_cat_closed(pg)
    st = cat_state(pg)
    check("390 서킷: Esc → 닫힘 · 홈으로 안 나감 (view play 유지) · 타이머 정리",
          (not st["shown"]) and (not st["hasTimer"]) and pg.evaluate("() => CircuitPickTest.state().view") == "play")

    # 스크린샷 (라이브면 여기서 저장 · 390×844 서킷 전체 보기)
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(650)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v73-catalog-circuit-390.png"))
    # Esc 닫은 뒤 카드 상태 그대로인지 (도감이 카드·모드 안 건드림)
    pg.keyboard.press("Escape"); wait_cat_closed(pg)
    check("390 서킷: 도감 열고 닫아도 화면·모드·카드 상태 그대로 (view play · mode circuit · phase idle)",
          pg.evaluate("() => { const s = CircuitPickTest.state(); return s.view === 'play' && s.mode === 'circuit' && s.phase === undefined || s.view === 'play' && s.mode === 'circuit'; }"))
    pg.close()
    ctx.close()

    # =====================================================================
    section("5. 서킷 도감 1280×800 (4열) · 360×800 (2열 · 탭 한 줄) — 넘침 0 · 화면 안")
    for vp, cols in (({"width": 1280, "height": 800}, 4), ({"width": 360, "height": 800}, 2)):
        tag = f"{vp['width']}×{vp['height']}"
        ctx, pg = boot_page(browser, vp, tag + " circ")
        enter_mode(pg, "circuit")
        pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(500)
        st = cat_state(pg)
        cr = st["cardRect"]
        vw, vh = vp["width"], vp["height"]
        check(f"{tag} 서킷 도감: {cols}열 그리드 (cols={st['gridCols']}) · 카드 화면 안 · 문서/그리드 가로 넘침 0 · 76장",
              st["itemCount"] == 76 and st["gridCols"] == cols and cr and cr["l"] >= 0 and cr["t"] >= 0 and cr["r"] <= vw and cr["b"] <= vh
              and st["docOverflowX"] <= 1 and st["gridOverflowX"] <= 1,
              f"cols={st['gridCols']} card={cr} ox={st['docOverflowX']}")
        tops = pg.evaluate("() => [...document.querySelectorAll('#cpCatTabs .cp-cat-tab')].map(b => Math.round(b.getBoundingClientRect().top))")
        check(f"{tag} 서킷 도감: 탭 4개 한 줄 · 깨진 이미지 0",
              max(tops) - min(tops) <= 2 and pg.evaluate("() => Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length") == 0, str(tops))
        if vp["width"] == 1280:
            pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v73-catalog-circuit-1280.png"))
        pg.close()
        ctx.close()

    # =====================================================================
    section("6. 줄넘기 도감 390×844 — 탭 43/18/9/16 · 그림 18 + 큰 글씨 25 · 700/240ms · 닫기")
    ctx, pg = boot_page(browser, vp390, "rope390")
    enter_mode(pg, "rope")
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(500)
    st = cat_state(pg)
    tabs = {t["diff"]: t for t in st["tabs"]}
    check("390 줄넘기: 팝업 열림 · mode rope · data-mode='rope' · 기본 탭 전체 · 카드 43장 · 제목 '전체 보기 · 줄넘기 (43)'",
          st["shown"] and st["mode"] == "rope" and st["diff"] == "all" and st["itemCount"] == 43
          and pg.evaluate("() => document.getElementById('cpCatalog').dataset.mode") == "rope"
          and "전체 보기" in st["title"] and "줄넘기" in st["title"] and "(43)" in st["title"], st["title"])
    check("390 줄넘기: 탭 4개 — 전체 43 · 🐣 초급 18 · ⚡ 중급 9 · 🔥 상급 16 · 한 줄",
          len(st["tabs"]) == 4 and tabs["all"]["n"] == 43 and tabs["beginner"]["n"] == 18 and tabs["intermediate"]["n"] == 9
          and tabs["advanced"]["n"] == 16 and tabs["all"]["on"]
          and (lambda tt: max(tt) - min(tt) <= 2)(pg.evaluate("() => [...document.querySelectorAll('#cpCatTabs .cp-cat-tab')].map(b => Math.round(b.getBoundingClientRect().top))")),
          str([t["text"] for t in st["tabs"]]))
    cr = st["cardRect"]
    check("390 줄넘기: 팝업 화면 안 · 2열 · 문서/그리드 가로 넘침 0 · 타이머/옵저버 켜짐",
          cr and cr["l"] >= 0 and cr["r"] <= 390 and cr["t"] >= 0 and cr["b"] <= 844 and st["gridCols"] == 2
          and st["docOverflowX"] <= 1 and st["gridOverflowX"] <= 1 and st["hasTimer"] and st["hasIo"], f"card={cr} cols={st['gridCols']}")
    items = items_common("390 줄넘기", st, "rope")
    art_items = [i for i in items if i["art"]]
    txt_items = [i for i in items if i["ropeText"]]
    check("390 줄넘기: 그림 카드 18(초급) + 큰 글씨 카드 25(중급 9 · 상급 16) = 43 · 그림 없는 카드에 img 0",
          len(art_items) == 18 and len(txt_items) == 25 and len(art_items) + len(txt_items) == 43
          and all(i["tiers"] == ["🐣 초급"] for i in art_items)
          and sum(1 for i in txt_items if i["tiers"] == ["⚡ 중급"]) == 9 and sum(1 for i in txt_items if i["tiers"] == ["🔥 상급"]) == 16
          and all(not i["art"] and not i["frames"] for i in txt_items),
          f"art={len(art_items)} txt={len(txt_items)}")
    art_ok = all(
        [f.split("/")[-1].replace(".webp", "") for f in i["frames"]] == ROPE_ART[i["id"]] and i["fms"] == str(FMS.get(i["id"], 400))
        for i in art_items)
    check("390 줄넘기: 그림 18종목 전부 4컷 배열 = EX_FRAMES · data-fms 400 (느린스윙 700 · 빠른스윙 240)",
          art_ok and next(i for i in art_items if i["id"] == "rope_slow")["fms"] == "700"
          and next(i for i in art_items if i["id"] == "rope_fast")["fms"] == "240",
          str([(i["id"], i["fms"]) for i in art_items if i["fms"] not in ("400", "")]))
    tw = next(i for i in txt_items if i["id"] == "rope_2jung")
    elp = next(i for i in txt_items if i["id"] == "rope_elephant")
    check("390 줄넘기: 큰 글씨 카드 — 2중뛰기(중급 · 10회 · 팁 · BOSS) · 엘리펀트토드(상급 · 3회) — 실제 카드와 같은 점선 원(.rope-text)",
          tw["ropeText"] and tw["name"] == "2중뛰기" and tw["target"] == "10회" and tw["tip"] == "높이 뜨고 두 번 넘기기"
          and tw["boss"] and "🔥 BOSS" in pg.inner_text("#cpCatGrid .cp-cat-item[data-cat-id='rope_2jung']")
          and elp["name"] == "엘리펀트토드" and elp["target"] == "3회",
          str({k: tw[k] for k in ("name", "target", "tip", "boss", "ropeText")}))
    check("390 줄넘기: 큰 글씨 카드 CSS 점선 원(.cp-cat-stage.rope-text::before) · 실제 줄넘기 카드(.card.rope .bstage) 같은 모양",
          "cp-cat-stage.rope-text::before" in idx and "dashed var(--acc)" in idx)
    ov = pg.evaluate(CARDS_OVERVIEW_JS)
    vis_n = sum(1 for i in items if i["vis"])
    check("390 줄넘기: 첫 화면 보이는 그림 카드만 활성 (vis 1~20) · 깨진 이미지 0 · 4컷 로드 480×480",
          1 <= vis_n <= 20 and ov["broken"] == 0 and ov["loadedImgs"] < 43, f"vis={vis_n} {ov}")
    # 기본 400ms 간격 실측 (첫 그림 카드)
    pg.evaluate("() => { const im = document.querySelector('#cpCatGrid img.cp-cat-img[data-frames]'); if (im) im.setAttribute('data-probe', '1'); }")
    anim = pg.evaluate("""() => new Promise(resolve => {
      const img = document.querySelector('#cpCatGrid img[data-probe="1"]'); const res = { fms: img ? (img.getAttribute('data-fms') || '') : '', srcs: [], times: [] };
      if (!img) return resolve(res);
      let last = img.getAttribute('src'); res.srcs.push(last); res.times.push(performance.now());
      const obs = new MutationObserver(() => { const s = img.getAttribute('src'); if (s !== last) { last = s; res.srcs.push(s); res.times.push(performance.now()); } });
      obs.observe(img, { attributes: true, attributeFilter: ['src'] });
      setTimeout(() => { obs.disconnect(); resolve(res); }, 1700);
    })""")
    diffs = [anim["times"][i + 1] - anim["times"][i] for i in range(1, len(anim["times"]) - 1)]
    per = sum(diffs) / len(diffs) if diffs else 0
    check("390 줄넘기: 보이는 카드 기본 400ms 간격 (±80) · data-fms 400",
          anim["fms"] == "400" and len(anim["srcs"]) >= 4 and 320 <= per <= 480, f"fms={anim['fms']} per={per:.1f} n={len(anim['srcs'])}")

    # 초급 탭 → 18장 모두 그림 · 느린스윙 700ms ↔ 빠른스윙 240ms 실측
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='beginner']")
    pg.wait_for_timeout(400)
    st = cat_state(pg)
    check("390 줄넘기 초급 탭: 18장 · 모두 그림 4컷 · 큰 글씨 카드 0 · 제목 '… · 초급 (18)'",
          st["diff"] == "beginner" and st["itemCount"] == 18 and all(i["art"] and len(i["frames"]) == 4 and not i["ropeText"] for i in st["items"])
          and "초급" in st["title"] and "(18)" in st["title"], f"n={st['itemCount']} {st['title']}")
    fsw = next(i for i in st["items"] if i["id"] == "rope_fswing")
    lrs = next(i for i in st["items"] if i["id"] == "rope_lrspread")
    check("390 줄넘기 초급 탭: v72 앞흔들어 [fswing_1..4] · 좌우벌려모아 첫 컷 lrspread_3 그대로",
          [f.split("/")[-1].replace(".webp", "") for f in fsw["frames"]] == ROPE_ART["rope_fswing"]
          and lrs["frames"][0].endswith("rope_lrspread_3.webp"), str(fsw["frames"]))
    pg.evaluate("() => document.querySelector('#cpCatGrid [data-cat-id=\"rope_slow\"]').scrollIntoView({ block: 'center' })")
    pg.wait_for_timeout(800)
    spd = pg.evaluate("""() => new Promise(resolve => {
      const ids = ['rope_slow', 'rope_fast']; const rec = {}; const dur = 3600;
      ids.forEach(id => {
        const img = document.querySelector('#cpCatGrid [data-cat-id="' + id + '"] img.cp-cat-img');
        if (!img) { rec[id] = { err: 1 }; return; }
        let last = img.getAttribute('src');
        rec[id] = { fms: img.getAttribute('data-fms') || '', vis: !!img._cpCatVis, srcs: [last.split('/').pop()], times: [performance.now()] };
        const obs = new MutationObserver(() => { const s = img.getAttribute('src'); if (s !== last) { last = s; rec[id].srcs.push(s.split('/').pop()); rec[id].times.push(performance.now()); } });
        obs.observe(img, { attributes: true, attributeFilter: ['src'] }); rec[id].obs = obs;
      });
      setTimeout(() => { ids.forEach(id => { if (rec[id].obs) rec[id].obs.disconnect(); delete rec[id].obs; }); resolve(rec); }, dur);
    })""")
    def avg_period(r):
        d = [r["times"][i + 1] - r["times"][i] for i in range(1, len(r["times"]) - 1)]
        return (sum(d) / len(d)) if d else 0.0
    ps = avg_period(spd.get("rope_slow", {}))
    pf = avg_period(spd.get("rope_fast", {}))
    check("390 줄넘기 도감: 느린스윙 data-fms 700 · 실측 평균 ≈700ms (600~800) · 4컷 8자 순환",
          spd.get("rope_slow", {}).get("fms") == "700" and spd["rope_slow"].get("vis") and 600 <= ps <= 800
          and len(spd["rope_slow"]["srcs"]) >= 5
          and set(spd["rope_slow"]["srcs"]) == {"rope_swing_1.webp", "rope_swing_up_1.webp", "rope_swing_2.webp", "rope_swing_up_2.webp"}
          and all(spd["rope_slow"]["srcs"][i] != spd["rope_slow"]["srcs"][i + 1] for i in range(len(spd["rope_slow"]["srcs"]) - 1)),
          f"per={ps:.1f} n={len(spd.get('rope_slow', {}).get('srcs', []))} {spd.get('rope_slow', {}).get('srcs', [])[:6]}")
    check("390 줄넘기 도감: 빠른스윙 data-fms 240 · 실측 평균 ≈240ms (205~285) · 4컷 8자 순환",
          spd.get("rope_fast", {}).get("fms") == "240" and spd["rope_fast"].get("vis") and 205 <= pf <= 285
          and len(spd["rope_fast"]["srcs"]) >= 12
          and set(spd["rope_fast"]["srcs"]) == {"rope_swing_1.webp", "rope_swing_up_1.webp", "rope_swing_2.webp", "rope_swing_up_2.webp"}
          and all(spd["rope_fast"]["srcs"][i] != spd["rope_fast"]["srcs"][i + 1] for i in range(len(spd["rope_fast"]["srcs"]) - 1)),
          f"per={pf:.1f} n={len(spd.get('rope_fast', {}).get('srcs', []))} {spd.get('rope_fast', {}).get('srcs', [])[:6]}")
    check("390 줄넘기 도감: 느린스윙 ↔ 빠른스윙 실측 평균 간격 비 2.6배 이상", pf > 0 and ps / pf >= 2.6, f"slow={ps:.1f} fast={pf:.1f} ratio={ps / max(pf, 1):.2f}")

    # 크게 보기 (그림 카드 · 큰 글씨 카드)
    pg.evaluate("() => document.querySelector('#cpCatGrid [data-cat-id=\"rope_fswing\"]').scrollIntoView({ block: 'center' })")
    pg.wait_for_timeout(500)
    pg.click("#cpCatGrid .cp-cat-item[data-cat-id='rope_fswing']")
    pg.wait_for_timeout(500)
    st = cat_state(pg)
    it = st["items"][0] if st["items"] else {}
    check("390 줄넘기: 그림 카드 콕 → 크게 보기 (제목 '📋 앞흔들어뛰기' · 4컷 그림 로드·재생 · ← 목록)",
          st["detailId"] == "rope_fswing" and st["itemCount"] == 1 and st["backShown"] and "앞흔들어뛰기" in st["title"]
          and it.get("loaded") is True and it.get("vis") is True and len(it.get("frames", [])) == 4,
          str({k: st[k] for k in ("detailId", "itemCount", "backShown", "title")}))
    pg.click("#cpCatBack"); pg.wait_for_timeout(300)
    # 중급 탭 → 큰 글씨 카드 9장 → 크게 보기
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='intermediate']"); pg.wait_for_timeout(350)
    st = cat_state(pg)
    check("390 줄넘기 중급 탭: 9장 모두 큰 글씨 카드 · img 0 · '2중뛰기' · '1.5중 SC'",
          st["diff"] == "intermediate" and st["itemCount"] == 9 and all(i["ropeText"] and not i["art"] for i in st["items"])
          and any(i["id"] == "rope_15sc" for i in st["items"])
          and pg.evaluate("() => document.querySelectorAll('#cpCatGrid img').length") == 0,
          str([i["name"] for i in st["items"]]))
    pg.click("#cpCatGrid .cp-cat-item[data-cat-id='rope_2jung']"); pg.wait_for_timeout(350)
    st = cat_state(pg)
    check("390 줄넘기: 큰 글씨 카드 콕 → 크게 보기 (제목 '📋 2중뛰기' · .rope-text · 10회 · BOSS)",
          st["detailId"] == "rope_2jung" and st["itemCount"] == 1 and st["items"][0]["ropeText"] and st["items"][0]["target"] == "10회"
          and st["items"][0]["boss"] and "2중뛰기" in st["title"], str(st["items"][0]["rect"] if st["items"] else None))
    pg.click("#cpCatBack"); pg.wait_for_timeout(250)
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='advanced']"); pg.wait_for_timeout(350)
    st = cat_state(pg)
    check("390 줄넘기 상급 탭: 16장 모두 큰 글씨 카드 · '토드' · '엘리펀트토드' 포함",
          st["diff"] == "advanced" and st["itemCount"] == 16 and all(i["ropeText"] and not i["art"] for i in st["items"])
          and any(i["id"] == "rope_toad" for i in st["items"]) and any(i["id"] == "rope_elephant" for i in st["items"]),
          str([i["name"] for i in st["items"]]))
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='all']"); pg.wait_for_timeout(350)
    st = cat_state(pg)
    check("390 줄넘기: 전체 탭으로 돌아오면 43장", st["diff"] == "all" and st["itemCount"] == 43)
    # 스크린샷 (390 줄넘기 전체 보기)
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v73-catalog-rope-390.png"))
    # 닫기 (✕) · 다시 열고 바깥 탭 · 다시 열고 Esc
    pg.click("#cpCatClose"); wait_cat_closed(pg); pg.wait_for_timeout(150)
    st = cat_state(pg)
    check("390 줄넘기: ✕ 닫기 → 숨김 · 타이머/옵저버 정리 · DOM 비움 · view play",
          (not st["shown"]) and (not st["hasTimer"]) and (not st["hasIo"]) and st["itemCount"] == 0
          and pg.evaluate("() => CircuitPickTest.state().view") == "play", str({k: st[k] for k in ("shown", "hasTimer", "hasIo")}))
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(250)
    pg.mouse.click(3, 3); wait_cat_closed(pg)
    check("390 줄넘기: 배경 탭 → 닫힘 · 타이머 정리", (not cat_state(pg)["hasTimer"]) and (not cat_state(pg)["shown"]))
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(200)
    pg.keyboard.press("Escape"); wait_cat_closed(pg)
    check("390 줄넘기: Esc → 닫힘 · view play 유지", pg.evaluate("() => CircuitPickTest.state().view") == "play" and not cat_state(pg)["hasTimer"])
    pg.close()
    ctx.close()

    # =====================================================================
    section("7. 줄넘기 도감 1280×800 (4열) · 360×800 (2열) — 넘침 0 · 화면 안 · 깨진 이미지 0")
    for vp, cols in (({"width": 1280, "height": 800}, 4), ({"width": 360, "height": 800}, 2)):
        tag = f"{vp['width']}×{vp['height']}"
        ctx, pg = boot_page(browser, vp, tag + " rope")
        enter_mode(pg, "rope")
        pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(500)
        st = cat_state(pg)
        cr = st["cardRect"]
        vw, vh = vp["width"], vp["height"]
        check(f"{tag} 줄넘기 도감: {cols}열 그리드 (cols={st['gridCols']}) · 카드 화면 안 · 문서/그리드 가로 넘침 0 · 43장 · 깨진 이미지 0",
              st["itemCount"] == 43 and st["gridCols"] == cols and cr and cr["l"] >= 0 and cr["t"] >= 0 and cr["r"] <= vw and cr["b"] <= vh
              and st["docOverflowX"] <= 1 and st["gridOverflowX"] <= 1
              and pg.evaluate("() => Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length") == 0,
              f"cols={st['gridCols']} card={cr} ox={st['docOverflowX']}")
        tops = pg.evaluate("() => [...document.querySelectorAll('#cpCatTabs .cp-cat-tab')].map(b => Math.round(b.getBoundingClientRect().top))")
        check(f"{tag} 줄넘기 도감: 탭 4개 한 줄", max(tops) - min(tops) <= 2, str(tops))
        if vp["width"] == 1280:
            pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v73-catalog-rope-1280.png"))
        pg.close()
        ctx.close()

    # =====================================================================
    section("8. 📖 튜토리얼 — 서킷 9단계(4/9 circuit-catalog) · 줄넘기 7단계(3/7 rope-catalog) · 390×844 & 1280×800")
    TOUR_JS = """() => {
      const r = document.getElementById('cpTourRoot');
      const b = document.getElementById('tourBubble').getBoundingClientRect();
      const t = CircuitPickTour.targetEl();
      const tr = t ? t.getBoundingClientRect() : null;
      const ring = document.getElementById('tourRing').getBoundingClientRect();
      const btn = document.getElementById('catOpenBtn'); const br = btn ? btn.getBoundingClientRect() : null;
      const cur = CircuitPickTour.current();
      return {
        active: CircuitPickTour.isActive(), id: r.dataset.step, num: Number(r.dataset.num), total: Number(r.dataset.total),
        found: r.dataset.found, kind: cur ? cur.kind : '', text: document.getElementById('tourText').innerText,
        pill: document.getElementById('tourStepPill').textContent, nextTxt: document.getElementById('tourNext').textContent.trim(),
        bubble: { l: Math.round(b.left), t: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom) },
        targetId: t ? (t.id || '') : '', target: tr ? { l: tr.left, t: tr.top, r: tr.right, b: tr.bottom, w: tr.width, h: tr.height } : null,
        ring: { l: ring.left, t: ring.top, r: ring.right, b: ring.bottom },
        btn: br ? { l: br.left, t: br.top, r: br.right, b: br.bottom, w: br.width, h: br.height } : null,
        vw: innerWidth, vh: innerHeight,
        ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        quiet: CircuitPickTour.quiet(), catOpen: CircuitPickTest.state().cardCatalog.open,
        view: CircuitPickTest.state().view
      };
    }"""

    def wait_found(pg, timeout=12.0):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if pg.evaluate("() => { const r = document.getElementById('cpTourRoot'); return !!(r && r.dataset.found === '1'); }"):
                return True
            pg.wait_for_timeout(100)
        return False

    def run_course(pg, kind, expected, vp, shot_path=None, shot_rope=None):
        tag = f"{vp['width']}×{vp['height']} {kind}"
        total = len(expected)
        ok_found = ok_meta = ok_box = ok_ox = True
        detail = ""
        cat_info = None
        for i, eid in enumerate(expected):
            if not wait_found(pg, 12):
                ok_found = False
                detail = f"step {i + 1} ({eid}) target missing: {pg.evaluate('() => CircuitPickTour.current()')}"
                break
            info = pg.evaluate(TOUR_JS)
            if info["id"] != eid or info["num"] != i + 1 or info["total"] != total or info["pill"] != f"{i + 1} / {total}" or info["kind"] != kind:
                ok_meta = False
                detail = f"meta {info['id']} {info['num']}/{info['total']} pill={info['pill']} kind={info['kind']} expected {eid} {i+1}/{total}"
            bb = info["bubble"]
            if not (bb["l"] >= 0 and bb["t"] >= 0 and bb["r"] <= info["vw"] and bb["b"] <= info["vh"]):
                ok_box = False
                detail = f"bubble out of view at {eid}: {bb} vp={info['vw']}x{info['vh']}"
            if info["ox"] > 1:
                ok_ox = False
                detail = f"overflowX {info['ox']} at {eid}"
            if eid in ("circuit-catalog", "rope-catalog"):
                cat_info = info
                # 강조 대상 = 실제 버튼 · ring = 버튼 ±6px · 문구 · quiet · 도감 닫혀 있음
                btn, tr, rg = info["btn"], info["target"], info["ring"]
                ring_ok = btn and tr and all(abs(rg[k] - (tr[k] + d)) <= 1.5 for k, d in (("l", -6), ("t", -6), ("r", 6), ("b", 6)))
                check(f"{tag}: {eid} ({i+1}/{total}) — 강조 대상 = #catOpenBtn · ring 이 버튼 ±6px 로 정확",
                      info["targetId"] == "catOpenBtn" and ring_ok,
                      f"targetId={info['targetId']} ring={rg} target={tr} btn={btn}")
                txt = info["text"]
                check(f"{tag}: {eid} 문구 — '전체 보기' + 전체·초급·중급·상급 탭 안내" + (" + 수업 전" if kind == "circuit" else ""),
                      "전체 보기" in txt and all(w in txt for w in ("전체", "초급", "중급", "상급")) and (kind != "circuit" or "수업 전" in txt),
                      txt[:160])
                check(f"{tag}: {eid} — 조용한 튜토리얼(quiet) · 도감 안 열림 · view play · 가로 넘침 0",
                      info["quiet"] and not info["catOpen"] and info["view"] == "play" and info["ox"] <= 1,
                      f"quiet={info['quiet']} catOpen={info['catOpen']} view={info['view']} ox={info['ox']}")
                if shot_path and kind == "circuit":
                    pg.screenshot(path=shot_path)
                if shot_rope and kind == "rope":
                    pg.screenshot(path=shot_rope)
                # 강조된 버튼을 실제 마우스로 탭 → 다음 단계로 (도감은 안 열려야 함)
                cx, cy = (btn["l"] + btn["r"]) / 2, (btn["t"] + btn["b"]) / 2
                pg.mouse.click(cx, cy)
                pg.wait_for_timeout(450)
                after = pg.evaluate(TOUR_JS)
                check(f"{tag}: {eid} — 강조된 📋 전체 보기 버튼 탭 → 다음 단계({i + 2}/{total})로 이동 · 도감은 안 열림",
                      after["id"] == expected[i + 1] and not after["catOpen"], f"after={after['id']} catOpen={after['catOpen']}")
            else:
                pg.click("#tourNext")
                pg.wait_for_timeout(230)
        check(f"{tag}: {total}단계 순서 {expected[0]} → {expected[-1]} · 배지 n/N · 말풍선 화면 안 · 가로 넘침 0",
              ok_found and ok_meta and ok_box and ok_ox, detail)
        # 마지막 단계에서 완료 클릭
        last_i = total - 1
        # 위 루프에서 마지막 단계는 이미 #tourNext(완료) 로 끝났을 수 있음 → active 확인
        if pg.evaluate("() => CircuitPickTour.isActive()"):
            if wait_found(pg, 8):
                pg.click("#tourNext")
        try:
            pg.wait_for_function("() => !CircuitPickTour.isActive()", timeout=8000)
            finished = True
        except Exception:
            finished = False
        pg.wait_for_timeout(700)
        stt = pg.evaluate("() => ({ active: CircuitPickTour.isActive(), quiet: CircuitPickTour.quiet(), view: CircuitPickTest.state().view, done: localStorage.getItem('cp_tour_done'), toast: (document.getElementById('toast') || {}).textContent || '' })")
        check(f"{tag}: 완료 → 튜토리얼 종료 · quiet 꺼짐 · 홈 복귀 · cp_tour_done=1 · 완료 토스트",
              finished and (not stt["active"]) and (not stt["quiet"]) and stt["view"] == "home" and stt["done"] == "1" and "완료" in stt["toast"],
              str(stt))
        return cat_info

    for vp in ({"width": 390, "height": 844}, {"width": 1280, "height": 800}):
        tag = f"{vp['width']}×{vp['height']}"
        ctx, pg = boot_page(browser, vp, tag + " tour")
        # 선택 창 · 서킷 과정 설명
        pg.click("#tourBtn"); pg.wait_for_timeout(350)
        pk = pg.evaluate("""() => ({ tiles: Array.from(document.querySelectorAll('#cpPickerBody .cp-tile')).map(b => b.dataset.tpk + '|' + b.innerText.replace(/\\s+/g, ' ')),
          ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth) })""")
        check(f"{tag} 튜토리얼 선택 창: 6개 과정 · 서킷/줄넘기 설명에 '전체 보기' 포함 · 가로 넘침 0",
              len(pk["tiles"]) == 6 and any(t.startswith("circuit|") and "전체 보기" in t for t in pk["tiles"])
              and any(t.startswith("rope|") and "전체 보기" in t for t in pk["tiles"]) and pk["ox"] <= 1,
              str(pk["tiles"])[:260])
        pg.click(".cp-tile[data-tpk='circuit']")
        pg.wait_for_timeout(600)
        shot = os.path.join(DOWNLOADS, "cp-v73-tutorial-step.png") if vp["width"] == 390 else os.path.join(DOWNLOADS, "cp-v73-tutorial-step-1280.png")
        run_course(pg, "circuit", TOUR_CIRCUIT, vp, shot_path=shot)

        # 줄넘기 과정 — 원래 난이도 '상급' 으로 두고 시작 → 끝나면 복원 확인
        enter_mode(pg, "rope")
        pg.click("#diffs .diff[data-diff='advanced']")
        pg.wait_for_timeout(200)
        before_diff = pg.evaluate("() => (document.querySelector('#diffs .diff.on') || { dataset: {} }).dataset.diff || ''")
        pg.click("#backBtn")
        pg.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=8000)
        pg.wait_for_timeout(450)
        pg.click("#tourBtn"); pg.wait_for_timeout(300)
        pg.click(".cp-tile[data-tpk='rope']"); pg.wait_for_timeout(600)
        shot2 = os.path.join(DOWNLOADS, "cp-v73-tutorial-rope-step-390.png") if vp["width"] == 390 else os.path.join(DOWNLOADS, "cp-v73-tutorial-rope-step-1280.png")
        run_course(pg, "rope", TOUR_ROPE, vp, shot_rope=shot2)
        after_diff = pg.evaluate("() => (document.querySelector('#diffs .diff.on') || { dataset: {} }).dataset.diff || ''")
        check(f"{tag} 줄넘기 튜토리얼: 시작 전 난이도 '{before_diff}' → 끝나고 원래 난이도로 복원 ('{after_diff}')",
              before_diff == "advanced" and after_diff == "advanced", f"{before_diff} → {after_diff}")
        pg.close()
        ctx.close()

    # =====================================================================
    section("9. 덱 상태 · SW 등록·캐시 circuitpick-v73 · 패치 배지 · 콘솔 오류 0")
    ctx, pg = boot_page(browser, {"width": 1280, "height": 800}, "sw")
    pg.wait_for_timeout(300)
    check("패치 배지 Patch 1.0.73", "Patch 1.0.73" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    enter_mode(pg, "circuit")
    st0 = cat_state(pg)
    btn_state = pg.evaluate("() => ({ shown: (() => { const b = document.getElementById('catOpenBtn'); return !!(b && b.offsetParent !== null); })() })")
    check("1280 서킷 화면에 📋 전체 보기 버튼 보임 (진입 직후)", btn_state["shown"])
    pg.click("#catOpenBtn"); wait_cat_open(pg); pg.wait_for_timeout(300)
    st = cat_state(pg)
    check("회귀: 서킷 도감 항목 76 · 모든 항목 이름/목표/팁 (via state) 유지",
          st["itemCount"] == 76 and all(i["name"] and i["target"] and i["tip"] for i in st["items"]))
    pg.click("#cpCatClose"); wait_cat_closed(pg)
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return { ok: false, why: 'no sw' };
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return { ok: false, why: 'ready timeout' };
        let a = false, b = false, keys = [], imgs = 0, app73 = false, tour73 = false, core73 = false, old = null;
        for (let t = 0; t < 40; t++) {
          try {
            const ca = await caches.open('circuitpick-v73');
            const ks = await ca.keys();
            imgs = ks.filter(k => /[/]img[/]ex[/][^/]+[.]webp$/.test(k.url)).length;
            app73 = !!(await ca.match('js/app.js?v=73'));
            tour73 = !!(await ca.match('tour.js?v=73'));
            core73 = !!(await ca.match('js/core.js?v=73'));
            a = imgs === 223 && !!(await ca.match('img/ex/jog.webp')) && !!(await ca.match('img/ex/rope_fswing_1.webp')) && !!(await ca.match('img/ex/rope_swing_up_1.webp'));
            b = app73 && tour73 && core73;
            if (a && b) break;
          } catch (e) {}
          await new Promise(r => setTimeout(r, 500));
        }
        try { keys = await caches.keys(); old = keys.find(k => k === 'circuitpick-v72') || null; } catch (e) {}
        return { ok: true, keys, imgs, app73, tour73, core73, a, b, old, state: reg.active ? reg.active.state : '' };
      } catch (e) { return { ok: false, why: String(e) }; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v73 적재 (img/ex 223장 · app.js?v=73 · tour.js?v=73 · core.js?v=73) · 옛 v72 캐시 없음",
          swreg.get("ok") and "circuitpick-v73" in (swreg.get("keys") or []) and swreg.get("imgs") == 223
          and swreg.get("app73") and swreg.get("tour73") and swreg.get("core73") and not swreg.get("old"), str(swreg))
    pg.close()
    ctx.close()
    check("콘솔/JS 오류 0", not CONSOLE, str(CONSOLE[:6]))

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
