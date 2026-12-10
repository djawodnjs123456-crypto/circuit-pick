#!/usr/bin/env python3
"""
CIRCUIT PICK v19 · 🧰 도구 메뉴 + 🎟️ 추억의 뽑기 검증
------------------------------------------------------------
1) 단위 테스트(tests/index.html) 전부 통과
2) 홈: 4번째 메뉴가 🧰 도구, Patch 1.0.19 배지 겹침 없음
3) 도구 화면: 🎲 주사위 / 🎟️ 추억의 뽑기 서브 탭 · 주사위 기능 그대로(굴리기·범위)
4) 뽑기판: 5~6열(폰) · TV 한눈에, 1..N 번호가 모든 칸에 크게 보임(대비 4.5:1 이상)
5) 등수별 뽑기: 오버레이 문구·등수·상품 + 등수별 효과음/폭죽 등급
6) ⚙️ 설정: 상품 이름·개수 입력 → 🔄 초기화(새 판 섞기)에서만 재정렬,
   컨셉(테마) 변경·설정 열고 닫기로는 판이 바뀌지 않음
7) 번호 입력 + 뽑기(Enter) · 이미 뽑힌 번호/범위 밖 안내
8) 3가지 테마(기본·크리스마스·할로윈) 전환
9) 폰↔PC 실시간 연동(테스트 방 9919): 화면·도구·칸·오버레이·테마·새 판
10) 가로 넘침 0px · 콘솔 오류 0 · 스크린샷 4장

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


def check_draw(page, label, shot=None, xmas_shot=None):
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
    shapes = {0: ("1등", "first", 90), 1: ("2등", "second", 50), 2: ("3등", "third", 20), 3: ("나머지", "rest", 0)}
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
        check(f"{label} {rank_txt} 오버레이 '축하합니다!' + 상품", ov["title"] == "축하합니다!" and ov["prize"] == name,
              json.dumps(ov, ensure_ascii=False))
        check(f"{label} {rank_txt} 등수 배지", ov["rank"] == rank_txt, ov["rank"])
        check(f"{label} {rank_txt} 뽑은 번호 표시", str(num) in ov["no"], ov["no"])
        check(f"{label} {rank_txt} 등수별 연출 ({fx})", fx in ov["fx"], ov["fx"])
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
    check(f"{label} 1~4등 이름·개수 입력칸", page.is_visible("#drawName0") and page.is_visible("#drawCnt0") and
          page.is_visible("#drawName3") and page.is_visible("#drawCnt3"))
    check(f"{label} 현재 값 그대로 (1·3·6·40)",
          [page.input_value(f"#drawCnt{i}") for i in range(4)] == ["1", "3", "6", "40"],
          str([page.input_value(f"#drawCnt{i}") for i in range(4)]))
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
    page.fill("#drawCnt3", "38")
    page.press("#drawCnt3", "Tab")
    page.wait_for_timeout(300)
    st = page.evaluate("() => CircuitPickTest.state().draw")
    check(f"{label} 바꾼 이름·개수 저장", st["names"][0] == "황금 티켓" and st["counts"] == [2, 4, 6, 38], str(st["counts"]))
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
    counts = [st["board"].count(str(r)) for r in range(4)]
    check(f"{label} 🔄 초기화로 등수/개수대로 새로 섞임", counts == [2, 4, 6, 38] and st["n"] == 50, str(counts))
    check(f"{label} 초기화 뒤 뽑은 칸 없음", st["opened"] == [], str(st["opened"]))
    check(f"{label} 초기화 뒤 판이 실제로 달라짐", st["board"] != board_before)
    sum_txt = page.inner_text("#drawSum")
    sum_title = page.eval_on_selector("#drawSum .ds.r0", "e => e.getAttribute('title')")
    check(f"{label} 바꾼 상품 이름이 요약에 반영", "황금 티켓" in sum_txt or sum_title == "황금 티켓", f"{sum_txt} / {sum_title}")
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
        check_tools_menu(page, "TV", os.path.join(SHOTS, "circuitpick-v19-tools-menu.png"))
        check_draw(page, "TV", os.path.join(SHOTS, "circuitpick-v19-draw-board.png"))
        check_prizes(page, "TV", os.path.join(SHOTS, "circuitpick-v19-draw-1st.png"))
        check_input(page, "TV")
        check_settings(page, "TV")
        check_themes(page, "TV", os.path.join(SHOTS, "circuitpick-v19-draw-xmas.png"),
                     os.path.join(SHOTS, "circuitpick-v19-draw-halloween.png"))
        check_back(page, "TV")
        check("TV 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        ctx.close()

        section("3) 폰 390x844")
        ctx, page, errs = open_app(browser, base, 390, 844, mobile=True)
        check_home(page, "폰")
        check_tools_menu(page, "폰")
        check_draw(page, "폰", os.path.join(SHOTS, "circuitpick-v19-draw-mobile.png"))
        check_prizes(page, "폰")
        check_input(page, "폰")
        check_settings(page, "폰")
        check_themes(page, "폰")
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
        browser.close()

    section("배포 확인")
    if not live:
        idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
        check("sw.js CACHE circuitpick-v19", "circuitpick-v19" in sw, sw.split("\n")[3])
        check("index.html ?v=19 스크립트", idx.count("?v=19") == 3, str(idx.count("?v=19")))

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
