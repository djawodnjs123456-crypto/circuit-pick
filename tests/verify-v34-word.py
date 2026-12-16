#!/usr/bin/env python3
"""
CIRCUIT PICK v34 · 📝 단어 게임 — SVG 104개 → 고화질 3D 일러스트 WebP 전면 교체
                              + 📚 단어 종류 (300개 그림 도감) + 🤸 몸으로 말해요 낮은 노트북 화면 겹침 수정
================================================================================
1) 버전: Patch 1.0.34 · sw.js circuitpick-v34 · ?v=34 · 단어 그림 104개 프리캐시
2) 단위 테스트(759+) 전부 통과 · 모든 art 키 → assets/word-art/{키}.webp 파일 존재 · 0바이트 아님 · WebP
3) 브라우저에서 104개 이미지 모두 naturalWidth > 0 (깨짐 0건)
4) 📚 단어 종류 도감: 메인 버튼 · 과일/동물/물건 탭 (각 100개) · 난이도 필터 · 그림+단어+난이도 배지 · 390/1280 넘침 0
5) 카드(그림) 렌더링: 단어 맞추기 카드에 <img class="word-art-img"> 가 실제 크기로 그려짐 (SVG 없음)
6) 🤸 몸으로 말해요: 1280×720 · 1366×768 낮은 화면에서 상단·타이머·카드·정답/패스·이전/다음이 겹치지 않음
7) 스크린샷: downloads/cp-v34-visual-check.png (8장) · cp-v34-catalog-390.png · cp-v34-charade-720.png

실행:
  python3 tests/verify-v34-word.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v34-word.py https://.../    # 라이브
"""
import functools, http.server, mimetypes, os, re, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright
mimetypes.add_type("image/webp", ".webp")

PORT = 8849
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


httpd = None
if not LIVE:
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def w(pg):
    return pg.evaluate("() => CircuitPickTest.state().word")


def wait_screen(pg, name, timeout=8000):
    pg.wait_for_function("(n) => CircuitPickTest.state().word.screen === n", arg=name, timeout=timeout)


def wait_count_done(pg, timeout=9000):
    pg.wait_for_function("() => !CircuitPickTest.state().word.counting", timeout=timeout)


def overflow(pg):
    return pg.evaluate("""() => {
      const d = document.documentElement, b = document.body, m = document.querySelector('main');
      return Math.max(d.scrollWidth - d.clientWidth, b.scrollWidth - b.clientWidth, m ? m.scrollWidth - m.clientWidth : 0);
    }""")


def box(pg, sel):
    return pg.evaluate("""(sel) => {
      const e = document.querySelector(sel);
      if (!e) return null;
      const r = e.getBoundingClientRect();
      return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom, cx: r.x + r.width / 2, cy: r.y + r.height / 2};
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


def goto_setup(pg, mode, topic, diff=None):
    if w(pg)["screen"] != "menu":
        pg.click("#wgCatalogBack") if pg.is_visible("#wgCatalogBack") else None
        wait_screen(pg, "menu")
    pg.click(f"#wgMenu .wg-big-card[data-word-mode='{mode}']")
    wait_screen(pg, "topics")
    pg.click(f"#wgTopicGrid .wg-topic-card[data-topic='{topic}']")
    wait_screen(pg, "setup")
    if diff:
        pg.click(f"#wgDiffChips button[data-diff='{diff}']")
        pg.wait_for_timeout(80)


def imgs_ok(pg, sel):
    return pg.evaluate("""(sel) => {
      const list = Array.from(document.querySelectorAll(sel));
      return { n: list.length, broken: list.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src')),
               sizes: list.slice(0, 3).map(i => [i.naturalWidth, i.naturalHeight]) };
    }""", sel)


with sync_playwright() as p:
    browser = p.chromium.launch()

    # ------------------------------------------------------------------ 1. 파일·버전·단위
    section("1. 버전 · 파일 · 단위 테스트 · 그림 자산")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    swtxt = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    watxt = open(os.path.join(ROOT, "js", "word-art.js"), encoding="utf-8").read()
    keys = re.findall(r"'([^']+)'", re.search(r"var WORDS = \[(.*?)\];", watxt, re.S).group(1))
    check("index.html: Patch 1.0.34 배지", "Patch 1.0.34" in idx)
    check("sw.js: 캐시 circuitpick-v34 · 스크립트 ?v=34",
          "circuitpick-v34" in swtxt and all(f"'./js/{n}.js?v=34'" in swtxt for n in ("word-art", "core", "sfx", "app")))
    check("index.html: 스크립트 ?v=34 (word-art → core → sfx → app)",
          all(f"js/{n}.js?v=34" in idx for n in ("word-art", "core", "sfx", "app")) and idx.index("word-art.js?v=34") < idx.index("core.js?v=34"))
    check("js/word-art.js: SVG 제거 · 104개 키 · 모두 assets/word-art/{키}.webp 경로",
          "<svg" not in watxt and len(keys) == 104 and len(set(keys)) == 104 and
          all(f"DIR + w + '.webp'" in watxt for _ in [0]))
    sw_assets = re.findall(r"'\./assets/word-art/([^']+)\.webp'", swtxt)
    check("sw.js: 단어 그림 104개 프리캐시 목록", len(sw_assets) == 104 and set(sw_assets) == set(keys), f"{len(sw_assets)}")
    # 자산 파일 존재 · 0바이트 아님 · WebP RIFF
    bad_files = []
    total_bytes = 0
    for k in keys:
        pth = os.path.join(ROOT, "assets", "word-art", k + ".webp")
        if not os.path.isfile(pth):
            bad_files.append(k + ":없음")
            continue
        data = open(pth, "rb").read()
        total_bytes += len(data)
        if len(data) < 500 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            bad_files.append(f"{k}:{len(data)}B")
    check("단위: 104개 그림 파일 모두 존재 · 0바이트 아님 · WebP 헤더 (총 %.0fKB)" % (total_bytes / 1024), not bad_files, str(bad_files[:6]))

    tp = browser.new_page(viewport={"width": 1280, "height": 800})
    tp.goto(BASE + "tests/index.html", wait_until="load")
    tp.wait_for_function("() => window.__testResults", timeout=20000)
    tr = tp.evaluate("() => window.__testResults")
    check(f"단위 테스트 {tr['total']}개 전부 통과", tr["failed"] == 0 and tr["total"] >= 755, f"{tr['total'] - tr['failed']} / {tr['total']}")
    tp.close()

    # ------------------------------------------------------------------ 2. PC 1280 — 도감
    section("2. 1280 — 📚 단어 종류 도감 (탭 · 난이도 필터 · 그림 + 단어 + 난이도 배지)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    check("홈 Patch 1.0.34 표시", "Patch 1.0.34" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_word(pg)
    cb = pg.inner_text("#wgCatalogBtn")
    check("메인 메뉴 아래 📚 단어 종류 (300개 그림 보기) 버튼", "📚 단어 종류" in cb and "300개 그림 보기" in cb, cb)
    pg.click("#wgCatalogBtn")
    wait_screen(pg, "catalog")
    pg.wait_for_timeout(250)
    check("도감 화면: 뒤로가기 버튼 · 탭 3개 (과일/동물/물건 100씩)",
          pg.is_visible("#wgCatalogBack") and pg.locator("#wgCatalogTabs .wg-cat-tab").count() == 3 and
          pg.evaluate("() => Array.from(document.querySelectorAll('#wgCatalogTabs .wg-cat-tab')).map(b => b.textContent.trim())")
          == ["🍎 과일 (100)", "🐾 동물 (100)", "🎒 물건 (100)"])
    for topic, n_img, sample, tab in [("fruit", 79, "석류", 0), ("animal", 6, "순록", 1), ("thing", 19, "저금통", 2)]:
        pg.locator("#wgCatalogTabs .wg-cat-tab").nth(tab).click()
        pg.wait_for_timeout(350)
        st = w(pg)["catalog"]
        pg.wait_for_function("""(n) => { const l = document.querySelectorAll('#wgCatalogGrid img.wg-cat-art'); return l.length === n && Array.from(l).every(i => i.complete && i.naturalWidth > 0); }""", arg=n_img, timeout=10000)
        ok_imgs = imgs_ok(pg, "#wgCatalogGrid img.wg-cat-art")
        badges = pg.evaluate("() => { const c = document.querySelectorAll('#wgCatalogGrid .wg-cat-card'); return {cards: c.length, badge: Array.from(c).every(x => /쉬움|보통|어려움/.test((x.querySelector('.wg-cat-diff')||{}).textContent||'')), word: Array.from(c).every(x => (x.querySelector('.wg-cat-word')||{}).textContent)}; }")
        check(f"{topic} 탭: 카드 100개 · 그림 {n_img}개 · 단어·난이도 배지 모두 있음",
              st["shown"] == 100 and st["imgs"] == n_img and badges["cards"] == 100 and badges["badge"] and badges["word"], str(st))
        check(f"{topic} 탭: 그림 이미지 깨짐 0건 (naturalWidth > 0)", ok_imgs["n"] == n_img and not ok_imgs["broken"], str(ok_imgs["broken"][:3]))
        card = pg.evaluate("""(word) => { const c = document.querySelector('#wgCatalogGrid .wg-cat-card[data-word="'+word+'"]'); if (!c) return null;
            const i = c.querySelector('img.word-art-img'); const r = c.getBoundingClientRect();
            return {img: !!i, loaded: !!i && i.complete && i.naturalWidth > 0, nw: i ? i.naturalWidth : 0, diff: (c.querySelector('.wg-cat-diff')||{}).textContent||'', w: r.width, h: r.height}; }""", sample)
        check(f"{topic} 대표 단어 '{sample}' 카드: 새 WebP 그림 로드 · 난이도 배지", card and card["img"] and card["loaded"] and card["nw"] == 256 and card["diff"].strip() != "", str(card))
        check(f"{topic} 탭: 1280 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
    # 과일 이모지 단어(그림 없는 단어)는 이모지 글자로
    pg.locator("#wgCatalogTabs .wg-cat-tab").nth(0).click()
    pg.wait_for_timeout(200)
    emo = pg.evaluate("""() => { const c = document.querySelector('#wgCatalogGrid .wg-cat-card[data-word="사과"]'); return c ? {img: !!c.querySelector('img'), emoji: (c.querySelector('.wg-cat-emoji')||{}).textContent||'', diff: (c.querySelector('.wg-cat-diff')||{}).textContent||''} : null; }""")
    check("이모지 단어 '사과'는 이모지 글자 + 난이도 배지 (그림 없음)", emo and not emo["img"] and emo["emoji"] == "🍎" and "쉬움" in emo["diff"], str(emo))
    # 난이도 필터
    pg.click("#wgCatalogDiffs .wg-cat-diff-chip[data-diff='hard']")
    pg.wait_for_timeout(250)
    hard = w(pg)["catalog"]
    check("난이도 🔥 어려움 필터: 과일 33개만 표시 · count 갱신", hard["shown"] == 33 and "33" in hard["countText"], str(hard))
    badges_hard = pg.evaluate("() => Array.from(document.querySelectorAll('#wgCatalogGrid .wg-cat-diff')).every(b => b.classList.contains('hard'))")
    check("난이도 필터 결과는 모두 '🔥 어려움' 배지", badges_hard)
    pg.click("#wgCatalogDiffs .wg-cat-diff-chip[data-diff='all']")
    pg.wait_for_timeout(200)
    check("전체 필터: 다시 100개", w(pg)["catalog"]["shown"] == 100)
    pg.screenshot(path=os.path.join(SHOTS, "cp-v34-catalog-1280.png"))
    allimg = pg.evaluate("""() => Promise.all(Object.keys(window.WORD_ART).map(w => new Promise(res => { const i = new Image(); i.onload = () => res([w, i.naturalWidth, i.naturalHeight]); i.onerror = () => res([w, 0, 0]); i.src = window.WORD_ART[w]; })))""")
    check("104개 단어 그림 모두 브라우저에서 로드 (naturalWidth > 0 · 256×256)",
          len(allimg) == 104 and all(x[1] == 256 and x[2] == 256 for x in allimg), str([x for x in allimg if x[1] != 256][:4]))
    pg.click("#wgCatalogBack")
    wait_screen(pg, "menu")
    check("도감 ← 뒤로가기 → 단어 게임 메인", w(pg)["screen"] == "menu")

    # ------------------------------------------------------------------ 3. 카드 그림 렌더링
    section("3. 🔤 단어 맞추기 카드 — 3D 일러스트 <img> 렌더링 (SVG 없음)")
    goto_setup(pg, "guess", "fruit", "hard")
    pg.fill("#wgCountVal", "5")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(100)
    pg.click("#wgStartBtn")
    wait_screen(pg, "guess")
    wait_count_done(pg)
    pg.click("#wgGuessCard")
    pg.wait_for_timeout(750)
    gimg = pg.evaluate("""() => {
      const e = document.querySelector('#wgGuessEmoji'); const i = e.querySelector('img.word-art-img'); const s = e.querySelector('svg');
      const r = i ? i.getBoundingClientRect() : null;
      return {hasClass: e.classList.contains('has-art'), img: !!i, src: i ? i.getAttribute('src') : '', alt: i ? i.alt : '',
              loaded: !!i && i.complete && i.naturalWidth > 0, nw: i ? i.naturalWidth : 0, w: r ? r.width : 0, h: r ? r.height : 0, svg: !!s,
              word: (CircuitPickTest.state().word.q || {}).word || ''};
    }""")
    check("과일 어려움(전부 일러스트) 카드에 <img class='word-art-img'> 렌더링",
          gimg["img"] and gimg["src"] == "assets/word-art/" + gimg["word"] + ".webp" and gimg["loaded"] and gimg["alt"] == gimg["word"] and not gimg["svg"], str(gimg))
    check(f"카드 그림이 큼직하게 (세로 카드 기준 90px 이상 · {gimg['w']:.0f}×{gimg['h']:.0f}px)",
          gimg["w"] >= 90 and abs(gimg["w"] - gimg["h"]) <= 3, str(gimg))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v34-guess-1280.png"))
    pg.click("#wgAnswerBtn")
    pg.wait_for_timeout(200)
    pg.click("#wgGuessNext")
    pg.wait_for_timeout(350)
    pg.click("#wgGuessCard")
    pg.wait_for_timeout(700)
    gimg2 = pg.evaluate("""() => { const i = document.querySelector('#wgGuessEmoji img.word-art-img'); return i ? {src: i.getAttribute('src'), loaded: i.complete && i.naturalWidth > 0, word: (CircuitPickTest.state().word.q || {}).word || ''} : null; }""")
    check("다음 문제도 새 그림으로 교체 · 로드됨", gimg2 and gimg2["src"] == "assets/word-art/" + gimg2["word"] + ".webp" and gimg2["loaded"], str(gimg2))

    # ------------------------------------------------------------------ 4. 390 도감
    section("4. 390 폰 — 📚 단어 종류 도감 · 메인 버튼")
    ph = ctx.new_page()
    ph.set_viewport_size({"width": 390, "height": 844})
    ph.goto(BASE + "index.html", wait_until="load")
    ph.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(ph)
    check("390 메인: 📚 단어 종류 버튼 보이고 화면 안에", ph.is_visible("#wgCatalogBtn") and ph.inner_text("#wgCatalogBtn").find("단어 종류") >= 0)
    ph.click("#wgCatalogBtn")
    wait_screen(ph, "catalog")
    ph.wait_for_timeout(500)
    cat390 = ph.evaluate("""() => {
      const cards = Array.from(document.querySelectorAll('#wgCatalogGrid .wg-cat-card'));
      const first = cards[0].getBoundingClientRect(); const c0 = cards[0]; c0.scrollIntoView && 0;
      const cols = new Set(cards.slice(0, 6).map(c => Math.round(c.getBoundingClientRect().x))).size;
      const r = c0.getBoundingClientRect();
      return {n: cards.length, cols: cols, cw: r.width, ch: r.height, overflow: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.querySelector('main').scrollWidth - document.querySelector('main').clientWidth),
              gridW: document.querySelector('#wgCatalogGrid').getBoundingClientRect().width, vw: innerWidth,
              tabOverflow: Math.max(...Array.from(document.querySelectorAll('#wgCatalogTabs .wg-cat-tab')).map(b => b.getBoundingClientRect().right))};
    }""")
    check("390 도감: 카드 100개 · 3열 그리드 · 카드 폭 100px 이상", cat390["n"] == 100 and cat390["cols"] == 3 and cat390["cw"] >= 100, str(cat390))
    check("390 도감: 가로 넘침 0 · 탭이 화면 밖으로 안 나감", cat390["overflow"] == 0 and cat390["tabOverflow"] <= 391, str(cat390))
    ph.wait_for_function("""() => Array.from(document.querySelectorAll('#wgCatalogGrid img.wg-cat-art')).filter(i => i.getBoundingClientRect().top < innerHeight && i.getBoundingClientRect().bottom > 0).every(i => i.complete && i.naturalWidth > 0)""", timeout=6000)
    vis390 = ph.evaluate("""() => { const l = Array.from(document.querySelectorAll('#wgCatalogGrid img.wg-cat-art')).filter(i => i.getBoundingClientRect().top < innerHeight && i.getBoundingClientRect().bottom > 0); return {n: l.length, broken: l.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src'))}; }""")
    check("390 도감: 화면에 보이는 그림 깨짐 0건", vis390["n"] > 0 and not vis390["broken"], str(vis390))
    # 스크롤해서 모든 이미지 lazy 로드 확인
    ph.evaluate("() => { const s = document.getElementById('wgCatScroll'); s.scrollTop = s.scrollHeight; }")
    ph.wait_for_timeout(700)
    im390b = imgs_ok(ph, "#wgCatalogGrid img.wg-cat-art")
    check("390 도감: 아래쪽 그림까지 모두 로드 (naturalWidth > 0)", im390b["n"] == 79 and not im390b["broken"], str(im390b))
    ph.evaluate("() => { document.getElementById('wgCatScroll').scrollTop = 0; }")
    ph.wait_for_timeout(200)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v34-catalog-390.png"))
    ph.click("#wgCatalogTabs .wg-cat-tab[data-topic='animal']")
    ph.wait_for_timeout(500)
    ph.evaluate("() => { const s = document.getElementById('wgCatScroll'); s.scrollLeft = 0; }")
    check("390 도감: 동물 탭도 100개 · 넘침 0", w(ph)["catalog"]["shown"] == 100 and overflow(ph) == 0)

    # ------------------------------------------------------------------ 5. 몸으로 말해요 낮은 화면
    section("5. 🤸 몸으로 말해요 — 1280×720 · 1366×768 겹침 0 (타이머 · 카드 · 정답/패스 · 이전/다음)")
    for vw, vh in [(1280, 720), (1366, 768)]:
        ctx2 = browser.new_context(viewport={"width": vw, "height": vh})
        ch = ctx2.new_page()
        cerrs = []
        ch.on("console", lambda m: cerrs.append(m.text) if m.type == "error" else None)
        ch.on("pageerror", lambda e: cerrs.append(str(e)))
        ch.goto(BASE + "index.html", wait_until="load")
        ch.wait_for_function("() => window.CircuitPickTest", timeout=10000)
        open_word(ch)
        goto_setup(ch, "charades", "fruit", "hard")
        ch.fill("#wgCountVal", "5")
        ch.locator("#wgCountVal").blur()
        ch.wait_for_timeout(100)
        ch.click("#wgStartBtn")
        wait_screen(ch, "charpick")
        ch.click("#wgCharTeams .wg-char-team[data-team='t1']")
        wait_screen(ch, "charade")
        wait_count_done(ch)
        ch.wait_for_timeout(500)
        ch.click("#wgCharCard")
        ch.wait_for_timeout(760)
        b = {k: box(ch, s) for k, s in [("top", "#wgCharade .wg-play-top"), ("timer", "#wgTimerRow"), ("card", "#wgCharCard"),
                                        ("under", "#wgCharade .wg-under"), ("nav", "#wgCharade .wg-nav"),
                                        ("correct", "#wgCharCorrect"), ("pass", "#wgCharPass"), ("toggle", "#wgTimerToggle"), ("next", "#wgCharNext")]}
        ok_boxes = all(b[k] for k in b) and all(b[k]["w"] > 0 and b[k]["h"] > 0 for k in b)
        check(f"{vw}×{vh}: 모든 조각(상단·타이머·카드·정답/패스·이전/다음) 화면 안에 있음",
              ok_boxes and b["top"]["y"] >= 0 and b["next"]["bottom"] <= vh and b["card"]["x"] >= 0 and b["card"]["right"] <= vw, str({k: [round(b[k]["y"]), round(b[k]["y"] + b[k]["h"])] for k in ("top", "timer", "card", "under", "nav")}))
        check(f"{vw}×{vh}: 상단 바 ↔ 타이머 겹침 0", b["top"]["bottom"] <= b["timer"]["y"] + 0.5, f"{b['top']['bottom']:.1f} / {b['timer']['y']:.1f}")
        check(f"{vw}×{vh}: 타이머 ↔ 카드 겹침 0", b["timer"]["bottom"] <= b["card"]["y"] + 0.5, f"{b['timer']['bottom']:.1f} / {b['card']['y']:.1f}")
        check(f"{vw}×{vh}: 카드 ↔ 정답/패스 겹침 0", b["card"]["bottom"] <= b["under"]["y"] + 0.5, f"{b['card']['bottom']:.1f} / {b['under']['y']:.1f}")
        check(f"{vw}×{vh}: 정답/패스 ↔ 이전/다음 겹침 0", b["under"]["bottom"] <= b["nav"]["y"] + 0.5, f"{b['under']['bottom']:.1f} / {b['nav']['y']:.1f}")
        check(f"{vw}×{vh}: 정답·패스 버튼이 정답/패스 줄 안 · 타이머 버튼 2개 모두 보임",
              all(b[k] and b[k]["h"] >= 28 for k in ("correct", "pass", "toggle")) and b["correct"]["right"] <= b["pass"]["x"] + 1, str([b["correct"], b["pass"]]))
        check(f"{vw}×{vh}: 카드가 충분히 큼 (가로 280px 이상)", b["card"]["w"] >= 280, f"{b['card']['w']:.0f}")
        if (vw, vh) == (1280, 720):
            ch.screenshot(path=os.path.join(SHOTS, "cp-v34-charade-720.png"))
        # 카드 그림이 3D 일러스트로 (과일 hard = 전부 일러스트)
        cimg = ch.evaluate("""() => { const i = document.querySelector('#wgCharEmoji img.word-art-img'); return i ? {src: i.getAttribute('src'), loaded: i.complete && i.naturalWidth > 0, w: i.getBoundingClientRect().width, h: i.getBoundingClientRect().height} : null; }""")
        check(f"{vw}×{vh}: 몸으로 말해요 카드에도 3D 일러스트 <img> 로드", cimg and cimg["loaded"] and cimg["w"] > 80, str(cimg))
        check(f"{vw}×{vh}: 콘솔 오류 0", len(cerrs) == 0, str(cerrs[:2]))
        ctx2.close()

    # ------------------------------------------------------------------ 6. 대표 카드 8장 스크린샷
    section("6. 대표 카드 8장 시각 확인 → downloads/cp-v34-visual-check.png")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=10000)
    open_word(pg)
    goto_setup(pg, "guess", "fruit", "hard")
    pg.click("#wgStartBtn")
    wait_screen(pg, "guess")
    wait_count_done(pg)
    pg.click("#wgGuessCard")
    pg.wait_for_timeout(700)
    visual = pg.evaluate("""(words) => {
      const src = document.querySelector('#wgGuessCard');
      const box = document.createElement('div');
      box.id = 'v34check';
      box.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#eef2f7;display:grid;grid-template-columns:repeat(4,1fr);gap:14px;padding:22px;place-items:center';
      words.forEach(function (w) {
        const c = src.cloneNode(true);
        c.removeAttribute('id');
        c.classList.add('open');
        c.style.setProperty('--cw', '270px');
        const em = c.querySelector('.wg-front-emoji');
        if (em) { em.innerHTML = '<img class="word-art-img" src="assets/word-art/' + w + '.webp" alt="' + w + '">'; em.classList.add('has-art'); }
        const ans = c.querySelector('.wg-answer');
        if (ans) { ans.hidden = false; ans.textContent = w; ans.style.setProperty('--n', Array.from(w).length); }
        const tip = c.querySelector('.wg-front-tip'); if (tip) tip.hidden = true;
        const wheel = c.querySelector('.wg-wheel'); if (wheel) wheel.hidden = true;
        box.appendChild(c);
      });
      document.body.appendChild(box);
      return true;
    }""", ["석류", "청포도", "무화과", "홍시", "구아바", "머루", "두꺼비", "저금통"])
    pg.wait_for_function("""() => Array.from(document.querySelectorAll('#v34check img')).every(i => i.complete && i.naturalWidth > 0)""", timeout=8000)
    pg.wait_for_timeout(400)
    if visual:
        pg.locator("#v34check").screenshot(path=os.path.join(SHOTS, "cp-v34-visual-check.png"))
        v8 = imgs_ok(pg, "#v34check img.word-art-img")
        check("대표 카드 8장 모두 3D 일러스트로 표시 (깨짐 0건)", v8["n"] == 8 and not v8["broken"], str(v8))
        pg.evaluate("() => { const b = document.getElementById('v34check'); if (b) b.remove(); }")
    check("시각 확인 스크린샷 저장", os.path.exists(os.path.join(SHOTS, "cp-v34-visual-check.png")))
    check("1280 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
    check("콘솔 오류 0", len(errs) == 0, str(errs[:3]))

    # ------------------------------------------------------------------ 마무리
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
