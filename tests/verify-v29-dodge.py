#!/usr/bin/env python3
"""
CIRCUIT PICK v29 · ⚡ 초능력 피구 — 소각되면 덱에서 빠지던 규칙 제거 · 매번 28장 전체에서 뽑기
====================================================================================
1) 단위 테스트(tests/index.html) 전부 통과 + v29 규칙(소각 목록 없음 · 늘 28장 풀)
2) 홈: 🧰 도구 · ● Patch 1.0.29 배지
3) **소각·덱 되살리기 UI 제거** — 화면 어디에도 `♻️ 덱 되살리기` 버튼 없음
   · 상단 요약에 `🔥 소각 N`·`남은 카드 N/28` 칩 없음 (대신 `🃏 전체 28장`)
   · VS 보기 두 팀 요약에도 소각 수·♻️ 없음 (손패 장수만)
4) 카드 뽑기 → 모두 뒷면 · 딜링 연출 · 1번째 터치 3D 앞면 · 2번째 터치 [🔥 사용]/[↩️ 취소]
5) [🔥 사용] → 불꽃 · `🔥 소각됨` 도장 · 회색 그림 (이번 손패 표시는 그대로)
6) ★ 소각돼도 덱은 그대로 28장 — 다음 [🃏 카드 뽑기]는 28장 전체에서 새로 뽑고,
   방금 사용한 카드도 다시 나옴(최대 40번 뽑기 안에 재등장)
7) ★v29 새 기능: 소각된 카드를 터치 → `[♻️ 사용 취소]` → 그 카드만 깨끗한 앞면(used 0)으로
   되살아나 다시 사용할 수 있음 (즉시형·시간제·VS 보기 모두)
8) 시간제 카드: 카운트다운 → 자동 소각 → 터치로 되살리기 → 타이머 초기화 확인
9) ⚔️ VS 보기: 패널 요약은 손패만 · 두 팀 각각 되살리기
10) 폰↔PC 연동: 뽑기·사용(소각)·[♻️ 사용 취소] 되살리기까지 그대로
11) 그림 28장 HTTP 200 · sw.js circuitpick-v29 · ?v=29 · 콘솔 오류 0 · 가로 넘침 0
12) 스크린샷: downloads/cp-v29-clean-summary-390.png (+ burned·revive·vs 캡처)

실행:
  python3 tests/verify-v29-dodge.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v29-dodge.py https://.../    # 라이브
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

PORT = 8841
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)
TEST_ROOM = str(random.randint(9500, 9899))

CARD_ART = ["lefthand", "magnet", "castle", "snowflake", "ball", "bounce", "twohand", "duckwalk", "silence",
            "shield", "rescue", "deathmatch", "wall", "carousel", "jail", "seizure",
            "magician", "invade", "nullify", "bind", "comeback", "bomb", "chance", "divine", "ironbody", "ice",
            "king", "double"]
assert len(CARD_ART) == 28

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


def open_dodge(page):
    page.click("#hubCards .hub-card[data-mode='dice']")
    page.wait_for_function("() => CircuitPickTest.state().view === 'dice'", polling=120, timeout=10000)
    page.click("#toolsTabs .tool-tab[data-tool='dodge']")
    page.wait_for_timeout(450)
    return page


def close_overlay(page):
    try:
        if page.evaluate("() => !document.getElementById('dodgeOv').hidden"):
            page.click("#dodgeCancelBtn")
            page.wait_for_timeout(400)
    except Exception:
        pass


def card_cut(page, scope="#dodgeGrid"):
    """카드 안 글자가 잘리지 않았는지 (scroll > client 이면 잘림)"""
    return page.evaluate("""(sel) => Array.from(document.querySelectorAll(sel + ' .dodge-card')).map(b => {
        const poke = b.querySelector('.dcpoke'), eff = b.querySelector('.dp-eff');
        const nm = b.querySelector('.dc-name'), sk = b.querySelector('.dc-skill');
        const top = b.querySelector('.dp-top'), side = b.querySelector('.dp-side');
        return { i: b.dataset.i, name: nm.textContent,
                 pokeCut: poke.scrollHeight - poke.clientHeight,
                 effCut: eff.scrollHeight - eff.clientHeight,
                 nameCut: nm.scrollWidth - nm.clientWidth,
                 nameOverflow: nm.offsetLeft + nm.offsetWidth - side.offsetLeft,
                 topCut: top.scrollHeight - top.clientHeight,
                 skillCut: sk.scrollHeight - sk.clientHeight };
      })""", scope)


def art_cover(page, i=0, scope="#dodgeGrid"):
    """액자(그림) 위에 뜬 조작 요소가 있는지 — 1번째 터치엔 아무것도 없어야 함"""
    return page.evaluate("""(a) => {
        const c = document.querySelector(a[0] + ' .dodge-card[data-i="' + a[1] + '"]');
        if (!c) return null;
        const art = c.querySelector('.dc-art');
        const frame = c.querySelector('.dp-frame');
        const ar = art.getBoundingClientRect();
        const cover = [];
        c.querySelectorAll('.dc-acts, .dc-use, .dc-cancel, .dc-re, .dc-re2').forEach(el => {
          const r = el.getBoundingClientRect();
          const hit = !(r.right <= ar.left || r.left >= ar.right || r.bottom <= ar.top || r.top >= ar.bottom);
          if (hit) cover.push((el.className || '') + '@' + Math.round(r.width) + 'x' + Math.round(r.height));
        });
        return { cover: cover, acts: !!c.querySelector('.dc-acts'),
                 hasActs: frame.classList.contains('has-acts'),
                 artFilter: getComputedStyle(art).filter };
      }""", [scope, i])


def tap_card(page, i, fy=0.22, scope="#dodgeGrid"):
    """카드 가운데 위쪽(그림 영역)을 눌러 '카드 본체' 터치를 흉내냅니다"""
    box = page.evaluate("""(a) => {
        const c = document.querySelector(a[0] + ' .dodge-card[data-i="' + a[1] + '"]');
        const r = c.getBoundingClientRect();
        return { x: r.x, y: r.y, w: r.width, h: r.height };
      }""", [scope, i])
    page.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] * fy)


def tap_rev(page, i, scope="#dodgeGrid"):
    """[♻️ 사용 취소] 를 실제 손가락처럼 '보이는 가운데'를 눌러 탭합니다
       (앞면이 rotateY(180)로 뒤집혀 있어 Playwright 의 요소 클릭 좌표가 어긋날 수 있음)"""
    box = page.evaluate("""(a) => {
        const c = document.querySelector(a[0] + ' .dodge-card[data-i="' + a[1] + '"]');
        const b = c ? c.querySelector('.dc-rev') : null;
        if (!b) return null;
        const r = b.getBoundingClientRect();
        return { x: r.x, y: r.y, w: r.width, h: r.height };
      }""", [scope, i])
    if not box:
        raise AssertionError("dc-rev not found")
    page.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] / 2)


def revive_btn(page, i, scope="#dodgeGrid"):
    """.dc-rev([♻️ 사용 취소]) 버튼의 글자·위치·보임 여부"""
    return page.evaluate("""(a) => {
        const c = document.querySelector(a[0] + ' .dodge-card[data-i="' + a[1] + '"]');
        if (!c) return null;
        const b = c.querySelector('.dc-rev');
        if (!b) return { exists: false };
        const br = b.getBoundingClientRect(), cr = c.getBoundingClientRect();
        const cs = getComputedStyle(b);
        return { exists: true, text: b.textContent.trim(), title: b.getAttribute('title') || '',
                 aria: b.getAttribute('aria-label') || '',
                 inside: br.left >= cr.left - 1 && br.right <= cr.right + 1 &&
                         br.top >= cr.top - 1 && br.bottom <= cr.bottom + 1,
                 w: Math.round(br.width), h: Math.round(br.height),
                 visible: cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0.1,
                 pointer: cs.pointerEvents };
      }""", [scope, i])


def no_reset_ui(page):
    """소각 수 칩·덱 되살리기 버튼이 화면 어디에도 없는지"""
    return page.evaluate("""() => ({
        resetBtns: document.querySelectorAll('#dodgeReset, .dsum-reset, .dvs-reset, [data-reset]').length,
        sumSmeltText: (document.getElementById('dodgeSum').innerText || '').indexOf('소각') >= 0,
        sumResetText: (document.getElementById('dodgeSum').innerText || '').indexOf('되살리기') >= 0,
        viewResetText: (document.getElementById('viewDodge').innerText || '').indexOf('덱 되살리기') >= 0,
        sumText: (document.getElementById('dodgeSum').innerText || '').replace(/\\s+/g, ' ').trim()
      })""")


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
        page.wait_for_function("() => window.__testResults", polling=120, timeout=20000)
        tr = page.evaluate("() => window.__testResults")
        check(f"단위 테스트 {tr['total'] - tr['failed']}/{tr['total']} 통과", tr["failed"] == 0,
              str([r["name"] for r in tr["results"] if not r["pass"]][:5]))
        ctx.close()

        # ---------------------------------------------------------------
        section("2) 홈 · 패치 배지 · 초능력 피구 화면")
        phone = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        phone.on("console", lambda m: errors.append("phone:" + m.text) if m.type == "error" else None)
        phone.on("pageerror", lambda e: errors.append("phone:" + str(e)))
        phone.goto(base, wait_until="load")
        phone.wait_for_function("() => window.CircuitPickTest", polling=120, timeout=15000)
        check("Patch 배지 1.0.29", PATCH_TAG == "Patch 1.0.29", PATCH_TAG)
        check("Patch 배지 글자 보임", phone.is_visible("#patchRefresh"))
        open_dodge(phone)
        check("초능력 피구 화면이 보임", phone.is_visible("#viewDodge"))
        tabs = phone.evaluate("() => Array.from(document.querySelectorAll('#toolsTabs .tool-tab')).map(b => b.textContent.trim())")
        check("도구 서브 탭 3개 (주사위·뽑기·초능력 피구)", len(tabs) == 3 and "초능력 피구" in tabs[2], str(tabs))

        # ---------------------------------------------------------------
        section("3) ★ 소각 수 칩 · ♻️ 덱 되살리기 UI 가 완전히 사라짐")
        ui = no_reset_ui(phone)
        check("화면에 덱 되살리기 버튼 0개 (#dodgeReset · .dsum-reset · .dvs-reset · [data-reset])",
              ui["resetBtns"] == 0, str(ui["resetBtns"]))
        check("상단 요약에 '소각' 글자 없음", not ui["sumSmeltText"], ui["sumText"])
        check("상단 요약에 '되살리기' 없음", not ui["sumResetText"], ui["sumText"])
        check("화면 어디에도 '덱 되살리기' 글자 없음", not ui["viewResetText"])
        check("상단 요약은 '전체 28장' + 손패만", "28" in ui["sumText"] and ui["sumText"].startswith("🃏 전체"),
              ui["sumText"])
        st = state(phone)
        check("디버그 상태에 resetShown 없음(버튼 자체가 없음)", st.get("resetShown") is False, str(st.get("resetShown")))
        check("요약 칩이 한 줄로 깔끔 (가로 넘침 0)",
              phone.evaluate("() => { const s = document.getElementById('dodgeSum'); return s.scrollWidth - s.clientWidth }") <= 0)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v29-clean-summary-390.png"))

        # ---------------------------------------------------------------
        section("4) 카드 뽑기 · 1번째/2번째 터치")
        check("기본 시트 🔵 청팀 · 🔴 홍팀",
              [s["title"] for s in st["sheets"] if s["id"]] == ["🔵 청팀", "🔴 홍팀"], str(st["sheets"]))
        phone.click("#dodgeCounts .dodge-cnt[data-n='4']")
        phone.wait_for_timeout(200)
        phone.click("#dodgeDrawBtn")
        phone.wait_for_timeout(90)
        mid = phone.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b => ({
          t: b.style.transform, o: b.style.opacity }))""")
        check("뽑으면 카드가 가운데에서 날아오는 딜링 연출",
              any(m["t"] for m in mid) and any(m["o"] not in ("", "1") for m in mid), str(mid)[:160])
        phone.wait_for_timeout(1600)
        st = state(phone)
        check("카드 4장이 모두 뒷면", len(st["hand"]) == 4 and all(not c["open"] and not c["burned"] for c in st["cards"]),
              str(st["handIds"]))
        check("카드 그림이 4장 다 로드됨",
              phone.evaluate("() => Array.from(document.querySelectorAll('#dodgeGrid .dc-art')).every(i => i.complete && i.naturalWidth > 0)"))
        tap_card(phone, 0)
        phone.wait_for_timeout(700)
        st = state(phone)
        c0 = st["cards"][0]
        check("1번째 터치 → 3D로 앞면", c0["open"] and c0["revealed"], str(c0)[:120])
        check("1번째 터치엔 [사용]/[취소] 없음 (가림 0)", not c0["acts"] and art_cover(phone, 0)["cover"] == [], str(c0)[:120])
        tap_card(phone, 0)
        phone.wait_for_timeout(450)
        check("2번째 터치 → [🔥 사용]/[↩️ 취소] + 🔄", state(phone)["cards"][0]["acts"]
              and state(phone)["cards"][0]["canRerollFront"])
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-cancel")
        phone.wait_for_timeout(450)
        st = state(phone)
        check("취소하면 소각 안 되고 깨끗한 앞면 유지",
              st["used"] == 0 and not st["cards"][0]["burned"] and st["cards"][0]["open"], str(st["cards"][0])[:120])

        # ---------------------------------------------------------------
        section("5) [🔥 사용] — 불꽃 · `🔥 소각됨` 도장 (이번 손패 표시는 그대로)")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['nullify','king','lefthand'])")
        phone.wait_for_timeout(500)
        tap_card(phone, 0)
        phone.wait_for_timeout(550)
        tap_card(phone, 0)
        phone.wait_for_timeout(350)
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        phone.wait_for_timeout(120)
        check("사용하면 카드 자리에서 불꽃 연출",
              phone.evaluate("""() => !!document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-flame')"""))
        phone.wait_for_timeout(1500)
        st = state(phone)
        badge = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          return { stamp: getComputedStyle(c.querySelector('.dc-burned')).display,
                   stampText: c.querySelector('.dc-burned').textContent.trim(),
                   gray: getComputedStyle(c.querySelector('.dc-art')).filter,
                   burned: c.classList.contains('burned') };
        }""")
        check("즉시형 카드가 바로 소각됨 (used)", st["cards"][0]["burned"] and st["used"] == 1, str(st["hand"][0])[:120])
        check("'🔥 소각됨' 도장과 회색 그림이 그대로", badge["stamp"] != "none" and "grayscale" in badge["gray"]
              and "소각" in badge["stampText"] and badge["burned"], str(badge))
        ui = no_reset_ui(phone)
        check("소각해도 화면에 되살리기 버튼은 생기지 않음(개별 되살리기만)", ui["resetBtns"] == 0, str(ui["resetBtns"]))
        check("소각해도 덱 표시는 그대로 '전체 28장'", "28" in ui["sumText"] and not ui["sumSmeltText"], ui["sumText"])
        phone.screenshot(path=os.path.join(SHOTS, "cp-v29-burned-390.png"))

        # ---------------------------------------------------------------
        section("6) ★v29 새 기능 — 소각된 카드 터치 → [♻️ 사용 취소] → 되살리기")
        before = state(phone)
        tap_card(phone, 0)
        phone.wait_for_timeout(450)
        rb = revive_btn(phone, 0)
        check("소각된 카드를 누르면 [♻️ 사용 취소] 가 뜸",
              rb and rb["exists"] and "사용 취소" in rb["text"] and "♻️" in rb["text"], str(rb))
        check("[♻️ 사용 취소] 가 카드 안에 들어옴 · 보임 · 탭 가능",
              rb and rb["inside"] and rb["visible"] and rb["pointer"] == "auto" and rb["w"] >= 30, str(rb))
        st = state(phone)
        check("버튼이 떠도 카드는 아직 소각 상태", st["cards"][0]["burned"] and st["hand"][0]["used"], str(st["hand"][0])[:120])
        phone.screenshot(path=os.path.join(SHOTS, "cp-v29-revive-390.png"))
        tap_rev(phone, 0)
        phone.wait_for_timeout(700)
        st = state(phone)
        c0 = st["cards"][0]
        check("누르면 그 카드가 되살아남 (used 0 · 타이머 초기화)",
              (not c0["burned"]) and (not st["hand"][0]["used"]) and st["hand"][0]["endsAt"] == 0
              and st["hand"][0]["startedAt"] == 0, str(st["hand"][0])[:160])
        check("되살아난 카드는 깨끗한 앞면 (revealed · 그림 원래 색)",
              c0["open"] and st["hand"][0]["revealed"] and not c0["acts"], str(c0)[:140])
        check("'🔥 소각됨' 도장이 사라짐",
              phone.evaluate("""() => getComputedStyle(document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-burned')).display""") == "none")
        check("[♻️ 사용 취소] 버튼도 같이 사라짐", not revive_btn(phone, 0)["exists"])
        check("되살리기 안내 문구", "되살렸" in phone.inner_text("#toast"), phone.inner_text("#toast"))
        check("다른 카드는 그대로 (손패 3장 유지)", st["handIds"] == before["handIds"], f'{before["handIds"]} → {st["handIds"]}')
        # 되살린 카드를 다시 사용할 수 있는지 (되살아난 카드는 이미 깨끗한 앞면 → 한 번 누르면 [사용]/[취소])
        tap_card(phone, 0)
        phone.wait_for_timeout(450)
        st = state(phone)
        check("★ 되살린 카드를 다시 [🔥 사용]할 수 있음",
              st["cards"][0]["acts"] and st["cards"][0]["open"], str(st["cards"][0])[:140])
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        phone.wait_for_timeout(1600)
        check("다시 사용하면 다시 소각 표시", state(phone)["cards"][0]["burned"])
        # 버튼 토글 (누를 때마다 열림 ↔ 닫힘)
        tap_card(phone, 0)
        phone.wait_for_timeout(400)
        check("소각 카드를 누르면 [♻️ 사용 취소] 가 다시 뜸", revive_btn(phone, 0)["exists"], str(revive_btn(phone, 0)))
        tap_card(phone, 0)
        phone.wait_for_timeout(400)
        check("한 번 더 누르면 닫힘 (토글)", not revive_btn(phone, 0)["exists"])
        check("닫혀도 카드는 그대로 소각 상태", state(phone)["cards"][0]["burned"])

        # ---------------------------------------------------------------
        section("7) 시간제 카드 — 카운트다운 → 자동 소각 → 되살리기")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['king','ice','lefthand'])")
        phone.wait_for_timeout(500)
        tap_card(phone, 0)
        phone.wait_for_timeout(500)
        tap_card(phone, 0)
        phone.wait_for_timeout(350)
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        phone.wait_for_timeout(700)
        st = state(phone)
        check("시간제 카드는 바로 소각되지 않고 발동 중", st["cards"][0]["active"] and not st["cards"][0]["burned"],
              str(st["cards"][0])[:140])
        check("카드 위에 카운트다운·진행 바", ":" in st["cards"][0]["timer"] and st["cards"][0]["bar"].endswith("%"),
              f'{st["cards"][0]["timer"]} {st["cards"][0]["bar"]}')
        phone.evaluate("() => CircuitPickTest.dodgeWarp(700)")
        phone.wait_for_timeout(2200)
        st = state(phone)
        check("시간이 끝나면 자동 소각", st["cards"][0]["burned"] and "시간 종료" in phone.inner_text("#toast"),
              phone.inner_text("#toast"))
        tap_card(phone, 0)
        phone.wait_for_timeout(400)
        check("시간 종료로 소각된 카드도 [♻️ 사용 취소] 로 되살릴 수 있음", revive_btn(phone, 0)["exists"], str(revive_btn(phone, 0)))
        tap_rev(phone, 0)
        phone.wait_for_timeout(700)
        st = state(phone)
        check("되살린 시간제 카드는 타이머가 0으로 초기화 (발동 중 아님)",
              not st["cards"][0]["burned"] and not st["cards"][0]["active"]
              and st["hand"][0]["startedAt"] == 0 and st["hand"][0]["endsAt"] == 0, str(st["hand"][0])[:200])
        check("다시 사용할 수 있는 깨끗한 앞면", st["hand"][0]["revealed"] and not st["hand"][0]["acts"])

        # ---------------------------------------------------------------
        section("8) ★ 매번 28장 전체에서 — 소각돼도 덱이 마르지 않음")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['ball','rescue'])")  # 둘 다 즉시형(0초)
        phone.wait_for_timeout(400)
        # 두 장 모두 사용(소각)
        for i in (0, 1):
            tap_card(phone, i)
            phone.wait_for_timeout(420)
            tap_card(phone, i)
            phone.wait_for_timeout(320)
            phone.click(f"#dodgeGrid .dodge-card[data-i='{i}'] .dc-use")
            phone.wait_for_timeout(1450)
        st = state(phone)
        check("손패 두 장이 모두 소각됨", st["used"] == 2 and all(c["burned"] for c in st["cards"]), str(st["handIds"]))
        check("그래도 덱은 28장 그대로", st["remaining"] == 28 and st["total"] == 28, f'{st["remaining"]}/{st["total"]}')
        phone.click("#dodgeCounts .dodge-cnt[data-n='6']")
        phone.wait_for_timeout(200)
        phone.click("#dodgeDrawBtn")
        phone.wait_for_timeout(1600)
        st = state(phone)
        check("손패가 모두 소각된 뒤에도 카드 뽑기가 6장을 새로 뽑음", len(st["hand"]) == 6 and st["used"] == 0,
              str(st["handIds"]))
        check("'남은 카드가 N장이라…' 안내가 뜨지 않음", "남은 카드가" not in phone.inner_text("#toast"), phone.inner_text("#toast"))
        check("새 손패는 모두 뒷면", all(not c["open"] for c in st["cards"]))
        # 방금 쓴 'ball'(1성) 이 다시 나올 때까지 뽑기 (최대 40번)
        found = False
        for k in range(40):
            if "ball" in st["handIds"]:
                found = True
                break
            phone.click("#dodgeDrawBtn")
            phone.wait_for_timeout(1250)
            st = state(phone)
        check("★ 방금 사용한 카드(ball)도 다음 뽑기에서 다시 나옴", found,
              f'{k + 1}번 만에 · 마지막 손패 {st["handIds"]}')
        check("40번을 뽑아도 매번 6장 (덱 고갈 없음)", len(st["hand"]) == 6 and st["remaining"] == 28,
              f'{len(st["hand"])}장 · {st["remaining"]}/28')

        # ---------------------------------------------------------------
        section("9) ⚔️ VS 보기 — 두 팀 요약은 손패만 · 팀별 되살리기")
        close_overlay(phone)
        phone.evaluate("() => CircuitPickTest.dodgeSetVs(true)")
        phone.wait_for_timeout(800)
        st = state(phone)
        vs = st["vs"]
        check("VS 보기 켜짐 (두 팀 패널)", vs["on"] and len(vs["panels"]) == 2, str(vs["on"]))
        check("두 팀 패널 = 청팀 · 홍팀", [p["title"] for p in vs["panels"]] == ["🔵 청팀", "🔴 홍팀"],
              str([p["title"] for p in vs["panels"]]))
        team_a, team_b = vs["a"], vs["b"]
        phone.evaluate("(t) => CircuitPickTest.dodgeSetHandFor(t, ['nullify','rescue'])", team_a)
        phone.evaluate("(t) => CircuitPickTest.dodgeSetHandFor(t, ['lefthand','magnet'])", team_b)
        phone.wait_for_timeout(600)
        tap_card(phone, 0, scope="#dodgeVsGridA")
        phone.wait_for_timeout(500)
        tap_card(phone, 0, scope="#dodgeVsGridA")
        phone.wait_for_timeout(350)
        phone.click("#dodgeVsGridA .dodge-card[data-i='0'] .dc-use")
        phone.wait_for_timeout(1500)
        st = state(phone)
        pa = st["vs"]["panels"][0]
        check("VS 청팀 카드 사용 → 소각 표시", pa["cards"][0]["burned"] and pa["used"] == 1, str(pa["hand"][0])[:140])
        check("VS 팀 요약에 '소각'·'남은'·'♻️' 없음 (손패 장수만)",
              "소각" not in pa["sumText"] and "♻️" not in pa["sumText"] and "남은" not in pa["sumText"], pa["sumText"])
        check("VS 팀 요약에 손패 장수 표시", "장" in pa["sumText"], pa["sumText"])
        tap_card(phone, 0, scope="#dodgeVsGridA")
        phone.wait_for_timeout(450)
        rbA = revive_btn(phone, 0, scope="#dodgeVsGridA")
        check("VS 에서도 소각 카드를 누르면 [♻️ 사용 취소]", rbA["exists"], str(rbA))
        tap_rev(phone, 0, scope="#dodgeVsGridA")
        phone.wait_for_timeout(700)
        st = state(phone)
        pa = st["vs"]["panels"][0]
        check("VS 청팀 카드를 되살림 (used 0 · 깨끗한 앞면)",
              (not pa["cards"][0]["burned"]) and pa["used"] == 0 and pa["hand"][0]["revealed"], str(pa["hand"][0])[:140])
        check("VS 되살리기는 다른 팀을 건드리지 않음", st["vs"]["panels"][1]["used"] == 0,
              str(st["vs"]["panels"][1]["hand"]))
        check("VS 에서도 덱 되살리기 버튼 0개", phone.evaluate("() => document.querySelectorAll('.dvs-reset, #dodgeReset').length") == 0)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v29-vs-390.png"))
        phone.evaluate("() => CircuitPickTest.dodgeSetVs(false)")
        phone.wait_for_timeout(500)
        check("다시 1팀 보기로", state(phone)["vs"]["on"] is False)

        # ---------------------------------------------------------------
        section("10) 폰↔PC 연동 — 뽑기 · 소각 · 되살리기 (" + TEST_ROOM + ")")
        ctxs = {}
        for label, vw, vh in (("폰", 390, 844), ("PC", 1280, 800)):
            ctxs[label] = browser.new_context(viewport={"width": vw, "height": vh})
        pages = {}
        for label, c in ctxs.items():
            pg = c.new_page()
            pg.on("console", lambda m, l=label: errors.append(l + ":" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e, l=label: errors.append(l + ":" + str(e)))
            pg.goto(base, wait_until="load")
            pg.wait_for_function("() => window.CircuitPickTest", polling=120, timeout=15000)
            pg.click("#syncBtn")
            pg.wait_for_timeout(300)
            pg.fill("#syncRoom", TEST_ROOM)
            pg.click("#syncConnect")
            pg.wait_for_function("() => CircuitPickTest.state().sync.connected === true", polling=120, timeout=30000)
            if pg.is_visible("#syncModal.show"):
                pg.click("#syncClose")
                pg.wait_for_timeout(250)
            pages[label] = pg
        ph, pc = pages["폰"], pages["PC"]
        ensure_home(ph)
        ensure_home(pc)
        open_dodge(ph)
        pc.wait_for_function("() => CircuitPickTest.state().view === 'dice' && CircuitPickTest.state().tool === 'dodge'",
                             polling=120, timeout=20000)
        check("PC가 초능력 피구 화면으로 따라옴", True)
        close_overlay(ph)
        ph.click("#dodgeCounts .dodge-cnt[data-n='4']")
        ph.wait_for_timeout(200)
        ph.click("#dodgeDrawBtn")
        ph.wait_for_timeout(1600)
        want = state(ph)["handIds"]
        ok_sync = False
        for _ in range(80):
            if state(pc)["handIds"] == want:
                ok_sync = True
                break
            pc.wait_for_timeout(100)
        check("폰에서 뽑은 4장이 PC에도 그대로", ok_sync, f'폰 {want} · PC {state(pc)["handIds"]}')
        # 폰에서 사용 → PC 에 소각 표시
        ph.evaluate("() => CircuitPickTest.dodgeSetHand(['nullify','rescue','ice'])")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.hand.length === 3", polling=120, timeout=20000)
        tap_card(ph, 0)
        ph.wait_for_timeout(450)
        tap_card(ph, 0)
        ph.wait_for_timeout(350)
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        ph.wait_for_timeout(1700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].burned === true", polling=120, timeout=20000)
        check("폰에서 사용한 카드가 PC에서도 소각됨", state(pc)["cards"][0]["burned"])
        check("PC 에도 '🔥 소각됨' 표시", pc.evaluate("""() => getComputedStyle(document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-burned')).display""") != "none")
        # ★ PC 에서 되살리기 → 폰에도 반영
        tap_card(pc, 0)
        pc.wait_for_timeout(450)
        check("PC 에서도 소각 카드를 누르면 [♻️ 사용 취소]", revive_btn(pc, 0)["exists"], str(revive_btn(pc, 0)))
        tap_rev(pc, 0)
        ph.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].burned === false", polling=120, timeout=20000)
        st_pc, st_ph = state(pc), state(ph)
        check("★ PC 되살리기가 폰에도 반영 (used 0 · 깨끗한 앞면)",
              (not st_pc["hand"][0]["used"]) and (not st_ph["hand"][0]["used"]) and st_ph["hand"][0]["revealed"]
              and st_ph["cards"][0]["open"], f'PC {st_pc["hand"][0]} · 폰 {st_ph["hand"][0]}')
        check("폰에도 '🔥 소각됨' 도장이 사라짐",
              ph.evaluate("""() => getComputedStyle(document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-burned')).display""") == "none")
        # 폰에서 다시 사용 → PC 에 다시 소각 (되살린 카드는 이미 앞면 → 한 번 누르면 [사용])
        tap_card(ph, 0)
        ph.wait_for_timeout(500)
        check("폰에서 되살린 카드의 [🔥 사용] 버튼이 다시 뜸", state(ph)["cards"][0]["acts"], str(state(ph)["cards"][0])[:140])
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        ph.wait_for_timeout(1700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].burned === true", polling=120, timeout=20000)
        check("되살린 카드를 다시 쓴 것이 PC에도 소각으로", state(pc)["cards"][0]["burned"])

        # ---------------------------------------------------------------
        section("11) 그림 · 버전 · 화면")
        bad = []
        for i in CARD_ART:
            url = base + f"img/dodge_{i}.webp"
            try:
                with urllib.request.urlopen(url, timeout=15) as r:
                    code = r.status
                    ln = len(r.read())
                if code != 200 or ln < 1000:
                    bad.append((i, code, ln))
            except Exception as e:
                bad.append((i, str(e)))
        check("카드 그림 28장 HTTP 200", not bad, str(bad))
        check("카드 그림 목록 28장", len(state(ph)["artList"]) == 28, str(len(state(ph)["artList"])))
        with urllib.request.urlopen(base + "sw.js", timeout=15) as r:
            swtxt = r.read().decode("utf-8", "replace")
        check("서비스 워커 캐시 circuitpick-v29", "circuitpick-v29" in swtxt)
        check("sw.js 스크립트 ?v=29", "'./js/app.js?v=29'" in swtxt and "'./js/core.js?v=29'" in swtxt)
        with urllib.request.urlopen(base, timeout=15) as r:
            htxt = r.read().decode("utf-8", "replace")
        check("index.html 스크립트 ?v=29", "js/core.js?v=29" in htxt and "js/app.js?v=29" in htxt)
        check("index.html Patch 1.0.29", "Patch 1.0.29" in htxt)
        close_overlay(ph)
        ph.click("#dodgeCounts .dodge-cnt[data-n='4']")
        ph.wait_for_timeout(200)
        ph.click("#dodgeDrawBtn")
        ph.wait_for_timeout(1600)
        clip = [c for c in card_cut(ph) if c["pokeCut"] > 1 or c["effCut"] > 1 or c["nameCut"] > 1
                or c["nameOverflow"] > 1 or c["topCut"] > 1 or c["skillCut"] > 1]
        check("카드 글자 잘림 0 (폰)", clip == [], str(clip)[:240])
        for label, pg in (("폰", ph), ("PC", pc)):
            over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            check(f"{label} 가로 넘침 0", over <= 0, str(over))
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
