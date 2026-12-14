#!/usr/bin/env python3
"""
CIRCUIT PICK 빠른 검증 (약 1분)
------------------------------------------------
이번 배포의 핵심 7가지만 확인합니다. (전체 검증은 tests/verify-browser.py)

1) 단위 테스트 (tests/index.html)
2) 뒤로가기: 카드 → 타바타 → 카드 복귀(카드 유지)
3) ⚙️ 설정: 달리는 중 자동 접힘 / 일시정지·초기화 때 다시 보임
4) 가로 휴대폰 844x390 · 915x412: 구역 카드 6장 잘림 없음
5) 노래 시작·이동 슬라이더
6) 줄넘기 큰 이름(이모지 없음) — 모바일 구역/다같이 · TV
7) 구역 번호 배지 크기 · 가로 넘침 0 · JS 오류 0

실행:  python3 tests/verify-quick.py [주소]
  python3 tests/verify-quick.py                                  # 로컬
  python3 tests/verify-quick.py https://.../circuit-pick/         # 라이브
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
import time
import urllib.request
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")

PORT = 8831
# 실행할 때 주소를 주면 그 주소(예: 라이브 GitHub Pages)를 검사합니다.
BASE = (sys.argv[1].rstrip("/") if len(sys.argv) > 1 else f"http://127.0.0.1:{PORT}")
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
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def no_overflow(page):
    return page.evaluate("""() => {
        const d = document.documentElement, b = document.body;
        return Math.max(d.scrollWidth, b.scrollWidth) <= Math.ceil(window.innerWidth) + 1
            && Math.max(d.scrollHeight, b.scrollHeight) <= Math.ceil(window.innerHeight) + 1;
    }""")


def make_wav(path, sec=12.0, freq=392.0, rate=22050):
    n = int(rate * sec)
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(18000 * math.sin(2 * math.pi * freq * t / rate))) for t in range(n)))


def enter(page, mode="circuit"):
    guard = 0
    while not page.is_visible("#viewHome") and guard < 4:
        page.click("#backBtn")
        page.wait_for_timeout(240)
        guard += 1
    page.click(f"#hubCards .hub-card[data-mode='{mode}']")
    page.wait_for_timeout(320)


def dealt(page, n, timeout=20000):
    page.wait_for_function(
        """(n) => {
            const g = document.querySelector('#grid');
            return g && g.dataset.phase === 'dealt' && document.querySelectorAll('.card').length === n;
        }""",
        arg=n, timeout=timeout)


def flipped(page, n, timeout=9000):
    page.wait_for_function(
        "(n) => document.querySelectorAll('.card.flipped').length === n", arg=n, timeout=timeout)


def st(page):
    return page.evaluate("() => window.CircuitPickTest.state()")


def new_page(browser, w, h, mobile=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=mobile, has_touch=mobile)
    p = ctx.new_page()
    errs = []
    p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    p.goto(BASE + "/index.html", wait_until="load")
    p.evaluate("() => localStorage.clear()")
    p.reload(wait_until="load")
    p.wait_for_timeout(350)
    return ctx, p, errs


KEEP_ROPE = ["rope_fbspread", "rope_lrcross", "rope_untie", "rope_alttwo", "rope_elephant"]

# 📡 연동 검증용 방 (실제 Firebase RTDB · 테스트 앞뒤로 비웁니다)
RTDB = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/dojangs/cp_9917"


def rtdb(method, path="", body=None):
    url = RTDB + path + ".json"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read().decode()
        return json.loads(raw) if raw and raw != "null" else None
    except Exception as e:
        print("     (RTDB", method, path, "실패:", e, ")")
        return None


def run():
    httpd = serve() if len(sys.argv) <= 1 else None
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # 1) 단위 테스트 -------------------------------------------------
        section("1. 단위 테스트")
        c0 = browser.new_context(viewport={"width": 1280, "height": 720})
        p0 = c0.new_page()
        p0.goto(BASE + "/tests/index.html", wait_until="load")
        p0.wait_for_function("() => window.__testResults && window.__testResults.total > 0", timeout=15000)
        tr = p0.evaluate("() => window.__testResults")
        check("단위 테스트 전부 통과", tr["failed"] == 0 and tr["total"] >= 300,
              f"{tr['total'] - tr['failed']} / {tr['total']}")
        c0.close()

        # 2) 뒤로가기 + 3) 설정 접힘 + 7) 배지/무대 --------------------------
        section("2. 뒤로가기 · ⚙️ 설정 · 무대 확대 (1280x720)")
        c1, p1, e1 = new_page(browser, 1280, 720)
        enter(p1, "circuit")
        for _ in range(2):
            p1.click("#cntPlus")
        p1.click("#startBtn")
        dealt(p1, 6)
        p1.wait_for_timeout(250)
        p1.click("#flipAllBtn")
        flipped(p1, 6)
        p1.wait_for_timeout(350)
        names = p1.eval_on_selector_all(".card", "els => els.map(e => (e.querySelector('.bname,.rname')||{}).textContent)")
        p1.click("#tabataLinkBtn")
        p1.wait_for_timeout(650)
        check("카드 → 타바타 (‹ 이전 버튼)", p1.inner_text("#backBtn").strip() == "이전", p1.inner_text("#backBtn"))
        p1.go_back()
        p1.wait_for_timeout(550)
        back_names = p1.eval_on_selector_all(".card", "els => els.map(e => (e.querySelector('.bname,.rname')||{}).textContent)")
        check("뒤로가기 → 카드 6장 그대로", back_names == names and p1.is_visible("#viewPlay"),
              str(back_names))
        check("뒤로가기 후 뒤집힘 유지", p1.eval_on_selector_all(".card.flipped", "els => els.length") == 6)

        # 설정 접힘/펼침 + 무대 확대
        p1.click("#tabataLinkBtn")
        p1.wait_for_timeout(650)
        p1.click("#tabView button[data-view='stations']")
        p1.wait_for_timeout(600)
        idle_h = p1.evaluate("() => document.querySelector('#tabDisplay').getBoundingClientRect().height")
        check("준비: 설정 카드 보임", p1.is_visible("#tabCfg"))
        # 준비 6초: 화면 READY(1초) → 5·4·3·2·1 → Start! — 화면·띵·목소리가 같은 순간
        check("준비: 시작 전 화면이 READY", p1.inner_text("#tabCount").strip() == "READY", p1.inner_text("#tabCount"))
        check("코치 목소리 wav 미리 받아 둠 (11개)",
              p1.evaluate("() => ['ready','5','4','3','2','1','start','rest','done','halfway','complete']"
                          ".every(n => Sfx.hasClip(n))"))
        onset = p1.evaluate("""async () => {
            const r = await fetch('audio/5.wav');
            const b = await r.arrayBuffer();
            const ac = new (window.AudioContext || window.webkitAudioContext)();
            const buf = await new Promise(res => ac.decodeAudioData(b, res, res));
            const d = buf.getChannelData(0);
            /* -48dB(0.004)보다 큰 첫 샘플 = 말이 시작되는 지점 (wav라 인코더 지연 없음) */
            let i = 0;
            while (i < d.length && Math.abs(d[i]) < 0.004) i++;
            const out = {ms: Math.round(i / buf.sampleRate * 10000) / 10, lenMs: Math.round(buf.duration * 1000)};
            try { ac.close(); } catch (e) {}
            return out;
        }""")
        check("코치 음성: 파일 앞 무음 없이 5ms 안에 소리 시작 (지연 0ms)", onset["ms"] <= 5 and 400 <= onset["lenMs"] <= 520, str(onset))
        p1.evaluate("""() => {
            window.__counts = [];
            const el = document.querySelector('#tabCount');
            new MutationObserver(() => window.__counts.push([el.textContent, performance.now()]))
                .observe(el, {childList: true, characterData: true, subtree: true});
            window.__sync = [];
            const tick = Sfx.tabataTick;
            Sfx.tabataTick = function () { window.__sync.push(['tick', performance.now()]); return tick.apply(this, arguments); };
            const play = Sfx.playClip;
            Sfx.playClip = function (n) { window.__sync.push(['voice:' + n, performance.now()]); return play.apply(this, arguments); };
        }""")
        p1.click("#tabStart")
        p1.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=12000)
        p1.wait_for_timeout(350)
        raw = p1.evaluate("() => window.__counts")
        seq = []
        for v, t in raw:
            if not seq or seq[-1][0] != v:
                seq.append([v, t])
        shown = [v for v, t in seq]
        check("타바타 준비: 화면 5·4·3·2·1 (6은 세지 않음, 시작 전은 READY)",
              shown[:5] == ["5", "4", "3", "2", "1"], str(shown[:8]))
        gaps = [round(seq[i + 1][1] - seq[i][1]) for i in range(min(4, len(seq) - 1))]
        check("타바타 준비: 숫자 간격 1초", len(gaps) == 4 and all(860 <= g <= 1190 for g in gaps), str(gaps))
        spoken = p1.evaluate("() => window.CircuitPickTest.state().spoken.slice(0, 7)")
        check("타바타: 준비 목소리 순서 (Ready! → 5·4·3·2·1 → Start!)",
              spoken == ["Ready!", "5", "4", "3", "2", "1", "Start!"], str(spoken))
        ev = p1.evaluate("() => window.__sync")
        pairs = {}
        for i in range(len(ev) - 1):
            if ev[i][0] == "tick" and ev[i + 1][0].startswith("voice:"):
                pairs[ev[i + 1][0]] = round(ev[i + 1][1] - ev[i][1], 1)
        check("타바타: 띵 소리와 목소리 같은 순간(±20ms)", len(pairs) >= 5 and max(abs(v) for v in pairs.values()) <= 20,
              str(pairs))
        check("타바타: Stop! 멘트 없음 (휴식은 효과음만)",
              p1.evaluate("() => window.CircuitPickTest.state().spoken.indexOf('Stop!') < 0"))
        run_h = p1.evaluate("() => document.querySelector('#tabDisplay').getBoundingClientRect().height")
        check("달리는 중: 설정 자동 접힘", p1.eval_on_selector("#tabCfg", "e => e.hidden") is True)
        check("달리는 중: 무대가 커짐", run_h > idle_h + 40, f"{idle_h:.0f} → {run_h:.0f}")
        check("달리는 중: 구역 카드 6장", len(st(p1)["stations"]) == 6, str(len(st(p1)["stations"])))
        check("달리는 중: 번호 배지 큼(18px 이상)",
              p1.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.st-num')).fontSize) >= 18"),
              p1.evaluate("() => getComputedStyle(document.querySelector('.st-num')).fontSize"))
        check("달리는 중: 넘침 없음 · JS 오류 0", no_overflow(p1) and len(e1) == 0, " | ".join(e1[:2]))
        p1.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-stations.png"))
        print("     📸 downloads/circuit-pick-tabata-stations.png")
        p1.click("#tabPause")
        p1.wait_for_timeout(450)
        check("일시정지: 설정 카드 다시 보임", p1.is_visible("#tabCfg"))
        p1.click("#tabReset")
        p1.wait_for_timeout(300)
        c1.close()

        # 4) 가로 휴대폰 ------------------------------------------------
        section("3. 가로 휴대폰 844x390 · 915x412")
        for (W, H) in [(844, 390), (915, 412)]:
            c2, p2, e2 = new_page(browser, W, H, mobile=True)
            enter(p2, "circuit")
            for _ in range(2):
                p2.click("#cntPlus")
            p2.click("#startBtn")
            dealt(p2, 6)
            p2.wait_for_timeout(200)
            p2.click("#flipAllBtn")
            flipped(p2, 6)
            p2.wait_for_timeout(300)
            p2.click("#tabataLinkBtn")
            p2.wait_for_timeout(600)
            p2.click("#tabView button[data-view='stations']")
            p2.wait_for_timeout(900)
            geo = p2.evaluate("""() => {
                const vh = innerHeight, vw = innerWidth;
                const cards = [...document.querySelectorAll('.st-card')].map(c => {
                    const r = c.getBoundingClientRect();
                    return {t: r.top, b: r.bottom, l: r.left, r: r.right, h: r.height};
                });
                return {vh, vw, n: cards.length, cards,
                        allIn: cards.every(c => c.h > 0 && c.t >= -1 && c.b <= vh + 1 && c.l >= -1 && c.r <= vw + 1),
                        noScroll: document.documentElement.scrollHeight <= Math.ceil(vh) + 1};
            }""")
            tag = f"{W}x{H}"
            check(f"가로 {tag}: 설정 자동 접힘", p2.eval_on_selector("#tabCfg", "e => e.hidden") is True)
            check(f"가로 {tag}: 6장 모두 화면 안", geo["n"] == 6 and geo["allIn"],
                  str([(round(c["t"]), round(c["b"])) for c in geo["cards"]]))
            check(f"가로 {tag}: 스크롤·넘침 없음", geo["noScroll"] and no_overflow(p2))
            p2.click("#tabStart")
            p2.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
            p2.wait_for_timeout(500)
            run_geo = p2.evaluate("""() => {
                const vh = innerHeight;
                const cards = [...document.querySelectorAll('.st-card')].map(c => c.getBoundingClientRect());
                return cards.length === 6 && cards.every(r => r.height > 0 && r.top >= -1 && r.bottom <= vh + 1);
            }""")
            check(f"가로 {tag}: 달리는 중에도 6장 화면 안", run_geo)
            if W == 844:
                p2.wait_for_timeout(1600)  # 토스트 사라진 뒤
                p2.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-landscape.png"))
                print("     📸 downloads/circuit-pick-tabata-landscape.png")
            check(f"가로 {tag}: JS 오류 0", len(e2) == 0, " | ".join(e2[:2]))
            c2.close()

        # 5) 노래 슬라이더 ------------------------------------------------
        section("4. 노래 시작·이동 슬라이더")
        wav = os.path.join(tempfile.gettempdir(), "cp_quick_music.wav")
        make_wav(wav, sec=12.0)
        c3, p3, e3 = new_page(browser, 390, 844, mobile=True)
        enter(p3, "tabata")
        p3.set_input_files("#tabMusicFile", wav)
        p3.wait_for_function("() => window.CircuitPickTest.state().music.duration > 0", timeout=10000)
        p3.wait_for_timeout(300)
        ready_fit = p3.evaluate("""() => {
            const el = document.querySelector('#tabCount'), d = document.querySelector('#tabDisplay');
            const r = el.getBoundingClientRect(), dr = d.getBoundingClientRect();
            return {t: el.textContent.trim(), over: el.scrollWidth - el.clientWidth,
                    inside: r.left >= dr.left - 1 && r.right <= dr.right + 1,
                    fs: Math.round(parseFloat(getComputedStyle(el).fontSize))};
        }""")
        check("준비 READY: 390x844에서 안 잘림",
              ready_fit["t"] == "READY" and ready_fit["over"] <= 1 and ready_fit["inside"], str(ready_fit))
        check("노래 슬라이더 보임", p3.is_visible("#tabSeekWrap"))
        check("노래 슬라이더 시간 표시", "0:12" in p3.inner_text("#tabSeekTime"), p3.inner_text("#tabSeekTime"))
        p3.eval_on_selector("#tabSeek", "e => { e.value='5'; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); }")
        p3.wait_for_timeout(300)
        check("시작 위치 5초로 이동", abs(st(p3)["music"]["time"] - 5) < 0.6, str(st(p3)["music"]["time"]))
        check("시작 위치 기억", abs(st(p3)["music"]["startAt"] - 5) < 0.6, str(st(p3)["music"]["startAt"]))
        check("노래 슬라이더 화면 안", p3.evaluate("""() => {
            const r = document.querySelector('#tabSeekWrap').getBoundingClientRect();
            return r.left >= -1 && r.right <= innerWidth + 1;
        }""") and no_overflow(p3))
        p3.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-music-seek.png"))
        print("     📸 downloads/circuit-pick-tabata-music-seek.png")
        check("노래 슬라이더 JS 오류 0", len(e3) == 0, " | ".join(e3[:2]))
        c3.close()

        # 6) 줄넘기 큰 이름 ------------------------------------------------
        section("5. 줄넘기 = 이모지 없이 큰 이름")
        c4, p4, e4 = new_page(browser, 390, 844, mobile=True)
        p4.evaluate("""(keep) => {
            localStorage.setItem('cp_disabled_v2', JSON.stringify({
                circuit: [], rope: CircuitCore.ROPE_DECK.map(e => e.id).filter(id => keep.indexOf(id) < 0)
            }));
            localStorage.setItem('cp_settings_v1', JSON.stringify({mode:'rope', count:5, difficulty:'all'}));
        }""", KEEP_ROPE)
        p4.reload(wait_until="load")
        p4.wait_for_timeout(400)
        enter(p4, "rope")
        p4.click("#startBtn")
        dealt(p4, 5, timeout=15000)
        p4.wait_for_timeout(250)
        p4.click("#flipAllBtn")
        flipped(p4, 5)
        p4.wait_for_timeout(400)
        deck = p4.evaluate("""() => [...document.querySelectorAll('#grid .card.rope .rname')].map(w => {
            const r = w.getBoundingClientRect(), c = w.closest('.card').getBoundingClientRect();
            return {n: w.textContent.trim(), over: w.scrollWidth - w.clientWidth,
                    inside: r.left >= c.left - 1 && r.right <= c.right + 1};
        })""")
        check("줄넘기 카드: 긴 이름 0자 잘림", len(deck) == 5 and all(d["over"] <= 1 and d["inside"] for d in deck), str(deck))
        p4.click("#tabataLinkBtn")
        p4.wait_for_timeout(600)
        p4.click("#tabView button[data-view='stations']")
        p4.wait_for_timeout(450)
        check("줄넘기 타바타: 큰 이모지 없음",
              p4.eval_on_selector_all(".st-card .tab-ex-emoji", "els => els.length") == 0)
        words = p4.evaluate("""() => [...document.querySelectorAll('.st-card .st-bigword')].map(w => {
            const r = w.getBoundingClientRect(), c = w.closest('.st-card').getBoundingClientRect();
            return {n: w.textContent.trim(), fs: parseFloat(getComputedStyle(w).fontSize),
                    over: w.scrollWidth - w.clientWidth, cut: w.scrollHeight - w.clientHeight,
                    inside: r.left >= c.left - 1 && r.right <= c.right + 1 && r.top >= c.top - 1 && r.bottom <= c.bottom + 1};
        })""")
        check("줄넘기 타바타: 이름 크게(12px 이상)", len(words) == 5 and all(w["fs"] >= 12 for w in words),
              str([(w["n"], round(w["fs"], 1)) for w in words]))
        check("줄넘기 타바타: 이름 안 잘림", all(w["over"] <= 1 and w["cut"] <= 1 and w["inside"] for w in words), str(words))
        p4.click("#tabStart")
        p4.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
        p4.wait_for_timeout(450)
        p4.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-rope-stations.png"))
        print("     📸 downloads/circuit-pick-tabata-rope-stations.png")
        p4.click("#tabPause")
        p4.wait_for_timeout(300)
        p4.click("#tabView button[data-view='group']")
        p4.wait_for_timeout(450)
        check("줄넘기 다같이: 큰 이름만", p4.is_visible("#tabExArt .tab-ex-word")
              and p4.eval_on_selector_all("#tabExArt .tab-ex-emoji", "els => els.length") == 0
              and p4.is_visible("#tabExName") is False)
        p4.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-rope-group.png"))
        print("     📸 downloads/circuit-pick-tabata-rope-group.png")
        check("줄넘기 타바타 JS 오류 0", len(e4) == 0, " | ".join(e4[:2]))
        c4.close()

        # TV에서도 큰 이름
        c5, p5, e5 = new_page(browser, 1280, 720)
        p5.evaluate("""(keep) => {
            localStorage.setItem('cp_disabled_v2', JSON.stringify({
                circuit: [], rope: CircuitCore.ROPE_DECK.map(e => e.id).filter(id => keep.indexOf(id) < 0)
            }));
            localStorage.setItem('cp_settings_v1', JSON.stringify({mode:'rope', count:5, difficulty:'all'}));
        }""", KEEP_ROPE)
        p5.reload(wait_until="load")
        p5.wait_for_timeout(400)
        enter(p5, "rope")
        p5.click("#startBtn")
        dealt(p5, 5, timeout=15000)
        p5.wait_for_timeout(250)
        p5.click("#flipAllBtn")
        flipped(p5, 5)
        p5.wait_for_timeout(350)
        p5.click("#tabataLinkBtn")
        p5.wait_for_timeout(600)
        p5.click("#tabView button[data-view='stations']")
        p5.wait_for_timeout(400)
        p5.click("#tabStart")
        p5.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=9000)
        p5.wait_for_timeout(500)
        tv = p5.evaluate("""() => [...document.querySelectorAll('.st-card .st-bigword')].map(w => ({
            fs: parseFloat(getComputedStyle(w).fontSize), over: w.scrollWidth - w.clientWidth,
            cut: w.scrollHeight - w.clientHeight}))""")
        check("TV: 줄넘기 이름 큼(24px 이상)", len(tv) == 5 and all(t["fs"] >= 24 for t in tv), str([round(t["fs"], 1) for t in tv]))
        check("TV: 이름 안 잘림", all(t["over"] <= 1 and t["cut"] <= 1 for t in tv), str(tv))
        check("TV: 번호 배지 큼(18px 이상)",
              p5.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.st-num')).fontSize) >= 18"),
              p5.evaluate("() => getComputedStyle(document.querySelector('.st-num')).fontSize"))
        p5.screenshot(path=os.path.join(SHOTS, "circuit-pick-tabata-rope-tv.png"))
        print("     📸 downloads/circuit-pick-tabata-rope-tv.png")
        check("TV: 넘침 없음 · JS 오류 0", no_overflow(p5) and len(e5) == 0, " | ".join(e5[:2]))
        c5.close()

        # 6) 📡 폰↔PC 연동 (실제 방 9917) --------------------------
        section("6. 📡 TV/폰 연동 (실제 방 9917)")
        rtdb("DELETE")
        c6, p6, e6 = new_page(browser, 1280, 720)
        p6.click("#syncBtn")
        p6.wait_for_timeout(250)
        check("연동: 📡 알약 누르면 모달", p6.is_visible("#syncModal"))
        check("연동: 방 번호 기본 0000", p6.input_value("#syncRoom") == "0000", p6.input_value("#syncRoom"))
        check("연동: 알약 ⚪ 단독", "단독" in p6.inner_text("#syncPill"), p6.inner_text("#syncPill"))
        p6.fill("#syncRoom", "9917")
        p6.click("#syncConnect")
        p6.wait_for_function("() => window.CircuitPickTest.state().sync.connected", timeout=30000)
        check("연동: 🟢 9917 알약", "9917" in p6.inner_text("#syncPill"), p6.inner_text("#syncPill"))
        check("연동: 연결 상태 문구", "9917" in p6.inner_text("#syncStatus"), p6.inner_text("#syncStatus"))
        p6.screenshot(path=os.path.join(SHOTS, "circuit-pick-sync-modal.png"))
        print("     📸 downloads/circuit-pick-sync-modal.png")
        p6.click("#syncClose")
        p6.wait_for_timeout(300)
        check("연동: 모달 닫힘", p6.is_visible("#syncModal") is False)

        # 다른 기기(폰)가 뽑은 3장 + 타바타로 넘어간 상태를 방에 올림
        now_ms = int(time.time() * 1000)
        cards3 = [
            {"id": "rope_moa", "name": "모아뛰기", "emoji": "🪢", "cat": "rope", "amount": 30, "unit": "회", "target": "30회", "tip": "", "flipped": False, "tier": "beginner"},
            {"id": "rope_twist", "name": "트위스트뛰기", "emoji": "🌀", "cat": "rope", "amount": 20, "unit": "회", "target": "20회", "tip": "", "flipped": False, "tier": "beginner"},
            {"id": "rope_2jung", "name": "2중뛰기", "emoji": "⚡", "cat": "rope", "amount": 10, "unit": "회", "target": "10회", "tip": "", "flipped": False, "tier": "intermediate"},
        ]
        rtdb("PUT", "/state", {
            "v": 1, "view": "play", "mode": "rope", "count": 3, "difficulty": "all",
            "cards": cards3, "queue": [],
            "tabata": {"workout": 20, "rest": 10, "rounds": 8, "display": "group", "running": False,
                       "paused": False, "done": False, "elapsed": 0, "songId": "", "offset": 0},
            "senderId": "remote-test", "updatedAt": now_ms,
        })
        try:
            p6.wait_for_function("() => window.CircuitPickTest.state().view === 'play' "
                                 "&& document.querySelectorAll('.card').length === 3", timeout=15000)
            ok_cards = p6.eval_on_selector_all(".card .rname", "els => els.map(e => e.textContent.trim())")
            check("연동: 폰이 뽑은 카드 3장이 PC에 그대로", ok_cards == ["모아뛰기", "트위스트뛰기", "2중뛰기"], str(ok_cards))
        except Exception as ex:
            check("연동: 폰이 뽑은 카드 3장이 PC에 그대로", False, str(ex)[:120])

        # PC에서 뒤집으면 → 방에 발행되는지 (반대 방향)
        p6.click("#flipAllBtn")
        flipped(p6, 3)
        sent = None
        for _ in range(24):
            sent = rtdb("GET", "/state")
            if sent and sent.get("senderId") not in (None, "remote-test") and \
                    len(sent.get("cards") or []) == 3 and all(c.get("flipped") for c in sent["cards"]):
                break
            time.sleep(0.25)
        check("연동: PC에서 뒤집은 것이 방에 올라감",
              bool(sent) and sent.get("senderId") not in (None, "remote-test")
              and all(c.get("flipped") for c in (sent.get("cards") or [])),
              json.dumps((sent or {}).get("cards") or [], ensure_ascii=False)[:120])
        check("연동: 상태에 화면·모드·난이도 포함",
              bool(sent) and sent.get("view") == "play" and sent.get("mode") == "rope" and sent.get("difficulty") == "all",
              str({k: (sent or {}).get(k) for k in ("view", "mode", "difficulty")}))

        # 폰에서 초기화(홈으로) → PC도 홈으로
        rtdb("PUT", "/state", {
            "v": 1, "view": "home", "mode": "rope", "count": 3, "difficulty": "all", "cards": [], "queue": [],
            "tabata": {"workout": 20, "rest": 10, "rounds": 8, "display": "group", "running": False,
                       "paused": False, "done": False, "elapsed": 0, "songId": "", "offset": 0},
            "senderId": "remote-test-2", "updatedAt": int(time.time() * 1000) + 5,
        })
        try:
            p6.wait_for_function("() => window.CircuitPickTest.state().view === 'home'", timeout=9000)
            check("연동: 폰이 홈으로 가면 PC도 홈", True)
        except Exception as ex:
            check("연동: 폰이 홈으로 가면 PC도 홈", False, str(ex)[:100])

        p6.click("#syncBtn")
        p6.wait_for_timeout(250)
        p6.click("#syncDisconnect")
        p6.wait_for_timeout(350)
        check("연동 끊기: 알약 ⚪ 단독", "단독" in p6.inner_text("#syncPill"), p6.inner_text("#syncPill"))
        check("연동: 넘침 없음 · JS 오류 0",
              p6.evaluate("""() => { const d = document.documentElement, b = document.body;
                 return Math.max(d.scrollWidth, b.scrollWidth) <= innerWidth + 1; }""") and len(e6) == 0,
              " | ".join(e6[:2]))
        rtdb("DELETE")
        c6.close()

        # 7) 🎵 우리 도장 노래 목록 ----------------------------------
        section("7. 🎵 우리 도장 노래 목록")
        wav4 = os.path.join(tempfile.gettempdir(), "cp_song_test.wav")
        make_wav(wav4, sec=3.0, freq=440.0, rate=8000)
        c7, p7, e7 = new_page(browser, 390, 844, mobile=True)
        enter(p7, "tabata")
        check("노래: 헤더 알약 화면 안", p7.evaluate("""() => {
            const r = document.querySelector('#syncBtn').getBoundingClientRect();
            return r.left >= 0 && r.right <= innerWidth + 1; }"""))
        p7.click("#tabMusicBtn")
        p7.wait_for_timeout(300)
        check("노래: 🎵 노래 고르기 → 목록 모달", p7.is_visible("#songModal"))
        p7.set_input_files("#songFile", wav4)
        try:
            p7.wait_for_function("() => window.CircuitPickTest.state().songs.local >= 1", timeout=15000)
            row = p7.inner_text(".song-row")
            check("노래: 올린 노래가 목록에 (이름·길이)", "cp_song_test" in row and "0:0" in row, row)
        except Exception as ex:
            check("노래: 올린 노래가 목록에 (이름·길이)", False, str(ex)[:120])
        p7.screenshot(path=os.path.join(SHOTS, "circuit-pick-song-library.png"))
        print("     📸 downloads/circuit-pick-song-library.png")
        idx = p7.evaluate("""() => new Promise(res => {
            const r = indexedDB.open('cp_songs_db', 1);
            r.onsuccess = () => { const q = r.result.transaction('songs','readonly').objectStore('songs').getAll();
                q.onsuccess = () => res(q.result.map(x => x.name)); q.onerror = () => res(null); };
            r.onerror = () => res(null); }) """)
        check("노래: IndexedDB(cp_songs_db)에 저장", isinstance(idx, list) and len(idx) == 1, str(idx))

        p7.click(".song-row [data-pick]")
        p7.wait_for_timeout(700)
        check("노래: [선택] → 모달 닫힘", p7.is_visible("#songModal") is False)
        check("노래: 버튼에 곡 제목", "cp_song_test" in p7.inner_text("#tabSongLabel"), p7.inner_text("#tabSongLabel"))
        check("노래: 재생 준비(길이 인식)", st(p7)["music"]["loaded"] and st(p7)["music"]["duration"] > 0,
              str(st(p7)["music"])[:120])
        check("노래: 선택 상태 저장", st(p7)["song"]["name"] == "cp_song_test", str(st(p7)["song"]))

        p7.click("#tabMusicBtn")
        p7.wait_for_timeout(300)
        p7.click(".song-row [data-sdel]")
        p7.wait_for_timeout(150)
        p7.click(".song-row [data-sdel]")
        p7.wait_for_timeout(600)
        check("노래: [🗑️] 두 번 → 목록에서 사라짐", p7.eval_on_selector_all(".song-row", "els => els.length") == 0,
              str(p7.eval_on_selector_all(".song-row", "els => els.length")))
        idx2 = p7.evaluate("""() => new Promise(res => {
            const r = indexedDB.open('cp_songs_db', 1);
            r.onsuccess = () => { const q = r.result.transaction('songs','readonly').objectStore('songs').getAll();
                q.onsuccess = () => res(q.result.length); q.onerror = () => res(null); };
            r.onerror = () => res(null); }) """)
        check("노래: IndexedDB에서도 삭제", idx2 == 0, str(idx2))
        p7.click("#songClose")
        p7.wait_for_timeout(300)
        check("노래: 모달 닫기", p7.is_visible("#songModal") is False)
        check("노래: 390x844 넘침 없음 · JS 오류 0", no_overflow(p7) and len(e7) == 0, " | ".join(e7[:2]))
        c7.close()

        # 8) 🔊 코치 목소리 강화 + 1~5바퀴 --------------------------------
        section("8. 🔊 코치 목소리 크게 · 1~5바퀴 (390x844 · 1280x720)")
        clips = None
        c8, p8, e8 = new_page(browser, 390, 844, mobile=True)
        enter(p8, "circuit")
        for _ in range(2):
            p8.click("#cntPlus")
        p8.click("#startBtn")
        dealt(p8, 6)
        p8.wait_for_timeout(250)
        p8.click("#flipAllBtn")
        flipped(p8, 6)
        p8.wait_for_timeout(300)
        p8.click("#tabataLinkBtn")
        p8.wait_for_timeout(700)

        # 1~5바퀴 칩
        laps = p8.evaluate("""() => {
            const box = document.querySelector('#tabLaps');
            const btns = [...box.querySelectorAll('button')].map(b => {
                const r = b.getBoundingClientRect();
                return {laps: +b.dataset.laps, text: b.textContent.trim(), on: b.classList.contains('on'),
                        w: Math.round(r.width), h: Math.round(r.height),
                        inView: r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1,
                        cut: b.scrollWidth - b.clientWidth};
            });
            return {hidden: box.hidden, n: btns.length, btns, wrap: getComputedStyle(box).flexWrap};
        }""")
        check("바퀴: 칩 5개 (1·2·3·4·5바퀴)",
              (not laps["hidden"]) and laps["n"] == 5 and [b["laps"] for b in laps["btns"]] == [1, 2, 3, 4, 5],
              str(laps))
        check("바퀴: 6동작 기준 라벨 (1바퀴(6R) … 5바퀴(30R))",
              [b["text"] for b in laps["btns"]] == [f"{i}바퀴({6 * i}R)" for i in range(1, 6)],
              str([b["text"] for b in laps["btns"]]))
        check("바퀴: 390px에서 5개 모두 화면 안 · 글자 잘림 없음",
              all(b["inView"] and b["cut"] <= 1 and b["w"] > 24 for b in laps["btns"]), str(laps["btns"]))
        check("바퀴: 좁으면 다음 줄로 넘어가게(wrap)", laps["wrap"] == "wrap", laps["wrap"])
        ready8 = p8.evaluate("""() => {
            const el = document.querySelector('#tabCount'), d = document.querySelector('#tabDisplay');
            const r = el.getBoundingClientRect(), dr = d.getBoundingClientRect();
            return {t: el.textContent.trim(), fs: Math.round(parseFloat(getComputedStyle(el).fontSize)),
                    over: el.scrollWidth - el.clientWidth,
                    inside: r.left >= dr.left - 1 && r.right <= dr.right + 1};
        }""")
        check("연결된 큐 390px: READY가 무대 안에 (안 잘림)",
              ready8["t"] == "READY" and ready8["over"] <= 1 and ready8["inside"], str(ready8))
        check("바퀴: 기본은 1바퀴가 켜짐", [b["laps"] for b in laps["btns"] if b["on"]] == [1],
              str([b["laps"] for b in laps["btns"] if b["on"]]))
        got = {}
        for n_laps in (2, 3, 4, 5, 1):
            p8.click(f"#tabLaps button[data-laps='{n_laps}']")
            p8.wait_for_timeout(220)
            s8 = st(p8)
            got[n_laps] = (s8["rounds"], p8.eval_on_selector(
                f"#tabLaps button[data-laps='{n_laps}']", "b => b.classList.contains('on')"))
            if n_laps == 5:
                p8.screenshot(path=os.path.join(SHOTS, "circuit-pick-laps-390.png"))
                print("     📸 downloads/circuit-pick-laps-390.png")
        check("바퀴: 누르면 라운드 = 바퀴 × 동작 수 (2→12 · 3→18 · 4→24 · 5→30 · 1→6)",
              [got[k][0] for k in (1, 2, 3, 4, 5)] == [6, 12, 18, 24, 30], str(got))
        check("바퀴: 누른 칩만 켜짐", all(got[k][1] for k in got), str(got))
        check("바퀴: 390px 넘침 없음", no_overflow(p8))

        # 코치 목소리 파일: 피크 -0.5dB · 또렷한 RMS · 0ms 시작
        clips = p8.evaluate("""async () => {
            const names = ['ready','5','4','3','2','1','start','rest','done','halfway','complete'];
            const ac = new (window.AudioContext || window.webkitAudioContext)();
            const out = [];
            for (const n of names) {
                const r = await fetch('audio/' + n + '.wav');
                const b = await r.arrayBuffer();
                const buf = await new Promise(res => ac.decodeAudioData(b, res, res));
                const d = buf.getChannelData(0);
                let peak = 0, sum = 0, i = 0;
                while (i < d.length && Math.abs(d[i]) < 0.004) i++;
                for (let k = 0; k < d.length; k++) { const v = Math.abs(d[k]); if (v > peak) peak = v; sum += d[k] * d[k]; }
                out.push({n: n, onset: +(i / buf.sampleRate * 1000).toFixed(2),
                          peakDb: +(20 * Math.log10(peak || 1e-9)).toFixed(2),
                          rmsDb: +(20 * Math.log10(Math.sqrt(sum / d.length) || 1e-9)).toFixed(2)});
            }
            try { ac.close(); } catch (e) {}
            return out;
        }""")
        check("목소리 파일 11개 모두 피크 -0.5dB까지 올림",
              len(clips) == 11 and all(-1.0 <= c["peakDb"] <= -0.1 for c in clips),
              str([(c["n"], c["peakDb"]) for c in clips]))
        check("목소리 파일: 작은 말끝까지 올라 RMS -19dB 이상(예전 -18~-19dB보다 큼)",
              all(c["rmsDb"] >= -19.0 for c in clips), str([(c["n"], c["rmsDb"]) for c in clips]))
        check("목소리 파일: 앞 무음 없이 5ms 안에 시작(0ms 싱크 유지)",
              all(c["onset"] <= 5 for c in clips), str([(c["n"], c["onset"]) for c in clips]))

        # 목소리 경로: 게인 부스트 + 리미터 · 음악 더킹 0.12
        vinfo = p8.evaluate("() => Sfx.voiceInfo()")
        check("목소리: 게인 2배 이상 부스트", vinfo["gain"] >= 2.0, str(vinfo))
        check("목소리: 리미터(압축)를 거쳐 찢어짐 방지", vinfo["limiter"] is True and vinfo["ratio"] >= 4,
              str(vinfo))
        check("더킹: 음악을 0.12까지 낮춤(예전 0.25)", abs(st(p8)["music"]["duckLevel"] - 0.12) < 1e-6,
              str(st(p8)["music"]["duckLevel"]))

        # 실제 재생: 목소리 동안 음악이 확 낮아지고, 끝나면 부드럽게 돌아옴
        wav8 = os.path.join(tempfile.gettempdir(), "cp_voice_music.wav")
        make_wav(wav8, sec=16.0, freq=330.0)
        p8.set_input_files("#tabMusicFile", wav8)
        p8.wait_for_function("() => window.CircuitPickTest.state().music.duration > 0", timeout=12000)
        p8.eval_on_selector("#tabVol", "e => { e.value='100'; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); }")
        p8.wait_for_timeout(250)
        check("더킹: 음악 볼륨 100%로 맞춤", abs(st(p8)["music"]["volume"] - 1.0) < 0.02 or st(p8)["music"]["playing"] is False,
              str(st(p8)["music"]))
        p8.evaluate("""() => {
            window.__vol = [];
            const t0 = performance.now();
            const iv = setInterval(() => {
                const s = window.CircuitPickTest.state();
                window.__vol.push([Math.round(performance.now() - t0), +s.music.volume.toFixed(3), s.phase, s.count]);
            }, 40);
            setTimeout(() => clearInterval(iv), 7200);
        }""")
        p8.click("#tabStart")
        p8.wait_for_function("() => window.CircuitPickTest.state().phase === 'work'", timeout=15000)
        p8.wait_for_timeout(1400)
        vol = p8.evaluate("() => window.__vol")
        ducks = [v for v in vol if v[1] <= 0.18]
        back = [v for v in vol if v[2] == "work" and v[1] >= 0.85]
        check("더킹: 목소리 동안 음악이 0.18 아래로 내려감", len(ducks) >= 3 and min(v[1] for v in vol) <= 0.16,
              str([v for v in vol if v[1] < 0.5][:8]))
        check("더킹: 목소리 끝나면 음악이 원래대로 돌아옴", len(back) >= 3, str(back[:5]))
        check("더킹: 재생 중 JS 오류 0 · 넘침 없음", len(e8) == 0 and no_overflow(p8), " | ".join(e8[:2]))
        p8.screenshot(path=os.path.join(SHOTS, "circuit-pick-voice-duck-390.png"))
        print("     📸 downloads/circuit-pick-voice-duck-390.png")
        p8.click("#tabPause")
        p8.wait_for_timeout(250)
        c8.close()

        # 큰 화면(TV/PC 1280x720)에서도 1~5바퀴가 한 줄에 잘 보임
        c9, p9, e9 = new_page(browser, 1280, 720)
        enter(p9, "circuit")
        p9.click("#startBtn")
        dealt(p9, 4)
        p9.wait_for_timeout(250)
        p9.click("#flipAllBtn")
        flipped(p9, 4)
        p9.wait_for_timeout(300)
        p9.click("#tabataLinkBtn")
        p9.wait_for_timeout(700)
        tvl = p9.evaluate("""() => {
            const box = document.querySelector('#tabLaps');
            const btns = [...box.querySelectorAll('button')].map(b => {
                const r = b.getBoundingClientRect();
                return {t: b.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height),
                        inView: r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1};
            });
            return {n: btns.length, btns, h: Math.round(box.getBoundingClientRect().height)};
        }""")
        check("PC/TV: 1~5바퀴 5개 모두 화면 안", tvl["n"] == 5 and all(b["inView"] for b in tvl["btns"]), str(tvl))
        check("PC/TV: 4동작 라벨(1바퀴(4R) … 5바퀴(20R))",
              [b["t"] for b in tvl["btns"]] == [f"{i}바퀴({4 * i}R)" for i in range(1, 6)], str([b["t"] for b in tvl["btns"]]))
        p9.click("#tabLaps button[data-laps='5']")
        p9.wait_for_timeout(250)
        check("PC/TV: 5바퀴 → 20라운드", st(p9)["rounds"] == 20, str(st(p9)["rounds"]))
        check("PC/TV: 1280x720 넘침 없음 · JS 오류 0", no_overflow(p9) and len(e9) == 0, " | ".join(e9[:2]))
        p9.screenshot(path=os.path.join(SHOTS, "circuit-pick-laps-tv.png"))
        print("     📸 downloads/circuit-pick-laps-tv.png")
        c9.close()

        # 9) 🎟️ 추억의 뽑기 시트 여러 장 (v21) ----------------------------
        section("9. 🎟️ 뽑기 시트 여러 장 (1280x720 · 390x844)")
        c10, p10, e10 = new_page(browser, 1280, 720)
        p10.click("#hubCards .hub-card[data-mode='dice']")
        p10.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
        p10.click("#toolsTabs .tool-tab[data-tool='draw']")
        p10.wait_for_function("() => CircuitPickTest.state().tool === 'draw'", timeout=5000)
        p10.wait_for_timeout(300)

        def dstate():
            return p10.evaluate("() => CircuitPickTest.state().draw")

        def chips10():
            return p10.evaluate("""() => [...document.querySelectorAll('#drawSheets .draw-sheet')].map(b => {
                const r = b.getBoundingClientRect();
                return {t: b.textContent.trim(), on: b.classList.contains('on'), add: b.classList.contains('add'),
                        cut: b.scrollWidth - b.clientWidth, inView: r.left >= -1 && r.right <= innerWidth + 1};
            })""")

        c0_ = chips10()
        check("시트: 처음엔 1장 + ＋ 새 시트", len([c for c in c0_ if not c["add"]]) == 1 and c0_[-1]["add"], str(c0_))
        board_a = p10.evaluate("() => CircuitPickTest.state().draw.board")
        p10.click("#drawSheets .draw-sheet.add")
        p10.wait_for_function("() => CircuitPickTest.state().draw.sheetCount === 2", timeout=6000)
        check("시트: ＋ 새 시트 → 2장 · 이름 칸 열림",
              dstate()["cfgOpen"] and p10.is_visible("#drawSheetTitle"), str(dstate()["sheetCount"]))
        p10.fill("#drawSheetTitle", "놀이체육 뽑기")
        p10.press("#drawSheetTitle", "Tab")
        p10.wait_for_timeout(300)
        check("시트: 이름 바꾸면 칩·배지에 반영",
              any(c["t"] == "놀이체육 뽑기" for c in chips10()) and p10.inner_text("#drawSheetName") == "놀이체육 뽑기",
              str([c["t"] for c in chips10()]))
        for r in range(5):
            p10.fill(f"#drawCnt{r}", "3")
            p10.press(f"#drawCnt{r}", "Tab")
        p10.click("#drawNewBtn")
        p10.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=6000)
        check("시트: 새 시트는 자기 판(15칸)", dstate()["n"] == 15, str(dstate()["n"]))
        p10.fill("#drawPickNo", "1")
        p10.click("#drawPickBtn")
        p10.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=5000)
        p10.click("#drawOvOk")
        p10.wait_for_timeout(250)
        first_id = dstate()["sheets"][0]["id"]
        p10.click(f"#drawSheets .draw-sheet[data-sheet='{first_id}']")
        p10.wait_for_timeout(350)
        st_a = dstate()
        check("시트: 전환하면 그 시트 판·진행 상태 그대로",
              st_a["board"] == board_a and st_a["opened"] == [] and st_a["n"] == 50,
              f"n={st_a['n']} opened={st_a['opened']}")
        p10.click("#drawCfgBtn")
        p10.wait_for_timeout(300)
        p10.click("#drawSheetDelBtn")
        p10.wait_for_timeout(200)
        check("시트: 삭제는 한 번 더 확인", dstate()["delArmed"] and "지울까요" in p10.inner_text("#drawSheetDelBtn"),
              p10.inner_text("#drawSheetDelBtn"))
        p10.click("#drawSheetDelBtn")
        p10.wait_for_timeout(500)
        check("시트: 삭제 → 1장 · 삭제 버튼 숨김",
              dstate()["sheetCount"] == 1 and dstate()["delShown"] is False, str(dstate()["sheetCount"]))
        check("시트: TV 넘침 없음 · JS 오류 0", no_overflow(p10) and len(e10) == 0, " | ".join(e10[:2]))
        c10.close()

        c11, p11, e11 = new_page(browser, 390, 844, mobile=True)
        p11.click("#hubCards .hub-card[data-mode='dice']")
        p11.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
        p11.click("#toolsTabs .tool-tab[data-tool='draw']")
        p11.wait_for_function("() => CircuitPickTest.state().tool === 'draw'", timeout=5000)
        p11.wait_for_timeout(250)
        for i, name in enumerate(("놀이체육 뽑기", "크리스마스 뽑기")):
            p11.click("#drawSheets .draw-sheet.add")
            p11.wait_for_function("(n) => CircuitPickTest.state().draw.sheetCount === n", arg=i + 2, timeout=6000)
            p11.fill("#drawSheetTitle", name)
            p11.press("#drawSheetTitle", "Tab")
            p11.wait_for_timeout(250)
            p11.click("#drawCfgBack")
            p11.wait_for_timeout(250)
        pc_ = p11.evaluate("""() => [...document.querySelectorAll('#drawSheets .draw-sheet')].map(b => {
            const r = b.getBoundingClientRect();
            return {t: b.textContent.trim(), cut: b.scrollWidth - b.clientWidth,
                    inView: r.left >= -1 && r.right <= innerWidth + 1};
        })""")
        check("시트(폰): 3장 + ＋ 새 시트가 화면 안·안 잘림",
              len(pc_) == 4 and all(c["inView"] and c["cut"] <= 0 for c in pc_), str(pc_))
        check("시트(폰): 390x844 넘침 없음 · JS 오류 0", no_overflow(p11) and len(e11) == 0, " | ".join(e11[:2]))
        p11.screenshot(path=os.path.join(SHOTS, "circuitpick-v22-sheets-mobile.png"))
        print("     📸 downloads/circuitpick-v22-sheets-mobile.png")
        c11.close()

        browser.close()
    if httpd:
        httpd.shutdown()

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} / {len(results)} 통과" + ("" if failed else "  — 전부 통과!") +
          ("" if not failed else "  (실패 %d)" % len(failed)))
    for name, ok, detail in results:
        if not ok:
            print("  ✗ " + name + "  << " + detail)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(run())
