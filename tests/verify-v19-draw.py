#!/usr/bin/env python3
"""
CIRCUIT PICK v22 · 🎟️ 추억의 뽑기 — 등수마다 '몇 개 뽑혔는지'까지 + 시트(판) 여러 장·상단 배너·꽝 등수
------------------------------------------------------------
1) 단위 테스트(tests/index.html) 전부 통과
2) 홈: 4번째 메뉴가 🧰 도구, Patch 1.0.20 배지 겹침 없음
3) 도구 화면: 🎲 주사위 / 🎟️ 추억의 뽑기 서브 탭 · 주사위 기능 그대로(굴리기·범위)
4) 뽑기판: 5~6열(폰) · TV 한눈에, 1..N 번호가 모든 칸에 크게 보임(대비 4.5:1 이상)
5) 상단 배너(v20): 컨셉별 SVG 그림 1개만 보임 · 타이틀/칩/번호칸/요약이 배너 판 안에 ·
   PC 좌우 여백에 그림 · 폰 위아래 띠에 그림 · 판 배경 불투명(글자 가독)
6) 등수별 뽑기: 1·2·3등·나머지·꽝 — 오버레이 문구·등수·상품 + 등수별 효과음/폭죽 등급
   (꽝은 '아쉽네요!' + 폭죽·빛줄기 없음)
7) ⚙️ 설정: 5등급(1·2·3등·나머지·꽝) 이름·개수 입력 → 🔄 초기화(새 판 섞기)에서만 재정렬,
   컨셉(테마) 변경·설정 열고 닫기로는 판이 바뀌지 않음
8) 번호 입력 + 뽑기(Enter) · 이미 뽑힌 번호/범위 밖 안내
9) 3가지 테마(기본·크리스마스·할로윈) 전환
10) 당첨 오버레이 1·2·3번째 연속 열기 — iOS Safari '두 번째에 검은 화면' 회귀 방지
    (카드 opacity 1 · 크기 정상 · 기본 CSS에 opacity:0 없음)
11) 폰↔PC 실시간 연동(테스트 방 9919): 화면·도구·칸·오버레이·테마·새 판
11) 폰↔PC 실시간 연동(테스트 방 9919): 화면·도구·칸·오버레이·테마·새 판
13) v21: 시트(판) 여러 장 — 칩 전환·만들기·이름·독립 상태·삭제·새로고침 유지 + 폰↔PC 시트 동기화
13-1) v22: 등수마다 '뽑힘' 수 — 남음과 함께 한 칩에 · 뽑을 때마다 +1 · 초기화 0 · 시트별로 따로 · 폰↔PC 동일
12) 가로 넘침 0px · 콘솔 오류 0 · 스크린샷(기본/크리스마스/할로윈 TV · 폰 · 시트)

실행:
  python3 tests/verify-v19-draw.py                    # 로컬 (127.0.0.1)
  python3 tests/verify-v19-draw.py https://.../       # 라이브
"""
import functools
import http.server
import json
import mimetypes
import os
import re
import socketserver
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
# index.html 의 ● Patch 1.0.N 배지를 그대로 읽어 버전이 올라가도 검증이 따라간다
PATCH_TAG = re.search(r"Patch 1\.0\.(\d+)", open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()).group(0)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")

PORT = 8834
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)
TEST_ROOM = "9919"

results = []
T0 = time.time()


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


def section(t):
    print(f"\n[{time.time() - T0:5.1f}s] " + "=" * 70 + "\n" + t + "\n" + "=" * 70)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


NO_OVERFLOW = """() => {
    const d = document.documentElement, b = document.body;
    return {
        w: Math.max(d.scrollWidth, b.scrollWidth), h: Math.max(d.scrollHeight, b.scrollHeight),
        iw: Math.ceil(window.innerWidth), ih: Math.ceil(window.innerHeight)
    };
}"""


def no_overflow(page):
    o = page.evaluate(NO_OVERFLOW)
    return o["w"] <= o["iw"] + 1 and o["h"] <= o["ih"] + 1, o


def open_app(browser, base, w, h, mobile=False):
    ctx = browser.new_context(
        viewport={"width": w, "height": h},
        device_scale_factor=2 if mobile else 1,
        is_mobile=mobile, has_touch=mobile,
    )
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.goto(base, wait_until="load")
    page.wait_for_function("() => window.CircuitPickTest && window.CircuitPickTest.state", timeout=15000)
    page.wait_for_timeout(400)
    return ctx, page, errs


def enter_draw(page):
    if page.evaluate("() => CircuitPickTest.state().view") != "home":
        page.click("#backBtn")
        page.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=6000)
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    page.click("#toolsTabs .tool-tab[data-tool='draw']")
    page.wait_for_function("() => CircuitPickTest.state().tool === 'draw'", timeout=5000)
    page.wait_for_timeout(350)


def check_home(page, label, shot=None):
    cards = page.locator("#hubCards .hub-card")
    check(f"{label} 홈 메뉴 카드 4장", cards.count() == 4, f"실제 {cards.count()}")
    names = page.eval_on_selector_all("#hubCards .hub-card .hub-txt b", "els => els.map(e => e.textContent.trim())")
    check(f"{label} 4번째 메뉴가 '도구'", names[3:] == ["도구"], str(names))
    badge = page.locator("#patchRefresh")
    check(f"{label} Patch {PATCH_TAG} 배지", PATCH_TAG in badge.inner_text(), badge.inner_text())
    b = badge.bounding_box()
    c = cards.nth(3).bounding_box()
    check(f"{label} 배지가 4번째 카드 아래에 겹침 없이", b and c and b["y"] >= c["y"] + c["height"] - 1,
          f"badge={b} card={c}")
    ok, o = no_overflow(page)
    check(f"{label} 가로·세로 넘침 없음", ok, str(o))
    if shot:
        page.screenshot(path=shot)
        print("    📸 " + shot)


def check_tools_menu(page, label, shot=None):
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    page.wait_for_timeout(300)
    st = page.evaluate("() => CircuitPickTest.state()")
    check(f"{label} 도구 화면(주사위 탭) 진입", st["view"] == "dice" and st["tool"] == "dice", str(st["tool"]))
    tabs = page.eval_on_selector_all("#toolsTabs .tool-tab", "els => els.map(e => e.textContent.trim())")
    check(f"{label} 서브 탭 2개 (주사위·추억의 뽑기)", len(tabs) == 2 and "주사위" in tabs[0] and "추억의 뽑기" in tabs[1], str(tabs))
    check(f"{label} 주사위 화면이 보임", page.is_visible("#viewDice"))
    check(f"{label} '주사위 돌리기' 버튼 있음", page.is_visible("#diceRollBtn"))
    # 주사위 기능 그대로
    page.click("#diceRange .dice-chip[data-max='10']")
    page.wait_for_timeout(150)
    page.click("#diceRollBtn")
    page.wait_for_function("() => CircuitPickTest.state().dice.resultShown && !CircuitPickTest.state().dice.rolling", timeout=6000)
    d = page.evaluate("() => CircuitPickTest.state().dice")
    check(f"{label} 주사위 1~10 결과 유지", 1 <= d["value"] <= 10 and d["numMode"] and d["min"] == 1 and d["max"] == 10, str(d))
    check(f"{label} 주사위 결과 1.0~2.0초", 1000 <= d["lastMs"] <= 2000, f"lastMs={d['lastMs']}")
    page.click("#diceRange .dice-chip[data-max='6']")
    page.wait_for_timeout(150)
    ok, o = no_overflow(page)
    check(f"{label} 도구(주사위) 넘침 없음", ok, str(o))
    if shot:
        page.screenshot(path=shot)
        print("    📸 " + shot)


CONTRAST_JS = r"""() => {
  function rgb(s){
    s = String(s||'').trim();
    let m = s.match(/^#([0-9a-f]{6})$/i);
    if (m) return [parseInt(m[1].slice(0,2),16), parseInt(m[1].slice(2,4),16), parseInt(m[1].slice(4,6),16)];
    m = s.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    if (m) return [+m[1], +m[2], +m[3]];
    return null;
  }
  function lum(c){
    const a = c.map(v => { v /= 255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); });
    return 0.2126*a[0] + 0.7152*a[1] + 0.0722*a[2];
  }
  function ratio(a, b){
    const la = lum(a), lb = lum(b);
    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
  }
  const vd = document.querySelector('#viewDraw');
  const cs = getComputedStyle(vd);
  const numColor = rgb(getComputedStyle(document.querySelector('#drawGrid .draw-cell .dc-no') || vd).color);
  const t1 = rgb(cs.getPropertyValue('--d-tile1'));
  const t2 = rgb(cs.getPropertyValue('--d-tile2'));
  const out = { numColor: numColor, tile1: t1, tile2: t2 };
  if (numColor && t1 && t2) out.ratio = Math.min(ratio(numColor, t1), ratio(numColor, t2));
  return out;
}"""


def theme_contrast(page):
    return page.evaluate(CONTRAST_JS)


HERO_JS = r"""() => {
  const v = document.querySelector('#viewDraw');
  const hero = document.querySelector('#drawHero');
  const plate = document.querySelector('.draw-hero-in');
  if (!v || !hero || !plate) return {missing: true};
  const art = [].slice.call(document.querySelectorAll('#drawHero .dh-scene'));
  const shown = art.filter(s => getComputedStyle(s).display !== 'none');
  const r = e => { const b = e.getBoundingClientRect(); return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height)}; };
  const hr = r(hero), pr = r(plate);
  const cs = getComputedStyle(plate);
  const alpha = (() => {
    const m = String(cs.backgroundColor).match(/rgba?\(([^)]+)\)/);
    if (!m) return 1;
    const parts = m[1].split(',').map(v => parseFloat(v));
    return parts.length > 3 ? parts[3] : 1;
  })();
  return {
    theme: v.dataset.theme,
    scenes: art.length,
    shown: shown.map(s => s.dataset.scene),
    hero: hr, plate: pr,
    sideLeft: Math.round(pr.x - hr.x),
    sideRight: Math.round((hr.x + hr.w) - (pr.x + pr.w)),
    bandTop: Math.round(pr.y - hr.y),
    bandBottom: Math.round((hr.y + hr.h) - (pr.y + pr.h)),
    plateAlpha: alpha,
    plateBg: cs.backgroundColor,
    title: r(document.querySelector('#drawTitle')),
    themes: r(document.querySelector('#drawThemes')),
    cfg: r(document.querySelector('#drawCfgBtn')),
    pick: r(document.querySelector('#drawPickForm')),
    sum: r(document.querySelector('#drawSum')),
    heroBg: getComputedStyle(hero).backgroundImage.slice(0, 60)
  };
}"""


def inside(child, parent, pad=2):
    return (child["x"] >= parent["x"] - pad and child["y"] >= parent["y"] - pad and
            child["x"] + child["w"] <= parent["x"] + parent["w"] + pad and
            child["y"] + child["h"] <= parent["y"] + parent["h"] + pad)


def check_hero(page, label, shots=None):
    """v20 상단 배너: 컨셉 그림 + 판 안의 조작부 (PC 좌우 · 폰 위아래에 그림)"""
    phone = page.evaluate("() => innerWidth") < 700
    for th in ("classic", "christmas", "halloween"):
        page.click(f"#drawThemes .draw-theme[data-theme='{th}']")
        page.wait_for_timeout(320)
        h = page.evaluate(HERO_JS)
        check(f"{label} {th} 배너 있음", not h.get("missing") and h["hero"]["w"] > 200, str(h.get("hero")))
        check(f"{label} {th} 그림 3종 중 1종만 보임", h["scenes"] == 3 and h["shown"] == [th], str(h["shown"]))
        check(f"{label} {th} 배너에 컨셉 색", "gradient" in h["heroBg"], h["heroBg"])
        check(f"{label} {th} 타이틀·칩·번호칸·요약이 판 안에",
              all(inside(h[k], h["plate"]) for k in ("title", "themes", "pick", "sum")),
              json.dumps({k: h[k] for k in ("title", "themes", "pick", "sum", "plate")}, ensure_ascii=False))
        check(f"{label} {th} 판 배경 불투명(글자 가독)", h["plateAlpha"] >= 0.6, f"alpha={h['plateAlpha']}")
        if phone:
            check(f"{label} {th} 폰: 배너 위아래에 그림 띠 ({h['bandTop']}/{h['bandBottom']}px)",
                  h["bandTop"] >= 12 and h["bandBottom"] >= 10, f"{h['bandTop']}/{h['bandBottom']}")
        else:
            check(f"{label} {th} PC: 판 좌우에 그림 여백 ({h['sideLeft']}/{h['sideRight']}px)",
                  h["sideLeft"] >= 150 and h["sideRight"] >= 150, f"{h['sideLeft']}/{h['sideRight']}")
            check(f"{label} {th} PC: 그림 여백이 화면의 1/5 이상",
                  (h["sideLeft"] + h["sideRight"]) >= h["hero"]["w"] * 0.34,
                  f"{h['sideLeft'] + h['sideRight']} / {h['hero']['w']}")
        ok, o = no_overflow(page)
        check(f"{label} {th} 배너 넘침 없음", ok, str(o))
        if shots and th in shots:
            page.screenshot(path=shots[th])
            print("    📸 " + shots[th])
    page.click("#drawThemes .draw-theme[data-theme='classic']")
    page.wait_for_timeout(250)


def check_draw(page, label, shot=None, xmas_shot=None, hero_shots=None):
    enter_draw(page)
    st = page.evaluate("() => CircuitPickTest.state()")
    d = st["draw"]
    check(f"{label} 뽑기판 진입", st["tool"] == "draw" and page.is_visible("#viewDraw"))
    check(f"{label} 기본 테마(문방구) + 큰 타이틀", d["theme"] == "classic" and "추억의 뽑기" in page.inner_text("#drawTitle"),
          page.inner_text("#drawTitle"))
    check(f"{label} 기본 50칸 (1+3+6+40)", d["n"] == 50, f"n={d['n']}")
    check(f"{label} 칸마다 번호 1..N", [c["no"] for c in d["cells"]] == [str(i + 1) for i in range(d["n"])],
          str([c["no"] for c in d["cells"]][:8]))
    widths = [c["w"] for c in d["cells"]]
    check(f"{label} 칸 크기 고름 (최소 {min(widths):.0f}px)", min(widths) >= 40, str(widths[:5]))
    fs = [c["fs"] for c in d["cells"]]
    need = 14 if page.evaluate("() => innerWidth") < 700 else 18
    check(f"{label} 번호 글씨 크게 ({min(fs):.1f}px ≥ {need})", min(fs) >= need, str(fs[:6]))
    con = theme_contrast(page)
    check(f"{label} 번호 대비 4.5:1 이상 (기본 테마)", con.get("ratio", 0) >= 4.5, str(con))
    if page.evaluate("() => innerWidth") < 700:
        check(f"{label} 폰 5~6열", 5 <= d["cols"] <= 6, f"cols={d['cols']}")
    else:
        check(f"{label} TV 한눈에 (8열 이상)", d["cols"] >= 8, f"cols={d['cols']}")
    check(f"{label} 남은 현황 한 줄 요약", page.is_visible("#drawSum") and "남은" in page.inner_text("#drawSum"),
          page.inner_text("#drawSum"))
    check(f"{label} 설정 입력칸은 평소에 안 보임", not page.is_visible("#drawCfgModal .dcg-rows"))
    ok, o = no_overflow(page)
    check(f"{label} 뽑기판 넘침 없음", ok, str(o))
    if shot:
        page.screenshot(path=shot)
        print("    📸 " + shot)
    check_hero(page, label, shots=hero_shots)


def board_of(page):
    return page.evaluate("() => CircuitPickTest.state().draw.board")


def first_unopened(page, rank, skip=None):
    st = page.evaluate("() => CircuitPickTest.state().draw")
    skip = skip or []
    for i, ch in enumerate(st["board"]):
        if int(ch) == rank and st["open"][i] == "0" and (i + 1) not in skip:
            return i + 1
    return None


def check_prizes(page, label, shot_first=None):
    shapes = {0: ("1등", "first", 90), 1: ("2등", "second", 50), 2: ("3등", "third", 20),
              3: ("나머지", "rest", 0), 4: ("꽝", "blank", 0)}
    for rank, (rank_txt, fx, min_conf) in shapes.items():
        num = first_unopened(page, rank)
        if num is None:
            check(f"{label} {rank_txt} 칸 찾기", False, "해당 등수 칸 없음")
            continue
        page.click(f"#drawGrid .draw-cell[data-i='{num - 1}']")
        page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=4000)
        page.wait_for_timeout(260)
        st = page.evaluate("() => CircuitPickTest.state().draw")
        ov = st["overlay"]
        name = st["names"][rank]
        want_title = "아쉽네요!" if rank == 4 else "축하합니다!"
        check(f"{label} {rank_txt} 오버레이 '{want_title}' + 상품", ov["title"] == want_title and ov["prize"] == name,
              json.dumps(ov, ensure_ascii=False))
        check(f"{label} {rank_txt} 등수 배지", ov["rank"] == rank_txt, ov["rank"])
        check(f"{label} {rank_txt} 뽑은 번호 표시", str(num) in ov["no"], ov["no"])
        check(f"{label} {rank_txt} 등수별 연출 ({fx})", fx in ov["fx"], ov["fx"])
        if rank == 4:
            check(f"{label} {rank_txt} 폭죽·빛줄기 없음", ov["confetti"] == 0 and "fx-blank" in ov["fx"], ov["fx"])
            page.click("#drawOvOk")
            page.wait_for_function("() => !CircuitPickTest.state().draw.overlay.shown", timeout=4000)
            st2 = page.evaluate("() => CircuitPickTest.state().draw")
            check(f"{label} {rank_txt} 칸이 뜯어진 모습 + 문구", st2["cells"][num - 1]["opened"] and
                  st2["cells"][num - 1]["prize"] == name, json.dumps(st2["cells"][num - 1], ensure_ascii=False))
            continue
        check(f"{label} {rank_txt} 폭죽 {min_conf}개 이상", ov["confetti"] >= min_conf, f"실제 {ov['confetti']}")
        check(f"{label} {rank_txt} 등수별 효과음", st["lastSfx"] == f"drawPrize:{rank}", str(st["lastSfx"]))
        ok, o = no_overflow(page)
        check(f"{label} {rank_txt} 오버레이 넘침 없음", ok, str(o))
        if rank == 0 and shot_first:
            page.wait_for_timeout(600)  # 폭죽이 화면에 내려온 뒤
            page.screenshot(path=shot_first)
            print("    📸 " + shot_first)
        page.click("#drawOvOk")
        page.wait_for_function("() => !CircuitPickTest.state().draw.overlay.shown", timeout=4000)
        st2 = page.evaluate("() => CircuitPickTest.state().draw")
        check(f"{label} {rank_txt} 칸이 뜯어진 모습 + 등수/상품", st2["cells"][num - 1]["opened"] and
              st2["cells"][num - 1]["prize"] == name, json.dumps(st2["cells"][num - 1], ensure_ascii=False))

    # 이미 뽑힌 칸을 다시 눌러도 다시 뽑히지 않음
    st = page.evaluate("() => CircuitPickTest.state().draw")
    opened_no = st["opened"][0]
    before = len(st["opened"])
    page.click(f"#drawGrid .draw-cell[data-i='{opened_no - 1}']")
    page.wait_for_timeout(250)
    after = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 뽑힌 칸 재터치 방지", len(after["opened"]) == before and not after["overlay"]["shown"],
          f"{before} → {len(after['opened'])}")


def pick(page, num, close=True):
    """번호 입력으로 한 칸 뽑고 오버레이를 닫습니다."""
    page.fill("#drawPickNo", str(num))
    page.click("#drawPickBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
    page.wait_for_timeout(220)
    if close:
        page.click("#drawOvOk")
        page.wait_for_function("() => !CircuitPickTest.state().draw.overlay.shown", timeout=4000)
        page.wait_for_timeout(180)


def new_board(page):
    """⚙️ 설정 → 🔄 초기화(새 판 섞기)로 뽑은 칸 0부터."""
    page.click("#drawCfgBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    page.click("#drawNewBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=6000)
    page.wait_for_timeout(350)


def check_picked(page, label, shots=None):
    """v22: 등수마다 '몇 개 뽑혔는지' — 남은 수와 함께 보이고, 뽑을 때마다 +1 · 초기화 0 · 시트별로 따로"""
    enter_draw(page)
    new_board(page)
    st = page.evaluate("() => CircuitPickTest.state().draw")
    s = st["sum"]
    rank_names = ["1등", "2등", "3등", "나머지", "꽝"]
    check(f"{label} 요약 줄에 '남은'과 '뽑힘'이 같이", "남은" in s["text"] and "뽑힘" in s["text"], s["text"])
    check(f"{label} 등수 칩 5개 (1·2·3등·나머지·꽝)",
          len(s["chips"]) == 5 and [c["rank"] for c in s["chips"]] == rank_names,
          str([c["rank"] for c in s["chips"]]))
    check(f"{label} 칩마다 남은 수 = 상태값", [c["left"] for c in s["chips"]] == st["remaining"],
          f"{ [c['left'] for c in s['chips']] } / {st['remaining']}")
    check(f"{label} 칩마다 뽑힌 수 = 상태값", [c["pick"] for c in s["chips"]] == st["picked"],
          f"{ [c['pick'] for c in s['chips']] } / {st['picked']}")
    check(f"{label} 초기화한 판은 뽑힘 0", st["picked"] == [0, 0, 0, 0, 0] and st["pickedAll"] == 0,
          f"{st['picked']} / {st['pickedAll']}")
    check(f"{label} 칩 5개가 한 줄 · 잘림·넘침 없음",
          s["rows"] == 1 and s["cut"] <= 0 and all(c["cut"] <= 0 and c["inside"] and c["h"] >= 20 for c in s["chips"]),
          json.dumps(s, ensure_ascii=False)[:300])

    # 등수마다 한 칸씩 뽑기 → 그 등수의 '뽑힘'만 +1, '남음'은 -1
    before = page.evaluate("() => CircuitPickTest.state().draw")
    for r in range(5):
        num = first_unopened(page, r)
        if num is None:
            check(f"{label} {rank_names[r]} 칸 찾기", False, "해당 등수 칸 없음")
            continue
        pick(page, num)
        st2 = page.evaluate("() => CircuitPickTest.state().draw")
        ch = st2["sum"]["chips"][r]
        want_pick = before["picked"][r] + 1
        want_left = before["remaining"][r] - 1
        check(f"{label} {rank_names[r]} 뽑으면 그 등수 '뽑힘' {want_pick} · '남음' {want_left}",
              st2["picked"][r] == want_pick and st2["remaining"][r] == want_left and
              ch["pick"] == want_pick and ch["left"] == want_left,
              f"뽑힘 {st2['picked']} / 남음 {st2['remaining']} / 칩 {ch}")
        others = [st2["picked"][k] for k in range(5) if k != r]
        check(f"{label} {rank_names[r]} 다른 등수 '뽑힘'은 그대로",
              others == [before["picked"][k] for k in range(5) if k != r], f"{others}")
        check(f"{label} {rank_names[r]} 전체 뽑힘 {before['pickedAll'] + 1}개",
              st2["pickedAll"] == before["pickedAll"] + 1 and
              (f"뽑힘 {before['pickedAll'] + 1}" in st2["sum"]["text"] or "뽑힘" in st2["sum"]["text"]),
              st2["sum"]["text"])
        before = st2

    st3 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 5칸 뽑은 뒤 뽑힌 수 합 = 5", sum(st3["picked"]) == 5 and st3["pickedAll"] == 5,
          f"{st3['picked']} / {st3['pickedAll']}")
    check(f"{label} 뽑힘+남음 = 판 전체 칸수",
          all(st3["picked"][r] + st3["remaining"][r] == st3["sum"]["chips"][r]["left"] + st3["picked"][r]
              for r in range(5)) and sum(st3["picked"]) + st3["left"] == st3["n"],
          f"{st3['picked']} + {st3['left']} / {st3['n']}")
    ok, o = no_overflow(page)
    check(f"{label} 뽑은 뒤 요약 넘침 없음", ok, str(o))
    if shots and "picked" in shots:
        page.screenshot(path=shots["picked"])
        print("    📸 " + shots["picked"])

    # 🔄 초기화 → 뽑힘 0
    new_board(page)
    st4 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 🔄 초기화하면 뽑힌 수 0",
          st4["picked"] == [0, 0, 0, 0, 0] and [c["pick"] for c in st4["sum"]["chips"]] == [0, 0, 0, 0, 0],
          f"{st4['picked']} / {[c['pick'] for c in st4['sum']['chips']]}")
    check(f"{label} 초기화하면 '뽑힘' 강조도 사라짐", not any(c["on"] for c in st4["sum"]["chips"]),
          json.dumps(st4["sum"]["chips"], ensure_ascii=False)[:200])

    # 시트별로 따로: 이 시트에서 2칸 → 새 시트는 0 → 돌아오면 다시 2칸
    for n in range(2):
        num = first_unopened(page, 3)
        pick(page, num)
    mine = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 시트A 나머지 2개 뽑힘", mine["picked"][3] == 2 and mine["pickedAll"] == 2, str(mine["picked"]))
    sheet_a = mine["sheetId"]
    page.click("#drawSheets .draw-sheet.add")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    page.wait_for_timeout(250)
    page.click("#drawCfgBack")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=4000)
    page.wait_for_timeout(300)
    st5 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 새 시트는 뽑힘 0", st5["sheetId"] != sheet_a and st5["picked"] == [0, 0, 0, 0, 0],
          f"{st5['sheetId']} {st5['picked']}")
    num = first_unopened(page, 0)
    pick(page, num)
    st6 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 새 시트 1등 1개 뽑힘", st6["picked"] == [1, 0, 0, 0, 0], str(st6["picked"]))
    page.click(f"#drawSheets .draw-sheet[data-sheet='{sheet_a}']")
    page.wait_for_timeout(400)
    st7 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 시트 전환하면 그 시트의 뽑힌 수로",
          st7["sheetId"] == sheet_a and st7["picked"][3] == 2 and st7["picked"][0] == 0 and
          [c["pick"] for c in st7["sum"]["chips"]] == st7["picked"],
          f"{st7['picked']} / {[c['pick'] for c in st7['sum']['chips']]}")
    ok, o = no_overflow(page)
    check(f"{label} 시트 전환 뒤 요약 넘침 없음", ok, str(o))


CARD_JS = """() => {
  const c = document.querySelector('#drawOvCard');
  if (!c) return {missing: true};
  const cs = getComputedStyle(c);
  const b = c.getBoundingClientRect();
  const base = getComputedStyle(document.querySelector('#drawOv'));
  return {
    op: cs.opacity,
    anim: cs.animationName,
    w: Math.round(b.width), h: Math.round(b.height),
    x: Math.round(b.x), y: Math.round(b.y),
    ovOp: base.opacity,
    visible: document.querySelector('#drawOv').hidden === false
  };
}"""


def check_overlay_reopen(page, label):
    """아이폰 사파리에서 '두 번째 뽑기 = 검은 화면'이던 문제 회귀 방지.
    - .ov-card 기본 상태가 opacity:1 (애니메이션은 .show 일 때만)
    - 1·2·3번째로 열어도 카드가 불투명하고 크기가 정상
    """
    base_css = page.evaluate("""() => {
      for (const sheet of document.styleSheets) {
        let rules = [];
        try { rules = sheet.cssRules; } catch (e) { continue; }
        for (const r of rules) {
          if (r.selectorText === '.ov-card' && r.style && r.style.opacity) return r.style.opacity;
        }
      }
      return null;
    }""")
    check(f"{label} .ov-card 기본 CSS에 opacity:0 없음", base_css in (None, "", "1"), str(base_css))

    for k in (1, 2, 3):
        num = None
        for rank in (0, 1, 2, 3, 4):
            num = first_unopened(page, rank)
            if num:
                break
        page.fill("#drawPickNo", str(num))
        page.click("#drawPickBtn")
        page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
        page.wait_for_timeout(620)   # ovPop(.46s) 이 끝난 뒤 상태
        c = page.evaluate(CARD_JS)
        check(f"{label} {k}번째 당첨 카드가 보임 (opacity 1)", c.get("op") == "1", json.dumps(c, ensure_ascii=False))
        check(f"{label} {k}번째 당첨 카드 크기 정상", c.get("w", 0) > 200 and c.get("h", 0) > 150,
              f"{c.get('w')}x{c.get('h')}")
        ok, o = no_overflow(page)
        check(f"{label} {k}번째 당첨 화면 넘침 없음", ok, str(o))
        page.click("#drawOvOk")
        page.wait_for_function("() => !CircuitPickTest.state().draw.overlay.shown", timeout=5000)
        page.wait_for_timeout(340)
        after = page.evaluate(CARD_JS)
        check(f"{label} {k}번째 닫힘 (hidden)", after.get("visible") is False, json.dumps(after, ensure_ascii=False))


def check_input(page, label):
    st = page.evaluate("() => CircuitPickTest.state().draw")
    n = st["n"]
    opened = st["opened"][0]
    # 이미 뽑힌 번호
    page.fill("#drawPickNo", str(opened))
    page.click("#drawPickBtn")
    page.wait_for_timeout(250)
    check(f"{label} 이미 뽑힌 번호 안내", page.inner_text("#toast") == "이미 뽑힌 번호예요!", page.inner_text("#toast"))
    check(f"{label} 이미 뽑힌 번호는 오버레이 없음", not page.evaluate("() => CircuitPickTest.state().draw.overlay.shown"))
    # 범위 밖
    page.fill("#drawPickNo", str(n + 7))
    page.click("#drawPickBtn")
    page.wait_for_timeout(250)
    check(f"{label} 범위 밖 안내", page.inner_text("#toast") == f"1~{n}번 사이로 입력해 주세요", page.inner_text("#toast"))
    page.fill("#drawPickNo", "0")
    page.click("#drawPickBtn")
    page.wait_for_timeout(200)
    check(f"{label} 0번도 범위 밖 안내", page.inner_text("#toast") == f"1~{n}번 사이로 입력해 주세요", page.inner_text("#toast"))
    # 정상 번호 + Enter
    num = first_unopened(page, 3, skip=page.evaluate("() => CircuitPickTest.state().draw.opened"))
    page.fill("#drawPickNo", str(num))
    page.press("#drawPickNo", "Enter")
    page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=4000)
    st2 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 번호 입력 + Enter로 뽑기", num in st2["opened"] and str(num) in st2["overlay"]["no"],
          json.dumps(st2["overlay"], ensure_ascii=False))
    check(f"{label} 뽑은 뒤 입력칸 비움", page.input_value("#drawPickNo") == "", page.input_value("#drawPickNo"))
    page.click("#drawOvOk")
    page.wait_for_function("() => !CircuitPickTest.state().draw.overlay.shown", timeout=4000)


def check_settings(page, label):
    board_before = board_of(page)
    opened_before = page.evaluate("() => CircuitPickTest.state().draw.opened")
    page.click("#drawCfgBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=4000)
    check(f"{label} ⚙️ 설정 열림", page.is_visible("#drawCfgModal .dcg-rows"))
    check(f"{label} 1~4등 + 꽝 이름·개수 입력칸",
          all(page.is_visible(f"#drawName{i}") and page.is_visible(f"#drawCnt{i}") for i in range(5)))
    check(f"{label} 꽝 행 라벨", "꽝" in page.inner_text("#drawCfgModal .dcg-row[data-rank='4']"),
          page.inner_text("#drawCfgModal .dcg-row[data-rank='4']")[:40])
    check(f"{label} 현재 값 그대로 (1·3·6·30·10)",
          [page.input_value(f"#drawCnt{i}") for i in range(5)] == ["1", "3", "6", "30", "10"],
          str([page.input_value(f"#drawCnt{i}") for i in range(5)]))
    check(f"{label} 꽝 기본 문구", page.input_value("#drawName4") == "다음 기회에!", page.input_value("#drawName4"))
    check(f"{label} '🔄 초기화 (새 판 섞기)' 버튼", "초기화" in page.inner_text("#drawNewBtn"), page.inner_text("#drawNewBtn"))

    # 이름·개수 바꾸기
    page.fill("#drawName0", "황금 티켓")
    page.fill("#drawCnt0", "2")
    page.press("#drawCnt0", "Tab")
    page.wait_for_timeout(200)
    page.fill("#drawCnt1", "4")
    page.press("#drawCnt1", "Tab")
    page.wait_for_timeout(200)
    page.fill("#drawCnt2", "6")
    page.press("#drawCnt2", "Tab")
    page.wait_for_timeout(200)
    page.fill("#drawCnt3", "26")
    page.press("#drawCnt3", "Tab")
    page.wait_for_timeout(200)
    page.fill("#drawName4", "꽝! 다음 기회에")
    page.press("#drawName4", "Tab")
    page.wait_for_timeout(200)
    page.fill("#drawCnt4", "12")
    page.press("#drawCnt4", "Tab")
    page.wait_for_timeout(300)
    st = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 바꾼 이름·개수 저장",
          st["names"][0] == "황금 티켓" and st["names"][4] == "꽝! 다음 기회에" and st["counts"] == [2, 4, 6, 26, 12],
          str(st["counts"]) + " / " + str(st["names"][4]))
    check(f"{label} 설정만 바꿔도 판은 그대로", board_of(page) == board_before)

    # 닫았다 열어도 그대로
    page.click("#drawCfgBack")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=4000)
    page.wait_for_timeout(250)
    check(f"{label} ← 돌아가기로 뽑기판 복귀", page.is_visible("#drawGrid") and not page.is_visible("#drawCfgModal .dcg-rows"))
    check(f"{label} 설정 열고 닫아도 판·뽑은 칸 그대로",
          board_of(page) == board_before and page.evaluate("() => CircuitPickTest.state().draw.opened") == opened_before)

    # 테마만 바꿔도 재정렬 없음
    for th in ("christmas", "halloween", "classic"):
        page.click(f"#drawThemes .draw-theme[data-theme='{th}']")
        page.wait_for_timeout(220)
        check(f"{label} 컨셉 {th} 전환해도 판 그대로", board_of(page) == board_before)

    # 🔄 초기화에서만 새로 섞임
    page.click("#drawCfgBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=4000)
    page.click("#drawNewBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=5000)
    page.wait_for_timeout(350)
    st = page.evaluate("() => CircuitPickTest.state().draw")
    counts = [st["board"].count(str(r)) for r in range(5)]
    check(f"{label} 🔄 초기화로 등수/개수대로 새로 섞임 (꽝 12칸 포함)", counts == [2, 4, 6, 26, 12] and st["n"] == 50,
          str(counts))
    check(f"{label} 초기화 뒤 뽑은 칸 없음", st["opened"] == [], str(st["opened"]))
    check(f"{label} 초기화 뒤 판이 실제로 달라짐", st["board"] != board_before)
    sum_txt = page.inner_text("#drawSum")
    sum_title = page.eval_on_selector("#drawSum .ds.r0", "e => e.getAttribute('title')")
    check(f"{label} 바꾼 상품 이름이 요약에 반영", "황금 티켓" in sum_txt or sum_title == "황금 티켓", f"{sum_txt} / {sum_title}")
    check(f"{label} 요약 줄에 꽝 남은 개수", "꽝" in sum_txt and "12" in sum_txt, sum_txt)
    check(f"{label} 칸 번호는 다시 1..N", [c["no"] for c in st["cells"]] == [str(i + 1) for i in range(50)], "번호")


def check_themes(page, label, xmas_shot=None, hal_shot=None):
    titles = {"classic": "추억의 뽑기", "christmas": "크리스마스 뽑기", "halloween": "할로윈 뽑기"}
    for th, title in titles.items():
        page.click(f"#drawThemes .draw-theme[data-theme='{th}']")
        page.wait_for_timeout(300)
        st = page.evaluate("() => CircuitPickTest.state().draw")
        check(f"{label} {th} 테마 적용 (data-theme)", st["theme"] == th and st["themeAttr"] == th, st["themeAttr"])
        check(f"{label} {th} 타이틀 문구", title in page.inner_text("#drawTitle"), page.inner_text("#drawTitle"))
        nums = [c["no"] for c in st["cells"]]
        check(f"{label} {th} 칸마다 번호 그대로", nums == [str(i + 1) for i in range(st["n"])], str(nums[:5]))
        need = 14 if page.evaluate("() => innerWidth") < 700 else 18
        fs = [c["fs"] for c in st["cells"]]
        check(f"{label} {th} 번호 크기 유지 ({min(fs):.1f}px)", min(fs) >= need, str(fs[:5]))
        con = theme_contrast(page)
        check(f"{label} {th} 번호 대비 4.5:1 이상", con.get("ratio", 0) >= 4.5, str(con))
        if th == "christmas" and xmas_shot:
            page.screenshot(path=xmas_shot)
            print("    📸 " + xmas_shot)
        if th == "halloween" and hal_shot:
            page.screenshot(path=hal_shot)
            print("    📸 " + hal_shot)
    page.click("#drawThemes .draw-theme[data-theme='classic']")
    page.wait_for_timeout(250)


SHEETS_JS = r"""() => {
  const box = document.querySelector('#drawSheets');
  const chips = [].slice.call(box.querySelectorAll('.draw-sheet')).map(b => {
    const r = b.getBoundingClientRect();
    return {id: b.dataset.sheet || '', title: b.textContent.trim(), on: b.classList.contains('on'),
            add: b.classList.contains('add'), w: Math.round(r.width), h: Math.round(r.height),
            inView: r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1,
            cut: b.scrollWidth - b.clientWidth};
  });
  const badge = document.querySelector('#drawSheetName');
  return {chips: chips, n: chips.filter(c => !c.add).length, badge: badge ? badge.textContent.trim() : '',
          boxOverflow: box.scrollWidth - box.clientWidth, boxIn: (() => {
            const r = box.getBoundingClientRect();
            return r.left >= -1 && r.right <= innerWidth + 1;
          })()};
}"""


def sheets_of(page):
    return page.evaluate(SHEETS_JS)


def check_sheets(page, label, shots=None):
    """v21: 시트(판) 여러 장 — 칩 줄 · 만들기 · 이름 · 독립 상태 · 삭제 · 저장"""
    s = sheets_of(page)
    st = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 시트 칩 줄 (1장 + ＋ 새 시트)",
          s["n"] == 1 and s["chips"][-1]["add"] and s["chips"][0]["on"], json.dumps(s["chips"], ensure_ascii=False))
    check(f"{label} 지금 시트 이름 배지",
          bool(s["badge"]) and s["badge"] == st["sheetTitle"], f"badge={s['badge']} title={st['sheetTitle']}")
    check(f"{label} 시트 칩이 화면 안·글자 안 잘림",
          all(c["inView"] and c["cut"] <= 0 for c in s["chips"]) and s["boxOverflow"] <= 0 and s["boxIn"],
          json.dumps(s, ensure_ascii=False))

    # 시트가 한 장이면 삭제 버튼은 숨김
    page.click("#drawCfgBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=4000)
    a_title = page.input_value("#drawSheetTitle")
    check(f"{label} 설정에 시트 이름 칸", page.is_visible("#drawSheetTitle") and a_title == st["sheetTitle"], a_title)
    check(f"{label} 1장뿐이면 🗑️ 이 시트 삭제 숨김", st["delShown"] is False and not page.is_visible("#drawSheetDelBtn"))
    page.click("#drawCfgBack")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=4000)

    board_a = board_of(page)
    opened_a = page.evaluate("() => CircuitPickTest.state().draw.opened")
    counts_a = page.evaluate("() => CircuitPickTest.state().draw.counts")
    names_a = page.evaluate("() => CircuitPickTest.state().draw.names")

    # ＋ 새 시트 → 2장 · 새 시트가 골라지고 설정(이름)이 바로 열림
    page.click("#drawSheets .draw-sheet.add")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    page.wait_for_timeout(250)
    s2 = sheets_of(page)
    st2 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} ＋ 새 시트 → 시트 2장", s2["n"] == 2 and s2["chips"][-1]["add"], json.dumps(s2["chips"], ensure_ascii=False))
    check(f"{label} 새 시트가 골라지고 이름 칸 열림",
          s2["chips"][1]["on"] and st2["sheetCount"] == 2 and page.is_visible("#drawSheetTitle"))
    check(f"{label} 새 시트는 자기 판 (50칸 · 빈 판)", st2["n"] == 50 and st2["opened"] == [], f"n={st2['n']} opened={st2['opened']}")

    # 이름 바꾸기 → 칩·배지에 반영
    page.fill("#drawSheetTitle", "놀이체육 뽑기")
    page.press("#drawSheetTitle", "Tab")
    page.wait_for_timeout(300)
    s3 = sheets_of(page)
    check(f"{label} 시트 이름 바뀜 (칩·배지)",
          any(c["title"] == "놀이체육 뽑기" for c in s3["chips"]) and s3["badge"] == "놀이체육 뽑기",
          json.dumps(s3, ensure_ascii=False))

    # 새 시트: 상품 구성·판을 자기 것으로 (등급마다 3칸 = 15칸)
    page.fill("#drawName0", "놀이체육 상품")
    page.press("#drawName0", "Tab")
    for r in range(5):
        page.fill(f"#drawCnt{r}", "3")
        page.press(f"#drawCnt{r}", "Tab")
    page.wait_for_timeout(250)
    page.click("#drawNewBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=5000)
    page.wait_for_timeout(350)
    stb = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 놀이체육 시트 = 15칸·자기 상품",
          stb["n"] == 15 and stb["names"][0] == "놀이체육 상품" and stb["counts"] == [3, 3, 3, 3, 3],
          f"n={stb['n']} names0={stb['names'][0]} counts={stb['counts']}")

    # 이 시트에서 뽑기 → 이 시트에만 기록
    num_b = first_unopened(page, 0)
    page.fill("#drawPickNo", str(num_b))
    page.click("#drawPickBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
    ov = page.evaluate("() => CircuitPickTest.state().draw.overlay")
    check(f"{label} 놀이체육 시트에서 뽑기 (상품·오버레이)",
          ov["prize"] == "놀이체육 상품" and ov["rank"] == "1등", json.dumps(ov, ensure_ascii=False))
    page.click("#drawOvOk")
    page.wait_for_timeout(250)
    check(f"{label} 놀이체육 시트에만 뽑힌 칸 1개",
          len(page.evaluate("() => CircuitPickTest.state().draw.opened")) == 1)

    if shots and "two" in shots:
        page.wait_for_timeout(250)
        page.screenshot(path=shots["two"])
        print("    📸 " + shots["two"])

    # 첫 시트로 전환 → 판·뽑은 칸·상품 구성 그대로 (다른 시트는 안 건드림)
    first_id = s3["chips"][0]["id"]
    page.click(f"#drawSheets .draw-sheet[data-sheet='{first_id}']")
    page.wait_for_timeout(350)
    sta = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 다른 시트 누르면 그 시트로 전환 (이름·판)",
          sta["sheetId"] == first_id and sta["sheetTitle"] == a_title and board_of(page) == board_a,
          f"{sta['sheetTitle']} / {board_of(page)[:12]}")
    check(f"{label} 전환해도 원래 시트 뽑은 칸·상품 구성 그대로",
          sta["opened"] == opened_a and sta["counts"] == counts_a and sta["names"] == names_a,
          f"opened={sta['opened']} counts={sta['counts']}")

    # 다시 놀이체육 시트 → 자기 진행 상태 유지
    page.click(f"#drawSheets .draw-sheet[data-sheet='{s3['chips'][1]['id']}']")
    page.wait_for_timeout(350)
    stb2 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 돌아온 시트도 진행 상태 유지",
          stb2["n"] == 15 and len(stb2["opened"]) == 1 and stb2["names"][0] == "놀이체육 상품",
          f"n={stb2['n']} opened={stb2['opened']}")

    # 새로고침해도 시트·이름·진행 상태 저장
    page.reload(wait_until="load")
    page.wait_for_function("() => window.CircuitPickTest && window.CircuitPickTest.state", timeout=15000)
    enter_draw(page)
    s4 = sheets_of(page)
    st4 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 새로고침해도 시트 2장·이름 유지",
          s4["n"] == 2 and [c["title"] for c in s4["chips"][:2]] == [a_title, "놀이체육 뽑기"],
          json.dumps([c["title"] for c in s4["chips"]], ensure_ascii=False))
    check(f"{label} 새로고침해도 고른 시트·진행 상태 유지",
          st4["sheetTitle"] == "놀이체육 뽑기" and st4["n"] == 15 and len(st4["opened"]) == 1,
          f"{st4['sheetTitle']} n={st4['n']} opened={st4['opened']}")
    ok, o = no_overflow(page)
    check(f"{label} 시트 전환 뒤 넘침 없음", ok, str(o))

    # 🗑️ 이 시트 삭제 — 두 번 눌러 확인
    page.click("#drawCfgBtn")
    page.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=4000)
    check(f"{label} 2장이면 🗑️ 이 시트 삭제 보임", page.is_visible("#drawSheetDelBtn"))
    page.click("#drawSheetDelBtn")
    page.wait_for_timeout(200)
    st5 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 삭제는 한 번 더 눌러 확인",
          st5["delArmed"] and st5["sheetCount"] == 2 and "지울까요" in page.inner_text("#drawSheetDelBtn"),
          page.inner_text("#drawSheetDelBtn"))
    page.click("#drawSheetDelBtn")
    page.wait_for_timeout(500)
    s6 = sheets_of(page)
    st6 = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 시트 삭제 → 1장 남음", st6["sheetCount"] == 1 and s6["n"] == 1, json.dumps(s6, ensure_ascii=False))
    check(f"{label} 남은 시트는 처음 시트(판 그대로)",
          st6["sheetTitle"] == a_title and board_of(page) == board_a and st6["opened"] == opened_a,
          f"{st6['sheetTitle']} opened={st6['opened']}")
    check(f"{label} 1장이 되면 삭제 버튼 숨김", st6["delShown"] is False)
    page.click("#drawCfgBack")
    page.wait_for_timeout(250)
    ok, o = no_overflow(page)
    check(f"{label} 시트 삭제 뒤 넘침 없음", ok, str(o))


def check_migrate(browser, base):
    """v20 이하(cp_draw_v1) 판 하나 → v21 첫 시트('포인트 뽑기')로 그대로 옮겨 오는지"""
    section("5) v20 저장값(cp_draw_v1) → 시트 1장 마이그레이션")
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.goto(base, wait_until="load")
    page.wait_for_function("() => window.CircuitPickTest && window.CircuitPickTest.state", timeout=15000)
    legacy = {
        "theme": "christmas",
        "names": ["1등 상품", "2등 상품", "3등 상품", "나머지 상품", "꽝!"],
        "counts": [1, 2, 3, 4, 0],
        "board": "0011222333",
        "open": "1100000000",
        "ev": {"i": 2, "r": 0, "at": 1700000000000}
    }
    page.evaluate("(o) => { localStorage.clear(); localStorage.setItem('cp_draw_v1', JSON.stringify(o)); }", legacy)
    page.reload(wait_until="load")
    page.wait_for_function("() => window.CircuitPickTest && window.CircuitPickTest.state", timeout=15000)
    enter_draw(page)
    page.wait_for_timeout(300)
    st = page.evaluate("() => CircuitPickTest.state().draw")
    check("마이그레이션: 예전 판이 시트 1장으로", st["sheetCount"] == 1, str(st["sheetCount"]))
    check("마이그레이션: 시트 이름 '포인트 뽑기'", st["sheetTitle"] == "포인트 뽑기", st["sheetTitle"])
    check("마이그레이션: 판·테마·상품 그대로",
          st["board"] == legacy["board"] and st["theme"] == "christmas" and st["names"] == legacy["names"],
          f"{st['board']} / {st['theme']} / {st['names']}")
    check("마이그레이션: 뽑은 칸(1·2번) 그대로", st["opened"] == [1, 2] and st["n"] == 10, f"{st['opened']} n={st['n']}")
    saved = page.evaluate("() => localStorage.getItem('cp_draw_v2')")
    ok_saved = False
    try:
        ok_saved = json.loads(saved)["sheets"][0]["title"] == "포인트 뽑기"
    except Exception:
        ok_saved = False
    check("마이그레이션: cp_draw_v2 로 저장됨", ok_saved, str(saved)[:80])
    chips = page.evaluate("() => [...document.querySelectorAll('#drawSheets .draw-sheet')].map(b => b.textContent.trim())")
    check("마이그레이션: 칩은 포인트 뽑기 + ＋ 새 시트", chips == ["포인트 뽑기", "＋ 새 시트"], str(chips))
    check("마이그레이션: 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:3]))
    ctx.close()


def check_back(page, label):
    page.click("#backBtn")
    page.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=5000)
    check(f"{label} ← 뒤로가기로 홈 복귀", page.evaluate("() => CircuitPickTest.state().view") == "home")
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=5000)
    check(f"{label} 다시 들어오면 마지막 도구(뽑기) 유지", page.evaluate("() => CircuitPickTest.state().tool") == "draw")
    page.click("#toolsTabs .tool-tab[data-tool='dice']")
    page.wait_for_timeout(200)
    page.go_back()
    page.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=5000)
    check(f"{label} 브라우저/안드로이드 뒤로가기로 홈 복귀", page.evaluate("() => CircuitPickTest.state().view") == "home")


DB_URL = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app"


def clear_room():
    """테스트 방만 비웁니다 (실제 도장 방 0000 은 절대 건드리지 않음)"""
    if TEST_ROOM == "0000":
        raise SystemExit("0000 방은 쓰지 않습니다")
    url = f"{DB_URL}/dojangs/cp_{TEST_ROOM}.json"
    try:
        req = urllib.request.Request(url, method="DELETE")
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status in (200, 204)
    except Exception as e:
        print("    (방 비우기 실패:", e, ")")
        return False


def check_sync(browser, base):
    section("9) 폰↔PC 실시간 연동 (테스트 방 " + TEST_ROOM + ")")
    clear_room()
    phone_ctx, phone, perrs = open_app(browser, base, 390, 844, mobile=True)
    pc_ctx, pc, cerrs = open_app(browser, base, 1280, 720)

    for label, page in (("폰", phone), ("PC", pc)):
        page.click("#syncBtn")
        page.wait_for_timeout(300)
        page.fill("#syncRoom", TEST_ROOM)
        page.click("#syncConnect")
        page.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
        check(f"연동 {label} 방 {TEST_ROOM} 연결", True)
        if page.is_visible("#syncModal.show"):
            page.click("#syncClose")
            page.wait_for_timeout(250)

    check("연동 서로 다른 기기로 인식",
          phone.evaluate("() => CircuitPickTest.state().sync.senderId") !=
          pc.evaluate("() => CircuitPickTest.state().sync.senderId"))

    # 폰에서 뽑기판 열기 → PC도 따라옴
    phone.click("#hubCards .hub-card[data-mode='dice']")
    phone.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    phone.click("#toolsTabs .tool-tab[data-tool='draw']")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'dice' && CircuitPickTest.state().tool === 'draw'", timeout=20000)
    check("PC가 뽑기 화면·도구까지 따라옴", pc.is_visible("#viewDraw"))
    pc.wait_for_function("() => CircuitPickTest.state().draw.n >= 1", timeout=15000)

    # 새 판을 폰에서 만들고(설정 2·4·6·38) → PC도 같은 판
    phone.click("#drawCfgBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    phone.fill("#drawCnt0", "2"); phone.press("#drawCnt0", "Tab")
    phone.fill("#drawCnt1", "4"); phone.press("#drawCnt1", "Tab")
    phone.fill("#drawCnt2", "6"); phone.press("#drawCnt2", "Tab")
    phone.fill("#drawCnt3", "38"); phone.press("#drawCnt3", "Tab")
    phone.fill("#drawName0", "연동 황금 티켓")
    phone.press("#drawName0", "Tab")
    phone.click("#drawNewBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=6000)
    pboard = board_of(phone)
    pc.wait_for_function("(b) => CircuitPickTest.state().draw.board === b", arg=pboard, timeout=20000)
    check("폰에서 만든 새 판이 PC에 그대로", board_of(pc) == pboard, "판 비교")
    check("PC도 새 상품 이름·개수 반영", pc.evaluate("() => CircuitPickTest.state().draw.names[0]") == "연동 황금 티켓")

    # 폰에서 번호로 뽑기 → PC에 같은 칸·오버레이
    num = first_unopened(phone, 0)
    phone.fill("#drawPickNo", str(num))
    phone.click("#drawPickBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
    pc.wait_for_function("(n) => CircuitPickTest.state().draw.opened.indexOf(n) >= 0", arg=num, timeout=20000)
    check("번호 입력으로 뽑은 칸이 PC에도 뜯어짐", num in pc.evaluate("() => CircuitPickTest.state().draw.opened"))
    pc.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=15000)
    st = pc.evaluate("() => CircuitPickTest.state().draw")
    check("PC에도 같은 당첨 오버레이", st["overlay"]["prize"] == "연동 황금 티켓" and st["overlay"]["rank"] == "1등",
          json.dumps(st["overlay"], ensure_ascii=False))
    check("PC에도 같은 효과음/연출", st["lastSfx"] == "drawPrize:0" and st["lastFx"] == "first", f"{st['lastSfx']} {st['lastFx']}")
    check("PC 칸도 뜯어진 모습 + 상품", st["cells"][num - 1]["opened"] and st["cells"][num - 1]["prize"] == "연동 황금 티켓",
          json.dumps(st["cells"][num - 1], ensure_ascii=False))
    pst = phone.evaluate("() => CircuitPickTest.state().draw")
    check("PC 요약 줄에도 같은 '뽑힘' 수", st["picked"] == pst["picked"] and
          [c["pick"] for c in st["sum"]["chips"]] == pst["picked"] and st["pickedAll"] == pst["pickedAll"],
          f"PC {st['picked']} / 폰 {pst['picked']}")
    pc.wait_for_timeout(600)
    pc.screenshot(path=os.path.join(SHOTS, "circuitpick-v19-sync-pc.png"))
    phone.click("#drawOvOk")
    pc.wait_for_function("() => !CircuitPickTest.state().draw.overlay.shown", timeout=8000)

    # 테마 동기화
    phone.click("#drawThemes .draw-theme[data-theme='halloween']")
    pc.wait_for_function("() => CircuitPickTest.state().draw.theme === 'halloween'", timeout=20000)
    check("폰에서 테마를 바꾸면 PC도 할로윈", pc.evaluate("() => CircuitPickTest.state().draw.themeAttr") == "halloween")
    phone.click("#drawThemes .draw-theme[data-theme='christmas']")
    pc.wait_for_function("() => CircuitPickTest.state().draw.theme === 'christmas'", timeout=20000)
    check("폰에서 테마를 바꾸면 PC도 크리스마스", pc.evaluate("() => CircuitPickTest.state().draw.theme") == "christmas")

    # PC에서 뽑기 → 폰도
    num2 = first_unopened(pc, 1)
    pc.click(f"#drawGrid .draw-cell[data-i='{num2 - 1}']")
    pc.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=6000)
    phone.wait_for_function("(n) => CircuitPickTest.state().draw.opened.indexOf(n) >= 0 && CircuitPickTest.state().draw.overlay.shown",
                            arg=num2, timeout=20000)
    check("PC에서 뽑아도 폰에 같은 칸·오버레이", True)
    phone.click("#drawOvOk")

    # 새 판은 폰에서만 → PC 판도 새로
    phone.click("#drawCfgBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    phone.click("#drawNewBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.opened.length === 0", timeout=6000)
    nb = board_of(phone)
    pc.wait_for_function("(b) => CircuitPickTest.state().draw.board === b && CircuitPickTest.state().draw.opened.length === 0",
                         arg=nb, timeout=20000)
    check("폰 새 판이 PC에도 반영 (뽑은 칸 초기화)", True)

    # v21: 시트(판) 여러 장도 폰 → PC 그대로
    phone.click("#drawCfgBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    phone.click("#drawSheetNewBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.sheetCount === 2", timeout=8000)
    phone.fill("#drawSheetTitle", "놀이체육 뽑기")
    phone.press("#drawSheetTitle", "Tab")
    phone.wait_for_timeout(400)
    pc.wait_for_function("() => CircuitPickTest.state().draw.sheetCount === 2", timeout=20000)
    pct = pc.evaluate("() => CircuitPickTest.state().draw")
    check("폰 새 시트가 PC에도 2장으로", any(s["title"] == "놀이체육 뽑기" for s in pct["sheets"]),
          json.dumps(pct["sheets"], ensure_ascii=False))
    check("PC에도 같은 시트가 골라져 있음", pct["sheetTitle"] == "놀이체육 뽑기", pct["sheetTitle"])
    phone.click("#drawCfgBack")
    phone.wait_for_timeout(250)
    phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=5000)

    # 폰에서 첫 시트로 전환 → PC도 같은 시트·판
    first_id = phone.evaluate("() => CircuitPickTest.state().draw.sheets[0].id")
    first_board = phone.evaluate("() => CircuitPickTest.state().draw.sheetStore[0].n")
    phone.click(f"#drawSheets .draw-sheet[data-sheet='{first_id}']")
    pc.wait_for_function("(id) => CircuitPickTest.state().draw.sheetId === id", arg=first_id, timeout=20000)
    check("폰에서 시트를 바꾸면 PC도 같은 시트", pc.evaluate("() => CircuitPickTest.state().draw.n") == first_board,
          str(pc.evaluate("() => CircuitPickTest.state().draw"))[:120])
    check("PC 시트 칩도 2장 + 전환 반영",
          [s["title"] for s in pc.evaluate("() => CircuitPickTest.state().draw.sheets")][:2]
          == [s["title"] for s in phone.evaluate("() => CircuitPickTest.state().draw.sheets")][:2],
          json.dumps(pc.evaluate("() => CircuitPickTest.state().draw.sheets"), ensure_ascii=False))

    # PC에서 놀이체육 시트로 바꿔 뽑기 → 폰도 그 시트로
    second_id = phone.evaluate("() => CircuitPickTest.state().draw.sheets[1].id")
    pc.click(f"#drawSheets .draw-sheet[data-sheet='{second_id}']")
    phone.wait_for_function("(id) => CircuitPickTest.state().draw.sheetId === id", arg=second_id, timeout=20000)
    check("PC에서 시트를 바꿔도 폰이 따라감", phone.evaluate("() => CircuitPickTest.state().draw.sheetTitle") == "놀이체육 뽑기",
          phone.evaluate("() => CircuitPickTest.state().draw.sheetTitle"))

    for label, page in (("폰", phone), ("PC", pc)):
        check(f"연동 {label} 콘솔 오류 0건", len(perrs if label == "폰" else cerrs) == 0,
              " | ".join((perrs if label == "폰" else cerrs)[:4]))

    # 테스트 방 비우기 (실제 도장 방 0000 은 절대 건드리지 않음)
    for page in (phone, pc):
        try:
            page.click("#syncBtn")
            page.wait_for_timeout(200)
            page.click("#syncDisconnect")
            page.wait_for_timeout(200)
        except Exception:
            pass
    cleared = phone.evaluate("""async () => {
        try {
            const app = firebase.apps.find(a => a && a.name === 'circuitpick') || firebase.app();
            await app.database().ref('dojangs/cp_9919').remove();
            return 'cleared';
        } catch (e) { return 'err:' + e.message; }
    }""")
    check("테스트 방 9919 비우기", cleared == "cleared", str(cleared))
    phone_ctx.close()
    pc_ctx.close()


def main():
    live = len(sys.argv) > 1
    httpd = None
    base = sys.argv[1].rstrip("/") + "/" if live else f"http://127.0.0.1:{PORT}/"
    if not live:
        httpd = serve()
    print("검증 대상:", base)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

        section("1) 단위 테스트 (tests/index.html)")
        ctx = browser.new_context()
        tpage = ctx.new_page()
        tpage.goto(base + "tests/index.html", wait_until="load")
        tpage.wait_for_function("() => !!window.__testResults", timeout=20000)
        tr = tpage.evaluate("() => window.__testResults")
        check(f"단위 테스트 {tr['total']}개 전부 통과", tr["failed"] == 0,
              "; ".join(r["name"] + " " + r["detail"] for r in tr["results"] if not r["pass"])[:600])
        ctx.close()

        section("2) PC/TV 1280x720")
        ctx, page, errs = open_app(browser, base, 1280, 720)
        check_home(page, "TV")
        check_tools_menu(page, "TV", os.path.join(SHOTS, "circuitpick-v22-tools-menu.png"))
        check_draw(page, "TV", os.path.join(SHOTS, "circuitpick-v22-draw-board.png"),
                   hero_shots={"classic": os.path.join(SHOTS, "circuitpick-v22-classic-tv.png"),
                               "christmas": os.path.join(SHOTS, "circuitpick-v22-xmas-tv.png"),
                               "halloween": os.path.join(SHOTS, "circuitpick-v22-halloween-tv.png")})
        check_prizes(page, "TV", os.path.join(SHOTS, "circuitpick-v22-draw-1st.png"))
        check_overlay_reopen(page, "TV")
        check_input(page, "TV")
        check_settings(page, "TV")
        check_themes(page, "TV", os.path.join(SHOTS, "circuitpick-v22-draw-xmas.png"),
                     os.path.join(SHOTS, "circuitpick-v22-draw-halloween.png"))
        check_sheets(page, "TV", {"two": os.path.join(SHOTS, "circuitpick-v22-sheets-tv.png")})
        check_picked(page, "TV", {"picked": os.path.join(SHOTS, "circuitpick-v22-picked-tv.png")})
        check_back(page, "TV")
        check("TV 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        ctx.close()

        section("3) 폰 390x844")
        ctx, page, errs = open_app(browser, base, 390, 844, mobile=True)
        check_home(page, "폰")
        check_tools_menu(page, "폰")
        check_draw(page, "폰", os.path.join(SHOTS, "circuitpick-v22-mobile.png"))
        check_prizes(page, "폰")
        check_overlay_reopen(page, "폰")
        check_input(page, "폰")
        check_settings(page, "폰")
        check_themes(page, "폰")
        check_sheets(page, "폰", {"two": os.path.join(SHOTS, "circuitpick-v22-sheets-mobile.png")})
        check_picked(page, "폰", {"picked": os.path.join(SHOTS, "circuitpick-v22-picked-mobile.png")})
        ok, o = no_overflow(page)
        check("폰 마지막 화면 가로 넘침 없음", ok, str(o))
        check("폰 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        ctx.close()

        section("4) 폰 360x740 · 가로 844x390")
        ctx, page, errs = open_app(browser, base, 360, 740, mobile=True)
        enter_draw(page)
        st = page.evaluate("() => CircuitPickTest.state().draw")
        check("폰360 뽑기 칸 5~6열", 5 <= st["cols"] <= 6, f"cols={st['cols']}")
        ok, o = no_overflow(page)
        check("폰360 넘침 없음", ok, str(o))
        num = first_unopened(page, 3)
        page.fill("#drawPickNo", str(num))
        page.click("#drawPickBtn")
        page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
        ok, o = no_overflow(page)
        check("폰360 오버레이 넘침 없음", ok, str(o))
        page.click("#drawOvOk")
        page.wait_for_timeout(300)
        s360 = page.evaluate("() => CircuitPickTest.state().draw.sum")
        st360 = page.evaluate("() => CircuitPickTest.state().draw")
        check("폰360 등수 칩 5개가 한 줄 · 잘림 없음",
              s360["rows"] == 1 and s360["cut"] <= 0 and all(c["cut"] <= 0 and c["inside"] for c in s360["chips"]),
              json.dumps(s360, ensure_ascii=False)[:300])
        check("폰360 칩에 남은 수·뽑힌 수 둘 다",
              all(c["left"] is not None and c["pick"] is not None for c in s360["chips"]) and
              [c["pick"] for c in s360["chips"]] == st360["picked"], json.dumps(s360["chips"], ensure_ascii=False))
        check("폰360 뽑힌 뒤 요약이 한 칸을 더 차지하지 않음(≤ 60px)", s360["h"] <= 60, f"sumH={s360['h']}")
        check("폰360 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        ctx.close()

        ctx, page, errs = open_app(browser, base, 844, 390, mobile=True)
        enter_draw(page)
        ok, o = no_overflow(page)
        check("가로 화면 뽑기판 넘침 없음", ok, str(o))
        num = first_unopened(page, 0)
        page.fill("#drawPickNo", str(num))
        page.click("#drawPickBtn")
        page.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
        ok, o = no_overflow(page)
        check("가로 화면 오버레이 넘침 없음", ok, str(o))
        check("가로 화면 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        page.click("#drawOvOk")
        ctx.close()

        check_sync(browser, base)
        check_migrate(browser, base)
        browser.close()
    section("배포 확인")
    if not live:
        idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
        check("sw.js CACHE circuitpick-v22", "circuitpick-v22" in sw, sw.split("\n")[3])
        check("sw.js ASSETS ?v=22", sw.count("?v=22") >= 3, str(sw.count("?v=22")))
        check("index.html ?v=22 스크립트", idx.count("?v=22") == 3, str(idx.count("?v=22")))
        check("index.html Patch 1.0.22", "Patch 1.0.22" in idx, PATCH_TAG)
        check("index.html 상단 배너 그림 3종", idx.count('class="dh-scene"') == 3, str(idx.count('class="dh-scene"')))
        check("index.html 시트 칩 줄·설정 시트 칸", 'id="drawSheets"' in idx and 'id="drawSheetTitle"' in idx
              and 'id="drawSheetDelBtn"' in idx, "drawSheets/drawSheetTitle")

    section("결과")
    passed = sum(1 for r in results if r[1])
    failed = [r for r in results if not r[1]]
    print(f"{passed} / {len(results)} 통과" + ("" if not failed else f"  (실패 {len(failed)})"))
    for r in failed:
        print("  ✗ " + r[0] + "  << " + r[2])
    if httpd:
        httpd.shutdown()
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
