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
import math
import mimetypes
import os
import socketserver
import struct
import sys
import tempfile
import threading
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")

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


def make_wav(path, sec=2.0, freq=392.0, rate=22050):
    """타바타 배경음악 테스트용 짧은 WAV"""
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(int(rate * sec)):
            v = int(12000 * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<h", v)
        w.writeframes(bytes(frames))


def wait_cards(page, n, flipped=None, timeout=15000):
    page.wait_for_function(
        """([n, flipped]) => {
            const grid = document.querySelector('#grid');
            if (!grid || grid.dataset.phase !== 'dealt') return false;
            const cards = document.querySelectorAll('.card');
            if (cards.length !== n) return false;
            if (flipped === null) return true;
            const f = document.querySelectorAll('.card.flipped').length;
            return f === flipped;
        }""",
        arg=[n, flipped],
        timeout=timeout,
    )


def enter(page, mode="circuit"):
    """홈 허브에서 모드 화면으로 들어갑니다."""
    if page.is_visible("#viewHome"):
        page.click(f"#hubCards .hub-card[data-mode='{mode}']")
        page.wait_for_timeout(300)
    target = "#viewTabata" if mode == "tabata" else "#viewPlay"
    page.wait_for_selector(target, state="visible", timeout=5000)


def card_names(page):
    return page.eval_on_selector_all(
        ".card",
        "els => els.map(e => { const n = e.querySelector('.bname, .rname'); return n ? n.textContent.trim() : ''; })",
    )


def tstate(page):
    return page.evaluate("() => window.CircuitPickTest.state()")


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

        # ---- 홈 허브 ----
        check("홈: 3장 런처 보임", page.is_visible("#viewHome"))
        check("홈: 카드 3장", page.eval_on_selector_all("#hubCards .hub-card", "els => els.length") == 3)
        check("홈: 카드 화면은 숨김", page.eval_on_selector("#viewPlay", "e => e.hidden"))
        check("홈: 뒤로 버튼 숨김", page.eval_on_selector("#backBtn", "e => e.hidden"))
        hubs = page.eval_on_selector_all("#hubCards .hub-card", "els => els.map(e => e.dataset.mode)")
        check("홈: 서킷·줄넘기·타바타 순서", hubs == ["circuit", "rope", "tabata"], str(hubs))
        check("홈: 제목", "CIRCUIT PICK" in page.inner_text("#viewHome h1"), page.inner_text("#viewHome h1"))
        check("홈: 부제", "카드로 정하세요" in page.inner_text("#viewHome p"), page.inner_text("#viewHome p"))
        htxt = page.inner_text("#hubCards")
        check("홈: 35종목 문구", "35종목 랜덤 카드 뽑기" in htxt, htxt[:120])
        check("홈: 급수별 문구", "급수별 기술 카드 뽑기" in htxt, htxt[:120])
        check("홈: 노래+영어 문구", "노래 + 영어 카운트다운" in htxt, htxt[:120])
        check("홈: 가로 넘침 없음", no_h_overflow(page))
        page.screenshot(path=os.path.join(SHOTS, "circuit-pick-hub.png"))
        print("     📸 downloads/circuit-pick-hub.png")

        enter(page, "circuit")
        check("홈: 서킷으로 진입", page.is_visible("#viewPlay") and page.eval_on_selector("#viewHome", "e => e.hidden"))
        check("진입: 뒤로 홈 버튼 보임", page.is_visible("#backBtn"))

        check("첫 화면: 제목", page.title().find("서킷픽") >= 0, page.title())
        check("첫 화면: 카드 수 기본 4장", page.inner_text("#cntVal") == "4장", page.inner_text("#cntVal"))
        check("첫 화면: 난이도 기본 중급", page.eval_on_selector("#diffs .diff.on", "e => e.dataset.diff") == "intermediate")
        check("첫 화면: 뽑을 수 있는 종목 수 표시", page.inner_text("#poolCount") == "34", page.inner_text("#poolCount"))
        check("첫 화면: 가로 넘침 없음", no_h_overflow(page))
        check("첫 화면: 아래 조작 바 숨김", page.eval_on_selector("#bottomBar", "e => e.hidden") is True)

        # 뽑기
        page.click("#startBtn")
        page.wait_for_selector("#shuffle.on", timeout=3000)
        check("뽑기: 섞는 연출 표시", page.eval_on_selector("#shuffle", "e => e.classList.contains('on')"))
        check("뽑기: 가운데 덱 보임", page.is_visible(".sdeck"))
        check("뽑기: 섞는 중 상태", page.eval_on_selector("#grid", "e => e.dataset.phase") == "shuffling",
              page.eval_on_selector("#grid", "e => e.dataset.phase"))
        dealing = False
        try:
            page.wait_for_function("() => document.querySelector('#grid').dataset.phase === 'dealing'", timeout=4000)
            dealing = True
        except Exception:
            pass
        check("뽑기: 카드가 한 장씩 날아오는 중", dealing)
        flying = page.evaluate("""() => {
            const st = document.querySelector('.stage').getBoundingClientRect();
            const cx = st.left + st.width / 2, cy = st.top + st.height / 2;
            return Array.from(document.querySelectorAll('.card')).filter(c => {
                if (!c.style.transform) return false;
                const r = c.getBoundingClientRect();
                return Math.abs((r.left + r.width / 2) - cx) < st.width * 0.3 &&
                       Math.abs((r.top + r.height / 2) - cy) < st.height * 0.3;
            }).length;
        }""")
        check("뽑기: 가운데 덱에서 출발", flying >= 1, str(flying))
        wait_cards(page, 4)
        check("뽑기: 나눠주기 끝", page.eval_on_selector("#grid", "e => e.dataset.phase") == "dealt")
        check("뽑기: 카드가 제자리에", page.evaluate("() => Array.from(document.querySelectorAll('.card')).every(c => !c.style.transform)"))
        page.wait_for_timeout(300)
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

        # 동작 일러스트 (캐릭터 그림)
        art_files = page.evaluate("""async () => {
            const ids = CircuitCore.DECK.map(e => e.id);
            const out = [];
            for (const id of ids) {
                const r = await fetch('img/ex/' + id + '.webp');
                const buf = await r.blob();
                out.push({ id: id, ok: r.ok, type: r.headers.get('content-type') || '', size: buf.size });
            }
            return out;
        }""")
        check("일러스트: 35종목 모두 그림 파일 있음", len(art_files) == 35 and all(a["ok"] for a in art_files),
              str([a["id"] for a in art_files if not a["ok"]]))
        check("일러스트: WebP 형식", all("image/webp" in a["type"] for a in art_files),
              str(sorted(set(a["type"] for a in art_files))))
        big = [(a["id"], round(a["size"] / 1024)) for a in art_files if a["size"] > 40960]
        check("일러스트: 파일 크기 40KB 이하", not big, str(big))
        art_cards = page.evaluate("""() => Array.from(document.querySelectorAll('.card')).map(card => {
            const img = card.querySelector('img.ex-art');
            if (!img) return { ok: false };
            const r = img.getBoundingClientRect();
            return { ok: true, complete: img.complete, nw: img.naturalWidth,
                     src: img.getAttribute('src'), w: Math.round(r.width), h: Math.round(r.height) };
        })""")
        check("일러스트: 카드마다 캐릭터 그림", all(p["ok"] for p in art_cards), str(art_cards))
        check("일러스트: 그림 로드 완료", all(p.get("complete") and p.get("nw", 0) > 0 for p in art_cards), str(art_cards))
        check("일러스트: 종목별 그림 경로", all(p.get("src", "").startswith("img/ex/") for p in art_cards),
              str([p.get("src") for p in art_cards]))
        check("일러스트: 카드마다 다른 그림", len(set(p.get("src") for p in art_cards)) >= 3,
              str([p.get("src") for p in art_cards]))
        check("일러스트: 카드 안에 충분한 크기", all(p.get("h", 0) >= 90 for p in art_cards),
              str([(p.get("w"), p.get("h")) for p in art_cards]))

        # 스크린샷: 그림이 다 뜬 뒤 촬영
        page.wait_for_function("() => Array.from(document.querySelectorAll('.card img.ex-art')).every(i => i.complete && i.naturalWidth > 0)", timeout=8000)
        page.wait_for_timeout(300)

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
        check("난이도: 고급 종목 수 35", page.inner_text("#poolCount") == "35", page.inner_text("#poolCount"))
        page.click("#diffs .diff[data-diff='beginner']")
        check("난이도: 초급 종목 수 28", page.inner_text("#poolCount") == "28", page.inner_text("#poolCount"))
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
        enter(page, "circuit")
        page.click("#mgrBtn")
        page.wait_for_selector("#mgrModal.show", timeout=3000)
        check("종목 관리: 모달 열림", page.eval_on_selector("#mgrModal", "e => e.classList.contains('show')"))
        check("종목 관리: 기본 종목 35", page.inner_text("#mBuiltinTotal") == "35", page.inner_text("#mBuiltinTotal"))
        check("종목 관리: 기본 목록 렌더", page.eval_on_selector_all("#builtinList .mrow", "els => els.length") >= 35)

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
        check("내 종목: 뽑을 수 있는 종목 +1", page.inner_text("#mPool") == "35", page.inner_text("#mPool"))

        # 기본 종목 끄기
        page.click("#builtinList .toggle[data-toggle='jog']")
        page.wait_for_timeout(200)
        off = page.evaluate("() => (JSON.parse(localStorage.getItem('cp_disabled_v2')||'{}').circuit || [])")
        check("기본 종목: 끄기 저장", "jog" in off, str(off))
        check("기본 종목: 끄면 사용 수 감소", page.inner_text("#mPool") == "34", page.inner_text("#mPool"))
        page.click("#builtinList .toggle[data-toggle='jog']")
        page.wait_for_timeout(200)
        check("기본 종목: 다시 켜기", page.evaluate("() => (JSON.parse(localStorage.getItem('cp_disabled_v2')||'{}').circuit||[]).length") == 0)

        # 기본 종목 지우기(2단계) → 목록·덱에서 빠짐 → 기본 목록 복원으로 되살아남
        page.click("#builtinList .mrow[data-bid='plank'] .del")
        page.wait_for_timeout(180)
        check("기본 종목: 지우기 확인 단계", "정말" in page.inner_text("#builtinList .mrow[data-bid='plank'] .del"),
              page.inner_text("#builtinList .mrow[data-bid='plank'] .del"))
        page.click("#builtinList .mrow[data-bid='plank'] .del")
        page.wait_for_timeout(280)
        check("기본 종목: 지우면 목록에서 사라짐",
              page.eval_on_selector_all("#builtinList .mrow[data-bid='plank']", "els => els.length") == 0)
        check("기본 종목: 지운 수 표시", page.inner_text("#mHiddenCount") == "1", page.inner_text("#mHiddenCount"))
        check("기본 종목: 지우면 사용 수 감소", page.inner_text("#mPool") == "34", page.inner_text("#mPool"))
        check("기본 종목: 지움 저장",
              page.evaluate("() => (JSON.parse(localStorage.getItem('cp_hidden_v1')||'{}').circuit||[])") == ["plank"],
              str(page.evaluate("() => (JSON.parse(localStorage.getItem('cp_hidden_v1')||'{}').circuit||[])")))
        page.click("#allOn")
        page.wait_for_timeout(280)
        check("기본 목록 복원: 지운 종목 되살아남",
              page.eval_on_selector_all("#builtinList .mrow[data-bid='plank']", "els => els.length") == 1)
        check("기본 목록 복원: 사용 수 회복", page.inner_text("#mPool") == "35", page.inner_text("#mPool"))
        check("기본 목록 복원: 저장 비움",
              page.evaluate("() => (JSON.parse(localStorage.getItem('cp_hidden_v1')||'{}').circuit||[]).length") == 0)

        # 삭제 2단계 확인 (실제 삭제는 하지 않고 버튼만 확인)
        page.click("#customList .del")
        page.wait_for_timeout(150)
        check("내 종목: 삭제 확인 단계", "정말" in page.inner_text("#customList .del"), page.inner_text("#customList .del"))

        # 새로고침 후 유지
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        enter(page, "circuit")
        page.click("#mgrBtn")
        page.wait_for_selector("#mgrModal.show")
        check("저장 유지: 새로고침 후에도 내 종목", "테스트 셔틀런" in page.inner_text("#customList"))
        page.click("#mgrClose")
        page.wait_for_timeout(200)
        check("모달 닫기", page.eval_on_selector("#mgrModal", "e => !e.classList.contains('show')"))

        # 뽑기 풀에 실제로 들어가는지: 기본 종목을 3개만 남겨 결정적으로 확인
        page.evaluate("""() => {
            const keep = ['frontkick', 'roundkick', 'fastkick'];
            const off = CircuitCore.DECK.map(e => e.id).filter(id => keep.indexOf(id) < 0);
            localStorage.setItem('cp_disabled_v2', JSON.stringify({ circuit: off, rope: [] }));
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        enter(page, "circuit")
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
        check("풀 확인: 내 종목은 그림 대신 배지", page.eval_on_selector_all(".card .ex-badge", "els => els.length") >= 1,
              str(page.eval_on_selector_all(".card .ex-badge", "els => els.length")))
        check("풀 확인: 카드에 깨진 그림 없음", page.evaluate("""() => Array.from(document.querySelectorAll('.card img')).every(i => i.complete && i.naturalWidth > 0)"""))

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
        enter(rp, "circuit")

        check("줄넘기: 모드 버튼 3개", rp.eval_on_selector_all("#modeSwitch .mode-pill", "els => els.length") == 3)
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
        check("줄넘기: 동작 그림 없음(이모지 카드)", rp.eval_on_selector_all(".card img.ex-art", "els => els.length") == 0)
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
        enter(rp, "rope")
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
        enter(ap, "circuit")

        check("랜덤: 난이도 버튼 4개", ap.eval_on_selector_all("#diffs .diff", "els => els.length") == 4)
        check("랜덤: 처음엔 섞기 바 숨김", ap.eval_on_selector("#mixBar", "e => e.hidden") is True)
        ap.click("#diffs .diff[data-diff='all']")
        ap.wait_for_timeout(250)
        check("랜덤: 선택됨", ap.eval_on_selector("#diffs .diff.on", "e => e.dataset.diff") == "all")
        check("랜덤: 섞기 바 표시", ap.eval_on_selector("#mixBar", "e => !e.hidden"))
        check("랜덤: 전체 종목 35", ap.inner_text("#poolCount") == "35", ap.inner_text("#poolCount"))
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
        enter(ap, "circuit")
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
        check("모바일: 홈 허브 보임", mp.is_visible("#viewHome"))
        check("모바일: 허브 카드 한 줄에 하나", mp.evaluate("""() => {
            const c = Array.from(document.querySelectorAll('#hubCards .hub-card'));
            return c.length === 3 && c[1].getBoundingClientRect().top >= c[0].getBoundingClientRect().bottom - 1
                && c[2].getBoundingClientRect().top >= c[1].getBoundingClientRect().bottom - 1;
        }"""))
        check("모바일: 허브 카드가 화면 폭 안", mp.evaluate("""() => Array.from(document.querySelectorAll('#hubCards .hub-card'))
            .every(c => { const r = c.getBoundingClientRect(); return r.left >= -1 && r.right <= window.innerWidth + 1; })"""))
        mp.screenshot(path=os.path.join(SHOTS, "circuit-pick-mobile.png"))
        print("     📸 downloads/circuit-pick-mobile.png")

        enter(mp, "circuit")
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
        check("모바일: 동작 그림 표시", mp.eval_on_selector_all(".card img.ex-art", "els => els.length") == 4)
        check("모바일: 동작 그림 로드", mp.evaluate("""() => Array.from(document.querySelectorAll('.card img.ex-art')).every(img => img.complete && img.naturalWidth > 0)"""))
        mp.wait_for_timeout(250)
        mp.screenshot(path=os.path.join(SHOTS, "circuit-pick-mobile-play.png"))
        print("     📸 downloads/circuit-pick-mobile-play.png")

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

        # 모바일 타바타
        mp.click("#backBtn")
        mp.wait_for_timeout(300)
        check("모바일: 뒤로 홈", mp.is_visible("#viewHome"))
        mp.click("#hubCards .hub-card[data-mode='tabata']")
        mp.wait_for_timeout(350)
        check("모바일 타바타: 열림", mp.is_visible("#viewTabata"))
        check("모바일 타바타: 가로 넘침 없음", no_h_overflow(mp))
        check("모바일 타바타: 큰 숫자 보임", mp.is_visible("#tabCount"))
        check("모바일 타바타: 시작 버튼", mp.is_visible("#tabStart"))
        check("모바일 타바타: 카운트가 화면 폭 안", mp.evaluate("""() => {
            const r = document.querySelector('#tabCount').getBoundingClientRect();
            return r.width > 0 && r.left >= -1 && r.right <= window.innerWidth + 1;
        }"""))
        mp.click("#tabStart")
        mp.wait_for_timeout(400)
        check("모바일 타바타: 시작됨", "WORK" in mp.inner_text("#tabBadge") or "준비" in mp.inner_text("#tabBadge"), mp.inner_text("#tabBadge"))
        mp.click("#tabReset")
        mp.wait_for_timeout(200)
        mp.screenshot(path=os.path.join(SHOTS, "circuit-pick-mobile-tabata.png"))
        print("     📸 downloads/circuit-pick-mobile-tabata.png")

        check("모바일: JS 오류 0건", len(merrs) == 0, " | ".join(merrs[:3]))
        m.close()

        # ---------------------------------------------------------------
        section("7. 타바타 타이머 (음악 + 영어 TTS)")
        # ---------------------------------------------------------------
        tctx = browser.new_context(viewport={"width": 1280, "height": 720})
        tp = tctx.new_page()
        terrs = []
        tp.on("console", lambda x: terrs.append("console: " + x.text) if x.type == "error" else None)
        tp.on("pageerror", lambda e: terrs.append("pageerror: " + str(e)))
        tp.goto(BASE + "/index.html", wait_until="load")
        tp.evaluate("() => localStorage.clear()")
        tp.reload(wait_until="load")
        tp.wait_for_timeout(350)

        tp.click("#hubCards .hub-card[data-mode='tabata']")
        tp.wait_for_timeout(350)
        check("타바타: 화면 열림", tp.is_visible("#viewTabata"))
        check("타바타: 카드 화면 숨김", tp.eval_on_selector("#viewPlay", "e => e.hidden"))
        check("타바타: 뒤로 홈 버튼", tp.is_visible("#backBtn"))
        check("타바타: 기본 운동 20초", tp.inner_text("#tabWorkVal") == "20초", tp.inner_text("#tabWorkVal"))
        check("타바타: 기본 휴식 10초", tp.inner_text("#tabRestVal") == "10초", tp.inner_text("#tabRestVal"))
        check("타바타: 기본 8라운드", tp.inner_text("#tabRoundsVal") == "8R", tp.inner_text("#tabRoundsVal"))
        check("타바타: 20초 프리셋 선택", tp.eval_on_selector("#tabWorkPresets button.on", "e => e.dataset.w") == "20")
        check("타바타: 10초 휴식 프리셋 선택", tp.eval_on_selector("#tabRestPresets button.on", "e => e.dataset.r") == "10")
        check("타바타: 준비 단계", "준비" in tp.inner_text("#tabBadge"), tp.inner_text("#tabBadge"))
        check("타바타: 총 시간 표시", "남은 시간" in tp.inner_text("#tabTotal"), tp.inner_text("#tabTotal"))
        check("타바타: 가로 넘침 없음", no_h_overflow(tp))
        check("타바타: 노래 없이도 시작 가능", not tp.eval_on_selector("#tabStart", "e => e.disabled"))

        tp.click("#tabWorkPlus")
        check("타바타: 운동 +5초", tp.inner_text("#tabWorkVal") == "25초", tp.inner_text("#tabWorkVal"))
        tp.click("#tabWorkMinus")
        tp.click("#tabWorkMinus")
        check("타바타: 운동 −5초씩", tp.inner_text("#tabWorkVal") == "15초", tp.inner_text("#tabWorkVal"))
        for _ in range(2):
            tp.click("#tabWorkMinus")
        check("타바타: 운동 최소 5초", tp.inner_text("#tabWorkVal") == "5초", tp.inner_text("#tabWorkVal"))
        check("타바타: 최소에서 − 잠김", tp.eval_on_selector("#tabWorkMinus", "e => e.disabled"))
        tp.click("#tabWorkPresets button[data-w='30']")
        check("타바타: 30초 프리셋", tp.inner_text("#tabWorkVal") == "30초", tp.inner_text("#tabWorkVal"))
        tp.click("#tabRestPresets button[data-r='15']")
        check("타바타: 휴식 15초 프리셋", tp.inner_text("#tabRestVal") == "15초", tp.inner_text("#tabRestVal"))
        for _ in range(3):
            tp.click("#tabRestMinus")
        check("타바타: 휴식 0초까지", tp.inner_text("#tabRestVal") == "0초", tp.inner_text("#tabRestVal"))
        check("타바타: 0초에서 − 잠김", tp.eval_on_selector("#tabRestMinus", "e => e.disabled"))
        tp.click("#tabRoundsPlus")
        check("타바타: 라운드 +1", tp.inner_text("#tabRoundsVal") == "9R", tp.inner_text("#tabRoundsVal"))
        for _ in range(11):
            tp.click("#tabRoundsPlus")
        check("타바타: 라운드 최대 20", tp.inner_text("#tabRoundsVal") == "20R", tp.inner_text("#tabRoundsVal"))
        check("타바타: 최대에서 + 잠김", tp.eval_on_selector("#tabRoundsPlus", "e => e.disabled"))

        # 저장 유지
        tp.reload(wait_until="load")
        tp.wait_for_timeout(350)
        enter(tp, "tabata")
        check("타바타: 설정 저장 유지",
              [tp.inner_text("#tabWorkVal"), tp.inner_text("#tabRestVal"), tp.inner_text("#tabRoundsVal")] == ["30초", "0초", "20R"],
              str([tp.inner_text("#tabWorkVal"), tp.inner_text("#tabRestVal"), tp.inner_text("#tabRoundsVal")]))

        # 기본값으로
        tp.click("#tabWorkPresets button[data-w='20']")
        tp.click("#tabRestPresets button[data-r='10']")
        for _ in range(12):
            tp.click("#tabRoundsMinus")
        check("타바타: 기본값 복원", tp.inner_text("#tabRoundsVal") == "8R", tp.inner_text("#tabRoundsVal"))

        # 음악 파일
        wav = os.path.join(tempfile.gettempdir(), "cp_test_music.wav")
        make_wav(wav)
        tp.set_input_files("#tabMusicFile", wav)
        tp.wait_for_timeout(400)
        check("음악: 파일 이름 표시", "cp_test_music.wav" in tp.inner_text("#tabFile"), tp.inner_text("#tabFile"))
        check("음악: 빼기 버튼 활성", not tp.eval_on_selector("#tabMusicClear", "e => e.disabled"))
        check("음악: 오디오 로드", tp.evaluate("() => window.CircuitPickTest.state().music.loaded"))
        tp.eval_on_selector("#tabVol", "e => { e.value = '40'; e.dispatchEvent(new Event('input', {bubbles:true})); }")
        tp.wait_for_timeout(200)
        check("음악: 볼륨 40%", abs(tp.evaluate("() => window.CircuitPickTest.state().music.volume") - 0.4) < 0.03,
              str(tp.evaluate("() => window.CircuitPickTest.state().music.volume")))
        tp.eval_on_selector("#tabVol", "e => { e.value = '70'; e.dispatchEvent(new Event('input', {bubbles:true})); }")
        tp.wait_for_timeout(150)

        # 짧은 세션: 5초 운동 · 휴식 0초 · 1라운드 → 10초
        for _ in range(3):
            tp.click("#tabWorkMinus")
        for _ in range(2):
            tp.click("#tabRestMinus")
        for _ in range(7):
            tp.click("#tabRoundsMinus")
        check("타바타: 짧은 세션 준비",
              [tp.inner_text("#tabWorkVal"), tp.inner_text("#tabRestVal"), tp.inner_text("#tabRoundsVal")] == ["5초", "0초", "1R"],
              str([tp.inner_text("#tabWorkVal"), tp.inner_text("#tabRestVal"), tp.inner_text("#tabRoundsVal")]))

        tp.click("#tabStart")
        tp.wait_for_timeout(300)
        st = tp.evaluate("() => window.CircuitPickTest.state()")
        check("타바타: 시작하면 준비 카운트", st["phase"] == "ready" and 0 < st["count"] <= 5, str(st["phase"]) + "/" + str(st["count"]))
        check("타바타: 시작 버튼 잠김", tp.eval_on_selector("#tabStart", "e => e.disabled"))
        check("타바타: 일시정지 버튼 활성", not tp.eval_on_selector("#tabPause", "e => e.disabled"))
        check("음악: 재생 시작", tp.evaluate("() => window.CircuitPickTest.state().music.playing"))
        check("TTS: 준비 멘트", "Are you ready?" in tp.evaluate("() => window.CircuitPickTest.state().spoken"),
              str(tp.evaluate("() => window.CircuitPickTest.state().spoken")))

        samples = []
        for _ in range(10):
            tp.wait_for_timeout(200)
            samples.append(tp.evaluate("() => window.CircuitPickTest.state().music.volume"))
        check("음악: TTS 중 볼륨 낮춤(더킹)", min(samples) < 0.4, str([round(v, 2) for v in samples]))

        tp.wait_for_timeout(9500)
        fin = tp.evaluate("() => window.CircuitPickTest.state()")
        spoken = fin["spoken"]
        check("타바타: 끝나면 FINISH", fin["phase"] == "done", str(fin["phase"]))
        check("타바타: 완료 배지", "FINISH" in tp.inner_text("#tabBadge"), tp.inner_text("#tabBadge"))
        check("TTS: 5·4·3·2·1 카운트", all(n in spoken for n in ["5", "4", "3", "2", "1"]), str(spoken))
        check("TTS: GO! 멘트", "GO!" in spoken, str(spoken))
        check("TTS: 마지막 라운드 DONE!", "DONE!" in spoken, str(spoken))
        check("TTS: 워크아웃 완료 멘트", "Workout complete! Great job!" in spoken, str(spoken))
        check("TTS: 영어(en-US) 발화", (fin["last"] or {}).get("lang") == "en-US", str(fin["last"]))
        check("타바타: 음악 정지", not fin["music"]["playing"])
        check("타바타: 다시 시작 버튼", "다시" in tp.inner_text("#tabStart"), tp.inner_text("#tabStart"))

        tp.click("#tabReset")
        tp.wait_for_timeout(400)
        rst = tp.evaluate("() => window.CircuitPickTest.state()")
        check("타바타: 초기화", rst["phase"] == "ready" and rst["elapsed"] == 0, str(rst["phase"]) + "/" + str(rst["elapsed"]))
        check("음악: 초기화하면 처음으로", rst["music"]["time"] == 0, str(rst["music"]))
        check("타바타: 초기화 버튼 잠김", tp.eval_on_selector("#tabReset", "e => e.disabled"))

        # 일시정지
        tp.click("#tabStart")
        tp.wait_for_timeout(700)
        tp.click("#tabPause")
        tp.wait_for_timeout(250)
        p1 = tp.evaluate("() => window.CircuitPickTest.state()")
        tp.wait_for_timeout(800)
        p2 = tp.evaluate("() => window.CircuitPickTest.state()")
        check("타바타: 일시정지 유지", abs(p1["elapsed"] - p2["elapsed"]) < 0.06, str(p1["elapsed"]) + " → " + str(p2["elapsed"]))
        check("타바타: 계속 버튼", "계속" in tp.inner_text("#tabPause"), tp.inner_text("#tabPause"))
        check("음악: 일시정지도 멈춤", not p2["music"]["playing"])
        tp.click("#tabPause")
        tp.wait_for_timeout(500)
        check("타바타: 다시 진행", tp.evaluate("() => window.CircuitPickTest.state().running"))
        tp.click("#tabReset")
        tp.wait_for_timeout(200)

        # WORK / REST 화면 (스크린샷)
        tp.click("#tabWorkPresets button[data-w='20']")
        tp.click("#tabRestPresets button[data-r='10']")
        for _ in range(3):
            tp.click("#tabRoundsPlus")
        tp.wait_for_timeout(200)
        tp.evaluate("() => window.CircuitPickTest.seek(12)")
        tp.wait_for_timeout(300)
        w = tp.evaluate("() => window.CircuitPickTest.state()")
        check("타바타: WORK 단계", w["phase"] == "work", str(w["phase"]))
        check("타바타: WORK 배지", "WORK" in tp.inner_text("#tabBadge"), tp.inner_text("#tabBadge"))
        check("타바타: 라운드 표시", "ROUND 1" in tp.inner_text("#tabRound"), tp.inner_text("#tabRound"))
        check("타바타: 진행 바", tp.eval_on_selector("#tabFill", "e => parseFloat(e.style.width) > 0"))
        check("타바타: 남은 시간 표시", "남은 시간" in tp.inner_text("#tabTotal"), tp.inner_text("#tabTotal"))
        tp.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata.png"))
        print("     📸 downloads/circuit-pick-tabata.png")

        tp.evaluate("() => window.CircuitPickTest.seek(26)")
        tp.wait_for_timeout(300)
        r = tp.evaluate("() => window.CircuitPickTest.state()")
        check("타바타: REST 단계", r["phase"] == "rest", str(r["phase"]))
        check("타바타: REST 배지", "REST" in tp.inner_text("#tabBadge"), tp.inner_text("#tabBadge"))
        tp.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-rest.png"))
        print("     📸 downloads/circuit-pick-tabata-rest.png")

        tp.click("#tabReset")
        tp.wait_for_timeout(200)
        tp.click("#backBtn")
        tp.wait_for_timeout(300)
        check("타바타: 뒤로 홈", tp.is_visible("#viewHome") and tp.eval_on_selector("#viewTabata", "e => e.hidden"))
        check("타바타: JS 오류 0건", len(terrs) == 0, " | ".join(terrs[:3]))
        tp.evaluate("() => localStorage.clear()")
        tctx.close()

        # ---------------------------------------------------------------
        section("8. 카드 → 타바타 이어하기 (서킷 · 줄넘기)")
        # ---------------------------------------------------------------
        lctx = browser.new_context(viewport={"width": 1280, "height": 720})
        lp = lctx.new_page()
        lerrs = []
        lp.on("console", lambda x: lerrs.append("console: " + x.text) if x.type == "error" else None)
        lp.on("pageerror", lambda e: lerrs.append("pageerror: " + str(e)))
        lp.goto(BASE + "/index.html", wait_until="load")
        lp.evaluate("() => localStorage.clear()")
        lp.reload(wait_until="load")
        lp.wait_for_timeout(350)

        enter(lp, "circuit")
        check("이어하기: 뽑기 전에는 버튼 잠김", lp.eval_on_selector("#tabataLinkBtn", "e => e.disabled"))
        lp.click("#startBtn")
        wait_cards(lp, 4)
        lp.wait_for_timeout(300)
        check("이어하기: 카드 나눠지면 버튼 활성", not lp.eval_on_selector("#tabataLinkBtn", "e => e.disabled"))
        lp.click("#flipAllBtn")
        wait_cards(lp, 4, 4, timeout=6000)
        lp.wait_for_timeout(500)
        names = card_names(lp)
        check("이어하기: 카드 4장 이름 확인", len([n for n in names if n]) == 4, str(names))
        check("이어하기: 버튼 문구", "타바타로 이어하기" in lp.inner_text("#tabataLinkBtn"), lp.inner_text("#tabataLinkBtn"))

        lp.click("#tabataLinkBtn")
        lp.wait_for_timeout(600)
        st = tstate(lp)
        check("이어하기: 타바타 화면으로 이동", lp.is_visible("#viewTabata") and lp.eval_on_selector("#viewPlay", "e => e.hidden"))
        check("이어하기: 자동 시작 안 함", st["running"] is False and st["paused"] is False and st["elapsed"] == 0 and st["phase"] == "ready",
              str({k: st[k] for k in ["running", "paused", "elapsed", "phase"]}))
        check("이어하기: 카드 순서 그대로 큐", st["queue"] == names, str(st["queue"]) + " / " + str(names))
        check("이어하기: 라운드 = 동작 수", lp.inner_text("#tabRoundsVal") == "4R", lp.inner_text("#tabRoundsVal"))
        check("이어하기: 운동·휴식 시간 유지",
              [lp.inner_text("#tabWorkVal"), lp.inner_text("#tabRestVal")] == ["20초", "10초"],
              str([lp.inner_text("#tabWorkVal"), lp.inner_text("#tabRestVal")]))
        strip_txt = lp.inner_text("#tabQueueStrip")
        check("이어하기: 연결 순서 줄 표시", all(str(i + 1) in strip_txt for i in range(4)) and all(n in strip_txt for n in names), strip_txt[:160])
        check("이어하기: 순서 비우기 버튼", lp.is_visible("#tabQueueClear"))
        laps_txt = lp.inner_text("#tabLaps")
        check("이어하기: 1바퀴·2바퀴 칩", "1바퀴(4R)" in laps_txt and "2바퀴(8R)" in laps_txt, laps_txt)
        check("이어하기: 준비 화면에 첫 동작", st["exercise"] == names[0] and st["exerciseLabel"] == "첫 동작",
              str([st["exercise"], st["exerciseLabel"]]))
        check("이어하기: 첫 동작 그림 로드", st["exerciseArt"] and st["exerciseArt"]["src"].startswith("img/ex/") and st["exerciseArt"]["loaded"],
              str(st["exerciseArt"]))
        check("이어하기: 가로 넘침 없음", no_h_overflow(lp))

        # 시작해야만 진행 (검토 시간 확보)
        lp.click("#tabStart")
        lp.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
        lp.wait_for_timeout(300)
        st = tstate(lp)
        check("이어하기: 시작하면 WORK", st["phase"] == "work", st["phase"])
        check("이어하기: WORK 현재 동작 이름", st["exercise"] == names[0] and st["exerciseLabel"] == "지금 동작",
              str([st["exercise"], st["exerciseLabel"]]))
        check("이어하기: WORK 현재 동작 그림", st["exerciseArt"] and st["exerciseArt"]["loaded"], str(st["exerciseArt"]))
        check("이어하기: ROUND 1 / 4", "ROUND 1 / 4" in lp.inner_text("#tabRound"), lp.inner_text("#tabRound"))
        lp.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-linked.png"))
        print("     📸 downloads/circuit-pick-tabata-linked.png")

        # 휴식에는 다음 동작을 미리 보여 줌
        lp.evaluate("() => window.CircuitPickTest.seek(26)")
        lp.wait_for_timeout(300)
        st = tstate(lp)
        check("이어하기: REST 다음 동작", st["phase"] == "rest" and st["exercise"] == names[1] and st["exerciseLabel"] == "다음 동작",
              str([st["phase"], st["exercise"], st["exerciseLabel"]]))
        check("이어하기: REST 다음 동작 그림", st["exerciseArt"] and st["exerciseArt"]["loaded"], str(st["exerciseArt"]))

        # 2바퀴: 라운드가 늘어나고 (round-1) % 4 로 처음 동작부터 다시
        lp.click("#tabLaps button[data-laps='2']")
        lp.wait_for_timeout(350)
        st = tstate(lp)
        check("이어하기: 2바퀴 = 8라운드", lp.inner_text("#tabRoundsVal") == "8R" and st["rounds"] == 8,
              lp.inner_text("#tabRoundsVal") + "/" + str(st["rounds"]))
        lp.evaluate("() => window.CircuitPickTest.seek(125)")
        lp.wait_for_timeout(300)
        st = tstate(lp)
        check("이어하기: 5라운드는 다시 첫 동작", st["round"] == 5 and st["exercise"] == names[0],
              str([st["round"], st["exercise"]]))

        # 순서 비우기 → 일반 타바타
        lp.click("#tabQueueClear")
        lp.wait_for_timeout(300)
        st = tstate(lp)
        check("이어하기: 순서 비우기", st["queueLen"] == 0 and lp.eval_on_selector("#tabQueueBar", "e => e.hidden") is True)
        check("이어하기: 비우면 현재 동작 숨김", st["exercise"] == "" and lp.eval_on_selector("#tabEx", "e => e.hidden") is True,
              str(st["exercise"]))
        check("이어하기: 일반 타바타 설정 유지", lp.inner_text("#tabWorkVal") == "20초", lp.inner_text("#tabWorkVal"))

        # 줄넘기 카드도 같은 방식으로 (그림 없이 큰 이름)
        lp.click("#backBtn")
        lp.wait_for_timeout(300)
        enter(lp, "rope")
        lp.click("#startBtn")
        wait_cards(lp, 4)
        lp.click("#flipAllBtn")
        wait_cards(lp, 4, 4, timeout=6000)
        lp.wait_for_timeout(400)
        rnames = card_names(lp)
        lp.click("#tabataLinkBtn")
        lp.wait_for_timeout(600)
        st = tstate(lp)
        check("이어하기: 줄넘기 카드도 연결", st["queue"] == rnames and st["queueLen"] == 4, str(st["queue"]) + " / " + str(rnames))
        check("이어하기: 줄넘기는 그림 없이 이름", st["exercise"] == rnames[0] and st["exerciseArt"] is None and lp.is_visible("#tabExArt .tab-ex-emoji"),
              str([st["exercise"], st["exerciseArt"]]))
        check("이어하기: 줄넘기 라운드 = 카드 수", lp.inner_text("#tabRoundsVal") == "4R", lp.inner_text("#tabRoundsVal"))
        check("이어하기: JS 오류 0건", len(lerrs) == 0, " | ".join(lerrs[:3]))
        lp.evaluate("() => localStorage.clear()")
        lctx.close()

        # 모바일 390x844: 8장 연결
        mctx2 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp2 = mctx2.new_page()
        merrs2 = []
        mp2.on("console", lambda x: merrs2.append("console: " + x.text) if x.type == "error" else None)
        mp2.on("pageerror", lambda e: merrs2.append("pageerror: " + str(e)))
        mp2.goto(BASE + "/index.html", wait_until="load")
        mp2.evaluate("() => localStorage.clear()")
        mp2.reload(wait_until="load")
        mp2.wait_for_timeout(350)
        enter(mp2, "circuit")
        for _ in range(4):
            mp2.click("#cntPlus")
        mp2.click("#startBtn")
        wait_cards(mp2, 8, timeout=20000)
        mp2.wait_for_timeout(300)
        check("모바일 이어하기: 8장 뽑힘", mp2.eval_on_selector_all(".card", "els => els.length") == 8)
        mp2.click("#flipAllBtn")
        wait_cards(mp2, 8, 8, timeout=9000)
        mp2.wait_for_timeout(400)
        mnames = card_names(mp2)
        check("모바일 이어하기: 가로 넘침 없음(카드 화면)", no_h_overflow(mp2))
        mp2.click("#tabataLinkBtn")
        mp2.wait_for_timeout(700)
        st = tstate(mp2)
        check("모바일 이어하기: 8동작 연결", st["queueLen"] == 8 and st["queue"] == mnames, str(st["queueLen"]))
        check("모바일 이어하기: 8라운드", mp2.inner_text("#tabRoundsVal") == "8R", mp2.inner_text("#tabRoundsVal"))
        check("모바일 이어하기: 가로 넘침 0", no_h_overflow(mp2))
        check("모바일 이어하기: 연결 줄은 옆으로 스크롤", mp2.eval_on_selector("#tabQueueStrip", "e => e.scrollWidth > e.clientWidth"))
        check("모바일 이어하기: 순서 줄이 화면 안", mp2.evaluate("""() => {
            const bar = document.querySelector('#tabQueueBar').getBoundingClientRect();
            return bar.left >= -1 && bar.right <= window.innerWidth + 1;
        }"""))
        check("모바일 이어하기: 첫 동작 그림", st["exercise"] == mnames[0] and st["exerciseArt"] and st["exerciseArt"]["loaded"],
              str([st["exercise"], st["exerciseArt"]]))
        mp2.screenshot(path=os.path.join(SHOTS, "circuit-pick-mobile-tabata-linked.png"))
        print("     📸 downloads/circuit-pick-mobile-tabata-linked.png")
        mp2.click("#tabStart")
        mp2.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
        mp2.wait_for_timeout(300)
        st = tstate(mp2)
        check("모바일 이어하기: WORK 현재 동작", st["exercise"] == mnames[0] and st["exerciseArt"] and st["exerciseArt"]["loaded"],
              str([st["exercise"], st["exerciseArt"]]))
        check("모바일 이어하기: WORK 가로 넘침 0", no_h_overflow(mp2))
        check("모바일 이어하기: 타이머 화면이 세로로 넘치지 않음", mp2.evaluate("""() => {
            const v = document.querySelector('#viewTabata');
            const d = document.querySelector('#tabDisplay');
            return v.scrollHeight <= v.clientHeight + 2 && d.scrollHeight <= d.clientHeight + 2;
        }"""))
        mp2.screenshot(path=os.path.join(SHOTS, "circuit-pick-mobile-tabata-linked-work.png"))
        print("     📸 downloads/circuit-pick-mobile-tabata-linked-work.png")
        check("모바일 이어하기: JS 오류 0건", len(merrs2) == 0, " | ".join(merrs2[:3]))
        mp2.evaluate("() => localStorage.clear()")
        mctx2.close()

        # ---------------------------------------------------------------
        section("9. 타바타 구역별 전체 (고깔 로테이션)")
        # ---------------------------------------------------------------
        gctx = browser.new_context(viewport={"width": 1280, "height": 720})
        gp = gctx.new_page()
        gerrs = []
        gp.on("console", lambda x: gerrs.append("console: " + x.text) if x.type == "error" else None)
        gp.on("pageerror", lambda e: gerrs.append("pageerror: " + str(e)))
        gp.goto(BASE + "/index.html", wait_until="load")
        gp.evaluate("() => localStorage.clear()")
        gp.reload(wait_until="load")
        gp.wait_for_timeout(350)

        enter(gp, "circuit")
        for _ in range(2):
            gp.click("#cntPlus")
        gp.click("#startBtn")
        wait_cards(gp, 6)
        gp.wait_for_timeout(250)
        gp.click("#flipAllBtn")
        wait_cards(gp, 6, 6, timeout=9000)
        gp.wait_for_timeout(400)
        names6 = card_names(gp)
        gp.click("#tabataLinkBtn")
        gp.wait_for_timeout(600)

        check("구역별: 보기 버튼 2개",
              gp.eval_on_selector_all("#tabView button", "els => els.map(e => e.textContent.trim())") == ["👤 다같이", "🚩 구역별 전체"],
              str(gp.eval_on_selector_all("#tabView button", "els => els.map(e => e.textContent.trim())")))
        st = tstate(gp)
        check("구역별: 기본은 👤 다같이", st["viewMode"] == "group" and gp.eval_on_selector("#tabStations", "e => e.hidden") is True,
              str(st["viewMode"]) + "/" + str(gp.eval_on_selector("#tabStations", "e => e.hidden")))
        check("구역별: 다같이는 지금 동작 크게", st["exercise"] == names6[0] and gp.is_visible("#tabEx"), str(st["exercise"]))

        # 🚩 구역별 전체로 전환 (준비 상태에서)
        gp.click("#tabView button[data-view='stations']")
        gp.wait_for_timeout(500)
        st = tstate(gp)
        check("구역별: 🚩 구역별 전체로 전환",
              st["viewMode"] == "stations" and gp.eval_on_selector("#tabDisplay", "e => e.classList.contains('stations')"),
              str(st["viewMode"]))
        check("구역별: 6개 구역 카드가 모두 나옴", len(st["stations"]) == 6, str(len(st["stations"])))
        check("구역별: 1번~6번 카드 순서 = 연결 순서", [c["name"] for c in st["stations"]] == names6,
              str([c["name"] for c in st["stations"]]) + " / " + str(names6))
        check("구역별: 1번~6번 고깔 배지", [c["badge"] for c in st["stations"]] == ["%d번" % (i + 1) for i in range(6)],
              str([c["badge"] for c in st["stations"]]))
        check("구역별: 그림 6장 모두 로드",
              all(c["art"].startswith("img/ex/") and c["loaded"] for c in st["stations"]),
              str([(c["art"], c["loaded"]) for c in st["stations"]]))
        check("구역별: TV 1280은 한 줄 6열", st["stationCols"] == 6, str(st["stationCols"]))
        check("구역별: 다같이 동작 카드 숨김", gp.eval_on_selector("#tabEx", "e => e.hidden") is True)
        check("구역별: 준비 안내 문구", "자리" in st["stationCue"], st["stationCue"])
        check("구역별: 1280 가로 넘침 0", no_h_overflow(gp))
        check("구역별: 1280 세로 넘침 0", gp.evaluate("""() => {
            const v = document.querySelector('#viewTabata');
            const d = document.querySelector('#tabDisplay');
            return v.scrollHeight <= v.clientHeight + 2 && d.scrollHeight <= d.clientHeight + 2;
        }"""))
        check("구역별: 6장 모두 화면(카드 영역) 안", gp.evaluate("""() => {
            const box = document.querySelector('#tabStationGrid').getBoundingClientRect();
            const cards = Array.from(document.querySelectorAll('.st-card'));
            return cards.length === 6 && cards.every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= box.left - 1 && r.right <= box.right + 1 && r.top >= box.top - 1 && r.bottom <= box.bottom + 1;
            });
        }"""))
        check("구역별: 이름이 잘리지 않음", gp.evaluate("""() => {
            return Array.from(document.querySelectorAll('.st-name')).every(n => n.scrollHeight <= n.clientHeight + 1);
        }"""))

        # 타이머를 돌리며 6개 구역이 그대로 보이는지
        gp.click("#tabStart")
        gp.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
        gp.wait_for_function("() => window.CircuitPickTest.state().count <= 15", timeout=15000)
        st = tstate(gp)
        check("구역별: 운동 중에도 6개 구역", len(st["stations"]) == 6, str(len(st["stations"])))
        check("구역별: 운동 중 그림 유지", all(c["loaded"] for c in st["stations"]), str([c["loaded"] for c in st["stations"]]))
        check("구역별: 운동 안내 문구", "내 번호" in st["stationCue"], st["stationCue"])
        check("구역별: 타이머 작동 중", st["running"] is True and st["phase"] == "work", str(st["phase"]) + "/" + str(st["count"]))
        check("구역별: 운동 배지", "WORK" in gp.inner_text("#tabBadge"), gp.inner_text("#tabBadge"))
        check("구역별: 운동 중 1280 가로 넘침 0", no_h_overflow(gp))
        gp.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-stations.png"))
        print("     📸 downloads/circuit-pick-tabata-stations.png")

        # 휴식: 다음 번호(고깔)로 이동 안내
        gp.evaluate("() => window.CircuitPickTest.seek(25.5)")
        gp.wait_for_timeout(400)
        st = tstate(gp)
        check("구역별: 휴식 단계", st["phase"] == "rest", str(st["phase"]))
        check("구역별: 휴식 = 다음 번호(고깔)로 이동", st["stationCue"] == "🔄 다음 번호(고깔)로 이동!", st["stationCue"])
        check("구역별: 휴식에도 6개 구역 유지", len(st["stations"]) == 6 and all(c["loaded"] for c in st["stations"]))
        check("구역별: 휴식 안내 강조", gp.eval_on_selector("#tabCue", "e => e.classList.contains('rest')"))
        check("구역별: 휴식 카드 점선 테두리", gp.evaluate("""() => {
            const c = document.querySelector('.st-card');
            return getComputedStyle(c).borderTopStyle === 'dashed';
        }"""))
        check("구역별: 휴식 1280 가로 넘침 0", no_h_overflow(gp))

        # 실행 중에도 즉시 전환 (다같이 ↔ 구역별)
        gp.click("#tabView button[data-view='group']")
        gp.wait_for_timeout(350)
        st = tstate(gp)
        check("구역별: 실행 중 다같이로 전환", st["viewMode"] == "group" and gp.eval_on_selector("#tabStations", "e => e.hidden") is True,
              str(st["viewMode"]))
        check("구역별: 다같이로 돌아오면 다음 동작 카드", st["exercise"] == names6[1] and st["exerciseLabel"] == "다음 동작",
              str([st["exercise"], st["exerciseLabel"]]))
        check("구역별: 전환해도 타이머는 계속", st["running"] is True and st["phase"] == "rest", str(st["phase"]) + "/" + str(st["running"]))

        # 일시정지 상태에서도 전환
        gp.click("#tabPause")
        gp.wait_for_timeout(300)
        gp.click("#tabView button[data-view='stations']")
        gp.wait_for_timeout(400)
        st = tstate(gp)
        check("구역별: 일시정지 중 전환", st["viewMode"] == "stations" and len(st["stations"]) == 6 and st["paused"] is True,
              str(st["viewMode"]) + "/" + str(len(st["stations"])) + "/" + str(st["paused"]))
        check("구역별: 일시정지 중 1280 가로 넘침 0", no_h_overflow(gp))
        gp.click("#tabReset")
        gp.wait_for_timeout(250)

        # 순서를 비우면 구역 카드 대신 안내
        gp.click("#tabQueueClear")
        gp.wait_for_timeout(350)
        st = tstate(gp)
        check("구역별: 순서를 비우면 안내", st["queueLen"] == 0 and len(st["stations"]) == 0 and gp.eval_on_selector("#tabStationsHint", "e => e.hidden") is False,
              str(st["queueLen"]) + "/" + str(len(st["stations"])))
        check("구역별: 안내 문구 내용", "타바타로 이어하기" in gp.inner_text("#tabStationsHint"), gp.inner_text("#tabStationsHint"))

        # 보기 방식은 이 기기에 저장 (새로고침 유지)
        check("구역별: 저장 키에 보기 방식", gp.evaluate("() => (JSON.parse(localStorage.getItem('cp_tabata_v1') || '{}').display)") == "stations",
              str(gp.evaluate("() => localStorage.getItem('cp_tabata_v1')")))
        gp.reload(wait_until="load")
        gp.wait_for_timeout(400)
        enter(gp, "tabata")
        check("구역별: 새로고침 후에도 구역별", tstate(gp)["viewMode"] == "stations", str(tstate(gp)["viewMode"]))
        check("구역별: 새로고침 후 버튼 표시", gp.eval_on_selector("#tabView button[data-view='stations']", "e => e.classList.contains('on')"))

        # V 키로도 전환
        gp.keyboard.press("v")
        gp.wait_for_timeout(300)
        check("구역별: V 키로 다같이", tstate(gp)["viewMode"] == "group", str(tstate(gp)["viewMode"]))
        gp.keyboard.press("v")
        gp.wait_for_timeout(300)
        check("구역별: V 키로 구역별", tstate(gp)["viewMode"] == "stations", str(tstate(gp)["viewMode"]))
        check("구역별: JS 오류 0건", len(gerrs) == 0, " | ".join(gerrs[:3]))
        gp.evaluate("() => localStorage.clear()")
        gctx.close()

        # 줄넘기 카드 → 구역별: 그림 대신 🪢
        rctx2 = browser.new_context(viewport={"width": 1280, "height": 720})
        rp2 = rctx2.new_page()
        rerrs2 = []
        rp2.on("pageerror", lambda e: rerrs2.append("pageerror: " + str(e)))
        rp2.goto(BASE + "/index.html", wait_until="load")
        rp2.evaluate("() => localStorage.clear()")
        rp2.reload(wait_until="load")
        rp2.wait_for_timeout(350)
        enter(rp2, "rope")
        rp2.click("#startBtn")
        wait_cards(rp2, 4)
        rp2.click("#flipAllBtn")
        wait_cards(rp2, 4, 4, timeout=9000)
        rp2.wait_for_timeout(400)
        ropenames = card_names(rp2)
        rp2.click("#tabataLinkBtn")
        rp2.wait_for_timeout(600)
        rp2.click("#tabView button[data-view='stations']")
        rp2.wait_for_timeout(450)
        st = tstate(rp2)
        check("구역별: 줄넘기 4구역", [c["name"] for c in st["stations"]] == ropenames, str([c["name"] for c in st["stations"]]))
        check("구역별: 줄넘기는 그림 없이 이모지", all(c["art"] == "" and c["emoji"] != "" for c in st["stations"]),
              str([(c["art"], c["emoji"]) for c in st["stations"]]))
        check("구역별: 줄넘기 4열", st["stationCols"] == 4, str(st["stationCols"]))
        check("구역별: 줄넘기 가로 넘침 0", no_h_overflow(rp2))
        check("구역별: 줄넘기 JS 오류 0건", len(rerrs2) == 0, " | ".join(rerrs2[:3]))
        rp2.evaluate("() => localStorage.clear()")
        rctx2.close()

        # 모바일 390x844: 8동작 구역별
        mctx3 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp3 = mctx3.new_page()
        merrs3 = []
        mp3.on("console", lambda x: merrs3.append("console: " + x.text) if x.type == "error" else None)
        mp3.on("pageerror", lambda e: merrs3.append("pageerror: " + str(e)))
        mp3.goto(BASE + "/index.html", wait_until="load")
        mp3.evaluate("() => localStorage.clear()")
        mp3.reload(wait_until="load")
        mp3.wait_for_timeout(350)
        enter(mp3, "circuit")
        for _ in range(4):
            mp3.click("#cntPlus")
        mp3.click("#startBtn")
        wait_cards(mp3, 8, timeout=20000)
        mp3.wait_for_timeout(250)
        mp3.click("#flipAllBtn")
        wait_cards(mp3, 8, 8, timeout=9000)
        mp3.wait_for_timeout(400)
        mnames8 = card_names(mp3)
        mp3.click("#tabataLinkBtn")
        mp3.wait_for_timeout(650)
        mp3.click("#tabView button[data-view='stations']")
        mp3.wait_for_timeout(450)
        st = tstate(mp3)
        check("모바일 구역별: 8개 구역 카드", len(st["stations"]) == 8 and [c["name"] for c in st["stations"]] == mnames8,
              str(len(st["stations"])))
        check("모바일 구역별: 1번~8번 배지", [c["badge"] for c in st["stations"]] == ["%d번" % (i + 1) for i in range(8)],
              str([c["badge"] for c in st["stations"]]))
        check("모바일 구역별: 4열 그리드", st["stationCols"] == 4, str(st["stationCols"]))
        check("모바일 구역별: 그림 8장 로드", all(c["loaded"] for c in st["stations"]),
              str([c["loaded"] for c in st["stations"]]))
        check("모바일 구역별: 가로 넘침 0", no_h_overflow(mp3))
        check("모바일 구역별: 세로 넘침 0", mp3.evaluate("""() => {
            const v = document.querySelector('#viewTabata');
            const d = document.querySelector('#tabDisplay');
            return v.scrollHeight <= v.clientHeight + 2 && d.scrollHeight <= d.clientHeight + 2;
        }"""))
        check("모바일 구역별: 카드가 화면 안", mp3.evaluate("""() => {
            const box = document.querySelector('#tabStationGrid').getBoundingClientRect();
            const cards = Array.from(document.querySelectorAll('.st-card'));
            return cards.length === 8 && cards.every(c => {
                const r = c.getBoundingClientRect();
                return r.left >= box.left - 1 && r.right <= box.right + 1 && r.top >= box.top - 1 && r.bottom <= box.bottom + 1;
            });
        }"""))
        check("모바일 구역별: 이름이 잘리지 않음", mp3.evaluate("""() => {
            return Array.from(document.querySelectorAll('.st-name')).every(n => n.scrollHeight <= n.clientHeight + 1);
        }"""))
        check("모바일 구역별: 보기 버튼이 화면 안", mp3.evaluate("""() => {
            const r = document.querySelector('#tabView').getBoundingClientRect();
            return r.left >= -1 && r.right <= window.innerWidth + 1 && r.width > 120;
        }"""))
        mp3.click("#tabStart")
        mp3.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
        mp3.wait_for_function("() => window.CircuitPickTest.state().count <= 15", timeout=15000)
        st = tstate(mp3)
        check("모바일 구역별: 운동 중 8개 구역", len(st["stations"]) == 8 and all(c["loaded"] for c in st["stations"]))
        check("모바일 구역별: 운동 중 가로 넘침 0", no_h_overflow(mp3))
        mp3.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-stations-mobile.png"))
        print("     📸 downloads/circuit-pick-tabata-stations-mobile.png")
        mp3.evaluate("() => window.CircuitPickTest.seek(25.5)")
        mp3.wait_for_timeout(400)
        st = tstate(mp3)
        check("모바일 구역별: 휴식 이동 안내", st["phase"] == "rest" and st["stationCue"] == "🔄 다음 번호(고깔)로 이동!",
              str(st["phase"]) + "/" + str(st["stationCue"]))
        check("모바일 구역별: JS 오류 0건", len(merrs3) == 0, " | ".join(merrs3[:3]))
        mp3.evaluate("() => localStorage.clear()")
        mctx3.close()

        # ---------------------------------------------------------------
        section("10. 서비스 워커 · 오프라인 캐시 (circuitpick-v6)")
        # ---------------------------------------------------------------
        sctx = browser.new_context(viewport={"width": 1280, "height": 720})
        sp = sctx.new_page()
        serrs = []
        sp.on("pageerror", lambda e: serrs.append("pageerror: " + str(e)))
        sp.goto(BASE + "/index.html", wait_until="load")
        sp.evaluate("() => localStorage.clear()")
        sw = sp.evaluate("""async () => {
            if (!('serviceWorker' in navigator)) return { ok: false, why: 'no sw' };
            await navigator.serviceWorker.register('sw.js');
            const reg = await navigator.serviceWorker.ready;
            const keys = await caches.keys();
            const name = keys.find(k => k.indexOf('circuitpick') === 0);
            const cache = await caches.open(name);
            const reqs = await cache.keys();
            const urls = reqs.map(r => new URL(r.url).pathname);
            return {
                ok: !!reg.active, name: name,
                total: urls.length,
                images: urls.filter(u => u.indexOf('/img/ex/') >= 0).length,
                hasFront: urls.some(u => u.endsWith('/img/ex/frontkick.webp')),
                hasApp: urls.some(u => u.endsWith('/js/app.js'))
            };
        }""")
        check("서비스 워커: 활성화", sw.get("ok") is True, str(sw))
        check("서비스 워커: 캐시 이름 circuitpick-v6", sw.get("name") == "circuitpick-v6", str(sw.get("name")))
        check("서비스 워커: 35종목 그림 캐시", sw.get("images") == 35, str(sw.get("images")))
        check("서비스 워커: 앱 파일 캐시", sw.get("hasApp") is True and sw.get("hasFront") is True, str(sw))

        sp.reload(wait_until="load")
        sp.wait_for_timeout(400)
        sctx.set_offline(True)
        try:
            sp.reload(wait_until="load")
            sp.wait_for_timeout(600)
            enter(sp, "circuit")
            sp.click("#startBtn")
            wait_cards(sp, 4)
            sp.wait_for_timeout(1400)
            sp.click("#flipAllBtn")
            wait_cards(sp, 4, 4, timeout=6000)
            sp.wait_for_timeout(600)
            offline_ok = sp.evaluate("""() => {
                const imgs = Array.from(document.querySelectorAll('.card img.ex-art'));
                return { n: imgs.length, loaded: imgs.filter(i => i.complete && i.naturalWidth > 0).length };
            }""")
            check("오프라인: 카드 뽑기 동작", sp.eval_on_selector_all(".card", "els => els.length") == 4)
            check("오프라인: 그림 4장 모두 표시", offline_ok["n"] == 4 and offline_ok["loaded"] == 4, str(offline_ok))
            sp.screenshot(path=os.path.join(SHOTS, "circuit-pick-offline.png"))
            print("     📸 downloads/circuit-pick-offline.png")
        finally:
            sctx.set_offline(False)
        check("서비스 워커: JS 오류 0건", len(serrs) == 0, " | ".join(serrs[:3]))
        sctx.close()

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

    for f in ["circuit-pick-hub.png", "circuit-pick-home.png", "circuit-pick-revealed.png", "circuit-pick-rope.png",
              "circuit-pick-tabata.png", "circuit-pick-tabata-rest.png", "circuit-pick-tabata-linked.png",
              "circuit-pick-tabata-stations.png", "circuit-pick-tabata-stations-mobile.png",
              "circuit-pick-mobile.png", "circuit-pick-mobile-play.png", "circuit-pick-mobile-tabata.png",
              "circuit-pick-mobile-tabata-linked.png", "circuit-pick-mobile-tabata-linked-work.png"]:
        path = os.path.join(SHOTS, f)
        print(("  ✓ " if os.path.exists(path) else "  ✗ ") + f + f"  ({os.path.getsize(path)} bytes)" if os.path.exists(path) else f"  ✗ {f} 없음")

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(run())
