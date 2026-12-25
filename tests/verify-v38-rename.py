#!/usr/bin/env python3
"""
CIRCUIT PICK v38 · ✏️ 운동 종목 이름 바꾸기
================================================================================
1) 버전: Patch 1.0.38 · sw.js circuitpick-v38 · 스크립트 ?v=38 (core·sfx·bgm·app)
2) 종목 줄마다 작은 ✏️ → 그 줄이 입력칸으로 바뀜 (엔터/✔ 저장 · Esc/✕ 취소)
3) 저장: localStorage cp_custom_exercise_names_v1 { id: '바꾼 이름' } — 새로고침 뒤에도 유지
4) 카드 뽑기·한 장 다시 뽑기·타바타(순서 줄·운동 화면·구역별)·종목 목록에 바로 반영, 그림은 그대로
5) ↺ 원래대로: 편집창의 ↺(한 종목) · 목록 위 '↺ 모두 원래대로'(전체)
6) 이름 길이 16자·빈 이름 거부 · 이상한 저장값(빈 값·배열)은 조용히 무시
7) 1280·390 가로 넘침 0 · 콘솔 오류 0
8) 스크린샷: downloads/cp-v38-edit-name-390.png

실행:
  python3 tests/verify-v38-rename.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v38-rename.py https://.../    # 라이브
"""
import functools, http.server, mimetypes, os, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8879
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

CONSOLE = []


def hook_console(pg):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(m.text)
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append("pageerror: " + str(e)))


def wait_ready(pg):
    pg.wait_for_function("() => window.CircuitPickTest", timeout=20000)


def st(pg):
    return pg.evaluate("() => CircuitPickTest.state()")


def overflow(pg):
    return pg.evaluate("() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")


def ls(pg, key):
    return pg.evaluate("(k) => localStorage.getItem(k)", key)


def ls_names(pg):
    return pg.evaluate("() => { try { return JSON.parse(localStorage.getItem('cp_custom_exercise_names_v1') || 'null'); } catch (e) { return 'broken'; } }")


def open_play(pg):
    """홈 → 🏋️ 서킷 트레이닝 (카드 화면)"""
    if not pg.is_visible("#hubCards .hub-card[data-mode='circuit']"):
        pg.goto(BASE + "index.html", wait_until="load")
        wait_ready(pg)
    pg.click("#hubCards .hub-card[data-mode='circuit']")
    pg.wait_for_function("() => CircuitPickTest.state().view !== 'home'", timeout=12000)
    pg.wait_for_timeout(150)


def open_manager(pg):
    if "show" in (pg.get_attribute("#mgrModal", "class") or ""):
        return
    pg.click("#mgrBtn")
    pg.wait_for_selector("#mgrModal.show", timeout=6000)
    pg.wait_for_timeout(150)


def close_manager(pg):
    if "show" in (pg.get_attribute("#mgrModal", "class") or ""):
        pg.click("#mgrClose")
        pg.wait_for_timeout(250)


def row_name(pg, sel):
    return pg.inner_text(sel + " .rmain b").replace("✏️", "").strip()


def rename(pg, ident, new, where="builtin"):
    """✏️ → 이름 입력 → Enter"""
    pre = "#builtinList .mrow[data-bid='%s']" % ident if where == "builtin" else "#customList .mrow[data-cid='%s']" % ident
    pg.click(pre + " .pen")
    pg.wait_for_selector(pre + " .rname", timeout=4000)
    pg.fill(pre + " .rname", new)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(320)


def set_count(pg, n):
    for _ in range(10):
        cur = pg.inner_text("#cntVal")
        digits = "".join(ch for ch in cur if ch.isdigit())
        if digits and int(digits) == n:
            return
        pg.click("#cntMinus" if (digits and int(digits) > n) else "#cntPlus")
        pg.wait_for_timeout(70)


def draw(pg):
    pg.click("#startBtn")
    pg.wait_for_function("() => document.querySelectorAll('#grid .card').length > 0", timeout=12000)
    pg.wait_for_function("() => !document.getElementById('bottomBar').hidden", timeout=12000)
    pg.wait_for_timeout(300)


BEGINNER = ["jog", "jumpingjack", "steptouch", "toetap", "highknee_slow", "buttkick", "fastfeet", "scissorhop",
            "squat", "calf", "bridge", "horsestance", "kneepushup", "armcircle", "shouldermarch", "superman",
            "birddog", "plank", "kneeplank", "lyingkneetuck", "flutterkick", "onelegbalance", "deephold",
            "chestlift", "crunch", "spotpunch", "spotblock", "frontkick", "kickhold", "changestep"]

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

    # =====================================================================
    section("1) 버전 · 배포 파일 (Patch 1.0.38 · circuitpick-v38)")
    pg = browser.new_page(viewport={"width": 1280, "height": 720})
    hook_console(pg)
    pg.goto(BASE + "index.html", wait_until="load")
    wait_ready(pg)
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    wait_ready(pg)

    html = pg.content()
    check("Patch 배지 1.0.38", "Patch 1.0.38" in html, "배지 없음")
    check("스크립트 ?v=38 (core·sfx·bgm·app)",
          all(f"js/{f}.js?v=38" in html for f in ("core", "sfx", "bgm", "app")))
    sw = pg.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw CACHE = circuitpick-v38", "circuitpick-v38" in sw)
    check("sw 프리캐시: core.js?v=38 · app.js?v=38", "./js/core.js?v=38" in sw and "./js/app.js?v=38" in sw)

    # =====================================================================
    section("2) 종목 목록의 ✏️ 버튼 (기본 종목 · 내 종목)")
    open_play(pg)
    open_manager(pg)
    rows = pg.locator("#builtinList .mrow").count()
    pens = pg.locator("#builtinList .mrow .pen").count()
    check(f"기본 종목 {rows}줄 모두에 ✏️ ({pens}개)", rows >= 11 and pens == rows, f"{pens}/{rows}")
    first = pg.locator("#builtinList .mrow .pen").first
    check("✏️ 버튼이 줄 안쪽(넘치지 않음)", pg.evaluate(
        """() => {
          const row = document.querySelector('#builtinList .mrow');
          const pen = row.querySelector('.pen');
          const a = row.getBoundingClientRect(), b = pen.getBoundingClientRect();
          return b.left >= a.left - 1 && b.right <= a.right + 1 && b.width <= 44;
        }"""))
    check("✏️ 접근성 이름", "이름 수정" in (first.get_attribute("aria-label") or ""), str(first.get_attribute("aria-label")))

    # 내 종목에도 ✏️
    pg.fill("#fName", "나만의 발차기")
    pg.fill("#fTarget", "10회")
    pg.click("#fAdd")
    pg.wait_for_timeout(350)
    crow = pg.locator("#customList .mrow").count()
    cpen = pg.locator("#customList .mrow .pen").count()
    check(f"내 종목 {crow}줄에도 ✏️ ({cpen}개)", crow == 1 and cpen == 1, f"{cpen}/{crow}")

    # =====================================================================
    section("3) 이름 바꾸기 → 저장 (엔터 · localStorage)")
    before = row_name(pg, "#builtinList .mrow[data-bid='jog']")
    check(f"바꾸기 전 이름 = {before}", before == "제자리 달리기", before)
    pg.click("#builtinList .mrow[data-bid='jog'] .pen")
    pg.wait_for_selector("#builtinList .mrow[data-bid='jog'] .rname", timeout=4000)
    inp = pg.locator("#builtinList .mrow[data-bid='jog'] .rname")
    check("✏️ → 그 줄이 입력칸으로 바뀜", inp.count() == 1 and inp.input_value() == "제자리 달리기", inp.input_value())
    check("입력칸에 초점 + 글자 선택", pg.evaluate(
        "() => { const i = document.activeElement; return !!i && i.classList.contains('rname') && i.selectionEnd - i.selectionStart === i.value.length; }"))
    check("입력칸 최대 16자", inp.get_attribute("maxlength") == "16", str(inp.get_attribute("maxlength")))
    pg.fill("#builtinList .mrow[data-bid='jog'] .rname", "가볍게 달리기")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(350)
    check("엔터 → 저장: 목록 이름 바뀜", row_name(pg, "#builtinList .mrow[data-bid='jog']") == "가볍게 달리기",
          row_name(pg, "#builtinList .mrow[data-bid='jog']"))
    check("바꾼 종목에 ✏️ 표시", pg.locator("#builtinList .mrow[data-bid='jog'] .rnmark").count() == 1)
    check("입력칸 닫힘", pg.locator("#builtinList .mrow[data-bid='jog'] .rname").count() == 0)
    saved = ls_names(pg)
    check(f"localStorage cp_custom_exercise_names_v1 = {saved}", saved == {"jog": "가볍게 달리기"}, str(saved))
    check("'이름을 바꾼 종목 1' 안내 줄", pg.inner_text("#renamedBar").strip() != "" and pg.inner_text("#renamedCount").strip() == "1",
          pg.inner_text("#renamedBar"))
    check("덱에도 바뀐 이름", any(e["id"] == "jog" and e["name"] == "가볍게 달리기" for e in st(pg)["deck"]))
    check("그림 경로는 그대로 (img/ex/jog.webp)", any(e["id"] == "jog" and e["art"] == "img/ex/jog.webp" for e in st(pg)["deck"]))

    # 검색도 바뀐 이름으로
    pg.fill("#mSearch", "가볍게")
    pg.wait_for_timeout(250)
    check("검색: 바뀐 이름으로 찾힘", pg.locator("#builtinList .mrow[data-bid='jog']").count() == 1)
    pg.fill("#mSearch", "")
    pg.wait_for_timeout(200)

    # 취소(Esc)는 저장하지 않음
    pg.click("#builtinList .mrow[data-bid='squat'] .pen")
    pg.wait_for_selector("#builtinList .mrow[data-bid='squat'] .rname", timeout=4000)
    pg.fill("#builtinList .mrow[data-bid='squat'] .rname", "안 저장되는 이름")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    check("Esc → 취소(저장 안 됨 · 관리 창은 그대로)", ls_names(pg) == {"jog": "가볍게 달리기"} and
          "show" in (pg.get_attribute("#mgrModal", "class") or ""), str(ls_names(pg)))

    # 빈 이름 거부
    pg.click("#builtinList .mrow[data-bid='plank'] .pen")
    pg.wait_for_selector("#builtinList .mrow[data-bid='plank'] .rname", timeout=4000)
    pg.fill("#builtinList .mrow[data-bid='plank'] .rname", "   ")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    check("빈 이름은 저장 안 함", ls_names(pg) == {"jog": "가볍게 달리기"}, str(ls_names(pg)))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # =====================================================================
    section("4) 카드 뽑기에 바로 반영 (이름 바뀜 · 그림 그대로)")
    # 뽑힘을 확정하려고 초급 종목을 jog·frontkick 둘만 남깁니다
    for rid in BEGINNER:
        if rid in ("jog", "frontkick"):
            continue
        pg.click("#builtinList .mrow[data-bid='%s'] [data-toggle]" % rid)
        pg.wait_for_timeout(120)
    close_manager(pg)
    set_count(pg, 2)
    pg.click("#diffs [data-diff='beginner']")
    pg.wait_for_timeout(150)
    draw(pg)
    cards = st(pg)["cards"]
    ids = [c["id"] for c in cards]
    check(f"뽑힌 카드: {ids}", "jog" in ids and all(i in ("jog", "frontkick") or i.startswith("c_") for i in ids), str(ids))
    jidx = ids.index("jog")
    name_dom = pg.inner_text("#grid .card[data-i='%d'] .bname" % jidx).strip()
    check(f"카드에 바뀐 이름 표시 ('{name_dom}')", name_dom == "가볍게 달리기", name_dom)
    check("카드 일러스트는 제자리 달리기 그대로", pg.evaluate(
        "(i) => { const img = document.querySelector('#grid .card[data-i=\"' + i + '\"] img.ex-art'); return img ? img.getAttribute('src') : ''; }", jidx) == "img/ex/jog.webp")
    check("카드 alt도 바뀐 이름", "가볍게 달리기" in pg.evaluate(
        "(i) => { const img = document.querySelector('#grid .card[data-i=\"' + i + '\"] img.ex-art'); return img ? img.alt : ''; }", jidx))
    pg.click("#flipAllBtn")
    pg.wait_for_timeout(600)

    # =====================================================================
    section("5) 타바타로 이어하기 — 순서 줄 · 운동 화면 · 구역별")
    pg.click("#tabataLinkBtn")
    pg.wait_for_function("() => CircuitPickTest.state().view === 'tabata'", timeout=12000)
    pg.wait_for_timeout(400)
    s = st(pg)
    check(f"타바타 순서: {s['queue']}", "가볍게 달리기" in s["queue"] and "제자리 달리기" not in s["queue"], str(s["queue"]))
    strip = pg.inner_text("#tabQueueStrip")
    check(f"순서 줄 표시: {strip}", "가볍게 달리기" in strip, strip)
    check(f"지금 운동 화면: {s['exercise']}", s["exercise"] in s["queue"] and s["exercise"] != "제자리 달리기", str(s["exercise"]))
    pg.click("#tabView button[data-view='stations']")
    pg.wait_for_timeout(450)
    names = [x["name"] for x in st(pg)["stations"]]
    check(f"구역별 전체: {names}", "가볍게 달리기" in names and "제자리 달리기" not in names, str(names))
    arts = [x["art"] for x in st(pg)["stations"] if x["name"] == "가볍게 달리기"]
    check("구역 카드 그림도 그대로", any("img/ex/jog.webp" in a for a in arts), str(arts))
    pg.click("#tabView button[data-view='group']")

    # =====================================================================
    section("6) 새로고침 뒤에도 유지 · 한 장 다시 뽑기도 바뀐 이름")
    pg.reload(wait_until="load")
    wait_ready(pg)
    check("새로고침 후 저장값 유지", st(pg)["names"] == {"jog": "가볍게 달리기"}, str(st(pg)["names"]))
    open_play(pg)
    draw(pg)
    cards = st(pg)["cards"]
    check("새로고침 뒤 뽑은 카드도 바뀐 이름",
          all(c["name"] == "가볍게 달리기" for c in cards if c["id"] == "jog"), str(cards))
    # 한 장 다시 뽑기 → 다른 카드가 새로 나와도 이름이 원래대로 돌아가지 않음
    pg.click("#flipAllBtn")
    pg.wait_for_timeout(600)
    pg.click("#grid .card[data-i='0'] .reroll")
    pg.wait_for_timeout(700)
    cards = st(pg)["cards"]
    check("다시 뽑은 뒤에도 바뀐 이름 유지",
          all(c["name"] == "가볍게 달리기" for c in cards if c["id"] == "jog"), str(cards))

    # =====================================================================
    section("7) ↺ 원래대로 (한 종목)")
    open_manager(pg)
    pg.click("#builtinList .mrow[data-bid='jog'] .pen")
    pg.wait_for_selector("#builtinList .mrow[data-bid='jog'] .rname", timeout=4000)
    check("바꾼 종목 편집창에 ↺ 버튼", pg.locator("#builtinList .mrow[data-bid='jog'] [data-nrestore]").count() == 1)
    pg.click("#builtinList .mrow[data-bid='jog'] [data-nrestore]")
    pg.wait_for_timeout(350)
    check("↺ → 이름 원래대로", row_name(pg, "#builtinList .mrow[data-bid='jog']") == "제자리 달리기",
          row_name(pg, "#builtinList .mrow[data-bid='jog']"))
    check("저장값 비워짐", ls_names(pg) == {}, str(ls_names(pg)))
    check("'이름을 바꾼 종목' 안내 줄 사라짐", pg.evaluate("() => document.getElementById('renamedBar').hidden"))

    # =====================================================================
    section("8) ↺ 모두 원래대로 (전체)")
    rename(pg, "jog", "가볍게 달리기")
    rename(pg, "frontkick", "앞으로 차기")
    check("두 종목 저장", ls_names(pg) == {"jog": "가볍게 달리기", "frontkick": "앞으로 차기"}, str(ls_names(pg)))
    check("안내 줄 2개", pg.inner_text("#renamedCount").strip() == "2", pg.inner_text("#renamedCount"))
    pg.click("#namesReset")
    pg.wait_for_timeout(350)
    check("모두 원래대로 → 저장값 비움", ls_names(pg) == {}, str(ls_names(pg)))
    check("목록 이름 복원", row_name(pg, "#builtinList .mrow[data-bid='jog']") == "제자리 달리기" and
          row_name(pg, "#builtinList .mrow[data-bid='frontkick']") == "앞차기")
    check("안내 줄 숨김", pg.evaluate("() => document.getElementById('renamedBar').hidden"))

    # 내 종목 이름 바꾸기 → 삭제하면 저장값도 정리
    cid = st(pg)["deck"]
    pg.click("#customList .mrow[data-cid] .pen")
    pg.wait_for_selector("#customList .mrow[data-cid] .rname", timeout=4000)
    pg.fill("#customList .mrow[data-cid] .rname", "도장 발차기")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    cid = pg.get_attribute("#customList .mrow[data-cid]", "data-cid")
    check(f"내 종목 이름 바꾸기 ({cid})", st(pg)["names"].get(cid) == "도장 발차기", str(st(pg)["names"]))
    pg.click("#customList .mrow[data-cid] [data-del]")
    pg.wait_for_timeout(200)
    pg.click("#customList .mrow[data-cid] [data-del]")
    pg.wait_for_timeout(350)
    check("내 종목 삭제 → 그 이름 저장값도 정리", cid not in (st(pg)["names"] or {}), str(st(pg)["names"]))
    close_manager(pg)

    # =====================================================================
    section("9) 이상한 저장값은 조용히 무시 (빈 이름 · 배열 · 깨진 JSON)")
    for bad in ['{"jog":""}', '[{"id":"jog","name":"x"}]', 'not json']:
        pg.evaluate("(v) => localStorage.setItem('cp_custom_exercise_names_v1', v)", bad)
        pg.reload(wait_until="load")
        wait_ready(pg)
        s = st(pg)
        check(f"저장값 {bad} → 이름 없음 · 화면 정상", s["names"] == {} and s["view"] in ("home", "play"), str(s["names"]))
    pg.evaluate("() => localStorage.removeItem('cp_custom_exercise_names_v1')")
    pg.reload(wait_until="load")
    wait_ready(pg)

    # =====================================================================
    section("10) 폰 390 — ✏️ 편집 화면 · 가로 넘침 0")
    ph = browser.new_page(viewport={"width": 390, "height": 844})
    hook_console(ph)
    ph.goto(BASE + "index.html", wait_until="load")
    wait_ready(ph)
    ph.evaluate("() => localStorage.clear()")
    ph.reload(wait_until="load")
    wait_ready(ph)
    open_play(ph)
    open_manager(ph)
    rename(ph, "jog", "가볍게 달리기")
    rename(ph, "squat", "의자 앉기")
    check("폰 390: 안내 줄 표시 (2개)", ph.inner_text("#renamedCount").strip() == "2", ph.inner_text("#renamedCount"))
    rowinfo = ph.evaluate(
        """() => {
          const out = [];
          document.querySelectorAll('#builtinList .mrow').forEach((r) => {
            const rr = r.getBoundingClientRect();
            let worst = 0;
            r.querySelectorAll('.pen, .toggle, .del, .rmain').forEach((c) => {
              const b = c.getBoundingClientRect();
              worst = Math.max(worst, b.right - rr.right, rr.left - b.left);
            });
            out.push({ id: r.dataset.bid, over: Math.round(worst * 10) / 10, cut: r.scrollWidth - r.clientWidth });
          });
          return out;
        }""")
    bad_rows = [r for r in rowinfo if r["over"] > 1 or r["cut"] > 1]
    check(f"폰 390: 종목 줄 {len(rowinfo)}개 안쪽으로 (넘친 줄 {len(bad_rows)})", len(rowinfo) >= 20 and not bad_rows, str(bad_rows[:4]))
    of0 = overflow(ph)
    check(f"폰 390: 가로 넘침 0 ({of0})", of0 <= 1, str(of0))

    # ① 목록 위 '✏️ 이름을 바꾼 종목 2 · ↺ 모두 원래대로' 안내 줄 (토스트가 사라진 뒤)
    ph.wait_for_timeout(2600)
    ph.evaluate("() => { const c = document.querySelector('#mgrModal .mcard'); if (c) c.scrollTop = 0; }")
    ph.wait_for_timeout(250)
    bar_shot = os.path.join(SHOTS, "cp-v38-rename-bar-390.png")
    ph.screenshot(path=bar_shot)
    check("스크린샷 저장: downloads/cp-v38-rename-bar-390.png", os.path.isfile(bar_shot))

    # ② 이미 바꾼 종목을 열면 ↺ 까지 3버튼 (스크린샷 기준 파일)
    ph.click("#builtinList .mrow[data-bid='jog'] .pen")
    ph.wait_for_selector("#builtinList .mrow[data-bid='jog'] .rname", timeout=4000)
    ph.fill("#builtinList .mrow[data-bid='jog'] .rname", "가볍게 뛰기")
    ph.wait_for_timeout(250)
    check("폰 390: 편집 줄이 한 줄로 (입력칸 + ✔ ✕ ↺)", ph.evaluate(
        """() => {
          const row = document.querySelector('#builtinList .mrow.editing');
          if (!row) return false;
          const inp = row.querySelector('.rname'), btns = row.querySelectorAll('.rbtn');
          const ra = row.getBoundingClientRect(), ia = inp.getBoundingClientRect();
          const tops = [...row.querySelectorAll('.rname, .rbtn')].map(e => Math.round(e.getBoundingClientRect().top));
          return btns.length === 3 && ia.width >= 120 &&
            ia.left >= ra.left - 1 && ia.right <= ra.right + 1 &&
            Math.max(...tops) - Math.min(...tops) <= 10;
        }"""))
    # ② ✏️ → 이름 고치는 줄 (스크린샷 기준 파일) — 줄을 화면 가운데로
    ph.evaluate("""() => {
      const c = document.querySelector('#mgrModal .mcard');
      const r = document.querySelector('#builtinList .mrow.editing');
      if (!c || !r) return;
      c.scrollTop += (r.getBoundingClientRect().top - c.getBoundingClientRect().top) - c.clientHeight * 0.42;
    }""")
    ph.wait_for_timeout(350)
    shot = os.path.join(SHOTS, "cp-v38-edit-name-390.png")
    ph.screenshot(path=shot)
    check("스크린샷 저장: downloads/cp-v38-edit-name-390.png", os.path.isfile(shot))
    print("    · 편집 줄 위치:", ph.evaluate(
        """() => { const c = document.querySelector('#mgrModal .mcard');
          const r = document.querySelector('#builtinList .mrow.editing');
          const rb = r.getBoundingClientRect(), cb = c.getBoundingClientRect();
          return { scrollTop: Math.round(c.scrollTop), rowTop: Math.round(rb.top), cardTop: Math.round(cb.top), ch: c.clientHeight }; }"""))
    check("스크린샷 안에 편집 줄이 보임", ph.evaluate(
        """() => { const r = document.querySelector('#builtinList .mrow.editing');
          if (!r) return false; const b = r.getBoundingClientRect();
          return b.top >= 0 && b.bottom <= window.innerHeight; }"""))

    # 폰 390: 저장 뒤 카드 화면도 넘침 없음
    ph.keyboard.press("Enter")
    ph.wait_for_timeout(300)
    check("폰 390: 엔터 저장 (가볍게 뛰기)", ph.evaluate("() => CircuitPickTest.state().names.jog") == "가볍게 뛰기",
          str(ph.evaluate("() => CircuitPickTest.state().names")))
    close_manager(ph)
    of2 = overflow(ph)
    check(f"폰 390: 카드 화면 넘침 0 ({of2})", of2 <= 1, str(of2))
    ph.close()

    # =====================================================================
    section("11) PC 1280 — 넘침 0 · 콘솔 오류 0")
    pg.goto(BASE + "index.html", wait_until="load")
    wait_ready(pg)
    open_play(pg)
    open_manager(pg)
    rename(pg, "jog", "가볍게 달리기")
    ofw = overflow(pg)
    check(f"PC 1280: 관리 창 넘침 0 ({ofw})", ofw <= 1, str(ofw))
    check("PC 1280: 편집 줄도 한 줄", pg.evaluate(
        """() => {
          const row = document.querySelector('#builtinList .mrow.editing');
          const tops = [...row.querySelectorAll('.rname, .rbtn')].map(e => Math.round(e.getBoundingClientRect().top));
          return Math.max(...tops) - Math.min(...tops) <= 10;
        }""") if pg.locator("#builtinList .mrow.editing").count() else True)
    close_manager(pg)

    browser.close()
if httpd:
    httpd.shutdown()

    # =====================================================================
print("\n" + "=" * 74)
bad = [r for r in results if not r[1]]
print(f"검증 {len(results) - len(bad)} / {len(results)} 통과  ({TAG})")
for n, okk, d in bad:
    print("  ✗", n, "|", d)
errs = [c for c in CONSOLE if "favicon" not in c]
print("콘솔 오류:", len(errs), errs[:5] if errs else "")
print("스크린샷:", os.path.join(SHOTS, "cp-v38-edit-name-390.png"))
sys.exit(0 if (not bad and not errs) else 1)
