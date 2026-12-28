#!/usr/bin/env python3
"""
CIRCUIT PICK v76 (Patch 1.0.76) — 줄넘기 58종목 대개편
=====================================================================================
  초급 23 + 중급 17 = 40종목 4컷 움직이는 그림 · 상급 18종목 큰 글씨 카드 · 총 58종목
  · 되돌리기·되돌려뛰기: 초급 → 중급 이동 (승인 v69 그림·EX_FRAMES 그대로 · 파일 해시 불변)
  · 초급 신규 '뒤로' 7 + 중급 신규 6(OC · 뒤로 5) = 13종목 52장 (새 AI 그림 0장)
  · '뒤로' 12종목(초급 7 + 중급 5) 48컷 전부 같은 자리 오른쪽 위 코랄 ↺ 배지
  · OC = CO 의 정확한 반대 순서 (rope_oc_1..4 == rope_co_4..1 바이트 동일) · 배지 없음
  · 상급 신규 SSO · SSC — 큰 글씨 카드(EX_FRAMES 없음) · 3회
  · 머리 X=240.00 · √면적 80 ±0.6 · 발바닥 높이 앞 동작과 동일 (metrics_v76.json)
  · sw circuitpick-v76 · ?v=76 ×6 · index Patch 1.0.76 🔄 · tour.js 1.0.76 문구
  · 카드 390/1280 · 도감 390/1280/360 (58/23/17/18 = 그림 40 + 큰 글씨 18) · 튜토리얼 7단계
  · 로컬=라이브 · 콘솔 오류 0 · 깨진 이미지 0 · 가로 넘침 0
실행:
  python3 tests/verify-v76-rope.py                              # 로컬 (127.0.0.1:8880)
  python3 tests/verify-v76-rope.py https://.../circuit-pick/    # 라이브
"""
import functools, hashlib, http.server, io, json, os, re, socketserver, sys, threading, time, urllib.request
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ.get("LD_LIBRARY_PATH")) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

PORT = 8880
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

CACHE_NAME = "circuitpick-v76"
OLD_CACHE = "circuitpick-v75"
Q = "?v=76"
SCRIPTS = ["word-art", "core", "sfx", "bgm", "app", "tour"]
UA_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Cache-Control": "no-cache"}

TOTAL_UNIQUE_FRAMES = 277      # v75 225 + v76 신규 52
SW_IMG_COUNT = 311             # v75 259 + 52
ROPE_COUNTS = {"all": 58, "beginner": 23, "intermediate": 17, "advanced": 18}

# 40종목 4컷 그림 (초급 23 + 중급 17) — app.js EX_FRAMES 와 정확히 같아야 함
ROPE_ART = {
    # 초급 16 (기존)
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
    # 초급 신규 '뒤로' 7 (v76)
    "rope_back_moa":      ["rope_back_moa_1", "rope_back_moa_2", "rope_back_moa_3", "rope_back_moa_4"],
    "rope_back_alt":      ["rope_back_alt_1", "rope_back_alt_2", "rope_back_alt_3", "rope_back_alt_4"],
    "rope_back_fbspread": ["rope_back_fbspread_1", "rope_back_fbspread_2", "rope_back_fbspread_3", "rope_back_fbspread_4"],
    "rope_back_lrspread": ["rope_back_lrspread_1", "rope_back_lrspread_2", "rope_back_lrspread_3", "rope_back_lrspread_4"],
    "rope_back_rps":      ["rope_back_rps_1", "rope_back_rps_2", "rope_back_rps_3", "rope_back_rps_4"],
    "rope_back_alttwo":   ["rope_back_alttwo_1", "rope_back_alttwo_2", "rope_back_alttwo_3", "rope_back_alttwo_4"],
    "rope_back_sswing":   ["rope_back_sswing_1", "rope_back_sswing_2", "rope_back_sswing_3", "rope_back_sswing_4"],
    # 중급 9 (기존) + 이동 2 (되돌리기·되돌려뛰기 · v69 그림 그대로) + 신규 6 (v76)
    "rope_2jung":        ["rope_2jung_1", "rope_2jung_2", "rope_2jung_3", "rope_2jung_4"],
    "rope_dswing":       ["rope_dswing_1", "rope_dswing_2", "rope_dswing_1", "rope_dswing_2",
                          "rope_dswing_3", "rope_dswing_4", "rope_dswing_3", "rope_dswing_4"],
    "rope_co":           ["rope_co_1", "rope_co_2", "rope_co_3", "rope_co_4"],
    "rope_cc":           ["rope_cc_1", "rope_cc_2", "rope_cc_3", "rope_cc_4"],
    "rope_so":           ["rope_so_1", "rope_so_2", "rope_so_3", "rope_so_4"],
    "rope_sc":           ["rope_sc_1", "rope_sc_2", "rope_sc_3", "rope_sc_4"],
    "rope_dc":           ["rope_dc_1", "rope_dc_2", "rope_dc_3", "rope_dc_4"],
    "rope_15so":         ["rope_15so_1", "rope_15so_2", "rope_15so_3", "rope_15so_4"],
    "rope_15sc":         ["rope_15sc_1", "rope_15sc_2", "rope_15sc_3", "rope_15sc_4"],
    "rope_reverse":      ["rope_reverse_1", "rope_reverse_2", "rope_reverse_3", "rope_reverse_4"],
    "rope_reversejump":  ["rope_reversejump_1", "rope_reversejump_2", "rope_reversejump_3", "rope_reversejump_4"],
    "rope_oc":           ["rope_oc_1", "rope_oc_2", "rope_oc_3", "rope_oc_4"],
    "rope_back_untie":   ["rope_back_untie_1", "rope_back_untie_2", "rope_back_untie_3", "rope_back_untie_4"],
    "rope_back_reverse": ["rope_back_reverse_1", "rope_back_reverse_2", "rope_back_reverse_3", "rope_back_reverse_4"],
    "rope_back_cc":      ["rope_back_cc_1", "rope_back_cc_2", "rope_back_cc_3", "rope_back_cc_4"],
    "rope_back_2jung":   ["rope_back_2jung_1", "rope_back_2jung_2", "rope_back_2jung_3", "rope_back_2jung_4"],
    "rope_back_dc":      ["rope_back_dc_1", "rope_back_dc_2", "rope_back_dc_3", "rope_back_dc_4"],
}

BEGINNER_IDS = ["rope_moa", "rope_fbmove", "rope_lrmove", "rope_twist", "rope_fbspread", "rope_lrspread",
                "rope_lrcross", "rope_alt", "rope_untie", "rope_alttwo", "rope_fswing", "rope_backmoa",
                "rope_sswing", "rope_rps", "rope_slow", "rope_fast",
                "rope_back_moa", "rope_back_alt", "rope_back_fbspread", "rope_back_lrspread",
                "rope_back_rps", "rope_back_alttwo", "rope_back_sswing"]
MID_IDS = ["rope_2jung", "rope_dswing", "rope_co", "rope_cc", "rope_so", "rope_sc", "rope_dc",
           "rope_15so", "rope_15sc", "rope_reverse", "rope_reversejump",
           "rope_oc", "rope_back_untie", "rope_back_reverse", "rope_back_cc", "rope_back_2jung", "rope_back_dc"]
ADV_IDS = ["rope_toad", "rope_3jung", "rope_toadswing", "rope_eb", "rope_as", "rope_cl", "rope_toaddouble",
           "rope_megan", "rope_ooc", "rope_oco", "rope_cco", "rope_coc", "rope_scc", "rope_sco",
           "rope_inverse", "rope_elephant", "rope_sso", "rope_ssc"]
assert len(ROPE_ART) == 40 and len(BEGINNER_IDS) == 23 and len(MID_IDS) == 17 and len(ADV_IDS) == 18
assert set(ROPE_ART) == set(BEGINNER_IDS) | set(MID_IDS)
ROPE_UNIQUE = sorted(set(n for f in ROPE_ART.values() for n in f))
assert len(ROPE_UNIQUE) == 130, len(ROPE_UNIQUE)

NEW_BEGINNER_BACK = ["rope_back_moa", "rope_back_alt", "rope_back_fbspread", "rope_back_lrspread",
                     "rope_back_rps", "rope_back_alttwo", "rope_back_sswing"]
NEW_MID = ["rope_oc", "rope_back_untie", "rope_back_reverse", "rope_back_cc", "rope_back_2jung", "rope_back_dc"]
BACK_IDS = NEW_BEGINNER_BACK + ["rope_back_untie", "rope_back_reverse", "rope_back_cc", "rope_back_2jung", "rope_back_dc"]
NEW_IDS = NEW_BEGINNER_BACK + NEW_MID
assert len(BACK_IDS) == 12 and len(NEW_IDS) == 13
NEW_FILES = [f"{sid}_{i}" for sid in NEW_IDS for i in (1, 2, 3, 4)]
assert len(NEW_FILES) == 52

REFFED_OUT = ("rope_fast_1", "rope_fast_2", "rope_slow_2")

FMS = {"rope_slow": 700, "rope_fast": 240, "rope_2jung": 300, "rope_dswing": 280, "rope_dc": 300,
       "rope_15so": 320, "rope_15sc": 320, "rope_oc": 400, "rope_back_cc": 400,
       "rope_back_2jung": 300, "rope_back_dc": 300}
TIPS_NEW = {
    "rope_back_moa": "뒤로 돌리며 가볍게 발 모아 뛰기",
    "rope_back_alt": "뒤로 돌리며 발을 번갈아 뛰기",
    "rope_back_fbspread": "뒤로 돌리며 앞뒤 벌렸다 모으기",
    "rope_back_lrspread": "뒤로 돌리며 좌우 벌렸다 모으기",
    "rope_back_rps": "뒤로 돌리며 가위·바위·보를 크게",
    "rope_back_alttwo": "뒤로 돌리며 번갈아 두 박자 리듬",
    "rope_back_sswing": "뒤로 돌리며 한 발씩 옆으로 뻗기",
    "rope_oc": "한 번 뛰어 풀어 → 엇걸어 두 바퀴",
    "rope_back_untie": "뒤로 돌리며 엇걸어 → 풀어 뛰기",
    "rope_back_reverse": "뒤로 돌린 방향을 앞으로 되돌리기",
    "rope_back_cc": "뒤로 돌리며 엇걸은 채 두 바퀴",
    "rope_back_2jung": "뒤로 높이 뛰어 한 번에 두 바퀴",
    "rope_back_dc": "뒤로 손 바꿔 가며 엇걸어 두 바퀴",
    "rope_sso": "두 번 스윙 후 앞으로 넘기 (3중)",
    "rope_ssc": "두 번 스윙 후 엇걸어 넘기 (3중)",
}
# '뒤로' 12종목 각 컷이 배지 제외하고 일치해야 하는 앞 동작 프레임 파일
BACK_FORWARD_FILES = {
    "rope_back_moa":      ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    "rope_back_alt":      ["rope_alt_1", "rope_alt_2", "rope_alt_3", "rope_alt_4"],
    "rope_back_fbspread": ["rope_fbspread_1", "rope_fbmove_2", "rope_fbspread_3", "rope_fbmove_2"],
    "rope_back_lrspread": ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"],
    "rope_back_rps":      ["rope_rps_1", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"],
    "rope_back_alttwo":   ["rope_alt_1", "rope_alt_4", "rope_alt_3", "rope_alt_2"],
    "rope_back_sswing":   ["rope_sswing_1", "rope_lrspread_2", "rope_sswing_3", "rope_lrspread_2"],
    "rope_back_untie":    ["rope_untie_1", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    "rope_back_reverse":  ["rope_reverse_3", "rope_reverse_2", "rope_reverse_1", "rope_reverse_4"],
    "rope_back_cc":       ["rope_cc_1", "rope_cc_2", "rope_cc_1", "rope_cc_2"],
    "rope_back_2jung":    ["rope_2jung_1", "rope_2jung_2", "rope_2jung_1", "rope_2jung_2"],
    "rope_back_dc":       ["rope_dc_1", "rope_dc_2", "rope_dc_3", "rope_dc_4"],
}
OC_EQUIV = ["rope_co_4", "rope_co_3", "rope_co_2", "rope_co_1"]   # OC = CO 반대 순서

# 초급→중급 이동한 승인 v69 스프라이트 — 파일 내용 불변 (v75 배포본 md5)
REVERSE_MD5 = {
    "rope_reverse_1": "7949499795399ceaed9f45cc4ff44e54",
    "rope_reverse_2": "eb13684e130cc8b39dc952255c8b93ef",
    "rope_reverse_3": "3a4952b496c5f664b467645504e261b9",
    "rope_reverse_4": "e73fa2e7e881be526874c6a49e221c52",
    "rope_reversejump_1": "73ba905d2a62c0b7300479e4098cbc37",
    "rope_reversejump_2": "106ceed6f9bd03388c7a0956fd483d1c",
    "rope_reversejump_3": "5ee0f13a68747b39b9a4126b5e7c9639",
    "rope_reversejump_4": "f9ecc6825a85e255cfdf9c0c1789089d",
}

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


def fetch_bytes(path):
    try:
        req = urllib.request.Request(BASE + path, headers=UA_HEAD)
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read(), r.headers.get("Content-Type", "")
    except Exception as e:
        print("   (fetch 실패:", path, e, ")")
        return b"", ""


def load_img_bytes(nm):
    """새 프레임(파일 이름)을 로컬 파일 또는 라이브에서 읽어 bytes 반환."""
    if LIVE:
        d, ct = fetch_bytes(f"img/ex/{nm}.webp")
        return d, ct
    fp = os.path.join(ROOT, "img", "ex", nm + ".webp")
    return (open(fp, "rb").read() if os.path.isfile(fp) else b""), ("image/webp" if os.path.isfile(fp) else "")


def load_arr(nm):
    d, _ = load_img_bytes(nm)
    return np.array(Image.open(io.BytesIO(d)).convert("RGBA"))


def hook(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text and "Failed to fetch" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def boot_page(browser, vp, label):
    ctx = browser.new_context(viewport=vp)
    pg = ctx.new_page()
    hook(pg, label)
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest && window.CircuitCore", timeout=30000)
    pg.evaluate("() => localStorage.setItem('cp_tour_done', '1')")
    return ctx, pg


def enter_mode(pg, mode):
    pg.click(f"#hubCards .hub-card[data-mode='{mode}']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=10000)
    pg.wait_for_timeout(240)


def cat_state(pg):
    return pg.evaluate("() => CircuitPickTest.state().cardCatalog")


def rope_ctx(browser, viewport, moves, count, diff="intermediate"):
    ctx = browser.new_context(viewport=viewport)
    pg = ctx.new_page()
    hook(pg, f"{viewport['width']}x{viewport['height']}")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    all_ids = pg.evaluate("() => Array.from(new Set(CircuitCore.ROPE_DECK.map(e => e.id)))")
    disabled = [i for i in all_ids if i not in moves]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: [], rope: d}))", disabled)
    pg.evaluate("() => localStorage.setItem('cp_sync_room_v1', JSON.stringify({room: '0000', on: false}))")
    pg.evaluate("() => localStorage.setItem('cp_tour_done', '1')")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.click("#hubCards .hub-card[data-mode='rope']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    pg.wait_for_timeout(180)
    pg.click(f"#diffs .diff[data-diff='{diff}']")
    pg.wait_for_timeout(120)
    for _ in range(16):
        cur = "".join(ch for ch in pg.inner_text("#cntVal") if ch.isdigit())
        if cur and int(cur) == count:
            break
        pg.click("#cntPlus" if (cur and int(cur) < count) else "#cntMinus")
        pg.wait_for_timeout(50)
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(1300)
    n = len(pg.query_selector_all("#grid .card"))
    for i in range(n):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(70)
    pg.wait_for_timeout(350)
    return ctx, pg


CARD_JS = """() => Array.from(document.querySelectorAll('#grid .card')).map(card => {
  const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
  const im = card.querySelector('img.ex-art');
  const st = card.querySelector('.bstage');
  const nm = card.querySelector('.rname');
  const badge = card.querySelector('.ex-badge');
  const tp = card.querySelector('.btip');
  const cb = card.getBoundingClientRect();
  return {
    name: nm ? nm.textContent.trim() : '',
    tip: tp ? tp.textContent.trim() : '',
    hasImg: !!im, hasBadge: !!badge,
    frames: im ? (im.getAttribute('data-frames') || '').split('|').map(s => s.split('/').pop().replace('.webp','')) : [],
    fms: im ? (im.getAttribute('data-fms') || '') : '',
    src: im ? (im.getAttribute('src') || '').split('/').pop().replace('.webp','') : '',
    loaded: im ? !!(im.complete && im.naturalWidth > 0) : null,
    nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0,
    card: {l: Math.round(cb.left), r: Math.round(cb.right), t: Math.round(cb.top), b: Math.round(cb.bottom)},
    stage: r(st), name_: r(nm), img: r(im),
    scrollX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    cardScroll: [card.scrollWidth - card.clientWidth, card.scrollHeight - card.clientHeight],
    stageScroll: st ? [st.scrollWidth - st.clientWidth, st.scrollHeight - st.clientHeight] : null
  };
})"""


def check_cards(tag, vp, pg, moves, measure=True):
    cards = pg.evaluate(CARD_JS)
    names = sorted(c["name"] for c in cards)
    expect = pg.evaluate("(ids) => ids.map(id => ({ id: id, name: CircuitCore.ROPE_DECK.find(e => e.id === id).name, tip: CircuitCore.ROPE_DECK.find(e => e.id === id).tip, boss: !!CircuitCore.ROPE_DECK.find(e => e.id === id).boss }))", moves)
    check(f"{tag}: {len(moves)}장 뽑힘 · 이름 일치", len(cards) == len(moves) and names == sorted(e["name"] for e in expect), f"{names} vs {[e['name'] for e in expect]}")
    by_name = {e["name"]: e for e in expect}
    for c in cards:
        ent = by_name.get(c["name"], {})
        mid = ent.get("id", "")
        exp = ROPE_ART.get(mid)
        exp_fms = str(FMS.get(mid, 400))
        ok = (c["hasImg"] and not c["hasBadge"] and c["frames"] == exp and c["fms"] == exp_fms and c["loaded"]
              and c["nw"] == 480 and c["nh"] == 480 and c["tip"] == ent.get("tip"))
        ncut = len(exp) if exp else 0
        check(f"{tag}: '{c['name']}' 그림 {ncut}컷 · data-fms {exp_fms} · 로드 480×480 · 새 팁 '{ent.get('tip','')}'",
              ok, str({k: c[k] for k in ("hasImg", "hasBadge", "frames", "fms", "loaded", "nw", "tip")}))
        if c["img"] and c["stage"] and c["name_"]:
            inside_stage = (c["img"]["l"] >= c["stage"]["l"] - 1 and c["img"]["r"] <= c["stage"]["r"] + 1 and c["img"]["t"] >= c["stage"]["t"] - 1 and c["img"]["b"] <= c["stage"]["b"] + 1)
            no_overlap = c["name_"]["b"] <= c["img"]["t"] + 1
            in_card = (c["card"]["l"] >= 0 and c["card"]["r"] <= vp["width"] and c["card"]["t"] >= 0 and c["card"]["b"] <= vp["height"])
            ss_ok = all(abs(x) <= 1 for x in c["stageScroll"][1:]) and (abs(c["stageScroll"][0]) <= 1 or ent.get("boss"))
            check(f"{tag}: '{c['name']}' 이름 위·그림 아래 안 겹침 · 그림 카드 안 · 카드 화면 안 · 넘침 0",
                  inside_stage and no_overlap and in_card and all(abs(x) <= 1 for x in c["cardScroll"]) and ss_ok and c["scrollX"] <= 1,
                  f"img={c['img']} st={c['stage']} nm={c['name_']} card={c['card']} cs={c['cardScroll']} ss={c['stageScroll']} sx={c['scrollX']}")
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check(f"{tag}: 깨진 이미지 0", broke == 0, f"broken={broke}")
    if not measure:
        return cards
    first = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? { frames: (im.getAttribute('data-frames') || '').split('|').map(s => s.split('/').pop().replace('.webp','')), fms: parseInt(im.getAttribute('data-fms'), 10) || 0 } : null; }")
    exp0 = first["frames"] if first else []
    fms0 = first["fms"] if first else 0
    seq = []
    t_end = time.time() + max(2.0, fms0 * 0.011)
    while time.time() < t_end:
        cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? (im.getAttribute('src') || '').split('/').pop().replace('.webp','') : ''; }")
        if not seq or seq[-1][1] != cur:
            seq.append((time.time(), cur))
        pg.wait_for_timeout(45)
    rot = [s for _, s in seq]
    cycle_ok = False
    if exp0:
        for r in range(len(exp0)):
            cyc = [exp0[(r + i) % len(exp0)] for i in range(min(len(rot), 8))]
            if len(rot) >= 5 and rot[:len(cyc)] == cyc:
                cycle_ok = True
                break
    diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 7))]
    per = sum(diffs) / len(diffs) * 1000.0 if diffs else 0
    tol = max(55.0, fms0 * 0.16)
    check(f"{tag}: 첫 카드 컷 순환 주기 {fms0}ms (±{tol:.0f}) · 컷 순서 일치", cycle_ok and fms0 > 0 and abs(per - fms0) <= tol,
          f"rot={rot[:8]} want={exp0} fms={fms0} per={per:.0f}ms")
    return cards


def coral_stats(arr):
    yy, xx = np.mgrid[0:480, 0:480]
    disc = ((xx - 408) ** 2 + (yy - 86) ** 2) <= 50 ** 2
    a = arr.astype(np.int16)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    coral = disc & (al > 200) & ((r - g) > 60) & (r > 180) & (b < 140)
    white = disc & (al > 200) & (r > 230) & (g > 230) & (b > 230)
    ys, xs = np.where(coral)
    bbox = (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())) if len(xs) else None
    return int(coral.sum()), int(white.sum()), bbox


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일·버전 (Patch 1.0.76 · circuitpick-v76 · ?v=76) · EX_FRAMES 40종목 · 팁 · 튜토리얼")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    appsrc = fetch("js/app.js")
    coresrc = fetch("js/core.js")
    toursrc = fetch("tour.js")
    check("sw.js CACHE = circuitpick-v76 (옛 v75 없음)", "const CACHE = 'circuitpick-v76';" in sw and "circuitpick-v75" not in sw)
    check("sw.js 스크립트 ?v=76 ×6 · v75 잔여 0",
          all(f"./js/{n}.js?v=76" in sw for n in SCRIPTS[:5]) and "./tour.js?v=76" in sw and "?v=75" not in sw)
    sw_imgs = re.findall(r"'\./img/ex/([^']+\.webp)'", sw)
    check(f"sw.js 프리캐시 img/ex {SW_IMG_COUNT}장 · 중복 0 · rope 130장(신규 52장 포함) 전부 등재",
          len(sw_imgs) == SW_IMG_COUNT and len(set(sw_imgs)) == SW_IMG_COUNT
          and sum(1 for x in sw_imgs if x.startswith("rope_")) == 130
          and all(f"{n}.webp" in sw_imgs for n in ROPE_UNIQUE),
          f"n={len(sw_imgs)} rope={sum(1 for x in sw_imgs if x.startswith('rope_'))}")
    check("sw.js 프리캐시에 참조 해제 옛 3장(fast_1·fast_2·slow_2) 없음", all(f"{n}.webp" not in sw_imgs for n in REFFED_OUT))
    check("sw.js 프리캐시 쉼표 누락 없음", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=76 ×6 · v75 잔여 0",
          all(f"{n}.js?v=76" in idx for n in SCRIPTS) and "?v=75" not in idx)
    pline = next((ln for ln in idx.splitlines() if 'id="patchRefresh"' in ln), "")
    check("index.html Patch 1.0.76 배지 · 1.0.75 잔여 0", "Patch 1.0.76" in pline and "1.0.75" not in pline, pline[:160])

    exblock = (appsrc.split("var EX_FRAMES = {", 1)[1].split("\n  };", 1)[0]) if "var EX_FRAMES = {" in appsrc else ""
    ex_keys = re.findall(r"^\s{4}([a-z0-9_]+):\s*\[", exblock, re.M)
    rope_keys = [k for k in ex_keys if k.startswith("rope_")]
    check("app.js EX_FRAMES 줄넘기 40종목 (초급 23 + 중급 17) · 상급 18 없음 · 전체 105세트",
          len(rope_keys) == 40 and all(k in rope_keys for k in BEGINNER_IDS) and all(k in rope_keys for k in MID_IDS)
          and all(k not in rope_keys for k in ADV_IDS) and len(ex_keys) == 105,
          f"rope={len(rope_keys)} all={len(ex_keys)} missing={[k for k in ROPE_ART if k not in rope_keys][:5]}")
    arr_ok = True
    for k in ROPE_ART:
        m = re.search(r"^\s{4}" + k + r":\s*\[([^\]]+)\]", exblock, re.M)
        urls = re.findall(r"'img/ex/([^']+)\.webp'", m.group(1)) if m else []
        if urls != ROPE_ART[k]:
            arr_ok = False
    check("app.js 40종목 EX_FRAMES 배열 = 기대 순서 그대로 (더블스윙만 8컷)", arr_ok)
    all_urls = re.findall(r"'(img/ex/[^']+)'", exblock)
    check(f"app.js EX_FRAMES 고유 프레임 {TOTAL_UNIQUE_FRAMES}장 (v75 225 + 신규 52)", len(set(all_urls)) == TOTAL_UNIQUE_FRAMES, f"{len(set(all_urls))}")
    ms_line = next((ln for ln in appsrc.splitlines() if "var ROPE_FRAME_MS_BY_ID" in ln), "")
    check("app.js ROPE_FRAME_MS_BY_ID — 기존(700/240/300/280/300/320/320) 유지 + v76 oc·back_cc 400 · back_2jung·back_dc 300",
          all(x in ms_line for x in ("rope_slow: 700", "rope_fast: 240", "rope_2jung: 300", "rope_dswing: 280",
                                     "rope_dc: 300", "rope_15so: 320", "rope_15sc: 320", "rope_oc: 400",
                                     "rope_back_cc: 400", "rope_back_2jung: 300", "rope_back_dc: 300")), ms_line)
    rfids = (re.search(r"var ROPE_FRAME_IDS = \{([\s\S]*?)\};", appsrc) or [None, ""])[1]
    check("app.js ROPE_FRAME_IDS — 초급 23 + 중급 17 = 40종목", all(k in rfids for k in ROPE_ART), str([k for k in ROPE_ART if k not in rfids]))
    check("core.js v76 새 팁 15줄 (초급 뒤로 7 · 중급 신규 6 · 상급 SSO·SSC) + 이동 되돌리기·되돌려뛰기 팁 유지",
          all(v in coresrc for v in TIPS_NEW.values())
          and "돌린 방향을 정확히 되돌리기" in coresrc and "되돌리며 그대로 뛰기" in coresrc
          and "뒤로 돌리며" in coresrc,
          str([k for k, v in TIPS_NEW.items() if v not in coresrc]))
    check("tour.js VERSION 1.0.76 · '초급 23 + 중급 17 = 총 40종목 4컷 움직이는 그림 · 상급 18 큰 글씨 카드' · ↺ 배지 안내",
          "var VERSION = '1.0.76';" in toursrc and "초급 23종목" in toursrc and "중급 17종목" in toursrc
          and "총 40종목" in toursrc and "4컷 움직이는 그림" in toursrc and "상급 18종목" in toursrc
          and "큰 글씨 카드" in toursrc and "초급 23 + 중급 17 = <b>40종목</b>" in toursrc
          and "↺ 배지" in toursrc and "27종목" not in toursrc,
          f"27종목? {'27종목' in toursrc}")

    # =====================================================================
    section("2. 신규 52장(13종목×4컷) — 480×480 RGBA WebP · 존재 · 잘림 0 · OC=CO 반대 · 뒤로 48컷 ↺ 배지 · 이동 그림 불변")
    bad_files = []
    for nm in NEW_FILES:
        data, ct = load_img_bytes(nm)
        if LIVE and "webp" not in ct.lower():
            bad_files.append(nm + ":ct=" + ct)
            continue
        if len(data) < 8000:
            bad_files.append(nm + f":{len(data)}B")
            continue
        try:
            im = Image.open(io.BytesIO(data))
            if im.size != (480, 480) or im.mode != "RGBA":
                bad_files.append(nm + f":{im.size}/{im.mode}")
                continue
            arr = np.array(im)
            ys, xs = np.where(arr[..., 3] > 40)
            if len(xs) < 8000 or xs.min() < 2 or ys.min() < 2 or xs.max() > 477 or ys.max() > 477:
                bad_files.append(nm + f":alpha bbox ({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
        except Exception as e:
            bad_files.append(nm + ":err " + str(e)[:40])
    check("신규 52장 (13종목×4컷): 480×480 RGBA WebP · 8KB↑ · 잘림 0(알파 bbox 여백)", not bad_files, str(bad_files[:6]))
    if not LIVE:
        disk_rope = [f for f in os.listdir(os.path.join(ROOT, "img", "ex")) if f.startswith("rope_") and f.endswith(".webp")]
        check("디스크 rope_*.webp 133장 (참조 130 + 옛 3장) · img/ex 총 파일 수 311장", len(disk_rope) == 133, f"rope={len(disk_rope)}")

    # OC = CO 반대 순서 (바이트 동일)
    oc_eq = []
    for i, srcv in enumerate(OC_EQUIV, 1):
        a, _ = load_img_bytes(f"rope_oc_{i}")
        b, _ = load_img_bytes(srcv)
        oc_eq.append(a == b and len(a) > 8000)
    check("OC [1,2,3,4] = CO [4,3,2,1] 바이트 그대로 (공중 open_under → open_over(lrspread_2) → cross_over → cross_under) · 배지 없음",
          all(oc_eq), str(oc_eq))
    oc_coral = [coral_stats(load_arr(f"rope_oc_{i}"))[0] for i in range(1, 5)]
    check("OC 4컷에는 코랄 배지 0px (배지 없는 앞 동작)", all(c == 0 for c in oc_coral), str(oc_coral))

    # 뒤로 48컷 배지 픽셀
    back_stats = {}
    for sid in BACK_IDS:
        for i in range(1, 5):
            nm = f"{sid}_{i}"
            back_stats[nm] = coral_stats(load_arr(nm))
    coral_ok = all(4900 <= v[0] <= 5150 and 1400 <= v[1] <= 1650 and v[2] == (364, 451, 42, 129) for v in back_stats.values())
    check("뒤로 12종목 48컷 모두 오른쪽 위 같은 자리 코랄 ↺ 배지 (coral 4900~5150px · white 1400~1650px · bbox 364~451, 42~129)",
          coral_ok, str([(k, v) for k, v in back_stats.items() if not (4900 <= v[0] <= 5150 and 1400 <= v[1] <= 1650)][:4]))
    back_coral_vals = [v[0] for v in back_stats.values()]
    check("뒤로 48컷 배지 크기 일관 (coral 최소↔최대 차 ≤ 10px)", max(back_coral_vals) - min(back_coral_vals) <= 10, f"{min(back_coral_vals)}~{max(back_coral_vals)}")

    # 앞 동작(배지 없는 스프라이트)에는 코랄 0
    fwd_sample = sorted(set(n for names in BACK_FORWARD_FILES.values() for n in names))
    fwd_coral = {nm: coral_stats(load_arr(nm))[0] for nm in fwd_sample}
    check("앞 동작(배지 없는 기존 승인 스프라이트)에는 코랄 배지 0px", all(c == 0 for c in fwd_coral.values()),
          str([(k, v) for k, v in fwd_coral.items() if v][:4]))

    # 뒤로 프레임 = 앞 프레임 + 배지 (배지 바깥 픽셀 동일)
    yy, xx = np.mgrid[0:480, 0:480]
    out_mask = ((xx - 408) ** 2 + (yy - 86) ** 2) > 58 ** 2
    pairs = []
    for sid in BACK_IDS:
        idxs = range(1, 5) if not LIVE else range(1, 2)
        for i in idxs:
            pairs.append((f"{sid}_{i}", BACK_FORWARD_FILES[sid][i - 1]))
    bad_pairs = []
    for a_nm, b_nm in pairs:
        A = load_arr(a_nm).astype(np.int16)
        B = load_arr(b_nm).astype(np.int16)
        mean = float(np.abs(A[..., :3] - B[..., :3])[out_mask].mean())
        big = int((np.abs(A[..., :3] - B[..., :3]).max(axis=2)[out_mask] > 60).sum())
        ad = int(np.abs(A[..., 3] - B[..., 3])[out_mask].max())
        if mean > 3.0 or big > 800 or ad != 0:
            bad_pairs.append((a_nm, b_nm, round(mean, 2), big, ad))
    check(f"뒤로 프레임 {len(pairs)}컷 = 앞 동작 프레임 + 배지 (배지 바깥 평균 diff<3 · 큰 diff<800px · 알파 0) — 되돌리기는 [3,2,1,4] 그대로",
          not bad_pairs, str(bad_pairs[:5]))

    # 이동한 되돌리기·되돌려뛰기 파일 해시 불변
    md5_bad = []
    for nm, want in REVERSE_MD5.items():
        d, _ = load_img_bytes(nm)
        if hashlib.md5(d).hexdigest() != want:
            md5_bad.append(nm)
    check("초급→중급 이동: 되돌리기·되돌려뛰기 8장 파일 해시 v75 그대로 (승인 v69 그림 변경 0)", not md5_bad, str(md5_bad))

    # metrics_v76.json 정렬 수치 (워크스페이스에 있으면)
    mpath = os.path.join(WS, "handoffs", "work_rope_sample", "metrics_v76.json")
    if os.path.isfile(mpath):
        met = json.load(open(mpath, encoding="utf-8"))
        um = met["unique"]
        align_bad = [(nm, v["hair_cx"], v["sqrtA"]) for nm, v in um.items() if abs(v["hair_cx"] - 240.0) > 0.05 or abs(v["sqrtA"] - 80.0) > 0.6]
        badge_png_ok = all(v["coral_px"] == 5013 and v["white_px"] == 1648 for v in um.values() if v["is_back"])
        check("metrics_v76: 52장 머리 X=240.00 · √면적 80±0.6 · 배지 PNG 픽셀 48컷 모두 coral 5013 · white 1648 동일",
              len(um) == 52 and not align_bad and badge_png_ok, f"n={len(um)} bad={align_bad[:4]} png={badge_png_ok}")

    # =====================================================================
    section("3. 줄넘기 카드 390×844 — 새 중급 6종목(OC·뒤로 5) · 새 초급 뒤로 7종목 (fms 실측 · 순환)")
    vp390 = {"width": 390, "height": 844}
    mid_batches = [["rope_oc", "rope_back_untie"], ["rope_back_reverse", "rope_back_cc"], ["rope_back_2jung", "rope_back_dc"]]
    for bi, moves in enumerate(mid_batches):
        tag = f"390 중급 신규 #{bi + 1}"
        ctx, pg = rope_ctx(browser, vp390, moves, len(moves))
        check_cards(tag, vp390, pg, moves)
        if bi == 0:
            pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v76-rope-390.png"))
        pg.close(); ctx.close()
    beg_batches = [["rope_back_moa", "rope_back_alt"], ["rope_back_fbspread", "rope_back_lrspread"],
                   ["rope_back_rps", "rope_back_alttwo"], ["rope_back_sswing", "rope_back_moa"]]
    for bi, moves in enumerate(beg_batches):
        tag = f"390 초급 뒤로 #{bi + 1}"
        ctx, pg = rope_ctx(browser, vp390, moves, len(moves), diff="beginner")
        check_cards(tag, vp390, pg, moves)
        if bi == 0:
            pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v76-rope-back-390.png"))
        pg.close(); ctx.close()

    # =====================================================================
    section("4. 줄넘기 카드 1280×800 (새 중급 6장) — 넘침 0 · 화면 안 · 깨진 이미지 0")
    vp1280 = {"width": 1280, "height": 800}
    ctx, pg = rope_ctx(browser, vp1280, NEW_MID, 6)
    check_cards("1280 중급 신규 카드", vp1280, pg, NEW_MID, measure=False)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v76-rope-1280.png"))
    pg.close(); ctx.close()

    # =====================================================================
    section("5. 줄넘기 도감 390×844 — 58/23/17/18 = 그림 40(초급 23+중급 17) + 큰 글씨 18 · 새 카드 · 실측 · 크게 보기")
    ctx, pg = boot_page(browser, vp390, "rope390 catalog")
    enter_mode(pg, "rope")
    pg.click("#catOpenBtn")
    pg.wait_for_function("() => CircuitPickTest.state().cardCatalog.shown === true", timeout=6000)
    pg.wait_for_timeout(600)
    st = cat_state(pg)
    tabs = {t["diff"]: t for t in st["tabs"]}
    check("390 줄넘기 도감: 탭 4개 — 전체 58 · 초급 23 · 중급 17 · 상급 18 · 기본 전체 탭",
          len(st["tabs"]) == 4 and all(tabs[k]["n"] == v for k, v in ROPE_COUNTS.items()) and tabs["all"]["on"], str([t["text"] for t in st["tabs"]]))
    items = st["items"]
    art_items = [i for i in items if i["art"]]
    txt_items = [i for i in items if i["ropeText"]]
    check("390 줄넘기 도감: 전체 58장 = 그림 40(초급 23 + 중급 17) + 큰 글씨 18(상급 18) · 그림 없는 카드에 img 0",
          len(items) == 58 and len(art_items) == 40 and len(txt_items) == 18
          and sum(1 for i in art_items if i["tiers"] == ["🐣 초급"]) == 23
          and sum(1 for i in art_items if i["tiers"] == ["⚡ 중급"]) == 17
          and all(i["tiers"] == ["🔥 상급"] for i in txt_items)
          and all(not i["art"] and not i["frames"] for i in txt_items),
          f"art={len(art_items)} txt={len(txt_items)}")
    art_ok = all(
        [f.split("/")[-1].replace(".webp", "") for f in i["frames"]] == ROPE_ART[i["id"]] and i["fms"] == str(FMS.get(i["id"], 400))
        for i in art_items)
    by_cat_id = {i["id"]: i for i in items}
    check("390 줄넘기 도감: 그림 40종목 전부 EX_FRAMES 배열·data-fms 일치 (OC 400 · 뒤로 CC 400 · 뒤로 2중뛰기·DC 300 · 나머지 뒤로 400 · 느린 700/빠른 240)",
          art_ok and by_cat_id["rope_oc"]["fms"] == "400" and by_cat_id["rope_back_cc"]["fms"] == "400"
          and by_cat_id["rope_back_2jung"]["fms"] == "300" and by_cat_id["rope_back_dc"]["fms"] == "300"
          and by_cat_id["rope_back_untie"]["fms"] == "400" and by_cat_id["rope_back_reverse"]["fms"] == "400"
          and by_cat_id["rope_back_moa"]["fms"] == "400" and by_cat_id["rope_reverse"]["fms"] == "400"
          and by_cat_id["rope_2jung"]["fms"] == "300" and by_cat_id["rope_dswing"]["fms"] == "280"
          and by_cat_id["rope_slow"]["fms"] == "700" and by_cat_id["rope_fast"]["fms"] == "240"
          and by_cat_id["rope_15so"]["fms"] == "320" and by_cat_id["rope_15sc"]["fms"] == "320",
          str([(i["id"], i["fms"]) for i in art_items if i["id"] in NEW_IDS + ["rope_reverse", "rope_15so"]]))
    check("390 줄넘기 도감: 새 15종목 팁 일치 · BOSS = 뒤로 2중뛰기·뒤로 DC (중급 BOSS 4: 2중뛰기·DC·뒤로 2중뛰기·뒤로 DC)",
          all(by_cat_id[k]["tip"] == v for k, v in TIPS_NEW.items())
          and by_cat_id["rope_back_2jung"]["boss"] and by_cat_id["rope_back_dc"]["boss"]
          and not by_cat_id["rope_back_cc"]["boss"] and not by_cat_id["rope_sso"]["boss"]
          and sum(1 for i in art_items if i["boss"]) == 4,
          str([(k, by_cat_id[k]["tip"]) for k, v in TIPS_NEW.items() if by_cat_id[k]["tip"] != v][:4]))
    ov = pg.evaluate("() => ({ broken: Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length, ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth) })")
    check("390 줄넘기 도감: 깨진 이미지 0 · 가로 넘침 0 · 2열", ov["broken"] == 0 and ov["ox"] <= 1 and st["gridCols"] == 2, str(ov))

    # 중급 탭 → 17장 모두 그림
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='intermediate']")
    pg.wait_for_timeout(500)
    st = cat_state(pg)
    mid_items = st["items"]
    check("390 줄넘기 도감 중급 탭: 17장 모두 그림 카드(4컷, 더블스윙 8컷) · 큰 글씨 0 · 되돌리기·되돌려뛰기·OC·뒤로 5 포함 · 제목 '… · 중급 (17)'",
          st["diff"] == "intermediate" and st["itemCount"] == 17 and all(i["art"] and not i["ropeText"] for i in mid_items)
          and sorted(i["id"] for i in mid_items) == sorted(MID_IDS) and "중급" in st["title"] and "(17)" in st["title"],
          f"n={st['itemCount']} {st['title']} ids={sorted(i['id'] for i in mid_items)[:6]}")
    check("390 줄넘기 도감 중급 탭: 17장 팁 일치 · 보이는 그림 480×480 로드",
          all(i["tip"] == (TIPS_NEW.get(i["id"]) or {"rope_reverse": "돌린 방향을 정확히 되돌리기", "rope_reversejump": "되돌리며 그대로 뛰기"}.get(i["id"], i["tip"])) for i in mid_items)
          and all(i["loaded"] and i["nw"] == 480 for i in mid_items if i["vis"]),
          str([(i["id"], i["tip"]) for i in mid_items if i["tip"] != (TIPS_NEW.get(i["id"]) or {"rope_reverse": "돌린 방향을 정확히 되돌리기", "rope_reversejump": "되돌리며 그대로 뛰기"}.get(i["id"]))][:4]))

    def measure_cat_anim(cid, probe, ms_wait):
        pg.evaluate("(cid) => { const it = document.querySelector('#cpCatGrid [data-cat-id=\"' + cid + '\"]'); if (it) it.scrollIntoView({block: 'center'}); }", cid)
        pg.wait_for_timeout(300)
        pg.evaluate("(a) => { const im = document.querySelector('#cpCatGrid [data-cat-id=\"' + a[0] + '\"] img.cp-cat-img'); if (im) im.setAttribute('data-probe', a[1]); }", [cid, probe])
        return pg.evaluate("""(a) => new Promise(resolve => {
          const img = document.querySelector('#cpCatGrid img[data-probe="' + a[1] + '"]');
          const res = { fms: img ? (img.getAttribute('data-fms') || '') : '', srcs: [], times: [] };
          if (!img) return resolve(res);
          let last = img.getAttribute('src'); res.srcs.push(last.split('/').pop()); res.times.push(performance.now());
          const obs = new MutationObserver(() => { const s = img.getAttribute('src'); if (s !== last) { last = s; res.srcs.push(s.split('/').pop()); res.times.push(performance.now()); } });
          obs.observe(img, { attributes: true, attributeFilter: ['src'] });
          setTimeout(() => { obs.disconnect(); resolve(res); }, a[2]);
        })""", [cid, probe, ms_wait])

    anim = measure_cat_anim("rope_back_2jung", "p1", 1700)
    diffs = [anim["times"][i + 1] - anim["times"][i] for i in range(1, len(anim["times"]) - 1)]
    per = sum(diffs) / len(diffs) if diffs else 0
    check("390 줄넘기 도감: 뒤로 2중뛰기(중급) 애니메이션 실측 ≈300ms (±70) · 4컷 순환 · data-fms 300",
          anim["fms"] == "300" and len(anim["srcs"]) >= 4 and 230 <= per <= 370
          and set(anim["srcs"]) <= {f"rope_back_2jung_{i}.webp" for i in (1, 2, 3, 4)},
          f"fms={anim['fms']} per={per:.1f} srcs={anim['srcs'][:6]}")
    anim2 = measure_cat_anim("rope_oc", "p2", 2000)
    diffs2 = [anim2["times"][i + 1] - anim2["times"][i] for i in range(1, len(anim2["times"]) - 1)]
    per2 = sum(diffs2) / len(diffs2) if diffs2 else 0
    check("390 줄넘기 도감: OC(중급) 애니메이션 실측 ≈400ms (±70) · 4컷 순환 · data-fms 400",
          anim2["fms"] == "400" and len(anim2["srcs"]) >= 4 and 320 <= per2 <= 480
          and set(anim2["srcs"]) <= {f"rope_oc_{i}.webp" for i in (1, 2, 3, 4)},
          f"fms={anim2['fms']} per={per2:.1f} srcs={anim2['srcs'][:6]}")
    # 스크롤은 방금 측정한 OC 카드 부근 — 탭(58/23/17/18)은 상단에 그대로, 새 카드(OC · 뒤로 …)와 ↺ 배지가 함께 보이게 캡처
    pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v76-live-catalog-mid.png" if LIVE else "cp-v76-catalog-rope-390.png"))

    # 크게 보기 (중급 그림 카드 — 뒤로 되돌리기)
    pg.click("#cpCatGrid .cp-cat-item[data-cat-id='rope_back_reverse']")
    pg.wait_for_timeout(500)
    st = cat_state(pg)
    it = st["items"][0] if st["items"] else {}
    check("390 줄넘기 도감: '뒤로 되돌리기' 콕 → 크게 보기 (제목 '📋 뒤로 되돌리기' · 4컷 그림 · ← 목록)",
          st["detailId"] == "rope_back_reverse" and st["itemCount"] == 1 and st["backShown"] and "뒤로 되돌리기" in st["title"]
          and bool(it.get("art")) and len(it.get("frames", [])) == 4 and it.get("tip") == TIPS_NEW["rope_back_reverse"],
          str({k: st[k] for k in ("detailId", "itemCount", "backShown", "title")}))
    pg.click("#cpCatBack"); pg.wait_for_timeout(300)

    # 상급 탭 → 18장 큰 글씨 그대로 (SSO·SSC 포함)
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='advanced']"); pg.wait_for_timeout(400)
    st = cat_state(pg)
    a_by = {i["id"]: i for i in st["items"]}
    check("390 줄넘기 도감 상급 탭: 18장 모두 큰 글씨 카드(.rope-text) · SSO·SSC 새 팁 포함 · 그림 0",
          st["diff"] == "advanced" and st["itemCount"] == 18 and all(i["ropeText"] and not i["art"] for i in st["items"])
          and a_by["rope_sso"]["tip"] == TIPS_NEW["rope_sso"] and a_by["rope_ssc"]["tip"] == TIPS_NEW["rope_ssc"]
          and "rope_toad" in a_by and "rope_elephant" in a_by,
          str([i["name"] for i in st["items"]]))

    # 초급 탭 → 23장 그림 (뒤로 7 포함 · 되돌리기·되돌려뛰기 없음)
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='beginner']"); pg.wait_for_timeout(400)
    st = cat_state(pg)
    b_ids = [i["id"] for i in st["items"]]
    check("390 줄넘기 도감 초급 탭: 23장 모두 그림 4컷 · 새 뒤로 7 포함 · 되돌리기·되돌려뛰기 없음",
          st["diff"] == "beginner" and st["itemCount"] == 23 and all(i["art"] and len(i["frames"]) == 4 for i in st["items"])
          and all(x in b_ids for x in NEW_BEGINNER_BACK) and "rope_reverse" not in b_ids and "rope_reversejump" not in b_ids,
          f"n={st['itemCount']} missing={[x for x in NEW_BEGINNER_BACK if x not in b_ids]}")
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='all']"); pg.wait_for_timeout(350)
    pg.click("#cpCatClose")
    pg.wait_for_function("() => CircuitPickTest.state().cardCatalog.shown === false", timeout=4000)
    pg.wait_for_timeout(150)
    st = cat_state(pg)
    check("390 줄넘기 도감: ✕ 닫기 → 숨김 · 타이머/옵저버 정리 · DOM 비움",
          (not st["shown"]) and (not st["hasTimer"]) and (not st["hasIo"]) and st["itemCount"] == 0,
          str({k: st[k] for k in ("shown", "hasTimer", "hasIo", "itemCount")}))
    pg.close(); ctx.close()

    # =====================================================================
    section("6. 줄넘기 도감 1280×800 (4열) · 360×800 (2열) — 58장 = 그림 40 + 큰 글씨 18 · 넘침 0")
    for vp, cols in ((vp1280, 4), ({"width": 360, "height": 800}, 2)):
        tag = f"{vp['width']}×{vp['height']}"
        ctx, pg = boot_page(browser, vp, tag + " catalog")
        enter_mode(pg, "rope")
        pg.click("#catOpenBtn")
        pg.wait_for_function("() => CircuitPickTest.state().cardCatalog.shown === true", timeout=6000)
        pg.wait_for_timeout(600)
        st = cat_state(pg)
        art_n = sum(1 for i in st["items"] if i["art"])
        txt_n = sum(1 for i in st["items"] if i["ropeText"])
        cr = st["cardRect"]
        check(f"{tag} 줄넘기 도감: 58장 = 그림 40 + 큰 글씨 18 · {cols}열 · 카드 화면 안 · 넘침 0 · 깨진 이미지 0",
              st["itemCount"] == 58 and art_n == 40 and txt_n == 18 and st["gridCols"] == cols
              and cr and cr["l"] >= 0 and cr["t"] >= 0 and cr["r"] <= vp["width"] and cr["b"] <= vp["height"]
              and st["docOverflowX"] <= 1 and st["gridOverflowX"] <= 1
              and pg.evaluate("() => Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length") == 0,
              f"art={art_n} txt={txt_n} cols={st['gridCols']} cr={cr} ox={st['docOverflowX']}")
        pg.close(); ctx.close()

    # =====================================================================
    section("7. 📖 튜토리얼 390×844 — 줄넘기 과정 7단계 · '초급 23 + 중급 17 = 40종목 4컷 · 상급 18 큰 글씨' · ↺ 배지 안내")
    TOUR_TEXT_JS = """() => ({
      active: CircuitPickTour.isActive(), id: document.getElementById('cpTourRoot').dataset.step,
      num: Number(document.getElementById('cpTourRoot').dataset.num), total: Number(document.getElementById('cpTourRoot').dataset.total),
      text: document.getElementById('tourText').innerText.replace(/\\s+/g, ' ').trim(),
      view: CircuitPickTest.state().view,
      ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)
    })"""
    ctx, pg = boot_page(browser, vp390, "tour390")
    pg.click("#tourBtn"); pg.wait_for_timeout(350)
    tiles = pg.evaluate("() => Array.from(document.querySelectorAll('#cpPickerBody .cp-tile')).map(b => b.dataset.tpk + '|' + b.innerText.replace(/\\s+/g, ' '))")
    check("튜토리얼 선택 창: 6개 과정 · 줄넘기 설명에 '40종목 4컷 그림' 문구",
          len(tiles) == 6 and any(t.startswith("rope|") and "40종목" in t and "4컷 그림" in t for t in tiles), str(tiles)[:260])
    pg.click(".cp-tile[data-tpk='rope']")
    pg.wait_for_timeout(700)
    seen = []
    for i, eid in enumerate(TOUR_ROPE):
        pg.wait_for_function("(e) => document.getElementById('cpTourRoot').dataset.found === '1' && document.getElementById('cpTourRoot').dataset.step === e", arg=eid, timeout=12000)
        info = pg.evaluate(TOUR_TEXT_JS)
        seen.append(info)
        if info["id"] != eid or info["num"] != i + 1 or info["total"] != len(TOUR_ROPE):
            check(f"튜토리얼 단계 {i+1} 메타", False, str(info)[:200])
        pg.click("#tourNext")
        pg.wait_for_timeout(280)
    pg.wait_for_function("() => !CircuitPickTour.isActive()", timeout=8000)
    pg.wait_for_timeout(500)
    check("튜토리얼 줄넘기 과정: 7단계 순서 (rope-home → rope-tabata) · 가로 넘침 0",
          len(seen) == 7 and all(s["id"] == e for s, e in zip(seen, TOUR_ROPE)) and all(s["ox"] <= 1 for s in seen),
          str([s["id"] for s in seen]))
    t_diff = seen[1]["text"] if len(seen) > 1 else ""
    t_cat = seen[2]["text"] if len(seen) > 2 else ""
    t_art = seen[5]["text"] if len(seen) > 5 else ""
    check("튜토리얼 난이도 단계: '초급 23종목 · 중급 17종목 = 총 40종목' + '4컷 움직이는 그림' + '상급 18종목' + '큰 글씨 카드'",
          all(w in t_diff for w in ("초급 23종목", "중급 17종목", "총 40종목", "4컷 움직이는 그림", "상급 18종목", "큰 글씨 카드")), t_diff[:240])
    check("튜토리얼 전체 보기 단계: 초급·중급 40종목은 움직이는 4컷 그림 · 상급은 큰 글씨 카드",
          "전체 보기" in t_cat and "40종목" in t_cat and "4컷 그림" in t_cat and "큰 글씨 카드" in t_cat, t_cat[:240])
    check("튜토리얼 그림 카드 단계: '↺ 배지' = 뒤로 돌리는 기술 안내", "↺ 배지" in t_art and "뒤로" in t_art, t_art[:240])
    endst = pg.evaluate("() => ({ active: CircuitPickTour.isActive(), quiet: CircuitPickTour.quiet(), view: CircuitPickTest.state().view, done: localStorage.getItem('cp_tour_done') })")
    check("튜토리얼 완료 → 종료 · quiet 꺼짐 · 홈 복귀 · cp_tour_done=1",
          (not endst["active"]) and (not endst["quiet"]) and endst["view"] == "home" and endst["done"] == "1", str(endst))
    pg.close(); ctx.close()

    # =====================================================================
    section("8. SW 등록·캐시 circuitpick-v76 · 패치 배지 Patch 1.0.76 🔄 · 라이브 홈 캡처 · 콘솔 오류 0")
    ctx, pg = boot_page(browser, vp390, "home390")
    pg.wait_for_timeout(500)
    patch_txt = pg.inner_text("#patchRefresh")
    check("패치 배지 Patch 1.0.76 🔄", "Patch 1.0.76" in patch_txt, patch_txt)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v76-live-home.png" if LIVE else "cp-v76-home-390.png"))
    sw_needed = ["js/app.js?v=76", "tour.js?v=76", "js/core.js?v=76", "img/ex/rope_oc_1.webp",
                 "img/ex/rope_back_moa_1.webp", "img/ex/rope_back_moa_4.webp", "img/ex/rope_back_2jung_1.webp",
                 "img/ex/rope_back_dc_4.webp", "img/ex/rope_back_reverse_1.webp", "img/ex/rope_back_cc_2.webp"]
    sw_needed += [f"img/ex/{nm}.webp" for nm in NEW_FILES[::8]]
    swreg = pg.evaluate("""async (need) => {
      try {
        if (!('serviceWorker' in navigator)) return { ok: false, why: 'no sw' };
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 30000))]);
        if (!reg) return { ok: false, why: 'ready timeout' };
        const keys = await caches.keys();
        let hit = null;
        for (const k of keys) { if (k === 'circuitpick-v76') hit = k; }
        let urls = [];
        if (hit) { const c = await caches.open(hit); const reqs = await c.keys(); urls = reqs.map(r => r.url); }
        return { ok: true, active: !!reg.active, keys: keys, hit: hit, hasOld: keys.indexOf('circuitpick-v75') >= 0,
                 total: urls.length,
                 missing: need.filter(n => !urls.some(u => u.indexOf(n.replace('?', '%3F').replace('=', '%3D')) >= 0 || u.indexOf(n) >= 0)) };
      } catch (e) { return { ok: false, why: String(e) }; }
    }""", sw_needed)
    check("SW 등록·활성 · 캐시 circuitpick-v76 적재 (app.js?v=76 · tour.js?v=76 · rope_oc·뒤로 새 그림 포함) · 옛 v75 캐시 없음",
          swreg.get("ok") and swreg.get("active") and swreg.get("hit") == CACHE_NAME and not swreg.get("hasOld")
          and swreg.get("total", 0) >= 320 and not swreg.get("missing"),
          str(swreg)[:400])
    pg.close(); ctx.close()

    check("콘솔/JS 오류 0", len(CONSOLE) == 0, str(CONSOLE[:5]))

    # =====================================================================
    failed = [r for r in results if not r[1]]
    print("\n" + "=" * 74)
    print(f"v76 검증: {len(results) - len(failed)} / {len(results)} 통과" + (f"  (실패 {len(failed)})" if failed else "  — 전부 통과!"))
    for n, _, d in failed[:30]:
        print("  ✗", n, "|", d[:300])
    print("=" * 74)
    if httpd:
        httpd.shutdown()
    sys.exit(0 if not failed else 1)
