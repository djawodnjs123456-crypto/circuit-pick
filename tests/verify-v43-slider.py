#!/usr/bin/env python3
"""
CIRCUIT PICK v43 (Patch 1.0.43) · 🎚️ 타바타 ⚙️ 설정 열림 시 중복 슬라이더 숨김
================================================================================
문제(#30734): 타바타 진행 중 `⚙️ 설정`을 열면 위쪽 `#tabLive`(🎵 음악 · ⏩ 노래 구간 · 🎧 곡 제목)와
아래쪽 `배경음악`(#tabVol·#tabSeek) 슬라이더가 같은 값으로 두 세트 동시에 떠서 겹쳐 보였습니다.

수정: 위쪽 `#tabLive` 는 **타바타가 달리거나 일시정지일 때 + ⚙️ 설정이 접혀 있을 때만** 보입니다.
      (js/app.js renderTabataLive → C.tabataLiveShown({running, paused, cfgOpen}))

검증:
  A) 버전 — 배지 `Patch 1.0.43` · 스크립트 `?v=43` · `sw.js = circuitpick-v43`
  B) 준비(설정 열림) — 위쪽 바 숨김 · 화면에 볼륨 슬라이더 1개(#tabVol)
  C) ▶ 시작(설정 자동 접힘) — 위쪽 바 보임 · 볼륨 슬라이더 1개(#tabLiveVol) · 🎧 곡 제목
  D) 진행 중 ⚙️ 설정 열기(버그 재현 지점) — 위쪽 바 숨김 · 화면에 볼륨 슬라이더 1개만
  E) 설정 다시 접기 — 위쪽 바 다시 보임 · 1개
  F) 일시정지(설정 자동 열림) — 위쪽 바 숨김 · 1개
  F2) 값 동기 — 설정 볼륨 ↔ 위쪽 볼륨이 같은 값 유지(기능은 그대로)
  G) 폰 390 세로 — 같은 규칙 · 가로 넘침 0
  H) ⏹ 초기화 — 위쪽 바 숨김 · 1개 · 콘솔 오류 0
  스크린샷: downloads/cp-v43-no-dup-1280.png (진행 중 + 설정 열림 = 슬라이더 한 세트)

실행:
  python3 tests/verify-v43-slider.py                     # 로컬 (127.0.0.1:8906)
  python3 tests/verify-v43-slider.py https://.../         # 라이브
  (선택 2번째 인자: Firebase 테스트 방 번호, 기본 9933 · 0000/0126 금지)
"""
import functools, http.server, mimetypes, os, re, socketserver, sys, threading, time, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8906
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9933"
if ROOM in ("0000", "0126"):
    print("0000·0126 방은 쓰지 않습니다.")
    sys.exit(2)
RTDB = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/dojangs/cp_" + ROOM

RESULTS = []
T0 = time.time()
CONSOLE = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


def section(t):
    print(f"\n[{time.time() - T0:5.1f}s] " + "=" * 72 + "\n" + t + "\n" + "=" * 72)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def do_GET(self):
        rng = self.headers.get("Range")
        if rng:
            path = self.translate_path(self.path)
            try:
                f = open(path, "rb")
                size = os.fstat(f.fileno()).st_size
            except OSError:
                return super().do_GET()
            m = re.match(r"bytes=(\d*)-(\d*)$", rng.strip())
            if not m:
                f.close()
                return super().do_GET()
            a, b = m.groups()
            if a == "":
                n = int(b or 0)
                start, end = max(0, size - n), size - 1
            else:
                start, end = int(a), min(int(b) if b else size - 1, size - 1)
            if start >= size:
                f.close()
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            data = f.read()[start:end + 1]
            f.close()
            self.send_response(206)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return super().do_GET()


httpd = None
if not LIVE:
    class Threaded(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    httpd = Threaded(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def rtdb(method, path="", body=None):
    url = RTDB + path + ".json"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode()
        return json.loads(raw) if raw and raw != "null" else None
    except Exception as e:
        print("   (RTDB", method, path, "실패:", e, ")")
        return None


def hook_console(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def wait_view(pg, view, timeout=12000):
    pg.wait_for_function("(v) => window.CircuitPickTest && CircuitPickTest.state().view === v", arg=view, timeout=timeout)


# 한 화면에 보이는 슬라이더를 세어 '중복 세트'를 잡습니다.
VIS = """() => {
  const vis = (e) => !!e && !e.closest('[hidden]') && e.offsetParent !== null && e.getBoundingClientRect().width > 0;
  const st = CircuitPickTest.state();
  const ranges = [...document.querySelectorAll('#viewTabata input[type=range]')].filter(vis).map(e => e.id);
  const byId = (id) => vis(document.getElementById(id));
  const box = (id) => { const e = document.getElementById(id); if (!vis(e)) return null; const r = e.getBoundingClientRect();
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right) }; };
  return {
    ranges,
    volRanges: ranges.filter(id => id === 'tabVol' || id === 'tabLiveVol'),
    seekRanges: ranges.filter(id => id === 'tabSeek' || id === 'tabLiveSeek'),
    liveHidden: document.getElementById('tabLive').hidden,
    liveVol: byId('tabLiveVol'), liveSeek: byId('tabLiveSeek'), liveSong: byId('tabLiveSong'),
    cfgHidden: document.getElementById('tabCfg').hidden,
    cfgVol: byId('tabVol'), cfgSeek: byId('tabSeek'),
    cfgOpen: st.cfgOpen, running: !!st.running, paused: !!st.paused,
    liveVolValue: (document.getElementById('tabLiveVol') || {}).value,
    liveVolLabel: (document.getElementById('tabLiveVolVal') || {}).textContent,
    cfgVolValue: (document.getElementById('tabVol') || {}).value,
    liveSongText: (document.getElementById('tabLiveSong') || {}).textContent,
    liveBox: box('tabLive'),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    vw: window.innerWidth, vh: window.innerHeight
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    SHOTS = os.path.join(WS, "downloads")
    os.makedirs(SHOTS, exist_ok=True)

    def open_page(label, w, h):
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR")
        pg = ctx.new_page()
        hook_console(pg, label)
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        pg.click("#hubCards .hub-card[data-mode='tabata']")
        wait_view(pg, "tabata")
        pg.wait_for_timeout(350)
        return pg

    section("0. 준비 — 버전 · 타바타 화면")
    rtdb("DELETE", "")
    pc = open_page("pc", 1280, 720)
    phone = open_page("phone", 390, 844)

    tag = pc.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("배지 Patch 1.0.43", "Patch 1.0.43" in tag, tag)
    scripts = pc.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=43 (core·sfx·bgm·app·word-art)",
          all(any(n in s for s in scripts) for n in ("core.js?v=43", "sfx.js?v=43", "bgm.js?v=43", "app.js?v=43", "word-art.js?v=43")), str(scripts))
    swtxt = pc.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v43", "circuitpick-v43" in swtxt, swtxt[:60])

    section("1. 준비 상태(⚙️ 설정 열림) — 위쪽 바 숨김 · 볼륨 슬라이더 1개")
    v = pc.evaluate(VIS)
    check("설정 카드가 열려 있음 (준비 상태 기본)", v["cfgHidden"] is False and v["cfgOpen"] is True, f"cfgHidden={v['cfgHidden']} cfgOpen={v['cfgOpen']}")
    check("위쪽 #tabLive 는 숨김", v["liveHidden"] is True and not v["liveVol"], f"hidden={v['liveHidden']} liveVol={v['liveVol']}")
    check("화면에 볼륨 슬라이더 1개뿐 (#tabVol)", v["volRanges"] == ["tabVol"], str(v["volRanges"]))
    check("노래 구간 슬라이더도 1개 이하", len(v["seekRanges"]) <= 1, str(v["seekRanges"]))

    section("2. ▶ 시작 (설정 자동 접힘) — 위쪽 바 보임 · 볼륨 슬라이더 1개")
    pc.click("#tabStart")
    pc.wait_for_function("() => CircuitPickTest.state().running === true", timeout=10000)
    pc.wait_for_timeout(600)
    v = pc.evaluate(VIS)
    check("타바타 진행 중 · 설정은 자동으로 접힘", v["running"] is True and v["cfgHidden"] is True and v["cfgOpen"] is False,
          f"running={v['running']} cfgHidden={v['cfgHidden']}")
    check("위쪽 #tabLive 가 보임 (음악 볼륨)", v["liveHidden"] is False and v["liveVol"] is True, f"hidden={v['liveHidden']} liveVol={v['liveVol']}")
    check("화면에 볼륨 슬라이더 1개뿐 (#tabLiveVol)", v["volRanges"] == ["tabLiveVol"], str(v["volRanges"]))
    check("🎧 지금 나오는 곡 제목이 위쪽 바에 보임", v["liveSong"] is True and v["liveSongText"].startswith("🎧"), v["liveSongText"])
    pc.screenshot(path=os.path.join(SHOTS, "cp-v43-live-1280.png"))

    section("3. 진행 중 ⚙️ 설정 열기 (버그 지점) — 위쪽 바 숨김 · 슬라이더 한 세트만")
    pc.click("#tabCfgBtn")
    pc.wait_for_timeout(450)
    v = pc.evaluate(VIS)
    check("⚙️ 설정이 열림", v["cfgHidden"] is False and v["cfgOpen"] is True, f"cfgHidden={v['cfgHidden']} cfgOpen={v['cfgOpen']}")
    check("위쪽 #tabLive 는 숨김 (중복 제거)", v["liveHidden"] is True, str(v["liveHidden"]))
    check("위쪽 음악·노래 구간·곡 제목이 모두 안 보임", not v["liveVol"] and not v["liveSeek"] and not v["liveSong"],
          f"vol={v['liveVol']} seek={v['liveSeek']} song={v['liveSong']}")
    check("화면의 볼륨 슬라이더 = 딱 1개 (#tabVol)", v["volRanges"] == ["tabVol"], str(v["volRanges"]))
    check("화면의 노래 구간 슬라이더도 1개 이하 (#tabSeek)", len(v["seekRanges"]) <= 1 and all(s == "tabSeek" for s in v["seekRanges"]), str(v["seekRanges"]))
    check("진행은 계속 (타이머 멈추지 않음)", v["running"] is True, str(v["running"]))
    check("설정 열린 채로도 가로 넘침 0", v["sw"] <= v["cw"] + 1, f"sw={v['sw']} cw={v['cw']}")
    shot = os.path.join(SHOTS, "cp-v43-no-dup-1280.png")
    pc.screenshot(path=shot)
    check("스크린샷 downloads/cp-v43-no-dup-1280.png", os.path.isfile(shot) and os.path.getsize(shot) > 20000, shot)
    print("   screenshot:", shot)

    section("4. 설정 다시 접기 — 위쪽 바 다시 보임")
    pc.click("#tabCfgBtn")
    pc.wait_for_timeout(450)
    v = pc.evaluate(VIS)
    check("설정 접힘", v["cfgHidden"] is True and v["cfgOpen"] is False, f"cfgHidden={v['cfgHidden']}")
    check("위쪽 #tabLive 다시 보임", v["liveHidden"] is False and v["liveVol"] is True, f"hidden={v['liveHidden']}")
    check("화면의 볼륨 슬라이더 = 1개 (#tabLiveVol)", v["volRanges"] == ["tabLiveVol"], str(v["volRanges"]))

    section("5. 일시정지 — 설정 자동 열림 · 위쪽 바 숨김")
    if pc.evaluate("() => document.getElementById('tabPause').disabled === false"):
        pc.click("#tabPause")
    else:
        pc.click("#tabStart")  # 첫 회차 종료 뒤라면 다시 시작해 일시정지
        pc.wait_for_timeout(400)
        pc.click("#tabPause")
    pc.wait_for_timeout(600)
    v = pc.evaluate(VIS)
    check("일시정지 상태", v["paused"] is True, f"paused={v['paused']} running={v['running']}")
    check("위쪽 #tabLive 숨김 (설정이 열려 있으므로)", v["liveHidden"] is True and not v["liveVol"], str(v["liveHidden"]))
    check("화면의 볼륨 슬라이더 = 1개", v["volRanges"] == ["tabVol"], str(v["volRanges"]))

    section("6. 값 동기 — 위쪽 볼륨과 설정 볼륨은 여전히 같은 값")
    if pc.evaluate("() => document.getElementById('tabCfg').hidden"):
        pc.click("#tabCfgBtn")
        pc.wait_for_timeout(350)
    pc.eval_on_selector("#tabVol", "e => { e.value = '35'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    pc.wait_for_timeout(300)
    pc.click("#tabCfgBtn")
    pc.wait_for_timeout(400)
    v = pc.evaluate(VIS)
    check("설정에서 35% → 위쪽 바도 35% · 35%", v["liveVolValue"] == "35" and v["liveVolLabel"] == "35%" and v["liveVol"] is True,
          f"{v['liveVolValue']} / {v['liveVolLabel']} shown={v['liveVol']}")
    pc.eval_on_selector("#tabLiveVol", "e => { e.value = '80'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    pc.wait_for_timeout(300)
    pc.click("#tabCfgBtn")
    pc.wait_for_timeout(400)
    v = pc.evaluate(VIS)
    check("위쪽 바에서 80% → 설정 슬라이더도 80", v["cfgVolValue"] == "80" and v["cfgVol"] is True, f"{v['cfgVolValue']} shown={v['cfgVol']}")
    check("설정 열림 = 위쪽 바 숨김 (값을 바꿔도 그대로)", v["liveHidden"] is True and v["volRanges"] == ["tabVol"], str(v["volRanges"]))
    pc.eval_on_selector("#tabVol", "e => { e.value = '70'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    pc.wait_for_timeout(200)

    section("7. 폰 390×844 — 같은 규칙 · 넘침 0")
    phone.click("#tabStart") if phone.evaluate("() => document.getElementById('tabStart').disabled === false") else None
    phone.wait_for_timeout(700)
    v = phone.evaluate(VIS)
    check("폰: 진행 중 · 위쪽 바 보임 · 볼륨 슬라이더 1개", v["liveHidden"] is False and v["volRanges"] == ["tabLiveVol"],
          f"hidden={v['liveHidden']} ranges={v['volRanges']}")
    check("폰: 진행 중 가로 넘침 0", v["sw"] <= v["cw"] + 1, f"sw={v['sw']} cw={v['cw']}")
    phone.click("#tabCfgBtn")
    phone.wait_for_timeout(450)
    v = phone.evaluate(VIS)
    check("폰: 설정 열면 위쪽 바 숨김 · 볼륨 슬라이더 1개", v["liveHidden"] is True and v["volRanges"] == ["tabVol"],
          f"hidden={v['liveHidden']} ranges={v['volRanges']}")
    check("폰: 설정 열린 채로 가로 넘침 0", v["sw"] <= v["cw"] + 1, f"sw={v['sw']} cw={v['cw']}")
    phone.screenshot(path=os.path.join(SHOTS, "cp-v43-no-dup-390.png"))
    phone.click("#tabReset")
    phone.wait_for_timeout(300)

    section("8. ⏹ 초기화 — 위쪽 바 숨김 · 슬라이더 한 세트")
    pc.click("#tabReset")
    pc.wait_for_timeout(500)
    v = pc.evaluate(VIS)
    check("초기화 후 멈춤", v["running"] is False and v["paused"] is False, f"running={v['running']}")
    check("위쪽 #tabLive 숨김", v["liveHidden"] is True, str(v["liveHidden"]))
    check("화면의 볼륨 슬라이더 = 1개 (#tabVol)", v["volRanges"] == ["tabVol"], str(v["volRanges"]))
    pc.screenshot(path=os.path.join(SHOTS, "cp-v43-ready-1280.png"))

    check("콘솔 오류 0", len(CONSOLE) == 0, " | ".join(CONSOLE[:6]))
    browser.close()

if httpd:
    httpd.shutdown()
failed = [r for r in RESULTS if not r[1]]
print("\n" + "=" * 72)
print(f"v43 중복 슬라이더 검증 ({'라이브' if LIVE else '로컬'}): {len(RESULTS) - len(failed)} / {len(RESULTS)} 통과" + (f"  (실패 {len(failed)})" if failed else "  — 전부 통과!"))
for n, _, detail in failed:
    print("  ✗", n, "<<", detail)
sys.exit(0 if not failed else 1)
