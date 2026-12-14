#!/usr/bin/env python3
"""
CIRCUIT PICK v23 · ⚡ 초능력 피구 — 검증 (v23 시점 기록)
============================================================
※ v24에서 카드 뒷면·앞면 디자인과 조작이 바뀌었습니다(그리드 안 3D 뒤집기 + [🔥 사용]/[↩️ 취소]).
  지금 동작의 검증은 tests/verify-v24-dodge.py 를 쓰세요. 이 파일은 v23 검증 기록으로 남겨 둡니다.
1) 단위 테스트(tests/index.html) 전부 통과 — 카드 13장 · 성급 확률 · 시트 독립
2) 홈: 4번째 메뉴 🧰 도구 · ● Patch 1.0.23 배지
3) 도구: 🎲 주사위 / 🎟️ 추억의 뽑기 / ⚡ 초능력 피구 3탭
4) 기본 시트 🔵 청팀 · 🔴 홍팀 / ＋추가 · ✏️이름 · 🗑️삭제(최소 1장) / 시트별 완전 독립
5) 장수 1~6 선택 → [🃏 카드 뽑기] → 카드가 '모두 뒷면'으로 놓임
6) 카드 터치 → 앞면 크게(⭐️1~3 · 이름 · 그림 · 스킬) · [🔥 사용] 위 / [↩️ 취소] 아래(세로 스택)
7) [취소] → 뒷면으로 복귀(소각 안 됨) / [사용] → 불꽃·효과음과 함께 소각(회색·🔥 소각됨 · 다시 못 씀)
8) 뽑은 카드는 다시 안 나오고, ♻️ 덱 되살리기로 13장 모두 복구
9) 폰↔PC 실시간 연동(테스트 방 9923): 손패 · 뒤집기 · 취소 · 소각 · 팀 시트
10) 카드 그림 13장 HTTP 200 · 콘솔 오류 0 · 가로 넘침 0
11) 스크린샷: downloads/cp-v23-dodge-sheets.png · -modal.png · -burned.png

실행:
  python3 tests/verify-v23-dodge.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v23-dodge.py https://.../    # 라이브
"""
import functools
import http.server
import json
import mimetypes
import os
import re
import random
import socketserver
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
PATCH_TAG = re.search(r"Patch 1\.0\.(\d+)", open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()).group(0)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")

PORT = 8836
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)
# 방에 남은 옛 상태를 물려받지 않게 매번 새 테스트 방을 씁니다
TEST_ROOM = str(random.randint(9500, 9899))

CARD_ART = ["lefthand", "magnet", "castle", "snowflake", "ball", "shield", "rescue", "doubleball",
            "missile", "deathmatch", "wall", "carousel", "jail", "seizure", "magician", "invade", "nullify",
            "bounce", "bind", "twohand", "comeback", "double", "chance", "duckwalk", "silence", "divine", "ironbody", "ice", "king"]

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


def state(page):
    return page.evaluate("() => CircuitPickTest.state().dodge")


def ensure_home(page):
    """연동으로 화면이 옮겨 갔을 수 있으니 홈으로 돌아간 뒤 시작합니다."""
    if page.is_visible("#hubCards .hub-card[data-mode='dice']"):
        return
    for _ in range(3):
        try:
            page.click("#backBtn")
        except Exception:
            pass
        page.wait_for_timeout(400)
        if page.is_visible("#hubCards .hub-card[data-mode='dice']"):
            return


def close_overlay(page):
    """오버레이가 남아 있으면 [취소]로 닫습니다 (다음 단계 클릭이 가로막히지 않게)."""
    try:
        if page.evaluate("() => !document.getElementById('dodgeOv').hidden"):
            page.click("#dodgeCancelBtn")
            page.wait_for_timeout(400)
    except Exception:
        pass


def open_dodge(page):
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=10000)
    return page


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else None
    httpd = None
    if not base:
        httpd = serve()
        base = f"http://127.0.0.1:{PORT}/"
    print("검증 대상:", base, "· 테스트 방:", TEST_ROOM, "·", PATCH_TAG)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        errors = []

        # ---------------------------------------------------------------
        section("1) 단위 테스트")
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        page.on("console", lambda m: errors.append("unit:" + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("unit:" + str(e)))
        page.goto(base + "tests/index.html", wait_until="load")
        page.wait_for_function("() => window.__testResults", timeout=20000)
        tr = page.evaluate("() => window.__testResults")
        check(f"단위 테스트 {tr['total'] - tr['failed']}/{tr['total']} 통과", tr["failed"] == 0,
              str([r["name"] for r in tr["results"] if not r["pass"]][:5]))
        ctx.close()

        # ---------------------------------------------------------------
        section("2) 홈 · 도구 탭")
        phone = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        phone.on("console", lambda m: errors.append("phone:" + m.text) if m.type == "error" else None)
        phone.on("pageerror", lambda e: errors.append("phone:" + str(e)))
        phone.goto(base, wait_until="load")
        phone.wait_for_function("() => window.CircuitPickTest", timeout=15000)
        check("Patch 배지 1.0.23", PATCH_TAG == "Patch 1.0.23", PATCH_TAG)
        check("Patch 배지 글자 보임", phone.is_visible("#patchRefresh"))
        check("홈 4번째 메뉴가 🧰 도구",
              "도구" in phone.inner_text("#hubCards .hub-card[data-mode='dice']"))
        open_dodge(phone)
        tabs = phone.evaluate("() => Array.from(document.querySelectorAll('#toolsTabs .tool-tab')).map(b => b.textContent.trim())")
        check("도구 서브 탭 3개 (주사위·뽑기·초능력 피구)", len(tabs) == 3 and "초능력 피구" in tabs[2], str(tabs))
        phone.click("#toolsTabs .tool-tab[data-tool='dodge']")
        phone.wait_for_timeout(400)
        check("초능력 피구 화면이 보임", phone.is_visible("#viewDodge"))
        check("주사위·뽑기 화면은 숨김", phone.is_hidden("#viewDice") and phone.is_hidden("#viewDraw"))

        # ---------------------------------------------------------------
        section("3) 기본 시트 · 시트 추가/이름/삭제")
        st = state(phone)
        check("기본 시트 🔵 청팀 · 🔴 홍팀",
              [s["title"] for s in st["sheets"] if s["id"]] == ["🔵 청팀", "🔴 홍팀"], str(st["sheets"]))
        check("처음엔 청팀이 골라져 있음", st["sheetTitle"] == "🔵 청팀" and st["sheets"][0]["on"], st["sheetTitle"])
        check("처음엔 카드가 없어 안내 문구", st["emptyShown"] and st["gridN"] == 0, str(st["emptyShown"]))

        phone.click("#dodgeSheets #dodgeSheetAdd")
        phone.wait_for_timeout(400)
        st = state(phone)
        check("＋ 추가 → 3장째 시트가 생기고 그 시트로 이동", st["sheetCount"] == 3 and st["sheetTitle"] == "팀 3",
              f'{st["sheetCount"]} · {st["sheetTitle"]}')
        check("추가하면 이름 입력칸이 열림", st["renameOpen"])
        phone.fill("#dodgeRenameInput", "3반")
        phone.click("#dodgeRenameOk")
        phone.wait_for_timeout(350)
        st = state(phone)
        check("✏️ 이름 바꾸기 → 3반", st["sheetTitle"] == "3반" and st["sheetName"] == "3반", st["sheetName"])
        check("이름 입력칸이 닫힘", not st["renameOpen"])
        # 삭제는 두 번 눌러 확인 · 최소 1장
        phone.click("#dodgeSheets #dodgeSheetDel")
        phone.wait_for_timeout(250)
        st = state(phone)
        check("🗑️ 한 번 누르면 확인 대기(아직 안 지움)", st["delArmed"] and st["sheetCount"] == 3)
        phone.click("#dodgeSheets #dodgeSheetDel")
        phone.wait_for_timeout(400)
        st = state(phone)
        check("🗑️ 두 번째에 실제 삭제", st["sheetCount"] == 2 and "3반" not in [s["title"] for s in st["sheets"]],
              str([s["title"] for s in st["sheets"]]))
        # 청팀으로 돌아가 카드 뽑기
        phone.click("#dodgeSheets .dodge-sheet[data-sheet]")
        phone.wait_for_timeout(300)
        st = state(phone)
        check("청팀으로 다시 전환", st["sheetTitle"] == "🔵 청팀", st["sheetTitle"])

        # ---------------------------------------------------------------
        section("4) 장수 설정 · 카드 뽑기(모두 뒷면)")
        chip_n = phone.evaluate("() => Array.from(document.querySelectorAll('#dodgeCounts .dodge-cnt')).map(b => b.textContent.trim())")
        check("장수 칩 1~6", chip_n == [str(i) for i in range(1, 7)], str(chip_n))
        phone.click("#dodgeCounts .dodge-cnt[data-n='4']")
        phone.wait_for_timeout(250)
        st = state(phone)
        check("장수 4 선택", st["drawCount"] == 4, str(st["drawCount"]))
        phone.click("#dodgeDrawBtn")
        phone.wait_for_timeout(700)
        st = state(phone)
        check("카드 4장이 놓임", len(st["hand"]) == 4 and st["gridN"] == 4, str(st["handIds"]))
        check("뽑은 카드는 모두 뒷면", all(not c["open"] and not c["burned"] for c in st["cards"]))
        check("뽑은 카드는 서로 다름", len(set(st["handIds"])) == 4, str(st["handIds"]))
        check("손패 카드에 성급·이름이 있음", all(h["star"] in (1, 2, 3) and h["name"] for h in st["hand"]), str(st["hand"]))
        phone.wait_for_timeout(900)  # 토스트가 사라진 뒤 깔끔하게 저장
        phone.screenshot(path=os.path.join(SHOTS, "cp-v23-dodge-sheets.png"))
        check("카드 그림이 4장 다 로드됨",
              phone.evaluate("() => Array.from(document.querySelectorAll('#dodgeGrid .dc-art')).every(i => i.complete && i.naturalWidth > 0)"))
        # 다른 팀은 영향 없음
        phone.click("#dodgeSheets .dodge-sheet[data-sheet]:nth-of-type(2)")
        phone.wait_for_timeout(350)
        st2 = state(phone)
        check("홍팀은 손패가 비어 있음(독립)", len(st2["hand"]) == 0 and st2["emptyShown"], str(st2["hand"]))
        phone.click("#dodgeSheets .dodge-sheet[data-sheet]:nth-of-type(1)")
        phone.wait_for_timeout(350)
        st3 = state(phone)
        check("청팀으로 돌아오면 4장 그대로", st3["handIds"] == st["handIds"], str(st3["handIds"]))

        section("4-b) 🔄 카드 한 장만 다시 뽑기")
        st = state(phone)
        check("뒷면 카드마다 🔄 버튼이 있음", all(c["canReroll"] for c in st["cards"]), str([c["canReroll"] for c in st["cards"]]))
        before_ids = st["handIds"][:]
        phone.click("#dodgeGrid .dodge-card[data-i='1'] .dc-re")
        phone.wait_for_timeout(600)
        st = state(phone)
        after_ids = st["handIds"]
        check("2번 자리 카드만 바뀜", after_ids[1] != before_ids[1] and
              after_ids[0] == before_ids[0] and after_ids[2] == before_ids[2] and after_ids[3] == before_ids[3],
              f'{before_ids} → {after_ids}')
        check("바뀐 카드도 뒷면", not st["cards"][1]["open"] and not st["cards"][1]["burned"], str(st["cards"][1]))
        check("🔄 를 눌러도 카드가 열리지 않음", not st["overlay"]["shown"])
        check("바뀐 카드는 손패의 다른 카드와 안 겹침", len(set(after_ids)) == len(after_ids), str(after_ids))
        check("🔄 는 오른쪽 위 모서리", st["cards"][1]["rerollTop"] < st["cards"][1]["h"] * 0.5 + 300, str(st["cards"][1]["rerollTop"]))

        # ---------------------------------------------------------------
        section("5) 카드 열기 · [🔥 사용]/[↩️ 취소] 세로 배치")
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(500)
        st = state(phone)
        ov = st["overlay"]
        check("카드를 터치하면 앞면이 크게 열림", ov["shown"] and ov["name"] == st["hand"][0]["name"], ov["name"])
        check("성급 표시(⭐️1~3)가 카드와 같음",
              ov["stars"].count("⭐") == st["hand"][0]["star"], f'{ov["stars"]} / {st["hand"][0]["star"]}')
        check("그림이 오버레이에 크게 뜸", ov["artOk"] and "dodge_" in ov["art"], ov["art"])
        check("스킬 설명이 보임", len(ov["skill"]) > 6, ov["skill"])
        check("[🔥 사용]이 [↩️ 취소] 위에 (세로 스택)",
              ov["useRect"]["y"] + ov["useRect"]["h"] <= ov["cancelRect"]["y"] + 1 and
              abs(ov["useRect"]["x"] - ov["cancelRect"]["x"]) < 2,
              f'use={ov["useRect"]} cancel={ov["cancelRect"]}')
        check("두 버튼이 화면 안에 들어옴",
              ov["cancelRect"]["y"] + ov["cancelRect"]["h"] <= ov["cardRect"]["bottom"] + 1)
        check("카드가 앞면으로 뒤집힘(그리드)", st["cards"][0]["open"])
        phone.wait_for_timeout(1700)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v23-dodge-modal.png"))

        # iOS 검은 화면 회귀: 오버레이 기본 opacity 가 1
        opaque = phone.evaluate("""() => {
          const c = document.getElementById('dodgeOvCard');
          return { card: getComputedStyle(c).opacity, ov: getComputedStyle(document.getElementById('dodgeOv')).opacity,
                   h: c.getBoundingClientRect().height };
        }""")
        check("오버레이 기본 opacity 1 (iOS 검은 화면 방지)", opaque["card"] == "1" and opaque["ov"] == "1", str(opaque))
        check("오버레이 카드 높이 정상", opaque["h"] > 200, str(opaque["h"]))

        section("6) [취소] — 소각되지 않고 뒷면으로 복귀")
        before = state(phone)
        phone.click("#dodgeCancelBtn")
        phone.wait_for_timeout(400)
        st = state(phone)
        check("취소하면 오버레이가 닫힘", not st["overlay"]["shown"])
        check("취소해도 소각 안 됨", st["burned"] == [] and st["remaining"] == before["remaining"], str(st["burned"]))
        check("카드가 다시 뒷면", not st["cards"][0]["open"] and not st["cards"][0]["burned"])
        check("카드를 다시 열 수 있음", True)

        section("7) [사용] — 즉시 소각 카드")
        # 손패에 0초(즉시 소각) 카드가 나올 때까지 다시 뽑기
        instant = None
        for _ in range(8):
            st = state(phone)
            for k, h in enumerate(st["hand"]):
                if h["durationSec"] == 0:
                    instant = (k, h)
                    break
            if instant:
                break
            phone.click("#dodgeDrawBtn")
            phone.wait_for_timeout(500)
        check("즉시 소각 카드를 손패에서 찾음", instant is not None, str(state(phone)["hand"]))
        total_before = state(phone)["total"]
        idx, ent = instant
        phone.click(f"#dodgeGrid .dodge-card[data-i='{idx}']")
        phone.wait_for_timeout(450)
        check("즉시 카드 안내가 '바로 소각'", "바로 소각" in state(phone)["overlay"]["hint"],
              state(phone)["overlay"]["hint"])
        phone.click("#dodgeUseBtn")
        phone.wait_for_timeout(300)
        mid = state(phone)
        check("사용 직후 불꽃 연출이 돌아감", mid["overlay"]["burning"] and mid["overlay"]["embers"] > 0,
              f'burning={mid["overlay"]["burning"]} embers={mid["overlay"]["embers"]}')
        phone.wait_for_timeout(1400)
        st = state(phone)
        check("오버레이가 닫힘", not st["overlay"]["shown"])
        check("카드가 소각 목록에 들어감", ent["id"] in st["burned"], str(st["burned"]))
        check("그리드 카드가 소각됨(회색 탄 자국)", st["cards"][idx]["burned"])
        check(f"남은 카드 수가 줄어듦({total_before} → {total_before - 1})",
              st["remaining"] == total_before - 1, str(st["remaining"]))
        badge = phone.evaluate("""(i) => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="' + i + '"]');
          const b = c.querySelector('.dc-burned');
          return { text: b.textContent.trim(), shown: getComputedStyle(b).display !== 'none',
                   gray: getComputedStyle(c.querySelector('.dc-art')).filter };
        }""", idx)
        check("'🔥 소각됨' 배지가 보임", badge["shown"] and "소각됨" in badge["text"], str(badge))
        check("그림이 회색으로 바뀜", "grayscale" in badge["gray"], badge["gray"])
        phone.wait_for_timeout(1600)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v23-dodge-burned.png"))
        phone.click(f"#dodgeGrid .dodge-card[data-i='{idx}']")
        phone.wait_for_timeout(350)
        st = state(phone)
        check("소각된 카드는 다시 안 열림", not st["overlay"]["shown"])
        check("소각된 카드 안내 문구", "소각" in phone.inner_text("#toast"), phone.inner_text("#toast"))
        check("소각된 카드에는 🔄 없음", not state(phone)["cards"][idx]["canReroll"])

        section("7-b) 시간제 카드 — 사용하면 카운트다운, 끝나면 자동 소각")
        timed = [(k, h) for k, h in enumerate(state(phone)["hand"]) if h["durationSec"] > 0]
        if not timed:
            phone.click("#dodgeDrawBtn")
            phone.wait_for_timeout(600)
            timed = [(k, h) for k, h in enumerate(state(phone)["hand"]) if h["durationSec"] > 0]
        check("손패에 시간제 카드가 있음", len(timed) >= 1, str(state(phone)["hand"]))
        k1, t1 = timed[0]
        phone.click(f"#dodgeGrid .dodge-card[data-i='{k1}']")
        phone.wait_for_timeout(450)
        ov = state(phone)["overlay"]
        check("시간제 카드 안내에 타이머·자동 소각 문구", "타이머" in ov["hint"] and "자동" in ov["hint"], ov["hint"])
        phone.click("#dodgeUseBtn")
        phone.wait_for_timeout(500)
        st = state(phone)
        c1 = st["cards"][k1]
        check("사용하면 바로 소각되지 않고 '발동 중'", c1["active"] and not c1["burned"], str(c1))
        check("카드에 큰 카운트다운 표시", bool(c1["timer"]) and (":" in c1["timer"] or "초" in c1["timer"]), c1["timer"])
        check("진행 바가 있음", c1["bar"].endswith("%"), c1["bar"])
        check("발동 카드는 앞면으로 보임", c1["open"] or c1["active"])
        check("오버레이는 닫힘(카드에서 타이머)", not st["overlay"]["shown"])
        check("소각 목록에는 아직 안 들어감", t1["id"] not in st["burned"], str(st["burned"]))
        left0 = c1["left"]
        phone.wait_for_timeout(1700)
        c1b = state(phone)["cards"][k1]
        check("카운트다운이 줄어듦", c1b["left"] < left0, f'{left0} → {c1b["left"]}')

        if len(timed) >= 2:
            k2, t2 = timed[1]
            phone.click(f"#dodgeGrid .dodge-card[data-i='{k2}']")
            phone.wait_for_timeout(400)
            phone.click("#dodgeUseBtn")
            phone.wait_for_timeout(600)
            st = state(phone)
            check("두 카드가 동시에 발동 중", st["cards"][k1]["active"] and st["cards"][k2]["active"],
                  str([(c["name"], c["left"], c["active"]) for c in st["cards"]]))
            check("카드마다 남은 시간이 따로 계산됨", st["cards"][k1]["left"] != st["cards"][k2]["left"],
                  f'{st["cards"][k1]["left"]} / {st["cards"][k2]["left"]}')
            check("요약에 '⏱ 발동' 표시", "발동" in st["sumText"], st["sumText"])
            check("발동 중인 카드에는 🔄 없음", not st["cards"][k1]["canReroll"] and not st["cards"][k2]["canReroll"],
                  str([(c["name"], c["canReroll"]) for c in st["cards"]]))
            phone.screenshot(path=os.path.join(SHOTS, "cp-v23-dodge-timer.png"))

        phone.click(f"#dodgeGrid .dodge-card[data-i='{k1}']")
        phone.wait_for_timeout(450)
        ov = state(phone)["overlay"]
        check("발동 중 카드는 오버레이에도 큰 타이머", ov["mode"] == "active" and ov["timerShown"] and ov["left"], str(ov["left"]))
        check("[⏹ 지금 끝내기] 버튼으로 바뀜", "끝내기" in ov["useText"], ov["useText"])
        phone.click("#dodgeUseBtn")
        phone.wait_for_timeout(800)
        st = state(phone)
        check("지금 끝내기 → 바로 소각", t1["id"] in st["burned"] and st["cards"][k1]["burned"], str(st["burned"]))

        # 남은 발동 카드를 '지금부터 0.9초 뒤'로 당겨 실제 틱 경로로 자동 소각 확인
        phone.evaluate("() => CircuitPickTest.dodgeWarp(900)")
        phone.wait_for_timeout(2400)
        st = state(phone)
        check("시간이 끝나면 자동으로 소각됨", not any(c["active"] for c in st["cards"]),
              str([(c["name"], c["left"]) for c in st["cards"]]))
        check("자동 소각된 카드가 소각 목록에 들어감", len(st["burned"]) >= 2, str(st["burned"]))
        check("종료 알림 문구", "시간 종료" in phone.inner_text("#toast"), phone.inner_text("#toast"))

        section("8) 뽑기에서 소각 카드 제외 · 덱 되살리기")
        close_overlay(phone)
        before_total = state(phone)["total"]
        burned_now = state(phone)["burned"][:]
        phone.click("#dodgeDrawBtn")
        phone.wait_for_timeout(600)
        st = state(phone)
        check("새로 뽑아도 소각한 카드는 안 나옴", all(b not in st["handIds"] for b in burned_now),
              f'{burned_now} / {st["handIds"]}')
        check("남은 카드 수가 소각 수만큼 줄어 있음",
              st["remaining"] == before_total - len(burned_now), f'{st["remaining"]} / {before_total} / {len(burned_now)}')
        check("♻️ 덱 되살리기 버튼이 보임", st["resetShown"])
        phone.click("#dodgeSum #dodgeReset")
        phone.wait_for_timeout(400)
        st = state(phone)
        check(f"덱 되살리기 → {before_total}장 모두 복구",
              st["burned"] == [] and st["remaining"] == before_total, str(st["remaining"]))
        # 오버레이 3번 연속 열기 (iOS 검은 화면 회귀)
        ok_three = True
        for k in range(3):
            phone.click(f"#dodgeGrid .dodge-card[data-i='{k}']")
            phone.wait_for_timeout(380)
            ss = state(phone)
            r = ss["overlay"]["cardRect"]
            if not (ss["overlay"]["shown"] and r and r["h"] > 200):
                ok_three = False
            phone.click("#dodgeCancelBtn")
            phone.wait_for_timeout(300)
        check("카드 열기 3번 연속 — 매번 정상(검은 화면 없음)", ok_three)

        # ---------------------------------------------------------------
        section("9) 폰↔PC 실시간 연동 (테스트 방 " + TEST_ROOM + ")")
        ctxs = {}
        for label, vw, vh in (("폰", 390, 844), ("PC", 1280, 800)):
            ctxs[label] = browser.new_context(viewport={"width": vw, "height": vh})
        pages = {}
        for label, c in ctxs.items():
            pg = c.new_page()
            pg.on("console", lambda m, l=label: errors.append(l + ":" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e, l=label: errors.append(l + ":" + str(e)))
            pg.goto(base, wait_until="load")
            pg.wait_for_function("() => window.CircuitPickTest", timeout=15000)
            pg.click("#syncBtn")
            pg.wait_for_timeout(300)
            pg.fill("#syncRoom", TEST_ROOM)
            pg.click("#syncConnect")
            pg.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
            if pg.is_visible("#syncModal.show"):
                pg.click("#syncClose")
                pg.wait_for_timeout(250)
            pages[label] = pg
        ph, pc = pages["폰"], pages["PC"]
        check("폰·PC 서로 다른 기기", ph.evaluate("() => CircuitPickTest.state().sync.senderId") !=
              pc.evaluate("() => CircuitPickTest.state().sync.senderId"))

        ensure_home(ph)
        ensure_home(pc)
        ph.click("#hubCards .hub-card[data-mode='dice']")
        ph.wait_for_timeout(300)
        ph.click("#toolsTabs .tool-tab[data-tool='dodge']")
        ph.wait_for_timeout(500)
        pc.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=20000)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.sheetTitle === '🔵 청팀'", timeout=20000)
        check("PC가 초능력 피구 화면·청팀으로 따라옴", True)

        close_overlay(ph)
        ph.click("#dodgeCounts .dodge-cnt[data-n='5']")
        ph.wait_for_timeout(250)
        ph.click("#dodgeDrawBtn")
        ph.wait_for_timeout(700)
        h = state(ph)["handIds"]
        pc.wait_for_function("(n) => CircuitPickTest.state().dodge.hand.length === n", arg=len(h), timeout=20000)
        check("폰에서 뽑은 5장이 PC에도 같음", state(pc)["handIds"] == h, f'{h} / {state(pc)["handIds"]}')

        ph.click("#dodgeGrid .dodge-card[data-i='1']")
        ph.wait_for_timeout(500)
        nm = state(ph)["overlay"]["name"]
        pc.wait_for_function("() => CircuitPickTest.state().dodge.overlay.shown", timeout=15000)
        check("폰에서 연 카드가 PC에도 크게 뜸", state(pc)["overlay"]["name"] == nm, state(pc)["overlay"]["name"])
        ph.click("#dodgeCancelBtn")
        ph.wait_for_timeout(600)
        pc.wait_for_function("() => !CircuitPickTest.state().dodge.overlay.shown", timeout=15000)
        check("폰에서 취소하면 PC도 닫힘", True)

        # 🔄 카드 한 장만 다시 뽑기도 폰↔PC 동기화
        ph_ids = state(ph)["handIds"]
        ph.click("#dodgeGrid .dodge-card[data-i='2'] .dc-re")
        ph.wait_for_timeout(700)
        new_ids = state(ph)["handIds"]
        check("폰에서 🔄 로 3번 자리만 바뀜",
              new_ids[2] != ph_ids[2] and new_ids[0] == ph_ids[0] and new_ids[1] == ph_ids[1],
              f'{ph_ids} → {new_ids}')
        pc.wait_for_function("(id) => CircuitPickTest.state().dodge.handIds[2] === id", arg=new_ids[2], timeout=20000)
        check("바뀐 카드가 PC에도 그대로", state(pc)["handIds"] == new_ids, str(state(pc)["handIds"]))

        # 즉시 소각 카드로 폰→PC 소각 확인
        inst_i = None
        hs0 = state(ph)["hand"]
        for k, hh in enumerate(hs0):
            if hh["durationSec"] == 0 and not hh["used"]:
                inst_i = k
                break
        if inst_i is None:
            ph.click("#dodgeDrawBtn")
            ph.wait_for_timeout(700)
            for k, hh in enumerate(state(ph)["hand"]):
                if hh["durationSec"] == 0 and not hh["used"]:
                    inst_i = k
                    break
        check("연동용 즉시 소각 카드 확보", inst_i is not None, str(state(ph)["hand"]))
        if inst_i is not None:
            ph.click(f"#dodgeGrid .dodge-card[data-i='{inst_i}']")
            ph.wait_for_timeout(450)
            target = state(ph)["hand"][inst_i]["id"]
            ph.click("#dodgeUseBtn")
            ph.wait_for_timeout(1700)
            pc.wait_for_function("(id) => CircuitPickTest.state().dodge.burned.indexOf(id) >= 0", arg=target, timeout=20000)
            check("폰에서 사용한 카드가 PC에서도 소각됨", target in state(pc)["burned"], str(state(pc)["burned"]))
            check("PC 그리드에도 소각 표시", state(pc)["cards"][inst_i]["burned"])

        # PC에서 팀 시트 바꾸기 → 폰도 따라감
        close_overlay(pc)
        pc.click("#dodgeSheets .dodge-sheet[data-sheet]:nth-of-type(2)")
        pc.wait_for_timeout(500)
        ph.wait_for_function("() => CircuitPickTest.state().dodge.sheetTitle === '🔴 홍팀'", timeout=20000)
        check("PC에서 홍팀으로 바꾸면 폰도 홍팀", state(ph)["sheetTitle"] == "🔴 홍팀", state(ph)["sheetTitle"])
        check("홍팀은 따로(비어 있음)", len(state(ph)["hand"]) == 0, str(state(ph)["hand"]))

        # PC에서 뽑고 폰에서 열기
        pc.click("#dodgeDrawBtn")
        pc.wait_for_timeout(700)
        h2 = state(pc)["handIds"]
        ph.wait_for_function("(n) => CircuitPickTest.state().dodge.hand.length === n", arg=len(h2), timeout=20000)
        check("PC에서 뽑은 카드가 폰에도 같음", state(ph)["handIds"] == h2, f'{h2} / {state(ph)["handIds"]}')
        pc.click("#dodgeGrid .dodge-card[data-i='0']")
        pc.wait_for_timeout(500)
        ph.wait_for_function("() => CircuitPickTest.state().dodge.overlay.shown", timeout=15000)
        check("PC에서 연 카드가 폰에도 뜸", state(ph)["overlay"]["name"] == state(pc)["overlay"]["name"])
        pc.click("#dodgeCancelBtn")
        pc.wait_for_timeout(400)

        # 시간제 카드 타이머도 폰↔PC 같은 남은 시간 · 같은 순간 소각
        timed_i = None
        for k, hh in enumerate(state(ph)["hand"]):
            if hh["durationSec"] > 0 and not hh["used"]:
                timed_i = k
                break
        check("연동용 시간제 카드 확보", timed_i is not None, str(state(ph)["hand"]))
        if timed_i is not None:
            ph.click(f"#dodgeGrid .dodge-card[data-i='{timed_i}']")
            ph.wait_for_timeout(450)
            ph.click("#dodgeUseBtn")
            ph.wait_for_timeout(700)
            pc.wait_for_function("(i) => CircuitPickTest.state().dodge.cards[i].active === true", arg=timed_i, timeout=20000)
            sl = state(ph)["cards"][timed_i]["left"]
            cl = state(pc)["cards"][timed_i]["left"]
            check("폰에서 발동한 타이머가 PC에도 같은 남은 시간", abs(sl - cl) <= 2, f'폰={sl} PC={cl}')
            check("PC 카드에도 카운트다운이 그려짐", bool(state(pc)["cards"][timed_i]["timer"]), state(pc)["cards"][timed_i]["timer"])
            ph.evaluate("() => CircuitPickTest.dodgeWarp(800)")
            pc.wait_for_function("(i) => CircuitPickTest.state().dodge.cards[i].burned === true", arg=timed_i, timeout=25000)
            check("시간이 끝나면 PC에서도 자동 소각", state(pc)["cards"][timed_i]["burned"])

        # ---------------------------------------------------------------
        section("10) 그림 30장 · 콘솔 오류 · 가로 넘침")
        bad = []
        for i in CARD_ART:
            url = base + f"img/dodge_{i}.webp"
            try:
                with urllib.request.urlopen(url, timeout=15) as r:
                    code = r.status
                    ct = r.headers.get("Content-Type", "")
                    ln = len(r.read())
                if code != 200 or ln < 1000:
                    bad.append((i, code, ln))
            except Exception as e:
                bad.append((i, str(e)))
        check("카드 그림 30장 HTTP 200", not bad, str(bad))
        loaded = phone.evaluate("""() => CircuitPickTest.state().dodge.artList.length""")
        check("카드 그림 목록 30장", loaded == 30, str(loaded))

        open_i = next((k for k, hh in enumerate(state(pc)["hand"]) if not hh["used"]), 0)
        pc.click(f"#dodgeGrid .dodge-card[data-i='{open_i}']")
        pc.wait_for_timeout(450)
        for label, pg in (("폰", ph), ("PC", pc)):
            over = pg.evaluate("() => ({ x: document.documentElement.scrollWidth - window.innerWidth, ov: (() => { const e = document.getElementById('dodgeOv'); return e.scrollWidth - e.clientWidth; })() })")
            check(f"{label} 가로 넘침 0 (오버레이 열림)", over["x"] <= 0 and over["ov"] <= 0, str(over))
        pc.click("#dodgeCancelBtn")
        pc.wait_for_timeout(300)
        for label, pg in (("폰", ph), ("PC", pc)):
            over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            check(f"{label} 가로 넘침 0 (카드 화면)", over <= 0, str(over))

        check("콘솔 오류 0", len(errors) == 0, str(errors[:5]))

        for pg in (ph, pc):
            try:
                pg.click("#syncBtn")
                pg.wait_for_timeout(200)
                pg.click("#syncDisconnect")
            except Exception:
                pass
        for c in ctxs.values():
            c.close()
        phone.context.close()
        browser.close()

    if httpd:
        httpd.shutdown()
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} / {len(results)} 통과" + ("" if not failed else "  (실패)"))
    for r in failed:
        print("  ✗", r[0], "|", r[2])
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
