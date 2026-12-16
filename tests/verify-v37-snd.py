#!/usr/bin/env python3
"""
CIRCUIT PICK v37 · 🎵 단어 게임 퀴즈쇼 BGM 3곡 + 🔊 스피커 볼륨 팝업
================================================================================
1) 버전: Patch 1.0.37 · sw.js circuitpick-v37 · 스크립트 ?v=37 · BGM 3곡 프리캐시
2) BGM 파일: audio/quiz_bgm_1~3.mp3 (112k MP3 · 55~75초 · 곡당 1MB 이하)
3) 🔊 스피커 버튼 → 소리 설정 팝업 (효과음/BGM 분리 ON·OFF + 볼륨 슬라이더 0~100%)
4) 모드별 최적 볼륨 자동: 몸으로 말해요 40% · 단어 맞추기 25% · 스무고개 25%
5) 슬라이더 자유 조절(100% = 실제 최대) · 게임 안에서 만지면 모드별 취향으로 localStorage 저장
6) 🎯 적정 볼륨 → 지금 모드의 최적값 + 효과음 100%로 즉시 원상복구
7) 재생 규칙: 3모드 진입 자동 재생 · 카운트다운/자명종/정답 덕킹 · 메뉴·게임 끝 정지 · 화면 밖 즉시 정지
8) 1280·390 가로 넘침 0 · 콘솔 오류 0
9) 스크린샷: downloads/cp-v37-speaker-1280.png · downloads/cp-v37-quiz-bgm-390.png

실행:
  python3 tests/verify-v37-snd.py                 # 로컬 (127.0.0.1)
  python3 tests/verify-v37-snd.py https://.../    # 라이브
"""
import functools, http.server, mimetypes, os, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
from PIL import Image

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8873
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


def snd(pg):
    return st(pg)["snd"]


def bgm(pg):
    return st(pg)["snd"]["bgm"]


def wait_word_screen(pg, name, timeout=12000):
    pg.wait_for_function("(n) => CircuitPickTest.state().word.screen === n", arg=name, timeout=timeout)


def open_word(pg, mode, topic="fruit", count="5", clear=True):
    """홈 → 도구 → 단어 게임 → 모드 → 주제 → 설정 → 시작 (모드별 첫 화면까지)"""
    wait_ready(pg)
    if not pg.is_visible("#hubCards .hub-card[data-mode='dice']"):
        pg.goto(BASE + "index.html", wait_until="load")
        wait_ready(pg)
    if clear:
        pg.evaluate("() => localStorage.clear()")
    pg.click("#hubCards .hub-card[data-mode='dice']")
    pg.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=12000)
    pg.click("#toolsTabs .tool-tab[data-tool='word']")
    wait_word_screen(pg, "menu")
    pg.wait_for_timeout(120)
    pg.click(f"#wgMenu .wg-big-card[data-word-mode='{mode}']")
    wait_word_screen(pg, "topics")
    pg.click(f"#wgTopicGrid .wg-topic-card[data-topic='{topic}']")
    wait_word_screen(pg, "setup")
    pg.fill("#wgCountVal", count)
    pg.locator("#wgCountVal").blur()
    pg.wait_for_timeout(120)
    pg.click("#wgStartBtn")
    if mode == "charades":
        wait_word_screen(pg, "charpick")
        pg.click("#wgCharTeams .wg-char-team")
        wait_word_screen(pg, "charade")
    elif mode == "quiz":
        wait_word_screen(pg, "quiz")
    else:
        wait_word_screen(pg, "guess")
    pg.wait_for_timeout(150)


def open_snd(pg):
    if "show" in (pg.get_attribute("#sndModal", "class") or ""):
        return
    pg.click("#soundBtn")
    pg.wait_for_selector("#sndModal.show", timeout=5000)


def close_snd(pg):
    pg.click("#sndDone")
    pg.wait_for_timeout(220)


def set_range(pg, sel, val):
    pg.evaluate(
        """([sel, val]) => {
          const el = document.querySelector(sel);
          el.value = String(val);
          el.dispatchEvent(new Event('input', { bubbles: true }));
          el.dispatchEvent(new Event('change', { bubbles: true }));
        }""",
        [sel, val],
    )
    pg.wait_for_timeout(200)


def overflow(pg):
    return pg.evaluate("() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")


def ls(pg, key):
    return pg.evaluate("(k) => localStorage.getItem(k)", key)


with sync_playwright() as p:
    browser = p.chromium.launch(args=[
        "--autoplay-policy=no-user-gesture-required",
        "--mute-audio",
    ])

    # =====================================================================
    section("1) 버전 · 배포 파일 (Patch 1.0.37 · circuitpick-v37)")
    pg = browser.new_page(viewport={"width": 1280, "height": 720})
    hook_console(pg)
    pg.goto(BASE + "index.html", wait_until="load")
    wait_ready(pg)

    html = pg.content()
    check("Patch 배지 1.0.37", "Patch 1.0.37" in html, "배지 없음")
    check("스크립트 ?v=37 (sfx·bgm·app)", 'js/bgm.js?v=37' in html and 'js/app.js?v=37' in html and 'js/sfx.js?v=37' in html)
    sw = pg.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw CACHE = circuitpick-v37", "circuitpick-v37" in sw)
    check("sw 프리캐시: bgm.js", "./js/bgm.js?v=37" in sw)
    check("sw 프리캐시: BGM 3곡", all(f"./audio/quiz_bgm_{i}.mp3" in sw for i in (1, 2, 3)))
    check("BGM 모듈 로드 (3곡)", pg.evaluate("() => !!(window.Bgm && Bgm.available() && Bgm.state().trackCount === 3)"))

    # =====================================================================
    section("2) BGM 파일 (112k MP3 · 55~75초 · 1MB 이하)")
    meta = pg.evaluate("""async () => {
      const out = [];
      for (const n of [1,2,3]) {
        const r = await fetch('audio/quiz_bgm_' + n + '.mp3', { cache: 'no-store' });
        const b = await r.arrayBuffer();
        const a = new Audio();
        a.src = 'audio/quiz_bgm_' + n + '.mp3';
        await new Promise(res => { a.onloadedmetadata = res; a.onerror = res; setTimeout(res, 5000); });
        out.push({ status: r.status, bytes: b.byteLength, dur: a.duration || 0 });
      }
      return out;
    }""")
    for i, m in enumerate(meta, 1):
        check(f"quiz_bgm_{i}.mp3 200 OK", m["status"] == 200, str(m))
        check(f"quiz_bgm_{i} 길이 55~75초 ({m['dur']:.1f}s)", 55 <= m["dur"] <= 75, str(m))
        check(f"quiz_bgm_{i} 용량 1MB 이하 ({m['bytes'] / 1024:.0f}KB)", 0 < m["bytes"] <= 1024 * 1024, str(m))

    # =====================================================================
    section("3) 🔊 스피커 팝업 (효과음/BGM 분리 · 슬라이더 0~100 · 설정 유지)")
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    wait_ready(pg)
    open_snd(pg)
    check("스피커 버튼 → 팝업 열림", snd(pg)["open"])
    for sel, label in [("#sndSfxSw", "효과음 스위치"), ("#sndBgmSw", "BGM 스위치"),
                       ("#sndSfxVol", "효과음 슬라이더"), ("#sndBgmVol", "BGM 슬라이더"),
                       ("#sndBgmTrack", "지금 곡"), ("#sndBgmReset", "적정 볼륨"), ("#sndNextTrack", "다른 곡")]:
        check(f"팝업 요소: {label}", pg.locator(sel).count() == 1, sel)
    check("적정 볼륨 버튼 라벨 = 🎯 적정 볼륨", "🎯 적정 볼륨" in pg.inner_text("#sndBgmReset"), pg.inner_text("#sndBgmReset"))
    check("효과음 슬라이더 0~100", pg.get_attribute("#sndSfxVol", "min") == "0" and pg.get_attribute("#sndSfxVol", "max") == "100")
    check("BGM 슬라이더 0~100", pg.get_attribute("#sndBgmVol", "min") == "0" and pg.get_attribute("#sndBgmVol", "max") == "100")
    check(f"기본값: 효과음 100% ({snd(pg)['sfxVolume']})", abs(snd(pg)["sfxVolume"] - 1) < 0.001)
    check("기본값: BGM ON", snd(pg)["bgmOn"] is True)

    set_range(pg, "#sndSfxVol", 50)
    g = snd(pg)["sfxGain"]
    check(f"효과음 50% → 마스터 게인 1.45×0.5=0.725 ({g})", abs(g - 0.725) < 0.02, str(g))
    check("효과음 50% 라벨", pg.inner_text("#sndSfxVal").strip() == "50%", pg.inner_text("#sndSfxVal"))
    set_range(pg, "#sndSfxVol", 100)

    pg.click("#sndSfxSw")
    pg.wait_for_timeout(150)
    s = snd(pg)
    check("효과음 OFF → 실제 게인 0", s["sfxOn"] is False and (s["sfxLiveGain"] in (0, None)), str(s))
    pg.click("#sndSfxSw")
    pg.wait_for_timeout(150)
    check("효과음 ON 복귀", snd(pg)["sfxOn"] is True)

    # 🔊 아이콘: 둘 다 켜짐 🔊 · 하나만 켜짐 🔉 · 둘 다 꺼짐 🔇
    check(f"둘 다 켜짐 → 아이콘 🔊 ({pg.inner_text('#soundBtn')})", pg.inner_text("#soundBtn").strip() == "🔊")
    pg.click("#sndBgmSw")
    pg.wait_for_timeout(150)
    check(f"BGM만 꺼짐 → 아이콘 🔉 ({pg.inner_text('#soundBtn')})", pg.inner_text("#soundBtn").strip() == "🔉")
    pg.click("#sndSfxSw")
    pg.wait_for_timeout(150)
    check(f"둘 다 꺼짐 → 아이콘 🔇 ({pg.inner_text('#soundBtn')})", pg.inner_text("#soundBtn").strip() == "🔇")
    pg.click("#sndSfxSw"); pg.click("#sndBgmSw")
    pg.wait_for_timeout(180)
    check("다시 둘 다 켜짐", snd(pg)["sfxOn"] is True and snd(pg)["bgmOn"] is True)

    set_range(pg, "#sndBgmVol", 100)
    check(f"BGM 슬라이더 100% = 최대 ({snd(pg)['bgmVolume']})", abs(snd(pg)["bgmVolume"] - 1.0) < 0.001)
    saved = pg.evaluate("() => JSON.parse(localStorage.getItem('cp_settings_v1') || '{}')")
    check(f"localStorage cp_settings_v1 저장 ({saved.get('bgmVolume')}, {saved.get('sfxVolume')})",
          abs(float(saved.get("bgmVolume", -1)) - 1.0) < 0.001 and abs(float(saved.get("sfxVolume", -1)) - 1.0) < 0.001, str(saved))
    close_snd(pg)
    # S 키로도 팝업이 열립니다
    pg.click("body")
    pg.keyboard.press("s")
    pg.wait_for_timeout(250)
    check("키보드 S → 소리 설정 팝업", snd(pg)["open"] is True, str(snd(pg)["open"]))
    close_snd(pg)
    pg.reload(wait_until="load")
    wait_ready(pg)
    check("새로고침(재접속) 후 BGM 100% 유지", abs(snd(pg)["bgmVolume"] - 1.0) < 0.001, str(snd(pg)["bgmVolume"]))
    check("새로고침 후 효과음 100% 유지", abs(snd(pg)["sfxVolume"] - 1.0) < 0.001, str(snd(pg)["sfxVolume"]))

    # =====================================================================
    section("4) 🔤 단어 맞추기 — 진입 자동 재생 · 최적 볼륨 25% · 덕킹 · 메뉴 정지")
    open_word(pg, "guess")
    pg.wait_for_timeout(900)
    b = bgm(pg)
    check("단어 맞추기 진입 → BGM 재생 중", b["playing"] is True, str(b))
    check(f"모드 최적 볼륨 25% ({b['volume']})", abs(b["volume"] - 0.25) < 0.001, str(b))
    check("현재 곡 = 3곡 중 1곡", b["trackNo"] in (1, 2, 3) and b["track"].startswith("audio/quiz_bgm_"), str(b))
    check("카운트다운 동안 덕킹", b["ducking"] is True and b["elVolume"] < 0.25, str(b))
    pg.wait_for_timeout(2700)
    b = bgm(pg)
    check(f"카운트다운 뒤 25% 복귀 ({b['elVolume']:.3f})", b["ducking"] is False and abs(b["elVolume"] - 0.25) < 0.03, str(b))
    check(f"실제 재생 진행 (currentTime {b['currentTime']}s)", b["currentTime"] > 0.5 and b["paused"] is False, str(b))
    check("반복(loop) 재생", b["loop"] is True)

    open_snd(pg)
    check("게임 중 팝업: 모드 표시", "단어 맞추기" in pg.inner_text("#sndBgmModeTxt"), pg.inner_text("#sndBgmModeTxt"))
    set_range(pg, "#sndBgmVol", 65)
    check(f"단어 맞추기 65% → cp_bgm_vol_guess={ls(pg, 'cp_bgm_vol_guess')}", abs(float(ls(pg, "cp_bgm_vol_guess") or -1) - 0.65) < 0.001)
    check(f"재생 중 볼륨 즉시 반영 ({bgm(pg)['elVolume']:.3f})", abs(bgm(pg)["elVolume"] - 0.65) < 0.04, str(bgm(pg)))
    set_range(pg, "#sndBgmVol", 100)
    check(f"게임 중 100% → 실제 볼륨 1.0 ({bgm(pg)['elVolume']:.2f})", abs(bgm(pg)["elVolume"] - 1.0) < 0.04, str(bgm(pg)))
    set_range(pg, "#sndSfxVol", 40)
    pg.click("#sndBgmReset")
    pg.wait_for_timeout(400)
    s = snd(pg)
    check(f"🎯 적정 볼륨 → 모드 최적 25% ({s['bgmVolume']})", abs(s["bgmVolume"] - 0.25) < 0.001, str(s["bgmVolume"]))
    check(f"🎯 적정 볼륨 → 효과음 100% ({s['sfxVolume']})", abs(s["sfxVolume"] - 1.0) < 0.001, str(s["sfxVolume"]))
    check("🎯 적정 볼륨 → 취향 저장 삭제", ls(pg, "cp_bgm_vol_guess") is None, str(ls(pg, "cp_bgm_vol_guess")))
    check(f"적정 볼륨 적용 후 실제 볼륨 0.25 ({bgm(pg)['elVolume']:.2f})", abs(bgm(pg)["elVolume"] - 0.25) < 0.04, str(bgm(pg)))
    close_snd(pg)

    pg.click("#wgGuessBack")
    wait_word_screen(pg, "setup")
    pg.wait_for_timeout(700)
    b = bgm(pg)
    check("설정/메뉴로 나가면 BGM 정지", b["playing"] is False and b["paused"] is True, str(b))
    check("정지 시 처음으로 되감기", b["currentTime"] == 0, str(b))

    # =====================================================================
    section("5) ❓ 스무고개 — 진입 자동 재생 · 최적 볼륨 25% · 정답 덕킹")
    pg.goto(BASE + "index.html", wait_until="load")
    wait_ready(pg)
    open_word(pg, "quiz", count="3", clear=False)
    pg.wait_for_timeout(800)
    b = bgm(pg)
    check("스무고개 진입 → BGM 재생", b["playing"] is True, str(b))
    check(f"스무고개 최적 볼륨 25% ({b['volume']})", abs(b["volume"] - 0.25) < 0.001, str(b))
    pg.click("#wgQuizAnswerBtn")
    pg.wait_for_timeout(420)
    b = bgm(pg)
    check(f"정답 공개 때 덕킹 ({b['elVolume']:.3f})", b["ducking"] is True and b["elVolume"] < 0.25, str(b))

    # 폰 390 스크린샷 (BGM 흐르는 스무고개)
    ph = browser.new_page(viewport={"width": 390, "height": 844})
    hook_console(ph)
    ph.goto(BASE + "index.html", wait_until="load")
    wait_ready(ph)
    open_word(ph, "quiz", count="3", clear=False)
    ph.wait_for_timeout(600)
    for _ in range(8):
        ph.click("#wgQuizHintBtn")
        ph.wait_for_timeout(120)
    ph.wait_for_timeout(500)
    ph.screenshot(path=os.path.join(SHOTS, "cp-v37-quiz-bgm-390.png"))
    check("폰 390 스무고개 BGM 재생", bgm(ph)["playing"] is True, str(bgm(ph)))
    check(f"폰 390 BGM 25% ({bgm(ph)['volume']})", abs(bgm(ph)["volume"] - 0.25) < 0.001)
    of = overflow(ph)
    check(f"폰 390 스무고개 가로 넘침 0 ({of})", of <= 1, str(of))
    ph.close()

    # =====================================================================
    section("6) 🤸 몸으로 말해요 — 진입 자동 재생 · 최적 볼륨 40% · 취향 기억")
    p2 = browser.new_page(viewport={"width": 1280, "height": 720})
    hook_console(p2)
    p2.goto(BASE + "index.html", wait_until="load")
    wait_ready(p2)
    p2.evaluate("() => localStorage.clear()")
    open_word(p2, "charades", clear=False)
    p2.wait_for_timeout(900)
    b = bgm(p2)
    check("몸으로 말해요 진입 → BGM 재생", b["playing"] is True, str(b))
    check(f"몸으로 말해요 최적 볼륨 40% ({b['volume']})", abs(b["volume"] - 0.40) < 0.001, str(b))
    check("3·2·1 카운트다운 덕킹", b["ducking"] is True and b["elVolume"] < 0.40, str(b))
    p2.wait_for_timeout(2700)
    b = bgm(p2)
    check(f"카운트다운 뒤 40% 복귀 ({b['elVolume']:.3f})", b["ducking"] is False and abs(b["elVolume"] - 0.40) < 0.04, str(b))

    open_snd(p2)
    set_range(p2, "#sndBgmVol", 70)
    check(f"몸으로 말해요 70% → cp_bgm_vol_charades={ls(p2, 'cp_bgm_vol_charades')}",
          abs(float(ls(p2, "cp_bgm_vol_charades") or -1) - 0.70) < 0.001)
    check("다른 모드 키는 건드리지 않음", ls(p2, "cp_bgm_vol_guess") is None, str(ls(p2, "cp_bgm_vol_guess")))
    close_snd(p2)

    # 나갔다 다시 들어와도 내 취향(70%) 유지
    p2.click("#wgCharadeBack")
    p2.wait_for_timeout(250)
    p2.click("#wgCharPickBack")
    wait_word_screen(p2, "setup")
    p2.wait_for_timeout(200)
    p2.click("#wgStartBtn")
    wait_word_screen(p2, "charpick")
    p2.click("#wgCharTeams .wg-char-team:not([disabled])")
    wait_word_screen(p2, "charade")
    p2.wait_for_timeout(3300)
    b = bgm(p2)
    check(f"다시 들어와도 내 취향 70% ({b['volume']})", abs(b["volume"] - 0.70) < 0.001, str(b))
    check(f"실제 볼륨 70% ({b['elVolume']:.3f})", abs(b["elVolume"] - 0.70) < 0.04, str(b))

    # =====================================================================
    section("7) 자명종 덕킹 · 라운드 종료 정지")
    p2.evaluate("() => CircuitPickTest.wordWarpTimer(300)")
    p2.wait_for_timeout(800)
    b = bgm(p2)
    rank_open = p2.evaluate("() => { const m = document.querySelector('#wgRankModal'); return !!m && !m.hidden; }")
    check("시간 종료 → 순위표/시간 종료 창", rank_open)
    check("라운드 종료 → BGM 정지", b["playing"] is False and b["paused"] is True, str(b))
    check("종료 시 currentTime 0", b["currentTime"] == 0, str(b))

    # 다른 모드(단어 맞추기)는 여전히 최적 25%
    p2.goto(BASE + "index.html", wait_until="load")
    wait_ready(p2)
    open_word(p2, "guess", clear=False)
    p2.wait_for_timeout(800)
    check(f"단어 맞추기는 최적 25% ({bgm(p2)['volume']})", abs(bgm(p2)["volume"] - 0.25) < 0.001, str(bgm(p2)))

    # =====================================================================
    section("8) BGM ON/OFF · 화면 밖(visibilitychange) 즉시 정지 · 복귀 재생")
    open_snd(p2)
    p2.click("#sndBgmSw")
    p2.wait_for_timeout(300)
    b = bgm(p2)
    check("배경음악 OFF → 정지", snd(p2)["bgmOn"] is False and b["playing"] is False, str(b))
    check("OFF 상태 실제 <audio> paused", b["paused"] is True, str(b))
    p2.click("#sndBgmSw")
    p2.wait_for_timeout(400)
    b = bgm(p2)
    check("배경음악 ON → 게임 중이면 다시 재생", snd(p2)["bgmOn"] is True and b["playing"] is True, str(b))
    close_snd(p2)

    p2.evaluate("""() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
      document.dispatchEvent(new Event('visibilitychange'));
    }""")
    p2.wait_for_timeout(300)
    b = bgm(p2)
    check("바탕화면·다른 앱 전환 → 즉시 정지", b["playing"] is False and b["paused"] is True, str(b))
    check("화면 밖 currentTime 0", b["currentTime"] == 0, str(b))
    p2.evaluate("""() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
      document.dispatchEvent(new Event('visibilitychange'));
    }""")
    p2.wait_for_timeout(800)
    b = bgm(p2)
    check("돌아오면 게임 중일 때만 다시 재생", b["playing"] is True, str(b))

    # =====================================================================
    section("9) 1280·390 팝업 스크린샷 · 넘침 0 · 콘솔 오류 0")
    p3 = browser.new_page(viewport={"width": 1280, "height": 720})
    hook_console(p3)
    p3.goto(BASE + "index.html", wait_until="load")
    wait_ready(p3)
    p3.evaluate("() => localStorage.clear()")
    open_word(p3, "charades", clear=False)
    p3.wait_for_timeout(3300)
    open_snd(p3)
    p3.wait_for_timeout(300)
    p3.screenshot(path=os.path.join(SHOTS, "cp-v37-speaker-1280.png"))
    of = overflow(p3)
    check(f"1280 팝업 가로 넘침 0 ({of})", of <= 1, str(of))
    card = p3.evaluate("""() => {
      const c = document.querySelector('#sndModal .snd-card');
      const rows = Array.from(document.querySelectorAll('#sndModal .snd-row'));
      const box = c ? c.getBoundingClientRect() : null;
      return {
        w: box ? Math.round(box.width) : 0,
        h: box ? Math.round(box.height) : 0,
        vh: window.innerHeight,
        rows: rows.length,
        inView: rows.every(r => { const b = r.getBoundingClientRect(); return b.left >= 0 && b.right <= window.innerWidth; }),
        scroll: c ? c.scrollHeight - c.clientHeight : 0
      };
    }""")
    check(f"팝업 카드 1280 안에 들어옴 (w={card['w']} h={card['h']} rows={card['rows']})",
          card["rows"] == 2 and card["inView"] and card["h"] <= card["vh"], str(card))
    p3.set_viewport_size({"width": 390, "height": 844})
    p3.wait_for_timeout(350)
    of390 = overflow(p3)
    check(f"폰 390 팝업 가로 넘침 0 ({of390})", of390 <= 1, str(of390))
    card390 = p3.evaluate("""() => {
      const c = document.querySelector('#sndModal .snd-card');
      const rows = Array.from(document.querySelectorAll('#sndModal .snd-row'));
      const box = c ? c.getBoundingClientRect() : null;
      return { w: box ? Math.round(box.width) : 0, rows: rows.length,
               inView: rows.every(r => { const b = r.getBoundingClientRect(); return b.left >= 0 && b.right <= window.innerWidth; }) };
    }""")
    check(f"폰 390 팝업 카드 안에 들어옴 (w={card390['w']})", card390["w"] <= 390 and card390["inView"], str(card390))
    p3.screenshot(path=os.path.join(SHOTS, "cp-v37-speaker-390.png"))

    errs = [c for c in CONSOLE if "Failed to load resource" not in c]
    check(f"콘솔 오류 0 (모은 메시지 {len(errs)})", len(errs) == 0, " | ".join(errs[:4]))

    for f in ["cp-v37-speaker-1280.png", "cp-v37-quiz-bgm-390.png"]:
        fp = os.path.join(SHOTS, f)
        ok = os.path.exists(fp) and os.path.getsize(fp) > 20000
        w, h = (Image.open(fp).size if os.path.exists(fp) else (0, 0))
        check(f"스크린샷 {f} ({w}×{h})", ok and w > 0, fp)

    browser.close()

ok = sum(1 for _, c, _ in results if c)
bad = [(n, d) for n, c, d in results if not c]
print("\n" + "=" * 78)
print(f"v37 검증 ({TAG}) — {ok}/{len(results)} 통과" + ("" if not bad else f" · 실패 {len(bad)}"))
for n, d in bad:
    print("  ✗", n, "|", d)
print("=" * 78)
if httpd:
    httpd.shutdown()
sys.exit(0 if not bad else 1)
