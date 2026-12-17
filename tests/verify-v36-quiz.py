#!/usr/bin/env python3
"""
CIRCUIT PICK v36 · 📽️ 스무고개 빔프로젝터 글씨 대폭 확대 + 효과음 볼륨 상향
================================================================================
1) 버전: Patch 1.0.36 · sw.js circuitpick-v36 · 스크립트 ?v=36 · 단어 그림 300장 프리캐시 유지
2) 단위 테스트(773) 전부 통과 · 효과음 마스터 게인 1.45 + 리미터(DynamicsCompressor)
3) 1280×720: 힌트 글씨 28px 이상 · 제목 32px 이상 · 힌트 폭 1200px 이상 · 줄 높이 60px 이상 · 넘침 0
4) 1920×1080: 힌트 글씨 36px 이상 · 제목 44px 이상 · 넘침 0
5) 390×844(폰): 기존 크기 유지(17~22px) · 넘침 0
6) 힌트 20개: 새 힌트가 나오면 맨 아래(최신)로 부드럽게 스크롤 · 긴 힌트 2줄 이내 · 넘침 0
7) 효과음: 마스터 리미터 경유 · 콘솔 오류 0 (단어 게임 소리 전부 재생)
8) 스크린샷: downloads/cp-v36-quiz-projector-1280.png · cp-v36-quiz-projector-1920.png ·
   cp-v36-quiz-phone-390.png · cp-v36-quiz-answer-1280.png

실행:
  python3 tests/verify-v36-quiz.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v36-quiz.py https://.../    # 라이브
"""
import functools, http.server, json, mimetypes, os, re, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
from PIL import Image

mimetypes.add_type("image/webp", ".webp")

PORT = 8871
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
TAG = "live" if LIVE else "local"
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)

results = []
T0 = time.time()


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


def section(t):
    print(f"\n[{time.time() - T0:5.1f}s] " + "=" * 74 + "\n" + t + "\n" + "=" * 74)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


httpd = None
if not LIVE:
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


# --------------------------------------------------------------------------- 도우미
def wait_ready(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=15000)


def wait_word_screen(pg, name, timeout=9000):
    pg.wait_for_function("(n) => CircuitPickTest.state().word.screen === n", arg=name, timeout=timeout)


def open_quiz(pg, topic="fruit", count="10", diff=None):
    wait_ready(pg)
    if not pg.is_visible("#hubCards .hub-card[data-mode='dice']"):
        pg.goto(BASE + "index.html", wait_until="load")
        wait_ready(pg)
    pg.evaluate("() => localStorage.clear()")
    pg.click("#hubCards .hub-card[data-mode='dice']")
    pg.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=9000)
    pg.click("#toolsTabs .tool-tab[data-tool='word']")
    wait_word_screen(pg, "menu")
    pg.wait_for_timeout(140)
    pg.click("#wgMenu .wg-big-card[data-word-mode='quiz']")
    wait_word_screen(pg, "topics")
    pg.click(f"#wgTopicGrid .wg-topic-card[data-topic='{topic}']")
    wait_word_screen(pg, "setup")
    if diff:
        pg.click(f"#wgDiffChips button[data-diff='{diff}']")
        pg.wait_for_timeout(80)
    pg.fill("#wgCountVal", count)
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    wait_word_screen(pg, "quiz")
    pg.wait_for_timeout(120)


def add_hints(pg, n, pause=70):
    for _ in range(n):
        if pg.get_attribute("#wgQuizHintBtn", "disabled") is not None:
            break
        pg.click("#wgQuizHintBtn")
        pg.wait_for_timeout(pause)
    pg.wait_for_timeout(450)


MEASURE = """() => {
  const body = document.querySelector('.wg-quiz-body');
  const rows = Array.from(document.querySelectorAll('#wgQuizHints .wg-quiz-hint'));
  const box = document.querySelector('#wgQuizHints');
  const title = document.querySelector('.wg-quiz-title');
  const hintBtn = document.querySelector('#wgQuizHintBtn');
  const answerBtn = document.querySelector('#wgQuizAnswerBtn');
  const prevBtn = document.querySelector('#wgQuizPrev');
  const nextBtn = document.querySelector('#wgQuizNext');
  const d = document.documentElement;
  const r0 = rows[0];
  const cs = r0 ? getComputedStyle(r0) : null;
  const perRow = rows.map(r => {
    const s = getComputedStyle(r);
    const inner = r.getBoundingClientRect().height - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom) - parseFloat(s.borderTopWidth) * 2;
    return {h: Math.round(r.getBoundingClientRect().height), lines: Math.max(1, Math.round(inner / parseFloat(s.lineHeight))),
            text: r.textContent.trim().slice(0, 40)};
  });
  return {
    bodyW: body ? body.getBoundingClientRect().width : 0,
    boxW: box ? box.getBoundingClientRect().width : 0,
    boxH: box ? box.getBoundingClientRect().height : 0,
    scrollH: box ? box.scrollHeight : 0,
    clientH: box ? box.clientHeight : 0,
    scrollTop: box ? box.scrollTop : 0,
    font: cs ? parseFloat(cs.fontSize) : 0,
    weight: cs ? cs.fontWeight : '',
    lineH: cs ? parseFloat(cs.lineHeight) : 0,
    title: title ? parseFloat(getComputedStyle(title).fontSize) : 0,
    hintBtnH: hintBtn ? hintBtn.getBoundingClientRect().height : 0,
    hintBtnF: hintBtn ? parseFloat(getComputedStyle(hintBtn).fontSize) : 0,
    answerBtnH: answerBtn ? answerBtn.getBoundingClientRect().height : 0,
    prevH: prevBtn ? prevBtn.getBoundingClientRect().height : 0,
    nextH: nextBtn ? nextBtn.getBoundingClientRect().height : 0,
    nextF: nextBtn ? parseFloat(getComputedStyle(nextBtn).fontSize) : 0,
    rows: rows.length,
    perRow: perRow,
    overflow: Math.max(d.scrollWidth - d.clientWidth, document.body.scrollWidth - document.body.clientWidth),
    fitsBox: box ? (box.scrollHeight - box.clientHeight) : 0,
    lastText: rows.length ? rows[rows.length - 1].textContent.replace(/^\\s*\\d+\\.\\s*/, '').trim() : ''
  };
}"""


with sync_playwright() as p:
    browser = p.chromium.launch()

    # ------------------------------------------------------------------ 1. 파일·버전
    section("1. 버전 · 파일 (Patch 1.0.45 / circuitpick-v45 / ?v=45 / 그림 300장)")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    swtxt = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    sfxtxt = open(os.path.join(ROOT, "js", "sfx.js"), encoding="utf-8").read()
    apptxt = open(os.path.join(ROOT, "js", "app.js"), encoding="utf-8").read()

    check("index.html: Patch 1.0.45 배지", "Patch 1.0.45" in idx)
    check("index.html: 스크립트 ?v=45 (word-art → core → sfx → app)",
          all(f"js/{n}.js?v=45" in idx for n in ("word-art", "core", "sfx", "app"))
          and idx.index("js/sfx.js?v=45") < idx.index("js/app.js?v=45"))
    check("sw.js: CACHE = circuitpick-v45", "circuitpick-v45" in swtxt and "circuitpick-v44" not in swtxt)
    check("sw.js: 프리캐시도 ?v=45 (sfx 포함)",
          all(f"'./js/{n}.js?v=45'" in swtxt for n in ("word-art", "core", "sfx", "app")))
    art = re.findall(r"'\./assets/word-art/([^']+)\.webp'", swtxt)
    check(f"sw.js: 단어 그림 300장 프리캐시 유지 ({len(art)}장)", len(art) == 300, str(len(art)))
    check("sw.js: 300장 파일이 실제로 있음 (0바이트 아님)",
          all(os.path.getsize(os.path.join(ROOT, "assets", "word-art", k + ".webp")) > 500 for k in art))
    check("index.html: 스무고개 힌트 확대 미디어쿼리 (@media min-width:768px)",
          re.search(r"@media \(min-width:768px\)\{\s*\.wg-quiz-body\{max-width:min\(1240px, 95vw\)\}", idx) is not None)

    # ------------------------------------------------------------------ 2. 단위 테스트
    section("2. 📝 단위 테스트 (효과음 게인·리미터 포함)")
    ctxb = browser.new_context()
    upg = ctxb.new_page()
    uerrs = []
    upg.on("console", lambda m: uerrs.append(m.text) if m.type == "error" else None)
    upg.goto(BASE + "tests/index.html", wait_until="load")
    upg.wait_for_function("() => window.__testResults", timeout=20000)
    tr = upg.evaluate("() => window.__testResults")
    check(f"단위 테스트 전부 통과 ({tr['total'] - tr['failed']} / {tr['total']})", tr["failed"] == 0, f"실패 {tr['failed']}")
    check("단위 테스트 773개 이상 (v36 효과음 12개 추가)", tr["total"] >= 773, str(tr["total"]))
    v36 = [r for r in tr["results"] if r["name"].startswith("v36 효과음")]
    check(f"v36 효과음 단위 테스트 {len(v36)}개 통과", len(v36) >= 12 and all(r["pass"] for r in v36), str(len(v36)))
    check("단위 테스트 페이지 콘솔 오류 0", not uerrs, str(uerrs[:2]))
    unit = {r["name"]: r["pass"] for r in tr["results"]}

    # ------------------------------------------------------------------ 3. 효과음 (실제 그래프)
    section("3. 🔊 효과음 볼륨 — 마스터 게인·리미터가 실제로 붙는지")
    info = upg.evaluate("""() => { Sfx.unlock(); return Sfx.masterInfo(); }""")
    check(f"마스터 게인 {info['gain']} (0.85 → 1.45 이상)", info["gain"] >= 1.4, json.dumps(info))
    check("마스터 리미터(DynamicsCompressor) 경유", info["limiter"] is True, json.dumps(info))
    check(f"리미터 문턱 {info['threshold']}dB · 비율 {info['ratio']}:1", info["threshold"] <= 0 and info["ratio"] >= 10, json.dumps(info))
    gaincheck = upg.evaluate("""() => {
      /* 단어 게임 소리 함수가 전부 호출되고, 마스터 게인이 그대로인지 */
      Sfx.tap(); Sfx.wordFlip(); Sfx.wordHint(); Sfx.wordReveal();
      Sfx.wordCorrect(); Sfx.wordUrgent(); Sfx.wordAlarm(); Sfx.wordEnd();
      Sfx.beep(); Sfx.countdown();
      return Sfx.masterInfo();
    }""")
    check("단어 게임 소리 10종 재생해도 마스터 게인·리미터 유지",
          gaincheck["gain"] >= 1.4 and gaincheck["limiter"], json.dumps(gaincheck))
    check("효과음 재생 중 콘솔 오류 0", not uerrs, str(uerrs[:2]))
    ctxb.close()

    # ------------------------------------------------------------------ 4. 1280×720 (노트북·프로젝터)
    section("4. 📽️ 1280×720 — 힌트 글씨·폭·줄 높이 실측")
    pg = browser.new_page(viewport={"width": 1280, "height": 720})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    open_quiz(pg, "fruit", "10")
    add_hints(pg, 8)
    m = pg.evaluate(MEASURE)
    check(f"힌트 글씨 {m['font']:.1f}px (28px 이상 · 이전 20.5px)", m["font"] >= 28, f"{m['font']:.2f}")
    check(f"힌트 글씨 굵기 {m['weight']} (800)", m["weight"] == "800", m["weight"])
    check(f"힌트 폭 {m['bodyW']:.0f}px (1200px 이상 · 이전 1060px)", m["bodyW"] >= 1200, f"{m['bodyW']:.1f}")
    check(f"한 줄 높이 {m['lineH']:.1f}px · 줄 간격 {m['perRow'][0]['h']}px (60px 이상)",
          m["perRow"][0]["h"] >= 60, str(m["perRow"][0]))
    check(f"제목 {m['title']:.1f}px (32px 이상)", m["title"] >= 32, f"{m['title']:.1f}")
    check(f"하단 버튼 큼 (힌트 {m['hintBtnH']:.0f}px · 정답 {m['answerBtnH']:.0f}px · 50px 이상)",
          m["hintBtnH"] >= 50 and m["answerBtnH"] >= 50, f"{m['hintBtnH']:.0f}/{m['answerBtnH']:.0f}")
    check(f"이전·다음 버튼 큼 ({m['prevH']:.0f}/{m['nextH']:.0f}px · 글씨 {m['nextF']:.1f}px)",
          m["prevH"] >= 52 and m["nextH"] >= 52 and m["nextF"] >= 21, f"{m['prevH']:.0f}/{m['nextH']:.0f}/{m['nextF']:.1f}")
    check(f"힌트 {m['rows']}개 모두 2줄 이내",
          all(r["lines"] <= 2 for r in m["perRow"]), str([r["lines"] for r in m["perRow"]]))
    check("1280 가로 넘침 0", m["overflow"] == 0, str(m["overflow"]))
    check("최신 힌트가 맨 아래에 보임", m["scrollH"] - m["clientH"] - m["scrollTop"] <= 2,
          f"scrollTop={m['scrollTop']:.0f} / max={m['scrollH'] - m['clientH']}")
    pg.screenshot(path=os.path.join(SHOTS, "cp-v36-quiz-projector-1280.png"))

    # 부드러운 스크롤 (한 번 더 눌러 중간 위치를 샘플)
    before = pg.evaluate("() => { const b = document.querySelector('#wgQuizHints'); b.scrollTop = 0; return b.scrollHeight; }")
    pg.wait_for_timeout(120)
    pg.click("#wgQuizHintBtn")
    pg.wait_for_timeout(90)
    mid = pg.evaluate("() => document.querySelector('#wgQuizHints').scrollTop")
    pg.wait_for_timeout(700)
    end = pg.evaluate("""() => { const b = document.querySelector('#wgQuizHints');
        return {top: b.scrollTop, max: b.scrollHeight - b.clientHeight, rows: b.querySelectorAll('.wg-quiz-hint').length}; }""")
    check(f"새 힌트 → 맨 아래로 스크롤 (최종 {end['top']:.0f}/{end['max']:.0f})",
          abs(end["max"] - end["top"]) <= 2, json.dumps(end))
    check(f"스크롤이 한 번에 튀지 않고 부드럽게 이동 (90ms에 {mid:.0f}px)", 0 < mid < end["max"] or end["max"] == 0,
          f"mid={mid} max={end['max']}")

    # 정답 공개도 그대로
    pg.click("#wgQuizAnswerBtn")
    pg.wait_for_timeout(700)
    ans = pg.evaluate("""() => { const box = document.querySelector('.wg-quiz-body');
      const card = document.querySelector('#wgQuizCard');
      return {hintsHidden: document.querySelector('#wgQuizHints').hidden,
              cardShown: card ? !card.hidden : false,
              open: card ? card.classList.contains('open') : false,
              answer: (document.querySelector('#wgQuizAnswer')||{}).textContent || '',
              overflow: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, 0)}; }""")
    check("정답 공개: 힌트 숨김 + 카드 앞면 공개", ans["hintsHidden"] and ans["cardShown"] and ans["open"] and ans["answer"],
          json.dumps(ans, ensure_ascii=False))
    check("정답 화면 가로 넘침 0", ans["overflow"] == 0, str(ans["overflow"]))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v36-quiz-answer-1280.png"))
    check("1280 콘솔 오류 0", not errs, str(errs[:2]))
    pg.close()

    # ------------------------------------------------------------------ 5. 1920×1080 (빔프로젝터·TV)
    section("5. 📽️ 1920×1080 — 더 큰 화면에서 36px 이상")
    pg = browser.new_page(viewport={"width": 1920, "height": 1080})
    errs2 = []
    pg.on("console", lambda m: errs2.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs2.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    open_quiz(pg, "animal", "10")
    add_hints(pg, 10)
    m2 = pg.evaluate(MEASURE)
    check(f"힌트 글씨 {m2['font']:.1f}px (36px 이상)", m2["font"] >= 36, f"{m2['font']:.2f}")
    check(f"힌트 폭 {m2['bodyW']:.0f}px (1240px 상한 유지 · 넘침 없음)", 1200 <= m2["bodyW"] <= 1250, f"{m2['bodyW']:.1f}")
    check(f"제목 {m2['title']:.1f}px (44px 이상)", m2["title"] >= 44, f"{m2['title']:.1f}")
    check(f"줄 높이 {m2['perRow'][0]['h']}px (80px 이상)", m2["perRow"][0]["h"] >= 80, str(m2["perRow"][0]))
    check("1920 가로 넘침 0", m2["overflow"] == 0, str(m2["overflow"]))
    check("1920 최신 힌트가 맨 아래에 보임", m2["scrollH"] - m2["clientH"] - m2["scrollTop"] <= 2,
          f"{m2['scrollTop']:.0f}/{m2['scrollH'] - m2['clientH']}")
    pg.screenshot(path=os.path.join(SHOTS, "cp-v36-quiz-projector-1920.png"))
    check("1920 콘솔 오류 0", not errs2, str(errs2[:2]))
    pg.close()

    # ------------------------------------------------------------------ 6. 폰 390×844
    section("6. 📱 390×844 — 폰은 기존 깔끔한 크기 그대로 · 넘침 0")
    ph = browser.new_page(viewport={"width": 390, "height": 844})
    errs3 = []
    ph.on("console", lambda m: errs3.append(m.text) if m.type == "error" else None)
    ph.on("pageerror", lambda e: errs3.append(str(e)))
    ph.goto(BASE + "index.html", wait_until="load")
    open_quiz(ph, "fruit", "3")
    add_hints(ph, 20)
    m3 = ph.evaluate(MEASURE)
    check(f"폰 힌트 글씨 {m3['font']:.1f}px (17~22px · v33과 같은 크기)", 17 <= m3["font"] <= 22, f"{m3['font']:.2f}")
    check(f"폰 제목 {m3['title']:.1f}px (24px 이상)", m3["title"] >= 24, f"{m3['title']:.1f}")
    check(f"폰 힌트 폭 {m3['bodyW']:.0f}px (화면 안)", m3["bodyW"] <= 390, f"{m3['bodyW']:.1f}")
    check("390 가로 넘침 0", m3["overflow"] == 0, str(m3["overflow"]))
    check(f"폰 힌트 {m3['rows']}개 · 최신 힌트 보임", m3["scrollH"] - m3["clientH"] - m3["scrollTop"] <= 2, f"{m3['scrollTop']:.0f}")
    ph.screenshot(path=os.path.join(SHOTS, "cp-v36-quiz-phone-390.png"))
    check("390 콘솔 오류 0", not errs3, str(errs3[:2]))
    ph.close()

    # ------------------------------------------------------------------ 7. 힌트 20개 (최대) — 1280
    section("7. 💡 힌트 20개(최대) — 계속 아래로 · 넘침 0 · 2줄 이내")
    pg = browser.new_page(viewport={"width": 1280, "height": 720})
    errs4 = []
    pg.on("console", lambda m: errs4.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs4.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    open_quiz(pg, "thing", "5")
    add_hints(pg, 25)
    m4 = pg.evaluate(MEASURE)
    btn = pg.evaluate("""() => { const b = document.querySelector('#wgQuizHintBtn');
        return {text: b.textContent.trim(), disabled: b.disabled}; }""")
    check(f"힌트 {m4['rows']}개 (최대 20개까지)", m4["rows"] == 20, str(m4["rows"]))
    check(f"힌트 끝: 버튼 '{btn['text']}' 비활성", "힌트 끝" in btn["text"] and btn["disabled"], json.dumps(btn, ensure_ascii=False))
    check("1280 힌트 20개 가로 넘침 0", m4["overflow"] == 0, str(m4["overflow"]))
    check("1280 힌트 20개 모두 2줄 이내", all(r["lines"] <= 2 for r in m4["perRow"]),
          str(sorted(set(r["lines"] for r in m4["perRow"]))))
    check("1280 힌트 20개 최신 힌트가 맨 아래에 보임",
          m4["scrollH"] - m4["clientH"] - m4["scrollTop"] <= 2, f"{m4['scrollTop']:.0f}/{m4['scrollH'] - m4['clientH']}")
    pg.screenshot(path=os.path.join(SHOTS, "cp-v36-quiz-20hints-1280.png"))
    check("힌트 끝까지 콘솔 오류 0", not errs4, str(errs4[:2]))
    pg.close()

    browser.close()

if httpd:
    httpd.shutdown()

# --------------------------------------------------------------------------- 결과
failed = [r for r in results if not r[1]]
print("\n" + "=" * 74)
print(f"검증 {len(results) - len(failed)} / {len(results)} 통과 · {TAG} · {time.time() - T0:.1f}s")
if failed:
    for n, _, d in failed:
        print("  ✗ " + n + (f"  << {d}" if d else ""))
    sys.exit(1)
print("모두 통과 ✅")
