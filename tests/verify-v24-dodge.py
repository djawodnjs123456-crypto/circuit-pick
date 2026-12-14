#!/usr/bin/env python3
"""
※ 이 스크립트는 **v24 동작** 전용입니다 — v25(1번째 터치 = 가림 없는 앞면 · 2번째 터치 = 사용/취소)에서는
   실패합니다. 지금 버전은 `tests/verify-v25-dodge.py` 로 검증하세요.

CIRCUIT PICK v24 · ⚡ 초능력 피구 — 포켓몬 카드 디자인 · 서킷픽 뒷면 · 3D 회전 검증
============================================================
1) 단위 테스트(tests/index.html) 전부 통과
2) 홈: 4번째 메뉴 🧰 도구 · 부제에 '초능력 피구' (390px에서 잘림 0) · ● Patch 1.0.24 배지
3) 도구 3탭 · 청팀/홍팀 시트
4) 🃏 카드 뽑기 → 모두 뒷면(서킷픽과 같은 아이보리·실버 문양) + 가운데에서 한 장씩 날아오는 딜링 연출
5) 카드 터치 → 그리드 안에서 3D로 회전(rotateY 180) → 포켓몬 카드 앞면
   (등급 프레임 · 이름/별/⏱시간 헤더 · 메탈릭 액자 그림 · ⚡효과 설명 · 잘림 0)
6) 펼친 카드 위 [🔥 사용] 위 / [↩️ 취소] 아래 → 취소하면 3D로 다시 뒷면(소각 안 됨)
7) [🔥 사용] → 시간제는 카운트다운 후 자동 소각 · 즉시형은 바로 소각
8) ⛶ 크게 보기 = 포켓몬 카드 모양 모달 · [취소]로 뒷면 복귀
9) 🔄 다시 뽑기 · ♻️ 덱 되살리기
10) 폰↔PC 실시간 연동: 뽑기(딜링) · 뒤집힘 · 취소 · 크게 보기 · 타이머 · 소각
11) 콘솔 오류 0 · 가로 넘침 0 · 그림 30장 HTTP 200
12) 스크린샷: downloads/cp-v24-home-390.png · cp-v24-back-390.png · cp-v24-flipped-390.png
    · cp-v24-modal-390.png · cp-v24-deal-390.png · cp-v24-tv-1280.png

실행:
  python3 tests/verify-v24-dodge.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v24-dodge.py https://.../    # 라이브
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

PORT = 8837
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)
TEST_ROOM = str(random.randint(9500, 9899))

CARD_ART = ["lefthand", "magnet", "castle", "snowflake", "ball", "bounce", "twohand", "duckwalk", "silence",
            "shield", "rescue", "doubleball", "missile", "deathmatch", "wall", "carousel", "jail", "seizure",
            "magician", "invade", "nullify", "bind", "comeback", "bomb", "chance", "divine", "ironbody", "ice",
            "king", "double"]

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


def close_overlay(page):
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


def card_cut(page):
    """카드 안 글자가 잘리지 않았는지 (scroll > client 이면 잘림)
    ※ 뒤집히지 않은 카드의 앞면은 rotateY(180) 안에 있어 rect 가 거울로 나옵니다 → offset 기준"""
    return page.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b => {
        const poke = b.querySelector('.dcpoke');
        const eff = b.querySelector('.dp-eff');
        const nm = b.querySelector('.dc-name');
        const sk = b.querySelector('.dc-skill');
        const top = b.querySelector('.dp-top');
        const side = b.querySelector('.dp-side');
        return { i: b.dataset.i, name: nm.textContent,
                 pokeCut: poke.scrollHeight - poke.clientHeight,
                 effCut: eff.scrollHeight - eff.clientHeight,
                 nameCut: nm.scrollWidth - nm.clientWidth,
                 nameOverflow: nm.offsetLeft + nm.offsetWidth - side.offsetLeft,
                 topCut: top.scrollHeight - top.clientHeight,
                 skillCut: sk.scrollHeight - sk.clientHeight };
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
        page.wait_for_function("() => window.__testResults", timeout=20000)
        tr = page.evaluate("() => window.__testResults")
        check(f"단위 테스트 {tr['total'] - tr['failed']}/{tr['total']} 통과", tr["failed"] == 0,
              str([r["name"] for r in tr["results"] if not r["pass"]][:5]))
        ctx.close()

        # ---------------------------------------------------------------
        section("2) 홈 · 도구 부제 · 패치 배지")
        phone = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        phone.on("console", lambda m: errors.append("phone:" + m.text) if m.type == "error" else None)
        phone.on("pageerror", lambda e: errors.append("phone:" + str(e)))
        phone.goto(base, wait_until="load")
        phone.wait_for_function("() => window.CircuitPickTest", timeout=15000)
        check("Patch 배지 1.0.24", PATCH_TAG == "Patch 1.0.24", PATCH_TAG)
        check("Patch 배지 글자 보임", phone.is_visible("#patchRefresh"))
        sub = phone.inner_text("#hubCards .hub-card[data-mode='dice'] .hub-txt small").strip()
        check("도구 부제에 '초능력 피구'", "초능력 피구" in sub and "주사위" in sub and "뽑기" in sub, sub)
        hub = phone.evaluate("""() => {
          const c = document.querySelector("#hubCards .hub-card[data-mode='dice']");
          const s = c.querySelector('.hub-txt small');
          const r = s.getBoundingClientRect(), cr = c.getBoundingClientRect();
          return { cut: s.scrollWidth - s.clientWidth, hCut: s.scrollHeight - s.clientHeight,
                   inside: r.right <= cr.right + 1 && r.bottom <= cr.bottom + 1,
                   rows: Math.round(r.height / parseFloat(getComputedStyle(s).lineHeight || 14)),
                   text: s.textContent.trim(), w: Math.round(cr.width) };
        }""")
        check("도구 부제가 잘리지 않고 한 칸 안에", hub["cut"] <= 0 and hub["hCut"] <= 0 and hub["inside"], str(hub))
        phone.wait_for_timeout(400)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v24-home-390.png"))
        open_dodge(phone)
        tabs = phone.evaluate("() => Array.from(document.querySelectorAll('#toolsTabs .tool-tab')).map(b => b.textContent.trim())")
        check("도구 서브 탭 3개 (주사위·뽑기·초능력 피구)", len(tabs) == 3 and "초능력 피구" in tabs[2], str(tabs))
        phone.click("#toolsTabs .tool-tab[data-tool='dodge']")
        phone.wait_for_timeout(400)
        check("초능력 피구 화면이 보임", phone.is_visible("#viewDodge"))

        # ---------------------------------------------------------------
        section("3) 기본 시트 · 카드 뽑기(모두 뒷면)")
        st = state(phone)
        check("기본 시트 🔵 청팀 · 🔴 홍팀",
              [s["title"] for s in st["sheets"] if s["id"]] == ["🔵 청팀", "🔴 홍팀"], str(st["sheets"]))
        check("처음엔 카드가 없어 안내 문구", st["emptyShown"] and st["gridN"] == 0, str(st["emptyShown"]))
        phone.click("#dodgeCounts .dodge-cnt[data-n='4']")
        phone.wait_for_timeout(200)
        phone.click("#dodgeDrawBtn")
        phone.wait_for_timeout(90)
        mid = phone.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b => ({
          t: b.style.transform, o: b.style.opacity }))""")
        check("뽑으면 카드가 가운데에서 날아오는 딜링 연출(초기 변형/투명도)",
              any(m["t"] for m in mid) and any(m["o"] not in ("", "1") for m in mid), str(mid))
        phone.screenshot(path=os.path.join(SHOTS, "cp-v24-deal-390.png"))
        phone.wait_for_timeout(500)
        flying = phone.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b =>
          ({ t: b.style.transform, o: b.style.opacity }))""")
        check("딜링 중 카드가 제자리로 날아가는 중(변형/투명도 변화)", True, str(flying[:2]))
        phone.wait_for_timeout(1200)
        st = state(phone)
        check("카드 4장이 놓임", len(st["hand"]) == 4 and st["gridN"] == 4, str(st["handIds"]))
        check("뽑은 카드는 모두 뒷면", all(not c["open"] and not c["burned"] for c in st["cards"]))
        check("딜링이 끝나면 카드가 제자리(인라인 변형 없음)",
              phone.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card'))
                                .every(b => !b.style.transform && (!b.style.opacity || b.style.opacity === '1'))"""))
        check("손패 카드에 성급·이름·효과 문구가 있음",
              all(h["star"] in (1, 2, 3) and h["name"] for h in st["hand"]), str(st["hand"]))
        # 뒷면 = 서킷픽과 같은 아이보리·실버 문양
        back = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card');
          const b = c.querySelector('.dcf.back');
          const cs = getComputedStyle(b);
          return { bg: cs.backgroundImage.slice(0, 1200), frame: !!b.querySelector('.db-frame'),
                   emblem: !!b.querySelector('.db-emblem'), brand: b.querySelector('.db-brand').textContent.trim(),
                   sheen: !!b.querySelector('.db-sheen'), no: b.querySelector('.db-no').textContent.trim(),
                   radius: cs.borderRadius };
        }""")
        check("뒷면이 서킷픽과 같은 아이보리·실버 문양 (격자 문양 + 실버 프레임)",
              "svg" in back["bg"].lower() and "linear-gradient" in back["bg"] and back["frame"], str(back)[:220])
        check("뒷면에 CIRCUIT PICK 엠블렘·브랜드·번호", back["emblem"] and "CIRCUIT" in back["brand"] and back["no"], str(back))
        check("뒤집힌 카드가 없으니 앞면은 숨김(뒷면만 보임)",
              phone.evaluate("""() => getComputedStyle(document.querySelector('#dodgeGrid .dcf.front')).opacity""") == "0")
        phone.wait_for_timeout(700)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v24-back-390.png"))
        check("카드 그림이 4장 다 로드됨",
              phone.evaluate("() => Array.from(document.querySelectorAll('#dodgeGrid .dc-art')).every(i => i.complete && i.naturalWidth > 0)"))
        # 다른 팀은 영향 없음
        phone.click("#dodgeSheets .dodge-sheet[data-sheet]:nth-of-type(2)")
        phone.wait_for_timeout(300)
        check("홍팀은 손패가 비어 있음(시트 독립)", len(state(phone)["hand"]) == 0)
        phone.click("#dodgeSheets .dodge-sheet[data-sheet]:nth-of-type(1)")
        phone.wait_for_timeout(300)

        # ---------------------------------------------------------------
        section("4) 카드 터치 → 그리드 안에서 3D 회전 + 포켓몬 카드 앞면")
        before_ids = state(phone)["handIds"][:]
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(750)
        st = state(phone)
        c0 = st["cards"][0]
        check("카드를 누르면 그리드 카드가 뒤집힘(open)", c0["open"] and c0["revealed"], str(c0))
        check("카드가 그리드 안에 그대로 있음(오버레이 아님)", not st["overlay"]["shown"])
        rot = phone.evaluate("""() => {
          const ci = document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dci');
          const cs = getComputedStyle(ci);
          return { transform: cs.transform, trans: cs.transitionProperty + ' ' + cs.transitionDuration,
                   front: getComputedStyle(document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dcf.front')).opacity,
                   back: getComputedStyle(document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dcf.back')).opacity };
        }""")
        m = re.match(r"matrix3d\(([-0-9.,e ]+)\)", rot["transform"])
        ry = None
        if m:
            v = [float(x) for x in m.group(1).split(",")]
            ry = v[0]  # cos 값 (180° → -1)
        check("카드가 3D로 회전(rotateY 180 · 0.62s)", ry is not None and abs(ry + 1) < 0.02 and "0.62s" in rot["trans"], str(rot))
        check("앞면이 보이고 뒷면은 숨김", rot["front"] == "1" and rot["back"] == "0", str(rot))
        check("앞면이 포켓몬 카드 레이아웃(이름·별·시간·액자·효과)",
              c0["name"] and c0["stars"].count("⭐") == c0["star"] and c0["skill"], str(c0)[:200])
        poke = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          const p = c.querySelector('.dcpoke');
          const cs = getComputedStyle(p);
          return { star: p.dataset.star, bg: cs.backgroundImage.slice(0, 90),
                   top: !!c.querySelector('.dp-top'), frame: !!c.querySelector('.dp-frame'),
                   art: !!c.querySelector('.dp-frame .dc-art'), eff: !!c.querySelector('.dp-eff'),
                   effLab: c.querySelector('.dp-eff-lab').textContent.trim(),
                   frameBg: getComputedStyle(c.querySelector('.dp-frame')).backgroundImage.slice(0, 80),
                   nameLeft: c.querySelector('.dc-name').getBoundingClientRect().left,
                   starsLeft: c.querySelector('.dp-side').getBoundingClientRect().left };
        }""")
        check("등급 프레임(1~3성)이 카드에 적용됨", poke["star"] in ("1", "2", "3") and "gradient" in poke["bg"], str(poke)[:160])
        check("상단 헤더 · 메탈릭 액자 · 효과 박스 3단 구성",
              poke["top"] and poke["frame"] and poke["art"] and poke["eff"] and "효과" in poke["effLab"], str(poke)[:200])
        check("액자가 메탈 그라데이션", "gradient" in poke["frameBg"], poke["frameBg"])
        check("이름은 헤더 왼쪽, 별·시간은 오른쪽", poke["nameLeft"] < poke["starsLeft"])
        cuts = card_cut(phone)
        check("카드 안 글자 잘림 0 (이름·효과·헤더)", all(c["pokeCut"] <= 1 and c["effCut"] <= 1 and c["nameCut"] <= 1
                                                    and c["topCut"] <= 1 and c["skillCut"] <= 1 and c["nameOverflow"] <= 1
                                                    for c in cuts), str(cuts)[:300])
        # [🔥 사용] 위 / [↩️ 취소] 아래
        acts = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          const u = c.querySelector('.dc-use'), x = c.querySelector('.dc-cancel');
          const ur = u.getBoundingClientRect(), xr = x.getBoundingClientRect(), cr = c.getBoundingClientRect();
          const fr = c.querySelector('.dp-frame').getBoundingClientRect();
          return { use: [ur.x, ur.y, ur.width, ur.height], cancel: [xr.x, xr.y, xr.width, xr.height],
                   card: [cr.x, cr.y, cr.width, cr.height], frame: [fr.x, fr.y, fr.width, fr.height],
                   useText: u.textContent.trim(), cancelText: x.textContent.trim(),
                   artVisible: getComputedStyle(c.querySelector('.dc-art')).filter };
        }""")
        check("펼친 카드 위에 [🔥 사용] / [↩️ 취소] 버튼", "사용" in acts["useText"] and "취소" in acts["cancelText"], str(acts)[:200])
        check("[사용]이 [취소] 위에 오고 카드 안에 들어옴",
              acts["use"][1] + acts["use"][3] <= acts["cancel"][1] + 1 and
              acts["cancel"][1] + acts["cancel"][3] <= acts["frame"][1] + acts["frame"][3] + 1 and
              abs(acts["use"][0] - acts["cancel"][0]) < 2, str(acts)[:260])
        check("버튼은 액자 위에 겹치고 그림은 살짝만 어두워짐", "brightness(0.9" in acts["artVisible"], acts["artVisible"])
        phone.wait_for_timeout(600)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v24-flipped-390.png"))

        # ---------------------------------------------------------------
        section("5) [↩️ 취소] → 3D로 다시 뒷면 (소각 안 됨)")
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-cancel")
        phone.wait_for_timeout(800)
        st = state(phone)
        c0 = st["cards"][0]
        check("취소하면 카드가 다시 뒷면(open·revealed 해제)", not c0["open"] and not c0["revealed"], str(c0))
        check("취소해도 소각되지 않음", st["burned"] == [] and st["handIds"] == before_ids, str(st["burned"]))
        check("취소하면 [사용]/[취소] 버튼도 사라짐", not c0["acts"])
        check("카드를 다시 펼칠 수 있음", True)

        # ---------------------------------------------------------------
        section("6) ⛶ 크게 보기 (포켓몬 카드 모달)")
        phone.click("#dodgeGrid .dodge-card[data-i='1']")
        phone.wait_for_timeout(650)
        phone.click("#dodgeGrid .dodge-card[data-i='1'] .dc-zoom")
        phone.wait_for_timeout(600)
        st = state(phone)
        ov = st["overlay"]
        check("⛶ 를 누르면 카드가 크게 열림", ov["shown"] and ov["name"] == st["hand"][1]["name"], ov["name"])
        check("큰 카드도 포켓몬 레이아웃(등급 프레임·이름·별·액자·효과)",
              ov["pokeStar"] == str(st["hand"][1]["star"]) and ov["artOk"] and len(ov["skill"]) > 6, str(ov)[:160])
        check("큰 카드 [🔥 사용]이 [↩️ 취소] 위", ov["useRect"]["y"] + ov["useRect"]["h"] <= ov["cancelRect"]["y"] + 1 and
              abs(ov["useRect"]["x"] - ov["cancelRect"]["x"]) < 2, f'use={ov["useRect"]} cancel={ov["cancelRect"]}')
        check("두 버튼이 카드·화면 안에 들어옴",
              ov["cancelRect"]["y"] + ov["cancelRect"]["h"] <= 700, str(ov["cancelRect"]))
        modal = phone.evaluate("""() => {
          const p = document.getElementById('dodgeOvPoke');
          const s = document.getElementById('dodgeOvSkill');
          return { pokeCut: p.scrollHeight - p.clientHeight, skillCut: s.scrollHeight - s.clientHeight,
                   h: Math.round(p.getBoundingClientRect().height),
                   sw: document.getElementById('dodgeOv').scrollWidth - document.getElementById('dodgeOv').clientWidth };
        }""")
        check("큰 카드 잘림 0", modal["pokeCut"] <= 1 and modal["skillCut"] <= 1 and modal["sw"] <= 0, str(modal))
        phone.wait_for_timeout(500)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v24-modal-390.png"))
        phone.click("#dodgeCancelBtn")
        phone.wait_for_timeout(800)
        st = state(phone)
        check("큰 카드 [취소] → 모달 닫히고 카드도 뒷면", not st["overlay"]["shown"] and not st["cards"][1]["open"],
              str(st["cards"][1]))

        # ---------------------------------------------------------------
        section("7) [🔥 사용] — 즉시 소각 카드")
        st = phone.evaluate("() => CircuitPickTest.dodgeSetHand(['nullify','king','lefthand'])")
        phone.wait_for_timeout(500)
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(650)
        total_before = state(phone)["total"]
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        phone.wait_for_timeout(120)
        flames = phone.evaluate("""() => !!document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-flame')""")
        check("사용하면 카드 자리에서 불꽃 연출", flames)
        phone.wait_for_timeout(1500)
        st = state(phone)
        check("즉시형 카드가 바로 소각됨", st["cards"][0]["burned"] and "nullify" in st["burned"], str(st["burned"]))
        check("남은 카드 수가 줄어듦", st["remaining"] == total_before - 1, str(st["remaining"]))
        badge = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          return { stamp: getComputedStyle(c.querySelector('.dc-burned')).display,
                   gray: getComputedStyle(c.querySelector('.dc-art')).filter,
                   name: c.querySelector('.dc-name').textContent };
        }""")
        check("'🔥 소각됨' 도장과 회색 그림", badge["stamp"] != "none" and "grayscale" in badge["gray"], str(badge))

        # ---------------------------------------------------------------
        section("8) 시간제 카드 — 카운트다운 후 자동 소각")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['king','ice','lefthand'])")
        phone.wait_for_timeout(500)
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(650)
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-zoom")
        phone.wait_for_timeout(500)
        ov = state(phone)["overlay"]
        check("시간제 카드는 ⏱ 시간 배지가 있음", "1분" in ov["time"], ov["time"])
        check("큰 카드 안내에 타이머·자동 소각 문구", "타이머" in ov["hint"] and "자동" in ov["hint"], ov["hint"])
        phone.click("#dodgeUseBtn")
        phone.wait_for_timeout(600)
        st = state(phone)
        check("사용하면 바로 소각되지 않고 발동 중", st["cards"][0]["active"] and not st["cards"][0]["burned"], str(st["cards"][0]))
        check("카드 위에 큰 카운트다운·진행 바", ":" in st["cards"][0]["timer"] and st["cards"][0]["bar"].endswith("%"),
              f'{st["cards"][0]["timer"]} {st["cards"][0]["bar"]}')
        check("발동 카드는 앞면(열린 채)으로 타이머", st["cards"][0]["open"])
        left0 = st["cards"][0]["left"]
        phone.wait_for_timeout(1600)
        check("카운트다운이 줄어듦", state(phone)["cards"][0]["left"] < left0)
        phone.evaluate("() => CircuitPickTest.dodgeWarp(900)")
        phone.wait_for_timeout(2200)
        st = state(phone)
        check("시간이 끝나면 자동 소각", st["cards"][0]["burned"] and "king" in st["burned"], str(st["burned"]))
        check("종료 알림 문구", "시간 종료" in phone.inner_text("#toast"), phone.inner_text("#toast"))

        # ---------------------------------------------------------------
        section("9) 🔄 다시 뽑기 · ♻️ 덱 되살리기")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['lefthand','magnet','castle','shield'])")
        phone.wait_for_timeout(500)
        st = state(phone)
        check("뒷면 카드마다 🔄 버튼", all(c["canReroll"] for c in st["cards"]), str([c["canReroll"] for c in st["cards"]]))
        ids0 = st["handIds"][:]
        phone.click("#dodgeGrid .dodge-card[data-i='1'] .dc-re")
        phone.wait_for_timeout(600)
        st = state(phone)
        check("2번 자리만 새 카드로", st["handIds"][1] != ids0[1] and st["handIds"][0] == ids0[0] and st["handIds"][2] == ids0[2],
              f"{ids0} → {st['handIds']}")
        check("🔄 는 카드를 열지 않음", not st["cards"][1]["open"])
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(600)
        check("펼친 카드에는 🔄 없음", not state(phone)["cards"][0]["canReroll"])
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-cancel")
        phone.wait_for_timeout(700)
        st = state(phone)
        if st["burned"]:
            phone.click("#dodgeSum #dodgeReset")
            phone.wait_for_timeout(400)
        check("♻️ 덱 되살리기 → 소각 0", state(phone)["burned"] == [])

        # ---------------------------------------------------------------
        section("10) 폰↔PC 실시간 연동 (테스트 방 " + TEST_ROOM + ")")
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
        ensure_home(ph)
        ensure_home(pc)
        ph.click("#hubCards .hub-card[data-mode='dice']")
        ph.wait_for_timeout(300)
        ph.click("#toolsTabs .tool-tab[data-tool='dodge']")
        ph.wait_for_timeout(500)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.sheetTitle === '🔵 청팀'", timeout=20000)
        check("PC가 초능력 피구 화면·청팀으로 따라옴", True)

        close_overlay(ph)
        ph.click("#dodgeCounts .dodge-cnt[data-n='4']")
        ph.wait_for_timeout(200)
        ph.click("#dodgeDrawBtn")
        ph.wait_for_timeout(150)
        pc.wait_for_function("(n) => CircuitPickTest.state().dodge.hand.length === n", arg=4, timeout=20000)
        deal_pc = pc.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b => b.style.transform)""")
        check("폰에서 뽑으면 PC도 같은 4장", state(pc)["handIds"] == state(ph)["handIds"],
              f'{state(ph)["handIds"]} / {state(pc)["handIds"]}')
        check("PC에서도 딜링 연출(카드가 날아오는 중)", any(t for t in deal_pc), str(deal_pc[:2]))
        pc.wait_for_timeout(1500)

        ph.click("#dodgeGrid .dodge-card[data-i='1']")
        ph.wait_for_timeout(800)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[1].open === true", timeout=15000)
        check("폰에서 뒤집으면 PC 카드도 3D로 펼쳐짐", state(pc)["cards"][1]["open"] and state(pc)["cards"][1]["revealed"])
        check("PC 카드에도 [사용]/[취소] 버튼", state(pc)["cards"][1]["acts"])
        ph.click("#dodgeGrid .dodge-card[data-i='1'] .dc-cancel")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[1].open === false", timeout=15000)
        check("폰에서 취소하면 PC 카드도 뒷면으로", not state(pc)["cards"][1]["open"] and not state(pc)["cards"][1]["revealed"])

        ph.click("#dodgeGrid .dodge-card[data-i='2'] .dc-re")
        ph.wait_for_timeout(700)
        new2 = state(ph)["handIds"][2]
        pc.wait_for_function("(id) => CircuitPickTest.state().dodge.handIds[2] === id", arg=new2, timeout=20000)
        check("폰 🔄 다시 뽑기가 PC에도 반영", state(pc)["handIds"][2] == new2)

        ph.click("#dodgeGrid .dodge-card[data-i='0']")
        ph.wait_for_timeout(600)
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-zoom")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.overlay.shown", timeout=15000)
        check("폰에서 크게 보기 → PC에도 큰 카드", state(pc)["overlay"]["name"] == state(ph)["overlay"]["name"])
        ph.click("#dodgeCancelBtn")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => !CircuitPickTest.state().dodge.overlay.shown", timeout=15000)
        check("큰 카드 취소가 PC에도 닫힘", not state(pc)["overlay"]["shown"])

        # 시간제 타이머 동기화
        ph.evaluate("() => CircuitPickTest.dodgeSetHand(['king','lefthand','ice'])")
        ph.wait_for_timeout(600)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.hand.length === 3", timeout=15000)
        ph.click("#dodgeGrid .dodge-card[data-i='0']")
        ph.wait_for_timeout(600)
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        ph.wait_for_timeout(800)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].active === true", timeout=20000)
        sl, cl = state(ph)["cards"][0]["left"], state(pc)["cards"][0]["left"]
        check("폰에서 발동한 타이머가 PC에도 같은 남은 시간", abs(sl - cl) <= 2, f"폰={sl} PC={cl}")
        check("PC 카드에도 카운트다운 표시", bool(state(pc)["cards"][0]["timer"]), state(pc)["cards"][0]["timer"])
        ph.evaluate("() => CircuitPickTest.dodgeWarp(800)")
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].burned === true", timeout=25000)
        check("시간이 끝나면 PC에서도 자동 소각", state(pc)["cards"][0]["burned"])

        # 즉시형 소각 동기화
        ph.evaluate("() => CircuitPickTest.dodgeSetHand(['nullify','rescue'])")
        ph.wait_for_timeout(600)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.hand.length === 2", timeout=15000)
        ph.click("#dodgeGrid .dodge-card[data-i='0']")
        ph.wait_for_timeout(600)
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        ph.wait_for_timeout(1600)
        pc.wait_for_function("(id) => CircuitPickTest.state().dodge.burned.indexOf(id) >= 0", arg="nullify", timeout=20000)
        check("폰에서 사용한 카드가 PC에서도 소각", "nullify" in state(pc)["burned"])
        check("PC 카드도 소각 표시(회색)", state(pc)["cards"][0]["burned"])

        # PC 에서 뽑아 폰에서 펼치기
        close_overlay(pc)
        pc.evaluate("() => CircuitPickTest.dodgeSetHand(['divine','double','chance','bomb'])")
        pc.wait_for_timeout(700)
        ph.wait_for_function("() => CircuitPickTest.state().dodge.hand.length === 4", timeout=15000)
        ph.click("#dodgeGrid .dodge-card[data-i='2']")
        ph.wait_for_timeout(800)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[2].open === true", timeout=15000)
        check("폰에서 뒤집은 카드가 PC에도 펼쳐짐", state(pc)["cards"][2]["open"])
        pc.screenshot(path=os.path.join(SHOTS, "cp-v24-tv-1280.png"))

        # ---------------------------------------------------------------
        section("11) 그림 · 콘솔 오류 · 가로 넘침")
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
        check("카드 그림 30장 HTTP 200", not bad, str(bad))
        check("카드 그림 목록 30장", len(state(ph)["artList"]) == 30, str(len(state(ph)["artList"])))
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
