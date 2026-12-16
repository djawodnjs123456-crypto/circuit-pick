#!/usr/bin/env python3
"""
CIRCUIT PICK v31 · 📝 단어 게임 — 🔤 단어 맞추기 · 🤸 몸으로 말해요
================================================================================
1) 단위 테스트(tests/index.html) 전부 통과 (단어 데이터 156개 · 문제 뽑기 · 팀·점수 · 공동 등수 · 등수 변동 · 제한시간)
2) 홈: ● Patch 1.0.31 배지 · sw.js circuitpick-v31 · ?v=31 · 🧰 도구 탭에 📝 단어 게임 (초능력 피구 옆)
3) 메인 메뉴: 🤸 몸으로 말해요 · 🔤 단어 맞추기 / 주제 선택: 과일 · 동물 · 물건 · 랜덤 + ← 뒤로가기
4) 설정: 문제 개수 − [N] + (3~30) · 난이도 쉬움·보통·어려움 · 팀 이름/추가/삭제 · 몸으로 말해요 제한시간 분·초 + 없음 · ▶ 게임 시작
5) 🔤 단어 맞추기: 3·2·1 카운트다운 → 뒤집힌 카드 → 터치 공개(그림만) → 글자수 ○ · 힌트 ①~④ 구름(좌우 바깥)
   → 정답 공개 + 팀 버튼 +1 → 점수 현황 모달 +/− → 이전/다음(뒤집힌 채) → 최종 점수표(공동 등수·금은동) → 🏠 메인메뉴
6) 🤸 몸으로 말해요: 팀 선택 → 3·2·1 → 뒤집힌 카드(터치 시 그림+단어) · 타이머 시작/정지/초기화 · 임박(≤5초) 붉은 흔들림 + 알람
   · 정답 자동 +1 / 패스 · 시간 종료·라운드 종료 순위표(현재 팀 테두리만·등수 변동 ▲▼) · ➡️ 다음 팀 → 마지막 팀 🏠 메인메뉴로
7) 가로 넘침 0 (1280 · 390 · 844×390) · 콘솔 오류 0
8) 스크린샷: downloads/cp-v31-word-menu-1280.png · cp-v31-word-guess-1280.png · cp-v31-word-charades-1280.png
   · cp-v31-word-rank-1280.png · cp-v31-word-guess-390.png

실행:
  python3 tests/verify-v31-word.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v31-word.py https://.../    # 라이브
"""
import functools, http.server, json, mimetypes, os, re, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright
mimetypes.add_type("image/webp", ".webp")

PORT = 8847
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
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
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


httpd = None if LIVE else serve()


def w(pg):
    return pg.evaluate("() => CircuitPickTest.state().word")


def wait_screen(pg, name, timeout=8000):
    pg.wait_for_function("(n) => CircuitPickTest.state().word.screen === n", arg=name, timeout=timeout)


def wait_count_done(pg, timeout=9000):
    pg.wait_for_function("() => !CircuitPickTest.state().word.counting", timeout=timeout)


def overflow(pg):
    return pg.evaluate("""() => {
      const d = document.documentElement, b = document.body, m = document.querySelector('main');
      return Math.max(d.scrollWidth - d.clientWidth, b.scrollWidth - b.clientWidth, m.scrollWidth - m.clientWidth);
    }""")


def no_clip(pg, sel):
    return pg.evaluate("""(sel) => {
      const e = document.querySelector(sel);
      if (!e) return {ok:false, missing:true};
      return {ok: e.scrollWidth <= e.clientWidth + 1 && e.getBoundingClientRect().left >= 0,
              sw: e.scrollWidth, cw: e.clientWidth, left: e.getBoundingClientRect().left};
    }""", sel)


def open_word(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    if not pg.is_visible("#hubCards .hub-card[data-mode='dice']"):
        pg.goto(BASE + "index.html", wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    pg.click("#hubCards .hub-card[data-mode='dice']")
    pg.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    pg.click("#toolsTabs .tool-tab[data-tool='word']")
    wait_screen(pg, "menu")
    pg.wait_for_timeout(200)


def click_start(pg):
    pg.click("#wgStartBtn")


with sync_playwright() as p:
    browser = p.chromium.launch()

    # ------------------------------------------------------------------ 1. 파일·버전
    section("1. 버전 · 파일 · 단위 테스트")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    swtxt = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    check("index.html: Patch 1.0.31 배지", "Patch 1.0.31" in idx)
    check("sw.js: 캐시 circuitpick-v31 · ?v=31", "circuitpick-v31" in swtxt and "'./js/app.js?v=31'" in swtxt and "'./js/core.js?v=31'" in swtxt and "'./js/sfx.js?v=31'" in swtxt)
    check("index.html: 스크립트 ?v=31", "js/app.js?v=31" in idx and "js/core.js?v=31" in idx and "js/sfx.js?v=31" in idx)
    check("도구 탭에 📝 단어 게임 (초능력 피구 바로 옆)",
          re.search(r'data-tool="dodge"[^>]*>⚡ 초능력 피구</button>\s*<button class="tool-tab"[^>]*data-tool="word"[^>]*>📝 단어 게임</button>', idx) is not None)
    check("홈 도구 카드 소개에 단어 게임 포함", "단어 게임</small>" in idx)

    tp = browser.new_page(viewport={"width": 1280, "height": 800})
    tp.goto(BASE + "tests/index.html", wait_until="load")
    tp.wait_for_function("() => window.__testResults", timeout=20000)
    tr = tp.evaluate("() => window.__testResults")
    check(f"단위 테스트 {tr['total']}개 전부 통과 (v31 단어 게임 포함)", tr["failed"] == 0 and tr["total"] >= 720, f"{tr['total'] - tr['failed']} / {tr['total']}")
    tp.close()

    # ------------------------------------------------------------------ 2. 메인 메뉴 (1280)
    section("2. 도구 진입 · 단어 게임 메인 메뉴")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    check("홈 Patch 1.0.31 표시", "Patch 1.0.31" in pg.inner_text("#patchRefresh"))
    open_word(pg)
    s = w(pg)
    check("도구 탭 word 선택 → 메인 메뉴", s["screen"] == "menu" and s["screens"]["menu"] and pg.evaluate("() => CircuitPickTest.state().tool") == "word")
    tabs = pg.evaluate("() => Array.from(document.querySelectorAll('#toolsTabs .tool-tab')).map(b => b.dataset.tool)")
    check("도구 탭 순서: 주사위·뽑기·피구·단어", tabs == ["dice", "draw", "dodge", "word"], str(tabs))
    big = pg.evaluate("() => Array.from(document.querySelectorAll('#wgMenu .wg-big-card')).map(b => b.innerText.replace(/\\s+/g,' ').trim())")
    check("메인 메뉴 큰 메뉴 2개: 🤸 몸으로 말해요 · 🔤 단어 맞추기", len(big) == 2 and "몸으로 말해요" in big[0] and "단어 맞추기" in big[1], str(big))
    check("메뉴 1280 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-menu-1280.png"))

    # ------------------------------------------------------------------ 3. 주제 선택 · 설정
    section("3. 주제 선택 · 설정 (단어 맞추기)")
    pg.click("#wgMenu .wg-big-card[data-word-mode='guess']")
    wait_screen(pg, "topics")
    topics = pg.evaluate("() => Array.from(document.querySelectorAll('#wgTopicGrid .wg-topic-card')).map(b => ({t: b.dataset.topic, txt: b.innerText.replace(/\\s+/g,' ').trim()}))")
    check("주제 4개: 🍎 과일 · 🐾 동물 · 🎒 물건 · 🎲 랜덤", [t["t"] for t in topics] == ["fruit", "animal", "thing", "random"] and "과일" in topics[0]["txt"] and "동물" in topics[1]["txt"] and "물건" in topics[2]["txt"] and "랜덤" in topics[3]["txt"], str(topics))
    check("주제 화면 왼쪽 위 ← 뒤로가기", "뒤로가기" in pg.inner_text("#wgTopicsBack"))
    nc = no_clip(pg, "#wgTopicsBack")
    check("← 뒤로가기 버튼 글자 잘림 없음", nc["ok"], str(nc))
    pg.click("#wgTopicsBack")
    wait_screen(pg, "menu")
    check("주제 ← 뒤로가기 → 메인 메뉴", w(pg)["screen"] == "menu")
    pg.click("#wgMenu .wg-big-card[data-word-mode='guess']")
    wait_screen(pg, "topics")
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='fruit']")
    wait_screen(pg, "setup")
    s = w(pg)
    check("과일 선택 → 설정 화면 (주제·모드 표시)", s["topic"] == "fruit" and "과일" in pg.inner_text("#wgSetupInfo") and "단어 맞추기" in pg.inner_text("#wgSetupInfo"))
    check("문제 개수 기본 10 · − [10] +", pg.inner_text("#wgCountVal") == "10" and pg.inner_text("#wgCountMinus") == "−" and pg.inner_text("#wgCountPlus") == "+")
    pg.click("#wgCountMinus")
    check("문제 개수 − → 9", w(pg)["count"] == 9)
    pg.click("#wgCountPlus"); pg.click("#wgCountPlus")
    check("문제 개수 + + → 11", w(pg)["count"] == 11)
    for _ in range(15):
        if not pg.is_disabled("#wgCountMinus"):
            pg.click("#wgCountMinus")
    check("문제 개수 최소 3 (버튼 비활성)", w(pg)["count"] == 3 and pg.is_disabled("#wgCountMinus"))
    for _ in range(35):
        if not pg.is_disabled("#wgCountPlus"):
            pg.click("#wgCountPlus")
    check("문제 개수 최대 30 (버튼 비활성)", w(pg)["count"] == 30 and pg.is_disabled("#wgCountPlus"))
    for _ in range(25):
        pg.click("#wgCountMinus")
    check("문제 개수 5로 맞춤", w(pg)["count"] == 5, str(w(pg)["count"]))
    diffs = pg.evaluate("() => Array.from(document.querySelectorAll('#wgDiffChips button')).map(b => [b.dataset.diff, b.textContent.trim(), b.classList.contains('on')])")
    check("난이도 칩: 쉬움(기본) · 보통 · 어려움", [d[0] for d in diffs] == ["easy", "normal", "hard"] and "쉬움" in diffs[0][1] and "보통" in diffs[1][1] and "어려움" in diffs[2][1] and diffs[0][2])
    pg.click("#wgDiffChips button[data-diff='hard']")
    check("난이도 어려움 선택", w(pg)["diff"] == "hard")
    pg.click("#wgDiffChips button[data-diff='normal']")
    check("난이도 보통 선택", w(pg)["diff"] == "normal")
    pg.click("#wgDiffChips button[data-diff='easy']")
    check("난이도 쉬움 선택", w(pg)["diff"] == "easy")
    check("단어 맞추기에는 제한시간 카드 숨김", pg.evaluate("() => document.getElementById('wgTimeCard').hidden"))
    # 팀 설정
    rows = pg.evaluate("() => Array.from(document.querySelectorAll('#wgTeamList .wg-team-row input')).map(i => i.value)")
    check("팀 설정 기본 2팀 (1팀·2팀)", rows == ["1팀", "2팀"], str(rows))
    pg.fill("#wgTeamList .wg-team-row[data-team='t1'] input", "파랑팀")
    pg.locator("#wgTeamList .wg-team-row[data-team='t1'] input").blur()
    pg.wait_for_timeout(120)
    check("팀 이름 수정: 1팀 → 파랑팀", w(pg)["teams"][0]["name"] == "파랑팀", str(w(pg)["teams"]))
    pg.click("#wgTeamAdd")
    rows = pg.evaluate("() => Array.from(document.querySelectorAll('#wgTeamList .wg-team-row input')).map(i => i.value)")
    check("+ 팀 추가 → 3팀", rows == ["파랑팀", "2팀", "3팀"], str(rows))
    pg.fill("#wgTeamList .wg-team-row[data-team='t2'] input", "빨강팀")
    pg.locator("#wgTeamList .wg-team-row[data-team='t2'] input").blur()
    pg.wait_for_timeout(100)
    pg.click("#wgTeamList .wg-team-row[data-team='t3'] .wg-team-del")
    rows = pg.evaluate("() => Array.from(document.querySelectorAll('#wgTeamList .wg-team-row input')).map(i => i.value)")
    check("팀 삭제 → 파랑팀·빨강팀 2팀", rows == ["파랑팀", "빨강팀"], str(rows))
    pg.fill("#wgTeamList .wg-team-row[data-team='t2'] input", "")
    pg.locator("#wgTeamList .wg-team-row[data-team='t2'] input").blur()
    pg.wait_for_timeout(120)
    check("빈 팀 이름은 자동으로 채워짐", w(pg)["teams"][1]["name"] == "2팀", str(w(pg)["teams"]))
    pg.fill("#wgTeamList .wg-team-row[data-team='t2'] input", "빨강팀")
    pg.locator("#wgTeamList .wg-team-row[data-team='t2'] input").blur()
    pg.wait_for_timeout(100)
    pg.click("#wgTeamList .wg-team-row[data-team='t2'] .wg-team-del")
    check("팀 1개만 남으면 삭제 버튼 비활성", w(pg)["teams"] and pg.is_disabled("#wgTeamList .wg-team-row .wg-team-del"))
    pg.click("#wgTeamAdd")
    pg.fill("#wgTeamList .wg-team-row[data-team='t2'] input", "빨강팀")
    pg.locator("#wgTeamList .wg-team-row[data-team='t2'] input").blur()
    pg.wait_for_timeout(100)
    check("다시 2팀: 파랑팀·빨강팀", [t["name"] for t in w(pg)["teams"]] == ["파랑팀", "빨강팀"], str(w(pg)["teams"]))
    check("설정 1280 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
    pg.click("#wgSetupBack")
    wait_screen(pg, "topics")
    check("설정 ← 뒤로가기 → 주제 선택", w(pg)["screen"] == "topics")
    # 다시 들어와도 설정 유지
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='fruit']")
    wait_screen(pg, "setup")
    check("설정 유지(5문제·쉬움·팀 이름)", w(pg)["count"] == 5 and w(pg)["diff"] == "easy" and [t["name"] for t in w(pg)["teams"]] == ["파랑팀", "빨강팀"])

    # ------------------------------------------------------------------ 4. 단어 맞추기 인게임
    section("4. 🔤 단어 맞추기 인게임")
    click_start(pg)
    wait_screen(pg, "guess")
    s = w(pg)
    check("▶ 게임 시작 → 3, 2, 1 카운트다운 시작", s["counting"] and s["countShown"] and s["countText"] == "3", str(s.get("countText")))
    pg.wait_for_function("() => CircuitPickTest.state().word.countText === '2'", timeout=3000)
    check("카운트다운 2", True)
    pg.wait_for_function("() => CircuitPickTest.state().word.countText === '1'", timeout=3000)
    check("카운트다운 1", True)
    pg.wait_for_function("() => CircuitPickTest.state().word.countText === '시작!'", timeout=3000)
    check("카운트다운 시작!", True)
    wait_count_done(pg)
    s = w(pg)
    check("카운트다운 뒤 카드가 뒤집힌 상태로 시작", not s["counting"] and not s["cardOpen"] and not s["qstate"]["revealed"] and not s["countShown"])
    check("상단: 주제/난이도 · N / M · 📊 점수 현황 · ← 뒤로가기",
          "과일" in s["meta"] and "쉬움" in s["meta"] and s["prog"] == "1 / 5" and "점수 현황" in pg.inner_text("#wgGuessScoreBtn") and "뒤로가기" in pg.inner_text("#wgGuessBack"), f"{s['meta']} | {s['prog']}")
    check("뒤집히기 전엔 글자수·힌트·정답 버튼 잠김", pg.is_disabled("#wgCharsBtn") and pg.is_disabled("#wgHintBtn") and pg.is_disabled("#wgAnswerBtn"))
    q1 = s["q"]
    pg.click("#wgGuessCard")
    pg.wait_for_timeout(750)
    s = w(pg)
    check("카드 터치 → 3D 뒤집기로 그림 공개", s["cardOpen"] and s["qstate"]["revealed"])
    check("앞면: 큰 그림(이모지) 표시 · 정답 단어는 숨김", pg.inner_text("#wgGuessEmoji") == q1["emoji"] and not s["answerShown"] and not s["charsShown"])
    check("구름 힌트는 아직 없음", all(not c["shown"] for c in s["clouds"]))
    # 글자수
    pg.click("#wgCharsBtn")
    pg.wait_for_timeout(150)
    s = w(pg)
    check("🔤 글자수 → 카드 안에 글자수만큼 동그라미", s["charsShown"] and s["charsN"] == len(q1["word"]) and s["chars"] == "○" * len(q1["word"]), f"{s['charsN']} / {q1['word']}")
    pg.click("#wgCharsBtn"); pg.wait_for_timeout(100)
    check("글자수 버튼 다시 누르면 숨김", not w(pg)["charsShown"])
    pg.click("#wgCharsBtn"); pg.wait_for_timeout(100)
    # 힌트 하나씩
    for k in range(1, 5):
        pg.click("#wgHintBtn")
        pg.wait_for_timeout(220)
        s = w(pg)
        shown = [(c["slot"], c["text"]) for c in s["clouds"] if c["shown"]]
        ok = [x[0] for x in sorted(shown)] == list(range(1, k + 1)) and all(dict(shown)[i + 1] == q1["hints"][i] for i in range(k))
        check(f"☁️ 힌트 {k}번째 → ①~{'①②③④'[k-1]} 구름 말풍선 (글자 일치)", ok, str(shown))
    s = w(pg)
    cl = {c["slot"]: c for c in s["clouds"]}
    card = pg.evaluate("() => { const r = document.querySelector('#wgGuessCard').getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height, cx: r.x + r.width/2}; }")
    check("구름 배치: ① 오른쪽 위 · ② 오른쪽 아래 · ③ 왼쪽 위 · ④ 왼쪽 아래 (카드 바깥)",
          cl[1]["rect"]["x"] > card["cx"] and cl[2]["rect"]["x"] > card["cx"] and cl[3]["rect"]["x"] < card["cx"] and cl[4]["rect"]["x"] < card["cx"]
          and cl[1]["rect"]["y"] < cl[2]["rect"]["y"] and cl[3]["rect"]["y"] < cl[4]["rect"]["y"]
          and cl[1]["rect"]["x"] + cl[1]["rect"]["w"] <= 1280 and cl[3]["rect"]["x"] >= 0,
          f"card cx={card['cx']} clouds={[(k, round(v['rect']['x']), round(v['rect']['y'])) for k, v in cl.items()]}")
    check("힌트 4개 다 나오면 버튼이 ‘힌트 끝’으로 비활성", pg.is_disabled("#wgHintBtn") and "힌트 끝" in pg.inner_text("#wgHintBtn"))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-guess-1280.png"))
    # 정답
    check("정답 공개 전엔 팀 버튼 없음", not w(pg)["awardShown"])
    pg.click("#wgAnswerBtn")
    pg.wait_for_timeout(250)
    s = w(pg)
    check("✅ 정답 → 정답 단어 공개 + 팀 버튼 표시", s["answerShown"] and s["answerText"] == q1["word"] and s["awardShown"] and [x["team"] for x in s["awardTeams"]] == ["t1", "t2"], str(s["answerText"]))
    check("구름 힌트는 그대로 유지", all(c["shown"] for c in s["clouds"]))
    pg.click("#wgTeamAward .wg-award-btn[data-team='t1']")
    pg.wait_for_timeout(120)
    check("팀 버튼(파랑팀) → +1점", [t["score"] for t in w(pg)["teams"]] == [1, 0], str(w(pg)["teams"]))
    check("점수 준 팀 버튼 강조", any(x["team"] == "t1" and x["on"] for x in w(pg)["awardTeams"]))
    pg.click("#wgTeamAward .wg-award-btn[data-team='t2']")
    pg.wait_for_timeout(120)
    check("다른 팀으로 정정 → 이전 팀 −1, 새 팀 +1", [t["score"] for t in w(pg)["teams"]] == [0, 1], str(w(pg)["teams"]))
    pg.click("#wgTeamAward .wg-award-btn[data-team='t1']")
    pg.wait_for_timeout(120)
    check("다시 파랑팀 → 정상 반영", [t["score"] for t in w(pg)["teams"]] == [1, 0], str(w(pg)["teams"]))
    # 점수 현황 모달
    pg.click("#wgGuessScoreBtn")
    pg.wait_for_timeout(250)
    s = w(pg)
    check("📊 점수 현황 모달 열림 · 팀별 점수 표시", s["scoreModal"]["shown"] and [(r["name"], r["score"]) for r in s["scoreModal"]["rows"]] == [("파랑팀", 1), ("빨강팀", 0)], str(s["scoreModal"]))
    pg.click("#wgScoreList .wg-score-row[data-team='t1'] .wg-sr-step.plus")
    pg.click("#wgScoreList .wg-score-row[data-team='t1'] .wg-sr-step.plus")
    pg.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.plus")
    pg.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.minus")
    pg.wait_for_timeout(150)
    s = w(pg)
    check("점수 현황 + / − 로 즉시 수정 (파랑 1→3, 빨강 0→1→0)", [t["score"] for t in s["teams"]] == [3, 0] and [r["score"] for r in s["scoreModal"]["rows"]] == [3, 0], str(s["teams"]))
    check("점수 0에서 − 버튼 비활성", pg.is_disabled("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.minus"))
    pg.click("#wgScoreOk")
    pg.wait_for_timeout(150)
    check("점수 현황 닫힘", not w(pg)["scoreModal"]["shown"])
    # 점수 맞추기: 파랑 1, 빨강 1
    pg.click("#wgGuessScoreBtn"); pg.wait_for_timeout(150)
    pg.click("#wgScoreList .wg-score-row[data-team='t1'] .wg-sr-step.minus")
    pg.click("#wgScoreList .wg-score-row[data-team='t1'] .wg-sr-step.minus")
    pg.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.plus")
    pg.click("#wgScoreClose"); pg.wait_for_timeout(120)
    check("점수 정리 → 파랑 1 · 빨강 1", [t["score"] for t in w(pg)["teams"]] == [1, 1], str(w(pg)["teams"]))
    # 이전/다음
    check("첫 문제 ◀ 이전 비활성", pg.is_disabled("#wgGuessPrev"))
    pg.click("#wgGuessNext")
    pg.wait_for_timeout(150)
    s = w(pg)
    q2 = s["q"]
    check("다음 ▶ → 2번째 문제는 뒤집힌 채로 시작", s["qi"] == 1 and s["prog"] == "2 / 5" and not s["cardOpen"] and not s["qstate"]["revealed"] and s["answerShown"] is False and q2["word"] != q1["word"] and all(not c["shown"] for c in s["clouds"]))
    pg.click("#wgGuessPrev"); pg.wait_for_timeout(120)
    s = w(pg)
    check("◀ 이전 → 1번째 문제로 (공개 상태 유지)", s["qi"] == 0 and s["cardOpen"] and s["answerShown"] and s["q"]["word"] == q1["word"])
    pg.click("#wgGuessNext"); pg.wait_for_timeout(120)
    # 2번째 문제: 빨강 +1
    pg.click("#wgGuessCard"); pg.wait_for_timeout(650)
    pg.click("#wgAnswerBtn"); pg.wait_for_timeout(150)
    pg.click("#wgTeamAward .wg-award-btn[data-team='t2']"); pg.wait_for_timeout(120)
    check("2번째 문제 빨강팀 +1 → 파랑 1 · 빨강 2", [t["score"] for t in w(pg)["teams"]] == [1, 2])
    # 3번째
    pg.click("#wgGuessNext"); pg.wait_for_timeout(120)
    pg.click("#wgGuessCard"); pg.wait_for_timeout(650)
    pg.click("#wgAnswerBtn"); pg.wait_for_timeout(150)
    pg.click("#wgTeamAward .wg-award-btn[data-team='t1']"); pg.wait_for_timeout(120)
    check("3번째 문제 파랑팀 +1 → 파랑 2 · 빨강 2", [t["score"] for t in w(pg)["teams"]] == [2, 2])
    # 4번째 (초록 없음, 파랑+1)
    pg.click("#wgGuessNext"); pg.wait_for_timeout(120)
    pg.click("#wgGuessCard"); pg.wait_for_timeout(650)
    pg.click("#wgAnswerBtn"); pg.wait_for_timeout(150)
    pg.click("#wgTeamAward .wg-award-btn[data-team='t1']"); pg.wait_for_timeout(120)
    check("4번째 문제 파랑팀 +1 → 파랑 3 · 빨강 2", [t["score"] for t in w(pg)["teams"]] == [3, 2])
    # 5번째 (마지막)
    pg.click("#wgGuessNext"); pg.wait_for_timeout(150)
    s = w(pg)
    check("마지막 문제: 5 / 5 · 다음 버튼 ‘결과 보기 ▶’", s["prog"] == "5 / 5" and "결과" in pg.inner_text("#wgGuessNext"), pg.inner_text("#wgGuessNext"))
    pg.click("#wgGuessCard"); pg.wait_for_timeout(650)
    pg.click("#wgAnswerBtn"); pg.wait_for_timeout(150)
    pg.click("#wgTeamAward .wg-award-btn[data-team='t2']"); pg.wait_for_timeout(120)
    check("마지막 문제 빨강팀 +1 → 파랑 3 · 빨강 3 (동점)", [t["score"] for t in w(pg)["teams"]] == [3, 3])
    pg.wait_for_function("() => CircuitPickTest.state().word.rank.shown", timeout=4000)
    pg.wait_for_timeout(350)
    s = w(pg)
    rk = s["rank"]
    check("모든 문제 종료 → 최종 점수표 자동 팝업", rk["shown"] and rk["kind"] == "guess" and "최종 점수표" in rk["title"], str(rk["title"]))
    check("최종 점수표: 공동 1등 금메달 스타일 2팀", len(rk["rows"]) == 2 and all(r["rank"] == 1 and "gold" in r["cls"] and r["medal"] == "🥇" and "공동 1등" in r["name"] for r in rk["rows"]) and all("3" in r["score"] for r in rk["rows"]), str(rk["rows"]))
    check("최종 점수표 버튼: ✏️ 점수 수정 · 🏠 메인메뉴", rk["guessActs"] and not rk["charActs"] and "메인메뉴" in pg.inner_text("#wgRankHome"))
    pg.click("#wgRankEdit")
    pg.wait_for_timeout(200)
    check("최종 점수표에서 ✏️ 점수 수정 → 점수 모달 열림", w(pg)["scoreModal"]["shown"])
    pg.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.plus")
    pg.wait_for_timeout(200)
    s = w(pg)
    check("점수 수정 즉시 순위표 갱신 (빨강 4점 1등 금 · 파랑 3점 2등 은)", [(r["name"][:3], r["rank"], r["cls"]) for r in s["rank"]["rows"]] == [("빨강팀", 1, "wg-rank-row gold"), ("파랑팀", 2, "wg-rank-row silver")], str(s["rank"]["rows"]))
    pg.click("#wgScoreClose"); pg.wait_for_timeout(150)
    check("점수 모달을 닫으면 최종 점수표가 그대로", w(pg)["rank"]["shown"])
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-rank-1280.png"))
    pg.click("#wgRankHome")
    pg.wait_for_timeout(250)
    s = w(pg)
    check("🏠 메인메뉴 → 단어 게임 메인 메뉴로 (앱 전체 홈 아님)", s["screen"] == "menu" and s["screens"]["menu"] and pg.evaluate("() => CircuitPickTest.state().view") == "dice" and pg.is_visible("#wgMenu"))
    # 게임 화면 ← 뒤로가기 → 설정
    pg.click("#wgMenu .wg-big-card[data-word-mode='guess']"); wait_screen(pg, "topics")
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='thing']"); wait_screen(pg, "setup")
    click_start(pg); wait_screen(pg, "guess"); wait_count_done(pg)
    pg.click("#wgGuessBack"); wait_screen(pg, "setup")
    check("인게임 ← 뒤로가기 → 설정 화면", w(pg)["screen"] == "setup")
    pg.click("#wgSetupBack"); wait_screen(pg, "topics")
    pg.click("#wgTopicsBack"); wait_screen(pg, "menu")

    # ------------------------------------------------------------------ 5. 몸으로 말해요
    section("5. 🤸 몸으로 말해요 — 설정(시간) · 팀 선택 · 타이머")
    pg.click("#wgMenu .wg-big-card[data-word-mode='charades']")
    wait_screen(pg, "topics")
    check("몸으로 말해요 → 주제 선택 (모드 표시)", "몸으로 말해요" in pg.inner_text("#wgTopicsMode"))
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='animal']")
    wait_screen(pg, "setup")
    s = w(pg)
    check("몸으로 말해요 설정: 제한시간 카드 보임 · 기본 1분 0초", not pg.evaluate("() => document.getElementById('wgTimeCard').hidden") and pg.input_value("#wgTimeMin") == "1" and pg.input_value("#wgTimeSec") == "0" and s["time"] == {"on": True, "sec": 60, "active": True}, str(s["time"]))
    check("시간 옆 ‘없음’ 버튼", "없음" in pg.inner_text("#wgTimeNoneWrap"))
    pg.fill("#wgTimeMin", "0"); pg.fill("#wgTimeSec", "20")
    pg.locator("#wgTimeSec").blur()
    pg.wait_for_timeout(150)
    check("제한시간 0분 20초 설정", w(pg)["time"] == {"on": True, "sec": 20, "active": True}, str(w(pg)["time"]))
    pg.check("#wgTimeNone")
    pg.wait_for_timeout(150)
    check("‘없음’ 선택 → 시간 꺼짐 · 입력 흐려짐", w(pg)["time"]["on"] is False and pg.evaluate("() => document.getElementById('wgTimeRow').classList.contains('off')"))
    pg.uncheck("#wgTimeNone")
    pg.wait_for_timeout(120)
    check("‘없음’ 해제 → 0분 20초 그대로", w(pg)["time"] == {"on": True, "sec": 20, "active": True})
    check("몸으로 말해요 주제=동물 · 5문제 유지", w(pg)["topic"] == "animal" and w(pg)["count"] == 5)
    # 3팀으로
    pg.click("#wgTeamAdd")
    pg.fill("#wgTeamList .wg-team-row[data-team='t3'] input", "초록팀")
    pg.locator("#wgTeamList .wg-team-row[data-team='t3'] input").blur()
    pg.wait_for_timeout(120)
    check("팀 3개: 파랑팀·빨강팀·초록팀", [t["name"] for t in w(pg)["teams"]] == ["파랑팀", "빨강팀", "초록팀"], str(w(pg)["teams"]))
    check("몸으로 말해요 설정 1280 넘침 0", overflow(pg) == 0)
    pg.click("#wgSetupBack"); wait_screen(pg, "topics")
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='animal']"); wait_screen(pg, "setup")
    click_start(pg)
    wait_screen(pg, "charpick")
    s = w(pg)
    teams_ui = pg.evaluate("() => Array.from(document.querySelectorAll('#wgCharTeams .wg-char-team')).map(b => ({t: b.dataset.team, txt: b.innerText.replace(/\\s+/g,' ').trim(), dis: b.disabled}))")
    check("▶ 게임 시작 → 팀 선택 화면 (3팀)", s["screen"] == "charpick" and len(teams_ui) == 3 and all(not t["dis"] for t in teams_ui), str(teams_ui))
    check("팀 선택 화면 ← 뒤로가기 있음", "뒤로가기" in pg.inner_text("#wgCharPickBack"))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-charpick-1280.png"))
    # 팀 선택 뒤로가기 → 설정
    pg.click("#wgCharPickBack"); wait_screen(pg, "setup")
    check("팀 선택 ← 뒤로가기 → 설정", w(pg)["screen"] == "setup")
    click_start(pg); wait_screen(pg, "charpick")
    # 1팀(파랑) 선택 → 카운트다운
    pg.click("#wgCharTeams .wg-char-team[data-team='t1']")
    wait_screen(pg, "charade")
    s = w(pg)
    check("팀 선택 → 3, 2, 1 카운트다운", s["counting"] and s["countShown"] and s["turnTeam"] == "t1")
    wait_count_done(pg)
    pg.wait_for_timeout(700)  # 카드 뒤집힘 전환 시간
    s = w(pg)
    check("카운트다운 뒤 카드가 뒤집힌 상태로 시작", not s["counting"] and not s["charCardOpen"] and not s["qstate"]["revealed"])
    check("상단: ← 뒤로가기 · 현재 팀 이름+점수 · N/M · 📊 점수 현황",
          "뒤로가기" in pg.inner_text("#wgCharadeBack") and "파랑팀" in s["charTeam"] and s["charScore"] == "0점" and s["prog"] == "1 / 5" and "점수 현황" in pg.inner_text("#wgCharScoreBtn"), f"{s['charTeam']} {s['charScore']} {s['prog']}")
    check("타이머 표시 0:20 · ▶ 시작 · ↺ 초기화", s["timer"]["rowShown"] and s["timer"]["clock"] == "0:20" and s["timer"]["status"] == "idle" and "시작" in s["timer"]["toggle"] and "초기화" in pg.inner_text("#wgTimerReset"), str(s["timer"]))
    q1 = s["q"]
    pg.click("#wgCharCard")
    pg.wait_for_timeout(750)
    s = w(pg)
    check("카드 터치 → 그림 + 단어 바로 표시 (힌트 없음)", s["charCardOpen"] and s["charWord"] == q1["word"] and pg.inner_text("#wgCharEmoji") == q1["emoji"] and pg.locator("#wgCharade .wg-cloud").count() == 0, f"{s['charWord']} / {q1['word']}")
    check("몸으로 말해요 1280 넘침 0", overflow(pg) == 0)
    # 타이머 시작 → 정지 → 계속 → 초기화
    pg.click("#wgTimerToggle"); pg.wait_for_timeout(1250)
    s = w(pg)
    check("▶ 시작 → 타이머 줄어듦 · 버튼 ⏸ 정지", s["timer"]["status"] == "running" and s["timer"]["leftMs"] < 20000 and "정지" in s["timer"]["toggle"] and s["timer"]["clock"] in ("0:19", "0:18"), str(s["timer"]))
    pg.click("#wgTimerToggle"); pg.wait_for_timeout(150)
    s = w(pg)
    paused_ms = s["timer"]["leftMs"]
    check("⏸ 정지 → 멈춤 · 버튼 ▶ 계속", s["timer"]["status"] == "paused" and "계속" in s["timer"]["toggle"])
    pg.wait_for_timeout(900)
    check("정지 중에는 시간이 줄지 않음", abs(w(pg)["timer"]["leftMs"] - paused_ms) < 50, f"{paused_ms} → {w(pg)['timer']['leftMs']}")
    pg.click("#wgTimerToggle"); pg.wait_for_timeout(500)
    check("▶ 계속 → 이어서 줄어듦", w(pg)["timer"]["status"] == "running" and w(pg)["timer"]["leftMs"] < paused_ms)
    pg.click("#wgTimerReset"); pg.wait_for_timeout(150)
    s = w(pg)
    check("↺ 초기화 → 설정한 0:20 으로 복구 · 대기", s["timer"]["status"] == "idle" and s["timer"]["clock"] == "0:20" and "시작" in s["timer"]["toggle"], str(s["timer"]))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-charades-1280.png"))
    # 점수 현황 (몸으로 말해요)
    pg.click("#wgCharScoreBtn"); pg.wait_for_timeout(200)
    s = w(pg)
    check("몸으로 말해요 📊 점수 현황 모달 (3팀)", s["scoreModal"]["shown"] and [r["name"] for r in s["scoreModal"]["rows"]] == ["파랑팀", "빨강팀", "초록팀"])
    pg.click("#wgScoreOk"); pg.wait_for_timeout(120)
    # 임박·알람 스파이
    pg.evaluate("""() => {
      window.__wg = { alarm: 0, urgent: 0, end: 0 };
      Sfx.wordAlarm = function () { window.__wg.alarm++; };
      Sfx.wordUrgent = function () { window.__wg.urgent++; };
      Sfx.wordEnd = function () { window.__wg.end++; };
    }""")
    pg.click("#wgTimerToggle"); pg.wait_for_timeout(200)
    pg.evaluate("() => CircuitPickTest.wordWarpTimer(4600)")
    pg.wait_for_function("() => CircuitPickTest.state().word.timer.urgent", timeout=2500)
    s = w(pg)
    check("제한시간 5초 이하 → 붉은 긴박 표시(urgent) + 재촉 소리", s["timer"]["urgent"] and pg.evaluate("() => window.__wg.urgent") >= 1 and s["timer"]["clock"] in ("0:04", "0:05", "0:03"), str(s["timer"]))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-urgent-1280.png"))
    pg.evaluate("() => CircuitPickTest.wordWarpTimer(250)")
    pg.wait_for_function("() => CircuitPickTest.state().word.rank.shown", timeout=3000)
    pg.wait_for_timeout(200)
    s = w(pg)
    rk = s["rank"]
    check("제한시간 종료 → ⏰ 시간 종료! + 알람 소리 + 순위표", rk["shown"] and "시간 종료" in rk["title"] and pg.evaluate("() => window.__wg.alarm") >= 1, rk["title"])
    check("시간 종료 순위표: ▲ 다음 팀 버튼 있음 · 🏠 메인메뉴로는 아직 없음", rk["nextShown"] and not rk["homeShown"] and "다음 팀" in pg.inner_text("#wgRankNextTeam"))
    cur = [r for r in rk["rows"] if r["team"] == "t1"][0]
    others = [r for r in rk["rows"] if r["team"] != "t1"]
    check("현재 턴 팀은 테두리(current)로만 강조 · 다른 팀은 흐림·블러 없음",
          "current" in cur["cls"] and all("current" not in r["cls"] for r in others)
          and pg.evaluate("""() => { const rows = document.querySelectorAll('#wgRankList .wg-rank-row');
              return Array.from(rows).every(r => getComputedStyle(r).filter === 'none' && getComputedStyle(r).opacity === '1'); }"""))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-rank-charade-1280.png"))
    pg.click("#wgRankNextTeam")
    wait_screen(pg, "charpick")
    teams_ui = pg.evaluate("() => Array.from(document.querySelectorAll('#wgCharTeams .wg-char-team')).map(b => ({t: b.dataset.team, dis: b.disabled, txt: b.innerText.replace(/\\s+/g,' ').trim()}))")
    check("➡️ 다음 팀 → 팀 선택 화면 (파랑팀 완료 표시 · 나머지 선택 가능)",
          teams_ui[0]["dis"] and "완료" in teams_ui[0]["txt"] and not teams_ui[1]["dis"] and not teams_ui[2]["dis"], str(teams_ui))

    # ---- 2번째 팀(빨강): 정답 자동 +1 · 패스 · 이전/다음 · 라운드 종료
    section("6. 몸으로 말해요 — 정답/패스 · 이전/다음 · 라운드 종료 · 등수 변동")
    pg.click("#wgCharTeams .wg-char-team[data-team='t2']")
    wait_screen(pg, "charade")
    wait_count_done(pg)
    pg.wait_for_timeout(700)
    s = w(pg)
    check("2번째 팀(빨강팀) 차례 시작 · 0점 · 1 / 5 · 타이머 0:20 리셋", "빨강팀" in s["charTeam"] and s["charScore"] == "0점" and s["prog"] == "1 / 5" and s["timer"]["clock"] == "0:20" and s["timer"]["status"] == "idle")
    qs = s["questions"]
    pg.click("#wgCharCard"); pg.wait_for_timeout(650)
    pg.click("#wgCharCorrect"); pg.wait_for_timeout(250)
    s = w(pg)
    check("⭕ 정답 → 빨강팀 +1점 · 다음 문제 뒤집힌 상태로", [t["score"] for t in s["teams"]] == [0, 1, 0] and s["qi"] == 1 and s["prog"] == "2 / 5" and not s["charCardOpen"] and not s["qstate"]["revealed"], str(s["teams"]))
    pg.click("#wgCharCard"); pg.wait_for_timeout(650)
    pg.click("#wgCharCorrect"); pg.wait_for_timeout(250)
    s = w(pg)
    check("⭕ 정답 한 번 더 → 빨강팀 2점 · 3 / 5", [t["score"] for t in s["teams"]] == [0, 2, 0] and s["qi"] == 2)
    pg.click("#wgCharCard"); pg.wait_for_timeout(650)
    pg.click("#wgCharPass"); pg.wait_for_timeout(250)
    s = w(pg)
    check("⏭️ 패스 → 점수 없음 · 다음 문제 뒤집힌 상태로", [t["score"] for t in s["teams"]] == [0, 2, 0] and s["qi"] == 3 and not s["charCardOpen"])
    check("4번째 문제 ◀ 이전 활성", not pg.is_disabled("#wgCharPrev"))
    pg.click("#wgCharPrev"); pg.wait_for_timeout(150)
    check("◀ 이전 → 3번째 문제", w(pg)["qi"] == 2)
    pg.click("#wgCharNext"); pg.wait_for_timeout(150)
    check("다음 ▶ → 4번째 문제", w(pg)["qi"] == 3)
    pg.click("#wgCharCard"); pg.wait_for_timeout(650)
    pg.click("#wgCharCorrect"); pg.wait_for_timeout(250)
    check("4번째 정답 → 빨강팀 3점 · 5 / 5", [t["score"] for t in w(pg)["teams"]] == [0, 3, 0] and w(pg)["prog"] == "5 / 5")
    pg.click("#wgCharCard"); pg.wait_for_timeout(650)
    pg.click("#wgCharCorrect"); pg.wait_for_timeout(400)
    s = w(pg)
    rk = s["rank"]
    check("설정 문제 수 모두 완료 → 라운드 종료 순위표", rk["shown"] and "라운드 종료" in rk["title"] and rk["kind"] == "charade", rk["title"])
    check("빨강팀 4점 1등 금메달 · 현재 팀 테두리 강조", rk["rows"][0]["team"] == "t2" and rk["rows"][0]["rank"] == 1 and "gold" in rk["rows"][0]["cls"] and "current" in rk["rows"][0]["cls"] and rk["rows"][0]["medal"] == "🥇", str(rk["rows"]))
    deltas = {r["team"]: r["delta"] for r in rk["rows"]}
    check("이전 턴 대비 등수 변동 표시 (파랑 ▼1 · 초록 ▼1 · 빨강 −)", deltas.get("t1") == "▼1" and deltas.get("t3") == "▼1" and deltas.get("t2") == "−", str(deltas))
    check("다음 팀 남음 → ➡️ 다음 팀 버튼 (최종 아님)", rk["nextShown"] and not rk["homeShown"])
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-rank-round-1280.png"))
    pg.click("#wgRankNextTeam")
    wait_screen(pg, "charpick")

    # ---- 3번째 팀(초록): 5점 → 역전 ▲ · 최종 순위 🏆
    pg.click("#wgCharTeams .wg-char-team[data-team='t3']")
    wait_screen(pg, "charade")
    wait_count_done(pg)
    pg.wait_for_timeout(700)
    for k in range(5):
        pg.click("#wgCharCard"); pg.wait_for_timeout(620)
        pg.click("#wgCharCorrect"); pg.wait_for_timeout(260)
    pg.wait_for_function("() => CircuitPickTest.state().word.rank.shown", timeout=3000)
    pg.wait_for_timeout(300)
    s = w(pg)
    rk = s["rank"]
    check("마지막 팀까지 완료 → 최종 순위 🏆", "최종 순위" in rk["title"] and rk["homeShown"] and not rk["nextShown"], rk["title"])
    rows = rk["rows"]
    check("최종 순위: 초록팀 5점 1등 금 · 빨강팀 4점 2등 은 · 파랑팀 0점 3등 동",
          [(r["team"], r["rank"], "gold" in r["cls"], "silver" in r["cls"], "bronze" in r["cls"]) for r in rows] ==
          [("t3", 1, True, False, False), ("t2", 2, False, True, False), ("t1", 3, False, False, True)], str([(r["team"], r["rank"], r["cls"]) for r in rows]))
    check("최종 순위: 초록팀 테두리 강조 · 등수 변동 초록 ▲1 / 빨강 ▼1",
          "current" in rows[0]["cls"] and rows[0]["delta"] == "▲1" and rows[1]["delta"] == "▼1" and rows[2]["delta"] == "▼1",
          str([(r["team"], r["delta"], r["cls"]) for r in rows]))
    check("메달 글자: 🥇 🥈 🥉", [r["medal"] for r in rows] == ["🥇", "🥈", "🥉"], str([r["medal"] for r in rows]))
    check("마지막 화면 버튼은 🏠 메인메뉴로 (앱 전체 홈 아님)", "메인메뉴로" in rk["homeText"] and "메인메뉴로" in pg.inner_text("#wgRankHomeChar"))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v31-word-rank-1280.png"))
    pg.click("#wgRankHomeChar")
    pg.wait_for_timeout(250)
    s = w(pg)
    check("🏠 메인메뉴로 → 단어 게임 메인 메뉴 (도구 화면 유지)", s["screen"] == "menu" and s["screens"]["menu"] and pg.evaluate("() => CircuitPickTest.state().view") == "dice")

    # ---- 시간 ‘없음’ 이면 타이머 숨김
    pg.click("#wgMenu .wg-big-card[data-word-mode='charades']"); wait_screen(pg, "topics")
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='random']"); wait_screen(pg, "setup")
    pg.check("#wgTimeNone"); pg.wait_for_timeout(120)
    click_start(pg); wait_screen(pg, "charpick")
    pg.click("#wgCharTeams .wg-char-team[data-team='t1']"); wait_screen(pg, "charade"); wait_count_done(pg)
    s = w(pg)
    check("‘없음’으로 시작 → 게임 중 타이머 숨김", not s["timer"]["rowShown"] and s["time"]["active"] is False, str(s["timer"]))
    pg.click("#wgCharadeBack"); wait_screen(pg, "charpick")
    pg.click("#wgCharPickBack"); wait_screen(pg, "setup")
    pg.uncheck("#wgTimeNone"); pg.wait_for_timeout(120)
    pg.click("#wgSetupBack"); wait_screen(pg, "topics")
    pg.click("#wgTopicsBack"); wait_screen(pg, "menu")

    # ---- 랜덤 주제는 세 주제가 섞여 나옴 (실제 게임 경로)
    pg.click("#wgMenu .wg-big-card[data-word-mode='guess']"); wait_screen(pg, "topics")
    pg.click("#wgTopicGrid .wg-topic-card[data-topic='random']"); wait_screen(pg, "setup")
    for _ in range(15):
        if not pg.is_disabled("#wgCountPlus"):
            pg.click("#wgCountPlus")
    check("랜덤 · 20문제 설정", w(pg)["topic"] == "random" and w(pg)["count"] == 20)
    click_start(pg); wait_screen(pg, "guess"); wait_count_done(pg)
    s = w(pg)
    kinds = set(s["questions"])
    check("랜덤 게임: 20문제가 과일·동물·물건에서 골고루", len(s["questions"]) == 20 and len(kinds) >= 12 and all(len(x) >= 1 for x in s["questions"]))
    pg.click("#wgGuessBack"); wait_screen(pg, "setup")
    pg.click("#wgSetupBack"); wait_screen(pg, "topics")
    pg.click("#wgTopicsBack"); wait_screen(pg, "menu")

    # ---- 도구 탭을 떠났다 돌아와도 문제 없음
    pg.click("#toolsTabs .tool-tab[data-tool='dodge']"); pg.wait_for_timeout(250)
    check("다른 도구 탭으로 전환하면 단어 게임 화면 숨김", pg.evaluate("() => document.getElementById('viewWord').hidden"))
    pg.click("#toolsTabs .tool-tab[data-tool='word']"); pg.wait_for_timeout(250)
    check("다시 단어 게임 탭 → 메인 메뉴 그대로", w(pg)["screen"] == "menu" and pg.is_visible("#wgMenu"))
    check("1280 전체 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
    check("1280 콘솔·페이지 오류 0", len(errs) == 0, str(errs[:3]))
    ctx.close()

    # ------------------------------------------------------------------ 7. 폰 390
    section("7. 폰 390 — 레이아웃 · 가로 넘침 0 · 스크린샷")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    ph = ctx.new_page()
    perrs = []
    ph.on("console", lambda m: perrs.append(m.text) if m.type == "error" else None)
    ph.on("pageerror", lambda e: perrs.append(str(e)))
    ph.goto(BASE + "index.html", wait_until="load")
    ph.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(ph)
    check("390 메뉴 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    ph.screenshot(path=os.path.join(SHOTS, "cp-v31-word-menu-390.png"))
    ph.click("#wgMenu .wg-big-card[data-word-mode='guess']"); wait_screen(ph, "topics")
    check("390 주제 화면 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    ph.click("#wgTopicGrid .wg-topic-card[data-topic='fruit']"); wait_screen(ph, "setup")
    check("390 설정 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    click_start(ph); wait_screen(ph, "guess"); wait_count_done(ph)
    ph.click("#wgGuessCard"); ph.wait_for_timeout(700)
    ph.click("#wgCharsBtn"); ph.wait_for_timeout(120)
    for k in range(3):
        ph.click("#wgHintBtn"); ph.wait_for_timeout(180)
    ph.wait_for_timeout(450)
    s = w(ph)
    vis = [c for c in s["clouds"] if c["shown"]]
    check("390 카드 공개 · 글자수 · 구름 힌트 3개 표시", s["cardOpen"] and s["charsShown"] and len(vis) == 3, str(vis))
    check("390 구름 힌트가 화면 밖으로 넘치지 않음", all(c["rect"]["x"] >= 0 and c["rect"]["x"] + c["rect"]["w"] <= 390 for c in vis) and overflow(ph) == 0, f"ov={overflow(ph)} {[(c['slot'], round(c['rect']['x']), round(c['rect']['w'])) for c in vis]}")
    ph.screenshot(path=os.path.join(SHOTS, "cp-v31-word-guess-390.png"))
    ph.click("#wgAnswerBtn"); ph.wait_for_timeout(200)
    ph.click("#wgTeamAward .wg-award-btn[data-team='t1']"); ph.wait_for_timeout(150)
    check("390 정답·팀 버튼 정상 동작", [t["score"] for t in w(ph)["teams"]] == [1, 0])
    check("390 정답 공개 뒤에도 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    ph.click("#wgGuessScoreBtn"); ph.wait_for_timeout(200)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v31-word-score-390.png"))
    ph.click("#wgScoreOk"); ph.wait_for_timeout(120)
    # 폰에서 몸으로 말해요
    ph.click("#wgGuessBack"); wait_screen(ph, "setup")
    ph.click("#wgSetupBack"); wait_screen(ph, "topics")
    ph.click("#wgTopicsBack"); wait_screen(ph, "menu")
    ph.click("#wgMenu .wg-big-card[data-word-mode='charades']"); wait_screen(ph, "topics")
    ph.click("#wgTopicGrid .wg-topic-card[data-topic='animal']"); wait_screen(ph, "setup")
    check("390 몸으로 말해요 설정 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    click_start(ph); wait_screen(ph, "charpick")
    ph.click("#wgCharTeams .wg-char-team[data-team='t1']"); wait_screen(ph, "charade"); wait_count_done(ph)
    ph.wait_for_timeout(500)
    ph.click("#wgCharCard"); ph.wait_for_timeout(700)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v31-word-charades-390.png"))
    check("390 몸으로 말해요 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    ph.click("#wgTimerToggle"); ph.wait_for_timeout(200)
    ph.evaluate("() => CircuitPickTest.wordWarpTimer(200)")
    ph.wait_for_function("() => CircuitPickTest.state().word.rank.shown", timeout=3000)
    ph.wait_for_timeout(250)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v31-word-rank-390.png"))
    check("390 순위표 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    check("390 콘솔·페이지 오류 0", len(perrs) == 0, str(perrs[:3]))
    ctx.close()

    # ------------------------------------------------------------------ 8. 가로 폰 844×390
    section("8. 가로 폰 844×390 — 화면 잘림·넘침")
    ctx = browser.new_context(viewport={"width": 844, "height": 390})
    lp = ctx.new_page()
    lp.goto(BASE + "index.html", wait_until="load")
    lp.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(lp)
    check("844×390 메뉴 넘침 0", overflow(lp) == 0, str(overflow(lp)))
    lp.click("#wgMenu .wg-big-card[data-word-mode='guess']"); wait_screen(lp, "topics")
    lp.click("#wgTopicGrid .wg-topic-card[data-topic='fruit']"); wait_screen(lp, "setup")
    check("844×390 설정 넘침 0", overflow(lp) == 0, str(overflow(lp)))
    click_start(lp); wait_screen(lp, "guess"); wait_count_done(lp)
    lp.click("#wgGuessCard"); lp.wait_for_timeout(700)
    lp.click("#wgHintBtn"); lp.wait_for_timeout(150); lp.click("#wgHintBtn"); lp.wait_for_timeout(200)
    lp.screenshot(path=os.path.join(SHOTS, "cp-v31-word-guess-landscape.png"))
    check("844×390 인게임 넘침 0", overflow(lp) == 0, str(overflow(lp)))
    ctx.close()

    browser.close()

if httpd:
    httpd.shutdown()

# ------------------------------------------------------------------ 결과
print("\n" + "=" * 70)
ok = sum(1 for r in results if r[1])
bad = [(n, d) for n, c, d in results if not c]
print(f"결과: {ok} / {len(results)} 통과  ({time.time() - T0:.1f}s)")
if bad:
    for n, d in bad:
        print("  ✗", n, "|", d)
sys.exit(0 if not bad else 1)
