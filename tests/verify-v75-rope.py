#!/usr/bin/env python3
"""
CIRCUIT PICK v75 (Patch 1.0.75) — 1.5중 SO · 1.5중 SC 4컷 교정: 무릎 굽혀 낮게 스윙 → 점프하며 넘기
=====================================================================================
  0) 사범님 교정: "니가하는건 sso이고 so는 무릎굽힐때 스윙하고 점프하면서 모아뛰기해야 1.5중이야"
     v74 1.5중 = 4컷 전부 공중(SSO/SSC) → v75 = [무릎 굽힌 낮은 스윙(434) → 점프 공중 넘기(416) → 미러 → 점프]
  1) 배포 파일·버전: sw circuitpick-v75 · ?v=75 ×6 · index Patch 1.0.75 · sw 프리캐시 img/ex 259장(rope 78) · app.js 문법
     · EX_FRAMES 줄넘기 27종목(초급 18 + 중급 9) · 고유 프레임 225장 · ROPE_FRAME_MS_BY_ID (1.5중 SO·SC 320ms)
     · core.js 중급 9종목 팁 (1.5중 SO·SC '무릎 굽혀 스윙 → 뛰며 …') · tour.js VERSION 1.0.75 + 27종목 문구
  2) 중급 9종목 4컷 프레임 36장: 파일 존재 · 480×480 RGBA WebP · 잘림 0 · 로컬=라이브 동일
     · 1.5중 SO [무릎 굽혀 오른쪽 옆 스윙(434) → 점프 팔 펴고 발밑 U(416) → 미러(434) → 점프(416)]
     · 1.5중 SC [무릎 굽혀 오른쪽 옆 스윙(434) → 점프 팔 X 발밑 U(416) → 미러(434) → 점프(416)]
     · 1.5중 컷1·3 무릎 굽힘 = 발바닥 434 · 머리 꼭대기 ≈107 (서서 75 보다 32px 낮음) vs 점프 컷2·4 발바닥 416 · 머리 71/80
     · 1.5중 _1↔_3 정확한 좌우 미러 · 15so_1 = 15sc_1 (같은 스윙) · 15so_2(팔 펴고 O) ≠ 15sc_2(팔 X C)
     · SO·SC (일반 서서 스윙 → 점프) 프레임·팁·400ms 그대로 (1.5중과 구분)
  3) 줄넘기 중급 모드 카드 390×844: 1.5중 SO·SC 2장 (320ms 실측 · 4컷 순환 순서) + SO·SC 2장 (400ms 그대로)
     · 로드 480×480 · 이름·목표·새 팁 · 이름 위/그림 아래 안 겹침 · 넘침 0 · 실측 컷 간격 ≈ data-fms
  4) 줄넘기 중급 모드 카드 1280×800 (8장): 넘침 0 · 화면 안 · 깨진 이미지 0
  5) 줄넘기 도감 390×844: 탭 43/18/9/16 · 전체 = 그림 27(초급 18+중급 9) + 큰 글씨 16(상급만)
     · 중급 9장 모두 그림 4컷 · 1.5중 SO·SC data-fms 320 · 새 팁 · 1.5중 도감 실측 320ms · 콕 → 크게 보기
     · 상급 탭 16장은 큰 글씨(.rope-text) 그대로 · 닫기(✕) 정리
  6) 줄넘기 도감 1280×800(4열) · 360×800(2열): 넘침 0 · 그림 27 + 큰 글씨 16 · 깨진 이미지 0
  7) 📖 튜토리얼 390×844 줄넘기 과정 7단계: 27종목 문구 그대로 · 완료 후 홈 복귀 · quiet 꺼짐
  8) SW 등록·캐시 circuitpick-v75 (app.js?v=75 · tour.js?v=75 · rope_15so_1.webp · rope_15sc_2.webp) · 옛 v74 캐시 없음
     · 패치 배지 Patch 1.0.75 · 콘솔/JS 오류 0
  9) 스크린샷: downloads/cp-v75-rope-390.png · downloads/cp-v75-rope-1280.png · downloads/cp-v75-catalog-rope-390.png
실행:
  python3 tests/verify-v75-rope.py                              # 로컬 (127.0.0.1:8880)
  python3 tests/verify-v75-rope.py https://.../circuit-pick/    # 라이브
"""
import functools, http.server, io, json, os, re, socketserver, sys, threading, time, urllib.request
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

CACHE_NAME = "circuitpick-v75"
OLD_CACHE = "circuitpick-v74"
Q = "?v=75"
SCRIPTS = ["word-art", "core", "sfx", "bgm", "app", "tour"]
UA_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Cache-Control": "no-cache"}

TOTAL_UNIQUE_FRAMES = 225      # v73 189 + v74 36 (중급 9종목 × 4컷)
SW_IMG_COUNT = 259             # v73 223 + 36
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
    # v74 중급 9종목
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
}
MID_IDS = ["rope_2jung", "rope_dswing", "rope_co", "rope_cc", "rope_so", "rope_sc", "rope_dc", "rope_15so", "rope_15sc"]
BEGINNER_IDS = [k for k in ROPE_ART if k not in MID_IDS]
assert len(ROPE_ART) == 27 and len(MID_IDS) == 9 and len(BEGINNER_IDS) == 18
ROPE_UNIQUE = sorted(set(n for f in ROPE_ART.values() for n in f))
assert len(ROPE_UNIQUE) == 78, len(ROPE_UNIQUE)
REFFED_OUT = ("rope_fast_1", "rope_fast_2", "rope_slow_2")   # v70 참조 해제 옛 3장 — 프리캐시·EX_FRAMES 에 없어야 함

FMS = {"rope_slow": 700, "rope_fast": 240, "rope_2jung": 300, "rope_dswing": 280, "rope_dc": 300, "rope_15so": 320, "rope_15sc": 320}
TIPS = {
    "rope_2jung": "높이 뛰어 한 번에 두 바퀴", "rope_dswing": "한쪽으로 두 번씩, 8자 스윙",
    "rope_co": "한 번 뛰어 엇걸어 → 풀어 두 바퀴", "rope_cc": "엇걸은 채로 한 번에 두 바퀴",
    "rope_so": "옆 스윙 후 가볍게 앞으로 넘기", "rope_sc": "옆 스윙 후 엇걸어 넘기",
    "rope_dc": "손 바꿔 가며 엇걸어 두 바퀴", "rope_15so": "무릎 굽혀 스윙 → 뛰며 앞으로 넘기",
    "rope_15sc": "무릎 굽혀 스윙 → 뛰며 엇걸어 넘기",
}
OLD_WRONG_TIPS = ["옆 교차 타이밍에 집중", "교차와 스텝을 자연스럽게", "1.5박 리듬으로 옆 교차", "1.5박 리듬으로 교차 스텝",
                  "팔 교차 정확히, 리듬 유지", "교차 자세 유지, 발은 가볍게", "더블 교차, 손목 빠르게", "높이 뜨고 두 번 넘기기", "스윙을 두 번, 손목으로"]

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
    for _ in range(14):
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
            # BOSS 카드(.card.boss .bstage::after 반짝임)은 장식용 의사 요소가 카드 폭 기준이라 stage scrollWidth 가 조금 크다(카드 넘침 0 · 페이지 넘침 0)
            ss_ok = all(abs(x) <= 1 for x in c["stageScroll"][1:]) and (abs(c["stageScroll"][0]) <= 1 or ent.get("boss"))
            check(f"{tag}: '{c['name']}' 이름 위·그림 아래 안 겹침 · 그림 카드 안 · 카드 화면 안 · 넘침 0",
                  inside_stage and no_overlap and in_card and all(abs(x) <= 1 for x in c["cardScroll"]) and ss_ok and c["scrollX"] <= 1,
                  f"img={c['img']} st={c['stage']} nm={c['name_']} card={c['card']} cs={c['cardScroll']} ss={c['stageScroll']} sx={c['scrollX']}")
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check(f"{tag}: 깨진 이미지 0", broke == 0, f"broken={broke}")
    if not measure:
        return cards
    # 첫 카드 컷 순환 간격 관측 — 카드마다 data-fms (기본 400ms · 2중뛰기·DC 300ms · 더블스윙 280ms)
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


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일·버전 (Patch 1.0.75 · circuitpick-v75 · ?v=75) · EX_FRAMES 27종목 · 팁 · 튜토리얼")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    appsrc = fetch("js/app.js")
    coresrc = fetch("js/core.js")
    toursrc = fetch("tour.js")
    check("sw.js CACHE = circuitpick-v75 (옛 v74 없음)", "const CACHE = 'circuitpick-v75';" in sw and "circuitpick-v74" not in sw)
    check("sw.js 스크립트 ?v=75 ×6 · v74 잔여 0",
          all(f"./js/{n}.js?v=75" in sw for n in SCRIPTS[:5]) and "./tour.js?v=75" in sw and "?v=74" not in sw)
    sw_imgs = re.findall(r"'\./img/ex/([^']+\.webp)'", sw)
    check(f"sw.js 프리캐시 img/ex {SW_IMG_COUNT}장 · 중복 0 · rope 78장(중급 36장 포함) 전부 등재",
          len(sw_imgs) == SW_IMG_COUNT and len(set(sw_imgs)) == SW_IMG_COUNT
          and sum(1 for x in sw_imgs if x.startswith("rope_")) == 78
          and all(f"{n}.webp" in sw_imgs for n in ROPE_UNIQUE), f"n={len(sw_imgs)}")
    check("sw.js 프리캐시에 참조 해제 옛 3장(fast_1·fast_2·slow_2) 없음", all(f"{n}.webp" not in sw_imgs for n in REFFED_OUT))
    check("sw.js 프리캐시 쉼표 누락 없음", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=75 ×6 · v74 잔여 0",
          all(f"{n}.js?v=75" in idx for n in SCRIPTS) and "?v=74" not in idx)
    pline = next((ln for ln in idx.splitlines() if 'id="patchRefresh"' in ln), "")
    check("index.html Patch 1.0.75 배지 · 1.0.74 잔여 0", "Patch 1.0.75" in pline and "1.0.74" not in pline, pline[:160])

    exblock = (appsrc.split("var EX_FRAMES = {", 1)[1].split("\n  };", 1)[0]) if "var EX_FRAMES = {" in appsrc else ""
    ex_keys = re.findall(r"^\s{4}([a-z0-9_]+):\s*\[", exblock, re.M)
    rope_keys = [k for k in ex_keys if k.startswith("rope_")]
    check("app.js EX_FRAMES 줄넘기 27종목 (초급 18 + 중급 9) · 전체 92세트",
          len(rope_keys) == 27 and all(k in rope_keys for k in MID_IDS) and len(ex_keys) == 92, f"rope={len(rope_keys)} all={len(ex_keys)}")
    mid_arr_ok = True
    for k in MID_IDS:
        m = re.search(r"^\s{4}" + k + r":\s*\[([^\]]+)\]", exblock, re.M)
        urls = re.findall(r"'img/ex/([^']+)\.webp'", m.group(1)) if m else []
        if urls != ROPE_ART[k]:
            mid_arr_ok = False
    check("app.js 중급 9종목 EX_FRAMES 배열 = 공식 동작 순서 그대로 (더블스윙만 8컷)", mid_arr_ok)
    all_urls = re.findall(r"'(img/ex/[^']+)'", exblock)
    check(f"app.js EX_FRAMES 고유 프레임 {TOTAL_UNIQUE_FRAMES}장 (v73 189 + 중급 36)", len(set(all_urls)) == TOTAL_UNIQUE_FRAMES, f"{len(set(all_urls))}")
    check("app.js ROPE_FRAME_MS_BY_ID — 느린스윙 700 · 빠른스윙 240 · 2중뛰기 300 · 더블스윙 280 · DC 300 유지 · 1.5중 SO·SC 320 신규",
          "var ROPE_FRAME_MS_BY_ID = { rope_slow: 700, rope_fast: 240, rope_2jung: 300, rope_dswing: 280, rope_dc: 300, rope_15so: 320, rope_15sc: 320 };" in appsrc)
    rfids = (re.search(r"var ROPE_FRAME_IDS = \{([\s\S]*?)\};", appsrc) or [None, ""])[1]
    check("app.js ROPE_FRAME_IDS — 초급 18 + 중급 9 = 27종목 (기본 400ms)", all(k in rfids for k in ROPE_ART), str([k for k in ROPE_ART if k not in rfids]))
    check("core.js 중급 9종목 새 팁 9줄 (1.5중 = 무릎 굽혀 스윙 → 뛰며 …) · 옛 잘못된 팁 0 · 옛 1.5중 팁 0",
          all(v in coresrc for v in TIPS.values()) and all(v not in coresrc for v in OLD_WRONG_TIPS)
          and "한 번 뛰며 스윙" not in coresrc
          and "무릎 굽혀 스윙 → 뛰며 앞으로 넘기" in coresrc and "무릎 굽혀 스윙 → 뛰며 엇걸어 넘기" in coresrc
          and "옆 스윙 후 가볍게 앞으로 넘기" in coresrc and "옆 스윙 후 엇걸어 넘기" in coresrc,
          str([k for k, v in TIPS.items() if v not in coresrc]))
    check("tour.js VERSION 1.0.75 · '초급 18 + 중급 9 = 총 27종목 4컷 움직이는 그림 · 상급 16 큰 글씨 카드' 문구",
          "var VERSION = '1.0.75';" in toursrc and "초급 18종목" in toursrc and "중급 9종목" in toursrc and "총 27종목" in toursrc
          and "4컷 움직이는 그림" in toursrc and "상급 16종목" in toursrc and "큰 글씨 카드" in toursrc
          and "초급 18 + 중급 9 = <b>27종목</b>" in toursrc)

    # =====================================================================
    section("2. 중급 9종목 4컷 프레임 36장 — 480×480 RGBA WebP · 존재 · 잘림 0 · 최신 bytes")
    bad_files = []
    for sid in MID_IDS:
        for i in range(1, 5):
            nm = f"{sid}_{i}.webp"
            if not LIVE:
                fp = os.path.join(ROOT, "img", "ex", nm)
                if not os.path.isfile(fp) or os.path.getsize(fp) < 8000:
                    bad_files.append(nm + ":없음/작음")
                    continue
                data = open(fp, "rb").read()
            else:
                data, ct = fetch_bytes(f"img/ex/{nm}")
                if len(data) < 8000 or "webp" not in ct.lower():
                    bad_files.append(nm + f":{len(data)}B/{ct}")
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
    check("중급 36장 (9종목×4컷): 480×480 RGBA WebP · 8KB↑ · 잘림 0(알파 bbox 여백)", not bad_files, str(bad_files[:6]))
    # 거울쌍 확인 (DC: _1↔_3 · _2↔_4 / 1.5중 v75: 무릎 굽힌 스윙 컷 _1↔_3) — 좌우 반전 diff
    def load_arr(nm):
        if LIVE:
            d, _ = fetch_bytes(f"img/ex/{nm}.webp")
            return np.array(Image.open(io.BytesIO(d)).convert("RGBA"))
        return np.array(Image.open(os.path.join(ROOT, "img", "ex", nm + ".webp")).convert("RGBA"))
    def flip_diff(a, b):
        fa = a[:, ::-1].astype(np.int16)
        return int((np.abs(fa - b.astype(np.int16)).max(axis=2) > 40).sum())
    d1 = flip_diff(load_arr("rope_dc_1"), load_arr("rope_dc_3"))
    d2 = flip_diff(load_arr("rope_dc_2"), load_arr("rope_dc_4"))
    d3 = flip_diff(load_arr("rope_15so_1"), load_arr("rope_15so_3"))
    d4 = flip_diff(load_arr("rope_15sc_1"), load_arr("rope_15sc_3"))
    check("DC 손 바꿔 엇걸기 = 정확한 좌우 미러 (_1↔_3 · _2↔_4) · 1.5중 v75 무릎 굽힌 오른쪽↔왼쪽 스윙 미러 (_1↔_3)",
          max(d1, d2, d3, d4) <= 2600, f"diff>40 px: dc1↔3={d1} dc2↔4={d2} 15so1↔3={d3} 15sc1↔3={d4}")
    d_cc = flip_diff(load_arr("rope_cc_1"), load_arr("rope_cc_2"))
    check("CC _1(발밑) ↔ _2(머리 위) 는 거울이 아니라 다른 그림 (양손 위상 유지)", d_cc > 8000, f"diff={d_cc}")

    # ---- v75: 1.5중 SO·SC 4컷 수치 — 무릎 굽힌 낮은 스윙(434 · 머리 ≈107) ↔ 점프 공중(416 · 머리 71/80) ----
    def teal(a):
        x = a.astype(np.int16); r, g, b = x[..., 0], x[..., 1], x[..., 2]
        return ((b - r) > 25) & ((g - r) > 25) & (g > 80) & (b > 80)
    def pose(a):
        tm = teal(a) & (a[..., 3] > 128)
        body = (a[..., 3] > 128) & (~tm)
        ys, xs = np.where(body); ty, tx = np.where(tm)
        return dict(bottom=int(ys.max()), top=int(ys.min()),
                    rope_l=int(tx.min()), rope_r=int(tx.max()), rope_t=int(ty.min()), rope_b=int(ty.max()))
    V = {nm: pose(load_arr(nm)) for nm in (
        "rope_15so_1", "rope_15so_2", "rope_15so_3", "rope_15so_4",
        "rope_15sc_1", "rope_15sc_2", "rope_15sc_3", "rope_15sc_4",
        "rope_so_1", "rope_so_2", "rope_sc_1", "rope_sc_2")}
    crouch = ["rope_15so_1", "rope_15so_3", "rope_15sc_1", "rope_15sc_3"]
    jump = ["rope_15so_2", "rope_15so_4", "rope_15sc_2", "rope_15sc_4"]
    check("v75 1.5중: 컷1·3 (무릎 굽힌 준비) = 바닥 434 에 딛고 머리 꼭대기 107 (서서 75 보다 30px↑ 낮은 자세)",
          all(abs(V[n]["bottom"] - 434) <= 1 and 100 <= V[n]["top"] <= 114 for n in crouch),
          str({n: V[n] for n in crouch}))
    check("v75 1.5중: 컷2·4 (점프 공중) = 발바닥 416 (414~418) · 머리 꼭대기 71/80 · 로프가 발밑 U (로프 바닥 431 > 발 416)",
          all(414 <= V[n]["bottom"] <= 418 and V[n]["top"] <= 84 and V[n]["rope_b"] > V[n]["bottom"] + 8 for n in jump),
          str({n: V[n] for n in jump}))
    check("v75 1.5중: 굽힘 ↔ 점프 세로 대비 — 머리 꼭대기 차이 ≥ 25px · 발바닥 차이 18px",
          min(V[n]["top"] for n in jump) <= max(V[n]["top"] for n in crouch) - 25
          and min(V[n]["bottom"] for n in crouch) - max(V[n]["bottom"] for n in jump) == 18,
          f"crouch top={[V[n]['top'] for n in crouch]} jump top={[V[n]['top'] for n in jump]} bottom={[V[n]['bottom'] for n in jump]}")
    check("v75 1.5중: 컷1 오른쪽 옆 스윙 = 로프가 몸 오른쪽에만 (x 246~393) · 컷3 정확한 왼쪽 미러 (x 86~233)",
          V["rope_15so_1"]["rope_l"] >= 240 and V["rope_15so_1"]["rope_r"] >= 380
          and V["rope_15so_3"]["rope_l"] <= 100 and V["rope_15so_3"]["rope_r"] <= 240,
          f"so1={V['rope_15so_1']} so3={V['rope_15so_3']}")
    check("v75 1.5중: 점프 컷2·4 로프가 몸 양옆을 감싼 U (left ≤170 · right ≥310) — SO·SC 점프 컷과 같은 그림",
          all(V[n]["rope_l"] <= 170 and V[n]["rope_r"] >= 310 for n in jump), str({n: V[n] for n in jump}))
    a_s1, a_c1, a_s2, a_c2, a_so2 = load_arr("rope_15so_1"), load_arr("rope_15sc_1"), load_arr("rope_15so_2"), load_arr("rope_15sc_2"), load_arr("rope_so_2")
    diff_px = lambda a, b: int((np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2) > 40).sum())
    check("v75 1.5중: SO·SC 컷1·3 은 같은 무릎 굽힌 스윙 그림 · 컷2 는 SO(팔 펴고 O) ≠ SC(팔 X C) 로 다른 그림",
          diff_px(a_s1, a_c1) == 0 and diff_px(a_s2, a_c2) > 8000, f"c1={diff_px(a_s1, a_c1)} c2={diff_px(a_s2, a_c2)}")
    check("v75 구분: 일반 SO·SC 컷1 은 서서 434 · 머리 75 그대로 (1.5중 무릎 굽힌 107 과 32px 차이) · 점프 컷2 는 420 그대로",
          abs(V["rope_so_1"]["bottom"] - 434) <= 1 and V["rope_so_1"]["top"] <= 82
          and abs(V["rope_sc_1"]["top"] - V["rope_so_1"]["top"]) <= 2
          and abs(V["rope_so_2"]["bottom"] - 420) <= 1 and abs(V["rope_sc_2"]["bottom"] - 420) <= 1,
          str({k: V[k] for k in ("rope_so_1", "rope_sc_1", "rope_so_2", "rope_sc_2")}))
    check("v75: 1.5중 점프 컷2 는 일반 SO 점프 컷2(420) 보다 4px 높은 416 (v74 공중 프레임 4px 위로)",
          V["rope_15so_2"]["bottom"] == V["rope_so_2"]["bottom"] - 4, f"{V['rope_15so_2']['bottom']} vs {V['rope_so_2']['bottom']}")

    # =====================================================================
    section("3. 줄넘기 중급 카드 390×844 — 1.5중 SO·SC (320ms) · SO·SC (400ms) · 나머지 중급 (300/280/400) 순환 실측")
    vp390 = {"width": 390, "height": 844}
    batches = [["rope_15so", "rope_15sc"], ["rope_so", "rope_sc"], ["rope_2jung", "rope_dc", "rope_co"]]
    for bi, moves in enumerate(batches):
        tag = f"390 중급 카드 #{bi + 1}"
        ctx, pg = rope_ctx(browser, vp390, moves, len(moves))
        check_cards(tag, vp390, pg, moves)
        if bi == 0:
            pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v75-rope-390.png"))
        pg.close(); ctx.close()

    # =====================================================================
    section("4. 줄넘기 중급 카드 1280×800 (8장) — 넘침 0 · 화면 안 · 깨진 이미지 0")
    vp1280 = {"width": 1280, "height": 800}
    moves8 = ["rope_2jung", "rope_dswing", "rope_co", "rope_cc", "rope_so", "rope_sc", "rope_dc", "rope_15so"]
    ctx, pg = rope_ctx(browser, vp1280, moves8, 8)
    check_cards("1280 중급 카드", vp1280, pg, moves8, measure=False)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v75-rope-1280.png"))
    pg.close(); ctx.close()

    # =====================================================================
    section("5. 줄넘기 도감 390×844 — 그림 27(초급 18 + 중급 9) + 큰 글씨 16(상급) · 중급 9장 전부 그림 · 300ms 실측")
    ctx, pg = boot_page(browser, vp390, "rope390 catalog")
    enter_mode(pg, "rope")
    pg.click("#catOpenBtn")
    pg.wait_for_function("() => CircuitPickTest.state().cardCatalog.shown === true", timeout=6000)
    pg.wait_for_timeout(600)
    st = cat_state(pg)
    tabs = {t["diff"]: t for t in st["tabs"]}
    check("390 줄넘기 도감: 탭 4개 — 전체 43 · 초급 18 · 중급 9 · 상급 16 · 기본 전체 탭",
          len(st["tabs"]) == 4 and all(tabs[k]["n"] == v for k, v in ROPE_COUNTS.items()) and tabs["all"]["on"], str([t["text"] for t in st["tabs"]]))
    items = st["items"]
    art_items = [i for i in items if i["art"]]
    txt_items = [i for i in items if i["ropeText"]]
    check("390 줄넘기 도감: 전체 43장 = 그림 27(초급 18 + 중급 9) + 큰 글씨 16(상급 16) · 그림 없는 카드에 img 0",
          len(items) == 43 and len(art_items) == 27 and len(txt_items) == 16
          and sum(1 for i in art_items if i["tiers"] == ["🐣 초급"]) == 18
          and sum(1 for i in art_items if i["tiers"] == ["⚡ 중급"]) == 9
          and all(i["tiers"] == ["🔥 상급"] for i in txt_items)
          and all(not i["art"] and not i["frames"] for i in txt_items),
          f"art={len(art_items)} txt={len(txt_items)}")
    art_ok = all(
        [f.split("/")[-1].replace(".webp", "") for f in i["frames"]] == ROPE_ART[i["id"]] and i["fms"] == str(FMS.get(i["id"], 400))
        for i in art_items)
    check("390 줄넘기 도감: 그림 27종목 전부 EX_FRAMES 배열·data-fms 일치 (2중뛰기 300 · 더블스윙 280 · DC 300 · 나머지 400 · 느린 700/빠른 240)",
          art_ok and next(i for i in art_items if i["id"] == "rope_2jung")["fms"] == "300"
          and next(i for i in art_items if i["id"] == "rope_dswing")["fms"] == "280"
          and next(i for i in art_items if i["id"] == "rope_dc")["fms"] == "300"
          and next(i for i in art_items if i["id"] == "rope_co")["fms"] == "400"
          and next(i for i in art_items if i["id"] == "rope_slow")["fms"] == "700"
          and next(i for i in art_items if i["id"] == "rope_fast")["fms"] == "240"
          and next(i for i in art_items if i["id"] == "rope_15so")["fms"] == "320"
          and next(i for i in art_items if i["id"] == "rope_15sc")["fms"] == "320"
          and next(i for i in art_items if i["id"] == "rope_so")["fms"] == "400"
          and next(i for i in art_items if i["id"] == "rope_sc")["fms"] == "400",
          str([(i["id"], i["fms"]) for i in art_items if i["id"] in MID_IDS]))
    j2 = next(i for i in art_items if i["id"] == "rope_2jung")
    check("390 줄넘기 도감: 2중뛰기 = 그림 카드(더 이상 큰 글씨 아님) · 팁 '높이 뛰어 한 번에 두 바퀴' · BOSS 배지",
          bool(j2["art"]) and not j2["ropeText"] and j2["tip"] == TIPS["rope_2jung"] and j2["boss"], str({k: j2[k] for k in ("art", "ropeText", "tip", "boss")}))
    ov = pg.evaluate("() => ({ broken: Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length, ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth) })")
    check("390 줄넘기 도감: 깨진 이미지 0 · 가로 넘침 0 · 2열", ov["broken"] == 0 and ov["ox"] <= 1 and st["gridCols"] == 2, str(ov))
    # 중급 탭 → 9장 모두 그림 · 실측 300ms (2중뛰기)
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='intermediate']")
    pg.wait_for_timeout(500)
    st = cat_state(pg)
    mid_items = st["items"]
    check("390 줄넘기 도감 중급 탭: 9장 모두 그림 카드(4컷, 더블스윙 8컷) · 큰 글씨 0 · '2중뛰기' · '1.5중 SC' 포함 · 제목 '… · 중급 (9)'",
          st["diff"] == "intermediate" and st["itemCount"] == 9 and all(i["art"] and not i["ropeText"] for i in mid_items)
          and sorted(i["id"] for i in mid_items) == sorted(MID_IDS) and "중급" in st["title"] and "(9)" in st["title"],
          f"n={st['itemCount']} {st['title']}")
    check("390 줄넘기 도감 중급 탭: 9장 팁이 새 공식 문구 · 그림 480×480 로드",
          all(i["tip"] == TIPS[i["id"]] for i in mid_items) and all(i["loaded"] and i["nw"] == 480 for i in mid_items if i["vis"]),
          str([(i["id"], i["tip"]) for i in mid_items if i["tip"] != TIPS[i["id"]]]))
    pg.evaluate("() => { const im = document.querySelector('#cpCatGrid [data-cat-id=\"rope_2jung\"] img.cp-cat-img'); if (im) im.setAttribute('data-probe', '1'); }")
    anim = pg.evaluate("""() => new Promise(resolve => {
      const img = document.querySelector('#cpCatGrid img[data-probe="1"]'); const res = { fms: img ? (img.getAttribute('data-fms') || '') : '', srcs: [], times: [] };
      if (!img) return resolve(res);
      let last = img.getAttribute('src'); res.srcs.push(last.split('/').pop()); res.times.push(performance.now());
      const obs = new MutationObserver(() => { const s = img.getAttribute('src'); if (s !== last) { last = s; res.srcs.push(s.split('/').pop()); res.times.push(performance.now()); } });
      obs.observe(img, { attributes: true, attributeFilter: ['src'] });
      setTimeout(() => { obs.disconnect(); resolve(res); }, 1700);
    })""")
    diffs = [anim["times"][i + 1] - anim["times"][i] for i in range(1, len(anim["times"]) - 1)]
    per = sum(diffs) / len(diffs) if diffs else 0
    check("390 줄넘기 도감: 2중뛰기(중급) 애니메이션 실측 ≈300ms (±70) · 4컷 순환 · data-fms 300",
          anim["fms"] == "300" and len(anim["srcs"]) >= 4 and 230 <= per <= 370
          and set(anim["srcs"]) <= {"rope_2jung_1.webp", "rope_2jung_2.webp", "rope_2jung_3.webp", "rope_2jung_4.webp"},
          f"fms={anim['fms']} per={per:.1f} srcs={anim['srcs'][:6]}")
    # v75: 1.5중 SO 도감 실측 320ms (중급 탭)
    pg.evaluate("""() => { const it = document.querySelector('#cpCatGrid [data-cat-id=\"rope_15so\"]'); if (it) it.scrollIntoView({block: 'center'}); }""")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const im = document.querySelector('#cpCatGrid [data-cat-id=\"rope_15so\"] img.cp-cat-img'); if (im) im.setAttribute('data-probe2', '1'); }")
    anim15 = pg.evaluate("""() => new Promise(resolve => {
      const img = document.querySelector('#cpCatGrid img[data-probe2="1"]'); const res = { fms: img ? (img.getAttribute('data-fms') || '') : '', srcs: [], times: [] };
      if (!img) return resolve(res);
      let last = img.getAttribute('src'); res.srcs.push(last.split('/').pop()); res.times.push(performance.now());
      const obs = new MutationObserver(() => { const s = img.getAttribute('src'); if (s !== last) { last = s; res.srcs.push(s.split('/').pop()); res.times.push(performance.now()); } });
      obs.observe(img, { attributes: true, attributeFilter: ['src'] });
      setTimeout(() => { obs.disconnect(); resolve(res); }, 2000);
    })""")
    diffs15 = [anim15["times"][i + 1] - anim15["times"][i] for i in range(1, len(anim15["times"]) - 1)]
    per15 = sum(diffs15) / len(diffs15) if diffs15 else 0
    check("390 줄넘기 도감: 1.5중 SO(중급) 애니메이션 실측 ≈320ms (±70) · 4컷 순환 · data-fms 320",
          anim15["fms"] == "320" and len(anim15["srcs"]) >= 4 and 250 <= per15 <= 390
          and set(anim15["srcs"]) <= {"rope_15so_1.webp", "rope_15so_2.webp", "rope_15so_3.webp", "rope_15so_4.webp"},
          f"fms={anim15['fms']} per={per15:.1f} srcs={anim15['srcs'][:6]}")
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v75-catalog-rope-390.png"))
    # 크게 보기 (중급 그림 카드)
    pg.click("#cpCatGrid .cp-cat-item[data-cat-id='rope_2jung']")
    pg.wait_for_timeout(500)
    st = cat_state(pg)
    it = st["items"][0] if st["items"] else {}
    check("390 줄넘기 도감: 중급 그림 카드 콕 → 크게 보기 (제목 '📋 2중뛰기' · 4컷 그림 · ← 목록)",
          st["detailId"] == "rope_2jung" and st["itemCount"] == 1 and st["backShown"] and "2중뛰기" in st["title"]
          and bool(it.get("art")) and len(it.get("frames", [])) == 4 and it.get("tip") == TIPS["rope_2jung"],
          str({k: st[k] for k in ("detailId", "itemCount", "backShown", "title")}))
    pg.click("#cpCatBack"); pg.wait_for_timeout(300)
    # 상급 탭 → 16장 큰 글씨 그대로
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='advanced']"); pg.wait_for_timeout(400)
    st = cat_state(pg)
    check("390 줄넘기 도감 상급 탭: 16장 모두 큰 글씨 카드(.rope-text) 그대로 · '토드' · '엘리펀트토드' 포함",
          st["diff"] == "advanced" and st["itemCount"] == 16 and all(i["ropeText"] and not i["art"] for i in st["items"])
          and any(i["id"] == "rope_toad" for i in st["items"]) and any(i["id"] == "rope_elephant" for i in st["items"]),
          str([i["name"] for i in st["items"]]))
    # 초급 탭 → 18장 그림 그대로
    pg.click("#cpCatTabs .cp-cat-tab[data-cat-diff='beginner']"); pg.wait_for_timeout(400)
    st = cat_state(pg)
    check("390 줄넘기 도감 초급 탭: 18장 모두 그림 4컷 그대로",
          st["diff"] == "beginner" and st["itemCount"] == 18 and all(i["art"] and len(i["frames"]) == 4 for i in st["items"]))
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
    section("6. 줄넘기 도감 1280×800 (4열) · 360×800 (2열) — 그림 27 + 큰 글씨 16 · 넘침 0")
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
        check(f"{tag} 줄넘기 도감: 43장 = 그림 27 + 큰 글씨 16 · {cols}열 · 카드 화면 안 · 넘침 0 · 깨진 이미지 0",
              st["itemCount"] == 43 and art_n == 27 and txt_n == 16 and st["gridCols"] == cols
              and cr and cr["l"] >= 0 and cr["t"] >= 0 and cr["r"] <= vp["width"] and cr["b"] <= vp["height"]
              and st["docOverflowX"] <= 1 and st["gridOverflowX"] <= 1
              and pg.evaluate("() => Array.from(document.querySelectorAll('#cpCatalog img')).filter(i => i.complete && i.naturalWidth === 0).length") == 0,
              f"art={art_n} txt={txt_n} cols={st['gridCols']} cr={cr} ox={st['docOverflowX']}")
        pg.close(); ctx.close()

    # =====================================================================
    section("7. 📖 튜토리얼 390×844 — 줄넘기 과정 7단계 · '초급 18 · 중급 9 = 총 27종목 4컷 움직이는 그림 · 상급 16 큰 글씨' 문구")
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
    check("튜토리얼 선택 창: 6개 과정 · 줄넘기 설명에 '27종목 4컷 그림' 문구",
          len(tiles) == 6 and any(t.startswith("rope|") and "27종목" in t and "4컷 그림" in t for t in tiles), str(tiles)[:260])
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
    check("튜토리얼 난이도 단계: '초급 18종목 · 중급 9종목 = 총 27종목' + '4컷 움직이는 그림' + '상급 16종목' + '큰 글씨 카드'",
          all(w in t_diff for w in ("초급 18종목", "중급 9종목", "총 27종목", "4컷 움직이는 그림", "상급 16종목", "큰 글씨 카드")), t_diff[:240])
    check("튜토리얼 전체 보기 단계: 초급·중급 27종목은 움직이는 4컷 그림 · 상급은 큰 글씨 카드",
          "전체 보기" in t_cat and "27종목" in t_cat and "4컷 그림" in t_cat and "큰 글씨 카드" in t_cat, t_cat[:240])
    endst = pg.evaluate("() => ({ active: CircuitPickTour.isActive(), quiet: CircuitPickTour.quiet(), view: CircuitPickTest.state().view, done: localStorage.getItem('cp_tour_done') })")
    check("튜토리얼 완료 → 종료 · quiet 꺼짐 · 홈 복귀 · cp_tour_done=1",
          (not endst["active"]) and (not endst["quiet"]) and endst["view"] == "home" and endst["done"] == "1", str(endst))
    pg.close(); ctx.close()

    # =====================================================================
    section("8. SW 등록·캐시 circuitpick-v75 · 패치 배지 · 콘솔 오류 0")
    ctx, pg = boot_page(browser, vp1280, "sw")
    pg.wait_for_timeout(300)
    check("패치 배지 Patch 1.0.75", "Patch 1.0.75" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return { ok: false, why: 'no sw' };
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return { ok: false, why: 'ready timeout' };
        const keys = await caches.keys();
        let hit = null;
        for (const k of keys) { if (k === 'circuitpick-v75') hit = k; }
        let urls = [];
        if (hit) { const c = await caches.open(hit); const reqs = await c.keys(); urls = reqs.map(r => r.url); }
        const need = ['js/app.js?v=75', 'tour.js?v=75', 'js/core.js?v=75', 'img/ex/rope_15so_1.webp', 'img/ex/rope_15so_2.webp', 'img/ex/rope_15sc_1.webp', 'img/ex/rope_15sc_2.webp', 'img/ex/rope_15sc_3.webp'];
        return { ok: true, active: !!reg.active, keys: keys, hit: hit, hasOld: keys.indexOf('circuitpick-v74') >= 0,
                 total: urls.length, missing: need.filter(n => !urls.some(u => u.indexOf(n.replace('?', '%3F').replace('=', '%3D')) >= 0 || u.indexOf(n) >= 0)) };
      } catch (e) { return { ok: false, why: String(e) }; }
    }""")
    check("SW 등록·활성 · 캐시 circuitpick-v75 적재 (app.js?v=75 · tour.js?v=75 · 1.5중 새 그림 포함) · 옛 v74 캐시 없음",
          swreg.get("ok") and swreg.get("active") and swreg.get("hit") == CACHE_NAME and not swreg.get("hasOld")
          and swreg.get("total", 0) >= 250 and not swreg.get("missing"),
          str(swreg)[:400])
    pg.close(); ctx.close()

    check("콘솔/JS 오류 0", len(CONSOLE) == 0, str(CONSOLE[:5]))

    # =====================================================================
    failed = [r for r in results if not r[1]]
    print("\n" + "=" * 74)
    print(f"v75 검증: {len(results) - len(failed)} / {len(results)} 통과" + (f"  (실패 {len(failed)})" if failed else "  — 전부 통과!"))
    for n, _, d in failed[:30]:
        print("  ✗", n, "|", d[:300])
    print("=" * 74)
    if httpd:
        httpd.shutdown()
    sys.exit(0 if not failed else 1)
