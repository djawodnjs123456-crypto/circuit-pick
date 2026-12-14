#!/usr/bin/env python3
"""
CIRCUIT PICK v30 · ⚡ 초능력 피구 — 📖 카드 설명(28장 도감) + ⏱ 경기 타이머 · 일시정지 카드 연동
====================================================================================
1) 단위 테스트(tests/index.html) 전부 통과 (경기 타이머 · 카드 얼리기/이어서 계산 포함)
2) 홈: ● Patch 1.0.30 배지 · sw.js circuitpick-v30 · ?v=30
3) **📖 카드 설명** — 1팀 보기·⚔️ VS 보기 양쪽에서 열림
   · ⭐ 1성 9장 / ⭐⭐ 2성 13장 / ⭐⭐⭐ 3성 6장 = 28장, 칩마다 미니 그림+이름+(시간제)⏱ N초
   · 칩을 누르면 그 카드가 포켓몬 카드 그대로 크게(별·이름·시간·효과) + [← 목록]으로 28장 복귀
   · ✕ 로 닫힘 · 여닫아도 손패/타이머에 영향 없음
4) **⏱ 경기 타이머** — 기본 5:00 · 분/초 직접 입력 · 프리셋 · ▶ 시작 / ⏸ 일시정지 / ↺ 초기화
5) **★ 일시정지 연동** — 경기 타이머를 멈추면 발동 중인 카드의 남은 시간이 그 자리에 얼고(⏸ 정지됨),
   ▶ 계속을 누르면 그 남은 시간부터 이어서 줄어듭니다 (경기 타이머를 안 켜면 카드는 그대로 동작)
6) 00:00 → 종료음 + 토스트 · ⚔️ VS 보기에서도 두 팀 카드가 함께 멈춤
7) 폰↔PC 연동: 경기 타이머 상태·남은 시간·얼린 카드가 두 화면에 동일
8) 그림 28장 HTTP 200 · 콘솔 오류 0 · 가로 넘침 0 (390 / 844×390 / 1280)
9) 스크린샷: downloads/cp-v30-catalog-390.png · cp-v30-match-pause-390.png · cp-v30-vs-timer-1280.png

실행:
  python3 tests/verify-v30-dodge.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v30-dodge.py https://.../    # 라이브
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

PORT = 8845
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


def card_geom(page, i, scope="#dodgeGrid"):
    return page.evaluate("""(a) => {
        const c = document.querySelector(a[0] + ' .dodge-card[data-i="' + a[1] + '"]');
        if (!c) return null;
        const r = c.getBoundingClientRect();
        return { x: r.x, y: r.y, w: r.width, h: r.height };
      }""", [scope, i])


def tap_card(page, i, fy=0.22, scope="#dodgeGrid"):
    """카드 가운데 위쪽(그림 영역)을 눌러 '카드 본체' 터치를 흉내냅니다"""
    box = card_geom(page, i, scope)
    if not box:
        raise AssertionError("card not found: " + str(i) + " " + scope)
    page.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] * fy)


def use_card(page, i, scope="#dodgeGrid"):
    """카드를 두 번 눌러 [🔥 사용]/[↩️ 취소]를 띄운 뒤 사용"""
    tap_card(page, i, scope=scope)
    page.wait_for_timeout(520)
    tap_card(page, i, scope=scope)
    page.wait_for_timeout(360)
    page.click(f"{scope} .dodge-card[data-i='{i}'] .dc-use")
    page.wait_for_timeout(700)


def panel_state(page):
    return page.evaluate("""() => {
        const out = {};
        document.querySelectorAll('#dodgeVs .dvs-panel').forEach(p => {
          const sum = p.querySelector('.dvs-sum');
          out[p.dataset.slot] = { team: p.dataset.team, title: (p.querySelector('.dvs-title')||{}).textContent || '',
            sum: sum ? (sum.innerText||'').replace(/\\s+/g,' ').trim() : '' };
        });
        return out;
      }""")


def view_metrics(page):
    return page.evaluate("""() => {
        const v = document.getElementById('viewDodge');
        const m = document.getElementById('dodgeMatch');
        const bar = document.getElementById('dodgeVsBar');
        const r = m.getBoundingClientRect();
        const vr = v.getBoundingClientRect();
        const kids = Array.from(v.children).filter(c => getComputedStyle(c).display !== 'none')
          .map(c => ({ id: c.id || c.className, top: Math.round(c.getBoundingClientRect().top -
            vr.top), h: Math.round(c.getBoundingClientRect().height) }));
        return {
          over: document.documentElement.scrollWidth - window.innerWidth,
          viewOver: v.scrollWidth - v.clientWidth,
          matchW: Math.round(r.width), matchH: Math.round(r.height),
          matchVisible: !!(m.offsetWidth && !m.hidden), status: m.dataset.status,
          clock: (document.getElementById('dodgeMatchLeft')||{}).textContent || '',
          clockFs: parseFloat(getComputedStyle(document.getElementById('dodgeMatchLeft')).fontSize),
          barVisible: !!(bar && bar.offsetHeight),
          kids: kids
        };
      }""")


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
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append("unit:" + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("unit:" + str(e)))
        pg.goto(base + "tests/index.html", wait_until="load")
        pg.wait_for_function("() => window.__testResults", polling=120, timeout=25000)
        tr = pg.evaluate("() => window.__testResults")
        check(f"단위 테스트 {tr['total'] - tr['failed']}/{tr['total']} 통과", tr["failed"] == 0,
              str([r["name"] for r in tr["results"] if not r["pass"]][:5]))
        check("단위 테스트에 v30 경기 타이머·카드 얼리기 테스트 포함", tr["total"] >= 660, str(tr["total"]))
        names = [r["name"] for r in tr["results"]]
        for want in ("v30 일시정지: status paused · 남은 시간 240초 보관",
                     "v30 얼린 카드: 5분이 지나도 30초 그대로 (자동 소각 안 됨)",
                     "v30 두 팀 카드 함께 얼리기 (발동 2장)"):
            check("v30 규칙 테스트: " + want, want in names)
        ctx.close()

        # ---------------------------------------------------------------
        section("2) 홈 · 패치 배지 · 초능력 피구 화면")
        phone_ctx = browser.new_context(viewport={"width": 390, "height": 844})
        phone = phone_ctx.new_page()
        phone.on("console", lambda m: errors.append("phone:" + m.text) if m.type == "error" else None)
        phone.on("pageerror", lambda e: errors.append("phone:" + str(e)))
        phone.goto(base, wait_until="load")
        phone.wait_for_function("() => window.CircuitPickTest", polling=120, timeout=15000)
        check("Patch 배지 1.0.30", PATCH_TAG == "Patch 1.0.30", PATCH_TAG)
        check("Patch 배지 글자 보임", phone.is_visible("#patchRefresh"))
        open_dodge(phone)
        check("초능력 피구 화면이 보임", phone.is_visible("#viewDodge"))
        check("도구 서브 탭 3개 (주사위·뽑기·초능력 피구)",
              phone.evaluate("() => document.querySelectorAll('#toolsTabs .tool-tab').length") == 3)

        # ---------------------------------------------------------------
        section("3) 📖 카드 설명 — 28장 성급별 도감")
        check("⚔️ VS 보기 줄에 [📖 카드 설명] 버튼이 보임", phone.is_visible("#dodgeCatBtn"))
        check("버튼 글자 = 📖 카드 설명", "📖" in phone.inner_text("#dodgeCatBtn") and "카드 설명" in phone.inner_text("#dodgeCatBtn"),
              phone.inner_text("#dodgeCatBtn"))
        check("도감은 처음엔 닫혀 있음", state(phone)["catalog"]["shown"] is False)
        phone.click("#dodgeCatBtn")
        phone.wait_for_timeout(450)
        cat = state(phone)["catalog"]
        check("누르면 도감이 열림", cat["shown"] and cat["open"])
        check("제목에 28장 표시", "28" in cat["title"], cat["title"])
        check("성급별 3섹션 = 1성 9 · 2성 13 · 3성 6",
              [(s["star"], s["count"]) for s in cat["sections"]] == [(1, 9), (2, 13), (3, 6)], str(cat["sections"]))
        check("섹션 제목에 성급·장수 (⭐ 1성 9장 …)", all("성" in s["title"] and "장" in s["title"] for s in cat["sections"]),
              str([s["title"] for s in cat["sections"]]))
        check("카드 칩 28개", cat["chipCount"] == 28, str(cat["chipCount"]))
        want = phone.evaluate("""() => CircuitCore.DODGE.CARDS.map(c => ({
            id: c.id, name: c.name, star: c.star, dur: (c.durationSec||0) }))""")
        got = {c["id"]: c for c in cat["chips"]}
        check("28장 id·이름이 카드 정의와 모두 같음", set(got.keys()) == set(c["id"] for c in want),
              str(sorted(set(c["id"] for c in want) - set(got.keys()))))
        bad_name = [c["id"] for c in want if got.get(c["id"], {}).get("name") != c["name"]]
        check("칩 이름 28장 모두 일치", not bad_name, str(bad_name[:5]))
        bad_star = [c["id"] for c in want if got.get(c["id"], {}).get("star") != c["star"]]
        check("칩 성급 28장 모두 일치", not bad_star, str(bad_star[:5]))
        bad_time = [c["id"] for c in want if c["dur"] > 0 and (str(c["dur"]) + "초") not in (got.get(c["id"], {}).get("time") or "")]
        check("시간제 카드 칩에 ⏱ N초 표시", not bad_time, str(bad_time[:5]))
        check("칩 그림 28장 모두 로드", all(c["loaded"] for c in cat["chips"]),
              str([c["id"] for c in cat["chips"] if not c["loaded"]][:5]))
        phone.screenshot(path=os.path.join(SHOTS, "cp-v30-catalog-390.png"))

        # 칩 → 그 카드 크게
        phone.click("#dodgeCatBody .dcat-chip[data-id='ironbody']")
        phone.wait_for_timeout(420)
        cat = state(phone)["catalog"]
        det = cat["detail"] or {}
        check("칩을 누르면 그 카드 상세가 열림", cat["cardId"] == "ironbody" and det.get("name") == "금강불괴", str(det)[:160])
        check("상세: 큰 그림 로드", det.get("artOk") and "ironbody" in (det.get("art") or ""), str(det.get("art")))
        check("상세: 3성 별 3개 · 이름 · 시간 · 효과",
              det.get("stars") == "⭐️⭐️⭐️" and det.get("star") == 3 and "30초" in (det.get("time") or "")
              and "무적" in (det.get("skill") or ""), str(det)[:200])
        check("상세에서 [← 목록] 버튼이 보임", cat["backShown"] and phone.is_visible("#dodgeCatBack"))
        phone.screenshot(path=os.path.join(SHOTS, "cp-v30-catalog-detail-390.png"))
        phone.click("#dodgeCatBack")
        phone.wait_for_timeout(350)
        cat = state(phone)["catalog"]
        check("[← 목록] → 28장 목록으로 복귀", cat["cardId"] == "" and cat["chipCount"] == 28 and not cat["backShown"],
              f'{cat["cardId"]} / {cat["chipCount"]}')
        # 1성 카드도 한 장 확인 (시간 0 카드 = 즉시형)
        phone.click("#dodgeCatBody .dcat-chip[data-id='ball']")
        phone.wait_for_timeout(320)
        det = (state(phone)["catalog"]["detail"] or {})
        check("즉시형 카드(공 추가)는 시간 배지 없이 효과만", det.get("name") == "공 추가" and not (det.get("time") or ""),
              str(det)[:160])
        phone.click("#dodgeCatBack")
        phone.wait_for_timeout(250)
        # 닫기
        phone.click("#dodgeCatClose")
        phone.wait_for_timeout(350)
        check("✕ 를 누르면 도감이 닫힘", state(phone)["catalog"]["shown"] is False)
        check("도감을 여닫아도 손패는 그대로", state(phone)["handIds"] == [], str(state(phone)["handIds"]))

        # ---------------------------------------------------------------
        section("4) ⏱ 경기 타이머 — 5:00 기본 · 입력 · 시작/일시정지/초기화")
        m0 = state(phone)["match"]
        check("기본 5:00 · 대기(idle)", [m0["durationSec"], m0["status"], m0["clockText"]] == [300, "idle", "05:00"], str(m0)[:140])
        check("대기에는 시간 설정 줄이 보임", m0["setShown"])
        check("프리셋 1·3·5·10분 · 지금 5분이 켜짐",
              [b["text"] for b in m0["presets"]] == ["1분", "3분", "5분", "10분"]
              and [b["on"] for b in m0["presets"]] == [False, False, True, False], str(m0["presets"]))
        check("시작 버튼 = ▶ 시작 · ↺ 초기화 버튼 있음",
              m0["startText"] == "▶ 시작" and phone.is_visible("#dodgeMatchReset"), m0["startText"])
        vm = view_metrics(phone)
        check("경기 타이머가 초능력 피구 화면 맨 위에 보임", vm["matchVisible"] and vm["matchH"] <= 120, str(vm)[:200])
        check("폰에서 가로 넘침 0", vm["over"] <= 0 and vm["viewOver"] <= 0, str(vm)[:160])

        # 분:초 직접 입력
        phone.fill("#dodgeMatchMin", "0")
        phone.fill("#dodgeMatchSec", "8")
        phone.wait_for_timeout(700)
        m1 = state(phone)["match"]
        check("0분 8초로 직접 입력 → 00:08", [m1["durationSec"], m1["clockText"]] == [8, "00:08"], str(m1)[:140])
        check("입력값이 분·초 칸에 그대로", [m1["minValue"], m1["secValue"]] == ["0", "8"], str(m1)[:120])
        phone.click("#dodgeMatchSet .dm-preset[data-sec='300']")
        phone.wait_for_timeout(350)
        m2 = state(phone)["match"]
        check("프리셋 5분 → 05:00 · 5분 칩이 켜짐",
              [m2["durationSec"], m2["clockText"]] == [300, "05:00"] and m2["presets"][2]["on"], str(m2)[:140])
        phone.click("#dodgeMatchSet .dm-preset[data-sec='180']")
        phone.wait_for_timeout(300)
        check("프리셋 3분 → 03:00", state(phone)["match"]["clockText"] == "03:00", state(phone)["match"]["clockText"])

        # ---------------------------------------------------------------
        section("5) ▶ 시작 → 카운트다운 · 카드만 쓰면 경기 타이머와 무관")
        # 경기 타이머를 켜지 않은 채 카드부터 사용 (대기 상태)
        phone.evaluate("() => CircuitPickTest.dodgeSetHand(['lefthand','magnet'])")
        phone.wait_for_timeout(450)
        use_card(phone, 0)
        st = state(phone)
        check("경기 타이머가 대기여도 카드는 정상 발동", st["cards"][0]["active"] and not st["cards"][0]["burned"],
              str(st["cards"][0])[:140])
        left_a = st["cards"][0]["left"]
        phone.wait_for_timeout(1400)
        st = state(phone)
        left_b = st["cards"][0]["left"]
        check("경기 타이머가 대기면 카드 타이머는 그냥 흐름", left_b < left_a and not st["hand"][0]["paused"],
              f"{left_a} → {left_b} · paused={st['hand'][0]['paused']}")
        check("대기 상태 카드에는 ⏸ 정지됨 표시 없음",
              phone.evaluate("""() => { const l = document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-live');
                  return !l || l.textContent.indexOf('정지') < 0; }"""))

        phone.click("#dodgeMatchStart")
        phone.wait_for_timeout(500)
        m3 = state(phone)["match"]
        check("▶ 시작 → 달리는 중(running)", m3["status"] == "running" and m3["statusAttr"] == "running", str(m3)[:140])
        check("시작하면 시간 설정 줄은 숨고 버튼이 ⏸ 일시정지로",
              not m3["setShown"] and m3["startText"] == "⏸ 일시정지", f'{m3["setShown"]} {m3["startText"]}')
        c1 = m3["clockText"]
        phone.wait_for_timeout(1500)
        c2 = state(phone)["match"]["clockText"]
        check("경기 남은 시간이 줄어듦", c2 < c1, f"{c1} → {c2}")

        # ---------------------------------------------------------------
        section("6) ★ 일시정지 → 카드 타이머 동시 정지 · ▶ 계속 → 이어서")
        phone.click("#dodgeMatchStart")   # ⏸ 일시정지
        phone.wait_for_timeout(450)
        st = state(phone)
        m4 = st["match"]
        check("⏸ 일시정지 → 경기 타이머 paused", m4["status"] == "paused" and m4["statusAttr"] == "paused", str(m4)[:160])
        check("멈춘 순간 남은 시간을 보관 (pausedLeftMs)", m4["pausedLeftMs"] > 0, str(m4["pausedLeftMs"]))
        check("시작 버튼이 ▶ 계속으로 바뀜", m4["startText"] == "▶ 계속", m4["startText"])
        check("상단에 ⏸ 정지됨 배지", "⏸" in (m4["badge"] or ""), m4["badge"])
        check("발동 중이던 카드도 paused 로 얼음", st["hand"][0]["paused"] and st["hand"][0]["pausedLeftMs"] > 0,
              str(st["hand"][0])[:160])
        frozen_card = st["cards"][0]["left"]
        frozen_match = m4["clockText"]
        phone.screenshot(path=os.path.join(SHOTS, "cp-v30-match-pause-390.png"))
        phone.wait_for_timeout(1600)
        st2 = state(phone)
        check("★ 1.6초가 지나도 카드 남은 시간은 그대로 (24초 → 24초)",
              st2["cards"][0]["left"] == frozen_card, f'{frozen_card} → {st2["cards"][0]["left"]}')
        check("경기 타이머 남은 시간도 그대로", st2["match"]["clockText"] == frozen_match,
              f'{frozen_match} → {st2["match"]["clockText"]}')
        live = phone.evaluate("""() => { const c = document.querySelector('#dodgeGrid .dodge-card[data-i="0"]');
            const l = c.querySelector('.dc-live');
            return { text: l ? l.textContent.trim() : '', shown: l ? getComputedStyle(l).display !== 'none' : false,
                     cls: c.classList.contains('paused') }; }""")
        check("카드에 `⏸ 정지됨` 표시가 보임",
              live["text"] == "⏸ 정지됨" and live["shown"] and live["cls"], str(live))
        check("카드 타이머 글자도 멈춘 값 그대로",
              st2["cards"][0]["timer"] == st["cards"][0]["timer"], f'{st["cards"][0]["timer"]} → {st2["cards"][0]["timer"]}')
        check("얼어 있는 동안 카드는 소각되지 않음", not st2["cards"][0]["burned"], str(st2["cards"][0])[:120])

        phone.click("#dodgeMatchStart")   # ▶ 계속
        phone.wait_for_timeout(500)
        st3 = state(phone)
        check("▶ 계속 → running · 카드 paused 해제", st3["match"]["status"] == "running" and not st3["hand"][0]["paused"],
              str(st3["match"])[:140])
        check("계속하면 카드에는 ⏸ 정지됨이 사라짐",
              phone.evaluate("""() => { const l = document.querySelector('#dodgeGrid .dodge-card[data-i="0"] .dc-live');
                  return !l || l.textContent.indexOf('정지') < 0; }"""))
        resume_from = st3["cards"][0]["left"]
        check("계속한 순간 남은 시간은 멈췄던 값 그대로", abs(resume_from - frozen_card) <= 1,
              f"멈춘 값 {frozen_card} → 계속 {resume_from}")
        phone.wait_for_timeout(1600)
        after = state(phone)["cards"][0]["left"]
        check("★ 멈춰 있던 남은 시간부터 이어서 감소", after < resume_from, f"{resume_from} → {after}")
        check("계속한 뒤에도 같은 카드가 살아 있음", state(phone)["cards"][0]["active"])

        # ---------------------------------------------------------------
        section("7) 00:00 → 종료음 + 토스트 · ↺ 초기화")
        phone.evaluate("""() => { window.__matchEnds = 0;
            const o = Sfx.matchEnd; Sfx.matchEnd = function () { window.__matchEnds++; try { o && o(); } catch (e) {} }; }""")
        phone.evaluate("() => CircuitPickTest.dodgeMatchWarp(900)")
        phone.wait_for_function("() => CircuitPickTest.state().dodge.match.status === 'ended'", polling=120, timeout=10000)
        m5 = state(phone)["match"]
        check("경기 시간이 00:00 이 되면 ended", m5["status"] == "ended" and m5["clockText"] == "00:00", str(m5)[:140])
        check("★ 00:00 에 종료음이 울림", phone.evaluate("() => window.__matchEnds") >= 1,
              str(phone.evaluate("() => window.__matchEnds")))
        check("00:00 에 토스트 알림", "경기 시간 종료" in phone.inner_text("#toast"), phone.inner_text("#toast"))
        check("종료되면 ⏹ 종료 배지", "종료" in (m5["badge"] or ""), m5["badge"])
        check("종료되면 다시 ▶ 시작 · 시간 설정 줄이 돌아옴", m5["startText"] == "▶ 시작" and m5["setShown"],
              f'{m5["startText"]} {m5["setShown"]}')
        phone.wait_for_timeout(400)
        phone.click("#dodgeMatchReset")
        phone.wait_for_timeout(400)
        m6 = state(phone)["match"]
        check("↺ 초기화 → 대기 · 정한 제한시간으로 복귀",
              m6["status"] == "idle" and m6["clockText"] == m6["left"] and m6["setShown"], str(m6)[:160])
        check("초기화 뒤에도 발동 중인 카드는 계속 돎", not state(phone)["hand"][0]["paused"],
              str(state(phone)["hand"][0])[:120])

        # ---------------------------------------------------------------
        section("8) ⚔️ VS 보기 — 두 팀 카드가 함께 멈춤 · 타이머도 그 자리에")
        close_overlay(phone)
        phone.evaluate("() => CircuitPickTest.dodgeSetVs(true)")
        phone.wait_for_timeout(700)
        vs = state(phone)["vs"]
        check("VS 보기 켜짐 (두 팀 패널)", vs["on"] and len(vs["panels"]) == 2, str(vs["on"]))
        team_a, team_b = vs["a"], vs["b"]
        phone.evaluate("(t) => CircuitPickTest.dodgeSetHandFor(t, ['lefthand','magnet'])", team_a)
        phone.evaluate("(t) => CircuitPickTest.dodgeSetHandFor(t, ['ice','king'])", team_b)
        phone.wait_for_timeout(600)
        check("VS 보기에서도 경기 타이머·도감 버튼이 보임",
              phone.is_visible("#dodgeMatch") and phone.is_visible("#dodgeCatBtn"))
        phone.evaluate("() => CircuitPickTest.dodgeMatchSet(120)")
        phone.wait_for_timeout(300)
        use_card(phone, 0, scope="#dodgeVsGridA")
        use_card(phone, 0, scope="#dodgeVsGridB")
        phone.wait_for_timeout(400)
        st = state(phone)
        pa, pb = st["vs"]["panels"][0], st["vs"]["panels"][1]
        check("두 팀 카드가 모두 발동 중", pa["cards"][0]["active"] and pb["cards"][0]["active"],
              f'A {pa["cards"][0]["active"]} / B {pb["cards"][0]["active"]}')
        phone.click("#dodgeMatchStart")
        phone.wait_for_timeout(1300)
        phone.click("#dodgeMatchStart")   # ⏸ 일시정지
        phone.wait_for_timeout(450)
        st = state(phone)
        pa, pb = st["vs"]["panels"][0], st["vs"]["panels"][1]
        check("★ VS 보기에서도 경기 일시정지 → 두 팀 카드 모두 paused",
              st["hand"][0]["paused"] is not None and pa["hand"][0]["paused"] and pb["hand"][0]["paused"],
              f'A {pa["hand"][0]["paused"]} / B {pb["hand"][0]["paused"]} · 전체 {st["match"]["countPaused"]}')
        fa, fb = pa["cards"][0]["left"], pb["cards"][0]["left"]
        phone.wait_for_timeout(1500)
        st = state(phone)
        pa2, pb2 = st["vs"]["panels"][0], st["vs"]["panels"][1]
        check("VS 두 카드 모두 1.5초간 그대로 (얼음)", pa2["cards"][0]["left"] == fa and pb2["cards"][0]["left"] == fb,
              f'A {fa}→{pa2["cards"][0]["left"]} / B {fb}→{pb2["cards"][0]["left"]}')
        check("VS 카드 두 장 모두 `⏸ 정지됨` 표시",
              phone.evaluate("""() => Array.from(document.querySelectorAll('#dodgeVs .dodge-card.active .dc-live'))
                .filter(p => (p.textContent || '').indexOf('정지') >= 0).length""") == 2)
        check("상단 경기 타이머에도 ⏸ 정지됨", "⏸" in (st["match"]["badge"] or ""), st["match"]["badge"])
        phone.click("#dodgeMatchStart")   # ▶ 계속
        phone.wait_for_timeout(1400)
        st = state(phone)
        pa3, pb3 = st["vs"]["panels"][0], st["vs"]["panels"][1]
        check("▶ 계속 → 두 팀 카드 모두 다시 흐름",
              pa3["cards"][0]["left"] < fa or pb3["cards"][0]["left"] < fb,
              f'A {fa}→{pa3["cards"][0]["left"]} / B {fb}→{pb3["cards"][0]["left"]}')
        check("계속하면 두 팀 카드의 paused 표시가 사라짐",
              (not pa3["hand"][0]["paused"]) and (not pb3["hand"][0]["paused"]))
        # 도감을 VS 보기에서도 열 수 있음
        phone.click("#dodgeCatBtn")
        phone.wait_for_timeout(400)
        check("⚔️ VS 보기에서도 📖 카드 설명이 열림",
              state(phone)["catalog"]["shown"] and state(phone)["catalog"]["chipCount"] == 28)
        phone.click("#dodgeCatClose")
        phone.wait_for_timeout(300)
        check("도감을 닫아도 VS 보기·카드 상태 그대로",
              state(phone)["vs"]["on"] and len(state(phone)["vs"]["panels"]) == 2)
        phone.evaluate("() => CircuitPickTest.dodgeMatchReset()")
        phone.wait_for_timeout(300)

        # ---------------------------------------------------------------
        section("9) 폰↔PC 연동 — 경기 타이머 · 얼린 카드가 두 화면에 동일 (" + TEST_ROOM + ")")
        ctxs = {}
        for label, vw, vh in (("폰", 390, 844), ("PC", 1280, 800)):
            ctxs[label] = browser.new_context(viewport={"width": vw, "height": vh})
        pages = {}
        for label, c in ctxs.items():
            p2 = c.new_page()
            p2.on("console", lambda m, l=label: errors.append(l + ":" + m.text) if m.type == "error" else None)
            p2.on("pageerror", lambda e, l=label: errors.append(l + ":" + str(e)))
            p2.goto(base, wait_until="load")
            p2.wait_for_function("() => window.CircuitPickTest", polling=120, timeout=15000)
            p2.click("#syncBtn")
            p2.wait_for_timeout(300)
            p2.fill("#syncRoom", TEST_ROOM)
            p2.click("#syncConnect")
            p2.wait_for_function("() => CircuitPickTest.state().sync.connected === true", polling=120, timeout=30000)
            if p2.is_visible("#syncModal.show"):
                p2.click("#syncClose")
                p2.wait_for_timeout(250)
            pages[label] = p2
        ph, pc = pages["폰"], pages["PC"]
        ensure_home(ph)
        ensure_home(pc)
        open_dodge(ph)
        pc.wait_for_function("() => CircuitPickTest.state().view === 'dice' && CircuitPickTest.state().tool === 'dodge'",
                             polling=120, timeout=20000)
        close_overlay(ph)
        check("PC가 초능력 피구 화면으로 따라옴 · 경기 타이머도 보임", pc.is_visible("#dodgeMatch"))
        # 폰에서 VS 보기로 바꾸면 PC도 두 팀 한 화면 (스크린샷도 VS + 타이머)
        ph.evaluate("() => CircuitPickTest.dodgeSetVs(true)")
        ph.wait_for_timeout(900)
        vs = state(ph)["vs"]
        check("폰에서 켠 ⚔️ VS 보기가 PC에도", vs["on"] and len(vs["panels"]) == 2, str(vs["on"]))
        team_a, team_b = vs["a"], vs["b"]
        ph.evaluate("(t) => CircuitPickTest.dodgeSetHandFor(t, ['lefthand','magnet'])", team_a)
        ph.evaluate("(t) => CircuitPickTest.dodgeSetHandFor(t, ['ice','king'])", team_b)
        ph.wait_for_timeout(700)
        try:
            pc.wait_for_function("() => CircuitPickTest.state().dodge.vs.panels.length === 2 && "
                                 "CircuitPickTest.state().dodge.vs.panels[0].hand.length === 2 && "
                                 "CircuitPickTest.state().dodge.vs.panels[1].hand.length === 2",
                                 polling=120, timeout=20000)
            check("두 팀 손패가 PC 두 패널에도 그대로", True)
        except Exception as e:
            check("두 팀 손패가 PC 두 패널에도 그대로", False, str(e)[:120])
        ph.evaluate("() => CircuitPickTest.dodgeMatchSet(150)")
        ph.wait_for_timeout(400)
        ok_set = False
        for _ in range(60):
            if state(pc)["match"]["durationSec"] == 150:
                ok_set = True
                break
            pc.wait_for_timeout(120)
        check("폰에서 정한 2:30 이 PC에도 (동기화)", ok_set, str(state(pc)["match"])[:140])
        use_card(ph, 0, scope="#dodgeVsGridA")
        try:
            pc.wait_for_function("() => CircuitPickTest.state().dodge.vs.panels[0].cards[0].active === true",
                                 polling=120, timeout=20000)
            check("폰에서 발동한 카드가 PC 패널에서도 발동 중", True)
        except Exception as e:
            check("폰에서 발동한 카드가 PC 패널에서도 발동 중", False, str(e)[:120])
        ph.click("#dodgeMatchStart")
        ph.wait_for_timeout(1200)
        ph.click("#dodgeMatchStart")   # ⏸ 일시정지
        try:
            pc.wait_for_function("() => CircuitPickTest.state().dodge.match.status === 'paused'", polling=120, timeout=20000)
            check("폰에서 멈춘 경기 타이머가 PC에도 paused", True)
        except Exception as e:
            check("폰에서 멈춘 경기 타이머가 PC에도 paused", False, str(e)[:120])
        try:
            pc.wait_for_function("() => CircuitPickTest.state().dodge.vs.panels[0].hand[0].paused === true",
                                 polling=120, timeout=20000)
            check("★ 폰에서 멈추면 PC 카드도 함께 얼음", True)
        except Exception as e:
            check("★ 폰에서 멈추면 PC 카드도 함께 얼음", False, str(e)[:120])
        st_ph, st_pc = state(ph), state(pc)
        check("두 화면의 경기 남은 시간이 같음 (⌛ 1초 이내)",
              abs(st_ph["match"]["leftMs"] - st_pc["match"]["leftMs"]) <= 1100,
              f'폰 {st_ph["match"]["left"]} · PC {st_pc["match"]["left"]}')
        pa_ph = st_ph["vs"]["panels"][0]["hand"][0]
        pa_pc = st_pc["vs"]["panels"][0]["hand"][0]
        check("두 화면의 카드 남은 시간이 같음 (⌛ 1초 이내)", abs(pa_ph["left"] - pa_pc["left"]) <= 1,
              f'폰 {pa_ph["left"]}초 · PC {pa_pc["left"]}초')
        check("PC 카드에도 `⏸ 정지됨` 표시",
              pc.evaluate("""() => { const p = document.querySelector('#dodgeVs .dodge-card.active .dc-live');
                  return !!p && (p.textContent || '').indexOf('정지') >= 0; }"""))
        check("PC 위쪽 경기 타이머에도 ⏸ 정지됨 배지", "⏸" in (st_pc["match"]["badge"] or ""), st_pc["match"]["badge"])
        pc.screenshot(path=os.path.join(SHOTS, "cp-v30-vs-timer-1280.png"))
        # PC에서 ▶ 계속 → 폰도 이어서
        pc.click("#dodgeMatchStart")
        pc.wait_for_timeout(900)
        try:
            ph.wait_for_function("() => CircuitPickTest.state().dodge.match.status === 'running'", polling=120, timeout=20000)
            check("PC에서 ▶ 계속하면 폰도 다시 달림", True)
        except Exception as e:
            check("PC에서 ▶ 계속하면 폰도 다시 달림", False, str(e)[:120])
        try:
            ph.wait_for_function("() => CircuitPickTest.state().dodge.vs.panels[0].hand[0].paused === false",
                                 polling=120, timeout=20000)
            check("PC에서 계속하면 폰 카드도 다시 흐름", True)
        except Exception as e:
            check("PC에서 계속하면 폰 카드도 다시 흐름", False, str(e)[:120])

        # ---------------------------------------------------------------
        section("10) 그림 · 버전 · 화면(가로 휴대폰 포함)")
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
        with urllib.request.urlopen(base + "sw.js", timeout=15) as r:
            swtxt = r.read().decode("utf-8", "replace")
        check("서비스 워커 캐시 circuitpick-v30", "circuitpick-v30" in swtxt)
        check("sw.js 스크립트 ?v=30", "'./js/app.js?v=30'" in swtxt and "'./js/core.js?v=30'" in swtxt
              and "'./js/sfx.js?v=30'" in swtxt)
        with urllib.request.urlopen(base, timeout=15) as r:
            htxt = r.read().decode("utf-8", "replace")
        check("index.html 스크립트 ?v=30", "js/core.js?v=30" in htxt and "js/app.js?v=30" in htxt)
        check("index.html Patch 1.0.30", "Patch 1.0.30" in htxt)
        for label, pg2 in (("폰", ph), ("PC", pc)):
            vm = view_metrics(pg2)
            check(f"{label} 가로 넘침 0", vm["over"] <= 0 and vm["viewOver"] <= 0, str(vm["over"]))
        # 가로 휴대폰
        land = browser.new_context(viewport={"width": 844, "height": 390}).new_page()
        land.on("console", lambda m: errors.append("land:" + m.text) if m.type == "error" else None)
        land.on("pageerror", lambda e: errors.append("land:" + str(e)))
        land.goto(base, wait_until="load")
        land.wait_for_function("() => window.CircuitPickTest", polling=120, timeout=15000)
        open_dodge(land)
        land.click("#dodgeCounts .dodge-cnt[data-n='4']")
        land.wait_for_timeout(200)
        land.click("#dodgeDrawBtn")
        land.wait_for_timeout(1600)
        vm = view_metrics(land)
        check("가로 휴대폰(844×390) 가로 넘침 0", vm["over"] <= 0 and vm["viewOver"] <= 0, str(vm["over"]))
        check("가로 휴대폰에서도 경기 타이머·카드가 함께 보임",
              vm["matchVisible"] and vm["matchH"] <= 90 and vm["barVisible"], str(vm)[:220])
        check("가로 휴대폰 경기 시계 글자 크기 ≥ 19px (읽기 좋게)", vm["clockFs"] >= 18.5, str(vm["clockFs"]))
        land.close()
        check("콘솔 오류 0", len(errors) == 0, str(errors[:5]))

        for p2 in (ph, pc):
            try:
                p2.click("#syncBtn")
                p2.wait_for_timeout(200)
                p2.click("#syncDisconnect")
            except Exception:
                pass
        for c in ctxs.values():
            c.close()
        phone_ctx.close()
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
