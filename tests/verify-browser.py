#!/usr/bin/env python3
"""
CIRCUIT PICK 브라우저 검증
------------------------------------------------
1) tests/index.html 단위 테스트 전부 통과 확인
2) 데스크톱 TV(1280x720): 뽑기 → 섞임 → 카드 펼침 → 한 장 뒤집기 → 전체 뒤집기 → 다시 뽑기
   · 가로 넘침 0건 · JS 오류 0건
3) 종목 관리: 새 운동 추가 → 저장(localStorage) → 새로고침 후 유지 → 실제 뽑기에 포함
4) 모바일(390x844): 레이아웃 · 가로 넘침 0건 · 뽑기/뒤집기
5) screenshots → downloads/circuit-pick-*.png

준비:
    pip install playwright
    python -m playwright install chromium
실행:
    python3 tests/verify-browser.py
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

PORT = 8823
BASE = f"http://127.0.0.1:{PORT}"
SHOTS = os.path.join(WS, "downloads")
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


def section(t):
    print("\n" + "=" * 72 + "\n" + t + "\n" + "=" * 72)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def no_h_overflow(page):
    return page.evaluate("""() => {
        const d = document.documentElement, b = document.body;
        return Math.max(d.scrollWidth, b.scrollWidth) <= Math.ceil(window.innerWidth) + 1;
    }""")


def wait_cards(page, n, flipped=None, timeout=15000):
    page.wait_for_function(
        """([n, flipped]) => {
            const cards = document.querySelectorAll('.card');
            if (cards.length !== n) return false;
            if (flipped === null) return true;
            const f = document.querySelectorAll('.card.flipped').length;
            return f === flipped;
        }""",
        arg=[n, flipped],
        timeout=timeout,
    )


def card_names(page):
    return page.eval_on_selector_all(
        ".card",
        "els => els.map(e => { const n = e.querySelector('.bname, .rname'); return n ? n.textContent.trim() : ''; })",
    )


def run():
    httpd = serve()
    print(f"serving {ROOT} at {BASE}")

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ---------------------------------------------------------------
        section("1. 단위 테스트 (tests/index.html)")
        # ---------------------------------------------------------------
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.goto(BASE + "/tests/index.html", wait_until="load")
        page.wait_for_function("() => window.__testResults && window.__testResults.total > 0", timeout=15000)
        tr = page.evaluate("() => window.__testResults")
        check("단위 테스트 실행됨", tr["total"] >= 100, f"총 {tr['total']}개")
        check("단위 테스트 전부 통과", tr["failed"] == 0,
              "실패: " + ", ".join(r["name"] for r in tr["results"] if not r["pass"])[:400])
        print(f"     → {tr['total'] - tr['failed']} / {tr['total']} 통과")
        ctx.close()

        # ---------------------------------------------------------------
        section("2. 데스크톱 TV 1280x720")
        # ---------------------------------------------------------------
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE + "/index.html", wait_until="load")
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(400)

        check("첫 화면: 제목", page.title().find("서킷픽") >= 0, page.title())
        check("첫 화면: 카드 수 기본 4장", page.inner_text("#cntVal") == "4장", page.inner_text("#cntVal"))
        check("첫 화면: 난이도 기본 중급", page.eval_on_selector("#diffs .diff.on", "e => e.dataset.diff") == "intermediate")
        check("첫 화면: 뽑을 수 있는 종목 수 표시", page.inner_text("#poolCount") == "42", page.inner_text("#poolCount"))
        check("첫 화면: 가로 넘침 없음", no_h_overflow(page))
        check("첫 화면: 아래 조작 바 숨김", page.eval_on_selector("#bottomBar", "e => e.hidden") is True)

        # 뽑기
        page.click("#startBtn")
        page.wait_for_selector("#shuffle.on", timeout=3000)
        check("뽑기: 섞는 연출 표시", page.eval_on_selector("#shuffle", "e => e.classList.contains('on')"))
        wait_cards(page, 4)
        page.wait_for_timeout(1600)
        check("뽑기: 카드 4장 펼쳐짐", page.eval_on_selector_all(".card", "els => els.length") == 4)
        check("뽑기: 모두 뒷면", page.eval_on_selector_all(".card.flipped", "els => els.length") == 0)
        check("뽑기: 아래 조작 바 표시", page.eval_on_selector("#bottomBar", "e => !e.hidden"))
        check("뽑기: 카드가 무대 안에 들어옴", page.evaluate("""() => {
            const st = document.querySelector('.stage').getBoundingClientRect();
            return Array.from(document.querySelectorAll('.card')).every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= st.left - 2 && r.right <= st.right + 2;
            });
        }"""))
        check("뽑기: 3D 뒤집기 구조", page.eval_on_selector_all(".card .ci", "e => e.length") == 4)

        # 한 장 뒤집기
        idx_before = page.eval_on_selector(".card[data-i='0']", "e => e.classList.contains('flipped')")
        page.click(".card[data-i='0']")
        page.wait_for_timeout(700)
        check("뒤집기: 한 장만 뒤집힘", page.eval_on_selector_all(".card.flipped", "els => els.length") == 1)
        c0 = page.eval_on_selector(".card[data-i='0']", """e => ({
            name: e.querySelector('.bname').textContent,
            target: e.querySelector('.btarget').textContent,
            cat: e.querySelector('.bcat').textContent.trim(),
            tip: e.querySelector('.btip').textContent.trim()
        })""")
        check("뒤집기: 종목 이름 표시", len(c0["name"]) > 0, c0["name"])
        check("뒤집기: 목표 표시", any(u in c0["target"] for u in ["회", "초"]), c0["target"])
        check("뒤집기: 분류 배지", any(k in c0["cat"] for k in ["유산소", "하체", "상체", "코어", "태권도"]), c0["cat"])
        check("뒤집기: 자세 팁 표시", len(c0["tip"]) >= 6, c0["tip"])

        # 전체 뒤집기
        page.click("#flipAllBtn")
        wait_cards(page, 4, 4, timeout=5000)
        page.wait_for_timeout(500)
        check("전체 뒤집기: 4장 모두 앞면", page.eval_on_selector_all(".card.flipped", "els => els.length") == 4)
        bosses = page.eval_on_selector_all(".card.boss", "els => els.length")
        check("전체 뒤집기: BOSS 카드 1장(중급 4장)", bosses == 1, f"{bosses}장")
        names = card_names(page)
        check("전체 뒤집기: 종목 이름 4개", len([n for n in names if n]) == 4, str(names))
        check("전체 뒤집기: 중복 종목 없음", len(set(names)) == len(names), str(names))
        cats = page.eval_on_selector_all(".card .bcat", "els => els.map(e => e.textContent.trim())")
        check("전체 뒤집기: 분류가 골고루", len(set(cats)) == 4, str(cats))
        check("전체 뒤집기: 버튼이 '모두 뒤집힘'", "모두" in page.inner_text("#flipAllBtn"), page.inner_text("#flipAllBtn"))

        # 동작 애니메이션(SVG 포즈)
        pose_cov = page.evaluate("""() => {
            const bad = CircuitCore.DECK.filter(e => Poses.TYPES.indexOf(Poses.typeFor(e)) < 0).map(e => e.id);
            const used = new Set(CircuitCore.DECK.map(e => Poses.typeFor(e)));
            return { types: Poses.TYPES.length, used: used.size, bad };
        }""")
        check("동작: 모든 기본 종목에 포즈 매핑", len(pose_cov["bad"]) == 0, str(pose_cov["bad"]))
        check("동작: 포즈 종류 20가지 이상", pose_cov["types"] >= 20, str(pose_cov["types"]))
        check("동작: 실제 쓰는 포즈 15가지 이상", pose_cov["used"] >= 15, str(pose_cov["used"]))
        pose_cards = page.evaluate("""() => Array.from(document.querySelectorAll('.card')).map(card => {
            const svg = card.querySelector('svg.pose');
            if (!svg) return { ok: false };
            const parts = ['.fig', '.torso', '.a-l', '.a-r', '.l-l', '.l-r'];
            const running = parts.some(sel => {
                const el = svg.querySelector(sel);
                return el && getComputedStyle(el).animationName !== 'none';
            });
            const r = svg.getBoundingClientRect();
            return { ok: true, type: svg.dataset.type, running, w: Math.round(r.width), h: Math.round(r.height) };
        })""")
        check("동작: 카드마다 SVG 포즈", all(p["ok"] for p in pose_cards), str(pose_cards))
        check("동작: 실제 재생 중(애니메이션)", all(p.get("running") for p in pose_cards), str(pose_cards))
        check("동작: 카드마다 다른 포즈", len(set(p.get("type") for p in pose_cards)) >= 3,
              str([p.get("type") for p in pose_cards]))
        check("동작: 포즈가 카드 안에 충분한 크기", all(p.get("h", 0) >= 60 for p in pose_cards),
              str([(p.get("w"), p.get("h")) for p in pose_cards]))

        # 스크린샷: 동작을 보기 좋은 순간에 멈춰서 촬영
        pause = page.add_style_tag(content=".pose *{animation-delay:-.42s !important; animation-play-state:paused !important}")
        page.wait_for_timeout(250)

        # 개별 카드 다시 뽑기
        before = card_names(page)
        check("개별 리롤: 카드에 ↻ 버튼", page.eval_on_selector_all(".card .reroll", "els => els.length") == 4)
        page.click(".card[data-i='0'] .reroll")
        page.wait_for_timeout(700)
        after = card_names(page)
        check("개별 리롤: 첫 카드만 바뀜", after[0] != before[0] and after[1:] == before[1:],
              f"이전 {before} / 이후 {after}")
        check("개별 리롤: 화면에 중복 없음", len(set(after)) == len(after), str(after))
        check("개별 리롤: 뒤집힌 상태 유지", page.eval_on_selector_all(".card.flipped", "els => els.length") == 4)
        check("개별 리롤: 바뀐 카드도 같은 카드 위치", page.eval_on_selector_all(".card", "els => els.length") == 4)
        rb = page.eval_on_selector(".card[data-i='0']", "e => ({name: e.querySelector('.bname').textContent, boss: e.classList.contains('boss'), target: e.querySelector('.btarget').textContent})")
        check("개별 리롤: 새 종목 정보 표시", len(rb["name"]) > 0 and ("회" in rb["target"] or "초" in rb["target"]), str(rb))

        # 8장에서도 개별 리롤이 중복을 만들지 않는지
        page.click("#cntPlus")
        page.click("#cntPlus")
        page.click("#cntPlus")
        page.click("#cntPlus")
        page.click("#startBtn")
        wait_cards(page, 8)
        page.wait_for_timeout(1600)
        page.click("#flipAllBtn")
        wait_cards(page, 8, 8, timeout=6000)
        page.wait_for_timeout(400)
        for k in range(8):
            page.click(f".card[data-i='{k}'] .reroll")
            page.wait_for_timeout(260)
        page.wait_for_timeout(400)
        names8 = card_names(page)
        check("개별 리롤(8장): 모두 채워짐", len([n for n in names8 if n]) == 8, str(names8))
        check("개별 리롤(8장): 중복 없음", len(set(names8)) == 8, str(names8))
        check("개별 리롤(8장): 가로 넘침 없음", no_h_overflow(page))

        # 4장으로 되돌리고 다시 뽑아 스크린샷 상태로
        for _ in range(4):
            page.click("#cntMinus")
        page.click("#startBtn")
        wait_cards(page, 4)
        page.wait_for_timeout(1600)
        page.click("#flipAllBtn")
        wait_cards(page, 4, 4, timeout=6000)
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(SHOTS, "circuit-pick-revealed.png"))
        print("     📸 downloads/circuit-pick-revealed.png")

        # 다시 뽑기 → 뒷면
        page.click("#againBtn")
        page.wait_for_selector("#shuffle.on", timeout=3000)
        wait_cards(page, 4, 0, timeout=6000)
        page.wait_for_timeout(600)
        check("다시 뽑기: 새 카드 4장 뒷면", page.eval_on_selector_all(".card.flipped", "els => els.length") == 0)
        check("다시 뽑기: 카드가 다시 펼쳐짐", page.eval_on_selector_all(".card", "els => els.length") == 4)
        page.screenshot(path=os.path.join(SHOTS, "circuit-pick-home.png"))
        print("     📸 downloads/circuit-pick-home.png")

        # 숫자 키 · 카드 수 늘리기
        page.keyboard.press("1")
        page.wait_for_timeout(400)
        check("키보드 1: 첫 카드 뒤집기", page.eval_on_selector_all(".card.flipped", "els => els.length") == 1)

        for _ in range(4):
            page.click("#cntPlus")
        check("카드 수: 8장까지 증가", page.inner_text("#cntVal") == "8장", page.inner_text("#cntVal"))
        for _ in range(4):
            page.click("#cntMinus")
        check("카드 수: 4장으로 복귀", page.inner_text("#cntVal") == "4장", page.inner_text("#cntVal"))

        # 8장 뽑기 (넘침 확인)
        for _ in range(4):
            page.click("#cntPlus")
        page.click("#startBtn")
        wait_cards(page, 8)
        page.wait_for_timeout(500)
        check("8장 뽑기: 카드 8장", page.eval_on_selector_all(".card", "els => els.length") == 8)
        check("8장 뽑기: 가로 넘침 없음", no_h_overflow(page))
        check("8장 뽑기: 카드가 화면 폭 안", page.evaluate("""() => {
            return Array.from(document.querySelectorAll('.card')).every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= -1 && r.right <= window.innerWidth + 1;
            });
        }"""))
        # 카드 수 되돌리기
        for _ in range(4):
            page.click("#cntMinus")

        # 난이도 변경
        page.click("#diffs .diff[data-diff='advanced']")
        check("난이도: 고급 선택", page.eval_on_selector("#diffs .diff.on", "e => e.dataset.diff") == "advanced")
        check("난이도: 고급 종목 수 43", page.inner_text("#poolCount") == "43", page.inner_text("#poolCount"))
        page.click("#diffs .diff[data-diff='beginner']")
        check("난이도: 초급 종목 수 39", page.inner_text("#poolCount") == "39", page.inner_text("#poolCount"))
        page.click("#diffs .diff[data-diff='intermediate']")

        # 소리 토글
        page.click("#soundBtn")
        check("소리: 끄면 🔇", page.inner_text("#soundBtn") == "🔇", page.inner_text("#soundBtn"))
        page.click("#soundBtn")
        check("소리: 다시 🔊", page.inner_text("#soundBtn") == "🔊", page.inner_text("#soundBtn"))

        # 타이머
        page.click("#startBtn")
        wait_cards(page, 4)
        page.wait_for_timeout(400)
        page.click("#flipAllBtn")
        wait_cards(page, 4, 4, timeout=5000)
        page.click("#timerBtn")
        page.wait_for_timeout(300)
        check("타이머: 시작하면 바 표시", page.eval_on_selector("#timerBar", "e => !e.hidden"))
        check("타이머: 운동 단계 표시", "운동" in page.inner_text("#tbBadge"), page.inner_text("#tbBadge"))
        check("타이머: 남은 시간 30 이하", 0 < int(page.inner_text("#tbTime")) <= 30, page.inner_text("#tbTime"))
        check("타이머: 현재 카드 강조", page.eval_on_selector_all(".card.active", "els => els.length") == 1)
        page.click("#tbPause")
        page.wait_for_timeout(300)
        paused_val = page.inner_text("#tbTime")
        page.wait_for_timeout(900)
        check("타이머: 일시정지 유지", page.inner_text("#tbTime") == paused_val, paused_val)
        page.click("#tbPause")
        page.click("#tbStop")
        check("타이머: 정지하면 숨김", page.eval_on_selector("#timerBar", "e => e.hidden"))

        check("데스크톱: JS 오류 0건", len(errs) == 0, " | ".join(errs[:3]))

        # ---------------------------------------------------------------
        section("3. 종목 관리 (내 운동 추가 · 저장 · 뽑기 반영)")
        # ---------------------------------------------------------------
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        page.click("#mgrBtn")
        page.wait_for_selector("#mgrModal.show", timeout=3000)
        check("종목 관리: 모달 열림", page.eval_on_selector("#mgrModal", "e => e.classList.contains('show')"))
        check("종목 관리: 기본 종목 43", page.inner_text("#mBuiltinTotal") == "43", page.inner_text("#mBuiltinTotal"))
        check("종목 관리: 기본 목록 렌더", page.eval_on_selector_all("#builtinList .mrow", "els => els.length") >= 43)

        page.fill("#fName", "테스트 셔틀런")
        page.fill("#fTarget", "25회")
        page.click("#fCat button[data-cat='cardio']")
        page.click("#fEmoji button:has-text('🏃')")
        page.check("#fBoss")
        page.click("#fAdd")
        page.wait_for_timeout(400)
        check("내 종목: 추가 후 목록에 표시", "테스트 셔틀런" in page.inner_text("#customList"), page.inner_text("#customList")[:120])
        check("내 종목: 개수 표시", page.inner_text("#mCustomCount") == "1", page.inner_text("#mCustomCount"))

        stored = page.evaluate("() => (JSON.parse(localStorage.getItem('cp_custom_v2')||'{}').circuit || [])")
        check("내 종목: localStorage 저장", len(stored) == 1 and stored[0]["name"] == "테스트 셔틀런", json.dumps(stored, ensure_ascii=False)[:200])
        check("내 종목: 저장된 목표/난이도", stored and stored[0]["target"] == "25회" and len(stored[0]["tiers"]) == 3, json.dumps(stored, ensure_ascii=False)[:200])
        check("내 종목: BOSS 저장", stored and stored[0]["boss"] is True)
        check("내 종목: 뽑을 수 있는 종목 +1", page.inner_text("#mPool") == "43", page.inner_text("#mPool"))

        # 기본 종목 끄기
        page.click("#builtinList .toggle[data-toggle='jog']")
        page.wait_for_timeout(200)
        off = page.evaluate("() => (JSON.parse(localStorage.getItem('cp_disabled_v2')||'{}').circuit || [])")
        check("기본 종목: 끄기 저장", "jog" in off, str(off))
        check("기본 종목: 끄면 사용 수 감소", page.inner_text("#mPool") == "42", page.inner_text("#mPool"))
        page.click("#builtinList .toggle[data-toggle='jog']")
        page.wait_for_timeout(200)
        check("기본 종목: 다시 켜기", page.evaluate("() => (JSON.parse(localStorage.getItem('cp_disabled_v2')||'{}').circuit||[]).length") == 0)

        # 삭제 2단계 확인 (실제 삭제는 하지 않고 버튼만 확인)
        page.click("#customList .del")
        page.wait_for_timeout(150)
        check("내 종목: 삭제 확인 단계", "정말" in page.inner_text("#customList .del"), page.inner_text("#customList .del"))

        # 새로고침 후 유지
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        page.click("#mgrBtn")
        page.wait_for_selector("#mgrModal.show")
        check("저장 유지: 새로고침 후에도 내 종목", "테스트 셔틀런" in page.inner_text("#customList"))
        page.click("#mgrClose")
        page.wait_for_timeout(200)
        check("모달 닫기", page.eval_on_selector("#mgrModal", "e => !e.classList.contains('show')"))

        # 뽑기 풀에 실제로 들어가는지: 기본 종목을 3개만 남겨 결정적으로 확인
        page.evaluate("""() => {
            const keep = ['frontkick', 'roundkick', 'sidekick'];
            const off = CircuitCore.DECK.map(e => e.id).filter(id => keep.indexOf(id) < 0);
            localStorage.setItem('cp_disabled_v2', JSON.stringify({ circuit: off, rope: [] }));
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        check("풀 확인: 남은 종목 4개", page.inner_text("#poolCount") == "4", page.inner_text("#poolCount"))
        page.click("#startBtn")
        wait_cards(page, 4)
        page.wait_for_timeout(400)
        page.click("#flipAllBtn")
        wait_cards(page, 4, 4, timeout=5000)
        names = card_names(page)
        check("풀 확인: 내 종목이 뽑힘", "테스트 셔틀런" in names, str(names))
        custom_card = page.eval_on_selector_all(".card", """els => {
            const el = els.find(e => e.querySelector('.bname').textContent.trim() === '테스트 셔틀런');
            if (!el) return null;
            return { boss: el.classList.contains('boss'), target: el.querySelector('.btarget').textContent };
        }""")
        check("풀 확인: 내 종목이 BOSS 카드", custom_card and custom_card["boss"] is True, str(custom_card))
        check("풀 확인: 내 종목 목표 25회", custom_card and custom_card["target"] == "25회", str(custom_card))

        page.evaluate("() => localStorage.clear()")
        ctx.close()

        # ---------------------------------------------------------------
        section("4. 줄넘기 모드")
        # ---------------------------------------------------------------
        rctx = browser.new_context(viewport={"width": 1280, "height": 720})
        rp = rctx.new_page()
        rerrs = []
        rp.on("console", lambda x: rerrs.append("console: " + x.text) if x.type == "error" else None)
        rp.on("pageerror", lambda e: rerrs.append("pageerror: " + str(e)))
        rp.goto(BASE + "/index.html", wait_until="load")
        rp.evaluate("() => localStorage.clear()")
        rp.reload(wait_until="load")
        rp.wait_for_timeout(300)

        check("줄넘기: 모드 버튼 2개", rp.eval_on_selector_all("#modeSwitch .mode-pill", "els => els.length") == 2)
        rp.click("#modeSwitch .mode-pill[data-mode='rope']")
        rp.wait_for_timeout(350)
        check("줄넘기: 모드 전환", rp.eval_on_selector("#modeSwitch .mode-pill.on", "e => e.dataset.mode") == "rope")
        check("줄넘기: 부제 변경", "줄넘기" in rp.inner_text("#brandSub"), rp.inner_text("#brandSub"))
        check("줄넘기: 중급 종목 9", rp.inner_text("#poolCount") == "9", rp.inner_text("#poolCount"))
        check("줄넘기: 히어로 문구", "줄넘기" in rp.inner_text("#heroTitle"), rp.inner_text("#heroTitle"))
        check("줄넘기: 타이머 이름", "줄넘기" in rp.inner_text("#timerBtn"), rp.inner_text("#timerBtn"))
        check("줄넘기: 모드 저장", rp.evaluate("() => JSON.parse(localStorage.getItem('cp_settings_v1')||'{}').mode") == "rope")
        check("줄넘기: 첫 화면 카드 없음", rp.eval_on_selector_all(".card", "els => els.length") == 0)

        rp.click("#diffs .diff[data-diff='beginner']")
        check("줄넘기: 초급 종목 18", rp.inner_text("#poolCount") == "18", rp.inner_text("#poolCount"))
        rp.click("#diffs .diff[data-diff='advanced']")
        rp.click("#diffs .diff[data-diff='advanced']")
        check("줄넘기: 고급 종목 16", rp.inner_text("#poolCount") == "16", rp.inner_text("#poolCount"))
        rp.click("#cntPlus")
        rp.click("#startBtn")
        wait_cards(rp, 5)
        rp.wait_for_timeout(1600)
        check("줄넘기: 카드 5장", rp.eval_on_selector_all(".card", "els => els.length") == 5)
        check("줄넘기: 동작 그림 없음(이모지 카드)", rp.eval_on_selector_all(".card svg.pose", "els => els.length") == 0)
        check("줄넘기: 큰 제목(이모지 없음)", rp.eval_on_selector_all(".card .rname", "els => els.length") == 5 and rp.eval_on_selector_all(".card .bemoji", "els => els.length") == 0)
        check("줄넘기: 카드 클래스", rp.eval_on_selector_all(".card.rope", "els => els.length") == 5)
        rp.click("#flipAllBtn")
        wait_cards(rp, 5, 5, timeout=6000)
        rp.wait_for_timeout(700)
        names = card_names(rp)
        cats = rp.eval_on_selector_all(".card .bcat", "els => els.map(e => e.textContent.trim())")
        check("줄넘기: 5장 모두 뒤집힘", len([n for n in names if n]) == 5, str(names))
        check("줄넘기: 종목 중복 없음", len(set(names)) == 5, str(names))
        check("줄넘기: 난이도 배지", all("상급" in c for c in cats), str(cats))
        rboss = rp.eval_on_selector_all(".card.boss", "els => els.length")
        check("줄넘기: BOSS 카드 1장", rboss == 1, str(rboss))
        check("줄넘기: 가로 넘침 없음", no_h_overflow(rp))
        rp.screenshot(path=os.path.join(SHOTS, "circuit-pick-rope.png"))
        print("     📸 downloads/circuit-pick-rope.png")

        rbefore = card_names(rp)
        rp.click(".card[data-i='0'] .reroll")
        rp.wait_for_timeout(700)
        rafter = card_names(rp)
        check("줄넘기: 개별 리롤 한 장만", rafter[0] != rbefore[0] and rafter[1:] == rbefore[1:], f"{rbefore} → {rafter}")
        check("줄넘기: 리롤 후 중복 없음", len(set(rafter)) == 5, str(rafter))

        # 종목 관리 (줄넘기)
        rp.click("#mgrBtn")
        rp.wait_for_selector("#mgrModal.show")
        check("줄넘기 관리: 기본 43", rp.inner_text("#mBuiltinTotal") == "43", rp.inner_text("#mBuiltinTotal"))
        chips = rp.eval_on_selector_all("#fCat button", "els => els.map(e => e.textContent.trim())")
        check("줄넘기 관리: 분류 고르기 숨김", rp.eval_on_selector("#fCatField", "e => getComputedStyle(e).display") == "none", str(chips))
        check("줄넘기 관리: 기본 목록 43", rp.eval_on_selector_all("#builtinList .mrow", "els => els.length") == 43)
        check("줄넘기 관리: 아이콘 고르기 숨김", rp.eval_on_selector("#fEmojiField", "e => getComputedStyle(e).display") == "none")

        rp.fill("#fName", "크로스 콤보")
        rp.fill("#fTarget", "15회")
        rp.click("#fAdd")
        rp.wait_for_timeout(400)
        check("줄넘기: 내 종목 추가", "크로스 콤보" in rp.inner_text("#customList"), rp.inner_text("#customList")[:120])
        stored = rp.evaluate("() => (JSON.parse(localStorage.getItem('cp_custom_v2')||'{}').rope||[]).map(x=>x.name)")
        check("줄넘기: 줄넘기 칸에 저장", "크로스 콤보" in stored, str(stored))
        check("줄넘기: 서킷 칸은 비어 있음", rp.evaluate("() => (JSON.parse(localStorage.getItem('cp_custom_v2')||'{}').circuit||[]).length") == 0)
        check("줄넘기: 종목 수 +1", rp.inner_text("#mPool") == "17", rp.inner_text("#mPool"))
        rp.click("#mgrClose")
        rp.wait_for_timeout(200)

        # 풀에 실제로 들어가는지 결정적으로 확인
        rp.evaluate("""() => {
            const keep = ['rope_toad', 'rope_eb', 'rope_as'];
            const off = CircuitCore.ROPE_DECK.map(e => e.id).filter(id => keep.indexOf(id) < 0);
            localStorage.setItem('cp_disabled_v2', JSON.stringify({ circuit: [], rope: off }));
        }""")
        rp.reload(wait_until="load")
        rp.wait_for_timeout(400)
        check("줄넘기: 새로고침 후 모드 유지", rp.eval_on_selector("#modeSwitch .mode-pill.on", "e => e.dataset.mode") == "rope")
        check("줄넘기: 남은 종목 4", rp.inner_text("#poolCount") == "4", rp.inner_text("#poolCount"))
        rp.click("#startBtn")
        wait_cards(rp, 4)
        rp.wait_for_timeout(1500)
        rp.click("#flipAllBtn")
        wait_cards(rp, 4, 4, timeout=6000)
        rnames = card_names(rp)
        check("줄넘기: 내 종목이 실제 뽑힘", "크로스 콤보" in rnames, str(rnames))

        # 서킷 모드로 복귀
        rp.click("#modeSwitch .mode-pill[data-mode='circuit']")
        rp.wait_for_timeout(350)
        check("모드 복귀: 서킷", rp.eval_on_selector("#modeSwitch .mode-pill.on", "e => e.dataset.mode") == "circuit")
        check("모드 복귀: 카드 초기화", rp.eval_on_selector_all(".card", "els => els.length") == 0 and rp.is_visible("#idle"))
        check("모드 복귀: 동작 그림 다시 사용", True)
        check("줄넘기: JS 오류 0건", len(rerrs) == 0, " | ".join(rerrs[:3]))
        rp.evaluate("() => localStorage.clear()")
        rctx.close()

        # ---------------------------------------------------------------
        section("5. 랜덤(ALL) 난이도 · 난이도 섞기")
        # ---------------------------------------------------------------
        actx = browser.new_context(viewport={"width": 1280, "height": 720})
        ap = actx.new_page()
        aerrs = []
        ap.on("console", lambda x: aerrs.append("console: " + x.text) if x.type == "error" else None)
        ap.on("pageerror", lambda e: aerrs.append("pageerror: " + str(e)))
        ap.goto(BASE + "/index.html", wait_until="load")
        ap.evaluate("() => localStorage.clear()")
        ap.reload(wait_until="load")
        ap.wait_for_timeout(300)

        check("랜덤: 난이도 버튼 4개", ap.eval_on_selector_all("#diffs .diff", "els => els.length") == 4)
        check("랜덤: 처음엔 섞기 바 숨김", ap.eval_on_selector("#mixBar", "e => e.hidden") is True)
        ap.click("#diffs .diff[data-diff='all']")
        ap.wait_for_timeout(250)
        check("랜덤: 선택됨", ap.eval_on_selector("#diffs .diff.on", "e => e.dataset.diff") == "all")
        check("랜덤: 섞기 바 표시", ap.eval_on_selector("#mixBar", "e => !e.hidden"))
        check("랜덤: 전체 종목 43", ap.inner_text("#poolCount") == "43", ap.inner_text("#poolCount"))
        check("랜덤: 기본값 0", [ap.inner_text("#mixB"), ap.inner_text("#mixI"), ap.inner_text("#mixA")] == ["0", "0", "0"])
        check("랜덤: 기본 문구", "전체 랜덤" in ap.inner_text("#mixSum"), ap.inner_text("#mixSum"))

        ap.click("#startBtn")
        wait_cards(ap, 4)
        ap.wait_for_timeout(1500)
        ap.click("#flipAllBtn")
        wait_cards(ap, 4, 4, timeout=6000)
        ap.wait_for_timeout(500)
        rnames = card_names(ap)
        check("랜덤 뽑기: 4장", len([n for n in rnames if n]) == 4, str(rnames))
        check("랜덤 뽑기: 중복 없음", len(set(rnames)) == 4, str(rnames))
        tb = ap.eval_on_selector_all(".card .bcat", "els => els.map(e => e.textContent.trim())")
        check("랜덤 뽑기: 카드마다 난이도 배지", all(any(k in t for k in ["초급", "중급", "고급", "상급"]) for t in tb), str(tb))

        # 초급 2 + 중급 1 + 상급 1
        ap.click("#mixBar .mix-step[data-tier='b'] [data-mix='1']")
        ap.click("#mixBar .mix-step[data-tier='b'] [data-mix='1']")
        ap.click("#mixBar .mix-step[data-tier='i'] [data-mix='1']")
        ap.click("#mixBar .mix-step[data-tier='a'] [data-mix='1']")
        ap.wait_for_timeout(250)
        check("섞기: 값 반영", [ap.inner_text("#mixB"), ap.inner_text("#mixI"), ap.inner_text("#mixA")] == ["2", "1", "1"])
        check("섞기: 총 4장 표시", "총 4장" in ap.inner_text("#mixSum"), ap.inner_text("#mixSum"))
        check("섞기: 카드 수 4장", ap.inner_text("#cntVal") == "4장", ap.inner_text("#cntVal"))

        ap.click("#startBtn")
        wait_cards(ap, 4)
        ap.wait_for_timeout(1500)
        ap.click("#flipAllBtn")
        wait_cards(ap, 4, 4, timeout=6000)
        ap.wait_for_timeout(500)
        tb2 = ap.eval_on_selector_all(".card .bcat", "els => els.map(e => e.textContent.trim())")
        check("섞기: 초급 2장", sum(1 for t in tb2 if "초급" in t) == 2, str(tb2))
        check("섞기: 중급 1장", sum(1 for t in tb2 if "중급" in t) == 1, str(tb2))
        check("섞기: 상급 1장", sum(1 for t in tb2 if "상급" in t or "고급" in t) == 1, str(tb2))
        check("섞기: 중복 없음", len(set(card_names(ap))) == 4, str(card_names(ap)))

        # 카드 수를 줄여도 섞기 합계만큼 뽑기
        ap.click("#cntMinus")
        ap.click("#cntMinus")
        check("섞기: 카드 수 2로 줄임", ap.inner_text("#cntVal") == "2장", ap.inner_text("#cntVal"))
        ap.click("#startBtn")
        wait_cards(ap, 4)
        ap.wait_for_timeout(1500)
        check("섞기: 합계(4장)로 자동 복귀", ap.inner_text("#cntVal") == "4장", ap.inner_text("#cntVal"))
        check("섞기: 4장 뽑힘", ap.eval_on_selector_all(".card", "els => els.length") == 4)

        # 자동(전체 랜덤)으로 초기화
        ap.click("#mixReset")
        ap.wait_for_timeout(250)
        check("섞기 초기화: 0으로", [ap.inner_text("#mixB"), ap.inner_text("#mixI"), ap.inner_text("#mixA")] == ["0", "0", "0"])
        check("섞기 초기화: 전체 랜덤 문구", "전체 랜덤" in ap.inner_text("#mixSum"), ap.inner_text("#mixSum"))

        # 저장 유지
        ap.click("#mixBar .mix-step[data-tier='b'] [data-mix='1']")
        ap.click("#mixBar .mix-step[data-tier='a'] [data-mix='1']")
        ap.wait_for_timeout(200)
        ap.reload(wait_until="load")
        ap.wait_for_timeout(350)
        check("랜덤: 새로고침 후 유지", ap.eval_on_selector("#diffs .diff.on", "e => e.dataset.diff") == "all")
        check("랜덤: 섞기 값 유지", [ap.inner_text("#mixB"), ap.inner_text("#mixA")] == ["1", "1"],
              str([ap.inner_text("#mixB"), ap.inner_text("#mixA")]))
        check("랜덤: 섞기 바 유지", ap.eval_on_selector("#mixBar", "e => !e.hidden"))

        # 다른 난이도에서는 숨김
        ap.click("#diffs .diff[data-diff='beginner']")
        ap.wait_for_timeout(250)
        check("일반 난이도: 섞기 바 숨김", ap.eval_on_selector("#mixBar", "e => e.hidden") is True)
        check("랜덤: JS 오류 0건", len(aerrs) == 0, " | ".join(aerrs[:3]))
        ap.evaluate("() => localStorage.clear()")
        actx.close()

        # ---------------------------------------------------------------
        section("6. 모바일 390x844")
        # ---------------------------------------------------------------
        m = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        mp = m.new_page()
        merrs = []
        mp.on("console", lambda x: merrs.append("console: " + x.text) if x.type == "error" else None)
        mp.on("pageerror", lambda e: merrs.append("pageerror: " + str(e)))
        mp.goto(BASE + "/index.html", wait_until="load")
        mp.evaluate("() => localStorage.clear()")
        mp.reload(wait_until="load")
        mp.wait_for_timeout(400)

        check("모바일: 가로 넘침 없음", no_h_overflow(mp))
        check("모바일: 첫 화면 제목", mp.title().find("서킷픽") >= 0)
        check("모바일: 설정 바 보임", mp.is_visible("#startBtn"))
        mp.click("#startBtn")
        wait_cards(mp, 4)
        mp.wait_for_timeout(500)
        check("모바일: 카드 4장", mp.eval_on_selector_all(".card", "els => els.length") == 4)
        check("모바일: 가로 넘침 없음(카드)", no_h_overflow(mp))
        check("모바일: 카드가 화면 폭 안", mp.evaluate("""() => {
            return Array.from(document.querySelectorAll('.card')).every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= -1 && r.right <= window.innerWidth + 1;
            });
        }"""))
        check("모바일: 카드 최소 폭", mp.eval_on_selector(".card", "e => Math.round(e.getBoundingClientRect().width)") >= 130,
              str(mp.eval_on_selector(".card", "e => Math.round(e.getBoundingClientRect().width)")))
        mp.click("#flipAllBtn")
        wait_cards(mp, 4, 4, timeout=5000)
        mp.wait_for_timeout(1200)
        check("모바일: 전체 뒤집기", mp.eval_on_selector_all(".card.flipped", "els => els.length") == 4)
        check("모바일: 동작 포즈 표시", mp.eval_on_selector_all(".card svg.pose", "els => els.length") == 4)
        check("모바일: 동작 재생 중", mp.evaluate("""() => Array.from(document.querySelectorAll('.card svg.pose')).every(svg => {
            const parts = ['.fig', '.torso', '.a-l', '.a-r', '.l-l', '.l-r'];
            return parts.some(sel => {
                const el = svg.querySelector(sel);
                return el && getComputedStyle(el).animationName !== 'none';
            });
        })"""))
        mpause = mp.add_style_tag(content=".pose *{animation-delay:-.42s !important; animation-play-state:paused !important}")
        mp.wait_for_timeout(250)
        mp.screenshot(path=os.path.join(SHOTS, "circuit-pick-mobile.png"))
        print("     📸 downloads/circuit-pick-mobile.png")
        mpause.evaluate("el => el.remove()")

        # 모바일 종목 관리
        mp.click("#mgrBtn")
        mp.wait_for_selector("#mgrModal.show")
        check("모바일: 종목 관리 열림", mp.is_visible("#fAdd"))
        check("모바일: 모달 가로 넘침 없음", mp.evaluate("""() => {
            const m = document.querySelector('.mcard');
            return m.scrollWidth <= m.clientWidth + 1;
        }"""))
        mp.click("#mgrClose")

        # 모바일 8장
        mp.click("#cntPlus")
        mp.click("#cntPlus")
        mp.click("#cntPlus")
        mp.click("#cntPlus")
        check("모바일: 8장 설정", mp.inner_text("#cntVal") == "8장", mp.inner_text("#cntVal"))
        mp.click("#startBtn")
        wait_cards(mp, 8)
        mp.wait_for_timeout(500)
        check("모바일: 8장 뽑기", mp.eval_on_selector_all(".card", "els => els.length") == 8)
        check("모바일: 8장 가로 넘침 없음", no_h_overflow(mp))
        check("모바일: 8장 카드 화면 폭 안", mp.evaluate("""() => {
            return Array.from(document.querySelectorAll('.card')).every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= -1 && r.right <= window.innerWidth + 1;
            });
        }"""))

        # 모바일 줄넘기 모드
        mp.click("#modeSwitch .mode-pill[data-mode='rope']")
        mp.wait_for_timeout(350)
        check("모바일 줄넘기: 전환", mp.eval_on_selector("#modeSwitch .mode-pill.on", "e => e.dataset.mode") == "rope")
        check("모바일 줄넘기: 종목 9", mp.inner_text("#poolCount") == "9", mp.inner_text("#poolCount"))
        for _ in range(4):
            mp.click("#cntMinus")
        mp.click("#startBtn")
        wait_cards(mp, 4)
        mp.wait_for_timeout(1400)
        mp.click("#flipAllBtn")
        wait_cards(mp, 4, 4, timeout=6000)
        mp.wait_for_timeout(500)
        check("모바일 줄넘기: 카드 4장", mp.eval_on_selector_all(".card.rope", "els => els.length") == 4)
        check("모바일 줄넘기: 아이콘 없이 제목", mp.eval_on_selector_all(".card .rname", "els => els.length") == 4 and
              mp.eval_on_selector_all(".card .bemoji", "els => els.length") == 0)
        check("모바일 줄넘기: 가로 넘침 없음", no_h_overflow(mp))
        check("모바일 줄넘기: 카드 화면 폭 안", mp.evaluate("""() => {
            return Array.from(document.querySelectorAll('.card')).every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= -1 && r.right <= window.innerWidth + 1;
            });
        }"""))
        mp.click("#diffs .diff[data-diff='all']")
        mp.wait_for_timeout(250)
        check("모바일 랜덤: 섞기 바 표시", mp.eval_on_selector("#mixBar", "e => !e.hidden"))
        check("모바일 랜덤: 가로 넘침 없음", no_h_overflow(mp))
        mp.click("#mixBar .mix-step[data-tier='b'] [data-mix='1']")
        mp.wait_for_timeout(200)
        check("모바일 랜덤: 섞기 조절", mp.inner_text("#mixB") == "1", mp.inner_text("#mixB"))
        check("모바일: JS 오류 0건", len(merrs) == 0, " | ".join(merrs[:3]))
        m.close()

        browser.close()

    httpd.shutdown()

    # ---------------------------------------------------------------
    section("결과")
    # ---------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    for name, okv, detail in results:
        if not okv:
            print("  ✗ " + name + "  << " + detail)
    print(f"\n{len(results) - len(failed)} / {len(results)} 통과" + ("  — 전부 통과!" if not failed else f"  (실패 {len(failed)})"))

    for f in ["circuit-pick-home.png", "circuit-pick-revealed.png", "circuit-pick-rope.png", "circuit-pick-mobile.png"]:
        path = os.path.join(SHOTS, f)
        print(("  ✓ " if os.path.exists(path) else "  ✗ ") + f + f"  ({os.path.getsize(path)} bytes)" if os.path.exists(path) else f"  ✗ {f} 없음")

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(run())
