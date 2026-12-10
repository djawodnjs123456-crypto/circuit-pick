#!/usr/bin/env python3
"""
CIRCUIT PICK v16~ · 🎲 주사위(🧰 도구 안) 검증
------------------------------------------------
1) 단위 테스트(tests/index.html) 전부 통과
2) 홈: 메뉴 카드 4장(서킷·줄넘기·타바타·주사위) + Patch 1.0.16 배지 겹침 없음
3) 주사위 화면: '주사위 돌리기' → 1.0~2.0초 안에 1~6 결과, 다시 누르면 또 굴러감
4) 390x844(폰) · 1280x800(PC) 가로/세로 넘침 없음 · 콘솔 오류 0
5) 스크린샷: downloads/circuitpick-v16-home.png · downloads/circuitpick-v16-dice.png

실행:
  python3 tests/verify-dice.py                  # 내 PC의 로컬 서버(http://127.0.0.1:8832)
  python3 tests/verify-dice.py https://.../     # 라이브 페이지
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

PORT = 8832
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)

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


def check_home(page, label, shot=None):
    cards = page.locator("#hubCards .hub-card")
    check(f"{label} 홈 메뉴 카드 4장", cards.count() == 4, f"실제 {cards.count()}")
    names = page.eval_on_selector_all("#hubCards .hub-card .hub-txt b", "els => els.map(e => e.textContent.trim())")
    # v19부터 4번째 메뉴는 🧰 도구(그 안에 주사위·추억의 뽑기)입니다
    check(f"{label} 4번째 메뉴가 '도구'", names[3:] == ["도구"], str(names))
    badge = page.locator("#patchRefresh")
    check(f"{label} Patch {PATCH_TAG} 배지", PATCH_TAG in badge.inner_text(), badge.inner_text())
    # 겹침 없음: 4번째 카드 아래 + 오른쪽
    b = badge.bounding_box()
    c = cards.nth(3).bounding_box()
    check(f"{label} 배지가 4번째 카드 아래에 겹침 없이", b and c and b["y"] >= c["y"] + c["height"] - 1,
          f"badge={b} card={c}")
    check(f"{label} 배지가 오른쪽 정렬", b and b["x"] + b["width"] > c["x"] + c["width"] - 1,
          f"badge.right={b['x'] + b['width'] if b else None} card.right={c['x'] + c['width'] if c else None}")
    vp = page.evaluate("() => ({w: innerWidth, h: innerHeight})")
    check(f"{label} 배지가 화면 안에", b and b["x"] >= 0 and b["y"] + b["height"] <= vp["h"] + 1, f"{b} vp={vp}")
    ok, o = no_overflow(page)
    check(f"{label} 가로·세로 넘침 없음", ok, str(o))
    if shot:
        page.screenshot(path=shot)
        print("    📸 " + shot)


def check_dice(page, label, shot=None, runs=3):
    page.evaluate("() => window.CircuitPickTest.state()")
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=5000)
    check(f"{label} 주사위 화면 진입", page.is_visible("#viewDice"))
    check(f"{label} 배경은 기존 서킷픽 그대로(같은 body 배경)", page.evaluate(
        "() => getComputedStyle(document.body).backgroundImage.includes('radial-gradient')"))
    check(f"{label} '주사위 돌리기' 버튼 있음", page.is_visible("#diceRollBtn"))
    ok, o = no_overflow(page)
    check(f"{label} 주사위 화면 넘침 없음", ok, str(o))

    for i in range(runs):
        before = page.evaluate("() => CircuitPickTest.state().dice.value")
        t0 = time.time()
        page.click("#diceRollBtn")
        # 결과가 화면에 뜰 때까지
        page.wait_for_function(
            "() => { const s = CircuitPickTest.state(); return s.dice.resultShown && !s.dice.rolling; }",
            timeout=5000)
        wall = (time.time() - t0) * 1000
        st = page.evaluate("() => CircuitPickTest.state()")
        val = st["dice"]["value"]
        check(f"{label} {i + 1}번째 결과 1~6", 1 <= val <= 6, str(st["dice"]))
        check(f"{label} {i + 1}번째 결과까지 1.0~2.0초(내부 측정)", 1000 <= st["dice"]["lastMs"] <= 2000,
              f"lastMs={st['dice']['lastMs']}")
        check(f"{label} {i + 1}번째 결과까지 1.0~2.0초(바깥 측정)", 1000 <= wall <= 2100, f"wall={wall:.0f}ms")
        check(f"{label} {i + 1}번째 큰 숫자 표시", st["dice"]["shown"] == str(val), str(st["dice"]["shown"]))
        check(f"{label} {i + 1}번째 버튼 다시 누를 수 있음", page.eval_on_selector("#diceRollBtn", "b => !b.disabled"))
        # 주사위가 실제로 돌았다 (각도 변화)
        cube = st["dice"]["cube"]
        check(f"{label} {i + 1}번째 3D 회전 적용", "rotateX(" in cube and "rotateY(" in cube, cube)
        if i == 0 and before == val:
            pass

    # 중복 클릭 방지: 굴리는 중에 또 누르면 무시
    page.click("#diceRollBtn")
    page.wait_for_timeout(120)
    mid = page.evaluate("() => CircuitPickTest.state().dice")
    check(f"{label} 굴리는 중 중복 클릭 막힘", mid["rolling"] and page.eval_on_selector("#diceRollBtn", "b => b.disabled"),
          str(mid))
    page.wait_for_function("() => !CircuitPickTest.state().dice.rolling", timeout=5000)
    check(f"{label} 굴린 뒤 버튼 다시 활성", page.eval_on_selector("#diceRollBtn", "b => !b.disabled"))

    if shot:
        page.wait_for_timeout(420)  # 결과 숫자 팝 전환이 끝난 뒤
        page.screenshot(path=shot)
        print("    📸 " + shot)


def check_ranges(page, label, shot=None):
    """기본 1~6(눈) → 1~10(숫자) → 직접 3~9(숫자) 까지"""
    st = page.evaluate("() => CircuitPickTest.state().dice")
    check(f"{label} 기본 범위 1~6 + 주사위 눈", st["min"] == 1 and st["max"] == 6 and st["pip"] and not st["numMode"], str(st))
    check(f"{label} 1~6 칩이 켜져 있음", "on" in (page.get_attribute("#diceRange .dice-chip[data-max='6']", "class") or ""))

    # --- 1~10 : 숫자 주사위 ---
    page.click("#diceRange .dice-chip[data-max='10']")
    st = page.evaluate("() => CircuitPickTest.state().dice")
    check(f"{label} 1~10 칩 선택", st["min"] == 1 and st["max"] == 10, str(st))
    check(f"{label} 1~10은 숫자 주사위", st["numMode"] and not st["pip"], str(st))
    check(f"{label} 주사위 면에 숫자가 보임", all(t.strip().isdigit() for t in st["faceLabels"]), str(st["faceLabels"]))
    page.wait_for_timeout(120)
    page.screenshot(path=shot) if shot else None

    vals = []
    for i in range(3):
        t0 = time.time()
        page.click("#diceRollBtn")
        page.wait_for_function(
            "() => { const s = CircuitPickTest.state(); return s.dice.resultShown && !s.dice.rolling; }",
            timeout=5000)
        wall = (time.time() - t0) * 1000
        st = page.evaluate("() => CircuitPickTest.state().dice")
        vals.append(st["value"])
        check(f"{label} 1~10 {i + 1}번째 결과가 범위 안", 1 <= st["value"] <= 10, str(st))
        check(f"{label} 1~10 {i + 1}번째 1.0~2.0초", 1000 <= st["lastMs"] <= 2000 and 1000 <= wall <= 2100,
              f"lastMs={st['lastMs']} wall={wall:.0f}")
        check(f"{label} 1~10 {i + 1}번째 착지한 면이 결과와 같음",
              st["faceLabels"][st["landFace"] - 1] == str(st["value"]),
              f"landFace={st['landFace']} faces={st['faceLabels']} value={st['value']}")
        check(f"{label} 1~10 {i + 1}번째 큰 숫자 표시", st["shown"] == str(st["value"]), st["shown"])
    check(f"{label} 1~10 결과가 고르게 여러 값(3번 중 2가지 이상)", len(set(vals)) >= 2, str(vals))

    # --- 직접 설정 : 3~9 ---
    page.click("#diceCustomBtn")
    check(f"{label} '직접' 누르면 최소/최대 조절이 보임", page.is_visible("#diceRangeEdit"))
    ok, o = no_overflow(page)
    check(f"{label} 직접 설정 화면도 넘침 없음", ok, str(o))
    page.click("#diceMinPlus")  # 1 -> 2
    page.click("#diceMinPlus")  # 2 -> 3
    page.click("#diceMaxMinus")  # 10 -> 9
    st = page.evaluate("() => CircuitPickTest.state().dice")
    check(f"{label} 직접 설정 3~9", st["min"] == 3 and st["max"] == 9, str(st))
    check(f"{label} 직접 설정은 '직접' 칩이 켜짐", "on" in (page.get_attribute("#diceCustomBtn", "class") or ""))
    for i in range(4):
        page.click("#diceRollBtn")
        page.wait_for_function(
            "() => { const s = CircuitPickTest.state(); return s.dice.resultShown && !s.dice.rolling; }",
            timeout=5000)
        st = page.evaluate("() => CircuitPickTest.state().dice")
        check(f"{label} 3~9 {i + 1}번째 결과가 3~9", 3 <= st["value"] <= 9, str(st))
        check(f"{label} 3~9 {i + 1}번째 착지 면 숫자 일치",
              st["faceLabels"][st["landFace"] - 1] == str(st["value"]), str(st["faceLabels"]))

    # --- 다시 1~6 : 눈으로 복귀 ---
    page.click("#diceRange .dice-chip[data-max='6']")
    st = page.evaluate("() => CircuitPickTest.state().dice")
    check(f"{label} 1~6으로 돌아오면 눈 주사위", st["pip"] and not st["numMode"], str(st))
    check(f"{label} 1~6으로 돌아오면 최소/최대 숨김", not page.is_visible("#diceRangeEdit"))
    page.click("#diceRollBtn")
    page.wait_for_function("() => CircuitPickTest.state().dice.resultShown", timeout=5000)
    st = page.evaluate("() => CircuitPickTest.state().dice")
    pips = page.eval_on_selector_all(
        "#diceCube .dice-face", "fs => fs.map(f => f.querySelectorAll('i.on').length)")
    check(f"{label} 눈 주사위 착지 면의 눈 개수 = 결과", pips[st["landFace"] - 1] == st["value"],
          f"landFace={st['landFace']} pips={pips} value={st['value']}")


def check_back(page, label):
    page.click("#backBtn")
    page.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=5000)
    check(f"{label} ← 뒤로가기로 홈 복귀", page.evaluate("() => CircuitPickTest.state().view") == "home")
    # 다시 들어가 브라우저 뒤로가기(popstate)
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=5000)
    page.go_back()
    page.wait_for_function("() => CircuitPickTest.state().view === 'home'", timeout=5000)
    check(f"{label} 브라우저/안드로이드 뒤로가기로 홈 복귀", page.evaluate("() => CircuitPickTest.state().view") == "home")


def main():
    live = len(sys.argv) > 1
    httpd = None
    base = sys.argv[1].rstrip("/") + "/" if live else f"http://127.0.0.1:{PORT}/"
    if not live:
        httpd = serve()
    print("검증 대상:", base)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

        # ---------- 1) 단위 테스트 ----------
        section("1) 단위 테스트 (tests/index.html)")
        ctx = browser.new_context()
        tpage = ctx.new_page()
        tpage.goto(base + "tests/index.html", wait_until="load")
        tpage.wait_for_function("() => !!window.__testResults", timeout=15000)
        tr = tpage.evaluate("() => window.__testResults")
        check(f"단위 테스트 {tr['total']}개 전부 통과", tr["failed"] == 0,
              "; ".join(r["name"] + " " + r["detail"] for r in tr["results"] if not r["pass"])[:600])
        ctx.close()

        errs_all = []

        # ---------- 2) PC 1280x800 ----------
        section("2) PC 1280x800")
        ctx, page, errs = open_app(browser, base, 1280, 800)
        check_home(page, "PC", os.path.join(SHOTS, "circuitpick-v16-home.png"))
        check_dice(page, "PC", os.path.join(SHOTS, "circuitpick-v16-dice.png"))
        check_ranges(page, "PC", os.path.join(SHOTS, "circuitpick-v16-dice-number.png"))
        check_back(page, "PC")
        check("PC 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        errs_all += errs
        ctx.close()

        # ---------- 3) 폰 390x844 ----------
        section("3) 폰 390x844 (360px 폭도 확인)")
        ctx, page, errs = open_app(browser, base, 390, 844, mobile=True)
        check_home(page, "폰", os.path.join(SHOTS, "circuitpick-v16-home-mobile.png"))
        check_dice(page, "폰", os.path.join(SHOTS, "circuitpick-v16-dice-mobile.png"), runs=2)
        check_ranges(page, "폰")
        check_back(page, "폰")
        check("폰 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        errs_all += errs
        ctx.close()

        ctx, page, errs = open_app(browser, base, 360, 740, mobile=True)
        check_home(page, "폰360")
        page.click("#hubCards .hub-card[data-mode='dice']")
        page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=5000)
        ok, o = no_overflow(page)
        check("폰360 주사위 화면 넘침 없음", ok, str(o))
        page.click("#diceRollBtn")
        page.wait_for_function("() => CircuitPickTest.state().dice.resultShown", timeout=5000)
        ok, o = no_overflow(page)
        check("폰360 결과 표시 후에도 넘침 없음", ok, str(o))
        check("폰360 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        errs_all += errs
        ctx.close()

        # ---------- 4) 낮은 가로 화면(수업용 TV/가로 폰) ----------
        section("4) 낮은 가로 화면 844x390")
        ctx, page, errs = open_app(browser, base, 844, 390, mobile=True)
        page.click("#hubCards .hub-card[data-mode='dice']")
        page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=5000)
        ok, o = no_overflow(page)
        check("가로 화면 주사위 넘침 없음", ok, str(o))
        page.click("#diceRollBtn")
        page.wait_for_function("() => CircuitPickTest.state().dice.resultShown", timeout=5000)
        ok, o = no_overflow(page)
        check("가로 화면 결과 표시 후 넘침 없음", ok, str(o))
        check("가로 화면 콘솔 오류 0건", len(errs) == 0, " | ".join(errs[:4]))
        errs_all += errs
        ctx.close()

        browser.close()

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
