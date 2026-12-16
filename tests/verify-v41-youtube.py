#!/usr/bin/env python3
"""
CIRCUIT PICK v41 (Patch 1.0.41) · 🔗 타바타 유튜브 링크 연동
================================================================================
A) 가짜 YouTube IFrame API 로 2기기(PC 1280×720 + 폰 390×844 · 같은 방) 를 연결해
   링크 적용/해제 · ▶시작/⏸일시정지/⏹초기화 · 볼륨 · 시크바 · 음소거 · 코치 덕킹 ·
   임베드 불가(101/150) 안내 · 실시간 연동 스냅샷(ytVideoId · ytSeek) · 레이아웃을 검증.
B) 진짜 YouTube IFrame API (https://www.youtube.com/iframe_api) 로
   지연 로드(적용 전 요청 0) · 실제 플레이어 ready · getDuration · iframe playsinline=1 ·
   임베드 막힌 영상(150) 안내 · 스크린샷 downloads/cp-v41-youtube-1280.png 를 검증.

실행:
  python3 tests/verify-v41-youtube.py                     # 로컬 (127.0.0.1:8896)
  python3 tests/verify-v41-youtube.py https://.../        # 라이브
  (선택 2번째 인자: 실제 Firebase 테스트 방 번호, 기본 9921 · 0000/0126 금지)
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

PORT = 8896
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9921"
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


httpd = None
if not LIVE:
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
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


# ---------- 가짜 YouTube IFrame API (결정적 재생 · seek · 볼륨 · 오류) ----------
FAKE_YT_JS = r"""
(function () {
  window.__fakeYtLoads = (window.__fakeYtLoads || 0) + 1;
  window.__fakeYtList = window.__fakeYtList || [];
  function emit(self, name, data) {
    var fn = self.events && self.events[name];
    if (typeof fn === 'function') { try { fn({ target: self, data: data }); } catch (e) {} }
  }
  function FakePlayer(mountId, opts) {
    var self = this;
    opts = opts || {};
    this.videoId = opts.videoId || '';
    this.vars = opts.playerVars || {};
    this.events = opts.events || {};
    this.duration = 600;
    this.t = 0; this.state = -1; this.vol = 100; this.muted = false; this.destroyed = false;
    this.playCalls = 0; this.pauseCalls = 0; this.seeks = []; this.vols = []; this.mutes = [];
    window.__fakeYtList.push(this);
    window.__fakeYt = this;
    setTimeout(function () {
      if (self.destroyed) return;
      if (/blocked/i.test(String(self.videoId))) { emit(self, 'onError', 150); return; }
      emit(self, 'onReady', 0);
    }, 80);
    this._iv = setInterval(function () {
      if (self.destroyed) return;
      if (self.state === 1) {
        self.t += 0.25;
        if (self.t >= self.duration) {
          self.t = self.duration; self.state = 0; emit(self, 'onStateChange', 0);
        }
      }
    }, 250);
  }
  FakePlayer.prototype._setState = function (s) { this.state = s; emit(this, 'onStateChange', s); };
  FakePlayer.prototype.playVideo = function () {
    this.playCalls++;
    if (/blocked/i.test(String(this.videoId))) { emit(this, 'onError', 150); return; }
    this._setState(1);
  };
  FakePlayer.prototype.pauseVideo = function () { this.pauseCalls++; this._setState(2); };
  FakePlayer.prototype.seekTo = function (sec) { this.seeks.push(Math.round(Number(sec) * 10) / 10); this.t = Number(sec) || 0; };
  FakePlayer.prototype.setVolume = function (n) { this.vols.push(n); this.vol = n; };
  FakePlayer.prototype.mute = function () { this.mutes.push('mute'); this.muted = true; };
  FakePlayer.prototype.unMute = function () { this.mutes.push('unmute'); this.muted = false; };
  FakePlayer.prototype.getDuration = function () { return this.duration; };
  FakePlayer.prototype.getCurrentTime = function () { return this.t; };
  FakePlayer.prototype.getPlayerState = function () { return this.state; };
  FakePlayer.prototype.cueVideoById = function (o) {
    if (o && o.videoId) this.videoId = o.videoId;
    if (o && o.startSeconds != null) { this.t = Number(o.startSeconds) || 0; }
    this._setState(5);
  };
  FakePlayer.prototype.loadVideoById = function (o) { this.cueVideoById(o); this.playVideo(); };
  FakePlayer.prototype.destroy = function () {
    this.destroyed = true; clearInterval(this._iv);
    var f = document.getElementById('fakeYtFrame');
    if (f && f.parentNode) f.parentNode.removeChild(f);
  };
  window.YT = { Player: function (el, opts) {
    var host = typeof el === 'string' ? document.getElementById(el) : el;
    if (host) host.innerHTML = '<iframe id="fakeYtFrame" src="about:blank" width="100%" height="100%" frameborder="0"></iframe>';
    return new FakePlayer(el, opts);
  } };
  if (typeof window.onYouTubeIframeAPIReady === 'function') { try { window.onYouTubeIframeAPIReady(); } catch (e) {} }
})();
"""


def fake_yt(pg):
    return pg.evaluate("""() => {
      const f = window.__fakeYt;
      if (!f) return null;
      return { id: f.videoId, vars: f.vars, duration: f.duration, t: Math.round(f.t * 10) / 10, state: f.state,
               play: f.playCalls, pause: f.pauseCalls, seeks: f.seeks.slice(), vols: f.vols.slice(),
               mutes: f.mutes.slice(), muted: f.muted, vol: f.vol, destroyed: f.destroyed };
    }""")


def du(pg):
    """가벼운 상태 요약"""
    return pg.evaluate("""() => {
      const s = CircuitPickTest.state(); const m = s.music;
      return { view: s.view, running: s.running, paused: s.paused, elapsed: s.elapsed, cfgOpen: s.cfgOpen,
               kind: m.kind, ytVideoId: m.ytVideoId, ytReady: m.ytReady, ytError: m.ytError, ytErrorCode: m.ytErrorCode,
               ytMuted: m.ytMuted, ytPlayerState: m.ytPlayerState, ytHasPlayer: m.ytHasPlayer, ytSeek: m.ytSeek, ytCalls: m.ytCalls,
               duration: m.duration, time: m.time, startAt: m.startAt, volume: m.volume, playing: m.playing, ducking: m.ducking,
               liveTime: m.liveTime, liveSeek: m.liveSeek, liveSeekMax: m.liveSeekMax, liveSeekRow: m.liveSeekRow,
               liveShown: m.liveShown, liveVol: m.liveVol, liveVolLabel: m.liveVolLabel, settingsVol: m.settingsVol,
               seekVisible: m.seekVisible, ytBoxShown: m.ytBoxShown, ytBoxCollapsed: m.ytBoxCollapsed, ytStatus: m.ytStatus,
               name: m.name, loaded: m.loaded };
    }""")


def wait_view(pg, view, timeout=9000):
    pg.wait_for_function("(v) => window.CircuitPickTest && CircuitPickTest.state().view === v", arg=view, timeout=timeout)


def wait_yt(pg, timeout=10000):
    pg.wait_for_function("() => { const m = CircuitPickTest.state().music; return m.ytReady || !!m.ytError; }", timeout=timeout)


def make_wav(path, sec=90.0, freq=392.0, rate=8000):
    n = int(sec * rate)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        frames = bytearray()
        for i in range(0, n, rate // 4):
            v = int(6000 * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<h", v) * min(n - i, rate // 4)
        w.writeframes(bytes(frames))


GEOM = """() => {
  const R = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect();
    return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), right: Math.round(b.right), bottom: Math.round(b.bottom) }; };
  const set = document.getElementById('tabSet').getBoundingClientRect();
  const d = document.getElementById('tabDisplay');
  const dr = d.getBoundingClientRect();
  const live = document.getElementById('tabLive');
  const lr = live ? live.getBoundingClientRect() : null;
  const box = document.getElementById('tabYtBox');
  const br = box && !box.hidden ? box.getBoundingClientRect() : null;
  const rows = live ? [...live.querySelectorAll('.tl-row')].filter(e => !e.hidden).map(e => ({ top: Math.round(e.getBoundingClientRect().top), left: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right) })) : [];
  const count = document.getElementById('tabCount').getBoundingClientRect();
  const acts = document.querySelector('.tab-acts').getBoundingClientRect();
  return {
    set: { x: Math.round(set.x), y: Math.round(set.y), w: Math.round(set.width), h: Math.round(set.height), right: Math.round(set.right), bottom: Math.round(set.bottom) },
    display: { x: Math.round(dr.x), y: Math.round(dr.y), w: Math.round(dr.width), h: Math.round(dr.height), bottom: Math.round(dr.bottom) },
    acts: { top: Math.round(acts.top), bottom: Math.round(acts.bottom) },
    live: live ? { hidden: live.hidden, x: Math.round(lr.x), y: Math.round(lr.y), w: Math.round(lr.width), h: Math.round(lr.height), right: Math.round(lr.right), bottom: Math.round(lr.bottom) } : null,
    rows: rows,
    ytRow: R('#tabYtRow'), ytLab: R('.tab-yt-lab'), ytUrl: R('#tabYtUrl'), ytApply: R('#tabYtApply'), ytClear: R('#tabYtClear'),
    ytNote: R('#tabYtNote'), ytMsg: R('#tabYtMsg'), box: br ? { x: Math.round(br.x), y: Math.round(br.y), w: Math.round(br.width), h: Math.round(br.height), right: Math.round(br.right), bottom: Math.round(br.bottom) } : null,
    liveVol: R('#tabLiveVol'), liveSeekRange: R('#tabLiveSeek'), liveVolRow: R('.tl-row.tl-vol'), liveSeekRowRect: R('.tl-row.tl-seek'),
    boxShown: !!(box && !box.hidden), boxCollapsed: !!(box && box.classList.contains('collapsed')),
    ytNoteText: (document.getElementById('tabYtNote') || {}).textContent || '',
    ytLabText: (document.querySelector('.tab-yt-lab') || {}).textContent || '',
    clearText: (document.getElementById('tabYtClear') || {}).textContent || '',
    applyText: (document.getElementById('tabYtApply') || {}).textContent || '',
    urlPlaceholder: (document.getElementById('tabYtUrl') || {}).placeholder || '',
    urlValue: (document.getElementById('tabYtUrl') || {}).value || '',
    msgHidden: document.getElementById('tabYtMsg') ? document.getElementById('tabYtMsg').hidden : null,
    msgText: (document.getElementById('tabYtMsg') || {}).textContent || '',
    clearDisabled: document.getElementById('tabYtClear') ? document.getElementById('tabYtClear').disabled : null,
    countInside: count.top >= dr.top - 1 && count.bottom <= dr.bottom + 1 && count.left >= dr.left - 1 && count.right <= dr.right + 1,
    displayClip: { sh: d.scrollHeight, ch: d.clientHeight, sw: d.scrollWidth, cw: d.clientWidth },
    liveClip: live ? { sh: live.scrollHeight, ch: live.clientHeight, sw: live.scrollWidth, cw: live.clientWidth } : null,
    body: { sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth },
    vw: window.innerWidth, vh: window.innerHeight
  };
}"""

YT_NOTE = "💡 MP3 파일을 올리거나, 유튜브 프리미엄 계정이 로그인돼 있다면 유튜브 링크만 복사해서 붙여넣어도 바로 재생돼요. (프리미엄이 아니면 광고 때문에 재생이 원활하지 않을 수 있어요)"
YT_ERR = "외부 재생이 막힌 영상이라 다른 유튜브 링크나 MP3를 써 주세요"
GOOD_ID = "ytDemoVid01"
BLOCKED_ID = "blocked0001"

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    SHOTS = os.path.join(WS, "downloads")
    os.makedirs(SHOTS, exist_ok=True)
    CTX = {}
    YTREQ = {}

    def open_page(label, w, h, mock=True):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook_console(pg, label)
        reqs = []
        pg.on("request", lambda r: reqs.append(r.url) if "youtube.com/iframe_api" in r.url else None)
        if mock:
            pg.route(re.compile(r"^https://www\.youtube\.com/iframe_api.*$"),
                     lambda route, request: route.fulfill(status=200, content_type="application/javascript", body=FAKE_YT_JS))
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        CTX[label] = ctx
        YTREQ[label] = reqs
        return pg

    section("0. 준비 — 버전 · 유튜브 링크 UI · 안내 문구 · 지연 로드(적용 전 요청 0) · 방 연결")
    rtdb("DELETE", "")
    phone = open_page("phone", 390, 844, mock=True)
    pc = open_page("pc", 1280, 720, mock=True)

    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.41 배지", "Patch 1.0.41" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=41 (word-art·core·sfx·bgm·app)",
          all(any(n in s for s in scripts) for n in ("core.js?v=41", "sfx.js?v=41", "bgm.js?v=41", "app.js?v=41", "word-art.js?v=41")), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v41", "circuitpick-v41" in swtxt)
    app_js = phone.evaluate("() => fetch('js/app.js?v=41').then(r => r.text())")
    check("app.js 유튜브 IFrame API 주소 · 지연 로드", "https://www.youtube.com/iframe_api" in app_js and "ytLoadApi" in app_js)

    for pg, label in ((pc, "PC"), (phone, "폰")):
        pg.click("#syncBtn")
        pg.wait_for_timeout(200)
        pg.fill("#syncRoom", ROOM)
        pg.click("#syncConnect")
        pg.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
        if pg.is_visible("#syncModal.show"):
            pg.click("#syncClose")
            pg.wait_for_timeout(200)
        check(f"{label} {ROOM} 방 연결", True)
    pc.wait_for_timeout(300)

    phone.click("#hubCards .hub-card[data-mode='tabata']")
    wait_view(phone, "tabata")
    wait_view(pc, "tabata")
    pc.wait_for_timeout(300)

    g = phone.evaluate(GEOM)
    check("유튜브 입력 칸 라벨 '🔗 유튜브 링크로 틀기'", "🔗 유튜브 링크로 틀기" in g["ytLabText"], g["ytLabText"])
    check("입력 placeholder 에 youtu.be·youtube.com/watch 안내", "youtu.be" in g["urlPlaceholder"] and "watch?v=" in g["urlPlaceholder"], g["urlPlaceholder"])
    check("적용 버튼 · ✕ 해제 버튼", g["applyText"].strip() == "적용" and g["clearText"].strip() == "✕ 해제", f"{g['applyText']!r} / {g['clearText']!r}")
    check("안내 문구 정확히 표시", g["ytNoteText"] == YT_NOTE, g["ytNoteText"])
    check("처음엔 해제 버튼 비활성 · 미리보기 숨김", g["clearDisabled"] is True and g["boxShown"] is False, f"{g['clearDisabled']} {g['boxShown']}")
    check("적용 전: iframe_api 요청 0 (지연 로드)", len(YTREQ["phone"]) == 0 and len(YTREQ["pc"]) == 0, f"{YTREQ}")
    check("적용 전: script#ytIframeApi 없음", phone.evaluate("() => !document.getElementById('ytIframeApi')"))

    section("1. 링크 적용 UI — 잘못된 링크 거부 · 형식별 적용(?t= 파싱) · 해제")
    phone.fill("#tabYtUrl", "이건 링크가 아님")
    phone.click("#tabYtApply")
    phone.wait_for_timeout(300)
    d = du(phone)
    g = phone.evaluate(GEOM)
    check("잘못된 링크: 오류 안내 1줄 표시 · 적용 안 됨", d["ytVideoId"] == "" and g["msgHidden"] is False and "알아볼 수 없어요" in g["msgText"], g["msgText"])
    check("잘못된 링크: iframe_api 여전히 요청 0", len(YTREQ["phone"]) == 0, str(YTREQ["phone"]))

    # ?t=1m30s 파싱해서 적용 (Enter 키)
    phone.fill("#tabYtUrl", "https://youtu.be/" + GOOD_ID + "?t=1m30s")
    phone.press("#tabYtUrl", "Enter")
    phone.wait_for_function("() => CircuitPickTest.state().music.ytReady === true || !!CircuitPickTest.state().music.ytError", timeout=12000)
    d = du(phone); g = phone.evaluate(GEOM); fy = fake_yt(phone)
    check("유튜브 링크 적용: ytVideoId 세팅", d["ytVideoId"] == GOOD_ID and d["kind"] == "yt", str(d["ytVideoId"]))
    check("?t=1m30s → 시작 위치 90초", abs(d["startAt"] - 90) < 0.01 and abs(d["time"] - 90) < 1.5, f"startAt={d['startAt']} time={d['time']}")
    check("플레이어 생성 시점에만 iframe_api 1회 요청", len(YTREQ["phone"]) == 1 and phone.evaluate("() => (document.getElementById('ytIframeApi') || {}).src") == "https://www.youtube.com/iframe_api", str(YTREQ["phone"]))
    check("플레이어 ready · 길이 600초 · 플레이어에 seekTo(90)", d["ytReady"] is True and d["duration"] == 600 and fy and 90 in fy["seeks"], f"{fy}")
    check("플레이어 옵션: playsinline=1 · enablejsapi=1 · controls=0", fy and fy["vars"].get("playsinline") == 1 and fy["vars"].get("enablejsapi") == 1 and fy["vars"].get("controls") == 0, str(fy and fy["vars"]))
    check("미리보기 박스 표시(작게 접힘) · 해제 버튼 활성 · 입력칸 정리", d["ytBoxShown"] is True and d["ytBoxCollapsed"] is True and g["clearDisabled"] is False and g["urlValue"] == "https://youtu.be/" + GOOD_ID, f"{g['urlValue']} {g['clearDisabled']}")
    check("링크 적용 시 시작 위치 슬라이더 표시(최대 600)", d["seekVisible"] is True and phone.evaluate("() => document.getElementById('tabSeek').max") == "600", f"seekVisible={d['seekVisible']} max={phone.evaluate('() => document.getElementById(\"tabSeek\").max')}")
    check("입력칸 아래 안내 문구 그대로 유지", g["ytNoteText"] == YT_NOTE)

    # 미리보기 펼치기/접기
    phone.click("#tabYtToggle")
    phone.wait_for_timeout(200)
    g2 = phone.evaluate(GEOM)
    check("미리보기 펼치기: 접힘 해제 · 16:9 프레임", g2["boxCollapsed"] is False and g2["box"]["w"] >= 100 and abs(g2["box"]["h"] - g2["box"]["w"] * 0.5625) < 80, str(g2["box"]))
    phone.click("#tabYtToggle")
    phone.wait_for_timeout(150)
    check("미리보기 다시 접힘", phone.evaluate(GEOM)["boxCollapsed"] is True)

    # ✕ 해제
    phone.click("#tabYtClear")
    phone.wait_for_timeout(300)
    d = du(phone); g = phone.evaluate(GEOM)
    check("✕ 해제: 유튜브 꺼짐 · 미리보기 숨김 · 입력칸 비움 · 플레이어 정리", d["ytVideoId"] == "" and d["ytReady"] is False and g["boxShown"] is False and g["urlValue"] == "" and g["clearDisabled"] is True and d["loaded"] is False, f"{d['ytVideoId']} {g['boxShown']} {g['urlValue']!r} {d['loaded']}")
    check("남은 노래 없음: 시작 위치 슬라이더 숨김", du(phone)["seekVisible"] is False)

    # 다시 적용 (watch?v= 형식 · ?t= 없음)
    phone.fill("#tabYtUrl", "https://www.youtube.com/watch?v=" + GOOD_ID)
    phone.click("#tabYtApply")
    wait_yt(phone)
    pc.wait_for_function("(id) => CircuitPickTest.state().music.ytVideoId === id", arg=GOOD_ID, timeout=8000)
    pc.wait_for_function("() => CircuitPickTest.state().music.ytReady === true", timeout=8000)
    phone.wait_for_timeout(200)
    d = du(phone)
    check("watch?v= 형식 적용 · 시작 0초", d["ytVideoId"] == GOOD_ID and d["startAt"] == 0 and d["ytReady"] is True, f"{d['ytVideoId']} start={d['startAt']}")
    check("PC에도 같은 유튜브 영상 세팅 · ready", du(pc)["ytVideoId"] == GOOD_ID and du(pc)["ytReady"] is True, f"{du(pc)['ytVideoId']} {du(pc)['ytReady']}")
    check("iframe_api 는 한 번만 불러옴(재사용)", len(YTREQ["phone"]) == 1, str(YTREQ["phone"]))

    section("2. 타바타 ▶ 시작 · 코치 덕킹 · 실시간 볼륨 · 시크바 · ⏸ · ⏹")
    phone.click("#tabStart")
    phone.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
    phone.wait_for_timeout(350)
    d = du(phone); fy = fake_yt(phone)
    check("▶ 시작: 유튜브 playVideo 호출 · 재생 상태", fy and fy["play"] >= 1 and d["ytPlayerState"] == 1 and d["playing"] is True, f"{fy and fy['play']} state={d['ytPlayerState']}")
    check("▶ 시작: 진행 바(#tabLive) 표시 · 시크바 표시(최대 600)", d["liveShown"] is True and d["liveSeekRow"] is True and d["liveSeekMax"] == "600", f"{d['liveShown']} {d['liveSeekRow']} {d['liveSeekMax']}")

    # 코치 음성 말할 때 덕킹: 시작 직후 READY 멘트가 나므로 볼륨이 낮아졌다가 돌아옴
    ducked = False
    for _ in range(12):
        phone.wait_for_timeout(120)
        dd = du(phone); ff = fake_yt(phone)
        if dd["ducking"] is True and ff and ff["vol"] <= 15:
            ducked = True
            break
    check("코치 음성 말할 때 유튜브 볼륨 덕킹(≤15%)", ducked, f"ducking={du(phone)['ducking']} vol={fake_yt(phone) and fake_yt(phone)['vol']}")
    phone.wait_for_function("() => CircuitPickTest.state().elapsed > 6.8", timeout=9000)
    phone.wait_for_timeout(500)
    d = du(phone); fy = fake_yt(phone)
    check("말 끝난 뒤 볼륨 복귀(70%) · 덕킹 해제", d["ducking"] is False and fy and 65 <= fy["vol"] <= 72, f"ducking={d['ducking']} vol={fy and fy['vol']}")
    check("시간이 흐름: 음악 위치가 진행(>2초)", d["time"] > 2, str(d["time"]))

    # 상단 음악 볼륨 슬라이더 #tabLiveVol → setVolume
    phone.eval_on_selector("#tabLiveVol", "e => { e.value='35'; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); }")
    phone.wait_for_timeout(400)
    d = du(phone); fy = fake_yt(phone)
    check("상단 볼륨 35% → player.setVolume(35)", d["liveVolLabel"] == "35%" and abs(d["volume"] - 0.35) < 0.02 and fy and fy["vol"] == 35 and d["ytCalls"]["lastVol"] == 35, f"{fy and fy['vol']} {d['ytCalls']}")
    check("설정 슬라이더(#tabVol)·저장값도 35%", phone.evaluate("() => document.getElementById('tabVol').value") == "35" and abs(json.loads(phone.evaluate("() => localStorage.getItem('cp_tabata_v1') || '{}'")).get("volume", -1) - 0.35) < 0.001, phone.evaluate("() => localStorage.getItem('cp_tabata_v1')"))
    check("PC 볼륨은 기기별 독립 — 폰 35%여도 PC 값 안 바뀜(70%)", abs(du(pc)["volume"] - 0.7) < 0.01 and du(pc)["ytVideoId"] == GOOD_ID, f"pc vol={du(pc)['volume']}")

    # 상단 시크바 #tabLiveSeek (재생 중) → seekTo
    start_before = du(phone)["startAt"]
    phone.eval_on_selector("#tabLiveSeek", "e => { e.value='120'; e.dispatchEvent(new Event('input',{bubbles:true})); }")
    phone.wait_for_timeout(180)
    d = du(phone); fy = fake_yt(phone)
    check("재생 중 시크바 120초 → player.seekTo(120)", fy and 120 in fy["seeks"] and 119 <= d["time"] <= 122, f"seeks={fy and fy['seeks']} time={d['time']}")
    check("시크바 표기 2:00 / 10:00", "2:0" in d["liveTime"] and "/ 10:00" in d["liveTime"], d["liveTime"])
    check("재생 중 이동은 시작 위치(startAt) 불변", d["startAt"] == start_before, f"{d['startAt']} vs {start_before}")
    check("재생 위치 스냅샷 ytSeek.pos≈120 · at>0", abs((d["ytSeek"] or {}).get("pos", 0) - 120) < 0.5 and (d["ytSeek"] or {}).get("at", 0) > 0, str(d["ytSeek"]))
    phone.eval_on_selector("#tabLiveSeek", "e => e.dispatchEvent(new Event('change',{bubbles:true}))")

    # RTDB 스냅샷에 ytVideoId · ytSeek 실림
    pc.wait_for_timeout(500)
    snap = rtdb("GET", "/state") or {}
    st = snap.get("tabata", {})
    check("방 스냅샷 tabata.ytVideoId = 영상 id", st.get("ytVideoId") == GOOD_ID, str(st.get("ytVideoId")))
    check("방 스냅샷 tabata.ytSeek.pos≈120 (위치 이동 전달)", abs((st.get("ytSeek") or {}).get("pos", 0) - 120) < 0.5, str(st.get("ytSeek")))

    # 실시간 연동: PC도 같은 유튜브 영상 · 같은 위치로 이동
    pc.wait_for_function("(id) => CircuitPickTest.state().music.ytVideoId === id", arg=GOOD_ID, timeout=8000)
    pc.wait_for_function("() => CircuitPickTest.state().running === true && CircuitPickTest.state().paused === false", timeout=8000)
    pc.wait_for_timeout(400)
    dpc = du(pc); fpc = fake_yt(pc)
    check("PC: 같은 유튜브 영상 세팅 · ready", dpc["ytVideoId"] == GOOD_ID and dpc["ytReady"] is True, str(dpc["ytVideoId"]))
    check("PC: 실시간 시크 전달 — seekTo≈120 호출 · 시간≈120", fpc and any(118 <= s <= 125 for s in fpc["seeks"]) and 115 <= dpc["time"] <= 130, f"seeks={fpc and fpc['seeks']} time={dpc['time']}")
    check("PC: 재생 중(playVideo) · 진행 바 표시", fpc and fpc["play"] >= 1 and dpc["liveShown"] is True, f"{fpc and fpc['play']} live={dpc['liveShown']}")
    check("PC: 볼륨은 기기별 독립 (폰 35% ≠ PC 70%)", abs(dpc["volume"] - 0.7) < 0.02, str(dpc["volume"]))

    # 일시정지 → PC도 정지
    phone.click("#tabPause")
    pc.wait_for_function("() => CircuitPickTest.state().paused === true", timeout=8000)
    phone.wait_for_timeout(250)
    dpc = du(pc); fpc = fake_yt(pc); dph = du(phone); fph = fake_yt(phone)
    check("⏸ 일시정지: 폰·PC 모두 pauseVideo", fph and fph["pause"] >= 1 and fpc and fpc["pause"] >= 1 and dpc["playing"] is False, f"ph={fph and fph['pause']} pc={fpc and fpc['pause']}")
    check("일시정지 중에도 진행 바·시크바 유지", du(phone)["liveShown"] is True and du(phone)["liveSeekRow"] is True)

    # 일시정지 중 시크바 45초 → startAt 45 · offset 스냅샷 → PC도 45
    phone.eval_on_selector("#tabLiveSeek", "e => { e.value='45'; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); }")
    phone.wait_for_timeout(300)
    d = du(phone); fy = fake_yt(phone)
    check("일시정지 중 시크바 45초 → seekTo(45) · 시작 위치 45초로 기억", fy and 45 in fy["seeks"] and abs(d["startAt"] - 45) < 0.5 and 44 <= d["time"] <= 46, f"startAt={d['startAt']} time={d['time']} seeks={fy and fy['seeks']}")
    pc.wait_for_function("() => Math.abs(CircuitPickTest.state().music.startAt - 45) < 0.6", timeout=8000)
    pc.wait_for_timeout(300)
    fpc = fake_yt(pc); dpc = du(pc)
    check("PC: 일시정지 위치 45초도 따라옴(seekTo 45)", fpc and 45 in fpc["seeks"] and 44 <= dpc["time"] <= 46, f"seeks={fpc and fpc['seeks']} time={dpc['time']}")
    snap = rtdb("GET", "/state") or {}
    check("스냅샷 offset=45 · ytVideoId 유지", abs((snap.get("tabata", {}).get("offset") or 0) - 45) < 0.5 and snap.get("tabata", {}).get("ytVideoId") == GOOD_ID, str(snap.get("tabata", {}).get("offset")))

    # 계속 (일시정지 → 재생)
    phone.click("#tabPause")  # 일시정지 중엔 같은 버튼이 ▶ 계속
    pc.wait_for_function("() => CircuitPickTest.state().paused === false && CircuitPickTest.state().running === true", timeout=8000)
    phone.wait_for_timeout(400)
    fph = fake_yt(phone); fpc = fake_yt(pc)
    check("일시정지에서 이어하기: 폰·PC 다시 playVideo", fph and fph["play"] >= 2 and fpc and fpc["play"] >= 2 and du(phone)["playing"] is True, f"ph={fph and fph['play']} pc={fpc and fpc['play']}")

    # 음소거 (소리 설정 팝업의 효과음 스위치가 배경음악도 음소거) — 기기별 독립
    phone.click("#soundBtn")
    phone.wait_for_selector("#sndModal.show", timeout=4000)
    phone.click("#sndSfxSw")
    phone.wait_for_timeout(200)
    phone.click("#sndDone")
    phone.wait_for_timeout(250)
    dph = du(phone); fph = fake_yt(phone); fpc = fake_yt(pc)
    check("음소거 OFF: 유튜브 mute() · ytMuted true", dph["ytMuted"] is True and fph and fph["muted"] is True and "mute" in fph["mutes"], f"{fph and fph['mutes']}")
    check("음소거는 기기별 독립 — PC는 그대로 소리 ON", du(pc)["ytMuted"] is False and fpc and fpc["muted"] is False, str(fpc and fpc["mutes"]))
    phone.click("#soundBtn")
    phone.wait_for_selector("#sndModal.show", timeout=4000)
    phone.click("#sndSfxSw")
    phone.wait_for_timeout(200)
    phone.click("#sndDone")
    phone.wait_for_timeout(250)
    fph = fake_yt(phone)
    check("음소거 해제: unMute() · ytMuted false", du(phone)["ytMuted"] is False and fph and fph["muted"] is False and "unmute" in fph["mutes"], str(fph and fph["mutes"]))

    # ⏹ 초기화 → 일시정지 + 시작 위치로
    phone.click("#tabReset")
    pc.wait_for_function("() => CircuitPickTest.state().running === false", timeout=8000)
    phone.wait_for_timeout(300)
    dph = du(phone); fph = fake_yt(phone); dpc = du(pc); fpc = fake_yt(pc)
    check("⏹ 초기화: 폰·PC 정지 · 시작 위치(45초)로 되돌림", dph["running"] is False and dph["liveShown"] is False and fph and 45 in fph["seeks"] and dpc["running"] is False, f"phone seeks={fph and fph['seeks']}")
    check("초기화 후에도 유튜브 링크는 유지(미리보기 표시)", dph["ytVideoId"] == GOOD_ID and dph["ytBoxShown"] is True)

    section("3. 링크 교체 · 임베드 불가(101/150) 안내 · 임시 오류(101)")
    # 다른 영상으로 교체 (재생 전)
    phone.fill("#tabYtUrl", "https://www.youtube.com/watch?v=ytSecondVid")
    phone.click("#tabYtApply")
    phone.wait_for_function("() => CircuitPickTest.state().music.ytReady === true && CircuitPickTest.state().music.ytVideoId === 'ytSecondVid'", timeout=8000)
    phone.wait_for_timeout(200)
    d = du(phone); fy = fake_yt(phone); dpc = du(pc)
    check("다른 유튜브 링크로 교체: 폰 새 영상 · 시작 0초", d["ytVideoId"] == "ytSecondVid" and d["startAt"] == 0 and fy and fy["id"] == "ytSecondVid", f"{d['ytVideoId']} {fy and fy['id']}")
    pc.wait_for_function("() => CircuitPickTest.state().music.ytVideoId === 'ytSecondVid'", timeout=8000)
    check("PC도 새 영상으로 교체(cueVideoById) · 시작 위치 0", fake_yt(pc) is not None and fake_yt(pc)["id"] == "ytSecondVid" and du(pc)["startAt"] == 0, str(fake_yt(pc) and fake_yt(pc)["id"]))

    # 임베드 불가(외부 재생 막힘) 영상
    phone.fill("#tabYtUrl", "https://youtu.be/" + BLOCKED_ID)
    phone.click("#tabYtApply")
    phone.wait_for_function("() => !!CircuitPickTest.state().music.ytError", timeout=8000)
    phone.wait_for_timeout(250)
    d = du(phone); g = phone.evaluate(GEOM)
    check("임베드 불가(150): 친절한 1줄 안내 표시", d["ytError"] == YT_ERR and g["msgHidden"] is False and g["msgText"] == YT_ERR, g["msgText"])
    check("임베드 불가: 오류 코드 150 · 제목 '재생 불가'", d["ytErrorCode"] == 150 and "재생 불가" in phone.evaluate("() => document.getElementById('tabYtTitle').textContent"), f"{d['ytErrorCode']} {phone.evaluate('() => document.getElementById(\"tabYtTitle\").textContent')}")
    check("임베드 불가: 다시 시도할 수 있게 해제 버튼은 활성", g["clearDisabled"] is False)

    # 정상 영상으로 다시 바꾸면 오류 사라짐
    phone.fill("#tabYtUrl", "https://youtu.be/" + GOOD_ID)
    phone.click("#tabYtApply")
    phone.wait_for_function("(id) => CircuitPickTest.state().music.ytVideoId === id && CircuitPickTest.state().music.ytReady === true", arg=GOOD_ID, timeout=8000)
    phone.wait_for_timeout(200)
    d = du(phone); g = phone.evaluate(GEOM)
    check("정상 영상으로 다시 적용: 오류 지워지고 재생 준비", d["ytError"] == "" and g["msgHidden"] is True and d["ytReady"] is True, f"{d['ytError']} msgHidden={g['msgHidden']}")
    check("안내 문구는 그대로 유지", g["ytNoteText"] == YT_NOTE)

    # 오류 코드 101 도 같은 안내 (실제 onError 경로)
    phone.evaluate("() => CircuitPickTest.ytSimulateError(101)")
    phone.wait_for_timeout(250)
    d = du(phone); g = phone.evaluate(GEOM)
    check("임베드 불가(101): 같은 안내 문구", d["ytError"] == YT_ERR and d["ytErrorCode"] == 101 and g["msgText"] == YT_ERR, f"{d['ytErrorCode']} {g['msgText']}")
    phone.click("#tabYtClear")
    phone.wait_for_timeout(250)
    pc.wait_for_function("() => CircuitPickTest.state().music.ytVideoId === ''", timeout=8000)
    check("해제 → PC 도 유튜브 해제 · 미리보기 숨김", du(pc)["ytVideoId"] == "" and du(pc)["ytBoxShown"] is False and du(phone)["ytVideoId"] == "", f"pc={du(pc)['ytVideoId']!r}")

    # 연동 정리 (아래 MP3 회귀·레이아웃은 기기 단독으로)
    for pg in (phone, pc):
        try:
            pg.click("#syncBtn"); pg.wait_for_timeout(150); pg.click("#syncDisconnect"); pg.wait_for_timeout(150)
            if pg.is_visible("#syncModal.show"): pg.click("#syncClose"); pg.wait_for_timeout(100)
        except Exception:
            pass
    rtdb("DELETE", "")

    section("3-2. MP3 ↔ 유튜브 전환 회귀 — 기존 노래 기능 그대로")
    wav = os.path.join(tempfile.gettempdir(), "cp_v41_music.wav")
    make_wav(wav, sec=90.0)
    phone.set_input_files("#tabMusicFile", wav)
    phone.wait_for_function("() => CircuitPickTest.state().music.duration > 50", timeout=15000)
    phone.wait_for_timeout(300)
    d = du(phone)
    check("MP3 올리면 kind=mp3 · 유튜브 꺼짐 · 미리보기 숨김", d["kind"] == "mp3" and d["ytVideoId"] == "" and d["duration"] > 50 and d["ytBoxShown"] is False, f"{d['kind']} {d['ytVideoId']} {d['duration']}")
    phone.click("#tabStart")
    phone.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
    phone.wait_for_function("() => CircuitPickTest.state().music.playing === true", timeout=5000)
    phone.wait_for_timeout(900)
    check("MP3 ▶ 시작: 재생 중 · 시간 진행", du(phone)["playing"] is True and du(phone)["time"] > 0.3, str(du(phone)["time"]))
    phone.eval_on_selector("#tabSeek", "e => { e.value='30'; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); }")
    phone.wait_for_timeout(250)
    check("MP3 시작 위치 30초 이동 그대로 동작", 29 <= du(phone)["time"] <= 33, str(du(phone)["time"]))
    phone.click("#tabReset")
    phone.wait_for_timeout(300)
    # MP3 → 유튜브
    phone.fill("#tabYtUrl", "https://youtu.be/" + GOOD_ID)
    phone.click("#tabYtApply")
    wait_yt(phone)
    phone.wait_for_timeout(200)
    d = du(phone)
    check("MP3 → 유튜브 전환: kind=yt · MP3 내려감 · 재생 준비", d["kind"] == "yt" and d["name"] == "" and d["ytVideoId"] == GOOD_ID and d["ytReady"] is True, f"{d['kind']} name={d['name']!r} yt={d['ytVideoId']}")
    # 유튜브 → MP3
    phone.click("#tabYtClear")
    phone.wait_for_timeout(250)
    phone.set_input_files("#tabMusicFile", wav)
    phone.wait_for_function("() => CircuitPickTest.state().music.duration > 50 && CircuitPickTest.state().music.kind === 'mp3'", timeout=15000)
    phone.wait_for_timeout(250)
    d = du(phone)
    check("유튜브 → MP3 전환: kind=mp3 · 유튜브 꺼짐 · 미리보기 숨김", d["kind"] == "mp3" and d["ytVideoId"] == "" and d["ytBoxShown"] is False, f"{d['kind']} {d['ytVideoId']}")
    phone.click("#tabMusicClear")
    phone.wait_for_timeout(300)
    check("MP3 ✕ 빼기: 노래 없음", du(phone)["kind"] == "" and du(phone)["loaded"] is False, str(du(phone)["kind"]))

    section("4. 레이아웃 — PC 1280×720 · 폰 390×844 가로 넘침 0 · 겹침 0")
    phone.click("#tabCfgBtn") if not phone.evaluate("() => !document.getElementById('tabCfg').hidden") else None
    pc.click("#tabCfgBtn") if not pc.evaluate("() => !document.getElementById('tabCfg').hidden") else None
    for pg, label in ((pc, "PC"), (phone, "폰")):
        if pg.evaluate("() => document.getElementById('tabCfg').hidden"):
            pg.click("#tabCfgBtn")
            pg.wait_for_timeout(200)
        pg.fill("#tabYtUrl", "https://youtu.be/" + GOOD_ID + "?t=1m30s")
        pg.click("#tabYtApply")
        wait_yt(pg)
        pg.wait_for_timeout(200)
        g = pg.evaluate(GEOM)
        inside = lambda r: r and r["x"] >= g["set"]["x"] - 1 and r["right"] <= g["set"]["right"] + 1
        check(f"{label}: 페이지 가로 넘침 0", g["body"]["sw"] <= g["body"]["cw"], f"{g['body']}")
        check(f"{label}: 유튜브 입력 줄·안내 문구가 설정 카드 안에 들어옴", inside(g["ytRow"]) and inside(g["ytNote"]) and inside(g["ytLab"]) and inside(g["ytUrl"]) and inside(g["ytApply"]) and inside(g["ytClear"]), f"set={g['set']} row={g['ytRow']} note={g['ytNote']}")
        check(f"{label}: 입력칸·버튼이 서로/오른쪽 넘침 없음", g["ytUrl"]["right"] <= g["set"]["right"] + 1 and g["ytApply"]["right"] <= g["set"]["right"] + 1 and g["ytClear"]["right"] <= g["set"]["right"] + 1, f"url={g['ytUrl']} apply={g['ytApply']} clear={g['ytClear']}")
        check(f"{label}: 안내 문구가 설정 카드 아래로 넘치지 않음", g["ytNote"]["bottom"] <= g["set"]["bottom"] + 1, f"note={g['ytNote']} set={g['set']}")
        check(f"{label}: 무대가 설정 카드 아래 · 페이지 세로 넘침 없음", g["display"]["y"] >= g["set"]["bottom"] - 1 and g["body"]["sh"] <= g["body"]["ch"] + 1, f"display={g['display']} set={g['set']} body={g['body']}")
        check(f"{label}: 설정 열림 상태에서도 큰 타이머가 무대 안", g["countInside"] is True and g["displayClip"]["sw"] <= g["displayClip"]["cw"], f"{g['countInside']} {g['displayClip']}")

    # 미리보기 펼쳤을 때 화면 밖으로 안 나감
    for pg, label in ((pc, "PC"), (phone, "폰")):
        if not pg.evaluate("() => !!document.getElementById('tabYtBox').classList.contains('collapsed')"):
            pg.click("#tabYtToggle")
            pg.wait_for_timeout(150)
        pg.click("#tabYtToggle")
        pg.wait_for_timeout(200)
        g = pg.evaluate(GEOM)
        check(f"{label}: 미리보기 펼침이 화면 안에 들어옴", g["box"] and g["box"]["x"] >= 0 and g["box"]["right"] <= g["vw"] and g["box"]["y"] >= 0 and g["box"]["bottom"] <= g["vh"], str(g["box"]))
        check(f"{label}: 펼쳐도 가로 넘침 0", pg.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"))
    phone.screenshot(path=os.path.join(SHOTS, "cp-v41-youtube-390.png"))

    # 진행 중(설정 접힘) 레이아웃 — PC·폰
    for pg in (pc, phone):
        pg.click("#tabStart")
        pg.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
    pc.wait_for_timeout(1600)
    pc.screenshot(path=os.path.join(SHOTS, "cp-v41-youtube-1280-run.png"))
    for pg, label in ((pc, "PC"), (phone, "폰")):
        g = pg.evaluate(GEOM)
        check(f"{label}: 진행 중 설정 접힘 · 진행 바·무대·버튼 겹침 0", g["live"] and g["live"]["hidden"] is False and g["display"]["h"] > g["display"]["w"] * 0.25 and g["live"]["bottom"] <= g["acts"]["top"] + 1 and g["countInside"] is True and g["displayClip"]["sh"] <= g["displayClip"]["ch"], f"live={g['live']} display={g['display']} acts={g['acts']}")
        check(f"{label}: 진행 중 페이지 넘침 0", g["body"]["sw"] <= g["body"]["cw"] and g["body"]["sh"] <= g["body"]["ch"] + 1, f"{g['body']}")
        if label == "PC":
            check("PC 1280: 상단 볼륨 슬라이더 아담한 길이(110~130px)", g["liveVol"] and 108 <= g["liveVol"]["w"] <= 132, str(g["liveVol"]))
            check("PC 1280: 상단 시크바 아담한 길이(195~245px)", g["liveSeekRange"] and 190 <= g["liveSeekRange"]["w"] <= 246, str(g["liveSeekRange"]))
            check("PC 1280: 두 슬라이더 줄이 화면 끝까지 안 늘어나고 왼쪽에 모임", g["liveVolRow"] and g["liveSeekRowRect"] and g["liveSeekRowRect"]["right"] <= g["set"]["x"] + g["set"]["w"] * 0.72 and g["liveVolRow"]["x"] <= g["set"]["x"] + 40, f"volRow={g['liveVolRow']} seekRow={g['liveSeekRowRect']} set={g['set']}")
            check("PC 1280: 두 줄이 같은 줄(한 줄 바)에 나란히", len(g["rows"]) == 2 and len(set(r["top"] for r in g["rows"])) == 1, str(g["rows"]))
        else:
            check("폰 390: 슬라이더가 흰색 바 안에 들어옴(넘침 0)", g["liveVol"] and g["liveSeekRange"] and g["liveVol"]["right"] <= g["set"]["right"] + 1 and g["liveSeekRange"]["right"] <= g["set"]["right"] + 1, f"vol={g['liveVol']} seek={g['liveSeekRange']} set={g['set']}")
            check("폰 390: 슬라이더가 좁은 화면에 맞게 충분히 넓음", g["liveVol"] and g["liveVol"]["w"] >= 120 and g["liveSeekRange"] and g["liveSeekRange"]["w"] >= 150, f"vol={g['liveVol']} seek={g['liveSeekRange']}")
    for pg in (pc, phone):
        pg.click("#tabReset")
        pg.wait_for_timeout(200)

    section("5. 콘솔 오류 0 (가짜 API 구간)")
    check("콘솔 오류 0 (PC·폰)", len(CONSOLE) == 0, " | ".join(CONSOLE[:6]))

    for c in CTX.values():
        try: c.close()
        except Exception: pass

    section("6. 진짜 YouTube IFrame API — 지연 로드 · 실제 플레이어 ready · playsinline=1 · 막힌 영상 안내 · 스크린샷")
    real = open_page("real", 1280, 720, mock=False)
    check("진짜: 시작 전 iframe_api 요청 0", len(YTREQ["real"]) == 0, str(YTREQ["real"]))
    real.click("#hubCards .hub-card[data-mode='tabata']")
    wait_view(real, "tabata")
    real.wait_for_timeout(250)
    real.fill("#tabYtUrl", "https://youtu.be/aqz-KE-bpKQ")
    real.click("#tabYtApply")
    real.wait_for_function("() => !!document.getElementById('ytIframeApi')", timeout=10000)
    real.wait_for_timeout(200)
    check("진짜: 링크 적용 시에만 iframe_api 요청", len(YTREQ["real"]) >= 1 and real.evaluate("() => document.getElementById('ytIframeApi').src") == "https://www.youtube.com/iframe_api", str(YTREQ["real"]))
    try:
        real.wait_for_function("() => CircuitPickTest.state().music.ytReady === true || !!CircuitPickTest.state().music.ytError", timeout=25000)
    except Exception as e:
        check("진짜: 실제 플레이어 ready 대기", False, str(e))
    real.wait_for_timeout(1500)
    d = du(real)
    check("진짜: 실제 플레이어 ready · 길이 조회(>100초)", d["ytReady"] is True and d["duration"] > 100 and d["ytError"] == "", f"ready={d['ytReady']} dur={d['duration']} err={d['ytError']}")
    check("진짜: 시작 위치 0초 · 미리보기 박스 표시", abs(d["startAt"]) < 0.01 and d["ytBoxShown"] is True, f"startAt={d['startAt']} box={d['ytBoxShown']}")
    iframe = real.evaluate("""() => { const f = document.querySelector('#tabYtMount iframe'); return f ? { src: f.src, allow: f.allow || '', w: f.clientWidth, h: f.clientHeight } : null; }""")
    check("진짜: 유튜브 iframe embed + playsinline=1", iframe and ("youtube.com/embed/aqz-KE-bpKQ" in iframe["src"]) and ("playsinline=1" in iframe["src"]), str(iframe and iframe["src"][:160]))
    real.click("#tabYtToggle")
    real.wait_for_timeout(700)
    fsize = real.evaluate("() => { const f=document.querySelector('#tabYtMount iframe'); return f ? [f.clientWidth, f.clientHeight] : null; }")
    check("진짜: 미리보기 펼치면 iframe 이 보임", bool(fsize) and fsize[0] >= 100 and fsize[1] >= 50, str(fsize))

    # 실제 스크린샷 (설정 열림 + 유튜브 링크 + 미리보기 펼침)
    real.wait_for_timeout(800)
    shot = os.path.join(SHOTS, "cp-v41-youtube-1280.png")
    real.screenshot(path=shot)
    check("PC 1280×720 유튜브 화면 스크린샷 저장", os.path.isfile(shot) and os.path.getsize(shot) > 20000, shot)
    print("   screenshot:", shot)

    # 진짜 임베드 막힌 영상 (dQw4w9WgXcQ → onError 150) — 플레이어를 새로 만들어 실제 경로 확인
    real.click("#tabYtClear")
    real.wait_for_timeout(400)
    real.fill("#tabYtUrl", "https://youtu.be/dQw4w9WgXcQ")
    real.click("#tabYtApply")
    try:
        real.wait_for_function("() => !!CircuitPickTest.state().music.ytError", timeout=15000)
    except Exception:
        pass
    real.wait_for_timeout(400)
    d = du(real); g = real.evaluate(GEOM)
    check("진짜 임베드 막힌 영상: 친절한 안내 문구 표시", d["ytError"] == YT_ERR and g["msgText"] == YT_ERR and g["msgHidden"] is False, f"err={d['ytError']!r} msg={g['msgText']!r}")

    check("진짜 API 구간 콘솔 오류 0", len(CONSOLE) == 0, " | ".join(CONSOLE[:6]))
    try: CTX["real"].close()
    except Exception: pass
    browser.close()

if httpd:
    httpd.shutdown()

failed = [r for r in RESULTS if not r[1]]
print("\n" + "=" * 72)
print(f"검증 결과: {len(RESULTS) - len(failed)} / {len(RESULTS)} 통과" + (f"  (실패 {len(failed)})" if failed else "  — 전부 통과!"))
for n, _, detail in failed:
    print("  ✗", n, "<<", detail)
sys.exit(0 if not failed else 1)
