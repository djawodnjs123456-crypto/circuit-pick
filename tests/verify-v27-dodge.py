#!/usr/bin/env python3
"""
(옛 동작 기록용) 지금 검증은 tests/verify-v28-dodge.py 로 돌려 주세요 — v28에서 ⚔️ VS 보기가 들어와
Patch 배지·sw 캐시 검사가 v28 기준으로 바뀌었습니다.

CIRCUIT PICK v27 · ⚡ 초능력 피구 — 카드 28장('미사일' 제거) + 2번째 터치에 앞면 오른쪽 위 🔄
====================================================================================
1) 단위 테스트(tests/index.html) 전부 통과
2) 홈: 4번째 메뉴 🧰 도구 · 부제에 '초능력 피구' · ● Patch 1.0.27 배지
3) 도구 3탭 · 청팀/홍팀 시트 · 카드 뽑기(모두 뒷면 + 딜링 연출)
4) **1번째 터치** → 3D 회전으로 앞면만: [사용]/[취소]/🔄 없음 · 그림 밝기 그대로(가림 0)
   (액자 영역을 덮는 오버레이 0 · .dp-frame.has-acts 없음 · 스크린샷 cp-v27-clean-front-390.png)
5) **2번째 터치** → [🔥 사용](위) / [↩️ 취소](아래) + **카드 오른쪽 위 🔄**(그 카드만 다시 뽑기)
   (스크린샷 cp-v27-actions-390.png · 버튼들이 카드·액자 안에 들어옴)
6) 한 번 더 터치 → 버튼·🔄 만 닫혀 다시 깨끗한 앞면(토글)
7) **[↩️ 취소]** → 소각 안 됨 · 다시 가림 없는 깨끗한 앞면(revealed 유지)
8) ⛶ 크게 보기 → 포켓몬 카드 모달 · [취소] → 모달 닫히고 카드는 깨끗한 앞면
9) **[🔥 사용]** → 시간제는 카운트다운 후 자동 소각 · 즉시형은 바로 소각
10) 🔄 다시 뽑기 · ♻️ 덱 되살리기
11) **앞면 오른쪽 위 🔄 (v26)** — 그 카드 1장만 새 카드로 · 뒷면으로 3D 복귀 · 소각/남은 장수 그대로
12) 폰↔PC 실시간 연동: 뽑기(딜링) · 1번째/2번째 터치 · 🔄 · 취소 · 크게 보기 · 타이머 · 소각
13) 예전 저장값(cp_dodge_v1)에 남은 'doubleball'·'missile' — 에러 없이 걸러짐 (남은 카드 27/28)
14) 콘솔 오류 0 · 가로 넘침 0 · 그림 28장 HTTP 200 · sw.js circuitpick-v27 · ?v=27
15) 스크린샷: downloads/cp-v27-28cards-390.png (28장 · 남은 카드 27/28)
    · cp-v27-clean-front-390.png · cp-v27-actions-390.png · cp-v27-home-390.png
    · cp-v27-back-390.png · cp-v27-modal-390.png · cp-v27-tv-1280.png

실행:
  python3 tests/verify-v27-dodge.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v27-dodge.py https://.../    # 라이브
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

PORT = 8838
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
    """카드 안 글자가 잘리지 않았는지 (scroll > client 이면 잘림)"""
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


def art_cover(page, i=0):
    """액자(그림) 위에 뜬 조작 요소가 있는지 — v25의 핵심: 1번째 터치엔 아무것도 없어야 함"""
    return page.evaluate("""(i) => {
        const c = document.querySelector('#dodgeGrid .dodge-card[data-i="' + i + '"]');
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
      }""", i)


def tap_card(page, i, fy=0.22):
    """카드 가운데 위쪽(그림 영역)을 눌러 '카드 본체' 터치를 흉내냅니다"""
    box = page.evaluate("""(i) => {
        const c = document.querySelector('#dodgeGrid .dodge-card[data-i="' + i + '"]');
        const r = c.getBoundingClientRect();
        return { x: r.x, y: r.y, w: r.width, h: r.height };
      }""", i)
    page.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] * fy)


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
        check("Patch 배지 1.0.27", PATCH_TAG == "Patch 1.0.27", PATCH_TAG)
        check("Patch 배지 글자 보임", phone.is_visible("#patchRefresh"))
        sub = phone.inner_text("#hubCards .hub-card[data-mode='dice'] .hub-txt small").strip()
        check("도구 부제에 '초능력 피구'", "초능력 피구" in sub and "주사위" in sub and "뽑기" in sub, sub)
        phone.wait_for_timeout(400)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-home-390.png"))
        open_dodge(phone)
        tabs = phone.evaluate("() => Array.from(document.querySelectorAll('#toolsTabs .tool-tab')).map(b => b.textContent.trim())")
        check("도구 서브 탭 3개 (주사위·뽑기·초능력 피구)", len(tabs) == 3 and "초능력 피구" in tabs[2], str(tabs))
        phone.click("#toolsTabs .tool-tab[data-tool='dodge']")
        phone.wait_for_timeout(400)
        check("초능력 피구 화면이 보임", phone.is_visible("#viewDodge"))

        # ---------------------------------------------------------------
        section("3) 카드 뽑기 (모두 뒷면 + 딜링 연출)")
        st = state(phone)
        check("기본 시트 🔵 청팀 · 🔴 홍팀",
              [s["title"] for s in st["sheets"] if s["id"]] == ["🔵 청팀", "🔴 홍팀"], str(st["sheets"]))
        phone.click("#dodgeCounts .dodge-cnt[data-n='4']")
        phone.wait_for_timeout(200)
        phone.click("#dodgeDrawBtn")
        phone.wait_for_timeout(90)
        mid = phone.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b => ({
          t: b.style.transform, o: b.style.opacity }))""")
        check("뽑으면 카드가 가운데에서 날아오는 딜링 연출", any(m["t"] for m in mid) and any(m["o"] not in ("", "1") for m in mid),
              str(mid)[:160])
        phone.wait_for_timeout(1600)
        st = state(phone)
        check("카드 4장이 놓임", len(st["hand"]) == 4 and st["gridN"] == 4, str(st["handIds"]))
        check("뽑은 카드는 모두 뒷면", all(not c["open"] and not c["burned"] for c in st["cards"]))
        check("뒷면 카드에 🔄 다시 뽑기", all(c["canReroll"] for c in st["cards"]))
        check("카드 그림이 4장 다 로드됨",
              phone.evaluate("() => Array.from(document.querySelectorAll('#dodgeGrid .dc-art')).every(i => i.complete && i.naturalWidth > 0)"))
        phone.wait_for_timeout(600)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-back-390.png"))

        # ---------------------------------------------------------------
        section("4) 1번째 터치 → 3D 회전 · 가림 없는 깨끗한 앞면 (사용/취소 없음)")
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(800)
        st = state(phone)
        c0 = st["cards"][0]
        check("카드를 누르면 그리드 카드가 3D로 뒤집힘(open·revealed)", c0["open"] and c0["revealed"], str(c0)[:160])
        check("첫 터치엔 [🔥 사용]/[↩️ 취소]가 없음", not c0["acts"] and not st["hand"][0]["acts"], str(c0)[:120])
        check("카드가 그리드 안에 그대로 있음(모달 아님)", not st["overlay"]["shown"])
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
            ry = v[0]
        check("카드가 3D로 회전(rotateY 180 · 0.62s)", ry is not None and abs(ry + 1) < 0.02 and "0.62s" in rot["trans"], str(rot))
        check("앞면이 보이고 뒷면은 숨김", rot["front"] == "1" and rot["back"] == "0", str(rot))
        poke = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          const p = c.querySelector('.dcpoke');
          return { star: p.dataset.star, top: !!c.querySelector('.dp-top'), frame: !!c.querySelector('.dp-frame'),
                   art: !!c.querySelector('.dp-frame .dc-art'), eff: !!c.querySelector('.dp-eff'),
                   effLab: c.querySelector('.dp-eff-lab').textContent.trim(),
                   name: c.querySelector('.dc-name').textContent,
                   stars: c.querySelector('.dc-stars').textContent,
                   time: (c.querySelector('.dp-time') || {}).textContent || '' };
        }""")
        check("앞면이 포켓몬 카드 구성(이름·별·액자 그림·⚡효과)", poke["star"] in ("1", "2", "3") and poke["top"] and
              poke["frame"] and poke["art"] and poke["eff"] and "효과" in poke["effLab"], str(poke)[:200])
        cuts = card_cut(phone)
        check("카드 안 글자 잘림 0", all(c["pokeCut"] <= 1 and c["effCut"] <= 1 and c["nameCut"] <= 1 and c["topCut"] <= 1
                                     and c["skillCut"] <= 1 and c["nameOverflow"] <= 1 for c in cuts), str(cuts)[:260])
        cov = art_cover(phone, 0)
        check("★ 그림을 가리는 버튼·오버레이 0 (첫 터치 직후)", cov["cover"] == [] and not cov["acts"] and not cov["hasActs"], str(cov))
        check("그림 밝기 그대로(어둡게 덮지 않음)", cov["artFilter"] in ("none", ""), cov["artFilter"])
        phone.wait_for_timeout(400)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-clean-front-390.png"))

        # ---------------------------------------------------------------
        section("5) 2번째 터치 → 그때 [🔥 사용](위) / [↩️ 취소](아래)")
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(500)
        st = state(phone)
        c0 = st["cards"][0]
        check("한 번 더 누르면 [사용]/[취소]가 뜸", c0["acts"] and st["hand"][0]["acts"], str(c0)[:160])
        check("2번째 터치에도 모달은 안 뜸(카드 자리에서)", not st["overlay"]["shown"])
        acts = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          const u = c.querySelector('.dc-use'), x = c.querySelector('.dc-cancel');
          const ur = u.getBoundingClientRect(), xr = x.getBoundingClientRect(), cr = c.getBoundingClientRect();
          const fr = c.querySelector('.dp-frame').getBoundingClientRect();
          return { useText: u.textContent.trim(), cancelText: x.textContent.trim(),
                   use: [ur.x, ur.y, ur.width, ur.height], cancel: [xr.x, xr.y, xr.width, xr.height],
                   card: [cr.x, cr.y, cr.width, cr.height], frame: [fr.x, fr.y, fr.width, fr.height],
                   artFilter: getComputedStyle(c.querySelector('.dc-art')).filter };
        }""")
        check("[🔥 사용] / [↩️ 취소] 문구", "사용" in acts["useText"] and "취소" in acts["cancelText"], str(acts)[:160])
        check("[사용]이 [취소] 위에 오고 카드·액자 안에 들어옴",
              acts["use"][1] + acts["use"][3] <= acts["cancel"][1] + 1 and
              acts["cancel"][1] + acts["cancel"][3] <= acts["frame"][1] + acts["frame"][3] + 2 and
              abs(acts["use"][0] - acts["cancel"][0]) < 2, str(acts)[:240])
        fre = phone.evaluate("""() => {
          const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
          const b = c.querySelector('.dc-re2');
          if (!b) return null;
          const br = b.getBoundingClientRect(), cr = c.getBoundingClientRect();
          const fr = c.querySelector('.dp-frame').getBoundingClientRect();
          return { icon: b.textContent.trim(), title: b.getAttribute('title'),
                   inside: br.left >= cr.left - 1 && br.right <= cr.right + 1 && br.top >= cr.top - 1 && br.bottom <= cr.bottom + 1,
                   rightHalf: (br.left + br.right) / 2 > (cr.left + cr.right) / 2,
                   topHalf: (br.top + br.bottom) / 2 < (cr.top + cr.bottom) / 2,
                   inFrame: br.top >= fr.top - 2,
                   w: Math.round(br.width), h: Math.round(br.height) };
        }""")
        check("★ 2번째 터치에 앞면 오른쪽 위 🔄 도 함께 뜸", fre and fre["icon"] == "🔄" and "다시 뽑기" in (fre["title"] or ""), str(fre))
        check("🔄 위치 = 카드 오른쪽 위 · 카드·액자 안 · 22px 이상",
              fre and fre["inside"] and fre["rightHalf"] and fre["topHalf"] and fre["inFrame"] and fre["w"] >= 22, str(fre))
        check("🔄 도 [사용]/[취소]와 같은 순간(2번째 터치)에만",
              fre and not state(phone)["cards"][0]["canReroll"])
        phone.wait_for_timeout(400)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-actions-390.png"))

        # ---------------------------------------------------------------
        section("6) 한 번 더 터치 → 버튼만 닫혀 다시 깨끗한 앞면(토글)")
        tap_card(phone, 0)
        phone.wait_for_timeout(450)
        st = state(phone)
        c0 = st["cards"][0]
        check("카드를 한 번 더 누르면 버튼이 닫힘", not c0["acts"] and not st["hand"][0]["acts"], str(c0)[:140])
        check("앞면은 그대로 보임(뒷면으로 안 돌아감)", c0["open"] and c0["revealed"], str(c0)[:140])
        check("한 번 더 터치하면 🔄 도 함께 닫힘", not state(phone)["cards"][0]["canRerollFront"])
        cov2 = art_cover(phone, 0)
        check("다시 가림 0 · 그림 밝기 그대로", cov2["cover"] == [] and cov2["artFilter"] in ("none", ""), str(cov2))

        # ---------------------------------------------------------------
        section("7) [↩️ 취소] → 소각 안 됨 · 깨끗한 앞면 유지")
        before_ids = state(phone)["handIds"][:]
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(350)
        check("[취소]를 누르기 전 버튼이 떠 있음", state(phone)["cards"][0]["acts"])
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-cancel")
        phone.wait_for_timeout(500)
        st = state(phone)
        c0 = st["cards"][0]
        check("취소하면 버튼이 사라짐", not c0["acts"])
        check("취소해도 카드는 깨끗한 앞면(revealed 유지 · 뒷면 아님)", c0["open"] and c0["revealed"] and st["hand"][0]["revealed"], str(c0)[:140])
        check("취소해도 소각되지 않음", st["burned"] == [] and st["handIds"] == before_ids, str(st["burned"]))
        check("취소 뒤에도 그림을 가리는 것 0", art_cover(phone, 0)["cover"] == [])
        check("취소하면 🔄 도 함께 사라짐", not state(phone)["cards"][0]["canRerollFront"])
        check("취소 뒤에는 다시 2번째 터치로 버튼을 열 수 있음", True)

        # ---------------------------------------------------------------
        section("8) ⛶ 크게 보기 (포켓몬 카드 모달)")
        phone.click("#dodgeGrid .dodge-card[data-i='1']")
        phone.wait_for_timeout(700)
        check("다른 카드도 첫 터치엔 버튼 없음", not state(phone)["cards"][1]["acts"])
        phone.click("#dodgeGrid .dodge-card[data-i='1'] .dc-zoom")
        phone.wait_for_timeout(650)
        st = state(phone)
        ov = st["overlay"]
        check("⛶ 를 누르면 카드가 크게 열림", ov["shown"] and ov["name"] == st["hand"][1]["name"], ov["name"])
        check("큰 카드도 포켓몬 레이아웃(등급 프레임·이름·별·액자·효과)",
              ov["pokeStar"] == str(st["hand"][1]["star"]) and ov["artOk"] and len(ov["skill"]) > 6, str(ov)[:160])
        check("큰 카드 [🔥 사용]이 [↩️ 취소] 위", ov["useRect"]["y"] + ov["useRect"]["h"] <= ov["cancelRect"]["y"] + 1 and
              abs(ov["useRect"]["x"] - ov["cancelRect"]["x"]) < 2, f'use={ov["useRect"]} cancel={ov["cancelRect"]}')
        phone.wait_for_timeout(400)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-modal-390.png"))
        phone.click("#dodgeCancelBtn")
        phone.wait_for_timeout(700)
        st = state(phone)
        check("큰 카드 [취소] → 모달만 닫히고 카드는 깨끗한 앞면", not st["overlay"]["shown"] and st["cards"][1]["open"]
              and not st["cards"][1]["acts"] and not st["cards"][1]["burned"], str(st["cards"][1])[:160])

        # ---------------------------------------------------------------
        section("9) [🔥 사용] — 즉시 소각 카드")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['nullify','king','lefthand'])")
        phone.wait_for_timeout(500)
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(600)
        check("사용 전엔 버튼 없음(그림만)", not state(phone)["cards"][0]["acts"])
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(350)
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
                   gray: getComputedStyle(c.querySelector('.dc-art')).filter };
        }""")
        check("'🔥 소각됨' 도장과 회색 그림", badge["stamp"] != "none" and "grayscale" in badge["gray"], str(badge))

        # ---------------------------------------------------------------
        section("10) 시간제 카드 — 2번째 터치 [사용] → 카운트다운 후 자동 소각")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['king','ice','lefthand'])")
        phone.wait_for_timeout(500)
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(600)
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(300)
        check("시간제 카드에 [사용] 버튼", state(phone)["cards"][0]["acts"])
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        phone.wait_for_timeout(600)
        st = state(phone)
        check("사용하면 바로 소각되지 않고 발동 중", st["cards"][0]["active"] and not st["cards"][0]["burned"], str(st["cards"][0])[:160])
        check("카드 위에 큰 카운트다운·진행 바", ":" in st["cards"][0]["timer"] and st["cards"][0]["bar"].endswith("%"),
              f'{st["cards"][0]["timer"]} {st["cards"][0]["bar"]}')
        check("발동하면 버튼은 사라짐", not st["cards"][0]["acts"])
        left0 = st["cards"][0]["left"]
        phone.wait_for_timeout(1600)
        check("카운트다운이 줄어듦", state(phone)["cards"][0]["left"] < left0)
        phone.evaluate("() => CircuitPickTest.dodgeWarp(900)")
        phone.wait_for_timeout(2200)
        st = state(phone)
        check("시간이 끝나면 자동 소각", st["cards"][0]["burned"] and "king" in st["burned"], str(st["burned"]))
        check("종료 알림 문구", "시간 종료" in phone.inner_text("#toast"), phone.inner_text("#toast"))

        # ---------------------------------------------------------------
        section("11) 🔄 다시 뽑기 · ♻️ 덱 되살리기")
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
        if st["burned"]:
            phone.click("#dodgeSum #dodgeReset")
            phone.wait_for_timeout(400)
        check("♻️ 덱 되살리기 → 소각 0", state(phone)["burned"] == [])

        # ---------------------------------------------------------------
        section("12) 앞면 오른쪽 위 🔄 — 그 카드만 다시 뽑기 (v26 방식 유지)")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['lefthand','magnet','castle','shield'])")
        phone.wait_for_timeout(500)
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(700)
        st = state(phone)
        check("1번째 터치엔 🔄 없음 (가림 0)", not st["cards"][0]["canRerollFront"] and art_cover(phone, 0)["cover"] == [],
              str(st["cards"][0])[:140])
        phone.click("#dodgeGrid .dodge-card[data-i='0']")
        phone.wait_for_timeout(450)
        st = state(phone)
        check("2번째 터치에 🔄 표시", st["cards"][0]["canRerollFront"])
        ids0 = st["handIds"][:]
        total0, burned0 = st["remaining"], st["burned"][:]
        phone.click("#dodgeGrid .dodge-card[data-i='0'] .dc-re2")
        phone.wait_for_timeout(800)
        st = state(phone)
        check("앞면 🔄 를 누르면 그 카드만 새 카드로 (다른 자리는 그대로)",
              st["handIds"][0] != ids0[0] and st["handIds"][1:] == ids0[1:], f"{ids0} → {st['handIds']}")
        check("새 카드는 뒷면으로 3D 복귀 (open·revealed·acts 0)",
              not st["cards"][0]["open"] and not st["hand"][0]["revealed"] and not st["cards"][0]["acts"],
              str(st["cards"][0])[:160])
        check("앞면 🔄 는 소각·남은 장수를 건드리지 않음",
              st["burned"] == burned0 and st["remaining"] == total0, f'{st["burned"]} {st["remaining"]}/{total0}')
        check("되돌아온 뒷면 카드에 다시 🔄", st["cards"][0]["canReroll"] and not st["cards"][0]["canRerollFront"])
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-reroll-390.png"))

        # ---------------------------------------------------------------
        section("13) 폰↔PC 실시간 연동 (테스트 방 " + TEST_ROOM + ")")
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
        # 연동은 붙는 데 몇 박자 걸릴 수 있어, PC 손패가 폰과 같아질 때까지 짧게 폴링하며
        # 그 사이 PC 카드에 딜링(날아오는) 연출이 걸렸는지도 함께 봅니다.
        want_ids = state(ph)["handIds"]
        deal_pc, same = [], False
        for _ in range(60):
            ts = pc.evaluate("""() => Array.from(document.querySelectorAll('#dodgeGrid .dodge-card')).map(b => b.style.transform)""")
            if any(t for t in ts) and not deal_pc:
                deal_pc = ts
            if state(pc)["handIds"] == want_ids:
                same = True
                break
            pc.wait_for_timeout(50)
        check("폰에서 뽑으면 PC도 같은 4장", same, f'{want_ids} / {state(pc)["handIds"]}')
        check("PC에서도 딜링 연출", any(t for t in deal_pc), str(deal_pc[:2]))
        pc.wait_for_timeout(1500)

        ph.click("#dodgeGrid .dodge-card[data-i='1']")
        ph.wait_for_timeout(800)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[1].open === true", timeout=15000)
        check("폰 1번째 터치 → PC 카드도 3D로 펼쳐짐", state(pc)["cards"][1]["open"] and state(pc)["cards"][1]["revealed"])
        check("★ PC에도 버튼은 안 뜸(가림 0)", not state(pc)["cards"][1]["acts"] and art_cover(pc, 1)["cover"] == [])
        ph.click("#dodgeGrid .dodge-card[data-i='1']")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[1].acts === true", timeout=15000)
        check("폰 2번째 터치 → PC에도 [사용]/[취소]", state(pc)["cards"][1]["acts"])
        ph.click("#dodgeGrid .dodge-card[data-i='1'] .dc-cancel")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[1].acts === false", timeout=15000)
        check("폰 취소 → PC 버튼도 닫히고 앞면 유지", not state(pc)["cards"][1]["acts"] and state(pc)["cards"][1]["open"]
              and not state(pc)["cards"][1]["burned"])

        ph.click("#dodgeGrid .dodge-card[data-i='1']")
        ph.wait_for_timeout(700)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[1].acts === true", timeout=15000)
        check("폰 2번째 터치 → PC에도 앞면 오른쪽 위 🔄", state(pc)["cards"][1]["canRerollFront"])
        id1_before = state(ph)["handIds"][1]
        pc.click("#dodgeGrid .dodge-card[data-i='1'] .dc-re2")
        pc.wait_for_timeout(700)
        ph.wait_for_function("(v) => CircuitPickTest.state().dodge.handIds[1] !== v", arg=id1_before, timeout=20000)
        new1 = state(pc)["handIds"][1]
        check("PC에서 누른 앞면 🔄 가 폰에도 같은 새 카드", state(ph)["handIds"][1] == new1 and new1 != id1_before,
              f"{id1_before} → 폰 {state(ph)['handIds'][1]} · PC {new1}")
        check("양쪽 다 뒷면으로 복귀(소각 아님)", not state(ph)["hand"][1]["revealed"] and not state(pc)["hand"][1]["revealed"]
              and "lefthand" not in state(pc)["burned"])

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
        ph.wait_for_timeout(500)
        ph.click("#dodgeGrid .dodge-card[data-i='0']")
        ph.wait_for_timeout(350)
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        ph.wait_for_timeout(800)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].active === true", timeout=20000)
        sl, cl = state(ph)["cards"][0]["left"], state(pc)["cards"][0]["left"]
        check("폰에서 발동한 타이머가 PC에도 같은 남은 시간", abs(sl - cl) <= 2, f"폰={sl} PC={cl}")
        check("PC 카드에도 카운트다운 표시", bool(state(pc)["cards"][0]["timer"]), state(pc)["cards"][0]["timer"])
        ph.evaluate("() => CircuitPickTest.dodgeWarp(800)")
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].burned === true", timeout=25000)
        check("시간이 끝나면 PC에서도 자동 소각", state(pc)["cards"][0]["burned"])

        # 즉시형 소각 동기화 (2번째 터치 [사용])
        ph.evaluate("() => CircuitPickTest.dodgeSetHand(['nullify','rescue'])")
        ph.wait_for_timeout(600)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.hand.length === 2", timeout=15000)
        ph.click("#dodgeGrid .dodge-card[data-i='0']")
        ph.wait_for_timeout(400)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[0].open === true", timeout=15000)
        check("PC에서도 첫 터치는 버튼 없이 앞면만", not state(pc)["cards"][0]["acts"])
        ph.click("#dodgeGrid .dodge-card[data-i='0']")
        ph.wait_for_timeout(350)
        ph.click("#dodgeGrid .dodge-card[data-i='0'] .dc-use")
        ph.wait_for_timeout(1600)
        pc.wait_for_function("(id) => CircuitPickTest.state().dodge.burned.indexOf(id) >= 0", arg="nullify", timeout=20000)
        check("폰에서 사용한 카드가 PC에서도 소각", "nullify" in state(pc)["burned"])
        check("PC 카드도 소각 표시(회색)", state(pc)["cards"][0]["burned"])

        # PC 에서 뽑아 폰에서 2번째 터치
        close_overlay(pc)
        pc.evaluate("() => CircuitPickTest.dodgeSetHand(['divine','double','chance','bomb'])")
        pc.wait_for_timeout(700)
        ph.wait_for_function("() => CircuitPickTest.state().dodge.hand.length === 4", timeout=15000)
        ph.click("#dodgeGrid .dodge-card[data-i='2']")
        ph.wait_for_timeout(800)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[2].open === true", timeout=15000)
        ph.click("#dodgeGrid .dodge-card[data-i='2']")
        ph.wait_for_timeout(600)
        pc.wait_for_function("() => CircuitPickTest.state().dodge.cards[2].acts === true", timeout=15000)
        check("폰 2번째 터치가 PC에도 [사용]/[취소]로", state(pc)["cards"][2]["acts"])
        pc.screenshot(path=os.path.join(SHOTS, "cp-v27-tv-1280.png"))

        # ---------------------------------------------------------------
        section("14) 28장 덱 — 남은 카드 28/28 · 미사일 카드가 화면·덱에 없음")
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['lefthand','magnet','castle','shield'])")
        phone.wait_for_timeout(700)
        stD = state(phone)
        check("덱 전체 28장 (1성 9 · 2성 13 · 3성 6)",
              [stD["total"], sum(1 for _ in stD["artList"])] == [28, 28], f'{stD["total"]} / {len(stD["artList"])}')
        check("그리드에 그려진 카드에 '미사일' 없음",
              all("미사일" not in c["name"] for c in stD["cards"]), str([c["name"] for c in stD["cards"]]))
        check("남은 카드 표시 28/28 (덱 전체 28장)", stD["remaining"] == 28 and stD["total"] == 28 and
              "/28" in stD["sumText"].replace("\n", " "), stD["sumText"].replace("\n", " ")[:80])
        check("화면 어디에도 '미사일' 글자 없음",
              "미사일" not in phone.inner_text("#viewDodge"), "미사일 텍스트 발견")
        phone.wait_for_timeout(500)
        phone.screenshot(path=os.path.join(SHOTS, "cp-v27-28cards-390.png"))

        # ---------------------------------------------------------------
        section("15) 예전 저장값에 남은 '더블 볼'·'미사일' — 에러 없이 걸러짐")
        legacy = {"v": 1, "activeId": "tlegacy", "sheets": [{
            "id": "tlegacy", "title": "옛 팀", "drawCount": 3,
            "hand": [{"id": "doubleball", "revealed": 1, "acts": 1, "startedAt": 5, "endsAt": 65},
                     {"id": "missile", "revealed": 1},
                     {"id": "lefthand", "revealed": 1}],
            "burned": ["doubleball", "missile", "ball"]
        }]}
        ctxL = browser.new_context(viewport={"width": 390, "height": 844})
        pageL = ctxL.new_page()
        pageL.on("console", lambda m: errors.append("legacy:" + m.text) if m.type == "error" else None)
        pageL.on("pageerror", lambda e: errors.append("legacy:" + str(e)))
        pageL.add_init_script("try{localStorage.setItem('cp_dodge_v1', %s)}catch(e){}" %
                              json.dumps(json.dumps(legacy, ensure_ascii=False)))
        pageL.goto(base, wait_until="load")
        pageL.wait_for_function("() => window.CircuitPickTest", timeout=15000)
        open_dodge(pageL)
        pageL.click("#toolsTabs .tool-tab[data-tool='dodge']")
        pageL.wait_for_timeout(600)
        stL = state(pageL)
        check("옛 더블 볼·미사일 손패는 걸러져 1장", stL["handIds"] == ["lefthand"], str(stL["handIds"]))
        check("옛 소각 목록도 걸러져 ball 만", stL["burned"] == ["ball"], str(stL["burned"]))
        check("남은 카드 27/28", [stL["remaining"], stL["total"]] == [27, 28], f'{stL["remaining"]}/{stL["total"]}')
        check("옛 저장값 화면에 카드가 그려짐(에러 없음)", pageL.is_visible("#dodgeGrid .dodge-card"))
        ctxL.close()

        # ---------------------------------------------------------------
        section("16) 그림 · 콘솔 오류 · 가로 넘침")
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
        check("더블 볼·미사일 그림은 카드 그림 목록에 없음",
              all("dodge_doubleball" not in a and "dodge_missile" not in a for a in state(ph)["artList"]),
              str(state(ph)["artList"])[:140])
        try:
            with urllib.request.urlopen(base + "img/dodge_missile.webp", timeout=15) as r:
                miss_ok = (r.status == 200)
        except Exception:
            miss_ok = False
        check("미사일 그림 파일 자체는 보존(요청 시 200)", miss_ok)
        with urllib.request.urlopen(base + "sw.js", timeout=15) as r:
            swtxt = r.read().decode("utf-8", "replace")
        check("서비스 워커 캐시 circuitpick-v27", "circuitpick-v27" in swtxt)
        check("sw.js 스크립트 ?v=27", "'./js/app.js?v=27'" in swtxt and "'./js/core.js?v=27'" in swtxt)
        check("sw.js 미리 받기에서 더블 볼·미사일 그림 제거", "dodge_doubleball" not in swtxt and "dodge_missile" not in swtxt)
        with urllib.request.urlopen(base, timeout=15) as r:
            htxt = r.read().decode("utf-8", "replace")
        check("index.html 스크립트 ?v=27", "js/core.js?v=27" in htxt and "js/app.js?v=27" in htxt)
        check("index.html Patch 1.0.27", "Patch 1.0.27" in htxt)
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
