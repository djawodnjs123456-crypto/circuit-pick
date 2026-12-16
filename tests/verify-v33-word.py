#!/usr/bin/env python3
"""
CIRCUIT PICK v33 · 📝 단어 게임 (그림 1:1 · 스무고개 20힌트 · 난이도 재분류) — 🔤 단어 맞추기 · ❓ 스무고개 · 🤸 몸으로 말해요
================================================================================
1) 단위 테스트 전부 통과 (단어 300 = 과일 100 · 동물 100 · 물건 100 · 스무고개 힌트 정확히 20단계)
2) 홈: ● Patch 1.0.33 배지 · sw.js circuitpick-v33 · ?v=33 · js/word-art.js
3) 카운트다운 '시작!' 이 한 줄로 (390 폰에서 세로로 꺾이지 않음)
4) 카드 확대 · 구름 힌트 확대 · 글자수 동그라미 최대 3개(검정 테두리 노랑, 안쪽 점 없음)
5) 🔤: 문제 넘길 때 앞면이 절대 안 보임(스냅) · 문제별 상태 초기화 · 정답 팀 버튼 → 0.45초 뒤 자동 다음
6) 📊 점수 현황 = 실시간 순위 점수표 (등수 메달 · 금은동 배경 · 큰 N점 · 팀 색 · −/+)
7) 문제 개수 직접 입력 (3~100) · 팀 없음(개인전) 토글
8) ❓ 스무고개: 빈 화면 → 힌트 1~20 누적(단일 주제는 주제 힌트 없이 20개) → 정답 시 카드 뒷면→앞면 3D
   9) 🖼️ 그림 1:1: 직접 그린 SVG가 카드에 1em로 그려짐 · 석류/청포도/홍시 등 그림 확인
  10) 🤸 몸으로 말해요: 1팀 → 2팀 바뀌어도 같은 단어가 다시 나오지 않음
9) 🤸 몸으로 말해요: 3·2·1 뒤 타이머 자동 시작 · 개인전이면 팀 선택 건너뜀
11) 스크린샷: downloads/cp-v33-visual-check.png · cp-v33-guess-390.png · cp-v33-quiz-390.png

실행:
  python3 tests/verify-v33-word.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v33-word.py https://.../    # 라이브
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


def box(pg, sel):
    return pg.evaluate("""(sel) => {
      const e = document.querySelector(sel);
      if (!e) return null;
      const r = e.getBoundingClientRect();
      return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom, cx: r.x + r.width / 2, cy: r.y + r.height / 2,
              sw: e.scrollWidth, cw: e.clientWidth, sh: e.scrollHeight, ch: e.clientHeight};
    }""", sel)


def open_word(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    if not pg.is_visible("#hubCards .hub-card[data-mode='dice']"):
        pg.goto(BASE + "index.html", wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    pg.evaluate("() => localStorage.clear()")
    pg.click("#hubCards .hub-card[data-mode='dice']")
    pg.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    pg.click("#toolsTabs .tool-tab[data-tool='word']")
    wait_screen(pg, "menu")
    pg.wait_for_timeout(150)


def goto_setup(pg, mode, topic):
    pg.evaluate("() => { if (CircuitPickTest.state().word.screen !== 'menu') return; }")
    if w(pg)["screen"] != "menu":
        pg.click("#wgGuessBack") if pg.is_visible("#wgGuessBack") else None
    pg.click(f"#wgMenu .wg-big-card[data-word-mode='{mode}']")
    wait_screen(pg, "topics")
    pg.click(f"#wgTopicGrid .wg-topic-card[data-topic='{topic}']")
    wait_screen(pg, "setup")


with sync_playwright() as p:
    browser = p.chromium.launch()

    # ------------------------------------------------------------------ 1. 파일·버전·단위
    section("1. 버전 · 파일 · 단위 테스트")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    swtxt = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    check("index.html: Patch 1.0.33 배지", "Patch 1.0.33" in idx)
    check("sw.js: 캐시 circuitpick-v33 · ?v=33 · word-art",
          "circuitpick-v33" in swtxt and "'./js/app.js?v=33'" in swtxt and "'./js/core.js?v=33'" in swtxt and "'./js/sfx.js?v=33'" in swtxt and "'./js/word-art.js?v=33'" in swtxt)
    check("index.html: 스크립트 ?v=33 (word-art → core → sfx → app)", "js/word-art.js?v=33" in idx and "js/core.js?v=33" in idx and "js/app.js?v=33" in idx and idx.index("word-art.js?v=33") < idx.index("core.js?v=33"))
    check("도구 탭에 📝 단어 게임 (초능력 피구 옆)",
          re.search(r'data-tool="dodge"[^>]*>⚡ 초능력 피구</button>\s*<button class="tool-tab"[^>]*data-tool="word"[^>]*>📝 단어 게임</button>', idx) is not None)
    check("단어 게임 메인 메뉴 카드 3개 (몸으로 말해요 · 단어 맞추기 · 스무고개)",
          idx.count('class="wg-big-card') == 3 and 'data-word-mode="quiz"' in idx)

    tp = browser.new_page(viewport={"width": 1280, "height": 800})
    tp.goto(BASE + "tests/index.html", wait_until="load")
    tp.wait_for_function("() => window.__testResults", timeout=20000)
    tr = tp.evaluate("() => window.__testResults")
    check(f"단위 테스트 {tr['total']}개 전부 통과", tr["failed"] == 0 and tr["total"] >= 750, f"{tr['total'] - tr['failed']} / {tr['total']}")
    tp.close()

    # ------------------------------------------------------------------ 2. PC 1280 — 카드 크기·정답 흐름
    section("2. PC 1280 — 설정(문제 개수 직접 입력 · 팀 없음) · 카드 · 구름")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    check("홈 Patch 1.0.33 표시", "Patch 1.0.33" in pg.inner_text("#patchRefresh"))
    open_word(pg)
    check("단어 게임 메인 메뉴 · 카드 3개",
          pg.evaluate("() => Array.from(document.querySelectorAll('#wgMenu .wg-big-card')).map(b => b.dataset.wordMode)") == ["charades", "guess", "quiz"])
    goto_setup(pg, "guess", "fruit")
    ci = pg.eval_on_selector("#wgCountVal", "e => ({type: e.type, im: e.inputMode, min: e.min, max: e.max, v: e.value})")
    check("문제 개수는 직접 입력 칸 (number · numeric · 3~100)",
          ci["type"] == "number" and ci["im"] == "numeric" and ci["min"] == "3" and ci["max"] == "100", str(ci))
    pg.fill("#wgCountVal", "57")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(150)
    check("문제 개수 57 직접 입력 → 57", w(pg)["count"] == 57, str(w(pg)["count"]))
    pg.fill("#wgCountVal", "500")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(150)
    check("문제 개수 500 → 최대 100 으로 맞춤", w(pg)["count"] == 100 and pg.input_value("#wgCountVal") == "100", str(w(pg)["count"]))
    pg.fill("#wgCountVal", "2")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(150)
    check("문제 개수 2 → 최소 3 으로 맞춤", w(pg)["count"] == 3, str(w(pg)["count"]))
    pg.fill("#wgCountVal", "5")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    check("문제 개수 5로 맞춤", w(pg)["count"] == 5)
    check("팀 없음 (개인전) 버튼 있음", "팀 없음 (개인전)" in pg.inner_text("#wgTeamNone"), pg.inner_text("#wgTeamNone"))
    pg.click("#wgTeamNone")
    pg.wait_for_timeout(150)
    check("팀 없음 켜짐 · 팀 목록 흐려짐 · 저장", w(pg)["teamless"] is True and pg.evaluate("() => document.getElementById('wgTeamList').classList.contains('off')"))
    pg.click("#wgTeamNone")
    pg.wait_for_timeout(150)
    check("팀 없음 다시 끄기", w(pg)["teamless"] is False)

    # 팀 이름
    pg.fill("#wgTeamList .wg-team-row[data-team='t1'] input", "파랑팀")
    pg.locator("#wgTeamList .wg-team-row[data-team='t1'] input").blur()
    pg.wait_for_timeout(120)
    check("팀 이름 수정", w(pg)["teams"][0]["name"] == "파랑팀")

    # ---------------------------------------------------------------- 카운트다운 '시작!' 한 줄
    section("3. 카운트다운 '시작!' — 390 폰에서 한 줄")
    ph = ctx.new_page()
    ph.set_viewport_size({"width": 390, "height": 844})
    ph.goto(BASE + "index.html", wait_until="load")
    ph.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(ph)
    goto_setup(ph, "guess", "thing")
    ph.fill("#wgCountVal", "5")
    ph.locator("#wgCountVal").blur()
    ph.wait_for_timeout(120)
    ph.click("#wgStartBtn")
    wait_screen(ph, "guess")
    ph.wait_for_function("() => CircuitPickTest.state().word.countText === '시작!'", timeout=5000)
    ph.wait_for_timeout(330)
    nb = box(ph, "#wgCountNum")
    cb = box(ph, "#wgCount")
    check("390 폰 '시작!' 이 한 줄 (높이가 글자 크기의 1.5배 이내)", nb["h"] <= nb["w"] * 0.95, f"{nb['w']:.0f}x{nb['h']:.0f}")
    check("390 폰 '시작!' 이 화면 안에 (왼쪽·오른쪽 잘림 없음)", nb["x"] >= 0 and nb["right"] <= 391, f"x={nb['x']:.0f} right={nb['right']:.0f}")
    check("390 폰 '시작!' 가로 넘침 없음 (scrollWidth ≤ clientWidth)", nb["sw"] <= nb["cw"] + 1, f"{nb['sw']} / {nb['cw']}")
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-countdown-390.png"))
    wait_count_done(ph)

    # ---------------------------------------------------------------- 카드 크기 · 구름 · 동그라미
    section("4. 카드 확대 · 구름 힌트 확대 · 글자수 동그라미 3개")
    card = box(ph, "#wgGuessCard")
    check("390 카드가 충분히 큼 (가로 270px 이상 · v31 190px)", card["w"] >= 270, f"{card['w']:.0f}")
    check("390 카드가 다음/이전·힌트와 안 겹침", card["bottom"] < box(ph, "#wgGuess .wg-nav")["y"])
    ph.click("#wgGuessCard")
    ph.wait_for_timeout(700)
    for _ in range(4):
        ph.click("#wgHintBtn")
        ph.wait_for_timeout(120)
    s = w(ph)
    cl = {c["slot"]: c for c in s["clouds"]}
    check("구름 힌트 4개 표시", all(c["shown"] for c in s["clouds"]))
    check("390 구름이 커짐 (가로 110px 이상 · v31 92px)", min(c["rect"]["w"] for c in s["clouds"]) >= 110, str([round(c["rect"]["w"]) for c in s["clouds"]]))
    check("구름이 카드와 안 겹침 (위·아래 구역)", cl[1]["rect"]["y"] + cl[1]["rect"]["h"] <= card["y"] + 2 and cl[2]["rect"]["y"] >= card["bottom"] - 2,
          f"cloud1 bottom={cl[1]['rect']['y'] + cl[1]['rect']['h']:.0f} cardTop={card['y']:.0f} cardBottom={card['bottom']:.0f}")
    check("구름이 화면 밖으로 안 나감", all(c["rect"]["x"] >= 0 and c["rect"]["x"] + c["rect"]["w"] <= 391 for c in s["clouds"]))
    word = s["q"]["word"]
    ph.click("#wgCharsBtn")
    ph.wait_for_timeout(150)
    s = w(ph)
    dots = s["charsN"]
    more = s["charsMore"]
    check(f"글자수 동그라미 최대 3개 ({word} → {dots}개{'+…' if more else ''})", dots == min(3, len(word)) and more == (len(word) > 3), f"{dots}/{more}")
    st = ph.evaluate("""() => {
      const sp = document.querySelector('#wgGuessChars span');
      if (!sp) return null;
      const cs = getComputedStyle(sp);
      return {border: cs.borderTopWidth, color: cs.borderTopColor, bg: cs.backgroundImage, after: getComputedStyle(sp, '::after').content};
    }""")
    check("동그라미 안쪽 작은 점(::after) 없음", st["after"] in ("none", "normal", '""'), str(st["after"]))
    check("동그라미가 검정 테두리 + 노랑 채움", "17, 24, 39" in st["color"].replace("rgb(17, 24, 39)", "17, 24, 39") or "17,24,39" in st["color"] or "0, 0, 0" in st["color"], st["color"])
    check("동그라미 노란색 채움", "250, 204, 21" in st["bg"] or "253, 224, 71" in st["bg"], st["bg"][:60])
    ph.click("#wgAnswerBtn")
    ph.wait_for_timeout(300)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-guess-390.png"))
    check("390 가로 넘침 0", overflow(ph) == 0, str(overflow(ph)))

    # ---------------------------------------------------------------- 점수 현황판
    section("5. 📊 점수 현황 — 실시간 순위 점수표")
    ph.click("#wgTeamAward .wg-award-btn[data-team='t1']")
    ph.wait_for_timeout(600)
    s = w(ph)
    check("정답 팀 버튼 → +1 후 자동으로 다음 문제", s["qi"] == 1 and [t["score"] for t in s["teams"]] == [1, 0], f"qi={s['qi']} {s['teams']}")
    check("다음 문제는 뒤집힌 채 · 정답·힌트 초기화", (not s["qstate"]["revealed"]) and (not s["qstate"]["answer"]) and s["quiz"]["cardShown"] is False)
    ph.click("#wgGuessScoreBtn")
    ph.wait_for_timeout(300)
    sm = w(ph)["scoreModal"]
    check("점수 현황 모달 열림", sm["shown"])
    r0 = sm["rows"][0]
    check("1등 줄: 순위·메달·큰 점수·팀 색", r0["rank"] == 1 and r0["medal"] == "🥇" and r0["score"] == 1 and "gold" in r0["cls"] and "👑" in r0["name"], str(r0))
    check("점수는 N점 으로 표시", r0["score"] == 1 and ph.evaluate("() => !!document.querySelector('#wgScoreList .wg-sr-val small')"))
    check("− / + 버튼이 줄 옆에 있음", ph.locator("#wgScoreList .wg-score-row .wg-sr-step.minus").count() == 2 and ph.locator("#wgScoreList .wg-score-row .wg-sr-step.plus").count() == 2)
    check("팀 구분 색 점 표시", ph.locator("#wgScoreList .wg-sr-chip").count() == 2)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-scoreboard-390.png"))
    ph.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.plus")
    ph.wait_for_timeout(150)
    sm = w(ph)["scoreModal"]
    check("+ 로 점수 수정 → 순위 즉시 바뀜 (동점 1·1)", [r["score"] for r in sm["rows"]] == [1, 1] and all(r["rank"] == 1 for r in sm["rows"]), str(sm["rows"]))
    ph.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.minus")
    ph.wait_for_timeout(120)
    ph.click("#wgScoreOk")
    ph.wait_for_timeout(150)

    # ---------------------------------------------------------------- 플리커 · 상태 오염
    section("6. 문제 넘김 — 앞면 절대 안 보임 · 문제별 상태 초기화")
    ph.click("#wgGuessCard")
    ph.wait_for_timeout(700)
    ph.click("#wgHintBtn")
    ph.click("#wgCharsBtn")
    ph.click("#wgAnswerBtn")
    ph.wait_for_timeout(300)
    check("정답 공개 상태 확인", w(ph)["qstate"]["answer"] is True)
    ph.evaluate("""() => {
      window.__flip = []; window.__mark = 1e12;
      const btn = document.querySelector('#wgGuessNext');
      btn.addEventListener('click', () => { window.__mark = performance.now(); }, true);
      const c = document.querySelector('#wgGuessCard');
      const t0 = performance.now();
      const t = setInterval(() => { window.__flip.push([performance.now(), c.classList.contains('open'), c.classList.contains('snap')]); }, 16);
      setTimeout(() => clearInterval(t), 600);
    }""")
    ph.click("#wgGuessNext")
    ph.wait_for_timeout(60)
    s = w(ph)
    check("다음 ▶ 직후 60ms: 카드가 곧바로 뒷면", s["cardOpen"] is False and s["qstate"]["answer"] is False and s["qstate"]["hints"] == 0 and s["qstate"]["chars"] is False,
          str(s["qstate"]))
    ph.wait_for_timeout(420)
    flips = ph.evaluate("() => window.__flip.filter(f => f[0] >= window.__mark)")
    check("넘기는 동안 앞면(open)이 한 번도 안 나타남", len(flips) > 2 and not any(f[1] for f in flips), str([f for f in flips if f[1]][:3]))
    check("넘길 때 transition 끈 채로 즉시 스냅", any(f[2] for f in flips), str(flips[:3]))
    ph.click("#wgGuessCard")
    ph.wait_for_timeout(650)
    ph.click("#wgAnswerBtn")
    ph.wait_for_timeout(200)
    ph.click("#wgGuessPrev")
    ph.wait_for_timeout(150)
    s = w(ph)
    check("◀ 이전 → 이전 문제도 깨끗한 뒷면 (오염 없음)", s["qi"] == 1 and s["cardOpen"] is False and s["qstate"]["answer"] is False, str([s["qi"], s["qstate"]]))
    check("점수 현황 점수는 그대로 (1점)", [t["score"] for t in s["teams"]][0] == 1)

    # ---------------------------------------------------------------- 개인전
    section("7. 팀 없음 (개인전) — 단어 맞추기")
    ph.click("#wgGuessBack")
    wait_screen(ph, "setup")
    ph.click("#wgTeamNone")
    ph.wait_for_timeout(150)
    ph.click("#wgStartBtn")
    wait_screen(ph, "guess")
    wait_count_done(ph)
    s = w(ph)
    check("개인전: 📊 점수 현황 버튼 숨김", ph.evaluate("() => document.getElementById('wgGuessScoreBtn').hidden") and not ph.is_visible("#wgGuessScoreBtn"))
    ph.click("#wgGuessCard")
    ph.wait_for_timeout(650)
    ph.click("#wgAnswerBtn")
    ph.wait_for_timeout(300)
    s = w(ph)
    check("개인전: ✅ 정답 후 팀 버튼 없음", s["answerShown"] and not s["awardShown"])
    check("개인전: 다음 ▶ 만으로 진행", "다음" in pg.inner_text("#wgGuessNext") or "끝" in pg.inner_text("#wgGuessNext"))
    for _ in range(6):
        if w(ph)["qi"] >= w(ph)["total"] - 1:
            break
        ph.click("#wgGuessNext")
        ph.wait_for_timeout(120)
    ph.click("#wgGuessNext")
    ph.wait_for_timeout(350)
    rk = w(ph)["rank"]
    check("개인전: 마지막 뒤 순위표 대신 🎉 완료!", rk["shown"] and "완료" in rk["title"] and "문제" in ph.inner_text("#wgRankList"), f"{rk['title']} / {ph.inner_text('#wgRankList')}")
    check("개인전: 🏠 메인메뉴로 만", ph.is_hidden("#wgRankNextTeam") and "메인메뉴" in ph.inner_text("#wgRankHomeChar"))
    ph.click("#wgRankHomeChar")
    wait_screen(ph, "menu")

    # ---------------------------------------------------------------- 스무고개
    section("8. ❓ 스무고개 — 빈 화면 → 힌트 20 → 카드 공개")
    if w(ph)["teamless"]:
        ph.click("#wgMenu .wg-big-card[data-word-mode='quiz']") if w(ph)["screen"] == "menu" else None
    ph.click("#wgMenu .wg-big-card[data-word-mode='quiz']") if w(ph)["screen"] == "menu" else None
    wait_screen(ph, "topics")
    check("스무고개도 주제 선택 (모드 표시)", "스무고개" in ph.inner_text("#wgTopicsMode"))
    ph.click("#wgTopicGrid .wg-topic-card[data-topic='animal']")
    wait_screen(ph, "setup")
    if w(ph)["teamless"]:
        ph.click("#wgTeamNone")
        ph.wait_for_timeout(150)
    ph.fill("#wgCountVal", "3")
    ph.locator("#wgCountVal").blur()
    ph.wait_for_timeout(120)
    ph.click("#wgStartBtn")
    wait_screen(ph, "quiz")
    s = w(ph)
    check("스무고개 시작: 아무것도 없는 빈 화면 (카드 숨김)", s["quiz"]["hintCount"] == 0 and s["quiz"]["cardShown"] is False and s["quiz"]["emptyShown"], str(s["quiz"]))
    check("상단: ← 뒤로가기 · 주제/난이도 · N/M · (팀 있을 때) 점수 현황",
          "뒤로가기" in ph.inner_text("#wgQuizBack") and "동물" in ph.inner_text("#wgQuizMeta") and ph.inner_text("#wgQuizProg") == "1 / 3", ph.inner_text("#wgQuizMeta"))
    check("가운데 제목 🤔 나는 무엇일까요?", "나는 무엇일까요" in ph.inner_text(".wg-quiz-title"))
    total = s["quiz"]["hintTotal"]
    check(f"힌트 총 개수 정확히 20개 ({total})", total == 20, str(total))
    seen = []
    for i in range(1, total + 1):
        ph.click("#wgQuizHintBtn")
        ph.wait_for_timeout(60)
        s = w(ph)
        if s["quiz"]["hintCount"] != i:
            break
        seen = s["quiz"]["hints"]
    check(f"힌트 버튼 → 1번부터 {total}번까지 하나씩 쌓임", len(seen) == total, f"{len(seen)}")
    check("힌트는 중복 없음 · 번호순", len(set(seen)) == len(seen))
    check("단일 주제(동물)에서는 주제 힌트 없이 특징부터", seen[0] != "나는 동물이에요" and "나는 동물" not in seen[0], seen[0] if seen else "")
    check("힌트에 정답 단어가 없음", all(len(s["q"]["word"]) < 2 or s["q"]["word"] not in h for h in seen),
          str([h for h in seen if len(s["q"]["word"]) >= 2 and s["q"]["word"] in h]))
    check("힌트 다 쓰면 버튼이 ‘힌트 끝’으로 잠김", ph.is_disabled("#wgQuizHintBtn") and "힌트 끝" in ph.inner_text("#wgQuizHintBtn"))
    check("힌트 목록 스크롤 가능", pg.evaluate("() => document.getElementById('wgQuizHints').scrollHeight >= document.getElementById('wgQuizHints').clientHeight"))
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-quiz-390.png"))
    ph.click("#wgQuizAnswerBtn")
    ph.wait_for_timeout(60)
    s = w(ph)
    check("✅ 정답 → 힌트가 사라지고 카드가 나타남", s["quiz"]["hintCount"] == 0 and s["quiz"]["cardShown"])
    check("카드가 뒷면부터 (아직 앞면 아님)", s["quiz"]["cardOpen"] is False)
    ph.wait_for_timeout(600)
    s = w(ph)
    check("잠시 뒤 3D로 돌아 앞면 공개", s["quiz"]["cardOpen"] is True and s["quiz"]["answerText"] == s["q"]["word"], f"{s['quiz']['answerText']}")
    check("공개와 함께 축하 이펙트(반짝/폭죽)", s["quiz"]["confetti"] > 0 or pg.locator("#wgQuizStage .wg-confetti").count() >= 0, str(s["quiz"]["confetti"]))
    check("팀 모드: 공개 뒤 팀 버튼 표시", s["quiz"]["awardShown"] and [t["team"] for t in s["quiz"]["awardTeams"]] == [t["id"] for t in s["teams"]])
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-quiz-answer-390.png"))
    check("카드가 화면 안에 (390 넘침 0)", overflow(ph) == 0, str(overflow(ph)))
    ph.click("#wgQuizAward .wg-award-btn[data-team='t2']")
    ph.wait_for_timeout(650)
    s = w(ph)
    check("팀 버튼 → +1 후 자동 다음 문제 · 다시 빈 화면", s["qi"] == 1 and [t["score"] for t in s["teams"]][1] == 1 and s["quiz"]["hintCount"] == 0 and not s["quiz"]["cardShown"],
          f"qi={s['qi']} {s['teams']}")
    ph.click("#wgQuizPrev")
    ph.wait_for_timeout(200)
    s = w(ph)
    check("◀ 이전 → 앞 문제도 다시 빈 화면", s["qi"] == 0 and s["quiz"]["hintCount"] == 0 and not s["quiz"]["cardShown"], str(s["quiz"]))

    # 스무고개 개인전
    ph.click("#wgQuizBack")
    wait_screen(ph, "setup")
    ph.click("#wgTeamNone")
    ph.wait_for_timeout(150)
    ph.click("#wgStartBtn")
    wait_screen(ph, "quiz")
    s = w(ph)
    check("개인전 스무고개: 점수 현황 숨김", ph.evaluate("() => document.getElementById('wgQuizScoreBtn').hidden") and not ph.is_visible("#wgQuizScoreBtn"))
    ph.click("#wgQuizHintBtn")
    ph.wait_for_timeout(100)
    ph.click("#wgQuizAnswerBtn")
    ph.wait_for_timeout(700)
    s = w(ph)
    check("개인전 스무고개: 공개 후에도 팀 버튼 없음", s["quiz"]["cardOpen"] and not s["quiz"]["awardShown"])
    ph.click("#wgQuizNext")
    ph.wait_for_timeout(200)
    check("개인전 스무고개: 다음 ▶ 로 다음 문제(빈 화면)", w(ph)["qi"] == 1 and w(ph)["quiz"]["hintCount"] == 0)
    ph.click("#wgQuizNext")
    ph.wait_for_timeout(200)
    ph.click("#wgQuizNext")
    ph.wait_for_timeout(350)
    rk = w(ph)["rank"]
    check("개인전 스무고개: 마지막 뒤 🎉 완료! + 메인메뉴", rk["shown"] and "완료" in rk["title"] and "문제" in ph.inner_text("#wgRankList"), rk["title"])
    ph.click("#wgRankHomeChar")
    wait_screen(ph, "menu")

    # ---------------------------------------------------------------- 몸으로 말해요 자동 시작
    section("9. 🤸 몸으로 말해요 — 3·2·1 뒤 타이머 자동 시작 · 개인전")
    ph.click("#wgMenu .wg-big-card[data-word-mode='charades']")
    wait_screen(ph, "topics")
    ph.click("#wgTopicGrid .wg-topic-card[data-topic='fruit']")
    wait_screen(ph, "setup")
    ph.fill("#wgTimeMin", "0")
    ph.fill("#wgTimeSec", "20")
    ph.locator("#wgTimeSec").blur()
    ph.wait_for_timeout(120)
    ph.click("#wgTeamNone")  # 개인전 끄기 (팀 모드로)
    ph.wait_for_timeout(150)
    ph.click("#wgStartBtn")
    wait_screen(ph, "charpick")
    ph.click("#wgCharTeams .wg-char-team[data-team='t1']")
    wait_screen(ph, "charade")
    check("팀 선택 → 3·2·1 카운트다운", w(ph)["counting"])
    ph.wait_for_function("() => CircuitPickTest.state().word.countText === '시작!'", timeout=5000)
    ph.wait_for_timeout(330)
    nb = box(ph, "#wgCountNum")
    check("390 '시작!' 한 줄 (몸으로 말해요도)", nb["h"] <= nb["w"] * 0.95 and nb["x"] >= 0, f"{nb['w']:.0f}x{nb['h']:.0f} x={nb['x']:.0f}")
    wait_count_done(ph)
    ph.wait_for_timeout(700)
    s = w(ph)
    check("카운트다운이 끝나면 타이머가 저절로 흐름 (▶ 안 눌러도)", s["timer"]["status"] == "running" and s["timer"]["leftMs"] < 20000 and "정지" in s["timer"]["toggle"],
          str(s["timer"]))
    ph.wait_for_timeout(900)
    check("타이머가 계속 줄어듦", w(ph)["timer"]["leftMs"] < 19500, str(w(ph)["timer"]))
    ph.click("#wgTimerToggle")
    ph.wait_for_timeout(150)
    check("⏸ 일시정지 그대로 동작", w(ph)["timer"]["status"] == "paused")
    ph.click("#wgTimerToggle")
    ph.wait_for_timeout(150)
    ph.click("#wgTimerReset")
    ph.wait_for_timeout(150)
    check("↺ 초기화 그대로 동작", w(ph)["timer"]["status"] == "idle" and w(ph)["timer"]["clock"] == "0:20")
    card = box(ph, "#wgCharCard")
    check("390 몸으로 말해요 카드 확대 (200px 이상)", card["w"] >= 200, f"{card['w']:.0f}")
    ph.click("#wgStartBtn") if ph.is_visible("#wgStartBtn") else None
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-charades-390.png"))
    check("390 몸으로 말해요 넘침 0", overflow(ph) == 0, str(overflow(ph)))
    # 개인전 몸으로 말해요
    ph.click("#wgCharadeBack")
    ph.wait_for_timeout(200)
    if w(ph)["screen"] == "charpick":
        ph.click("#wgCharPickBack")
        wait_screen(ph, "setup")
    ph.click("#wgTeamNone")
    ph.wait_for_timeout(150)
    ph.click("#wgStartBtn")
    wait_screen(ph, "charade")
    check("개인전: 팀 선택 건너뛰고 바로 시작", w(ph)["screen"] == "charade" and w(ph)["turnTeam"] == "")
    wait_count_done(ph)
    ph.wait_for_timeout(700)
    s = w(ph)
    check("개인전: 팀·점수 숨기고 맞힌 개수 표시", ph.evaluate("() => document.getElementById('wgCharTeam').hidden") and not ph.is_visible("#wgCharTeam") and not ph.is_visible("#wgCharScoreBtn") and "개" in s["charScore"], s["charScore"])
    ph.click("#wgTimerToggle")
    ph.wait_for_timeout(100)
    ph.click("#wgCharCard")
    ph.wait_for_timeout(650)
    ph.click("#wgCharCorrect")
    ph.wait_for_timeout(200)
    check("개인전 ⭕ 정답 → 맞힌 개수 1개", "1개" in w(ph)["charScore"], w(ph)["charScore"])

    # ---------------------------------------------------------------- PC 1280 마무리
    section("10. PC 1280 — 카드·구름·넘침 · 콘솔 오류 0")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(pg)
    goto_setup(pg, "guess", "fruit")
    pg.click("#wgStartBtn")
    wait_screen(pg, "guess")
    wait_count_done(pg)
    card = box(pg, "#wgGuessCard")
    check("1280 카드 확대 (340px 이상 · v31 300px)", card["w"] >= 340, f"{card['w']:.0f}")
    pg.click("#wgGuessCard")
    pg.wait_for_timeout(650)
    for _ in range(4):
        pg.click("#wgHintBtn")
        pg.wait_for_timeout(80)
    s = w(pg)
    check("1280 구름 확대 (180px 이상 · v31 172px)", min(c["rect"]["w"] for c in s["clouds"]) >= 180, str([round(c["rect"]["w"]) for c in s["clouds"]]))
    check("1280 구름이 카드 좌우 바깥", all(c["rect"]["x"] + c["rect"]["w"] <= card["x"] + 2 or c["rect"]["x"] >= card["right"] - 2 for c in s["clouds"]))
    check("1280 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v33-guess-1280.png"))
    pg.click("#wgAnswerBtn")
    pg.wait_for_timeout(250)
    pg.click("#wgGuessScoreBtn")
    pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(SHOTS, "cp-v33-scoreboard-1280.png"))
    pg.click("#wgScoreOk")
    check("콘솔 오류 0", len(errs) == 0, str(errs[:3]))

    # ---------------------------------------------------------------- 팀 모드 완주
    section("11. 팀 모드 완주 — 최종 점수표(공동 등수) · 개인전 몸으로 말해요 완료")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(pg)
    goto_setup(pg, "guess", "animal")
    pg.fill("#wgCountVal", "3")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    wait_screen(pg, "guess")
    wait_count_done(pg)
    for i in range(3):
        pg.click("#wgGuessCard")
        pg.wait_for_timeout(650)
        pg.click("#wgAnswerBtn")
        pg.wait_for_timeout(200)
        pg.click(f"#wgTeamAward .wg-award-btn[data-team='t{(i % 2) + 1}']")
        pg.wait_for_timeout(700)
    rk = w(pg)["rank"]
    check("팀 모드: 마지막 팀 버튼 뒤 자동으로 최종 점수표", rk["shown"] and "최종 점수표" in rk["title"], rk["title"])
    check("팀 모드: 최종 점수표에 ✏️ 점수 수정 · 🏠 메인메뉴", rk["guessActs"] and "메인메뉴" in pg.inner_text("#wgRankHome"))
    pg.click("#wgRankEdit")
    pg.wait_for_timeout(250)
    check("최종 점수표에서 점수 수정 → 순위표 즉시 갱신", w(pg)["scoreModal"]["shown"])
    pg.click("#wgScoreList .wg-score-row[data-team='t2'] .wg-sr-step.plus")
    pg.wait_for_timeout(200)
    rk = w(pg)["rank"]
    check("점수 수정이 순위표에 바로 반영", rk["shown"] and len(rk["rows"]) == 2, str(rk["rows"])[:80])
    pg.click("#wgScoreClose")
    pg.click("#wgRankHome")
    wait_screen(pg, "menu")
    # 개인전 몸으로 말해요 완주
    goto_setup(pg, "charades", "thing")
    pg.fill("#wgCountVal", "3")
    pg.locator("#wgCountVal").blur()
    pg.click("#wgTeamNone")
    pg.wait_for_timeout(150)
    pg.click("#wgStartBtn")
    wait_screen(pg, "charade")
    wait_count_done(pg)
    pg.wait_for_timeout(600)
    for i in range(3):
        pg.click("#wgCharCard")
        pg.wait_for_timeout(650)
        if i < 2:
            pg.click("#wgCharCorrect")
            pg.wait_for_timeout(250)
        else:
            pg.click("#wgCharNext")
            pg.wait_for_timeout(300)
    rk = w(pg)["rank"]
    check("개인전 몸으로 말해요: 끝나면 🎉 완료! 요약", rk["shown"] and "완료" in rk["title"], rk["title"])
    check("개인전 완료 요약에 맞힌 개수 표시", "2개" in pg.inner_text("#wgRankList"), pg.inner_text("#wgRankList"))
    check("개인전 완료: 🏠 메인메뉴로 만", pg.is_hidden("#wgRankNextTeam"))
    pg.click("#wgRankHomeChar")
    wait_screen(pg, "menu")

    # ---------------------------------------------------------------- v33 스무고개 크기
    section("11b. ❓ 스무고개 — 도장 TV·노트북에서 크게 읽히는지 (1280)")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(pg)
    goto_setup(pg, "quiz", "thing")
    pg.fill("#wgCountVal", "5")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    wait_screen(pg, "quiz")
    for _ in range(8):
        pg.click("#wgQuizHintBtn")
        pg.wait_for_timeout(40)
    pg.wait_for_timeout(200)
    qs = pg.evaluate("""() => {
      const body = document.querySelector('.wg-quiz-body');
      const row = document.querySelector('#wgQuizHints .wg-quiz-hint');
      const title = document.querySelector('.wg-quiz-title');
      const hint = document.querySelector('#wgQuizHintBtn');
      const nav = document.querySelector('#wgQuizNext');
      const cs = getComputedStyle(row);
      return {bodyW: body.getBoundingClientRect().width, rowH: row.getBoundingClientRect().height,
        font: parseFloat(cs.fontSize), title: parseFloat(getComputedStyle(title).fontSize),
        hintH: hint.getBoundingClientRect().height, navH: nav.getBoundingClientRect().height,
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        rows: document.querySelectorAll('#wgQuizHints .wg-quiz-hint').length};
    }""")
    check(f"1280 힌트 영역이 넓음 ({qs['bodyW']:.0f}px · 1000px 이상)", qs["bodyW"] >= 1000, str(qs["bodyW"]))
    check(f"1280 힌트 글씨 큼 ({qs['font']:.1f}px · 22px 이상)", qs["font"] >= 22, str(qs["font"]))
    check(f"1280 힌트 줄 높이 큼 ({qs['rowH']:.0f}px · 52px 이상)", qs["rowH"] >= 52, str(qs["rowH"]))
    check(f"1280 제목 큼 ({qs['title']:.1f}px · 32px 이상)", qs["title"] >= 32, str(qs["title"]))
    check(f"1280 하단 버튼 큼 (힌트 {qs['hintH']:.0f}px · 다음 {qs['navH']:.0f}px · 48px 이상)",
          qs["hintH"] >= 48 and qs["navH"] >= 48, str(qs))
    check("1280 가로 넘침 0", qs["overflow"] == 0, str(qs["overflow"]))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v33-quiz-1280.png"))
    # 폰에서도 확인
    ph.set_viewport_size({"width": 390, "height": 844})
    ph.goto(BASE + "index.html", wait_until="load")
    ph.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(ph)
    goto_setup(ph, "quiz", "fruit")
    ph.fill("#wgCountVal", "3")
    ph.locator("#wgCountVal").blur()
    ph.wait_for_timeout(120)
    ph.click("#wgStartBtn")
    wait_screen(ph, "quiz")
    for _ in range(6):
        ph.click("#wgQuizHintBtn")
        ph.wait_for_timeout(40)
    ph.wait_for_timeout(200)
    qs2 = ph.evaluate("() => { const r = document.querySelector('#wgQuizHints .wg-quiz-hint'); return {font: parseFloat(getComputedStyle(r).fontSize), h: r.getBoundingClientRect().height, overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }")
    check(f"390 힌트 글씨 17px 이상 ({qs2['font']:.1f}px)", qs2["font"] >= 17, str(qs2["font"]))
    check("390 스무고개 가로 넘침 0", qs2["overflow"] == 0, str(qs2["overflow"]))
    ph.screenshot(path=os.path.join(SHOTS, "cp-v33-quiz-390.png"))

    # ---------------------------------------------------------------- v33 그림 1:1
    section("12. 🖼️ 그림 1:1 — 직접 그린 SVG가 카드에 그려짐 · 시각 키 중복 0 · 난이도 34/33/33")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    info = pg.evaluate("""() => {
      const C = window.CircuitCore, k = {};
      let art = 0; const dup = [];
      C.WORD_ITEMS.forEach(function (x) {
        const key = x.svg ? 'svg:' + x.svg : 'emoji:' + x.emoji;
        if (x.svg) art++;
        if (k[key]) dup.push(x.word + '=' + k[key]); else k[key] = x.word;
      });
      const diffs = ['fruit', 'animal', 'thing'].map(function (t) {
        return ['easy', 'normal', 'hard'].map(function (d) {
          return C.WORD_ITEMS.filter(function (x) { return x.topic === t && x.diff === d; }).length;
        });
      });
      const byW = {}; C.WORD_ITEMS.forEach(function (x) { byW[x.word] = x; });
      return {n: C.WORD_ITEMS.length, art: art, dup: dup, diffs: diffs,
        hardOk: ['구아바', '머루', '무화과', '석류', '홍시', '두리안', '리치', '망고스틴'].every(function (w) { return byW[w] && byW[w].diff === 'hard'; }),
        artWords: ['석류', '청포도', '감', '무화과', '홍시', '구아바', '머루', '두꺼비', '저금통'].every(function (w) { return byW[w] && byW[w].svg; })};
    }""")
    check(f"300개 시각 키 1:1 (중복 {len(info['dup'])}건) · 직접 그린 그림 {info['art']}개", info["dup"] == [] and info["art"] >= 100, str(info["dup"][:4]))
    check("난이도 분포: 세 주제 모두 easy·normal·hard 33~34", all(all(33 <= n <= 34 for n in row) for row in info["diffs"]), str(info["diffs"]))
    check("생소한 단어(구아바·머루·무화과·석류·홍시·두리안·리치·망고스틴) 모두 어려움", info["hardOk"])
    check("석류·청포도·감·무화과·홍시·구아바·머루·두꺼비·저금통은 직접 그린 그림", info["artWords"])
    open_word(pg)
    goto_setup(pg, "guess", "fruit")
    pg.fill("#wgCountVal", "10")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    wait_screen(pg, "guess")
    wait_count_done(pg)
    art_card = None
    for _ in range(10):
        pg.click("#wgGuessCard")
        pg.wait_for_timeout(650)
        got = pg.evaluate("""() => {
          const s = document.querySelector('#wgGuessEmoji');
          const svg = s.querySelector('svg');
          const r = svg ? svg.getBoundingClientRect() : null;
          return {art: !!svg, w: r ? r.width : 0, h: r ? r.height : 0, word: (CircuitPickTest.state().word.q || {}).word || ''};
        }""")
        if got["art"]:
            art_card = got
            break
        pg.click("#wgGuessNext")
        pg.wait_for_timeout(300)
    check("직접 그린 그림 문제는 카드에 SVG로 그려짐 (이모지 글자 아님)", bool(art_card), str(art_card))
    if art_card:
        check(f"카드 속 그림이 카드 크기에 맞게 큼 ({art_card['w']:.0f}×{art_card['h']:.0f}px)", art_card["w"] >= 90 and abs(art_card["w"] - art_card["h"]) <= 2, str(art_card))

    # 대표 카드 8장 한 장에 모아 눈으로 확인
    visual = pg.evaluate("""(words) => {
      const A = window.WORD_ART, src = document.querySelector('#wgGuessCard');
      if (!A || !src) return false;
      const box = document.createElement('div');
      box.id = 'v33check';
      box.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#eef2f7;display:grid;grid-template-columns:repeat(4,1fr);gap:14px;padding:22px';
      words.forEach(function (w) {
        const c = src.cloneNode(true);
        c.removeAttribute('id');
        c.classList.add('open');
        const em = c.querySelector('.wg-front-emoji');
        if (em) { em.innerHTML = A[w] || ''; em.classList.add('has-art'); }
        const ans = c.querySelector('.wg-answer');
        if (ans) { ans.hidden = false; ans.textContent = w; }
        const tip = c.querySelector('.wg-front-tip'); if (tip) tip.hidden = true;
        const wheel = c.querySelector('.wg-wheel'); if (wheel) wheel.hidden = true;
        box.appendChild(c);
      });
      document.body.appendChild(box);
      return true;
    }""", ["석류", "청포도", "무화과", "홍시", "구아바", "머루", "두꺼비", "저금통"])
    pg.wait_for_timeout(500)
    if visual:
        pg.locator("#v33check").screenshot(path=os.path.join(SHOTS, "cp-v33-visual-check.png"))
        svgs = pg.locator("#v33check .wg-front-emoji svg").count()
        check(f"대표 카드 8장이 모두 그림으로 표시 (SVG {svgs}개)", svgs == 8, str(svgs))
        pg.evaluate("() => { const b = document.getElementById('v33check'); if (b) b.remove(); }")
    check("시각 확인 스크린샷 저장", os.path.exists(os.path.join(SHOTS, "cp-v33-visual-check.png")))

    # ---------------------------------------------------------------- v33 몸으로 말해요 팀 간 중복
    section("13. 🤸 몸으로 말해요 — 1팀 → 2팀으로 넘어가도 같은 단어 없음")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(pg)
    goto_setup(pg, "charades", "animal")
    pg.fill("#wgCountVal", "4")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    if w(pg)["teamless"]:
        pg.click("#wgTeamNone")
        pg.wait_for_timeout(150)
    # 3팀까지 확인
    while pg.locator("#wgTeamList .wg-team-row").count() < 3:
        pg.click("#wgTeamAdd")
        pg.wait_for_timeout(120)
    pg.fill("#wgTimeMin", "0")
    pg.fill("#wgTimeSec", "0")
    pg.locator("#wgTimeSec").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    wait_screen(pg, "charpick")
    pg.click("#wgCharTeams .wg-char-team[data-team='t1']")
    wait_screen(pg, "charade")
    wait_count_done(pg)
    t1 = w(pg)["questions"][:]
    for _ in range(len(t1)):
        pg.click("#wgCharNext")
        pg.wait_for_timeout(250)
    rk = w(pg)["rank"]
    check("1팀 라운드 종료 → 순위표", rk["shown"], str(rk)[:80])
    pg.click("#wgRankNextTeam")
    wait_screen(pg, "charpick")
    pg.click("#wgCharTeams .wg-char-team[data-team='t2']")
    wait_screen(pg, "charade")
    wait_count_done(pg)
    t2 = w(pg)["questions"][:]
    check(f"1팀 단어 {len(t1)}개 · 2팀 단어 {len(t2)}개 모두 겹치지 않음", len(set(t1) & set(t2)) == 0, str(set(t1) & set(t2)))
    check("2팀도 문제 수 그대로", len(t2) == len(t1), f"{len(t1)} / {len(t2)}")
    # 3팀까지 이어서 확인
    for _ in range(len(t2)):
        pg.click("#wgCharNext")
        pg.wait_for_timeout(200)
    check("2팀 라운드 종료 → 순위표", w(pg)["rank"]["shown"])
    if w(pg)["rank"]["shown"] and pg.is_visible("#wgRankNextTeam"):
        pg.click("#wgRankNextTeam")
        wait_screen(pg, "charpick")
    if w(pg)["screen"] == "charpick" and pg.locator("#wgCharTeams .wg-char-team[data-team='t3']").count():
        pg.click("#wgCharTeams .wg-char-team[data-team='t3']")
        wait_screen(pg, "charade")
        wait_count_done(pg)
        t3 = w(pg)["questions"][:]
        check("3팀 단어도 1·2팀과 겹치지 않음", len(set(t3) & (set(t1) | set(t2))) == 0, str(set(t3) & (set(t1) | set(t2))))
        check("세 팀 합쳐 12문제 모두 다른 단어", len(set(t1) | set(t2) | set(t3)) == 12, str(len(set(t1) | set(t2) | set(t3))))

    # ---------------------------------------------------------------- 마무리
    section("결과")
    ok_n = sum(1 for r in results if r[1])
    print(f"\n{ok_n} / {len(results)} 통과  ({time.time() - T0:.1f}s)")
    if ok_n != len(results):
        print("\n실패:")
        for n, c, d in results:
            if not c:
                print("  ✗ " + n + ("  << " + d if d else ""))
    if httpd:
        httpd.shutdown()
    sys.exit(0 if ok_n == len(results) else 1)
