#!/usr/bin/env python3
"""
CIRCUIT PICK v39 (Patch 1.0.39) · 📡 2기기 실시간 연동 — 뒤로가기·모드·탭 1클릭 수정
================================================================================
PC(1280×800) + 폰(390×844) 두 컨텍스트를 같은 테스트 방(기본 9919)에 동시 연결해
  1) 버전: Patch 1.0.39 · sw circuitpick-v39 · ?v=39
  2) 폰이 모드 진입 → PC 따라옴(기록도 쌓임) → 폰 ‹ 뒤로가기 1클릭 = 즉시 홈·되돌려짐 없음·PC도 홈
  3) 따라온 쪽(PC)에서 ‹ 뒤로가기 1클릭 → 예전처럼 앱을 벗어나지 않고 홈으로 (1클릭)
  4) 모드 전환(서킷↔줄넘기) 양방향 모두 1클릭에 즉시 반영·유지
  5) 도구 탭 이동(주사위→뽑기→피구) 양방향 1클릭·유지 / 뒤로가기 홈
  6) ‹ 홈 버튼(brandHome) 1클릭 홈 / 타바타 진입·뒤로가기
  7) 예전엔 200ms 관용 때문에 되돌려지던 '살짝 옛 스냅샷'(홈 발행 60ms 전) 주입 → 화면 유지
  8) 뒤로가기 직후 다른 기기의 내용 스냅샷(updatedAt 는 더 새롭지만 navAt 은 옛것) 주입
     → 화면은 홈 유지, 내용(난이도)만 반영
  9) 카드 뽑기·뒤집기 양방향 연동 회귀 확인
 10) 콘솔 오류 0

실행:
  python3 tests/verify-v39-sync.py                  # 로컬 (127.0.0.1:8893)
  python3 tests/verify-v39-sync.py https://.../     # 라이브
"""
import functools, http.server, mimetypes, os, socketserver, sys, threading, time, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")

PORT = 8893
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9919"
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

def st(pg):
    return pg.evaluate("""() => {
      const s = window.CircuitPickTest ? CircuitPickTest.state() : null;
      if (!s) return null;
      const dch = document.querySelector('#diffs .diff.on');
      return { view: s.view, mode: s.mode, tool: s.tool, phase: s.phase,
               cards: (s.cards || []).map(c => c.id + (c.flipped ? '*' : '')),
               sync: s.sync, difficulty: dch ? dch.dataset.diff : '',
               h: history.state, url: location.href };
    }""")

def view_of(pg):
    s = st(pg)
    return s["view"] if s else "LEFT"

def room_snapshot(view, mode, sender, updatedAt, navAt=1, difficulty="all", cards=None, tool="dice"):
    return {
        "v": 1, "view": view, "mode": mode, "count": 4, "difficulty": difficulty,
        "cards": cards or [], "queue": [],
        "tabata": {"workout": 20, "rest": 10, "rounds": 8, "display": "group", "running": False,
                   "paused": False, "done": False, "elapsed": 0, "songId": "", "offset": 0},
        "dice": {"value": 0, "min": 1, "max": 6, "at": 0, "rolling": False},
        "tool": tool, "draw": {}, "dodge": {}, "names": {},
        "senderId": sender, "updatedAt": updatedAt, "seq": 1, "navAt": navAt
    }

def wait_view(pg, view, timeout=8000, extra=""):
    pg.wait_for_function(
        "(a) => window.CircuitPickTest && CircuitPickTest.state().view === a.v" + extra,
        arg={"v": view}, timeout=timeout)

with sync_playwright() as p:
    browser = p.chromium.launch()
    phones, pcs = [], []
    ctxt = {}

    def open_page(label, w, h):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook_console(pg, label)
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        ctxt[label] = ctx
        return pg

    section("0. 준비 — 테스트 방 초기화 · 버전 확인 · 2기기 연결")
    rtdb("DELETE", "")
    phone = open_page("phone", 390, 844)
    pc = open_page("pc", 1280, 800)

    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.39 배지", "Patch 1.0.39" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=39 (core·app)", any("core.js?v=39" in s for s in scripts) and any("app.js?v=39" in s for s in scripts), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v39", "circuitpick-v39" in swtxt)

    for pg, label in ((phone, "폰"), (pc, "PC")):
        pg.click("#syncBtn")
        pg.wait_for_timeout(250)
        pg.fill("#syncRoom", ROOM)
        pg.click("#syncConnect")
        pg.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
        if pg.is_visible("#syncModal.show"):
            pg.click("#syncClose")
            pg.wait_for_timeout(250)
        check(f"{label} {ROOM} 방 연결", st(pg)["sync"]["connected"] is True)

    s_phone, s_pc = st(phone), st(pc)
    check("두 기기 서로 다른 기기 번호(senderId)", s_phone["sync"]["senderId"] != s_pc["sync"]["senderId"],
          f"{s_phone['sync']['senderId']} vs {s_pc['sync']['senderId']}")
    check("두 기기 모두 홈에서 시작", s_phone["view"] == "home" and s_pc["view"] == "home",
          f"{s_phone['view']} / {s_pc['view']}")

    # ------------------------------------------------------------------
    section("1. 폰: 서킷 진입 → PC 따라옴 → 폰 뒤로가기 1클릭")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    check("폰: 버튼 누르자마자 play (즉시)", view_of(phone) == "play", view_of(phone))
    hp = st(phone)["h"]
    check("폰: history 에 play 기록(d=1)", hp.get("v") == "play" and hp.get("d") == 1, str(hp))
    wait_view(pc, "play")
    check("PC: 폰을 따라 play 로 따라옴", view_of(pc) == "play")
    hpc = st(pc)["h"]
    check("PC: 따라온 화면도 history 에 쌓임(v=play, d=1)", hpc.get("v") == "play" and hpc.get("d") == 1, str(hpc))
    phone.wait_for_timeout(600)
    check("폰·PC 600ms 뒤에도 play 유지", view_of(phone) == "play" and view_of(pc) == "play",
          f"{view_of(phone)} {view_of(pc)}")

    phone.click("#backBtn")
    check("폰: 뒤로가기 1클릭 → 즉시 home", view_of(phone) == "home", view_of(phone))
    phone.wait_for_timeout(120)
    check("폰: 120ms 뒤에도 home", view_of(phone) == "home", view_of(phone))
    hp = st(phone)["h"]
    check("폰: history 홈(d=0)으로 복귀", hp.get("v") == "home" and hp.get("d") == 0, str(hp))
    wait_view(pc, "home")
    check("PC: 폰이 홈으로 가면 PC도 홈", view_of(pc) == "home", view_of(pc))
    hpc = st(pc)["h"]
    check("PC: history 도 홈(d=0)", hpc.get("v") == "home" and hpc.get("d") == 0, str(hpc))
    phone.wait_for_timeout(900)
    check("폰·PC 900ms 뒤에도 홈 유지 (되돌려짐 없음)", view_of(phone) == "home" and view_of(pc) == "home",
          f"{view_of(phone)} {view_of(pc)}")

    # ------------------------------------------------------------------
    section("2. 따라온 쪽(PC)에서 ‹ 뒤로가기 1클릭 — 앱을 벗어나지 않고 홈으로")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    wait_view(pc, "play")
    hpc = st(pc)["h"]
    check("PC: 따라온 play 기록 있음(v=play, d≥1)", hpc.get("v") == "play" and hpc.get("d", 0) >= 1, str(hpc))
    url_before = BASE
    pc.click("#backBtn")
    check("PC: 뒤로가기 1클릭 → 즉시 home (앱 유지)", view_of(pc) == "home", view_of(pc))
    check("PC: 화면이 아니라 앱 그대로 (CircuitPickTest 존재·URL 유지)",
          st(pc) is not None and st(pc)["url"].startswith(url_before), (st(pc) or {}).get("url", "LEFT"))
    pc.wait_for_timeout(150)
    check("PC: 150ms 뒤에도 home", view_of(pc) == "home", view_of(pc))
    wait_view(phone, "home")
    check("폰: PC가 홈으로 가면 폰도 홈", view_of(phone) == "home", view_of(phone))
    pc.wait_for_timeout(800)
    check("PC·폰 800ms 뒤에도 홈 유지", view_of(pc) == "home" and view_of(phone) == "home",
          f"{view_of(pc)} {view_of(phone)}")

    # ------------------------------------------------------------------
    section("3. 모드 전환 (서킷↔줄넘기) 양방향 1클릭")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    wait_view(pc, "play")
    phone.click("#modeSwitch .mode-pill[data-mode='rope']")
    sp = st(phone)
    check("폰: 줄넘기 버튼 1클릭 → 즉시 rope", sp["mode"] == "rope" and sp["view"] == "play", str(sp.get("mode")))
    check("폰: history m 도 rope 로 갱신", sp["h"].get("m") == "rope", str(sp["h"]))
    pc.wait_for_function("() => CircuitPickTest.state().view === 'play' && CircuitPickTest.state().mode === 'rope'", timeout=8000)
    check("PC: 줄넘기로 따라옴", st(pc)["mode"] == "rope")
    phone.wait_for_timeout(800)
    check("폰·PC 800ms 뒤에도 rope 유지", st(phone)["mode"] == "rope" and st(pc)["mode"] == "rope",
          f"{st(phone)['mode']} {st(pc)['mode']}")
    pc.click("#modeSwitch .mode-pill[data-mode='circuit']")
    check("PC: 서킷 버튼 1클릭 → 즉시 circuit", st(pc)["mode"] == "circuit", st(pc)["mode"])
    phone.wait_for_function("() => CircuitPickTest.state().mode === 'circuit'", timeout=8000)
    check("폰: 서킷으로 따라옴", st(phone)["mode"] == "circuit")
    phone.wait_for_timeout(700)
    check("폰·PC 700ms 뒤에도 circuit 유지", st(phone)["mode"] == "circuit" and st(pc)["mode"] == "circuit")

    # ------------------------------------------------------------------
    section("4. 🧰 도구 탭 이동 (주사위→뽑기→피구) 양방향 + 뒤로가기")
    phone.click("#backBtn")
    wait_view(phone, "home")
    wait_view(pc, "home")
    phone.wait_for_timeout(250)
    phone.click("#hubCards .hub-card[data-mode='dice']")
    check("폰: 도구 진입 즉시 dice", view_of(phone) == "dice", view_of(phone))
    wait_view(pc, "dice")
    check("PC: 도구 화면 따라옴", view_of(pc) == "dice")
    phone.click("#toolsTabs .tool-tab[data-tool='draw']")
    check("폰: 뽑기 탭 1클릭 → 즉시 draw", st(phone)["tool"] == "draw", st(phone)["tool"])
    pc.wait_for_function("() => CircuitPickTest.state().view === 'dice' && CircuitPickTest.state().tool === 'draw'", timeout=8000)
    check("PC: 뽑기 탭 따라옴", st(pc)["tool"] == "draw", st(pc)["tool"])
    phone.wait_for_timeout(800)
    check("폰·PC 800ms 뒤에도 draw 유지", st(phone)["tool"] == "draw" and st(pc)["tool"] == "draw",
          f"{st(phone)['tool']} {st(pc)['tool']}")
    pc.click("#toolsTabs .tool-tab[data-tool='dodge']")
    check("PC: 피구 탭 1클릭 → 즉시 dodge", st(pc)["tool"] == "dodge", st(pc)["tool"])
    phone.wait_for_function("() => CircuitPickTest.state().tool === 'dodge'", timeout=8000)
    check("폰: 피구 탭 따라옴", st(phone)["tool"] == "dodge", st(phone)["tool"])
    phone.wait_for_timeout(700)
    check("폰·PC 700ms 뒤에도 dodge 유지", st(phone)["tool"] == "dodge" and st(pc)["tool"] == "dodge")
    phone.click("#backBtn")
    check("폰: 도구에서 뒤로가기 1클릭 → 즉시 home", view_of(phone) == "home", view_of(phone))
    wait_view(pc, "home")
    check("PC: 홈으로 따라옴", view_of(pc) == "home")
    phone.wait_for_timeout(800)
    check("폰·PC 800ms 뒤에도 홈 유지", view_of(phone) == "home" and view_of(pc) == "home")

    # ------------------------------------------------------------------
    section("5. ‹ 홈 버튼(brandHome) · 타바타 진입/뒤로가기")
    phone.click("#hubCards .hub-card[data-mode='tabata']")
    check("폰: 타바타 진입 즉시 tabata", view_of(phone) == "tabata", view_of(phone))
    wait_view(pc, "tabata")
    check("PC: 타바타 따라옴", view_of(pc) == "tabata")
    phone.click("#brandHome")
    check("폰: ‹ 홈(brandHome) 1클릭 → 즉시 home", view_of(phone) == "home", view_of(phone))
    wait_view(pc, "home")
    check("PC: 홈으로 따라옴", view_of(pc) == "home")
    phone.wait_for_timeout(800)
    check("폰·PC 800ms 뒤에도 홈 유지 (타바타로 되돌아감 없음)",
          view_of(phone) == "home" and view_of(pc) == "home", f"{view_of(phone)} {view_of(pc)}")

    # ------------------------------------------------------------------
    section("6. 카드 뽑기·뒤집기 양방향 연동 회귀")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    wait_view(pc, "play")
    phone.wait_for_timeout(300)
    phone.click("#startBtn")
    phone.wait_for_function("() => { const g = document.querySelector('#grid'); return g && g.dataset.phase === 'dealt'; }", timeout=12000)
    phone.wait_for_timeout(300)
    pc.wait_for_function("() => { const g = document.querySelector('#grid'); return g && g.dataset.phase === 'dealt' && CircuitPickTest.state().cards.length > 0; }", timeout=12000)
    check("폰이 뽑은 카드가 PC에도 (개수 동일)", len(st(phone)["cards"]) == len(st(pc)["cards"]) and len(st(phone)["cards"]) > 0,
          f"{st(phone)['cards']} / {st(pc)['cards']}")
    phone.click(".card[data-i='0']")
    phone.wait_for_timeout(200)
    pc.wait_for_function("() => CircuitPickTest.state().cards.some(c => c.flipped)", timeout=8000)
    check("폰이 뒤집은 카드가 PC에도 뒤집힘", st(pc)["cards"][0].endswith("*"), str(st(pc)["cards"]))
    phone.wait_for_timeout(400)
    check("카드 뒤집힘 뒤에도 둘 다 play 유지", view_of(phone) == "play" and view_of(pc) == "play")
    phone.click("#backBtn")
    check("폰: 카드 화면에서 뒤로가기 1클릭 → 즉시 home", view_of(phone) == "home", view_of(phone))
    wait_view(pc, "home")
    check("PC: 홈으로 따라옴", view_of(pc) == "home")

    # ------------------------------------------------------------------
    section("7. 살짝 옛 스냅샷(200ms 관용) 주입 — 예전엔 화면이 되돌려짐")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    wait_view(pc, "play")
    phone.wait_for_timeout(300)
    phone.click("#backBtn")
    check("폰: 뒤로가기 → 즉시 home", view_of(phone) == "home")
    # 폰의 홈 발행이 방에 올라갈 때까지 기다려 T_home 확보
    phone_sender = st(phone)["sync"]["senderId"]
    t_home = None
    for _ in range(60):
        cur = rtdb("GET", "/state") or {}
        if cur.get("senderId") == phone_sender and cur.get("view") == "home":
            t_home = cur.get("updatedAt")
            break
        phone.wait_for_timeout(100)
    check("폰의 홈 스냅샷이 방에 올라감", isinstance(t_home, int), str(t_home))
    wait_view(pc, "home")
    # 60ms 이전에 만들어졌지만 PC/폰의 마지막 반영 시각(T_home)과 200ms 안쪽 → 옛 코드는 적용했음
    stale_ts = int(t_home or (time.time() * 1000)) - 60
    rtdb("PUT", "/state", room_snapshot("play", "rope", "stale-tolerance", stale_ts, navAt=stale_ts))
    phone.wait_for_timeout(700)
    check("폰: 200ms 안쪽 옛 스냅샷에 되돌려지지 않고 홈 유지", view_of(phone) == "home", view_of(phone))
    check("PC: 옛 스냅샷에 되돌려지지 않고 홈 유지", view_of(pc) == "home", view_of(pc))

    # ------------------------------------------------------------------
    section("8. 뒤로가기 직후 '더 새롭지만 navAt 은 옛것'인 내용 스냅샷 주입 (navAt 보호)")
    phone.click("#hubCards .hub-card[data-mode='circuit']")
    wait_view(pc, "play")
    phone.wait_for_timeout(400)
    phone.click("#backBtn")
    check("폰: 뒤로가기 → 즉시 home", view_of(phone) == "home")
    phone_sender = st(phone)["sync"]["senderId"]
    t_back = None
    for _ in range(60):
        cur = rtdb("GET", "/state") or {}
        if cur.get("senderId") == phone_sender and cur.get("view") == "home":
            t_back = cur.get("updatedAt")
            break
        phone.wait_for_timeout(100)
    check("폰의 홈 스냅샷이 방에 올라감", isinstance(t_back, int), str(t_back))
    stale_nav = 1  # 아주 옛 내비게이션
    # updatedAt 은 홈 발행보다 50ms 더 새롭지만(그래서 전체 스냅샷으로는 채택) navAt 은 옛것
    rtdb("PUT", "/state", room_snapshot("play", "rope", "race-content", int(t_back) + 50, navAt=stale_nav, difficulty="advanced"))
    phone.wait_for_timeout(900)
    sp = st(phone)
    check("폰: 더 새로운 내용 스냅샷에도 홈 유지 (navAt 보호)", view_of(phone) == "home", view_of(phone))
    check("폰: 내용(난이도 advanced)은 반영", sp["difficulty"] == "advanced", sp["difficulty"])
    check("PC: 화면은 홈 유지", view_of(pc) == "home", view_of(pc))
    phone.wait_for_timeout(600)
    check("폰·PC 600ms 뒤에도 홈 유지", view_of(phone) == "home" and view_of(pc) == "home",
          f"{view_of(phone)} {view_of(pc)}")

    # ------------------------------------------------------------------
    section("9. 콘솔 오류 0")
    phone.wait_for_timeout(300)
    check("콘솔 오류 0 (PC·폰)", len(CONSOLE) == 0, " | ".join(CONSOLE[:4]))

    # 정리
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
