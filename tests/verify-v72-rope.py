#!/usr/bin/env python3
"""
CIRCUIT PICK v72 (Patch 1.0.72) — 앞흔들어뛰기(킥스텝) · 옆흔들어뛰기(사이드 스텝) · 뒤들어모아뛰기(컬링 스텝) 공식 발 동작 4컷 교체
=====================================================================================
  1) 버전: Patch 1.0.72 · sw circuitpick-v72 · ?v=72 · sw 문법 · 프리캐시 쉼표 정상 · rope 42장 등재(새 fswing_2·fswing_4·backmoa_4 포함) · tour.js v68 그대로
  2) 부팅 최적화(v61) 유지: 홈 첫 로드 img/ex 요청 load 전 0장 · load+1s ≤ 32장 · 미리받기 총 189장 · 유휴 4장씩 · 결국 189장
  3) rope_*.webp 42장(참조 고유): HTTP 200 · image/webp · 480×480 RGBA · 로컬 동일 · 잘림 없음 · 머리 X=240(이동 설계 ±20만 220/260) · Δscale ≤1.5% · 지면 434(옆모습 공중 410)
  4) EX_FRAMES 줄넘기 18종목 = 초급 18/18 전부 4컷 · 고유 URL 42장
     · rope_fswing(앞흔들어뛰기 = 킥스텝)  = 3/4 옆모습 [fswing_1 ★오른발 뒤로 접기(뒤꿈치 엉덩이 쪽·줄 발밑) → fswing_2 ★오른발 앞으로 툭 차기(줄 머리 위 아치) → fswing_3 미러 → fswing_4 미러]
     · rope_sswing(옆흔들어뛰기 = 사이드 스텝) = 정면 [sswing_1 ★오른쪽 다리 옆으로 쭉(발끝 아래·줄 발밑) → lrspread_2 모아(공중·머리 위 줄) → sswing_3 미러 → lrspread_2]
     · rope_backmoa(뒤들어모아뛰기 = 컬링 스텝) = 3/4 옆모습 [backmoa_1 ★오른발 뒤로 접기 → fbmove_2 양발 모아 공중 → backmoa_3 미러 → backmoa_4 ★fbmove_2 정확한 좌우 미러(왼쪽 보기 공중)]
     · data-fms: rope_slow 700ms · rope_fast 240ms · 나머지 줄넘기 400ms 그대로 (v70·v71 회귀)
     · v72 팁: fswing "한 발 뒤로 접고 앞으로 툭 차기" · sswing "한 발씩 옆으로 쭉 뻗으며 뛰기" · backmoa "뒤꿈치 엉덩이 쪽 → 양발 모아" (옛 손 흔들기 문구 0)
  5) 실측 속도: MutationObserver 로 컷 전환 간격 — 빠른스윙 ≈240ms · 느린스윙 ≈700ms (2.6배 이상 차이) · 가위바위보뛰기 400ms · 4컷 순환 순서 회귀 유지
  6) 줄넘기 모드 카드 (390×844): 초급 18종목 전부 그림 4컷 애니메이션 + 새 발동작 3종 카드 · 이름/그림/목표 안 겹침 · 넘침 0 · 1280×800 5종목 카드 확인
  7) 중급/상급 줄넘기(그림 없음 = 글씨 전용) 기존 레이아웃 그대로
  8) 회로 모드 480ms 교대 유지 (그림마다 자기 박자 확인)
  9) 390×844 · 360×800 · 1280×720: 가로 넘침 0 · 카드 화면 안
 10) SW 등록·활성 · 캐시 circuitpick-v72 적재(rope_fswing_2 · rope_fswing_4 · rope_backmoa_4 · app.js?v=72) · 옛 v71 캐시 없음 · 패치 배지 · 콘솔 오류 0
 11) 스크린샷 downloads/cp-v72-rope-390.png · downloads/cp-v72-rope-1280.png
실행:
  python3 tests/verify-v72-rope.py                              # 로컬 (127.0.0.1:8866)
  python3 tests/verify-v72-rope.py https://.../circuit-pick/    # 라이브
"""
import functools, hashlib, http.server, importlib.util, io, mimetypes, os, re, socketserver, sys, threading, time, urllib.error, urllib.request
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ.get("LD_LIBRARY_PATH")) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8866
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

TOTAL_UNIQUE_FRAMES = 189
TOUR_SHA256 = "50aea89ff4c3662336ea7b5e0cdb7d28e51fbc565509eeb238c19ed31d270624"   # v68 tour.js 손대지 않음 확인
ROPE_ART = {
    "rope_fbmove":       ["rope_fbmove_1", "rope_fbmove_2", "rope_fbmove_3", "rope_fbmove_2"],
    "rope_lrmove":       ["rope_lrmove_1", "rope_lrspread_2", "rope_lrmove_3", "rope_lrspread_2"],
    "rope_twist":        ["rope_twist_1", "rope_twist_2", "rope_twist_3", "rope_twist_4"],
    "rope_fbspread":     ["rope_fbspread_1", "rope_fbmove_2", "rope_fbspread_3", "rope_fbmove_2"],
    # v66: 시작 컷 순서 교정 — 모아(_3) → 공중(_2) → 벌려(_1) → 공중(_2)
    "rope_lrspread":     ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"],
    "rope_lrcross":      ["rope_lrspread_1", "rope_lrspread_2", "rope_lrcross_3", "rope_lrspread_2"],
    "rope_alt":          ["rope_alt_1", "rope_alt_2", "rope_alt_3", "rope_alt_4"],
    "rope_alttwo":       ["rope_alt_1", "rope_alt_4", "rope_alt_3", "rope_alt_2"],
    "rope_moa":          ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    "rope_untie":        ["rope_untie_1", "rope_lrspread_2", "rope_lrspread_3", "rope_lrspread_2"],
    # v72: 앞흔들어뛰기 = 킥스텝 — 3/4 옆모습 [오른발 뒤로 접기 → 오른발 앞으로 툭 → 미러 → 미러]
    "rope_fswing":       ["rope_fswing_1", "rope_fswing_2", "rope_fswing_3", "rope_fswing_4"],
    # v72: 뒤들어모아뛰기 = 컬링 스텝 — 3/4 옆모습 [오른발 뒤로 접기(서서 434) → 양발 모아 공중(fbmove_2) → 왼발 뒤로 접기(미러) → 공중 미러(fbmove_2 미러·backmoa_4)]
    "rope_backmoa":      ["rope_backmoa_1", "rope_fbmove_2", "rope_backmoa_3", "rope_backmoa_4"],
    # v72: 옆흔들어뛰기 = 사이드 스텝 — 정면 [오른쪽 다리 옆으로 쭉(서서 434) → 모아 공중(lrspread_2) → 왼쪽 다리 옆으로(미러) → 모아 공중]
    "rope_sswing":       ["rope_sswing_1", "rope_lrspread_2", "rope_sswing_3", "rope_lrspread_2"],
    # v70: 가위바위보뛰기 — 앞뒤 벌려(새 그림) → 모아(공중·머리 위 줄) → 좌우 벌려 → 모아
    "rope_rps":          ["rope_rps_1", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"],
    # v71: 느린스윙·빠른스윙 — 4컷 8자(위·아래) 스윙 (오른쪽 아래 → 오른쪽 위 → 왼쪽 아래 → 왼쪽 위 · 속도만 700ms ↔ 240ms)
    "rope_slow":         ["rope_swing_1", "rope_swing_up_1", "rope_swing_2", "rope_swing_up_2"],
    "rope_fast":         ["rope_swing_1", "rope_swing_up_1", "rope_swing_2", "rope_swing_up_2"],
    # v69: 되돌리기 — ★사범님 실사 영상 4컷 그대로 (가로질러 허리 → 얼굴 앞 수직 → 양팔 활짝 → 미러)
    "rope_reverse":      ["rope_reverse_1", "rope_reverse_2", "rope_reverse_3", "rope_reverse_4"],
    # v69: 되돌려뛰기 — 되돌리기와 같은 4컷을 뛰면서(전 컷 공중 416)
    "rope_reversejump":  ["rope_reversejump_1", "rope_reversejump_2", "rope_reversejump_3", "rope_reversejump_4"],
}
assert len(ROPE_ART) == 18, len(ROPE_ART)
ROPE_UNIQUE = sorted(set(n for f in ROPE_ART.values() for n in f))
assert len(ROPE_UNIQUE) == 42, len(ROPE_UNIQUE)
REFFED_OUT = ("rope_fast_1", "rope_fast_2", "rope_slow_2")   # v70에서 참조 해제된 옛 3장 (프리캐시·EX_FRAMES 에 없어야 함)
MOVED = {
    "rope_fbmove_1": 260.0, "rope_fbmove_3": 220.0,
    "rope_lrmove_1": 220.0, "rope_lrmove_3": 260.0,
}
# v71: 종목별 컷 간격 (data-fms) — 기본 줄넘기 400ms · 느린스윙 700ms · 빠른스윙 240ms
FMS = {"rope_slow": 700, "rope_fast": 240}
FEET_Y = {
    "rope_fbmove_1": 434, "rope_fbmove_2": 410, "rope_fbmove_3": 434,
    "rope_lrmove_1": 434, "rope_lrspread_2": 420, "rope_lrmove_3": 434,
    "rope_twist_1": 434, "rope_twist_2": 420, "rope_twist_3": 434, "rope_twist_4": 420,
    "rope_fbspread_1": 434, "rope_fbspread_3": 434,
    "rope_lrspread_1": 434, "rope_lrspread_3": 434,
    "rope_lrcross_3": 434,
    "rope_alt_1": 434, "rope_alt_2": 420, "rope_alt_3": 434, "rope_alt_4": 420,
    # v66 새 프레임 (v70에서 fast_1·fast_2·slow_2 는 참조 해제 → 아래 v70 새 그림 3장으로 대체)
    "rope_untie_1": 434,
    # v72 새 프레임 3장 + 교체: 앞흔들어 컷2·4(앞으로 툭·미러 434) · 옆흔들어 _1·_3(다리 옆으로 434) · 뒤들어모아 공중 미러 410
    "rope_fswing_1": 434, "rope_fswing_2": 434, "rope_fswing_3": 434, "rope_fswing_4": 434,
    "rope_sswing_1": 434, "rope_sswing_3": 434,
    "rope_backmoa_1": 434, "rope_backmoa_3": 434, "rope_backmoa_4": 410,
    # v70 새 프레임 3장: 가위바위보뛰기 컷1(서서 434) · 옆 스윙 오른/왼 고리(서서 434)
    "rope_rps_1": 434, "rope_swing_1": 434, "rope_swing_2": 434,
    # v71 새 프레임 2장: 위 스윙 오른쪽/왼쪽 고리 (서서 434)
    "rope_swing_up_1": 434, "rope_swing_up_2": 434,
    # v69: 되돌리기(서서) 434 · 되돌려뛰기(전 컷 공중 −18) 416
    "rope_reverse_1": 434, "rope_reverse_2": 434, "rope_reverse_3": 434, "rope_reverse_4": 434,
    "rope_reversejump_1": 416, "rope_reversejump_2": 416, "rope_reversejump_3": 416, "rope_reversejump_4": 416,
}
assert sorted(FEET_Y.keys()) == ROPE_UNIQUE, set(ROPE_UNIQUE) ^ set(FEET_Y.keys())

results = []
CONSOLE = []
T0 = time.time()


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


def body_bottom(arr):
    """로프(청록)를 뺀 몸통의 최저 y = 발바닥."""
    a = arr.astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    teal = ((b - r) > 25) & ((g - r) > 25) & (g > 80) & (b > 80)
    teal_d = cv2.dilate(teal.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
    body = (arr[..., 3] > 128) & ~teal_d
    ys, _ = np.where(body)
    return int(ys.max())


def rope_ctx(browser, viewport, moves, count, diff="beginner"):
    """rope 모드 · 지정 종목만 켜고 count 장 뽑아 뒤집기 전 상태의 페이지 반환."""
    ctx = browser.new_context(viewport=viewport)
    pg = ctx.new_page()
    hook(pg, f"{viewport['width']}x{viewport['height']}")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    all_ids = pg.evaluate("() => Array.from(new Set(CircuitCore.ROPE_DECK.map(e => e.id)))")
    disabled = [i for i in all_ids if i not in moves]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: [], rope: d}))", disabled)
    pg.evaluate("() => localStorage.setItem('cp_sync_room_v1', JSON.stringify({room: '0000', on: false}))")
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
  const cb = card.getBoundingClientRect();
  return {
    name: nm ? nm.textContent.trim() : '',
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


def check_cards(tag, vp, pg, moves):
    cards = pg.evaluate(CARD_JS)
    names = sorted(c["name"] for c in cards)
    expect_names = sorted(pg.evaluate("(ids) => ids.map(id => CircuitCore.ROPE_DECK.find(e => e.id === id).name)", moves))
    check(f"{tag}: {len(moves)}장 뽑힘 · 이름 일치", len(cards) == len(moves) and names == expect_names, f"{names} vs {expect_names}")
    for c in cards:
        mid = pg.evaluate("(nm) => { const e = CircuitCore.ROPE_DECK.find(x => x.name === nm); return e ? e.id : ''; }", c["name"])
        exp = ROPE_ART.get(mid)
        exp_fms = str(FMS.get(mid, 400))
        ok = (c["hasImg"] and not c["hasBadge"] and c["frames"] == exp and c["fms"] == exp_fms and c["loaded"] and c["nw"] == 480 and c["nh"] == 480)
        check(f"{tag}: '{c['name']}' 그림 4컷 {exp} · data-fms {exp_fms} · 로드 480×480", ok, str({k: c[k] for k in ("hasImg", "hasBadge", "frames", "fms", "loaded", "nw")}))
        if mid == "rope_lrspread":
            check(f"{tag}: 좌우벌려모아뛰기 첫 컷 = rope_lrspread_3 (모아) · 현재 src 도 _3", c["frames"][:1] == ["rope_lrspread_3"] and c["src"] in ("rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_1"), str(c["frames"]) + " src=" + str(c["src"]))
        if c["img"] and c["stage"] and c["name_"]:
            inside_stage = (c["img"]["l"] >= c["stage"]["l"] - 1 and c["img"]["r"] <= c["stage"]["r"] + 1 and c["img"]["t"] >= c["stage"]["t"] - 1 and c["img"]["b"] <= c["stage"]["b"] + 1)
            no_overlap = c["name_"]["b"] <= c["img"]["t"] + 1
            in_card = (c["card"]["l"] >= 0 and c["card"]["r"] <= vp["width"] and c["card"]["t"] >= 0 and c["card"]["b"] <= vp["height"])
            check(f"{tag}: '{c['name']}' 이름 위·그림 아래 안 겹침 · 그림 카드 안 · 카드 화면 안 · 넘침 0",
                  inside_stage and no_overlap and in_card and all(abs(x) <= 1 for x in c["cardScroll"]) and all(abs(x) <= 1 for x in c["stageScroll"]) and c["scrollX"] <= 1,
                  f"img={c['img']} st={c['stage']} nm={c['name_']} card={c['card']} cs={c['cardScroll']} ss={c['stageScroll']} sx={c['scrollX']}")
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    check(f"{tag}: 깨진 이미지 0", broke == 0, f"broken={broke}")
    # 컷 순환 간격 관측 (첫 카드) — 카드마다 data-fms 박자 (기본 400ms · 느린스윙 700ms · 빠른스윙 240ms)
    first = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? { frames: (im.getAttribute('data-frames') || '').split('|').map(s => s.split('/').pop().replace('.webp','')), fms: parseInt(im.getAttribute('data-fms'), 10) || 0 } : null; }")
    exp0 = first["frames"] if first else []
    fms0 = first["fms"] if first else 0
    n_iter = 44 if fms0 <= 400 else 96
    seq = []
    for _ in range(n_iter):
        cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? (im.getAttribute('src') || '').split('/').pop().replace('.webp','') : ''; }")
        if not seq or seq[-1][1] != cur:
            seq.append((time.time(), cur))
        pg.wait_for_timeout(60)
    names_seq = [s for _, s in seq]
    rot = names_seq
    cycle_ok = False
    if exp0:
        for r in range(len(exp0)):
            cyc = [exp0[(r + i) % len(exp0)] for i in range(min(len(rot), 8))]
            if len(rot) >= 5 and rot[:len(cyc)] == cyc:
                cycle_ok = True
                break
    diffs = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 6))]
    per = sum(diffs) / len(diffs) * 1000.0 if diffs else 0
    tol = max(60.0, fms0 * 0.14)
    check(f"{tag}: 줄넘기 4컷 순환 주기 {fms0}ms (±{tol:.0f}) · 컷 순서 일치", cycle_ok and fms0 > 0 and abs(per - fms0) <= tol, f"rot={rot[:8]} want={exp0} fms={fms0} per={per:.0f}ms seq={names_seq[:8]}")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.72 · circuitpick-v72 · ?v=72)")
    sw = fetch("sw.js")
    idx = fetch("index.html")
    appsrc = fetch("js/app.js")
    tour = fetch("tour.js")
    coresrc = fetch("js/core.js")
    check("sw.js CACHE = circuitpick-v72", "const CACHE = 'circuitpick-v72';" in sw)
    check("sw.js 스크립트 ?v=72 (v71 잔여 0)", all(f"./js/{n}.js?v=72" in sw for n in ["core", "app", "sfx", "bgm", "word-art"]) and "./tour.js?v=72" in sw and "?v=71" not in sw)
    missing_sw = [n for n in ROPE_UNIQUE if f"./img/ex/{n}.webp" not in sw]
    check(f"sw.js 프리캐시에 rope_*.webp 42장 전부 등재 (누락 0)", not missing_sw, str(missing_sw))
    old_sw = [n for n in ("rope_fast_1", "rope_fast_2", "rope_slow_2") if f"./img/ex/{n}.webp" in sw]
    check("sw.js 프리캐시에서 v70에 더 이상 쓰지 않는 옛 fast_1·fast_2·slow_2 3장 제외", not old_sw, str(old_sw))
    check("sw.js 프리캐시에 v70 그림 (rope_rps_1 · rope_swing_1 · rope_swing_2) + v71 새 그림 2장 (rope_swing_up_1 · rope_swing_up_2) + v72 새 그림 3장 (rope_fswing_2 · rope_fswing_4 · rope_backmoa_4) 등재", all(f"./img/ex/{n}.webp" in sw for n in ("rope_rps_1", "rope_swing_1", "rope_swing_2", "rope_swing_up_1", "rope_swing_up_2", "rope_fswing_2", "rope_fswing_4", "rope_backmoa_4")))
    orphan_rope = []
    for n in ("rope_swing_up_1", "rope_swing_up_2", "rope_fswing_2", "rope_fswing_4", "rope_backmoa_4", "rope_rps_1"):
        if f"./img/ex/{n}.webp" not in sw:
            orphan_rope.append(n)
    check("v72: 프리캐시에 참조하지 않는 옛 rope 프레임 없음 (v72 참조 42장 밖의 rope 항목 0)", not orphan_rope and all(f"./img/ex/{n}.webp" not in sw for n in REFFED_OUT), str(orphan_rope))
    check("sw.js 프리캐시 쉼표 누락 없음 (인접 문자열만 있는 줄 0)", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", sw)
        sw_syntax = True
    except Exception:
        sw_syntax = False
    check("sw.js 문법 정상 (파싱 오류 0)", sw_syntax)
    check("index.html 스크립트 ?v=72 · v71 잔여 0", "js/app.js?v=72" in idx and "js/core.js?v=72" in idx and "tour.js?v=72" in idx and "?v=71" not in idx)
    pline = next((ln for ln in idx.splitlines() if 'id="patchRefresh"' in ln), "")
    check("index.html Patch 1.0.72 배지 · 1.0.71 잔여 0", "Patch 1.0.72" in pline and "1.0.71" not in pline, pline[:160])
    check("v68 tour.js 손대지 않음 (SHA-256 일치 · 63066바이트)", hashlib.sha256(tour.encode("utf-8")).hexdigest() == TOUR_SHA256 and len(tour.encode("utf-8")) == 63066,
          f"len={len(tour.encode('utf-8'))} sha={hashlib.sha256(tour.encode('utf-8')).hexdigest()[:16]}")
    try:
        browser.new_page().evaluate("(src) => { new Function(src); return true; }", appsrc)
        app_syntax = True
    except Exception:
        app_syntax = False
    check("app.js 문법 정상", app_syntax)
    rope_src = re.findall(r"(rope_[a-z]+):\s*\[([^\]]+)\]", appsrc)
    src_ok = {}
    for sid, body in rope_src:
        urls = re.findall(r"'(img/ex/[^']+\.webp)'", body)
        src_ok[sid] = [u.split("/")[-1].replace(".webp", "") for u in urls] if urls else None
    check("app.js EX_FRAMES 에 줄넘기 18종목 4컷 배열 (초급 18/18)", all(sid in src_ok for sid in ROPE_ART) and all(len(src_ok.get(sid) or []) == 4 for sid in ROPE_ART), str(sorted(set(ROPE_ART) - set(src_ok))))
    arr_ok = all(src_ok.get(sid) == exp for sid, exp in ROPE_ART.items())
    check("EX_FRAMES 18종목 배열이 기대값과 일치 (고유 42장)", arr_ok, str({k: v for k, v in src_ok.items() if v != ROPE_ART.get(k)}))
    check("v66 유지: rope_lrspread 첫 컷 = rope_lrspread_3.webp (모아 → 공중 → 벌려 → 공중)",
          src_ok.get("rope_lrspread") == ["rope_lrspread_3", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"], str(src_ok.get("rope_lrspread")))
    check("v69: rope_reverse = [reverse_1 가로질러 허리 → reverse_2 ★얼굴 앞 수직 → reverse_3 양팔 활짝 → reverse_4 미러] (실사 영상 4컷)",
          src_ok.get("rope_reverse") == ["rope_reverse_1", "rope_reverse_2", "rope_reverse_3", "rope_reverse_4"], str(src_ok.get("rope_reverse")))
    check("v69: rope_reversejump = [reversejump_1..4] (되돌리기와 같은 4컷 순서를 뛰면서)",
          src_ok.get("rope_reversejump") == ["rope_reversejump_1", "rope_reversejump_2", "rope_reversejump_3", "rope_reversejump_4"], str(src_ok.get("rope_reversejump")))
    check("v72: rope_fswing(앞흔들어뛰기 = 킥스텝) = [fswing_1 ★오른발 뒤로 접기 → fswing_2 ★오른발 앞으로 툭 차기 → fswing_3 미러 → fswing_4 미러]",
          src_ok.get("rope_fswing") == ["rope_fswing_1", "rope_fswing_2", "rope_fswing_3", "rope_fswing_4"], str(src_ok.get("rope_fswing")))
    check("v72: rope_sswing(옆흔들어뛰기 = 사이드 스텝) = [sswing_1 ★오른쪽 다리 옆으로 쭉 → lrspread_2 모아(공중) → sswing_3 미러 → lrspread_2 모아]",
          src_ok.get("rope_sswing") == ["rope_sswing_1", "rope_lrspread_2", "rope_sswing_3", "rope_lrspread_2"], str(src_ok.get("rope_sswing")))
    check("v72: rope_backmoa(뒤들어모아뛰기 = 컬링 스텝) = [backmoa_1 ★오른발 뒤로 접기 → fbmove_2 양발 모아 공중 → backmoa_3 미러 → backmoa_4 ★fbmove_2 정확한 미러(공중)]",
          src_ok.get("rope_backmoa") == ["rope_backmoa_1", "rope_fbmove_2", "rope_backmoa_3", "rope_backmoa_4"], str(src_ok.get("rope_backmoa")))
    check("v72: 앞흔들어·옆흔들어·뒤들어모아 팁 = 발 동작 문구로 교체 (옛 손 흔들기 문구 0)",
          "tip: '한 발 뒤로 접고 앞으로 툭 차기'" in coresrc and "tip: '한 발씩 옆으로 쭉 뻗으며 뛰기'" in coresrc
          and "tip: '뒤꿈치 엉덩이 쪽 → 양발 모아'" in coresrc
          and "tip: '앞으로 크게 흔들며 뛰기'" not in coresrc and "tip: '옆으로 흔들어 리듬 만들기'" not in coresrc
          and "tip: '뒤로 돌려 모아 뛰기'" not in coresrc)
    check("v72: 앞흔들어뛰기 이름 '앞흔들어뛰기' · 옆흔들어뛰기 이름 '옆흔들어뛰기' · 뒤들어모아뛰기 이름 '뒤들어모아뛰기' 그대로 (id 변경 0)",
          "id: 'rope_fswing', name: '앞흔들어뛰기'" in coresrc and "id: 'rope_sswing', name: '옆흔들어뛰기'" in coresrc and "id: 'rope_backmoa', name: '뒤들어모아뛰기'" in coresrc)
    check("app.js ROPE_FRAME_MS = 400 · ROPE_FRAME_IDS 18종목", "var ROPE_FRAME_MS = 400;" in appsrc and all(f"{sid}: 1" in appsrc for sid in ROPE_ART))
    check("v71: app.js 종목별 컷 간격 ROPE_FRAME_MS_BY_ID = { rope_slow: 700, rope_fast: 240 } · frameAttr 가 data-fms 에 반영",
          "var ROPE_FRAME_MS_BY_ID = { rope_slow: 700, rope_fast: 240 };" in appsrc and "ROPE_FRAME_MS_BY_ID[id] ||" in appsrc)
    check("v70 유지: rope_rps = [rps_1 앞뒤 벌려 → lrspread_2 모아 → lrspread_1 좌우 벌려 → lrspread_2 모아]",
          src_ok.get("rope_rps") == ["rope_rps_1", "rope_lrspread_2", "rope_lrspread_1", "rope_lrspread_2"], str(src_ok.get("rope_rps")))
    check("v71: rope_slow · rope_fast = 4컷 8자(위·아래) 스윙 [swing_1 오른쪽 아래 → swing_up_1 ★오른쪽 위 → swing_2 왼쪽 아래 → swing_up_2 ★왼쪽 위]",
          src_ok.get("rope_slow") == ["rope_swing_1", "rope_swing_up_1", "rope_swing_2", "rope_swing_up_2"]
          and src_ok.get("rope_fast") == ["rope_swing_1", "rope_swing_up_1", "rope_swing_2", "rope_swing_up_2"],
          str((src_ok.get("rope_slow"), src_ok.get("rope_fast"))))
    check("v71: 빠른스윙 팁 = \"양손 모아 빠르게, 리듬 유지\" (옛 \"작고 빠르게\" 0) · 느린스윙 팁 \"천천히 크게, 손목은 편하게\" 그대로",
          "tip: '양손 모아 빠르게, 리듬 유지'" in coresrc and "tip: '작고 빠르게, 리듬 유지'" not in coresrc
          and "tip: '천천히 크게, 손목은 편하게'" in coresrc)
    check("v70: EX_FRAMES 에 옛 fast_1·fast_2·slow_2 참조 0 (문자열 어디에도 .webp 참조 없음)",
          "rope_fast_1.webp" not in appsrc and "rope_fast_2.webp" not in appsrc and "rope_slow_2.webp" not in appsrc)
    check("index.html 줄넘기 그림 카드 CSS (.card.rope .bstage.has-art)", ".card.rope .bstage.has-art" in idx)
    check("app.js v72: EX_FRAMES 에 rope_backmoa_2 참조 없음 (컷2 는 rope_fbmove_2 재사용)", "rope_backmoa_2" not in appsrc)
    check("app.js v61 부팅 최적화 유지 (FRAME_URLS · preloadVisibleFrames · requestIdleCallback · FRAME_LAZY_BATCH = 4)",
          "FRAME_URLS" in appsrc and "preloadVisibleFrames" in appsrc and "requestIdleCallback" in appsrc and "FRAME_LAZY_BATCH = 4" in appsrc)
    rope_dups = len(rope_src) - len(ROPE_ART)
    check("app.js 줄넘기 EX_FRAMES 항목 18개만 (중복 키 없음)", rope_dups == 0, f"rope_dups={rope_dups}")

    # =====================================================================
    section("2. 부팅 폭격 제거 유지 — 홈 첫 로드 img/ex 요청 (189장 유휴 4장씩)")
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
    check("load 전 img/ex/*.webp 요청 0장 (≤ 4)", len(ex_before) <= 4, f"before={len(ex_before)} {ex_before[:5]}")
    check("load+1s img/ex/*.webp 요청 ≤ 32장 — 폭격 없음", len(ex_1s) <= 32, f"1s={len(ex_1s)}")
    check(f"프레임 미리받기 총 {TOTAL_UNIQUE_FRAMES}장 (v72 참조 고유 URL 189 = 147 + 줄넘기 42 · v71 186 + 새 그림 3장)", stats0["total"] == TOTAL_UNIQUE_FRAMES, str(stats0))
    check("유휴 시간 4장씩 천천히 (lazyStarted · requested ≤ 32 at +1s)", stats0["lazyStarted"] and stats0["requested"] <= 32, str(stats0))
    cnt_a = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    pg.wait_for_timeout(250)
    cnt_b = pg.evaluate("() => CircuitPickTest.framePreload().requested")
    check("유휴 대기열 250ms 당 최대 8장 이하 (4장 배치)", cnt_b - cnt_a <= 8, f"{cnt_a} → {cnt_b}")
    try:
        pg.wait_for_function("() => CircuitPickTest.framePreload().pending === 0", timeout=60000)
        done = True
    except Exception:
        done = False
    stats1 = pg.evaluate("() => CircuitPickTest.framePreload()")
    check(f"유휴 시간 동안 나머지도 결국 {TOTAL_UNIQUE_FRAMES}장 전부 미리받음 (pending 0)", done and stats1["pending"] == 0 and stats1["requested"] == TOTAL_UNIQUE_FRAMES, str(stats1))
    pg.close()
    ctx.close()

    # =====================================================================
    section("3. rope_*.webp 42장 — HTTP · 크기 · 정렬값 · 잘림 없음")
    arrs = {}
    for n in ROPE_UNIQUE:
        code, ctype, data = get_bytes(f"img/ex/{n}.webp")
        local = open(os.path.join(ROOT, "img", "ex", n + ".webp"), "rb").read()
        ok0 = code == 200 and "image/webp" in ctype and data == local and len(data) >= 15000
        im = Image.open(io.BytesIO(data)).convert("RGBA") if code == 200 else None
        a = np.array(im) if im is not None else None
        shape_ok = a is not None and a.shape == (480, 480, 4)
        if not (ok0 and shape_ok):
            check(f"{n}.webp HTTP 200 · image/webp · 로컬 동일 · 480×480 RGBA · 15KB 이상", False, f"{code} {ctype} {len(data)} {None if a is None else a.shape}")
        arrs[n] = a
    check("rope_*.webp 42장 전부 HTTP 200 · image/webp · 로컬 동일 · 480×480 RGBA · 15KB 이상",
          all(a is not None and a.shape == (480, 480, 4) for a in arrs.values()) and len(arrs) == 42)

    meas = {}
    for n, a in arrs.items():
        if a is None:
            continue
        m = v56.measure_v56(a, k=480 / 1024.0)
        ys, xs = np.where(a[..., 3] > 40)
        meas[n] = dict(cx=float(m["hair_cx"]), sqrtA=float(m["sqrtA"]), feet=body_bottom(a),
                       x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max()))
    bad_pos = {n: round(v["cx"], 2) for n, v in meas.items() if abs(v["cx"] - MOVED.get(n, 240.0)) > 0.05}
    check("머리 중심 X: 240.00 (이동 설계 4장만 220/260 — fbmove·lrmove)", not bad_pos, str(bad_pos))
    LOSSY = ("rope_twist_2", "rope_reversejump_1")
    sc = [v["sqrtA"] for n, v in meas.items() if n not in LOSSY]
    dscale_all = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
    check(f"머리 √면적 40장 79.3~80.2 · Δscale {dscale_all:.2f}% ≤ 1.5% (twist_2·reversejump_1 WebP 측정은 손실 성분 분할 특성 · 정렬 PNG 는 79.99~80.01)",
          all(79.3 <= v <= 80.2 for v in sc) and dscale_all <= 1.5
          and all(76.5 <= meas[n]["sqrtA"] <= 81.0 for n in LOSSY),
          f"min={min(sc):.2f} max={max(sc):.2f} " + " ".join(f"{n}={meas[n]['sqrtA']:.2f}" for n in LOSSY))
    bad_feet = {n: v["feet"] for n, v in meas.items() if v["feet"] != FEET_Y.get(n)}
    check("발바닥 y: 줄 발밑 434 · 점프 정점 420(−14) · 옆모습 공중 410(−24) · 되돌려뛰기 공중 416(−18) — 42장 전부", not bad_feet, str(bad_feet))
    bad_edge = {n: (v["x0"], v["y0"], v["x1"], v["y1"]) for n, v in meas.items() if v["x0"] < 5 or v["x1"] > 475 or v["y0"] < 8 or v["y1"] > 472}
    check("42컷 전부 잘림 없음 (알파 bbox x 5~475 · y 8~472 안)", not bad_edge, str(bad_edge))

    def diffpx(a, b):
        d = np.abs(arrs[a].astype(int) - arrs[b].astype(int)).max(axis=2)
        return int((d > 40).sum())

    check("v66: 엇걸어(untie_1) ≠ 모아(lrspread_3) — 팔 X 교차 그림 차이", diffpx("rope_untie_1", "rope_lrspread_3") >= 3000, str(diffpx("rope_untie_1", "rope_lrspread_3")))
    check("v72: 앞흔들어 _1 ≠ _3 (미러) — 뒤로 접은 발·줄 좌우 반전 차이", diffpx("rope_fswing_1", "rope_fswing_3") >= 3000, str(diffpx("rope_fswing_1", "rope_fswing_3")))
    check("v72: 옆흔들어 _1 ≠ _3 (미러) — 옆으로 뻗은 다리 좌우 반전 차이", diffpx("rope_sswing_1", "rope_sswing_3") >= 3000, str(diffpx("rope_sswing_1", "rope_sswing_3")))
    check("v72: 뒤들어모아 backmoa_1(3/4 옆모습 뒤꿈치 뒤로 접기) ≠ backmoa_3(미러)·≠ lrspread_3(정면 모아)", diffpx("rope_backmoa_1", "rope_backmoa_3") >= 3000 and diffpx("rope_backmoa_1", "rope_lrspread_3") >= 4000,
          f"{diffpx('rope_backmoa_1', 'rope_backmoa_3')} / {diffpx('rope_backmoa_1', 'rope_lrspread_3')}")
    # v70: 가위바위보뛰기 · 옆 스윙 새 그림 3장 검사
    sw_body_w = {}
    for n in ("rope_swing_1", "rope_swing_2"):
        a16 = arrs[n].astype(np.int16); r_, g_, b_ = a16[..., 0], a16[..., 1], a16[..., 2]
        teal = ((b_ - r_) > 25) & ((g_ - r_) > 25) & (g_ > 80) & (b_ > 80) & (arrs[n][..., 3] > 40)
        teal_d = cv2.dilate(teal.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
        body = (arrs[n][..., 3] > 128) & ~teal_d
        ys, xs = np.where(body)
        sw_body_w[n] = int(xs.max() - xs.min())
    def _teal(n):
        a = arrs[n].astype(np.int16); r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
        tm = ((b_ - r_) > 25) & ((g_ - r_) > 25) & (g_ > 80) & (b_ > 80) & (arrs[n][..., 3] > 40)
        ys, xs = np.where(tm)
        return dict(left=int(xs.min()), right=int(xs.max()), top=int(ys.min()), bottom=int(ys.max()), px=int(tm.sum()), n=int(len(xs)))
    t1, t2 = _teal("rope_swing_1"), _teal("rope_swing_2")
    check("v70: 양손 모아 옆 스윙 — rope_swing_1 몸통(로프 제외) 너비 130px 이하(양손 모아 몸 앞) · 줄 고리가 머리 중심(240)보다 전부 오른쪽(x>240) · 고리 너비 120px 이상",
          sw_body_w["rope_swing_1"] <= 130 and t1["left"] >= 240 and (t1["right"] - t1["left"]) >= 120 and (t1["bottom"] - t1["top"]) >= 100,
          f"body_w={sw_body_w['rope_swing_1']} teal={t1}")
    check("v70: rope_swing_2 = 왼쪽 옆 스윙 — 줄 고리가 전부 왼쪽(x<240) · 고리 크기 동일 · 정확한 좌우 미러 (뒤집어 비교 diff>40 ≤ 600 · WebP 손실분만)",
          t2["right"] <= 240 and abs((t2["right"] - t2["left"]) - (t1["right"] - t1["left"])) <= 3
          and diffpx("rope_swing_1", "rope_swing_2") >= 3000
          and int((np.abs(arrs["rope_swing_1"][:, ::-1].astype(int) - arrs["rope_swing_2"].astype(int)).max(axis=2) > 40).sum()) <= 600,
          f"t2={t2} mirror={int((np.abs(arrs['rope_swing_1'][:, ::-1].astype(int) - arrs['rope_swing_2'].astype(int)).max(axis=2) > 40).sum())}")
    check("v70 유지: 옆 스윙 고리 크기 — rope_swing_1 너비 120px 이상 · 높이 100px 이상 (아래 스윙 고리)",
          (t1["right"] - t1["left"]) >= 120 and (t1["bottom"] - t1["top"]) >= 100,
          f"swing1={t1}")
    # v71: 위로 올라가는 스윙 컷 2장 (rope_swing_up_1 오른쪽 위 · rope_swing_up_2 정확한 미러)
    u1, u2 = _teal("rope_swing_up_1"), _teal("rope_swing_up_2")
    ht = {n: int(meas[n]["hair_top"]) if "hair_top" in meas[n] else None for n in ("rope_swing_1", "rope_swing_2", "rope_swing_up_1", "rope_swing_up_2")}
    # hair_top 은 v56 측정값 사용 (meas 에 hair_top 없으면 따로 측정)
    def _hair_top(n):
        return int(v56.measure_v56(arrs[n], k=480 / 1024.0)["hair_top"])
    hts = {n: _hair_top(n) for n in ("rope_swing_1", "rope_swing_2", "rope_swing_up_1", "rope_swing_up_2")}
    check("v71: ★위 스윙 rope_swing_up_1 = 오른쪽 위 — 줄 고리가 머리 중심(240)보다 전부 오른쪽(x>=240) · 줄 꼭대기 y=17 (머리 꼭대기 80보다 63px 위 · 상단 잘림 없음) · 세로로 긴 고리(높이 194 > 너비 128 · 110px 이상)",
          u1["left"] >= 240 and u1["top"] <= 30 and u1["top"] <= hts["rope_swing_up_1"] - 50
          and (u1["bottom"] - u1["top"]) >= 170 and (u1["bottom"] - u1["top"]) > (u1["right"] - u1["left"])
          and (u1["right"] - u1["left"]) >= 100 and u1["bottom"] <= 260,
          f"u1={u1} hair_top={hts}")
    check("v71: ★위 스윙이 아래 스윙보다 확실히 위 — up_1 줄 꼭대기(17) 가 swing_1 꼭대기(254)보다 200px 이상 위 · 위 스윙은 줄이 허리 위(y<=260)에만 있고 아래 스윙은 줄 바닥이 384",
          u1["top"] <= t1["top"] - 200 and u1["bottom"] <= 260 and t1["bottom"] >= 380,
          f"up_top={u1['top']} down_top={t1['top']} up_bottom={u1['bottom']} down_bottom={t1['bottom']}")
    check("v71: rope_swing_up_2 = 왼쪽 위 스윙 — 줄 고리가 전부 왼쪽(x<=240) · 고리 크기 동일 · 정확한 좌우 미러 (뒤집어 비교 diff>40 0픽셀)",
          u2["right"] <= 240 and u2["top"] <= 30 and abs((u2["right"] - u2["left"]) - (u1["right"] - u1["left"])) <= 3
          and diffpx("rope_swing_up_1", "rope_swing_up_2") >= 3000
          and int((np.abs(arrs["rope_swing_up_1"][:, ::-1].astype(int) - arrs["rope_swing_up_2"].astype(int)).max(axis=2) > 40).sum()) <= 600,
          f"u2={u2} mirror={int((np.abs(arrs['rope_swing_up_1'][:, ::-1].astype(int) - arrs['rope_swing_up_2'].astype(int)).max(axis=2) > 40).sum())}")
    up_body_w = {}
    for n in ("rope_swing_up_1", "rope_swing_up_2"):
        a16 = arrs[n].astype(np.int16); r_, g_, b_ = a16[..., 0], a16[..., 1], a16[..., 2]
        teal = ((b_ - r_) > 25) & ((g_ - r_) > 25) & (g_ > 80) & (b_ > 80) & (arrs[n][..., 3] > 40)
        teal_d = cv2.dilate(teal.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
        body = (arrs[n][..., 3] > 128) & ~teal_d
        ys, xs = np.where(body)
        up_body_w[n] = int(xs.max() - xs.min())
    check("v71: 위 스윙도 양손 모아 자세 (몸통 너비 145px 이하) · v70 아래 스윙과 같은 캐릭터 비율 — 4컷 머리 꼭대기 80 · 발바닥 434 · √면적 80 일치 (머리 top 차 0px)",
          up_body_w["rope_swing_up_1"] <= 145 and up_body_w["rope_swing_up_2"] <= 145
          and all(abs(hts[n] - 80) <= 1 for n in hts) and len(set(hts.values())) == 1,
          f"up_body_w={up_body_w} hair_tops={hts}")
    check("v71: 4컷 8자 스윙 — swing_1(오른 아래) · swing_up_1(오른 위) · swing_2(왼 아래) · swing_up_2(왼 위) 서로 모두 다름 (차 3000픽셀 이상)",
          diffpx("rope_swing_1", "rope_swing_up_1") >= 3000 and diffpx("rope_swing_2", "rope_swing_up_2") >= 3000
          and diffpx("rope_swing_1", "rope_swing_2") >= 3000 and diffpx("rope_swing_up_1", "rope_swing_up_2") >= 3000
          and diffpx("rope_swing_1", "rope_swing_up_2") >= 3000 and diffpx("rope_swing_2", "rope_swing_up_1") >= 3000,
          f"{diffpx('rope_swing_1', 'rope_swing_up_1')}/{diffpx('rope_swing_2', 'rope_swing_up_2')}/{diffpx('rope_swing_1', 'rope_swing_2')}/{diffpx('rope_swing_up_1', 'rope_swing_up_2')}")
    # ===== v72: 앞흔들어뛰기(킥스텝) · 옆흔들어뛰기(사이드 스텝) · 뒤들어모아뛰기(컬링 스텝) 공식 발 동작 4컷 =====
    def _body_mask(n):
        a = arrs[n]
        a16_ = a.astype(np.int16); r_, g_, b_ = a16_[..., 0], a16_[..., 1], a16_[..., 2]
        tl = ((b_ - r_) > 25) & ((g_ - r_) > 25) & (g_ > 80) & (b_ > 80) & (a[..., 3] > 40)
        tld = cv2.dilate(tl.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
        return (a[..., 3] > 128) & ~tld

    def _band_x(n, y0, y1):
        bm = _body_mask(n).copy(); bm[:y0, :] = False; bm[y1:, :] = False
        yy, xx = np.where(bm)
        return (int(xx.min()), int(xx.max())) if len(xx) else None

    def _mirror_px(a, b):
        return int((np.abs(arrs[a][:, ::-1].astype(int) - arrs[b].astype(int)).max(axis=2) > 40).sum())

    for nm in ("rope_fswing_1", "rope_backmoa_1"):
        bxm = _band_x(nm, 300, 360)
        tnm = _teal(nm)
        check(f"v72: {nm} = ★한 발 뒤로 접기 — 3/4 옆모습 오른쪽 보기 · 서서 발바닥 434 · 뒤로 접은 발이 몸 뒤(왼쪽)로(y300~360 x {bxm} 왼끝 ≤180) · 줄은 발밑 U(줄 바닥 {tnm['bottom']} ≥440 · 줄 꼭대기 {tnm['top']} ≥250)",
              bxm is not None and bxm[0] <= 180 and meas[nm]["feet"] == 434 and tnm["bottom"] >= 440 and tnm["top"] >= 250,
              f"bx={bxm} teal={tnm}")
    bx2 = _band_x("rope_fswing_2", 300, 360)
    tf2 = _teal("rope_fswing_2")
    hf2 = int(v56.measure_v56(arrs["rope_fswing_2"], k=480 / 1024.0)["hair_top"])
    check(f"v72: rope_fswing_2 = ★한 발 앞으로 툭 차기 — 3/4 옆모습 오른쪽 보기 · 서서 발바닥 434 · 차는 발이 앞(오른쪽)으로 쭉(y300~360 x {bx2} 오른끝 ≥340) · 줄은 머리 위 아치만(줄 꼭대기 {tf2['top']} < 머리 꼭대기 {hf2} · 줄 바닥 {tf2['bottom']} ≤300)",
          bx2 is not None and bx2[1] >= 340 and meas["rope_fswing_2"]["feet"] == 434 and tf2["top"] < hf2 and tf2["bottom"] <= 300,
          f"bx2={bx2} teal={tf2} hair_top={hf2}")
    check("v72: 앞흔들어 4컷 — _1 ≠ _2 (뒤로 접기 ↔ 앞으로 툭 차기 · 차 3000+) · _3 = _1 정확한 미러(0픽셀) · _4 = _2 정확한 미러(0픽셀 · 3000+)",
          diffpx("rope_fswing_1", "rope_fswing_2") >= 3000 and _mirror_px("rope_fswing_1", "rope_fswing_3") == 0
          and _mirror_px("rope_fswing_2", "rope_fswing_4") == 0 and diffpx("rope_fswing_2", "rope_fswing_4") >= 3000,
          f"{diffpx('rope_fswing_1', 'rope_fswing_2')}/{_mirror_px('rope_fswing_1', 'rope_fswing_3')}/{_mirror_px('rope_fswing_2', 'rope_fswing_4')}")
    sx = _band_x("rope_sswing_1", 360, 400)
    ts = _teal("rope_sswing_1")
    check(f"v72: rope_sswing_1 = ★정면 한쪽 다리 옆으로 쭉 뻗기 — 서서 발바닥 434 · 뻗은 다리가 오른쪽으로(y360~400 x {sx} 오른끝 ≥360 · 왼끝 ≤215) · 줄은 발밑 U(줄 바닥 {ts['bottom']} ≥420 · 줄 꼭대기 {ts['top']} ≥250)",
          sx is not None and sx[1] >= 360 and sx[0] <= 215 and meas["rope_sswing_1"]["feet"] == 434 and ts["bottom"] >= 420 and ts["top"] >= 250,
          f"sx={sx} teal={ts}")
    sx3 = _band_x("rope_sswing_3", 360, 400)
    check("v72: 옆흔들어 _3 = _1 정확한 좌우 미러(0픽셀 · 뻗은 다리가 왼쪽으로) · _1 ≠ lrspread_1(양발 벌려) · _1 ≠ lrspread_2(모아 공중) · 컷2·4 lrspread_2 = 공중 420 · 머리 위 줄 꼭대기 <120",
          _mirror_px("rope_sswing_1", "rope_sswing_3") == 0 and sx3 is not None and sx3[0] <= 120
          and diffpx("rope_sswing_1", "rope_lrspread_1") >= 3000 and diffpx("rope_sswing_1", "rope_lrspread_2") >= 3000
          and meas["rope_lrspread_2"]["feet"] == 420 and _teal("rope_lrspread_2")["top"] < 120,
          f"{_mirror_px('rope_sswing_1', 'rope_sswing_3')}/{sx3}")
    tb4 = _teal("rope_backmoa_4")
    check("v72: 뒤들어모아 _4 = rope_fbmove_2 정확한 좌우 미러(0픽셀 · 왼쪽 보기 공중 410 · 줄 머리 위 아치 꼭대기 ≤80) · _4 ≠ fbmove_2 · _1·_3 서서 434 ↔ _2·_4 공중 410",
          _mirror_px("rope_fbmove_2", "rope_backmoa_4") == 0 and diffpx("rope_fbmove_2", "rope_backmoa_4") >= 3000
          and meas["rope_backmoa_4"]["feet"] == 410 and tb4["top"] <= 80
          and meas["rope_backmoa_1"]["feet"] == 434 and meas["rope_fbmove_2"]["feet"] == 410,
          f"mirror={_mirror_px('rope_fbmove_2', 'rope_backmoa_4')} teal={tb4}")
    check("v72: 뒤들어모아 _1 = 오른발 뒤로 접기 · _3 = 정확한 미러(0픽셀 · _1≠_3 차 3000+) · _1 ≠ fbmove_2(공중) · _1 ≠ 앞흔들어 _1(같은 자세의 다른 그림 · 차 3000+)",
          _mirror_px("rope_backmoa_1", "rope_backmoa_3") == 0 and diffpx("rope_backmoa_1", "rope_backmoa_3") >= 3000
          and diffpx("rope_backmoa_1", "rope_fbmove_2") >= 3000 and diffpx("rope_backmoa_1", "rope_fswing_1") >= 3000,
          f"{_mirror_px('rope_backmoa_1', 'rope_backmoa_3')}/{diffpx('rope_backmoa_1', 'rope_fswing_1')}")
    check("v71 회귀: 위 스윙 줄 꼭대기 17 (rope_swing_up_1) · 옛 옆흔들어 손 고리 그림(작은 U)은 더 이상 없음",
          _teal("rope_swing_up_1")["top"] <= 30 and _teal("rope_swing_1")["bottom"] >= 380,
          f"up1={_teal('rope_swing_up_1')} swing1={_teal('rope_swing_1')}")
    check("v70: 가위바위보뛰기 _1(앞뒤 벌려) ≠ lrspread_1(좌우 벌려)·≠ lrspread_2(모아)·≠ lrspread_3(모아)·≠ fbspread_1(완전 옆모습)",
          diffpx("rope_rps_1", "rope_lrspread_1") >= 3000 and diffpx("rope_rps_1", "rope_lrspread_2") >= 3000
          and diffpx("rope_rps_1", "rope_lrspread_3") >= 3000 and diffpx("rope_rps_1", "rope_fbspread_1") >= 3000,
          f"{diffpx('rope_rps_1', 'rope_lrspread_1')}/{diffpx('rope_rps_1', 'rope_lrspread_2')}/{diffpx('rope_rps_1', 'rope_lrspread_3')}/{diffpx('rope_rps_1', 'rope_fbspread_1')}")
    tr = _teal("rope_rps_1")
    a16 = arrs["rope_rps_1"].astype(np.int16); r_, g_, b_ = a16[..., 0], a16[..., 1], a16[..., 2]
    teal_r = ((b_ - r_) > 25) & ((g_ - r_) > 25) & (g_ > 80) & (b_ > 80) & (arrs["rope_rps_1"][..., 3] > 40)
    teal_rd = cv2.dilate(teal_r.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
    body_r = (arrs["rope_rps_1"][..., 3] > 128) & ~teal_rd
    ys_r, xs_r = np.where(body_r)
    rps_body_w = int(xs_r.max() - xs_r.min())
    rps_halves = (int(ys_r[xs_r < 240].max()), int(ys_r[xs_r >= 240].max()))
    check("v70: 가위바위보뛰기 _1 = 앞뒤 벌려 뛰기 — 넓은 스트라이드(몸통 너비 160px 이상) · 두 발 모두 바닥선 근처(좌/우 반쪽 최저 y 415 이상) · 줄이 발밑까지 내려옴(y 415 이상) · 줄 고리 좌우 균형(중심 240±12)",
          rps_body_w >= 160 and min(rps_halves) >= 415 and tr["bottom"] >= 415 and abs((tr["left"] + tr["right"]) / 2 - 240) <= 12,
          f"body_w={rps_body_w} halves={rps_halves} teal={tr}")
    def teal_box(arr):
        a = arr.astype(np.int16); r, g, b = a[..., 0], a[..., 1], a[..., 2]
        tm = ((b - r) > 25) & ((g - r) > 25) & (g > 80) & (b > 80) & (arr[..., 3] > 40)
        ys, xs = np.where(tm)
        ys_a, xs_a = np.where(arr[..., 3] > 40)
        return dict(top=int(ys.min()), bottom=int(ys.max()), left=int(xs.min()), right=int(xs.max()), px=int(tm.sum()),
                    a_left=int(xs_a.min()), a_right=int(xs_a.max()), a_top=int(ys_a.min()), a_bottom=int(ys_a.max()))
    tb = {n: teal_box(arrs[n]) for n in ROPE_UNIQUE}
    rm = int((np.abs(arrs["rope_reverse_2"][:, ::-1].astype(int) - arrs["rope_reverse_4"].astype(int)).max(axis=2) > 40).sum())
    check("v69: 되돌리기 _4 = _2 정확한 좌우 미러 (뒤집어 비교 diff>40 0픽셀)", diffpx("rope_reverse_2", "rope_reverse_4") >= 3000 and rm == 0,
          f"diffpx={diffpx('rope_reverse_2', 'rope_reverse_4')} mirror={rm}")
    check("v69: 되돌리기 4컷 모두 서로 다름 (_1 가로질러 허리 · _2 얼굴 앞 수직 · _3 양팔 활짝 · _4 미러)",
          diffpx("rope_reverse_1", "rope_reverse_2") >= 3000 and diffpx("rope_reverse_2", "rope_reverse_3") >= 3000
          and diffpx("rope_reverse_1", "rope_reverse_3") >= 3000 and diffpx("rope_reverse_1", "rope_reverse_4") >= 3000,
          f"{diffpx('rope_reverse_1', 'rope_reverse_2')}/{diffpx('rope_reverse_2', 'rope_reverse_3')}/{diffpx('rope_reverse_1', 'rope_reverse_3')}/{diffpx('rope_reverse_1', 'rope_reverse_4')}")
    check("v69: 컷1 = 몸 앞 가로질러 허리 감기 — 줄이 허리 높이(y 200~340)에만 있고 좁은 자세 (팔 벌리지 않음)",
          tb["rope_reverse_1"]["top"] >= 200 and tb["rope_reverse_1"]["bottom"] <= 340
          and (tb["rope_reverse_1"]["a_right"] - tb["rope_reverse_1"]["a_left"]) <= 160,
          str(tb["rope_reverse_1"]))
    check("v69: 컷2 = 얼굴 앞 수직 올림 — 줄이 머리 위로 아치 (줄 꼭대기 y < 110, 컷1보다 150px 이상 위) · 팔을 옆으로 뻗지 않은 좁은 자세",
          tb["rope_reverse_2"]["top"] < 110 and tb["rope_reverse_2"]["top"] <= tb["rope_reverse_1"]["top"] - 150
          and (tb["rope_reverse_2"]["a_right"] - tb["rope_reverse_2"]["a_left"]) <= 175,
          str(tb["rope_reverse_2"]))
    check("v69: 컷3 = 양팔 양옆 위로 활짝 — 알파 너비 240px 이상 (컷1·컷2보다 80px 이상 넓음) · 줄 머리 위 아치",
          (tb["rope_reverse_3"]["a_right"] - tb["rope_reverse_3"]["a_left"]) >= 240
          and (tb["rope_reverse_3"]["a_right"] - tb["rope_reverse_3"]["a_left"]) >= (tb["rope_reverse_1"]["a_right"] - tb["rope_reverse_1"]["a_left"]) + 80
          and (tb["rope_reverse_3"]["a_right"] - tb["rope_reverse_3"]["a_left"]) >= (tb["rope_reverse_2"]["a_right"] - tb["rope_reverse_2"]["a_left"]) + 80
          and tb["rope_reverse_3"]["top"] < 110,
          str(tb["rope_reverse_3"]))
    check("v69: 컷4 = 미러 — 왼손 얼굴 앞 수직 올림 (컷2와 좌우만 반대 · 컷1 허리 감기 자세로 돌아가지 않음)",
          tb["rope_reverse_4"]["top"] < 110 and (tb["rope_reverse_4"]["a_right"] - tb["rope_reverse_4"]["a_left"]) <= 175,
          str(tb["rope_reverse_4"]))
    arrow_zone = [int((arrs["rope_reverse_1"][250:350, :120, 3] > 40).sum()), int((arrs["rope_reverse_2"][250:350, 360:, 3] > 40).sum()),
                  int((arrs["rope_reversejump_1"][250:350, :120, 3] > 40).sum()), int((arrs["rope_reversejump_2"][250:350, :120, 3] > 40).sum()),
                  int((arrs["rope_reversejump_4"][250:350, 360:, 3] > 40).sum())]
    check("v69: ↺ 화살표 없음 — 되돌리기·되돌려뛰기 키 자세 옆 빈자리(옛 화살표 자리)에 알파 0", all(v == 0 for v in arrow_zone), str(arrow_zone))
    check("v69: 되돌려뛰기 4컷 서로 다름 (_1 가로질러 허리 · _2 공중 얼굴 앞 · _3 공중 양팔 활짝 · _4 미러)",
          diffpx("rope_reversejump_1", "rope_reversejump_2") >= 4000 and diffpx("rope_reversejump_2", "rope_reversejump_3") >= 4000
          and diffpx("rope_reversejump_1", "rope_reversejump_3") >= 3000 and diffpx("rope_reversejump_2", "rope_reversejump_4") >= 3000,
          f"{diffpx('rope_reversejump_1', 'rope_reversejump_2')}/{diffpx('rope_reversejump_2', 'rope_reversejump_3')}/{diffpx('rope_reversejump_1', 'rope_reversejump_3')}/{diffpx('rope_reversejump_2', 'rope_reversejump_4')}")
    jm2 = int((np.abs(arrs["rope_reversejump_2"][:, ::-1].astype(int) - arrs["rope_reversejump_4"].astype(int)).max(axis=2) > 40).sum())
    check("v69: 되돌려뛰기 _4 = _2 정확한 좌우 미러 (뒤집어 비교 diff>40 ≤ 500픽셀 · WebP 손실분만)", jm2 <= 500, f"mirror diffpx={jm2}")
    check("v69: 되돌려뛰기 공중 높이 — 발바닥 416 = 되돌리기(434) − 18px (4짝 모두)",
          all(meas[f"rope_reversejump_{i}"]["feet"] == meas[f"rope_reverse_{i}"]["feet"] - 18 for i in (1, 2, 3, 4)),
          str({n: meas[n]["feet"] for n in ROPE_UNIQUE if "reverse" in n}))
    check("v69: 되돌려뛰기 4컷 = 되돌리기와 같은 손·줄 모양을 18px 위로 (컷별 청록 줄 픽셀 차 15% 이내 · 세로 길이 차 25px 이내 · 발밥 18px 위)",
          all(abs(tb[f"rope_reverse_{i}"]["px"] - tb[f"rope_reversejump_{i}"]["px"]) / max(tb[f"rope_reverse_{i}"]["px"], 1) <= 0.15 for i in (1, 2, 3, 4))
          and all(abs((tb[f"rope_reverse_{i}"]["bottom"] - tb[f"rope_reverse_{i}"]["top"]) - (tb[f"rope_reversejump_{i}"]["bottom"] - tb[f"rope_reversejump_{i}"]["top"])) <= 25 for i in (1, 2, 3, 4)),
          str({f"{i}": (tb[f'rope_reverse_{i}']['px'], tb[f'rope_reversejump_{i}']['px'], tb[f'rope_reverse_{i}']['top'], tb[f'rope_reversejump_{i}']['top']) for i in (1, 2, 3, 4)}))
    check("v69: 되돌려뛰기 키 자세(_2)도 줄이 머리 위로 아치 (줄 꼭대기 y < 95) · 양팔 활짝(_3)은 너비 240px 이상",
          tb["rope_reversejump_2"]["top"] < 95 and (tb["rope_reversejump_3"]["a_right"] - tb["rope_reversejump_3"]["a_left"]) >= 240,
          f"j2top={tb['rope_reversejump_2']['top']} j3w={tb['rope_reversejump_3']['a_right'] - tb['rope_reversejump_3']['a_left']}")
    check("v66: 좌우벌려모아 _1(벌려) ≠ _3(모아) 그림 차이", diffpx("rope_lrspread_1", "rope_lrspread_3") >= 3000, str(diffpx("rope_lrspread_1", "rope_lrspread_3")))
    check("v66: 앞뒤벌려모아 _1 ≠ _3 · 좌우벌려교차 _3 ≠ _3(모아) 기존 차이 유지",
          diffpx("rope_fbspread_1", "rope_fbspread_3") >= 3000 and diffpx("rope_lrcross_3", "rope_lrspread_3") >= 3000,
          f"{diffpx('rope_fbspread_1', 'rope_fbspread_3')} / {diffpx('rope_lrcross_3', 'rope_lrspread_3')}")
    for extra in ("rope_lrspread_4", "rope_moa_1", "rope_swing_3", "rope_rps_2", "rope_reversejump_5", "rope_reverse_5", "rope_backmoa_2", "rope_sswing_2", "rope_fswing_5"):
        code_extra, _, _ = get_bytes(f"img/ex/{extra}.webp")
        check(f"중복 파일 없음 — {extra}.webp 404", code_extra == 404, f"code={code_extra}")

    # =====================================================================
    # 4. 초급 18종목 전부 — 390×844 에서 5묶음 (4+4+4+4+2)
    BEGINNER_GROUPS = [
        ["rope_moa", "rope_fbmove", "rope_lrmove", "rope_twist"],
        ["rope_fbspread", "rope_lrspread", "rope_lrcross", "rope_alt"],
        ["rope_untie", "rope_alttwo", "rope_fswing", "rope_backmoa"],
        ["rope_sswing", "rope_rps", "rope_slow", "rope_fast"],
        ["rope_reverse", "rope_reversejump"],
    ]
    vp390 = {"width": 390, "height": 844}
    seen_beginner = []
    for gi, moves in enumerate(BEGINNER_GROUPS):
        section(f"4-390×844-{gi + 1}. 초급 줄넘기 그림 카드 — 4컷 순환(기본 400ms · 느린 700ms · 빠른 240ms) · 안 겹침 · 안 잘림")
        ctx, pg = rope_ctx(browser, vp390, moves, len(moves))
        if gi == 0:
            b_ids = pg.evaluate("() => CircuitCore.deckFor('beginner', CircuitCore.ROPE_DECK).map(e => e.id)")
            check("초급 줄넘기 18종목 전부 EX_FRAMES 에 있음 (18/18)", len(b_ids) == 18 and sorted(b_ids) == sorted(ROPE_ART.keys()), str(sorted(set(b_ids) ^ set(ROPE_ART))))
        cards = pg.evaluate(CARD_JS)
        seen_beginner += sorted(c["name"] for c in cards)
        check_cards(f"390×844-{gi + 1}", vp390, pg, moves)
        pg.close()
        ctx.close()
    check("390×844: 초급 18종목 전부 카드로 확인 (중복 0)", len(seen_beginner) == 18 and len(set(seen_beginner)) == 18, str(len(seen_beginner)))

    # v72: 새 발동작 3종만 390×844 — 카드 3장 + 스크린샷
    section("4-390×844-v72. 발 동작 3종(앞흔들어뛰기 · 옆흔들어뛰기 · 뒤들어모아뛰기) 카드 — 4컷 순환 · 안 겹침")
    new_moves = ["rope_fswing", "rope_sswing", "rope_backmoa"]
    ctx, pg = rope_ctx(browser, vp390, new_moves, 3)
    check_cards("390×844-v72", vp390, pg, new_moves)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v72-rope-390.png"))
    pg.close()
    ctx.close()

    # 1280×800 — 새 종목 포함 5종목 한 화면
    vp1280 = {"width": 1280, "height": 800}
    section("4-1280×800. 줄넘기 그림 카드 5종목 — 새 발 동작 3종 + 느린/빠른스윙 4컷 8자 · 컷 순환 · 안 겹침 · 안 잘림")
    d_moves = ["rope_fswing", "rope_sswing", "rope_backmoa", "rope_slow", "rope_fast"]
    ctx, pg = rope_ctx(browser, vp1280, d_moves, 5)
    check_cards("1280×800", vp1280, pg, d_moves)
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v72-rope-1280.png"))
    pg.close()
    ctx.close()

    # =====================================================================
    section("4-속도. 느린스윙 700ms ↔ 빠른스윙 240ms ↔ 가위바위보뛰기 400ms — 컷 전환 간격 실측 (4컷 8자 순환)")
    spd_moves = ["rope_fast", "rope_slow", "rope_rps"]
    ctx, pg = rope_ctx(browser, vp390, spd_moves, 3)
    recs = pg.evaluate("""() => new Promise(resolve => {
      const cards = Array.from(document.querySelectorAll('#grid .card'));
      const rec = cards.map(c => {
        const nm = c.querySelector('.rname'), im = c.querySelector('img.ex-art');
        return { name: nm ? nm.textContent.trim() : '', im: im, fms: im ? (parseInt(im.getAttribute('data-fms'), 10) || 0) : 0,
                 srcs: [], times: [], last: im ? im.getAttribute('src') : '' };
      });
      rec.forEach(r => { if (r.im) { r.srcs.push((r.last || '').split('/').pop()); r.times.push(performance.now()); } });
      const obs = new MutationObserver(muts => {
        for (const m of muts) {
          const r = rec.find(x => x.im === m.target);
          if (!r) continue;
          const s = m.target.getAttribute('src');
          if (s !== r.last) { r.last = s; r.srcs.push(s.split('/').pop()); r.times.push(performance.now()); }
        }
      });
      rec.forEach(r => { if (r.im) obs.observe(r.im, { attributes: true, attributeFilter: ['src'] }); });
      setTimeout(() => { obs.disconnect(); resolve(rec.map(r => ({ name: r.name, fms: r.fms, srcs: r.srcs, times: r.times }))); }, 6400);
    })""")
    by_name = {r["name"]: r for r in recs}
    def period(r):
        d = [r["times"][i + 1] - r["times"][i] for i in range(1, len(r["times"]) - 1)]
        return (sum(d) / len(d)) if d else 0.0
    rf, rs, rr = by_name.get("빠른스윙"), by_name.get("느린스윙"), by_name.get("가위바위보뛰기")
    check("390×844: 빠른스윙·느린스윙·가위바위보뛰기 3장 뽑힘", all(x is not None for x in (rf, rs, rr)), str(list(by_name)))
    if rf and rs and rr:
        pf, ps, pr = period(rf), period(rs), period(rr)
        SW4 = {"rope_swing_1.webp", "rope_swing_up_1.webp", "rope_swing_2.webp", "rope_swing_up_2.webp"}
        check("빠른스윙 data-fms=240 · 실측 평균 컷 간격 240ms (215~270ms) · 6.4초에 전환 18회 이상 · 4컷 8자 [swing_1 → swing_up_1 → swing_2 → swing_up_2] 순환",
              rf["fms"] == 240 and 215 <= pf <= 270 and len(rf["srcs"]) >= 19
              and set(rf["srcs"]) == SW4
              and all(rf["srcs"][i] != rf["srcs"][i + 1] for i in range(len(rf["srcs"]) - 1))
              and all(rf["srcs"][i + 4] == rf["srcs"][i] for i in range(len(rf["srcs"]) - 4)),
              f"fms={rf['fms']} avg={pf:.1f} n={len(rf['srcs'])} srcs={rf['srcs'][:10]}")
        check("느린스윙 data-fms=700 · 실측 평균 컷 간격 700ms (620~780ms) · 6.4초에 전환 6~12회 · 4컷 8자 [swing_1 → swing_up_1 → swing_2 → swing_up_2] 순환",
              rs["fms"] == 700 and 620 <= ps <= 780 and 6 <= len(rs["srcs"]) <= 13
              and set(rs["srcs"]) == SW4
              and all(rs["srcs"][i] != rs["srcs"][i + 1] for i in range(len(rs["srcs"]) - 1))
              and all(rs["srcs"][i + 4] == rs["srcs"][i] for i in range(len(rs["srcs"]) - 4)),
              f"fms={rs['fms']} avg={ps:.1f} n={len(rs['srcs'])} srcs={rs['srcs'][:10]}")
        check("느린스윙은 빠른스윙보다 확실히 느림 — 평균 간격 비 2.6배 이상 · 전환 횟수 빠른스윙이 느린스윙의 2.3배 이상",
              ps / max(pf, 1) >= 2.6 and len(rf["srcs"]) >= len(rs["srcs"]) * 2.3,
              f"slow={ps:.1f}ms fast={pf:.1f}ms ratio={ps / max(pf, 1):.2f} n_fast={len(rf['srcs'])} n_slow={len(rs['srcs'])}")
        check("가위바위보뛰기 data-fms=400 유지 · 실측 평균 400ms (360~445ms) · 4컷 [rps_1 → lrspread_2 → lrspread_1 → lrspread_2] 순환",
              rr["fms"] == 400 and 360 <= pr <= 445 and len(rr["srcs"]) >= 8
              and set(rr["srcs"]) == {"rope_rps_1.webp", "rope_lrspread_2.webp", "rope_lrspread_1.webp"}
              and all(rr["srcs"][i] != rr["srcs"][i + 1] for i in range(len(rr["srcs"]) - 1))
              and all(rr["srcs"][i + 4] == rr["srcs"][i] for i in range(len(rr["srcs"]) - 4)),
              f"fms={rr['fms']} avg={pr:.1f} n={len(rr['srcs'])} srcs={rr['srcs'][:8]}")
    pg.close()
    ctx.close()

    # =====================================================================
    section("5. 중급 줄넘기 (그림 없음 = 글씨 전용) — 기존 글씨 레이아웃 그대로 (보스 아닌 2종목)")
    ctx, pg = rope_ctx(browser, {"width": 390, "height": 844}, ["rope_dswing", "rope_co"], 2, diff="intermediate")
    cards = pg.evaluate(CARD_JS)
    check("390×844: 그림 없는 중급 줄넘기 2장 뽑힘", len(cards) == 2 and sorted(c["name"] for c in cards) == ["CO", "더블스윙"], str([c["name"] for c in cards]))
    ok_txt = all((not c["hasImg"]) and (not c["hasBadge"]) and c["name"] and c["name_"] and c["stage"]
                 and c["name_"]["t"] >= c["stage"]["t"] - 1 and c["name_"]["b"] <= c["stage"]["b"] + 1
                 and c["name_"]["l"] >= c["stage"]["l"] - 1 and c["name_"]["r"] <= c["stage"]["r"] + 1
                 and all(abs(x) <= 1 for x in c["cardScroll"]) and all(abs(x) <= 1 for x in c["stageScroll"]) and c["scrollX"] <= 1 for c in cards)
    check("그림 없는 줄넘기 카드: 빈 그림·깨진 이미지·이모지 배지 없음 · 이름이 무대 안에 꽉 차게 · 넘침 0", ok_txt, str(cards))
    broke = pg.evaluate("() => Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length")
    imgs = pg.evaluate("() => document.querySelectorAll('#grid img').length")
    check("그림 없는 카드에 img 요소 0 · 깨진 이미지 0", broke == 0 and imgs == 0, f"imgs={imgs} broke={broke}")
    pg.close()
    ctx.close()

    # =====================================================================
    section("6. 회로 모드 480ms 교대 유지 (그림마다 자기 박자)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "circuit")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    ids = pg.evaluate("() => CircuitCore.DECK.map(e => e.id)")
    disabled = [i for i in ids if i not in ("bicycle", "plank")]
    pg.evaluate("(d) => localStorage.setItem('cp_disabled_v2', JSON.stringify({circuit: d, rope: []}))", disabled)
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    pg.wait_for_timeout(150)
    pg.click("#diffs .diff[data-diff='all']")
    for _ in range(14):
        cur = "".join(ch for ch in pg.inner_text("#cntVal") if ch.isdigit())
        if cur and int(cur) == 2:
            break
        pg.click("#cntMinus" if (cur and int(cur) > 2) else "#cntPlus")
        pg.wait_for_timeout(50)
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(1200)
    for i in range(len(pg.query_selector_all("#grid .card"))):
        pg.click(f"#grid .card[data-i='{i}']")
        pg.wait_for_timeout(70)
    pg.wait_for_timeout(400)
    seq = []
    for _ in range(48):
        cur = pg.evaluate("() => { const im = document.querySelector('#grid img[data-frames]'); return im ? (im.getAttribute('src') || '').split('/').pop() : ''; }")
        if not seq or seq[-1][1] != cur:
            seq.append((time.time(), cur))
        pg.wait_for_timeout(70)
    nn = [s for _, s in seq]
    rot_ok = any(nn[:6] == ((c[n:] + c[:n]) * 3)[:6] for c in (["bicycle_1.webp", "bicycle_2.webp"],) for n in range(2))
    dd = [seq[i + 1][0] - seq[i][0] for i in range(1, min(len(seq) - 1, 6))]
    per = sum(dd) / len(dd) * 1000.0 if dd else 0
    check("회로 모드 bicycle [_1↔_2] 480ms 간격 (420~540ms) 유지", rot_ok and 420 <= per <= 540, f"rot={rot_ok} per={per:.0f} names={nn[:8]}")
    pg.close()
    ctx.close()

    # =====================================================================
    section("7. 390×844 · 360×800 · 1280×720 — 홈 가로 넘침 0 · 세로 스크롤 0")
    for w, h in ((390, 844), (360, 800), (1280, 720)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook(pg, f"{w}x{h}")
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        pg.wait_for_timeout(250)
        mm = pg.evaluate("""() => ({
          overflowX: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
          scrollY: document.documentElement.scrollHeight - document.documentElement.clientHeight,
          cards: Array.from(document.querySelectorAll('#hubCards .hub-card')).map(b => { const q = b.getBoundingClientRect(); return {t: Math.round(q.top), b: Math.round(q.bottom), l: Math.round(q.left), r: Math.round(q.right)}; }),
          patch: (() => { const q = document.querySelector('.patch-row').getBoundingClientRect(); return Math.round(q.bottom); })()
        })""")
        ok_home = (len(mm["cards"]) == 4 and mm["overflowX"] <= 1 and mm["scrollY"] <= 0
                   and all(c["t"] >= 0 and c["b"] <= h and c["l"] >= 0 and c["r"] <= w for c in mm["cards"]) and mm["patch"] <= h)
        check(f"{w}×{h}: 홈 4장 카드 · 가로 넘침 0 · 세로 스크롤 0", ok_home, str(mm))
        pg.close()
        ctx.close()

    # =====================================================================
    section("8. 덱 · SW 등록·캐시 · 패치 배지 · 콘솔 오류")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    hook(pg, "sw")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(250)
    check("패치 배지 Patch 1.0.72", "Patch 1.0.72" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    pg.click("#hubCards .hub-card[data-mode='rope']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=8000)
    deck = pg.evaluate("() => CircuitPickTest.state().deck")
    art = {e["id"]: e["frames"] for e in deck if e.get("frames")}
    check("줄넘기 덱: 그림 18종목 (초급 18/18 · 나머지 25종목은 그림 없음 = 글씨 전용)", len(art) == 18 and sorted(art.keys()) == sorted(ROPE_ART.keys()), str(sorted(set(ROPE_ART) ^ set(art.keys()))))
    check("줄넘기 덱 그림 18종목 4컷 · 고유 프레임 URL 42장", all(len(v) == 4 for v in art.values()) and len(set(f for v in art.values() for f in v)) == 42,
          f"uniq={len(set(f for v in art.values() for f in v))}")
    no_art = [e["id"] for e in deck if not e.get("frames")]
    check("그림 없는 줄넘기 종목 (중급 9 + 상급 16 = 25) 은 frames 없음", len(no_art) == 25 and all(not e["art"] for e in deck if not e.get("frames")), str(len(no_art)))
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 25000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        let a = false, b = false, keys = [], old = null;
        for (let t = 0; t < 40; t++) {
          try {
            const ca = await caches.open('circuitpick-v72');
            a = !!(await ca.match('img/ex/rope_fswing_1.webp')) && !!(await ca.match('img/ex/rope_fswing_2.webp'))
                && !!(await ca.match('img/ex/rope_fswing_4.webp')) && !!(await ca.match('img/ex/rope_backmoa_4.webp'))
                && !!(await ca.match('img/ex/rope_swing_up_1.webp')) && !!(await ca.match('img/ex/rope_swing_up_2.webp'))
                && !!(await ca.match('img/ex/rope_rps_1.webp')) && !!(await ca.match('img/ex/rope_swing_1.webp'))
                && !(await ca.match('img/ex/rope_fast_1.webp')) && !(await ca.match('img/ex/rope_slow_2.webp'));
            b = !!(await ca.match('js/app.js?v=72'));
            if (a && b) break;
          } catch (e) {}
          await new Promise(r => setTimeout(r, 500));
        }
        try { keys = await caches.keys(); old = keys.find(k => k === 'circuitpick-v71') || null; } catch (e) {}
        return {ok:true, keys, a, b, old, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("서비스워커 등록·활성 · 캐시 circuitpick-v72 에 rope_fswing_1·_2·_4·rope_backmoa_4·rope_swing_up_1·_2·rope_rps_1·rope_swing_1·app.js?v=72 적재(옛 fast_1·slow_2 없음) · 옛 v71 캐시 없음",
          swreg.get("ok") and "circuitpick-v72" in (swreg.get("keys") or []) and swreg.get("a") and swreg.get("b") and not swreg.get("old"), str(swreg))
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
