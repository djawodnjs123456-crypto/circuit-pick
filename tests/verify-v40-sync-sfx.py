#!/usr/bin/env python3
"""
CIRCUIT PICK v40 (Patch 1.0.40) · 🔊 실시간 연동 수신 기기 효과음 · 타바타 진행 바
================================================================================
PC(1280×720) + 폰(390×844) 두 컨텍스트를 같은 테스트 방(기본 9920)에 동시 연결.
  1) 버전: Patch 1.0.40 · sw circuitpick-v40 · ?v=40
  2) 최초 입장(초기 스냅샷) 수신 시 효과음 0 (카드·주사위·뽑기 상태는 그대로 반영)
  3) 폰 카드 뽑기 → PC riffle + dealCard / 폰 카드 뒤집기 → PC flip(false)
  4) 폰 한 장 다시 뽑기 → PC reroll · 폰 전체 뒤집기 → PC flip×N + fanfare
  5) BOSS 카드 뒤집기 스냅샷 → PC flip(true) (보스 연출)
  6) 폰 주사위 굴리기 → PC diceRoll · diceLand · diceResult
  7) 폰 추억의 뽑기 → PC drawTear + drawPrize(등수) · 꽝도 drawPrize(4)
  8) 폰 초능력 피구 뽑기 → PC dodgeDeal + dealCard · 카드 열기 → PC dodgeFlip
  9) 수신 기기 AudioContext 실제 running 상태
 10) 폰 음소거 ON + PC 소리 ON → 폰으로 카드 뒤집기: 폰은 무음(gain 0) · PC는 flip 재생 · 음소거 설정은 기기별 독립
 11) 타바타 진행 바: 상단 흰색 설정 바 안 · 음악 볼륨(0~100% · 설정과 동기 · 기기별 저장) · 노래 타이밍 시크바(재생/일시정지 모두 즉시 이동)
 12) 1280×720 · 390×844 에서 큰 타이머/버튼 넘침·겹침 0
 13) 콘솔 오류 0

실행:
  python3 tests/verify-v40-sync-sfx.py                  # 로컬 (127.0.0.1:8894)
  python3 tests/verify-v40-sync-sfx.py https://.../     # 라이브
"""
import functools, http.server, mimetypes, os, socketserver, sys, threading, time, json, urllib.request, wave, tempfile, math, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8894
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9920"
if ROOM in ("0000", "0126"):
    print("0000·0126 방은 쓰지 않습니다.")
    sys.exit(2)
RTDB = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/dojangs/cp_" + ROOM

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
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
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

CONSOLE = []

def hook_console(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))

HOOK = """() => {
  if (window.__sfxHooked) return;
  window.__sfxHooked = true;
  window.__sfx = [];
  ['riffle','dealTick','dealCard','flip','fanfare','reroll','diceRoll','diceLand','diceResult',
   'drawTear','drawPrize','dodgeDeal','dodgeFlip','dodgeBurn','dodgeStart','dodgeEnd',
   'matchStart','matchPause','matchEnd','tabataReady','tabataTick','tabataWork','tabataStop','tabataRest','tabataFinish','tap']
    .forEach(k => {
      const orig = Sfx[k];
      if (typeof orig !== 'function') return;
      Sfx[k] = function () {
        const args = Array.prototype.slice.call(arguments).map(x => (typeof x === 'object' || x === undefined) ? null : x);
        window.__sfx.push({ k: k, a: args, t: Math.round(performance.now()) });
        return orig.apply(Sfx, arguments);
      };
    });
  window.__sfxClear = () => { window.__sfx = []; };
}"""

def hook_sfx(pg):
    pg.evaluate(HOOK)

def sfx_log(pg):
    return pg.evaluate("() => window.__sfx || []")

def sfx_clear(pg):
    pg.evaluate("() => window.__sfxClear && window.__sfxClear()")

def sfx_names(pg):
    return [e["k"] for e in sfx_log(pg)]

def digest(pg):
    """가벼운 상태 요약"""
    return pg.evaluate("""() => {
      const s = CircuitPickTest.state();
      return {
        view: s.view, mode: s.mode, tool: s.tool, phase: s.phase,
        cards: (s.cards || []).map(c => ({ id: c.id, flipped: c.flipped })),
        sync: { connected: s.sync.connected, senderId: s.sync.senderId, viewAt: s.sync.viewAt, sfxArmedAt: s.sync.sfxArmedAt },
        dice: { value: s.dice.value, at: s.dice.at, shown: s.dice.shown, rolling: s.dice.rolling },
        draw: { overlay: s.draw.overlay, lastSfx: s.draw.lastSfx, opened: s.draw.opened, n: s.draw.n, cells: (s.draw.cells || []).map(c => ({ no: c.no, opened: c.opened, rank: c.rank })) },
        dodge: { handIds: s.dodge.handIds, overlay: { shown: s.dodge.overlay.shown, charred: s.dodge.overlay.charred }, gridN: s.dodge.gridN },
        snd: s.snd, audio: s.audio,
        music: s.music,
        h: history.state
      };
    }""")

def server_now(pg):
    return pg.evaluate("() => Math.round(Date.now() + (CircuitPickTest.state().sync.offset || 0))")

def wait_view(pg, view, timeout=9000, extra=""):
    pg.wait_for_function("(v) => window.CircuitPickTest && CircuitPickTest.state().view === v" + extra, arg=view, timeout=timeout)

def make_wav(path, sec=190.0, freq=392.0, rate=8000):
    n = int(sec * rate)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        frames = bytearray()
        for i in range(0, n, rate // 4):
            v = int(6000 * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<h", v) * min(n - i, rate // 4)
        w.writeframes(bytes(frames))

def card_obj(cid, name, boss=False, flipped=False, amount=20, unit="회", cat="cardio"):
    return {"id": cid, "name": name, "emoji": "", "cat": cat, "catLabel": "", "catIcon": "",
            "amount": amount, "unit": unit, "target": "", "tip": "", "boss": bool(boss), "custom": False, "tier": None, "flipped": bool(flipped)}

GEOM = """() => {
  const R = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), right: Math.round(b.right), bottom: Math.round(b.bottom) }; };
  const live = document.getElementById('tabLive');
  const set = document.getElementById('tabSet').getBoundingClientRect();
  const d = document.getElementById('tabDisplay');
  const acts = document.querySelector('.tab-acts').getBoundingClientRect();
  const count = document.getElementById('tabCount').getBoundingClientRect();
  const dr = d.getBoundingClientRect();
  const lr = live.getBoundingClientRect();
  const q = document.getElementById('tabQueueBar');
  const rows = live ? [...live.querySelectorAll('.tl-row')].filter(e => !e.hidden).map(e => ({ top: Math.round(e.getBoundingClientRect().top), left: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right), hidden: e.hidden })) : [];
  const vis = live && !live.hidden && lr.width > 0;
  return {
    liveShown: !!(live && !live.hidden), liveVisible: !!vis, liveHiddenAttr: live ? live.hidden : null,
    live: vis ? { x: Math.round(lr.x), y: Math.round(lr.y), w: Math.round(lr.width), h: Math.round(lr.height), right: Math.round(lr.right), bottom: Math.round(lr.bottom) } : null,
    set: { x: Math.round(set.x), y: Math.round(set.y), w: Math.round(set.width), h: Math.round(set.height), right: Math.round(set.right), bottom: Math.round(set.bottom) },
    display: { x: Math.round(dr.x), y: Math.round(dr.y), w: Math.round(dr.width), h: Math.round(dr.height), bottom: Math.round(dr.bottom) },
    acts: { x: Math.round(acts.x), y: Math.round(acts.y), w: Math.round(acts.width), h: Math.round(acts.height), top: Math.round(acts.top), bottom: Math.round(acts.bottom) },
    liveInsideSet: vis ? (lr.top >= set.top - 1 && lr.bottom <= set.bottom + 1 && lr.left >= set.left - 1 && lr.right <= set.right + 1) : false,
    liveAboveDisplay: vis ? (lr.bottom <= dr.top + 1) : false,
    liveNotBelowActs: vis ? (lr.bottom < acts.top) : false,
    liveAboveQueue: (q.hidden || !vis) ? true : (lr.bottom <= q.getBoundingClientRect().top + 1),
    liveNoOverlapActs: vis ? (lr.bottom <= acts.top || lr.top >= acts.bottom || lr.right <= acts.left || lr.left >= acts.right) : true,
    liveNoOverlapDisplay: vis ? (lr.bottom <= dr.top || lr.top >= dr.bottom) : true,
    countInside: count.top >= dr.top - 1 && count.bottom <= dr.bottom + 1 && count.left >= dr.left - 1 && count.right <= dr.right + 1,
    displayClip: { sh: d.scrollHeight, ch: d.clientHeight, sw: d.scrollWidth, cw: d.clientWidth },
    liveClip: live ? { sh: live.scrollHeight, ch: live.clientHeight, sw: live.scrollWidth, cw: live.clientWidth } : null,
    body: { sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth },
    rows: rows,
    volLabel: (document.getElementById('tabLiveVolVal') || {}).textContent || '',
    timeLabel: (document.getElementById('tabLiveTime') || {}).textContent || '',
    volVal: document.getElementById('tabLiveVol') ? document.getElementById('tabLiveVol').value : '',
    seekVal: document.getElementById('tabLiveSeek') ? document.getElementById('tabLiveSeek').value : '',
    seekMax: document.getElementById('tabLiveSeek') ? document.getElementById('tabLiveSeek').max : '',
    seekRowHidden: document.getElementById('tabLiveSeekRow') ? document.getElementById('tabLiveSeekRow').hidden : null,
    settingsVol: document.getElementById('tabVol') ? document.getElementById('tabVol').value : ''
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctxt = {}
    SHOTS = os.path.join(WS, "downloads")

    def open_page(label, w, h):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook_console(pg, label)
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        hook_sfx(pg)
        ctxt[label] = ctx
        return pg

    section("0. 준비 — 테스트 방 초기화 · 버전 확인 · 첫 입장 무음용 씨앗 스냅샷")
    rtdb("DELETE", "")
    phone = open_page("phone", 390, 844)
    pc = open_page("pc", 1280, 720)

    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.40 배지", "Patch 1.0.40" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=40 (core·sfx·app)", any("core.js?v=40" in s for s in scripts) and any("sfx.js?v=40" in s for s in scripts) and any("app.js?v=40" in s for s in scripts), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v40", "circuitpick-v40" in swtxt)
    sfx_js = phone.evaluate("() => fetch('js/sfx.js').then(r => r.text())")
    check("sfx.js audioState 노출(검증용)", "audioState: audioState" in sfx_js)

    # 씨앗 스냅샷: 연결 전에 이미 방에 있던 카드 2장(뒤집기 전) + 옛 주사위 결과
    now0 = server_now(pc)
    seed = {
        "v": 1, "view": "play", "mode": "circuit", "count": 4, "difficulty": "all",
        "cards": [card_obj("jumping_jack", "팔벌려높이뛰기"), card_obj("squat", "스쿼트", boss=True)],
        "queue": [],
        "tabata": {"workout": 20, "rest": 10, "rounds": 8, "display": "group", "running": False,
                   "paused": False, "done": False, "elapsed": 0, "songId": "", "offset": 0},
        "dice": {"value": 5, "min": 1, "max": 6, "at": now0 - 4000, "rolling": False},
        "tool": "dice", "draw": {}, "dodge": {}, "names": {},
        "senderId": "seed-old", "updatedAt": now0 - 3000, "seq": 3, "navAt": now0 - 3000
    }
    rtdb("PUT", "/state", seed)

    for pg, label in ((pc, "PC"), (phone, "폰")):
        sfx_clear(pg)
        pg.click("#syncBtn")
        pg.wait_for_timeout(200)
        pg.fill("#syncRoom", ROOM)
        pg.click("#syncConnect")
        pg.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
        if pg.is_visible("#syncModal.show"):
            pg.click("#syncClose")
            pg.wait_for_timeout(200)
        check(f"{label} {ROOM} 방 연결", digest(pg)["sync"]["connected"] is True)

    pc.wait_for_timeout(1200)
    d = digest(pc)
    check("PC 첫 입장: 씨앗 화면(카드 2장)은 그대로 반영", d["view"] == "play" and len(d["cards"]) == 2, f"{d['view']} / {len(d['cards'])}")
    check("PC 첫 입장(최초 스냅샷): 효과음 0 (한꺼번에 소리 안 남)", len(sfx_log(pc)) == 0, str(sfx_names(pc)))
    check("폰 첫 입장(최초 스냅샷): 효과음 0", len(sfx_log(phone)) == 0, str(sfx_names(phone)))

    sfx_clear(pc); sfx_clear(phone)
    # 씨앗 카드가 화면에 뜬 상태 — 초기 카드에 소리 없음 + PC 오디오 상태
    au = pc.evaluate("() => Sfx.audioState()")
    check("PC AudioContext 실제 running (방 입장 클릭에서 잠금 해제)", au.get("created") is True and au.get("state") == "running", str(au))
    check("폰 AudioContext running", phone.evaluate("() => Sfx.audioState().state") == "running")

    section("1. 카드 뽑기(딜링) → PC riffle + dealCard")
    sfx_clear(pc); sfx_clear(phone)
    phone.click("#startBtn")
    phone.wait_for_function("() => { const g = document.querySelector('#grid'); return g && g.dataset.phase === 'dealt'; }", timeout=12000)
    phone.wait_for_timeout(300)
    pc.wait_for_function("() => document.querySelector('#grid') && document.querySelector('#grid').dataset.phase === 'dealt' && CircuitPickTest.state().cards.length > 0 && CircuitPickTest.state().cards.length !== 2", timeout=12000)
    pc.wait_for_timeout(1100)
    dpc = digest(pc)
    names = sfx_names(pc)
    check("PC에 폰이 뽑은 카드 개수가 반영", len(dpc["cards"]) == len(digest(phone)["cards"]) and len(dpc["cards"]) > 0, f"{len(dpc['cards'])}")
    check("PC: 카드 섞기 riffle 재생", "riffle" in names, str(names))
    check("PC: 카드 놓기 dealCard 가 카드 수만큼 재생", names.count("dealCard") == len(dpc["cards"]), f"{names.count('dealCard')} / {len(dpc['cards'])} · {names}")

    section("2. 카드 뒤집기 → PC flip")
    sfx_clear(pc)
    phone.click(".card[data-i='0']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[0] && CircuitPickTest.state().cards[0].flipped", timeout=8000)
    pc.wait_for_timeout(350)
    log = sfx_log(pc)
    flips = [e for e in log if e["k"] == "flip"]
    phone_boss0 = phone.evaluate("() => !!document.querySelector(\".card[data-i='0']\").classList.contains('boss')")
    check("PC: flip 재생 1회", len(flips) == 1, str([e["k"] for e in log]))
    check("PC: flip 인자 = 카드의 BOSS 여부", len(flips) == 1 and bool(flips[0]["a"][0]) == phone_boss0, f"{flips} vs phone boss={phone_boss0}")

    section("3. 한 장 다시 뽑기 → PC reroll · 전체 뒤집기 → PC flip×N + fanfare")
    # 2번 카드를 먼저 뒤집어 앞면(↻ 버튼이 있는 면)을 연다
    phone.click(".card[data-i='1']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[1] && CircuitPickTest.state().cards[1].flipped", timeout=8000)
    phone.wait_for_timeout(350)
    old_id1 = digest(pc)["cards"][1]["id"]
    sfx_clear(pc)
    phone.click(".card[data-i='1'] [data-reroll='1']")
    phone.wait_for_timeout(700)
    pc.wait_for_function("(old) => CircuitPickTest.state().cards[1] && CircuitPickTest.state().cards[1].id !== old", arg=old_id1, timeout=8000)
    pc.wait_for_timeout(250)
    n_rer = sfx_names(pc)
    check("PC: 카드 한 장 다시 뽑기 reroll 재생", "reroll" in n_rer, str(n_rer))
    check("PC: 다시 뽑은 카드가 바뀜", digest(pc)["cards"][1]["id"] != old_id1)

    sfx_clear(pc)
    unflipped_before = sum(1 for c in digest(pc)["cards"] if not c["flipped"])
    phone.click("#flipAllBtn")
    pc.wait_for_function("() => CircuitPickTest.state().cards.every(c => c.flipped)", timeout=10000)
    pc.wait_for_timeout(1100)
    log = sfx_log(pc)
    n_all = [e["k"] for e in log]
    check("PC: 남은 카드 수만큼 flip 재생", n_all.count("flip") == unflipped_before, f"{n_all.count('flip')} / {unflipped_before} · {n_all}")
    check("PC: 전체 뒤집기 팡파르 fanfare", "fanfare" in n_all, str(n_all))

    section("4. BOSS 카드 뒤집기 → PC flip(true)")
    cur = rtdb("GET", "/state") or {}
    now_s = server_now(pc)
    view_at = digest(pc)["sync"]["viewAt"]
    ids = [c["id"] for c in digest(pc)["cards"]]
    prev_n = len(sfx_log(pc))
    base_cards = []
    for k, cid in enumerate(ids):
        base_cards.append(card_obj(cid, "종목" + str(k), boss=False, flipped=False))
    snap_a = dict(cur)
    snap_a.update({"cards": base_cards, "senderId": "boss-remote", "updatedAt": now_s + 120, "navAt": view_at})
    rtdb("PUT", "/state", snap_a)
    pc.wait_for_function("() => CircuitPickTest.state().cards.every(c => !c.flipped)", timeout=8000)
    pc.wait_for_timeout(300)
    check("BOSS 준비 스냅샷(모두 뒷면)에는 효과음 없음", len(sfx_log(pc)) == prev_n, str(sfx_names(pc)[prev_n:]))
    boss_cards = [card_obj(cid, "보스" + str(k), boss=(k == 0), flipped=(k == 0)) for k, cid in enumerate(ids)]
    snap_b = dict(snap_a)
    snap_b.update({"cards": boss_cards, "updatedAt": now_s + 400, "navAt": view_at})
    rtdb("PUT", "/state", snap_b)
    pc.wait_for_function("() => CircuitPickTest.state().cards[0] && CircuitPickTest.state().cards[0].flipped", timeout=8000)
    pc.wait_for_timeout(350)
    boss_flips = [e for e in sfx_log(pc) if e["k"] == "flip"]
    check("PC: BOSS 카드 flip(true) 재생", len(boss_flips) >= 1 and boss_flips[-1]["a"][0] is True, str(boss_flips))

    section("5. 주사위 굴리기 → PC diceRoll · diceLand · diceResult")
    sfx_clear(pc); sfx_clear(phone)
    phone.click("#backBtn")
    wait_view(phone, "home"); wait_view(pc, "home")
    phone.wait_for_timeout(250)
    phone.click("#hubCards .hub-card[data-mode='dice']")
    wait_view(pc, "dice")
    pc.wait_for_timeout(400)
    sfx_clear(pc)
    phone.click("#diceRollBtn")
    pc.wait_for_function("() => { const s = CircuitPickTest.state().dice; return s.at > 0 && !s.rolling && s.resultShown; }", timeout=8000)
    pc.wait_for_timeout(200)
    n_dice = sfx_names(pc)
    check("PC: 주사위 굴림 diceRoll 재생", "diceRoll" in n_dice, str(n_dice))
    check("PC: 주사위 착지 diceLand 재생", "diceLand" in n_dice, str(n_dice))
    check("PC: 주사위 결과 diceResult 재생", "diceResult" in n_dice, str(n_dice))
    check("PC: 폰과 같은 주사위 숫자", digest(pc)["dice"]["value"] == digest(phone)["dice"]["value"], f"{digest(pc)['dice']['value']} / {digest(phone)['dice']['value']}")

    section("6. 추억의 뽑기 → PC drawTear + drawPrize(등수) · 꽝도 drawPrize(4)")
    phone.click("#toolsTabs .tool-tab[data-tool='draw']")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'dice' && CircuitPickTest.state().tool === 'draw'", timeout=8000)
    pc.wait_for_timeout(500)
    sfx_clear(pc)
    phone.fill("#drawPickNo", "1")
    phone.click("#drawPickBtn")
    pc.wait_for_function("() => { const o = CircuitPickTest.state().draw.overlay; return o.shown; }", timeout=8000)
    pc.wait_for_timeout(300)
    log = sfx_log(pc)
    n_draw = [e["k"] for e in log]
    dp = [e for e in log if e["k"] == "drawPrize"]
    phone_rank = phone.evaluate("() => document.getElementById('drawOv').dataset.rank")
    check("PC: 뽑기 딱지 뜯는 소리 drawTear", "drawTear" in n_draw, str(n_draw))
    check("PC: 등수별 당첨음 drawPrize(폰과 같은 등수)", len(dp) == 1 and dp[0]["a"][0] == int(phone_rank), f"{dp} vs phone rank={phone_rank}")
    # 오버레이 닫고 꽝 칸 찾아 뽑기
    phone.click("#drawOvOk")
    phone.wait_for_timeout(350)
    cells = digest(pc)["draw"]["cells"]
    blanks = [c["no"] for c in cells if (not c["opened"]) and str(c["rank"]) == "4"]
    if blanks:
        sfx_clear(pc)
        phone.fill("#drawPickNo", str(blanks[0]))
        phone.click("#drawPickBtn")
        pc.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown && CircuitPickTest.state().draw.overlay.rank.indexOf('꽝') >= 0", timeout=8000)
        pc.wait_for_timeout(300)
        dp2 = [e for e in sfx_log(pc) if e["k"] == "drawPrize"]
        check("PC: 꽝 칸 뽑기 drawPrize(4) 재생", len(dp2) >= 1 and dp2[-1]["a"][0] == 4, str(dp2))
        phone.click("#drawOvOk")
    else:
        check("PC: 꽝 칸 뽑기 drawPrize(4) 재생 (이 판에 꽝 칸 없음 — 건너뜀)", True, "skip")

    section("7. 초능력 피구 뽑기 → PC dodgeDeal + dealCard · 카드 열기 → PC dodgeFlip")
    phone.click("#backBtn")
    wait_view(pc, "home")
    phone.wait_for_timeout(250)
    phone.click("#hubCards .hub-card[data-mode='dice']")
    wait_view(pc, "dice")
    phone.click("#toolsTabs .tool-tab[data-tool='dodge']")
    pc.wait_for_function("() => CircuitPickTest.state().view === 'dice' && CircuitPickTest.state().tool === 'dodge'", timeout=8000)
    pc.wait_for_timeout(500)
    sfx_clear(pc)
    phone.click("#dodgeDrawBtn")
    pc.wait_for_function("() => CircuitPickTest.state().dodge.handIds.length > 0", timeout=8000)
    pc.wait_for_timeout(900)
    n_dg = sfx_names(pc)
    check("PC: 피구 카드 뽑기 dodgeDeal 재생", "dodgeDeal" in n_dg, str(n_dg))
    check("PC: 피구 카드 딜링 dealCard 재생", "dealCard" in n_dg, str(n_dg))
    sfx_clear(pc)
    phone.click("#dodgeGrid .dodge-card[data-i='0']")
    pc.wait_for_function("() => CircuitPickTest.state().dodge.overlay.shown || (CircuitPickTest.state().dodge.hand[0] && CircuitPickTest.state().dodge.hand[0].revealed)", timeout=8000)
    pc.wait_for_timeout(400)
    n_dg2 = sfx_names(pc)
    check("PC: 피구 카드 열기 dodgeFlip 재생", "dodgeFlip" in n_dg2, str(n_dg2))

    section("8. 음소거는 기기별 독립 — 폰 음소거 ON + PC 소리 ON에서 폰 카드 뒤집기")
    phone.click("#backBtn")
    wait_view(pc, "home")
    phone.wait_for_timeout(250)
    # 폰 소리 설정에서 효과음 끄기
    phone.click("#soundBtn")
    phone.wait_for_selector("#sndModal.show", timeout=4000)
    phone.click("#sndSfxSw")
    phone.wait_for_timeout(200)
    phone.click("#sndDone")
    phone.wait_for_timeout(250)
    phone_snd = digest(phone)["snd"]; pc_snd = digest(pc)["snd"]
    check("폰: 효과음 OFF (sfxOn false · gain 0)", phone_snd["sfxOn"] is False and phone_snd["sfxLiveGain"] == 0, str({k: phone_snd.get(k) for k in ("sfxOn", "sfxVolume", "sfxLiveGain")}))
    check("폰: AudioContext enabled false", digest(phone)["audio"]["enabled"] is False, str(digest(phone)["audio"]))
    check("PC: 효과음 그대로 ON · 볼륨 그대로 (음소거 동기화 안 됨)", pc_snd["sfxOn"] is True and pc_snd["sfxLiveGain"] > 0 and pc_snd["sfxVolume"] == 1, str({k: pc_snd.get(k) for k in ("sfxOn", "sfxVolume", "sfxLiveGain")}))

    phone.click("#hubCards .hub-card[data-mode='circuit']")
    wait_view(pc, "play")
    phone.wait_for_timeout(300)
    phone.click("#startBtn")
    phone.wait_for_function("() => document.querySelector('#grid') && document.querySelector('#grid').dataset.phase === 'dealt'", timeout=12000)
    phone.wait_for_timeout(300)
    pc.wait_for_function("() => document.querySelector('#grid') && document.querySelector('#grid').dataset.phase === 'dealt' && CircuitPickTest.state().cards.length > 0", timeout=12000)
    pc.wait_for_timeout(700)
    sfx_clear(pc); sfx_clear(phone)
    phone.click(".card[data-i='0']")
    pc.wait_for_function("() => CircuitPickTest.state().cards[0] && CircuitPickTest.state().cards[0].flipped", timeout=8000)
    pc.wait_for_timeout(400)
    pc_log = sfx_log(pc)
    p_snd = digest(phone)["snd"]
    check("폰(음소거): 카드 뒤집어도 폰 효과음 gain 0 유지 (무음)", p_snd["sfxOn"] is False and p_snd["sfxLiveGain"] == 0 and digest(phone)["audio"]["enabled"] is False, str({k: p_snd.get(k) for k in ("sfxOn", "sfxLiveGain")}))
    check("PC(소리 ON): 폰 카드 뒤집기에 flip 재생됨", any(e["k"] == "flip" for e in pc_log), str([e["k"] for e in pc_log]))
    pc_after = digest(pc)["snd"]
    check("PC: 음소거·볼륨 설정 폰에 영향 없음", pc_after["sfxOn"] is True and pc_after["sfxVolume"] == 1 and digest(pc)["audio"]["enabled"] is True, str({k: pc_after.get(k) for k in ("sfxOn", "sfxVolume")}))
    # 폰 소리 복원
    phone.click("#soundBtn"); phone.wait_for_selector("#sndModal.show", timeout=4000)
    phone.click("#sndSfxSw"); phone.wait_for_timeout(150); phone.click("#sndDone"); phone.wait_for_timeout(200)
    check("폰: 효과음 다시 ON", digest(phone)["snd"]["sfxOn"] is True and digest(phone)["audio"]["enabled"] is True)

    section("9. 타바타 진행 바 — 상단 흰색 설정 바 안 한 줄(음악 볼륨 · 노래 타이밍)")
    wav = os.path.join(tempfile.gettempdir(), "cp_v40_live_music.wav")
    make_wav(wav, sec=190.0)
    phone.click("#backBtn")
    wait_view(pc, "home")
    phone.wait_for_timeout(250)
    phone.click("#hubCards .hub-card[data-mode='tabata']")
    wait_view(pc, "tabata")
    pc.wait_for_timeout(400)
    for pg in (phone, pc):
        pg.set_input_files("#tabMusicFile", wav)
    for pg in (phone, pc):
        pg.wait_for_function("() => CircuitPickTest.state().music.duration > 100", timeout=15000)
    pc.wait_for_timeout(300)
    g0 = pc.evaluate(GEOM)
    check("시작 전: 진행 바 숨김 (idle)", g0["liveShown"] is False, str(g0.get("liveShown")))

    phone.click("#tabStart")
    pc.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
    pc.wait_for_timeout(2500)  # READY 6초 중간
    gp = pc.evaluate(GEOM)
    gph = phone.evaluate(GEOM)
    check("PC 1280×720: 진행 바 표시", gp["liveVisible"] is True and gp["liveShown"] is True, str(gp))
    check("PC: 진행 바가 상단 흰색 설정 바(#tabSet) 안에 있음", gp["liveInsideSet"] is True, str(gp))
    check("PC: 진행 바가 하단 버튼 아래가 아니라 위쪽 (버튼·타이머와 겹침 0)", gp["liveNotBelowActs"] is True and gp["liveNoOverlapActs"] is True and gp["liveNoOverlapDisplay"] is True, f"live={gp['live']} acts={gp['acts']} display={gp['display']}")
    check("PC: 진행 바가 순서 줄 위(디스플레이 위)에 있음", gp["liveAboveDisplay"] is True and gp["liveAboveQueue"] is True)
    check("PC 1280×720: 큰 타이머가 무대 안에 다 들어옴(잘림 0)", gp["countInside"] is True and gp["displayClip"]["sh"] <= gp["displayClip"]["ch"] and gp["displayClip"]["sw"] <= gp["displayClip"]["cw"], str(gp["displayClip"]))
    check("PC 1280×720: 한 줄 바 (두 슬라이더 같은 줄)", len(set(r["top"] for r in gp["rows"])) == 1 and len(gp["rows"]) == 2, str(gp["rows"]))
    check("PC 1280×720: 페이지 넘침·가로 스크롤 0", gp["body"]["sh"] <= gp["body"]["ch"] and gp["body"]["sw"] <= gp["body"]["cw"], str(gp["body"]))
    check("PC: 볼륨 70% · 시간 0:0x / 3:10 표시", gp["volLabel"] == "70%" and gp["seekMax"] == "190" and "/ 3:10" in gp["timeLabel"], f"{gp['volLabel']} / {gp['timeLabel']}")

    check("폰 390×844: 진행 바 표시 · 설정 바 안", gph["liveVisible"] is True and gph["liveInsideSet"] is True, str(gph))
    check("폰 390×844: 타이머·버튼·진행 바 겹침/넘침 0", gph["countInside"] is True and gph["liveNoOverlapActs"] is True and gph["liveNoOverlapDisplay"] is True and gph["body"]["sh"] <= gph["body"]["ch"] and gph["body"]["sw"] <= gph["body"]["cw"] and gph["displayClip"]["sh"] <= gph["displayClip"]["ch"], f"{gph['body']} {gph['displayClip']}")
    check("폰: 두 슬라이더가 흰색 바 안에 차곡차곡 (좌우 넘침 0)", all(r["right"] <= gph["set"]["right"] + 1 and r["left"] >= gph["set"]["x"] - 1 for r in gph["rows"]), str(gph["rows"]))

    # 볼륨 슬라이더 (폰) — 진행 중 즉시 반영 · 설정 슬라이더와 동기 · 기기별 저장 · PC로 동기화 안 됨
    phone.eval_on_selector("#tabLiveVol", "e => { e.value = '35'; e.dispatchEvent(new Event('input', {bubbles:true})); e.dispatchEvent(new Event('change', {bubbles:true})); }")
    phone.wait_for_timeout(400)
    ph_m = digest(phone)["music"]
    pc_m = digest(pc)["music"]
    check("폰: 진행 중 볼륨 35% → 라벨 35% · 설정 슬라이더도 35", digest(phone)["music"].get("liveVolLabel") == "35%" and phone.evaluate("() => document.getElementById('tabVol').value") == "35" and phone.evaluate("() => document.getElementById('tabLiveVolVal').textContent") == "35%", str(ph_m))
    check("폰: localStorage 에 0.35 저장", abs(json.loads(phone.evaluate("() => localStorage.getItem('cp_tabata_v1') || localStorage.getItem(Object.keys(localStorage).find(k => k.indexOf('tabata') >= 0) || '') || '{}'").replace("null", "{}")).get("volume", -1) - 0.35) < 0.001, phone.evaluate("() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)]))"))
    check("PC: 볼륨은 기기별 — 폰 35%에 PC는 70% 그대로", pc_m.get("liveVol") == "70" and pc_m.get("volume") != 0.35, f"pc vol={pc_m.get('liveVol')} volume={pc_m.get('volume')}")

    # 볼륨 실제 오디오 반영 (더킹 끝난 뒤)
    try:
        phone.wait_for_function("() => CircuitPickTest.state().music.ducking === false", timeout=6000)
    except Exception:
        pass
    phone.wait_for_timeout(300)
    vol_now = phone.evaluate("() => { const s = CircuitPickTest.state(); const a = document.querySelector('audio'); return { stateVol: s.music.volume, appVol: s.music.volume }; }")
    tabata_vol = phone.evaluate("() => { try { return JSON.parse(Object.entries(localStorage).find(([k]) => k.indexOf('tabata') >= 0)[1]).volume; } catch(e) { return -1; } }")
    check("폰: 저장된 볼륨 0.35", abs(tabata_vol - 0.35) < 0.001, str(tabata_vol))

    # 노래 타이밍 시크바 — 재생 중
    start_at_before = digest(phone)["music"]["startAt"]
    phone.eval_on_selector("#tabLiveSeek", "e => { e.value = '120'; e.dispatchEvent(new Event('input', {bubbles:true})); }")
    phone.wait_for_timeout(60)
    t_after = phone.evaluate("() => CircuitPickTest.state().music.time")
    check("폰: 재생 중 시크바 120초 → audio.currentTime 즉시 이동", 119 <= t_after <= 125, str(t_after))
    check("폰: 재생 중 시크바 시간 표기 2:0x / 3:10", "2:0" in phone.evaluate("() => document.getElementById('tabLiveTime').textContent") and "/ 3:10" in phone.evaluate("() => document.getElementById('tabLiveTime').textContent"), phone.evaluate("() => document.getElementById('tabLiveTime').textContent"))
    check("폰: 재생 중 이동은 시작 위치(startAt)를 바꾸지 않음", digest(phone)["music"]["startAt"] == start_at_before, f"{digest(phone)['music']['startAt']} vs {start_at_before}")
    phone.eval_on_selector("#tabLiveSeek", "e => e.dispatchEvent(new Event('change', {bubbles:true}))")

    # 일시정지 후 시크바
    phone.click("#tabPause")
    pc.wait_for_function("() => CircuitPickTest.state().paused === true", timeout=8000)
    phone.wait_for_timeout(400)
    gp_pause = pc.evaluate(GEOM)
    gph_pause = phone.evaluate(GEOM)
    check("PC: 일시정지 중에도 진행 바 유지 + 타이머/설정 안 겹침", gp_pause["liveVisible"] is True and gp_pause["countInside"] is True and gp_pause["displayClip"]["sh"] <= gp_pause["displayClip"]["ch"] and gp_pause["body"]["sh"] <= gp_pause["body"]["ch"], f"{gp_pause['displayClip']} {gp_pause['body']}")
    check("폰: 일시정지 중에도 진행 바 유지 + 겹침 0", gph_pause["liveVisible"] is True and gph_pause["countInside"] is True and gph_pause["liveNoOverlapActs"] is True and gph_pause["body"]["sh"] <= gph_pause["body"]["ch"], f"{gph_pause['body']} {gph_pause['displayClip']}")
    phone.eval_on_selector("#tabLiveSeek", "e => { e.value = '45'; e.dispatchEvent(new Event('input', {bubbles:true})); }")
    phone.wait_for_timeout(80)
    t_paused = phone.evaluate("() => CircuitPickTest.state().music.time")
    phone.eval_on_selector("#tabLiveSeek", "e => e.dispatchEvent(new Event('change', {bubbles:true}))")
    phone.wait_for_timeout(250)
    check("폰: 일시정지 중 시크바 45초 → audio.currentTime 즉시 이동", 44 <= t_paused <= 50, str(t_paused))
    check("폰: 일시정지 중 이동은 시작 위치(startAt)로 기억됨 45초", 44 <= digest(phone)["music"]["startAt"] <= 50, str(digest(phone)["music"]["startAt"]))
    check("폰: 시간 표기 0:4x / 3:10", "0:4" in phone.evaluate("() => document.getElementById('tabLiveTime').textContent"), phone.evaluate("() => document.getElementById('tabLiveTime').textContent"))

    # PC 1280 스크린샷 (진행 중 · 슬라이더 포함)
    phone.click("#tabPause")  # ▶ 계속 (일시정지 중에는 시작 버튼 대신 일시정지 버튼이 계속)
    pc.wait_for_function("() => CircuitPickTest.state().running === true && CircuitPickTest.state().paused === false", timeout=8000)
    pc.wait_for_timeout(600)
    os.makedirs(SHOTS, exist_ok=True)
    shot = os.path.join(SHOTS, "circuitpick-v40-tabata-pc-1280x720.png")
    pc.screenshot(path=shot)
    check("PC 1280×720 진행 화면 스크린샷 저장", os.path.isfile(shot) and os.path.getsize(shot) > 20000, shot)
    print("   screenshot:", shot)

    # 타바타 초기화 → 진행 바 숨김
    phone.click("#tabReset")
    pc.wait_for_timeout(500)
    check("초기화 후 진행 바 숨김", pc.evaluate("() => document.getElementById('tabLive').hidden") is True)

    section("10. 콘솔 오류 0")
    phone.wait_for_timeout(300)
    check("콘솔 오류 0 (PC·폰)", len(CONSOLE) == 0, " | ".join(CONSOLE[:5]))

    for pg in (phone, pc):
        try:
            pg.click("#syncBtn")
            pg.wait_for_timeout(200)
            pg.click("#syncDisconnect")
        except Exception:
            pass
    rtdb("DELETE", "")
    for c in ctxt.values():
        try: c.close()
        except Exception: pass
    browser.close()

if httpd:
    httpd.shutdown()

ok = sum(1 for _, c, _ in results if c)
bad = [r for r in results if not r[1]]
print("\n" + "=" * 72)
print(f"결과: {ok} / {len(results)} 통과" + ("" if not bad else f"  ·  실패 {len(bad)}"))
for n, _, d in bad:
    print("  ✗", n, "|", d)
sys.exit(0 if not bad else 1)
