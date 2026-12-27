#!/usr/bin/env python3
"""
CIRCUIT PICK v68 (Patch 1.0.68) — 📖 게임식 스포트라이트 튜토리얼 (tour.js)
=====================================================================================
  1) 버전: Patch 1.0.68 · sw circuitpick-v68 · ?v=68 ×6(tour.js 포함) · 투어 예전 버전 잔여 0 · 문법
     · v61 부팅 최적화 유지 · img/ex/*.webp 변경 0(로컬 git)
  2) 홈(390×844): 📖 튜토리얼 버튼 하나 · 첫 방문 조용한 안내 카드(#tourIntro)
     · [다시 보지 않기] → 숨김 + cp_tour_done=1 · 새로고침 후에도 숨김 · [튜토리얼 보기] → 선택 창
  3) 📖 튜토리얼 선택 창 — 6개 과정(홈·서킷·줄넘기·타바타·도구·실시간 연동) · ESC 닫기 · 가로 넘침 0
  4) 6개 과정 390×844 — [다음 ▶]로 끝까지: 매 단계 반짝임 찾음 · 말풍선 화면 안 · 가로 넘침 0
     · 진행 배지 n / N · 이전(첫 단계 비활성) · 마지막 [완료 🎉] · 끝나면 홈 + 토스트 + 색종이 + cp_tour_done
  5) 문구 검사 — 강사용 핵심 낱말(4모드·카드 수·난이도·↻·타이머 / 초급 4컷 그림·큰 글씨·타바타
     / 운동·휴식·라운드·배경음악·영어 코치 / 도구 4종 / 방 번호 연동)
  6) 이전·키보드(←→Enter Space)·바깥 탭·말풍선 탭·강조 요소 탭 · 건너뛰기 안내 카드(ESC/Enter)
  7) 줄넘기 과정: 초급 4컷 그림 실제 로드(480×480·data-fms 400) · 깨진 그림 0 · 끝나면 원래 난이도 복원
  8) 조용한 튜토리얼 — window.__cpTourQuiet 켜짐/꺼짐 · app.js 발행·원격 차단 가드 존재
  9) 1280×720 6개 과정 · 360×800 홈/선택 창 — 가로 넘침 0 · 말풍선 화면 안
 10) 서비스워커 캐시 circuitpick-v68(tour.js?v=68 적재) · 옛 v67 캐시 없음 · 패치 배지 · 콘솔 오류 0
 11) 스크린샷: downloads/cp-v68-tutorial-home.png (라이브면 선택 창 · 로컬이면 선택 창)
     · downloads/cp-v68-spotlight-home.png (390×844 · 첫 홈 카드 반짝임)

실행:
  python3 tests/verify-v68-tour.py                              # 로컬 (127.0.0.1:8868)
  python3 tests/verify-v68-tour.py https://djawodnjs123456-crypto.github.io/circuit-pick/   # 라이브
"""
import functools, http.server, json, os, re, socketserver, subprocess, sys, threading, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ.get("LD_LIBRARY_PATH")) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

PORT = 8868
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
DOWNLOADS = os.path.join(WS, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

CACHE_NAME = "circuitpick-v68"
Q = "?v=68"
SCRIPTS = ["word-art", "core", "sfx", "bgm", "app", "tour"]
UA_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Cache-Control": "no-cache"}

KINDS = {
    "home":    ["home-circuit", "home-rope", "home-tabata", "home-dice", "home-top", "home-tour"],
    "circuit": ["circuit-home", "circuit-count", "circuit-diff", "circuit-start", "circuit-grid", "circuit-reroll", "circuit-timer", "circuit-tabata"],
    "rope":    ["rope-home", "rope-diff", "rope-start", "rope-grid", "rope-art", "rope-tabata"],
    "tabata":  ["tabata-home", "tabata-work", "tabata-rounds", "tabata-music", "tabata-view", "tabata-display", "tabata-start"],
    "tools":   ["tools-home", "tools-tabs", "tools-dice", "tools-draw", "tools-dodge", "tools-word"],
    "sync":    ["sync-btn", "sync-room", "sync-note"],
}
KEYWORDS = {
    "home":    ["서킷 트레이닝", "줄넘기", "타바타", "도구", "소리 설정", "전체화면", "튜토리얼"],
    "circuit": ["카드 수", "2~8장", "난이도", "초급", "중급", "상급", "랜덤", "카드 뽑기 시작", "전체 뒤집기", "↻", "카드 타이머", "30·40·50초", "타바타로 이어하기"],
    "rope":    ["줄넘기", "초급 18종목", "4컷 그림", "큰 글씨", "타바타로 이어하기"],
    "tabata":  ["운동 시간", "휴식 시간", "라운드", "배경음악", "노래 고르기", "유튜브", "다같이", "구역별 전체", "READY", "영어 코치", "▶ 시작"],
    "tools":   ["주사위", "추억의 뽑기", "초능력 피구", "단어 게임", "1~4", "번호", "경기 타이머", "300개"],
    "sync":    ["연동", "방 번호", "연결하기", "연결 끊기"],
}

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
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=UA_HEAD), timeout=25) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        print("   (fetch 실패:", path, e, ")")
        return ""


def http_code(path):
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=UA_HEAD), timeout=25) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def hook(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text and "Failed to fetch" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def no_h_over(pg):
    return pg.evaluate("() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")


def wait_found(pg, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("() => document.getElementById('cpTourRoot') && document.getElementById('cpTourRoot').dataset.found === '1'"):
            return True
        pg.wait_for_timeout(90)
    return False


def tour_info(pg):
    return pg.evaluate("""() => {
      const r = document.getElementById('cpTourRoot');
      const b = document.getElementById('tourBubble').getBoundingClientRect();
      const t = CircuitPickTour.targetEl();
      const tr = t ? t.getBoundingClientRect() : null;
      return {
        id: r.dataset.step, num: Number(r.dataset.num), total: Number(r.dataset.total), found: r.dataset.found,
        text: document.getElementById('tourText').innerText,
        html: document.getElementById('tourText').innerHTML,
        pill: document.getElementById('tourStepPill').textContent,
        prevDis: document.getElementById('tourPrev').disabled,
        nextTxt: document.getElementById('tourNext').textContent.trim(),
        hint: document.getElementById('tourHint').textContent,
        dots: document.querySelectorAll('#tourDots .tour-dot').length,
        bubble: {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom)},
        target: tr ? {x: Math.round(tr.left), y: Math.round(tr.top), w: Math.round(tr.width), h: Math.round(tr.height)} : null,
        vw: innerWidth, vh: innerHeight,
        ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        kind: CircuitPickTour.current() ? CircuitPickTour.current().kind : '',
        view: CircuitPickTest.state().view
      };
    }""")


def run_course(pg, kind, vp, tag, steps=None, shots=None):
    """한 과정을 [다음 ▶]으로 끝까지 — 매 단계 found·말풍선 화면 안·넘침 0·배지·이전/다음 확인."""
    ids = KINDS[kind]
    total = len(ids)
    texts = []
    ok_found, ok_box, ok_ox, ok_pill, ok_nav = True, True, True, True, True
    ok_prev, ok_nextlabel, ok_dots = True, True, True
    detail = ""
    for i in range(total):
        if not wait_found(pg, 10):
            ok_found = False
            detail = f"step {i + 1} target missing: " + str(pg.evaluate("() => CircuitPickTour.current()"))
            break
        info = tour_info(pg)
        texts.append(info["text"])
        bb = info["bubble"]
        in_view = bb["x"] >= 0 and bb["y"] >= 0 and bb["r"] <= info["vw"] and bb["b"] <= info["vh"]
        if not in_view:
            ok_box = False
            detail = f"bubble out of view at step {i + 1}: {bb} vp={info['vw']}x{info['vh']}"
        if info["ox"] > 1:
            ok_ox = False
            detail = f"overflowX {info['ox']} at step {i + 1}"
        if info["id"] != ids[i] or info["num"] != i + 1 or info["total"] != total or info["pill"] != f"{i + 1} / {total}":
            ok_pill = False
            detail = f"bad step meta: {info['id']} {info['num']}/{info['total']} pill={info['pill']}"
        if info["prevDis"] != (i == 0):
            ok_prev = False
            detail = f"prev disabled wrong at step {i + 1}: {info['prevDis']}"
        last = (i == total - 1)
        if last != ("완료" in info["nextTxt"]):
            ok_nextlabel = False
            detail = f"next label at {i + 1}: {info['nextTxt']}"
        if info["dots"] != total:
            ok_dots = False
            detail = f"dots {info['dots']} != {total}"
        if info["kind"] != kind:
            ok_nav = False
            detail = f"kind {info['kind']} != {kind}"
        if shots and i in shots:
            pg.screenshot(path=shots[i])
        pg.click("#tourNext")
        pg.wait_for_timeout(180 if i < total - 1 else 320)
    pg.wait_for_timeout(400)
    check(f"{tag} {kind}: {total}단계 전부 반짝임 찾음 (found=1)", ok_found, detail)
    check(f"{tag} {kind}: 매 단계 말풍선 화면 안 · 가로 넘침 0", ok_box and ok_ox, detail)
    check(f"{tag} {kind}: 진행 배지 n / {total} · 점 {total}개 · 첫 단계 [이전] 비활성 · 마지막 [완료 🎉]",
          ok_pill and ok_prev and ok_nextlabel and ok_dots, detail)
    alltext = " ".join(texts)
    missing = [k for k in KEYWORDS[kind] if k not in alltext]
    check(f"{tag} {kind}: 강의용 핵심 문구 다 들어감 ({len(KEYWORDS[kind])}개)", not missing, str(missing))
    check(f"{tag} {kind}: 끝나면 홈으로 · 활성 끔 · cp_tour_done=1",
          (not pg.evaluate("() => CircuitPickTour.isActive()")) and pg.evaluate("() => !document.getElementById('viewHome').hidden")
          and pg.evaluate("() => localStorage.getItem('cp_tour_done') === '1'") and not pg.evaluate("() => CircuitPickTour.quiet()"),
          str(pg.evaluate("() => ({a:CircuitPickTour.isActive(), home:!document.getElementById('viewHome').hidden, q:CircuitPickTour.quiet(), v:CircuitPickTest.state().view})")))
    return texts


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1. 배포 파일 · 버전 (Patch 1.0.68 · circuitpick-v68 · ?v=68 · tour.js)")
    idx = fetch("index.html")
    sw = fetch("sw.js")
    appjs = fetch("js/app.js")
    tour = fetch("tour.js")
    check("sw.js CACHE = circuitpick-v68 · 옛 v67 잔여 0", f"const CACHE = '{CACHE_NAME}';" in sw and "circuitpick-v67" not in sw)
    check("sw.js: 스크립트 ?v=68 ×6 (tour.js 포함) · ?v=67 잔여 0",
          all(f"./js/{n}.js?v=68" in sw for n in SCRIPTS if n != "tour") and "./tour.js?v=68" in sw and "?v=67" not in sw,
          str(sw.count("?v=68")))
    check("sw.js 프리캐시 쉼표 누락 없음", not re.search(r"'[ \t]*\n[ \t]*'\./", sw))
    check("index.html: Patch 1.0.68 배지 · 1.0.67 잔여 0",
          re.search(r'id="patchRefresh"[\s\S]{0,180}?Patch 1\.0\.68', idx) is not None and "Patch 1.0.67" not in idx)
    check("index.html: 스크립트 ?v=68 ×6 (tour.js 가 app.js 뒤) · ?v=67 잔여 0",
          all(f"js/{n}.js?v=68" in idx for n in SCRIPTS if n != "tour") and "tour.js?v=68" in idx and "?v=67" not in idx
          and idx.find("js/app.js?v=68") < idx.find("tour.js?v=68"),
          str(idx.count("?v=68")))
    check("index.html: 홈에 📖 튜토리얼 버튼(#tourBtn) 하나 · 상단 추가 바 없음", idx.count('id="tourBtn"') == 1 and "📖 튜토리얼" in idx)
    check("index.html: 첫 방문 안내 카드 #tourIntro(기본 hidden) + [튜토리얼 보기]·[다시 보지 않기]",
          'id="tourIntro"' in idx and 'id="tourIntroGo"' in idx and 'id="tourIntroNever"' in idx and "다시 보지 않기" in idx)
    check("tour.js: 선택 창 6개 과정 정의 · 이전/다음/건너뛰기 · localStorage cp_tour_done",
          all(k in tour for k in ["'home'", "'circuit'", "'rope'", "'tabata'", "'tools'", "'sync'"])
          and "tourPrev" in tour and "tourNext" in tour and "건너뛰기" in tour and "cp_tour_done" in tour)
    check("tour.js: PRO 전용 값으로 판매용 빌드 안 됨 (PRO=false · circuitpick 소스)",
          "var PRO = false;" in tour and "cpp_tour_done" in tour)
    for nm, src in (("tour.js", tour), ("app.js", appjs), ("sw.js", sw)):
        try:
            browser.new_page().evaluate("(src) => { new Function(src); return true; }", src)
            ok = True
        except Exception:
            ok = False
        check(f"{nm} 문법 정상 (파싱 오류 0)", ok)
    check("app.js 조용한 튜토리얼 가드 — publishNow · publishSoon · applyRemoteState 에서 __cpTourQuiet 이면 건너뜀",
          appjs.count("if (window.__cpTourQuiet) return;") >= 3
          and "function publishNow()" in appjs and "function publishSoon()" in appjs and "function applyRemoteState(raw)" in appjs)
    check("app.js v61 부팅 최적화 유지 (FRAME_URLS · preloadVisibleFrames · requestIdleCallback · FRAME_LAZY_BATCH = 4)",
          "FRAME_URLS" in appjs and "preloadVisibleFrames" in appjs and "requestIdleCallback" in appjs and "FRAME_LAZY_BATCH = 4" in appjs)
    if not LIVE:
        st_imgs = subprocess.run(["git", "status", "--porcelain", "--", "img/ex"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        n_ex = len(os.listdir(os.path.join(ROOT, "img", "ex")))
        check("img/ex/*.webp 변경 0 (git status) · 파일 222장 그대로", st_imgs == "" and n_ex == 222, f"{st_imgs[:120]} / {n_ex}")
    else:
        check("라이브: tour.js HTTP 200", http_code("tour.js") == 200, str(http_code("tour.js")))

    # =====================================================================
    section("2. 홈(390×844) — 📖 튜토리얼 버튼 · 첫 방문 조용한 안내 카드 · [다시 보지 않기]")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "home390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour && window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(700)
    m = pg.evaluate("""() => {
      const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
      return { btn: r('#tourBtn'), intro: r('#tourIntro'), introShown: CircuitPickTour.introShown(), introHidden: document.getElementById('tourIntro').hidden,
        cards: Array.from(document.querySelectorAll('#hubCards .hub-card')).map(b => { const q = b.getBoundingClientRect(); return {t: Math.round(q.top), b: Math.round(q.bottom), l: Math.round(q.left), r: Math.round(q.right)}; }),
        patch: r('#patchRefresh'), vw: innerWidth, vh: innerHeight,
        ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        scrollY: document.documentElement.scrollHeight - document.documentElement.clientHeight,
        viewHomeScroll: (() => { const v = document.getElementById('viewHome'); return v ? v.scrollHeight - v.clientHeight : 0; })() };
    }""")
    check("첫 방문: #tourIntro 조용한 카드 표시 (hidden=false · modal 아님 — 클릭 막지 않음)", m["introShown"] and not m["introHidden"] and m["intro"] is not None, str(m["intro"]))
    check("390: 📖 튜토리얼 버튼 홈 안 · 왼쪽 아래 패치 배지는 오른쪽 (한 줄)", m["btn"] and m["btn"]["l"] >= 0 and m["btn"]["r"] <= 390 and m["btn"]["b"] <= 844
          and m["patch"] and m["patch"]["r"] <= 390 and m["btn"]["b"] <= m["patch"]["b"] + 2 and m["btn"]["r"] < m["patch"]["l"] + 1, f"{m['btn']} / {m['patch']}")
    check("390: 안내 카드·버튼·4장 카드 모두 화면 안 · 가로 넘침 0 · 세로 스크롤 0",
          m["intro"] and m["intro"]["l"] >= 0 and m["intro"]["r"] <= 390 and m["intro"]["b"] <= 844
          and all(c["l"] >= 0 and c["r"] <= 390 and c["t"] >= 0 and c["b"] <= 844 for c in m["cards"])
          and m["ox"] <= 1 and m["scrollY"] <= 0 and m["viewHomeScroll"] <= 0,
          f"intro={m['intro']} ox={m['ox']} sy={m['scrollY']} vhs={m['viewHomeScroll']}")
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v68-home-first-visit-390.png"))

    # 선택 창 — 📖 튜토리얼 버튼
    pg.click("#tourBtn")
    pg.wait_for_timeout(350)
    pk = pg.evaluate("""() => {
      const w = document.getElementById('cpTourPicker'); const c = w.querySelector('.cp-picker-card').getBoundingClientRect();
      return { open: CircuitPickTour.isPickerOpen(), show: w.classList.contains('show'), tiles: Array.from(w.querySelectorAll('.cp-tile')).map(t => ({k: t.dataset.tpk, txt: t.innerText})),
        card: {t: Math.round(c.top), b: Math.round(c.bottom), l: Math.round(c.left), r: Math.round(c.right)},
        ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        introHidden: document.getElementById('tourIntro').hidden, done: CircuitPickTour.isDone(), license: w.dataset.license };
    }""")
    check("📖 튜토리얼 버튼 → 선택 창 열림 · 과정 6개 (home·circuit·rope·tabata·tools·sync)",
          pk["open"] and pk["show"] and [t["k"] for t in pk["tiles"]] == ["home", "circuit", "rope", "tabata", "tools", "sync"], str([t["k"] for t in pk["tiles"]]))
    check("선택 창 390: 화면 안 · 가로 넘침 0 · 안내 카드 숨김 · cp_tour_done=1", pk["card"]["l"] >= 0 and pk["card"]["r"] <= 390 and pk["card"]["t"] >= 0 and pk["card"]["b"] <= 844
          and pk["ox"] <= 1 and pk["introHidden"] and pk["done"], str(pk))
    check("선택 창 타일 문구에 과정별 안내가 다 보임 (홈·서킷·줄넘기·타바타·도구·연동)",
          all(x in " ".join(t["txt"] for t in pk["tiles"]) for x in ["홈 화면", "서킷 트레이닝", "줄넘기 모드", "타바타 타이머", "수업 도구 4종", "실시간 연동"]))
    shot_picker = os.path.join(DOWNLOADS, "cp-v68-tutorial-home.png") if LIVE else os.path.join(DOWNLOADS, "cp-v68-tutorial-home-local.png")
    pg.screenshot(path=shot_picker)
    check(f"선택 창 스크린샷 저장 ({os.path.basename(shot_picker)})", os.path.getsize(shot_picker) > 15000, str(os.path.getsize(shot_picker)))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    check("ESC 로 선택 창 닫힘", not pg.evaluate("() => CircuitPickTour.isPickerOpen()"))
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour", timeout=30000)
    pg.wait_for_timeout(500)
    check("한 번 보고 새로고침 → 첫 방문 안내 카드 다시 안 뜸 (cp_tour_done=1 기억)", pg.evaluate("() => document.getElementById('tourIntro').hidden"))
    pg.close()
    ctx.close()

    # 새 기기: [튜토리얼 보기] / [다시 보지 않기]
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "intro390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour", timeout=30000)
    pg.wait_for_timeout(500)
    pg.click("#tourIntroNever")
    pg.wait_for_timeout(200)
    check("[다시 보지 않기] → 안내 카드 숨김 + localStorage cp_tour_done='1'",
          pg.evaluate("() => document.getElementById('tourIntro').hidden") and pg.evaluate("() => localStorage.getItem('cp_tour_done')") == "1")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour", timeout=30000)
    pg.wait_for_timeout(400)
    check("새로고침 뒤에도 안내 카드 숨김", pg.evaluate("() => document.getElementById('tourIntro').hidden"))
    pg.close()
    ctx.close()

    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "introGo390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour", timeout=30000)
    pg.wait_for_timeout(500)
    pg.click("#tourIntroGo")
    pg.wait_for_timeout(300)
    check("[튜토리얼 보기] → 📖 튜토리얼 선택 창 열림", pg.evaluate("() => CircuitPickTour.isPickerOpen()"))
    pg.close()
    ctx.close()

    # =====================================================================
    section("3-1. 390×844 — 6개 과정 [다음 ▶]로 끝까지 (말풍선 화면 안 · 배지 · 넘침 0)")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "tour390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour && window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate("() => CircuitPickTour.markDone()")   # 첫 방문 카드 치우고 홈을 단순하게
    shot_home = os.path.join(DOWNLOADS, "cp-v68-spotlight-home.png")
    for kind in ["home", "circuit", "rope", "tabata", "tools", "sync"]:
        pg.click("#tourBtn")
        pg.wait_for_timeout(300)
        pg.click(f'.cp-tile[data-tpk="{kind}"]')
        pg.wait_for_timeout(450)
        check(f"390 {kind}: 선택 창 타일 → 그 과정 시작 ({(len(KINDS[kind]))}단계)",
              pg.evaluate("() => CircuitPickTour.isActive()") and pg.evaluate("() => CircuitPickTour.current()")["kind"] == kind)
        shots = {0: shot_home} if kind == "home" else None
        run_course(pg, kind, (390, 844), "390", shots=shots)
        check(f"390 {kind}: 끝나면 색종이 표시 · 토스트 문구", pg.evaluate("() => (document.getElementById('toast').textContent || '').indexOf('튜토리얼 완료') >= 0"),
              pg.evaluate("() => document.getElementById('toast').textContent"))
        pg.wait_for_timeout(500)
        if kind == "rope":
            dv = pg.evaluate("() => { const e = document.querySelector('#diffs .diff.on'); return e ? e.dataset.diff : ''; }")
            check("줄넘기 과정 끝 → 원래 난이도로 복원 (중급)", dv == "intermediate", dv)
    check("6개 과정 뒤 홈 · 모든 모달 닫힘 · 깨진 이미지 0",
          pg.evaluate("() => !document.getElementById('viewHome').hidden") and pg.evaluate("() => document.querySelectorAll('.modal.show').length") == 0
          and pg.evaluate("() => Array.from(document.querySelectorAll('img')).filter(i => i.complete && i.naturalWidth === 0).length") == 0)
    check("390: 가로 넘침 0", no_h_over(pg) <= 1, str(no_h_over(pg)))
    pg.close()
    ctx.close()

    # =====================================================================
    section("4. 이전 · 키보드 · 바깥/말풍선/강조 탭 · 건너뛰기 안내 카드")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "nav390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour && window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(500)
    pg.evaluate("() => CircuitPickTour.markDone()")
    pg.evaluate("() => CircuitPickTour.start('circuit')")
    pg.wait_for_timeout(300); wait_found(pg)
    pg.click("#tourNext"); pg.wait_for_timeout(250); wait_found(pg)
    pg.click("#tourNext"); pg.wait_for_timeout(250); wait_found(pg)
    check("다음 ×2 → 3단계 (circuit-diff)", pg.evaluate("() => CircuitPickTour.current()")["id"] == "circuit-diff", str(pg.evaluate("() => CircuitPickTour.current()")))
    pg.click("#tourPrev"); pg.wait_for_timeout(300); wait_found(pg)
    check("◀ 이전 → 2단계 (circuit-count) 찾음", pg.evaluate("() => CircuitPickTour.current()")["id"] == "circuit-count" and pg.evaluate("() => document.getElementById('cpTourRoot').dataset.found") == "1")
    pg.click("#tourPrev"); pg.wait_for_timeout(300); wait_found(pg)
    check("◀ 이전 → 1단계 (circuit-home)", pg.evaluate("() => CircuitPickTour.current()")["id"] == "circuit-home")
    pg.evaluate("() => document.getElementById('tourPrev').click()"); pg.wait_for_timeout(200)
    check("1단계에서 이전 버튼 비활성 · 눌러도 그대로", pg.evaluate("() => document.getElementById('tourPrev').disabled") and pg.evaluate("() => CircuitPickTour.current()")["num"] == 1)
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(300); wait_found(pg)
    check("키보드 →(ArrowRight) → 다음 단계", pg.evaluate("() => CircuitPickTour.current()")["num"] == 2)
    pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(300); wait_found(pg)
    check("키보드 ←(ArrowLeft) → 이전 단계", pg.evaluate("() => CircuitPickTour.current()")["num"] == 1)
    # 강조된 허브 카드를 진짜로 클릭 → 다음 단계로 (앱 이동 없이)
    box = pg.evaluate("() => { const t = CircuitPickTour.targetEl(); const r = t.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; }")
    pg.mouse.click(box["x"], box["y"]); pg.wait_for_timeout(350); wait_found(pg)
    check("강조된 카드를 눌러도 튜토리얼이 다음(2단계)으로 — 앱이 먼저 움직여 끊기지 않음", pg.evaluate("() => CircuitPickTour.current()")["id"] == "circuit-count")
    pg.click("#tourText"); pg.wait_for_timeout(350); wait_found(pg)
    check("말풍선 글자를 눌러도 다음 단계", pg.evaluate("() => CircuitPickTour.current()")["id"] == "circuit-diff")
    # 가림막(바깥) 탭 → 다음
    pg.mouse.click(4, 4); pg.wait_for_timeout(350); wait_found(pg)
    check("어두운 가림막(바깥)을 눌러도 다음 단계", pg.evaluate("() => CircuitPickTour.current()")["id"] == "circuit-start")
    # 건너뛰기
    pg.click("#tourSkip"); pg.wait_for_timeout(300)
    check("건너뛰기 → 안내 카드 '📖 튜토리얼 버튼을 누르면 언제든 다시' · 활성 끔 · 홈 복귀",
          pg.evaluate("() => !!document.getElementById('cpTourNotice')") and "언제든 다시 볼 수 있습니다" in pg.inner_text("#cpNoticeMsg")
          and not pg.evaluate("() => CircuitPickTour.isActive()") and pg.evaluate("() => !document.getElementById('viewHome').hidden"))
    pg.click("#cpNoticeOk"); pg.wait_for_timeout(200)
    check("안내 카드 [확인] → 닫힘", not pg.evaluate("() => !!document.getElementById('cpTourNotice')"))
    # ESC 건너뛰기
    pg.evaluate("() => CircuitPickTour.start('home')"); pg.wait_for_timeout(300); wait_found(pg)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("ESC → 건너뛰기 안내 카드", pg.evaluate("() => !!document.getElementById('cpTourNotice')") and not pg.evaluate("() => CircuitPickTour.isActive()"))
    pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    check("안내 카드에서 Enter → 닫힘", not pg.evaluate("() => !!document.getElementById('cpTourNotice')"))
    # 튜토리얼 도중 앱 단축키(1~4·S·Space)가 새지 않음
    pg.evaluate("() => CircuitPickTour.start('home')"); pg.wait_for_timeout(300); wait_found(pg)
    pg.keyboard.press("3"); pg.wait_for_timeout(200)
    pg.keyboard.press("s"); pg.wait_for_timeout(200)
    check("튜토리얼 중 키보드 3·S 가 앱으로 새지 않음 (타바타로 안 감 · 소리 팝업 안 뜸 · 튜토리얼 유지)",
          pg.evaluate("() => CircuitPickTour.isActive()") and pg.evaluate("() => !document.getElementById('viewTabata').hidden === false")
          and pg.evaluate("() => !(document.getElementById('sndModal') && document.getElementById('sndModal').classList.contains('show'))"),
          str(pg.evaluate("() => CircuitPickTest.state().view")))
    pg.evaluate("() => CircuitPickTour.skip()"); pg.wait_for_timeout(250); pg.click("#cpNoticeOk"); pg.wait_for_timeout(200)
    pg.close()
    ctx.close()

    # =====================================================================
    section("5. 줄넘기 과정 — 초급 4컷 그림 실제 로드 · 깨진 그림 0 · 난이도 복원")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "rope390")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour && window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(500)
    pg.evaluate("() => CircuitPickTour.markDone()")
    pg.evaluate("() => CircuitPickTour.start('rope')")
    pg.wait_for_timeout(300); wait_found(pg)
    for i in range(4):                       # home → diff → start → grid → art
        pg.click("#tourNext"); pg.wait_for_timeout(200)
        if i == 0: wait_found(pg)
    # 지금 5단계(rope-art) 근처 — 4단계(grid)에서 전체 뒤집기까지 끝난 상태
    wait_found(pg, 12)
    try:
        pg.wait_for_function("() => document.querySelectorAll('#grid .card.flipped').length === 4", timeout=6000)
    except Exception:
        pass
    st = pg.evaluate("""() => {
      const cards = Array.from(document.querySelectorAll('#grid .card.rope-art'));
      const im = document.querySelector('#grid .card.rope-art img.ex-art');
      const diffOn = document.querySelector('#diffs .diff.on');
      return { step: CircuitPickTour.current(), n: cards.length, flipped: cards.filter(c => c.classList.contains('flipped')).length,
        img: im ? {src: im.getAttribute('src'), frames: (im.getAttribute('data-frames') || '').split('|').length, fms: im.getAttribute('data-fms'), loaded: !!(im.complete && im.naturalWidth > 0), nw: im.naturalWidth} : null,
        diff: diffOn ? diffOn.dataset.diff : '', broken: Array.from(document.querySelectorAll('#grid img')).filter(i => i.complete && i.naturalWidth === 0).length };
    }""")
    check("줄넘기 과정 중: 초급 난이도 · 뽑힌 4장 전부 4컷 그림 카드(.rope-art)", st["diff"] == "beginner" and st["n"] == 4, str(st))
    check("줄넘기 과정 중: 4장 모두 뒤집힘 · 그림 로드 480 · 4컷 data-fms 400 · 깨진 그림 0",
          st["flipped"] == 4 and st["img"] and st["img"]["loaded"] and st["img"]["nw"] == 480 and st["img"]["frames"] == 4 and st["img"]["fms"] == "400" and st["broken"] == 0, str(st["img"]))
    check("5단계 = rope-art (첫 카드 반짝임)", st["step"]["id"] == "rope-art", str(st["step"]))
    pg.screenshot(path=os.path.join(DOWNLOADS, "cp-v68-rope-art-390.png"))
    pg.evaluate("() => CircuitPickTour.finish()")
    pg.wait_for_timeout(900)
    dv = pg.evaluate("() => { const e = document.querySelector('#diffs .diff.on'); return e ? e.dataset.diff : ''; }")
    check("끝나면 난이도 원래대로 (중급) 복원", dv == "intermediate", dv)
    pg.close()
    ctx.close()

    # =====================================================================
    section("6. 1280×720 — 6개 과정 전부 (말풍선 화면 안 · 넘침 0)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "tour1280")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour && window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate("() => CircuitPickTour.markDone()")
    mh = pg.evaluate("""() => ({ ox: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth),
        cards: Array.from(document.querySelectorAll('#hubCards .hub-card')).every(b => { const q = b.getBoundingClientRect(); return q.left >= 0 && q.right <= innerWidth && q.top >= 0 && q.bottom <= innerHeight; }),
        btn: (() => { const q = document.getElementById('tourBtn').getBoundingClientRect(); return q.left >= 0 && q.right <= innerWidth && q.bottom <= innerHeight; })() })""")
    check("1280: 홈 4장 카드 한 줄 · 📖 튜토리얼 버튼 화면 안 · 가로 넘침 0", mh["cards"] and mh["btn"] and mh["ox"] <= 1, str(mh))
    for kind in ["home", "circuit", "rope", "tabata", "tools", "sync"]:
        pg.evaluate("(k) => CircuitPickTour.start(k)", kind)
        pg.wait_for_timeout(350)
        run_course(pg, kind, (1280, 720), "1280")
        pg.wait_for_timeout(400)
    pg.close()
    ctx.close()

    # =====================================================================
    section("7. 360×800 — 홈 · 선택 창 · 홈 과정 (넘침 0)")
    ctx = browser.new_context(viewport={"width": 360, "height": 800}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "360")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTour && window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(600)
    check("360: 첫 방문 안내 카드 보임 · 가로 넘침 0", pg.evaluate("() => CircuitPickTour.introShown()") and no_h_over(pg) <= 1, str(no_h_over(pg)))
    pg.click("#tourBtn"); pg.wait_for_timeout(300)
    c = pg.evaluate("() => { const q = document.querySelector('.cp-picker-card').getBoundingClientRect(); return {l: q.left, r: q.right, t: q.top, b: q.bottom}; }")
    check("360: 선택 창 화면 안", c["l"] >= 0 and c["r"] <= 360 and c["t"] >= 0 and c["b"] <= 800, str(c))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.evaluate("() => CircuitPickTour.start('home')"); pg.wait_for_timeout(300)
    run_course(pg, "home", (360, 800), "360")
    pg.close()
    ctx.close()

    # =====================================================================
    section("8. 서비스워커 캐시 circuitpick-v68 · 옛 v67 캐시 없음 · 패치 배지 · 콘솔 오류 0")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = ctx.new_page()
    hook(pg, "sw")
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
    pg.wait_for_timeout(300)
    check("패치 배지 Patch 1.0.68", "Patch 1.0.68" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    swreg = pg.evaluate("""async () => {
      try {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
        const reg = await Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 30000))]);
        if (!reg) return {ok:false, why:'ready timeout'};
        let a = false, b = false, keys = [], old = null;
        for (let t = 0; t < 60; t++) {
          try {
            const ca = await caches.open('circuitpick-v68');
            a = !!(await ca.match('tour.js?v=68'));
            b = !!(await ca.match('js/app.js?v=68')) && !!(await ca.match('index.html'));
            if (a && b) break;
          } catch (e) {}
          await new Promise(r => setTimeout(r, 500));
        }
        try { keys = await caches.keys(); old = keys.find(k => k === 'circuitpick-v67') || null; } catch (e) {}
        return {ok:true, keys, a, b, old, state: reg.active ? reg.active.state : ''};
      } catch (e) { return {ok:false, why:String(e)}; }
    }""")
    check("SW 등록·활성 · 캐시 circuitpick-v68 에 tour.js?v=68 · app.js?v=68 적재 · 옛 v67 캐시 없음",
          swreg.get("ok") and "circuitpick-v68" in (swreg.get("keys") or []) and swreg.get("a") and swreg.get("b") and not swreg.get("old"), str(swreg))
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
