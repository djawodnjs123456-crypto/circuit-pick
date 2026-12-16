#!/usr/bin/env python3
"""
CIRCUIT PICK v35 · 📝 단어 게임 — 나머지 196단어까지 3D 일러스트 WebP로 통일 (300 / 300)
================================================================================
1) 버전: Patch 1.0.35 · sw.js circuitpick-v35 · ?v=35 · 단어 그림 300개 프리캐시
2) 단위 테스트 전부 통과 · 300개 art 키 → assets/word-art/{키}.webp 존재 · 0바이트 아님 · WebP · 256×256
3) 브라우저: 300장 전부 naturalWidth === 256 (깨짐 0건) · 인게임 카드 그림도 256
4) 📚 단어 종류 도감: 과일·동물·물건 탭 각 100개 모두 3D 그림 · 넘침 0 · 콘솔 오류 0
5) 스크린샷: downloads/cp-v35-catalog-{fruits,animals,objects}-1280.png · cp-v35-guess-1280.png
   (+ 전체 300장 확인용 cp-v35-sheet-*.png)

실행:
  python3 tests/verify-v35-word.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v35-word.py https://.../    # 라이브
"""
import functools, http.server, mimetypes, os, re, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
from PIL import Image

mimetypes.add_type("image/webp", ".webp")

PORT = 8851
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
    print(f"\n[{time.time() - T0:5.1f}s] " + "=" * 72 + "\n" + t + "\n" + "=" * 72)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


httpd = None
if not LIVE:
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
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


def open_word(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=15000)
    if not pg.is_visible("#hubCards .hub-card[data-mode='dice']"):
        pg.goto(BASE + "index.html", wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=15000)
    pg.evaluate("() => localStorage.clear()")
    pg.click("#hubCards .hub-card[data-mode='dice']")
    pg.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
    pg.click("#toolsTabs .tool-tab[data-tool='word']")
    wait_screen(pg, "menu")
    pg.wait_for_timeout(150)


def goto_setup(pg, mode, topic, diff=None):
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
      return { n: list.length,
               broken: list.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src')),
               wrong: list.filter(i => i.complete && i.naturalWidth > 0 && i.naturalWidth !== 256).map(i => [i.getAttribute('src'), i.naturalWidth]) };
    }""", sel)


TOPICS = [("fruit", "fruits", 0, 0, "🍎 과일"), ("animal", "animals", 1, 0, "🐾 동물"), ("thing", "objects", 2, 0, "🎒 물건")]

with sync_playwright() as p:
    browser = p.chromium.launch()

    # ------------------------------------------------------------------ 1
    section("1. 버전 · 파일 · 그림 자산 300장 (로컬 저장소 기준)")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    swtxt = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    watxt = open(os.path.join(ROOT, "js", "word-art.js"), encoding="utf-8").read()
    keys = re.findall(r"'([^']+)'", re.search(r"var WORDS = \[(.*?)\];", watxt, re.S).group(1))
    core = open(os.path.join(ROOT, "js", "core.js"), encoding="utf-8").read()
    raw_words = [m[2] for m in re.findall(r"\['(fruit|animal|thing)', '(easy|normal|hard)', '([^']+)', '([^']*)', '([^']*)'\]", core)]

    check("index.html: Patch 1.0.35 배지", "Patch 1.0.35" in idx)
    check("sw.js: 캐시 circuitpick-v35 · 스크립트 ?v=35",
          "circuitpick-v35" in swtxt and all(f"'./js/{n}.js?v=35'" in swtxt for n in ("word-art", "core", "sfx", "app")))
    check("index.html: 스크립트 ?v=35 (word-art → core → sfx → app)",
          all(f"js/{n}.js?v=35" in idx for n in ("word-art", "core", "sfx", "app")) and idx.index("word-art.js?v=35") < idx.index("core.js?v=35"))
    check("js/word-art.js: 300개 키 · 중복 0 · 모두 assets/word-art/{단어}.webp",
          len(keys) == 300 and len(set(keys)) == 300 and set(keys) == set(raw_words), f"{len(keys)} keys / {len(set(keys))} unique")
    sw_assets = re.findall(r"'\./assets/word-art/([^']+)\.webp'", swtxt)
    check("sw.js: 단어 그림 300개 프리캐시 목록 (중복 0 · 키와 일치)", len(sw_assets) == 300 and set(sw_assets) == set(keys), f"{len(sw_assets)}")

    bad_files, wrong_size, total_bytes = [], [], 0
    for k in keys:
        pth = os.path.join(ROOT, "assets", "word-art", k + ".webp")
        if not os.path.isfile(pth):
            bad_files.append(k + ":없음")
            continue
        data = open(pth, "rb").read()
        total_bytes += len(data)
        if len(data) < 500 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            bad_files.append(f"{k}:{len(data)}B")
            continue
        sz = Image.open(pth).size
        if sz != (256, 256):
            wrong_size.append(f"{k}:{sz}")
    check("그림 파일: 300개 모두 존재 · 0바이트 아님 · RIFF/WEBP 헤더 (총 %.0fKB · 평균 %.1fKB)" % (total_bytes / 1024, total_bytes / 1024 / 300),
          not bad_files, str(bad_files[:6]))
    check("그림 파일: 300개 모두 256×256 정방형", not wrong_size, str(wrong_size[:6]))
    check("그림 파일: assets/word-art에는 정확히 300개만", len([f for f in os.listdir(os.path.join(ROOT, "assets", "word-art")) if f.endswith(".webp")]) == 300)

    tp = browser.new_page(viewport={"width": 1280, "height": 800})
    tp.goto(BASE + "tests/index.html", wait_until="load")
    tp.wait_for_function("() => window.__testResults", timeout=25000)
    tr = tp.evaluate("() => window.__testResults")
    check(f"단위 테스트 {tr['total']}개 전부 통과", tr["failed"] == 0 and tr["total"] >= 755, f"{tr['total'] - tr['failed']} / {tr['total']}")
    tp.close()

    # ------------------------------------------------------------------ 2
    section("2. 1280 — 📚 단어 종류 도감 3탭 (각 100개 전부 3D 그림 · 256px)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "index.html", wait_until="load")
    pg.wait_for_function("() => window.CircuitPickTest", timeout=15000)
    check("홈 Patch 1.0.35 표시", "Patch 1.0.35" in pg.inner_text("#patchRefresh"), pg.inner_text("#patchRefresh"))
    open_word(pg)
    cb = pg.inner_text("#wgCatalogBtn")
    check("메인 메뉴 아래 📚 단어 종류 (300개 그림 보기) 버튼", "📚 단어 종류" in cb and "300개" in cb, cb)
    pg.click("#wgCatalogBtn")
    wait_screen(pg, "catalog")
    pg.wait_for_timeout(300)
    check("도감: 탭 3개 (과일/동물/물건 100씩)",
          pg.locator("#wgCatalogTabs .wg-cat-tab").count() == 3 and
          pg.evaluate("() => Array.from(document.querySelectorAll('#wgCatalogTabs .wg-cat-tab')).map(b => b.textContent.trim())")
          == ["🍎 과일 (100)", "🐾 동물 (100)", "🎒 물건 (100)"])

    for topic, shot, tab, _x, label in TOPICS:
        pg.locator("#wgCatalogTabs .wg-cat-tab").nth(tab).click()
        pg.wait_for_timeout(400)
        pg.evaluate("() => { const s = document.getElementById('wgCatScroll'); if (s) s.scrollTop = 0; }")
        st = w(pg)["catalog"]
        pg.wait_for_function("""() => { const l = document.querySelectorAll('#wgCatalogGrid img.wg-cat-art'); return l.length === 100 && Array.from(l).every(i => i.complete && i.naturalWidth > 0); }""", timeout=20000)
        ok_imgs = imgs_ok(pg, "#wgCatalogGrid img.wg-cat-art")
        cards = pg.evaluate("""() => { const c = document.querySelectorAll('#wgCatalogGrid .wg-cat-card');
            return {cards: c.length, img: document.querySelectorAll('#wgCatalogGrid .wg-cat-card img.wg-cat-art').length,
                    emojiOnly: Array.from(c).filter(x => !x.querySelector('img')).length,
                    badge: Array.from(c).every(x => /쉬움|보통|어려움/.test((x.querySelector('.wg-cat-diff')||{}).textContent||'')),
                    word: Array.from(c).every(x => (x.querySelector('.wg-cat-word')||{}).textContent)}; }""")
        check(f"{label} 탭: 카드 100개 · 그림 100개 (이모지로 남은 카드 0) · 단어·난이도 배지 모두",
              st["shown"] == 100 and cards["cards"] == 100 and cards["img"] == 100 and cards["emojiOnly"] == 0 and cards["badge"] and cards["word"], str(cards))
        check(f"{label} 탭: 그림 100장 깨짐 0건 · 모두 naturalWidth 256",
              ok_imgs["n"] == 100 and not ok_imgs["broken"] and not ok_imgs["wrong"], str(ok_imgs)[:300])
        check(f"{label} 탭: 1280 가로 넘침 0", overflow(pg) == 0, str(overflow(pg)))
        pg.screenshot(path=os.path.join(SHOTS, f"cp-v35-catalog-{shot}-1280.png"))
        # 아래쪽까지 스크롤해 lazy 그림 전부 로드 확인
        pg.evaluate("() => { const s = document.getElementById('wgCatScroll'); s.scrollTop = s.scrollHeight; }")
        pg.wait_for_timeout(900)
        all_tab = imgs_ok(pg, "#wgCatalogGrid img.wg-cat-art")
        check(f"{label} 탭: 끝까지 스크롤해도 100장 전부 로드 · 256px", all_tab["n"] == 100 and not all_tab["broken"] and not all_tab["wrong"], str(all_tab)[:300])

    # 난이도 필터가 그림과 함께 동작
    pg.locator("#wgCatalogTabs .wg-cat-tab").nth(0).click()
    pg.wait_for_timeout(300)
    pg.click("#wgCatalogDiffs .wg-cat-diff-chip[data-diff='hard']")
    pg.wait_for_timeout(300)
    hard = w(pg)["catalog"]
    hd = pg.evaluate("""() => { const l = Array.from(document.querySelectorAll('#wgCatalogGrid .wg-cat-card img.wg-cat-art')); return {n: l.length, bad: l.filter(i => !i.complete || i.naturalWidth !== 256).length}; }""")
    check("난이도 🔥 어려움 필터: 과일 33개 · 그림 33장 모두 256px", hard["shown"] == 33 and hd["n"] == 33 and hd["bad"] == 0, str(hd))
    pg.click("#wgCatalogDiffs .wg-cat-diff-chip[data-diff='all']")
    pg.wait_for_timeout(250)

    # 300장 브라우저 로드 (도감 전체)
    allimg = pg.evaluate("""() => Promise.all(Object.keys(window.WORD_ART).map(w => new Promise(res => { const i = new Image(); i.onload = () => res([w, i.naturalWidth, i.naturalHeight]); i.onerror = () => res([w, 0, 0]); i.src = window.WORD_ART[w]; })))""")
    check(f"브라우저: 단어 그림 300장 전부 로드 · 300개 모두 256×256 ({TAG})",
          len(allimg) == 300 and all(x[1] == 256 and x[2] == 256 for x in allimg), str([x for x in allimg if x[1] != 256][:5]))
    pg.click("#wgCatalogBack")
    wait_screen(pg, "menu")
    check("도감 ← 뒤로가기 → 단어 게임 메인", w(pg)["screen"] == "menu")

    # ------------------------------------------------------------------ 3
    section("3. 🔤 단어 맞추기 — 인게임 카드 300장 그림 확인 (v34 이모지 단어 포함)")
    goto_setup(pg, "guess", "fruit", "hard")
    pg.fill("#wgCountVal", "5")
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    wait_screen(pg, "guess")
    wait_count_done(pg)
    pg.click("#wgGuessCard")
    pg.wait_for_timeout(800)
    gimg = pg.evaluate("""() => {
      const e = document.querySelector('#wgGuessEmoji'); const i = e.querySelector('img.word-art-img');
      const r = i ? i.getBoundingClientRect() : null;
      return {img: !!i, src: i ? i.getAttribute('src') : '', loaded: !!i && i.complete, nw: i ? i.naturalWidth : 0,
              w: r ? r.width : 0, h: r ? r.height : 0, word: (CircuitPickTest.state().word.q || {}).word || ''};
    }""")
    check("과일 어려움 카드: <img class='word-art-img'> · src = assets/word-art/{단어}.webp · 256",
          gimg["img"] and gimg["src"] == "assets/word-art/" + gimg["word"] + ".webp" and gimg["nw"] == 256 and gimg["loaded"], str(gimg))
    check(f"카드 그림이 큼직하게 ({gimg['w']:.0f}×{gimg['h']:.0f}px)", gimg["w"] >= 90 and abs(gimg["w"] - gimg["h"]) <= 3, str(gimg))
    pg.screenshot(path=os.path.join(SHOTS, "cp-v35-guess-1280.png"))
    pg.evaluate("() => { const b = document.getElementById('v35sheet'); if (b) b.remove(); }")

    # 인게임 카드 300장: 실제 카드 DOM을 300개 만들어 그림만 갈아 끼움
    built = pg.evaluate("""() => {
      const src = document.querySelector('#wgGuessCard');
      const box = document.createElement('div'); box.id = 'v35sheet';
      box.style.cssText = 'position:fixed;left:-99999px;top:0;width:1200px;display:grid;grid-template-columns:repeat(6,1fr);gap:8px;background:#fff';
      const words = CircuitCore.WORD_ITEMS;
      words.forEach(function (item) {
        const c = src.cloneNode(true); c.removeAttribute('id'); c.classList.add('open');
        const em = c.querySelector('.wg-front-emoji');
        if (em) { em.innerHTML = '<img class="word-art-img" src="' + item.art + '" alt="' + item.word + '">'; em.classList.add('has-art'); }
        box.appendChild(c);
      });
      document.body.appendChild(box);
      return words.length;
    }""")
    if built:
        pg.wait_for_function("""() => { const l = Array.from(document.querySelectorAll('#v35sheet img.word-art-img')); return l.length > 0 && l.every(i => i.complete && i.naturalWidth > 0); }""", timeout=30000)
        cards300 = imgs_ok(pg, "#v35sheet img.word-art-img")
        check("인게임 카드 300장: 그림 모두 로드 · naturalWidth 256 · 깨짐 0건",
              cards300["n"] == 300 and not cards300["broken"] and not cards300["wrong"], str(cards300)[:300])
        pg.evaluate("() => { const b = document.getElementById('v35sheet'); if (b) b.remove(); }")
    else:
        check("인게임 카드 300장: 카드 목록 접근 가능", False, "CircuitPickTest.wordList 없음")

    # ------------------------------------------------------------------ 4
    section("4. 390 폰 — 도감 3탭 · 넘침 0 · 그림 로드")
    ph = ctx.new_page()
    ph.set_viewport_size({"width": 390, "height": 844})
    perrs = []
    ph.on("console", lambda m: perrs.append(m.text) if m.type == "error" else None)
    ph.on("pageerror", lambda e: perrs.append(str(e)))
    ph.goto(BASE + "index.html", wait_until="load")
    ph.wait_for_function("() => window.CircuitPickTest", timeout=15000)
    open_word(ph)
    ph.click("#wgCatalogBtn")
    wait_screen(ph, "catalog")
    ph.wait_for_timeout(600)
    for topic, tab, label in [("fruit", 0, "🍎 과일"), ("animal", 1, "🐾 동물"), ("thing", 2, "🎒 물건")]:
        ph.locator("#wgCatalogTabs .wg-cat-tab").nth(tab).click()
        ph.wait_for_timeout(500)
        pgv = ph.evaluate("""() => {
          const cards = Array.from(document.querySelectorAll('#wgCatalogGrid .wg-cat-card'));
          const cols = new Set(cards.slice(0, 6).map(c => Math.round(c.getBoundingClientRect().x))).size;
          const r = cards[0].getBoundingClientRect();
          const tabs = Array.from(document.querySelectorAll('#wgCatalogTabs .wg-cat-tab'));
          return {n: cards.length, cols: cols, cw: r.width,
                  overflow: Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth,
                                     document.querySelector('main').scrollWidth - document.querySelector('main').clientWidth),
                  tabRight: Math.max.apply(null, tabs.map(b => b.getBoundingClientRect().right))};
        }""")
        vis = ph.evaluate("""() => { const l = Array.from(document.querySelectorAll('#wgCatalogGrid img.wg-cat-art')).filter(i => i.getBoundingClientRect().top < innerHeight && i.getBoundingClientRect().bottom > 0); return {n: l.length, broken: l.filter(i => !i.complete || i.naturalWidth !== 256).length}; }""")
        check(f"390 {label}: 카드 100개 · 3열 · 넘침 0 · 탭 화면 안", pgv["n"] == 100 and pgv["cols"] == 3 and pgv["overflow"] == 0 and pgv["tabRight"] <= 391, str(pgv))
        check(f"390 {label}: 화면에 보이는 그림 깨짐 0 · 256px", vis["n"] > 0 and vis["broken"] == 0, str(vis))
    ph.click("#wgCatalogBack")
    wait_screen(ph, "menu")
    check("390: 도감 다녀와도 메인 정상 · 가로 넘침 0", w(ph)["screen"] == "menu" and overflow(ph) == 0)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v35-catalog-390.png"))

    # ------------------------------------------------------------------ 5
    section("5. 🤸 몸으로 말해요 카드 그림 · 콘솔 오류")
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 720})
    ch = ctx2.new_page()
    cerrs = []
    ch.on("console", lambda m: cerrs.append(m.text) if m.type == "error" else None)
    ch.on("pageerror", lambda e: cerrs.append(str(e)))
    ch.goto(BASE + "index.html", wait_until="load")
    ch.wait_for_function("() => window.CircuitPickTest", timeout=15000)
    open_word(ch)
    goto_setup(ch, "charades", "animal", "easy")
    ch.fill("#wgCountVal", "5")
    ch.locator("#wgCountVal").blur()
    ch.wait_for_timeout(120)
    ch.click("#wgStartBtn")
    wait_screen(ch, "charpick")
    ch.click("#wgCharTeams .wg-char-team[data-team='t1']")
    wait_screen(ch, "charade")
    wait_count_done(ch)
    ch.wait_for_timeout(400)
    ch.click("#wgCharCard")
    ch.wait_for_timeout(800)
    cimg = ch.evaluate("""() => { const i = document.querySelector('#wgCharEmoji img.word-art-img');
        return i ? {src: i.getAttribute('src'), loaded: i.complete && i.naturalWidth > 0, nw: i.naturalWidth, w: i.getBoundingClientRect().width} : null; }""")
    check("몸으로 말해요 카드에도 3D 일러스트 <img> 로드 · 256", cimg and cimg["loaded"] and cimg["nw"] == 256 and cimg["w"] > 80, str(cimg))
    check("몸으로 말해요: 1280×720 넘침 0", overflow(ch) == 0, str(overflow(ch)))
    ch.screenshot(path=os.path.join(SHOTS, "cp-v35-charade-720.png"))
    check("몸으로 말해요: 콘솔 오류 0", len(cerrs) == 0, str(cerrs[:2]))
    ctx2.close()

    check("PC 1280: 콘솔 오류 0", len(errs) == 0, str(errs[:3]))
    check("390: 콘솔 오류 0", len(perrs) == 0, str(perrs[:3]))

    # ------------------------------------------------------------------ 6
    section("6. 300장 한눈에 (다운로드 시트)")
    sheet = pg.evaluate("""() => {
      const box = document.createElement('div'); box.id = 'v35all';
      box.style.cssText = 'position:fixed;left:0;top:0;z-index:99999;background:#eef3f8;display:grid;grid-template-columns:repeat(10,1fr);gap:6px;padding:10px;width:1280px';
      CircuitCore.WORD_ITEMS.forEach(function (item, i) {
        const d = document.createElement('div');
        d.style.cssText = 'background:#fff;border:1px solid #c9d6e4;border-radius:8px;padding:4px;text-align:center;font:11px/1.2 sans-serif;color:#0b2d4d';
        const n = String(i + 1);
        d.innerHTML = '<img src="' + item.art + '" alt="" style="width:100%;display:block;aspect-ratio:1/1;object-fit:contain">' + n + ' ' + item.word;
        box.appendChild(d);
      });
      document.body.appendChild(box);
      return CircuitCore.WORD_ITEMS.length;
    }""")
    pg.wait_for_function("""() => { const l = Array.from(document.querySelectorAll('#v35all img')); return l.length === 300 && l.every(i => i.complete); }""", timeout=30000)
    pg.wait_for_timeout(500)
    allok = imgs_ok(pg, "#v35all img")
    check("300장 시트: 그림 300개 모두 로드 · 256px · 깨짐 0",
          sheet == 300 and allok["n"] == 300 and not allok["broken"] and not allok["wrong"], str(allok)[:300])
    pg.set_viewport_size({"width": 1280, "height": 900})
    for i in range(3):
        pg.evaluate("(i) => { const b = document.getElementById('v35all'); b.scrollTop = 0; window.scrollTo(0, i * 900); }", i)
        pg.wait_for_timeout(250)
        pg.screenshot(path=os.path.join(SHOTS, f"cp-v35-sheet-{i+1:02d}-1280.png"))
    pg.evaluate("() => { const b = document.getElementById('v35all'); if (b) b.remove(); window.scrollTo(0, 0); }")

    check("스크린샷 4종 저장",
          all(os.path.exists(os.path.join(SHOTS, f"cp-v35-catalog-{s}-1280.png")) for s in ("fruits", "animals", "objects"))
          and os.path.exists(os.path.join(SHOTS, "cp-v35-guess-1280.png")))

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
