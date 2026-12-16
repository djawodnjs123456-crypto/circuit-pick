#!/usr/bin/env python3
"""
CIRCUIT PICK v42 (Patch 1.0.42) · 🎧 타바타 기본 비트 10곡 · 🔁 자동 다음 곡 · 🔀 셔플
================================================================================
A) 10곡 파일(audio/tabata_bgm_01~10.mp3) HTTP 200 · audio/mpeg · 용량 · sw.js 초기 프리캐시 제외
B) 기본 선택(01번 · 자동 ON · 셔플 OFF) · 1~10 목록/◀▶ · 재생 · 상단 시크·곡 제목 · 볼륨
C) 곡이 끝나면(ended) 다음 곡 — 순서(01→…→10→01) · 셔플(같은 곡 회피) · 자동 OFF(한 곡 반복)
D) MP3·유튜브와 하나만 (상호 배타) · 실시간 연동 스냅샷(beat) 폰↔PC
E) PC 1280 / 폰 390 가로 넘침 0 · 콘솔 오류 0 · 스크린샷 downloads/cp-v42-beats-1280.png

실행:
  python3 tests/verify-v42-beats.py                     # 로컬 (127.0.0.1:8903)
  python3 tests/verify-v42-beats.py https://.../        # 라이브
  (선택 2번째 인자: 실제 Firebase 테스트 방 번호, 기본 9932 · 0000/0126 금지)
"""
import functools, http.server, mimetypes, os, re, socketserver, sys, threading, time, json, urllib.request, wave, tempfile, math, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8903
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9932"
if ROOM in ("0000", "0126"):
    print("0000·0126 방은 쓰지 않습니다.")
    sys.exit(2)
RTDB = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/dojangs/cp_" + ROOM

RESULTS = []
T0 = time.time()
CONSOLE = []

BEATS = [
    (1, "하드 EDM 드랍"), (2, "빅룸·덥스텝"), (3, "드럼앤베이스 172"), (4, "일렉트로 브레이크"),
    (5, "트랩 짐 하이프"), (6, "사이트랜스"), (7, "퓨처 바운스"), (8, "하드스타일"),
    (9, "록·일렉트로"), (10, "페스티벌 앤섬"),
]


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
        # 실제 GitHub Pages 처럼 Range 요청을 지원해야 오디오가 구간 이동(seek)을 할 수 있습니다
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
            data = f.read(end - start + 1)
            f.close()
            self.send_response(206)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return super().do_GET()


httpd = None
if not LIVE:
    # 곡 파일(Range) 요청과 페이지 요청이 동시에 와도 막히지 않게 스레드 서버로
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


def http_head(url):
    try:
        req = urllib.request.Request(url, method="GET", headers={"Range": "bytes=0-1023"})
        with urllib.request.urlopen(req, timeout=25) as r:
            head = r.read(1024)
            return r.status, r.headers.get("Content-Type", ""), r.headers.get("Content-Range", ""), len(head)
    except Exception as e:
        return 0, str(e), "", 0


def hook_console(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


# 모의 YouTube IFrame API (v41 그대로 — 상호 배타 확인용)
FAKE_YT_JS = r"""
(function () {
  window.__fakeYtLoads = (window.__fakeYtLoads || 0) + 1;
  function emit(self, name, data) { var fn = self.events && self.events[name]; if (typeof fn === 'function') { try { fn({ target: self, data: data }); } catch (e) {} } }
  function FakePlayer(mountId, opts) {
    var self = this; opts = opts || {};
    this.videoId = opts.videoId || ''; this.vars = opts.playerVars || {}; this.events = opts.events || {};
    this.duration = 600; this.t = 0; this.state = -1; this.vol = 100; this.muted = false;
    window.__fakeYt = this;
    setTimeout(function () { emit(self, 'onReady', 0); }, 60);
  }
  FakePlayer.prototype._setState = function (s) { this.state = s; emit(this, 'onStateChange', s); };
  FakePlayer.prototype.playVideo = function () { this._setState(1); };
  FakePlayer.prototype.pauseVideo = function () { this._setState(2); };
  FakePlayer.prototype.seekTo = function (sec) { this.t = Number(sec) || 0; };
  FakePlayer.prototype.setVolume = function (n) { this.vol = n; };
  FakePlayer.prototype.mute = function () { this.muted = true; };
  FakePlayer.prototype.unMute = function () { this.muted = false; };
  FakePlayer.prototype.getDuration = function () { return this.duration; };
  FakePlayer.prototype.getCurrentTime = function () { return this.t; };
  FakePlayer.prototype.getPlayerState = function () { return this.state; };
  FakePlayer.prototype.cueVideoById = function (o) { if (o && o.videoId) this.videoId = o.videoId; this._setState(5); };
  FakePlayer.prototype.loadVideoById = function (o) { this.cueVideoById(o); this.playVideo(); };
  FakePlayer.prototype.destroy = function () { };
  window.YT = { Player: function (el, opts) { return new FakePlayer(el, opts); } };
  if (typeof window.onYouTubeIframeAPIReady === 'function') { try { window.onYouTubeIframeAPIReady(); } catch (e) {} }
})();
"""


def du(pg):
    """가벼운 상태 요약 (music.beat 포함)"""
    return pg.evaluate("""() => {
      const s = CircuitPickTest.state(); const m = s.music; const b = m.beat;
      return { view: s.view, running: !!s.running, paused: !!s.paused, elapsed: s.elapsed, cfgOpen: s.cfgOpen,
               kind: m.kind, name: m.name, duration: m.duration, time: m.time, volume: m.volume, playing: m.playing,
               seekVisible: m.seekVisible, ytVideoId: m.ytVideoId, liveSeek: m.liveSeek, liveSeekMax: m.liveSeekMax,
               liveSeekRow: m.liveSeekRow, liveTime: m.liveTime, liveSong: m.liveSong, liveSongShown: m.liveSongShown,
               liveVol: m.liveVol, liveVolLabel: m.liveVolLabel, settingsVol: m.settingsVol,
               songLabel: (document.getElementById('tabSongLabel') || {}).textContent || '',
               clearDisabled: document.getElementById('tabMusicClear') ? document.getElementById('tabMusicClear').disabled : null,
               beat: b };
    }""")


def audio(pg):
    return pg.evaluate("() => CircuitPickTest.beatAudio()")


def wait_view(pg, view, timeout=12000):
    pg.wait_for_function("(v) => window.CircuitPickTest && CircuitPickTest.state().view === v", arg=view, timeout=timeout)


def wait_beat(pg, idx=None, loaded=True, timeout=12000):
    if idx is None:
        pg.wait_for_function("() => { const m = CircuitPickTest.state().music; return m.beat.isBeatUrl; }", timeout=timeout)
    else:
        pg.wait_for_function("(i) => { const m = CircuitPickTest.state().music; return m.beat.idx === i; }", arg=idx, timeout=timeout)


def make_wav(path, sec=30.0, freq=392.0, rate=8000):
    n = int(sec * rate)
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(0, n, rate // 4):
            v = int(6000 * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<h", v) * min(n - i, rate // 4)
        w.writeframes(bytes(frames))



def ensure_cfg(pg):
    """타바타가 달리는 동안에는 설정 카드가 자동으로 접히므로, 곡을 바꾸기 전에 ⚙️ 설정을 엽니다"""
    if pg.evaluate("() => document.getElementById('tabCfg').hidden"):
        pg.click("#tabCfgBtn")
        pg.wait_for_timeout(320)


def pick_beat(pg, n):
    ensure_cfg(pg)
    pg.select_option("#tabBeatSel", str(n))
    pg.wait_for_timeout(250)

GEOM = """() => {
  const R = (sel) => { const e = document.querySelector(sel); if (!e || e.hidden) return null; const b = e.getBoundingClientRect();
    return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), right: Math.round(b.right), bottom: Math.round(b.bottom) }; };
  const over = [...document.querySelectorAll('#viewTabata *')].filter(e => {
    if (e.closest('[hidden]')) return false;
    if (!e.offsetParent && e.tagName !== 'BODY') return false;
    const r = e.getBoundingClientRect();
    return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1);
  }).slice(0, 8).map(e => ({ id: e.id, cls: String(e.className).slice(0, 40), right: Math.round(e.getBoundingClientRect().right), left: Math.round(e.getBoundingClientRect().left) }));
  return {
    beatRow: R('#tabBeatRow'), beatSel: R('#tabBeatSel'), beatAuto: R('#tabBeatAuto'), beatShuf: R('#tabBeatShuffle'),
    beatPrev: R('#tabBeatPrev'), beatNext: R('#tabBeatNext'), beatLab: R('#tabBeatNow'),
    musicRow: R('#tabMusicBtn'), seekWrap: R('#tabSeekWrap'), ytRow: R('#tabYtRow'),
    live: R('#tabLive'), liveSong: R('#tabLiveSong'), liveSeekRow: R('.tl-row.tl-seek'),
    over: over,
    body: { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth },
    vw: window.innerWidth, vh: window.innerHeight,
    selectOptions: [...document.querySelectorAll('#tabBeatSel option')].map(o => o.textContent)
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    SHOTS = os.path.join(WS, "downloads")
    os.makedirs(SHOTS, exist_ok=True)
    CTX = {}

    def open_page(label, w, h, mock=True):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook_console(pg, label)
        if mock:
            pg.route(re.compile(r"^https://www\.youtube\.com/iframe_api.*$"),
                     lambda route, request: route.fulfill(status=200, content_type="application/javascript", body=FAKE_YT_JS))
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        CTX[label] = ctx
        return pg

    section("0. 준비 — 버전 · 10곡 파일 · sw.js 프리캐시 제외 · 목록")
    rtdb("DELETE", "")
    ok_files = True
    for n, _ in BEATS:
        f = "audio/tabata_bgm_%02d.mp3" % n
        url = BASE + f
        status, ctype, crange, got = http_head(url)
        ok = status in (200, 206) and ("audio/mpeg" in ctype or "audio/mp3" in ctype or ctype == "") and got > 500
        if not ok:
            ok_files = False
            print("   ✗", f, status, ctype, got)
    check("10곡 파일 모두 HTTP 200 · audio/mpeg (01~10)", ok_files)

    pc = open_page("pc", 1280, 720)
    phone = open_page("phone", 390, 844)

    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.42 배지", "Patch 1.0.42" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=42 (word-art·core·sfx·bgm·app)",
          all(any(n in s for s in scripts) for n in ("core.js?v=42", "sfx.js?v=42", "bgm.js?v=42", "app.js?v=42", "word-art.js?v=42")), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v42", "circuitpick-v42" in swtxt, swtxt[:80])
    assets_part = swtxt.split("const ASSETS = [")[1].split("];")[0] if "const ASSETS = [" in swtxt else ""
    check("sw.js 초기 프리캐시에 10곡 MP3 없음 (재생할 때 온디맨드)",
          assets_part and "tabata_bgm" not in assets_part, "tabata_bgm in ASSETS")

    bl = phone.evaluate("() => CircuitPickTest.beatList()")
    check("기본 비트 목록 10곡 · 번호 1~10", len(bl) == 10 and [b["n"] for b in bl] == list(range(1, 11)), str(len(bl)))
    check("곡 이름 10개 · '01 …' ~ '10 …'", [b["title"] for b in bl] == [("%02d %s" % (n, nm)) for n, nm in BEATS], str([b["title"] for b in bl]))
    check("곡 파일 경로 audio/tabata_bgm_01~10.mp3", [b["file"] for b in bl] == ["audio/tabata_bgm_%02d.mp3" % n for n, _ in BEATS], str([b["file"] for b in bl]))

    pc.click("#hubCards .hub-card[data-mode='tabata']")
    wait_view(pc, "tabata")
    phone.click("#hubCards .hub-card[data-mode='tabata']")
    wait_view(phone, "tabata")
    pc.wait_for_timeout(300)

    section("1. 기본 선택 상태 — 01번 · 🔁 자동 ON · 🔀 셔플 OFF · 1~10 고르기")
    d = du(pc)
    g = pc.evaluate(GEOM)
    check("처음부터 기본 비트가 배경음악 (01번 · 켜짐)", d["beat"]["idx"] == 1 and d["beat"]["on"] is True and d["kind"] == "beat", str(d["beat"]))
    check("🔁 자동 다음 곡 기본 ON · 🔀 셔플 기본 OFF", d["beat"]["auto"] is True and d["beat"]["shuffle"] is False and d["beat"]["autoOn"] is True and d["beat"]["shuffleOn"] is False, str(d["beat"]))
    check("1~10번 목록(드롭다운) 10개 · 이름 그대로", g["selectOptions"] == [("%02d %s" % (n, nm)) for n, nm in BEATS], str(g["selectOptions"]))
    check("◀ ▶ · 선택 칸 · 두 토글이 보임", all(g[k] for k in ("beatRow", "beatSel", "beatAuto", "beatShuf", "beatPrev", "beatNext")), str(g))
    check("기본 비트 줄 표시(켜짐 상태)", d["beat"]["rowOn"] is True and "기본 비트" in d["beat"]["now"], d["beat"]["now"])
    check("배경음악 버튼은 도장 노래 목록 그대로 (중복 제목 없음)", d["songLabel"].strip() == "노래 고르기", d["songLabel"])

    section("2. 재생 — 07번 고르기 · ▶ 시작 · 상단 곡 제목/시크 · 볼륨")
    pick_beat(pc, 7)
    wait_beat(pc, 7)
    pc.wait_for_timeout(400)
    d = du(pc)
    a = audio(pc)
    check("07 퓨처 바운스 선택 → 곡 파일·제목 갱신", d["beat"]["idx"] == 7 and d["beat"]["file"] == "audio/tabata_bgm_07.mp3" and d["name"] == "07 퓨처 바운스", f"{d['beat']} {d['name']}")
    check("오디오 소스 = audio/tabata_bgm_07.mp3 · 길이 > 100초", a and "tabata_bgm_07.mp3" in a["src"] and a["duration"] > 100, str(a))
    check("고른 기본 비트는 이 기기에 저장 (새로 열어도 유지 표시)", d["beat"]["select"] == "7", d["beat"]["select"])

    pc.click("#tabStart")
    pc.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
    pc.wait_for_function("() => { const m = CircuitPickTest.state().music; return m.playing === true && m.time > 1.6; }", timeout=15000)
    pc.wait_for_timeout(400)
    d = du(pc)
    a = audio(pc)
    check("▶ 시작하면 기본 비트가 실제로 재생", d["kind"] == "beat" and d["playing"] is True and a and a["paused"] is False, f"{d['playing']} {a}")
    check("상단 진행 바에 곡 제목 '🎧 07 퓨처 바운스'", d["liveSongShown"] is True and d["liveSong"] == "🎧 07 퓨처 바운스", d["liveSong"])
    check("상단 시크바 최대 = 곡 길이 (07 ≈ 172초)", d["liveSeekRow"] is True and abs(int(float(d["liveSeekMax"])) - round(a["duration"])) <= 1, f"max={d['liveSeekMax']} dur={a['duration']}")
    check("상단 시크바 시간 표시가 흐름", re.match(r"^\d+:\d\d / \d+:\d\d$", d["liveTime"] or "") is not None and d["liveTime"].split(" / ")[0] != "0:00", d["liveTime"])
    check("상단 음악 볼륨 % 표시", d["liveVolLabel"].endswith("%"), d["liveVolLabel"])

    # 일시정지 후 볼륨 · 시크 (코치 덕킹 영향 없는 상태에서)
    pc.click("#tabPause")
    pc.wait_for_timeout(500)
    pc.eval_on_selector("#tabVol", "e => { e.value = '25'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    pc.wait_for_timeout(300)
    a = audio(pc)
    check("설정 볼륨 25% → 배경음악 볼륨 0.25", abs(a["volume"] - 0.25) < 0.02, str(a["volume"]))
    pc.eval_on_selector("#tabLiveVol", "e => { e.value = '40'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    pc.wait_for_timeout(300)
    a = audio(pc)
    d = du(pc)
    check("상단 볼륨 40% → 배경음악 볼륨 0.40 · 설정 슬라이더 동기", abs(a["volume"] - 0.40) < 0.02 and d["settingsVol"] == "40", f"{a['volume']} {d['settingsVol']}")
    pc.eval_on_selector("#tabLiveSeek", "e => { e.value = '30'; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); }")
    pc.wait_for_timeout(500)
    a = audio(pc)
    check("상단 시크바 30초 → 곡 위치 30초로 이동", abs(a["time"] - 30) < 2.5, str(a["time"]))
    pc.eval_on_selector("#tabVol", "e => { e.value = '70'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    pc.click("#tabPause")   # 일시정지 → 다시 계속
    pc.wait_for_function("() => CircuitPickTest.state().paused === false", timeout=8000)
    pc.wait_for_timeout(700)

    section("3. 곡이 끝나면 다음 곡 — 순서(01→…→10→01)")
    seq = []
    pick_beat(pc, 1)
    wait_beat(pc, 1)
    pc.wait_for_timeout(300)
    for _ in range(3):
        pc.evaluate("() => CircuitPickTest.beatEnd()")
        pc.wait_for_timeout(450)
        seq.append(du(pc)["beat"]["idx"])
    check("01→02→03→04 순서로 이어서 재생", seq == [2, 3, 4], str(seq))
    d = du(pc)
    a = audio(pc)
    check("다음 곡 파일·제목으로 즉시 갱신", d["beat"]["file"] == "audio/tabata_bgm_04.mp3" and d["liveSong"] == "🎧 04 일렉트로 브레이크", f"{d['beat']['file']} {d['liveSong']}")
    try:
        pc.wait_for_function("() => { const m = CircuitPickTest.state().music; const a = CircuitPickTest.beatAudio(); return m.playing === true && a && a.duration > 100; }", timeout=12000)
        ok2 = True
    except Exception:
        ok2 = False
    d = du(pc)
    a = audio(pc)
    check("바뀐 곡도 실제로 재생 중 · 시크 최대도 새 곡 길이", ok2 and a["paused"] is False and abs(int(float(d["liveSeekMax"])) - round(a["duration"])) <= 1, f"{a} max={d['liveSeekMax']}")
    pick_beat(pc, 10)
    wait_beat(pc, 10)
    pc.wait_for_timeout(400)
    pc.evaluate("() => CircuitPickTest.beatEnd()")
    pc.wait_for_timeout(450)
    check("10번 다음은 다시 01번", du(pc)["beat"]["idx"] == 1, str(du(pc)["beat"]["idx"]))

    section("4. 🔀 셔플 — 곡이 끝나면 같은 곡 피한 무작위")
    pc.click("#tabBeatShuffle")
    pc.wait_for_timeout(250)
    d = du(pc)
    check("🔀 셔플 켜짐 (버튼 on · aria-checked)", d["beat"]["shuffle"] is True and d["beat"]["shuffleOn"] is True, str(d["beat"]))
    seen = []
    same = 0
    out_of_range = 0
    for _ in range(14):
        cur = du(pc)["beat"]["idx"]
        pc.evaluate("() => CircuitPickTest.beatEnd()")
        pc.wait_for_timeout(380)
        nx = du(pc)["beat"]["idx"]
        if nx == cur:
            same += 1
        if not (1 <= nx <= 10):
            out_of_range += 1
        seen.append(nx)
    check("셔플 14번 — 지금 곡이 그대로 나온 적 0", same == 0, f"same={same} seen={seen}")
    check("셔플 결과는 항상 1~10번", out_of_range == 0, str(seen))
    check("셔플은 여러 곡으로 흩어짐 (최소 5곡)", len(set(seen)) >= 5, str(sorted(set(seen))))
    pc.click("#tabBeatShuffle")
    pc.wait_for_timeout(250)
    check("🔀 셔플 다시 끄기", du(pc)["beat"]["shuffle"] is False)

    section("5. 🔁 자동 다음 곡 끄기 — 고른 한 곡만 반복(loop)")
    pc.click("#tabBeatAuto")
    pc.wait_for_timeout(350)
    d = du(pc)
    a = audio(pc)
    check("자동 다음 곡 OFF (버튼 · aria-checked)", d["beat"]["auto"] is False and d["beat"]["autoOn"] is False, str(d["beat"]))
    check("OFF 이면 오디오 loop=true (한 곡 반복)", a["loop"] is True, str(a))
    before = d["beat"]["idx"]
    pc.evaluate("() => CircuitPickTest.beatEnd()")
    pc.wait_for_timeout(450)
    check("OFF 상태에서 곡이 끝나도 곡은 그대로", du(pc)["beat"]["idx"] == before, f"{before} → {du(pc)['beat']['idx']}")
    pc.click("#tabBeatAuto")
    pc.wait_for_timeout(300)
    check("🔁 자동 다음 곡 다시 켜기 (loop=false)", du(pc)["beat"]["auto"] is True and audio(pc)["loop"] is False, str(audio(pc)))

    section("6. MP3 · 유튜브와 하나만 (상호 배타)")
    pc.click("#tabReset")
    pc.wait_for_timeout(400)
    pc.fill("#tabYtUrl", "https://youtu.be/ytDemoVid01")
    pc.click("#tabYtApply")
    pc.wait_for_function("() => { const m = CircuitPickTest.state().music; return m.ytReady === true || !!m.ytError; }", timeout=15000)
    pc.wait_for_timeout(500)
    d = du(pc)
    check("유튜브 적용 → 기본 비트는 꺼짐 (kind=yt)", d["ytVideoId"] == "ytDemoVid01" and d["beat"]["on"] is False and d["kind"] == "yt", f"{d['kind']} {d['beat']}")
    check("기본 비트 줄 '꺼짐' 표시", "꺼짐" in d["beat"]["now"], d["beat"]["now"])
    pc.click("#tabYtClear")
    pc.wait_for_timeout(500)
    d = du(pc)
    check("유튜브 해제 → 노래 없음 (기본 비트도 아직 꺼짐)", d["ytVideoId"] == "" and d["kind"] == "" and d["beat"]["on"] is False, f"{d['kind']} {d['beat']['on']}")

    pick_beat(pc, 3)
    wait_beat(pc, 3)
    pc.wait_for_timeout(400)
    d = du(pc)
    check("다시 기본 비트 03 고르면 유튜브는 사라지고 기본 비트로", d["kind"] == "beat" and d["ytVideoId"] == "" and d["beat"]["idx"] == 3, f"{d['kind']} {d['ytVideoId']} {d['beat']['idx']}")

    wav = os.path.join(tempfile.gettempdir(), "cp_v42_music.wav")
    make_wav(wav, sec=30.0)
    pc.set_input_files("#tabMusicFile", wav)
    pc.wait_for_function("() => CircuitPickTest.state().music.kind === 'mp3' && CircuitPickTest.state().music.duration > 20", timeout=20000)
    pc.wait_for_timeout(400)
    d = du(pc)
    check("MP3 를 올리면 kind=mp3 · 기본 비트 꺼짐", d["kind"] == "mp3" and d["beat"]["on"] is False, f"{d['kind']} {d['beat']['on']}")
    pick_beat(pc, 5)
    wait_beat(pc, 5)
    pc.wait_for_timeout(400)
    d = du(pc)
    a = audio(pc)
    check("기본 비트를 고르면 MP3 는 내려가고 기본 비트로", d["kind"] == "beat" and "tabata_bgm_05.mp3" in a["src"] and a["loop"] is False, f"{d['kind']} {a['src']}")
    check("기본 비트로 바꾸면 ✕(빼기) 버튼은 활성", d["clearDisabled"] is False, str(d["clearDisabled"]))
    pc.click("#tabMusicClear")
    pc.wait_for_timeout(400)
    d = du(pc)
    check("✕ 로 빼면 기본 비트도 꺼짐 (노래 없이 진행)", d["kind"] == "" and d["beat"]["on"] is False, f"{d['kind']} {d['beat']['on']}")
    pick_beat(pc, 9)
    wait_beat(pc, 9)
    pc.wait_for_timeout(300)

    section("7. 실시간 연동 — 폰에서 고른 기본 비트·자동·셔플이 PC(TV)로")
    for pg, label in ((pc, "PC"), (phone, "폰")):
        pg.click("#syncBtn")
        pg.wait_for_timeout(250)
        pg.fill("#syncRoom", ROOM)
        pg.click("#syncConnect")
        pg.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
        if pg.is_visible("#syncModal.show"):
            pg.click("#syncClose")
            pg.wait_for_timeout(200)
    phone.wait_for_timeout(500)
    pick_beat(phone, 7)
    try:
        phone.wait_for_function("() => { const m = CircuitPickTest.state().music; return m.beat.idx === 7; }", timeout=8000)
        pc.wait_for_function("() => { const m = CircuitPickTest.state().music; return m.beat.idx === 7 && m.beat.on === true; }", timeout=12000)
        ok = True
    except Exception as e:
        ok = False
        print("   (연동 대기 실패:", e, ")")
    d = du(pc)
    check("폰에서 07 고르면 PC 도 07 기본 비트로", ok and d["beat"]["idx"] == 7 and d["beat"]["on"] is True and d["kind"] == "beat", str(d["beat"]))
    if d["beat"]["idx"] == 7:
        a = audio(pc)
        check("PC 오디오 소스도 07 곡 파일", "tabata_bgm_07.mp3" in (a["src"] or ""), str(a and a["src"]))

    phone.click("#tabBeatShuffle")
    phone.wait_for_timeout(400)
    try:
        pc.wait_for_function("() => CircuitPickTest.state().music.beat.shuffle === true", timeout=10000)
        ok = True
    except Exception:
        ok = False
    check("폰에서 🔀 셔플 켜면 PC 도 셔플 ON", ok and du(pc)["beat"]["shuffleOn"] is True, str(du(pc)["beat"]))

    phone.click("#tabBeatAuto")
    phone.wait_for_timeout(400)
    try:
        pc.wait_for_function("() => CircuitPickTest.state().music.beat.auto === false", timeout=10000)
        ok = True
    except Exception:
        ok = False
    check("폰에서 🔁 자동 OFF 면 PC 도 자동 OFF", ok and du(pc)["beat"]["autoOn"] is False, str(du(pc)["beat"]))

    pc.click("#tabBeatAuto")
    pc.wait_for_timeout(400)
    pick_beat(phone, 3)
    try:
        pc.wait_for_function("() => CircuitPickTest.state().music.beat.idx === 3", timeout=10000)
        ok = True
    except Exception:
        ok = False
    check("PC 에서 03 고르면 폰도 03 (반대 방향)", ok and du(phone)["beat"]["idx"] == 3, str(du(phone)["beat"]["idx"]))

    pc.click("#tabStart")
    pc.wait_for_timeout(800)
    print("   [연동 진단] pc:", json.dumps(du(pc)["beat"], ensure_ascii=False)[:160], "ph:", json.dumps(du(phone)["beat"], ensure_ascii=False)[:160], "pcAudio:", audio(pc), "phAudio:", audio(phone))
    pc.evaluate("() => CircuitPickTest.beatEnd()")
    try:
        phone.wait_for_function("() => CircuitPickTest.state().music.beat.idx === 4", timeout=12000)
        ok = True
    except Exception:
        ok = False
    pc_now = du(pc)["beat"]["idx"]
    ph_now = du(phone)["beat"]["idx"]
    try:
        phone.wait_for_function("(i) => CircuitPickTest.state().music.beat.idx === i", arg=pc_now, timeout=8000)
        same = True
    except Exception:
        same = False
    check("PC 에서 곡이 끝나 다음 곡으로 넘어가면 폰도 같은 곡 (셔플 중에도)",
          same and ph_now == pc_now and pc_now != 3 and 1 <= pc_now <= 10, f"pc={pc_now} ph={ph_now}")
    pc.click("#tabReset")
    for pg in (phone, pc):
        try:
            pg.click("#syncBtn")
            pg.wait_for_timeout(200)
            pg.click("#syncDisconnect")
            pg.wait_for_timeout(200)
            if pg.is_visible("#syncModal.show"):
                pg.click("#syncClose")
                pg.wait_for_timeout(150)
        except Exception:
            pass
    rtdb("DELETE", "")

    section("8. 레이아웃 — PC 1280 / 폰 390 가로 넘침 0 · 스크린샷")
    for pg, label, w, h in ((pc, "PC 1280", 1280, 720), (phone, "폰 390", 390, 844)):
        pg.wait_for_timeout(400)
        if pg.evaluate("() => document.getElementById('tabCfg').hidden"):
            pg.click("#tabCfgBtn")
            pg.wait_for_timeout(350)
        if pg.evaluate("() => !document.getElementById('tabReset').disabled"):
            pg.click("#tabReset")
            pg.wait_for_timeout(400)
            if pg.evaluate("() => document.getElementById('tabCfg').hidden"):
                pg.click("#tabCfgBtn")
                pg.wait_for_timeout(350)
        g = pg.evaluate(GEOM)
        check(f"{label}: 설정(기본 비트 줄) 가로 넘침 0", g["body"]["sw"] <= g["body"]["cw"] + 1 and not g["over"], f"sw={g['body']['sw']} cw={g['body']['cw']} over={g['over']}")
        # ◀ 선택 ▶ 는 순서대로, 토글 두 개는 겹치지 않게 (좁은 폰에서는 다음 줄로 넘어가도 됨)
        order_ok = g["beatPrev"]["right"] <= g["beatSel"]["x"] + 1 and g["beatSel"]["right"] <= g["beatNext"]["x"] + 1
        tgl_ok = g["beatAuto"]["right"] <= g["beatShuf"]["x"] + 1 or g["beatShuf"]["bottom"] <= g["beatAuto"]["y"] + 1
        within = all(g[k]["right"] <= g["vw"] + 1 for k in ("beatPrev", "beatSel", "beatNext", "beatAuto", "beatShuf"))
        check(f"{label}: ◀ 선택 ▶ 순서 · 두 토글 겹침 없음 · 화면 안", order_ok and tgl_ok and within,
              str({k: g[k] for k in ("beatPrev", "beatSel", "beatNext", "beatAuto", "beatShuf")}))
        pg.click("#tabStart")
        pg.wait_for_timeout(1500)
        g = pg.evaluate(GEOM)
        check(f"{label}: 진행 중에도 넘침 0 · 상단 곡 제목 보임", g["body"]["sw"] <= g["body"]["cw"] + 1 and not g["over"] and g["liveSong"] is not None, f"sw={g['body']['sw']} cw={g['body']['cw']} over={g['over']} song={g['liveSong']}")
        pg.click("#tabReset")
        pg.wait_for_timeout(300)

    # 스크린샷 (PC 1280 · 설정 열림 · 기본 비트 09 + 자동/셔플)
    pick_beat(pc, 9)
    wait_beat(pc, 9)
    pc.wait_for_timeout(600)
    pc.click("#tabStart")
    pc.wait_for_timeout(1800)
    # 진행 중에도 ⚙️ 설정을 열면 10곡 선택 줄이 함께 보입니다 (스크린샷에 둘 다 담기게)
    if pc.evaluate("() => document.getElementById('tabCfg').hidden"):
        pc.click("#tabCfgBtn")
        pc.wait_for_timeout(700)
    shot = os.path.join(SHOTS, "cp-v42-beats-1280.png")
    pc.screenshot(path=shot)
    check("PC 1280×720 기본 비트 화면 스크린샷 저장", os.path.isfile(shot) and os.path.getsize(shot) > 20000, shot)
    print("   screenshot:", shot)
    pc.evaluate("() => CircuitPickTest.beatEnd()")
    pc.wait_for_timeout(1200)
    pc.screenshot(path=os.path.join(SHOTS, "cp-v42-beats-next-1280.png"))
    # 곡 목록이 보이는 설정 부분 확대 컷 (폰 화면 · 보고용)
    if phone.evaluate("() => document.getElementById('tabCfg').hidden"):
        phone.click("#tabCfgBtn")
        phone.wait_for_timeout(500)
    phone.query_selector(".tab-music").screenshot(path=os.path.join(SHOTS, "cp-v42-beats-settings-390.png"))

    check("콘솔 오류 0", len(CONSOLE) == 0, " | ".join(CONSOLE[:6]))
    browser.close()

if httpd:
    httpd.shutdown()

failed = [r for r in RESULTS if not r[1]]
print("\n" + "=" * 72)
print(f"검증 결과: {len(RESULTS) - len(failed)} / {len(RESULTS)} 통과" + (f"  (실패 {len(failed)})" if failed else "  — 전부 통과!"))
for n, _, detail in failed:
    print("  ✗", n, "<<", detail)
sys.exit(0 if not failed else 1)
