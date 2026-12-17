#!/usr/bin/env python3
"""
CIRCUIT PICK v46 (Patch 1.0.46) · 📱 폰 화면이 숨겨져도(홈·카메라) PC 타바타가 계속 흐르게
================================================================================
폰(390×844) + PC(1280×800) 두 컨텍스트를 같은 테스트 방(기본 9945 · 0000/0126 금지)에
동시 연결해, 폰 화면이 숨겨지는 순간 교실 PC/TV 가 멈추던 문제를 실제 경로로 확인합니다.

  1) 버전: Patch 1.0.46 · sw circuitpick-v46 · ?v=46
  2) 두 기기 연결 → 폰에서 타바타 시작 → PC 따라 시작(running)
  3) 폰이 숨음(document.hidden) → PC 는 계속 흐름 (running·!paused·남은 시간 감소)
     · 방(Firebase)에 일시정지가 올라가지 않음 (running·!paused·updatedAt 그대로)
     · 폰 자신도 paused 로 바뀌지 않음 (폰 소리만 잠깐 멈춤)
  4) 폰이 돌아옴 → 폰 화면이 PC 와 같은 시점(구간·남은 시간)으로 따라잡고 다시 흐름
     · 돌아온 폰이 옛 elapsed 로 방을 덮어쓰지 않음
  5) 화면이 보이는 상태의 일시정지는 예전 그대로 (PC ⏸ → 폰도 멈춤)
  6) pagehide(다른 앱으로 이동·앱 닫기)로도 PC 가 멈추지 않음 · 폰 페이지를 닫아도 PC 계속
  7) 단독(연동 없음)에서는 숨기면 예전처럼 그 기기 타바타가 일시정지
  8) 서킷 30초 타이머도 연동 중에는 숨겨도 멈추지 않고, 돌아오면 벽시계로 따라잡음
  9) 콘솔 오류 0

실행:
  python3 tests/verify-v46-hidden-sync.py                  # 로컬 (127.0.0.1:8896)
  python3 tests/verify-v46-hidden-sync.py https://.../     # 라이브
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

PORT = 8896
LIVE = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else ""
BASE = LIVE if LIVE else f"http://127.0.0.1:{PORT}/"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9945"
if ROOM in ("0000", "0126"):
    print("0000·0126 방은 쓰지 않습니다.")
    sys.exit(2)
RTDB = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/dojangs/cp_" + ROOM + "/state"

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
      return { view: s.view, phase: s.phase, elapsed: s.elapsed, total: s.total,
               running: s.running, paused: s.paused, done: s.done, count: s.count, round: s.round,
               cards: (s.cards || []).length,
               music: s.music, spoken: s.spoken, sync: s.sync, vis: s.vis, timer: s.timer,
               wordTimerStatus: s.wordTimerStatus };
    }""")


# 폰이 홈으로 나가는 상황을 그대로 재현: document.hidden 을 바꾸고 visibilitychange 를 실제로 던짐
SET_HIDDEN = """(h) => {
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => h });
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => h ? 'hidden' : 'visible' });
  document.dispatchEvent(new Event('visibilitychange'));
  return { hidden: document.hidden, syncedHidden: CircuitPickTest.state().vis.syncedHidden };
}"""


def set_hidden(pg, hidden):
    return pg.evaluate(SET_HIDDEN, hidden)


def room_tabata():
    snap = rtdb("GET") or {}
    return snap.get("tabata") or {}, snap.get("updatedAt") or 0

with sync_playwright() as p:
    browser = p.chromium.launch()

    def open_page(label, w, h):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook_console(pg, label)
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        return pg, ctx

    section("0. 준비 — 테스트 방 초기화 · 버전 확인 · 2기기 연결")
    rtdb("DELETE", "")
    phone, phone_ctx = open_page("phone", 390, 844)
    pc, pc_ctx = open_page("pc", 1280, 800)

    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.46 배지", "Patch 1.0.46" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=46 (core·app)",
          any("core.js?v=46" in s for s in scripts) and any("app.js?v=46" in s for s in scripts), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v46", "circuitpick-v46" in swtxt)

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

    check("두 기기 서로 다른 기기 번호(senderId)",
          st(phone)["sync"]["senderId"] != st(pc)["sync"]["senderId"],
          f"{st(phone)['sync']['senderId']} vs {st(pc)['sync']['senderId']}")

    # ------------------------------------------------------------------
    section("1. 폰: 타바타 진입 · 운동 10초 / 휴식 10초 / 2라운드 · 시작 → PC 따라 시작")
    phone.click("#hubCards .hub-card[data-mode='tabata']")
    phone.wait_for_timeout(300)
    for _ in range(2):
        phone.click("#tabWorkMinus")          # 20 → 10
    check("폰: 운동 10초", phone.inner_text("#tabWorkVal") == "10초", phone.inner_text("#tabWorkVal"))
    check("폰: 휴식 10초", phone.inner_text("#tabRestVal") == "10초", phone.inner_text("#tabRestVal"))
    for _ in range(6):
        phone.click("#tabRoundsMinus")         # 8 → 2
    check("폰: 2라운드", phone.inner_text("#tabRoundsVal") == "2R", phone.inner_text("#tabRoundsVal"))

    phone.click("#tabStart")
    phone.wait_for_timeout(500)
    pc.wait_for_function("() => CircuitPickTest.state().running === true", timeout=10000)
    pc.wait_for_timeout(300)
    s_phone, s_pc = st(phone), st(pc)
    check("폰·PC 모두 running · paused 아님", s_phone["running"] and s_pc["running"]
          and not s_phone["paused"] and not s_pc["paused"],
          f"phone {s_phone['running']}/{s_phone['paused']} pc {s_pc['running']}/{s_pc['paused']}")
    total = s_phone["total"]
    check("총 길이 = 6초 준비 + (10+10) + 10 = 36초", abs((total or 0) - 36) < 0.01, str(total))

    # 폰 화면이 실제로 흐르고 있는지 (숨기 전 기준)
    phone.wait_for_function("() => CircuitPickTest.state().elapsed > 7", timeout=15000)
    e0 = st(phone)["elapsed"]
    check("숨기기 전 폰 경과 > 7초", e0 > 7, str(e0))

    # ------------------------------------------------------------------
    section("2. 📱 폰이 홈으로 나감 (document.hidden) — PC 는 계속 흐른다")
    tab_before, upd_before = room_tabata()
    check("숨기기 전 방 상태 running", tab_before.get("running") is True and tab_before.get("paused") is False,
          str(tab_before.get("running")) + "/" + str(tab_before.get("paused")))
    check("방 스냅샷 시각 있음 (updatedAt)", (upd_before or 0) > 0, str(upd_before))
    h = set_hidden(phone, True)
    check("폰: 숨음 · 연동 중 숨은 상태 표시", h["hidden"] is True and h["syncedHidden"] is True, str(h))

    # 운동(6~16초) → 휴식(16~26초) 경계를 지나며 숨는다: 돌아오면 폰도 휴식 구간이어야 함
    pc_e1 = st(pc)["elapsed"]
    phone.wait_for_timeout(11000)
    s_hidden_phone, s_run_pc = st(phone), st(pc)
    pc_e2 = s_run_pc["elapsed"]
    check("PC: 숨은 동안 계속 흐름 (남은 시간 감소)", pc_e2 - pc_e1 >= 10.0,
          f"{pc_e1:.2f} → {pc_e2:.2f}")
    check("PC: 숨은 동안 운동→휴식 경계를 지나 휴식 구간", s_run_pc["phase"] == "rest",
          str(s_run_pc["phase"]) + f" ({pc_e2:.1f}s)")
    check("PC: 휴식 시작 구령은 PC 가 받았음 (Rest!)", "Rest!" in (s_run_pc["spoken"] or []),
          str(s_run_pc["spoken"]))
    check("PC: running 유지 · paused 아님", s_run_pc["running"] is True and s_run_pc["paused"] is False,
          f"{s_run_pc['running']}/{s_run_pc['paused']}")
    check("폰: 스스로 paused 로 바뀌지 않음", s_hidden_phone["paused"] is False and s_hidden_phone["running"] is True,
          f"{s_hidden_phone['running']}/{s_hidden_phone['paused']}")
    check("폰: 숨은 동안 무음 (이 기기 소리만 멈춤)", s_hidden_phone["music"]["playing"] is False,
          str(s_hidden_phone["music"].get("playing")))

    tab_hidden, upd_hidden = room_tabata()
    check("방(Firebase): 일시정지가 올라가지 않음 (running·!paused)",
          tab_hidden.get("running") is True and tab_hidden.get("paused") is False,
          str(tab_hidden.get("running")) + "/" + str(tab_hidden.get("paused")))
    check("방(Firebase): 숨은 동안 새 스냅샷 발행 없음 (updatedAt 그대로)",
          abs((upd_hidden or 0) - (upd_before or 0)) < 1, f"{upd_before} → {upd_hidden}")

    # ------------------------------------------------------------------
    section("3. 📱 폰이 교무실로 돌아옴 — PC 시점으로 따라잡고 다시 흐른다")
    set_hidden(phone, False)
    phone.wait_for_timeout(500)
    s_back, s_pc2 = st(phone), st(pc)
    check("폰: 돌아오자 running · paused 아님", s_back["running"] is True and s_back["paused"] is False,
          f"{s_back['running']}/{s_back['paused']}")
    check("폰: PC 와 같은 구간(phase·count)",
          (s_back["phase"], s_back["count"]) == (s_pc2["phase"], s_pc2["count"]),
          f"폰 {s_back['phase']}/{s_back['count']} · PC {s_pc2['phase']}/{s_pc2['count']}")
    check("폰: PC 와 같은 시점 (경과 차 1.5초 이내)",
          abs((s_back["elapsed"] or 0) - (s_pc2["elapsed"] or 0)) <= 1.5,
          f"폰 {s_back['elapsed']:.2f} · PC {s_pc2['elapsed']:.2f}")
    e_a = s_back["elapsed"]
    phone.wait_for_timeout(900)
    s_back2 = st(phone)
    check("폰: 돌아온 뒤 다시 흐름 (경과 증가)", s_back2["elapsed"] - e_a >= 0.7,
          f"{e_a:.2f} → {s_back2['elapsed']:.2f}")
    check("폰: 숨은 동안 지나간 구령을 다시 울리지 않음 (Rest! 미재생)",
          "Rest!" not in (s_back["spoken"] or []), str(s_back["spoken"]))

    tab_after, upd_after = room_tabata()
    check("방(Firebase): 돌아온 폰이 옛 elapsed 로 덮어쓰지 않음 (여전히 running·!paused)",
          tab_after.get("running") is True and tab_after.get("paused") is False,
          str(tab_after.get("running")) + "/" + str(tab_after.get("paused")))
    check("방(Firebase): 돌아오면서 새 스냅샷을 발행하지 않음 (updatedAt 그대로)",
          abs((upd_after or 0) - (upd_before or 0)) < 1, f"{upd_before} → {upd_after}")
    # 방의 elapsed 는 '보낸 순간' 값이라, 지금 시각만큼 더해 방이 폰보다 뒤에 있지 않은지 본다
    room_pos = (tab_after.get("elapsed") or 0) + max(0.0, (time.time() * 1000 - (upd_after or 0)) / 1000)
    check("방 시점 ≥ 돌아온 폰 시점 (폰이 뒤로 당기지 않음)",
          room_pos + 1.5 >= (s_back2["elapsed"] or 0),
          f"방 {room_pos:.2f} · 폰 {s_back2['elapsed']:.2f}")

    # ------------------------------------------------------------------
    section("4. 화면이 보이는 상태의 일시정지는 예전 그대로 (PC ⏸ → 폰도 멈춤)")
    if st(pc)["running"] and not st(pc)["paused"]:
        pc.click("#tabPause")
        phone.wait_for_function("() => CircuitPickTest.state().paused === true", timeout=8000)
        s_p, s_pp = st(phone), st(pc)
        check("PC ⏸ → 폰도 paused", s_p["paused"] is True and s_pp["paused"] is True,
              f"폰 {s_p['paused']} · PC {s_pp['paused']}")
        e_p = s_p["elapsed"]
        phone.wait_for_timeout(600)
        check("일시정지 중에는 경과가 멈춤", abs(st(phone)["elapsed"] - e_p) < 0.15,
              f"{e_p:.2f} → {st(phone)['elapsed']:.2f}")
        pc.click("#tabPause")
        phone.wait_for_function("() => CircuitPickTest.state().paused === false", timeout=8000)
        check("PC ▶ → 폰도 다시 진행", st(phone)["paused"] is False and st(phone)["running"] is True)
    else:
        check("타바타가 이미 끝나 다시 시작", True, "")
        phone.click("#tabReset")
        phone.wait_for_timeout(300)
        phone.click("#tabStart")
        phone.wait_for_timeout(600)
        pc.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
        pc.click("#tabPause")
        phone.wait_for_function("() => CircuitPickTest.state().paused === true", timeout=8000)
        check("PC ⏸ → 폰도 paused", st(phone)["paused"] is True and st(pc)["paused"] is True)
        pc.click("#tabPause")
        phone.wait_for_function("() => CircuitPickTest.state().paused === false", timeout=8000)
        check("PC ▶ → 폰도 다시 진행", st(phone)["paused"] is False)

    # ------------------------------------------------------------------
    section("5. pagehide (다른 앱으로 이동) · 폰 페이지 닫기 — PC 는 계속 흐른다")
    if not (st(pc)["running"] and not st(pc)["paused"]):
        phone.click("#tabReset")
        phone.wait_for_timeout(250)
        phone.click("#tabStart")
        phone.wait_for_timeout(600)
        pc.wait_for_function("() => CircuitPickTest.state().running === true", timeout=8000)
    phone.evaluate("""() => {
      document.dispatchEvent(new Event('pagehide'));
      window.dispatchEvent(new PageTransitionEvent('pagehide', { persisted: true }));
    }""")
    pc_e3 = st(pc)["elapsed"]
    phone.wait_for_timeout(1500)
    s_ph = st(pc)
    check("pagehide 뒤에도 PC 계속 흐름", s_ph["elapsed"] - pc_e3 >= 1.2 and s_ph["running"] is True,
          f"{pc_e3:.2f} → {s_ph['elapsed']:.2f}")
    tab_ph, _ = room_tabata()
    check("pagehide 로 일시정지가 올라가지 않음", tab_ph.get("paused") is False and tab_ph.get("running") is True,
          str(tab_ph.get("running")) + "/" + str(tab_ph.get("paused")))

    phone_ctx.close()          # 폰 앱을 실제로 닫음
    pc_e4 = st(pc)["elapsed"]
    pc.wait_for_timeout(2000)
    s_closed = st(pc)
    check("폰 페이지를 닫아도 PC 계속 흐름", s_closed["elapsed"] - pc_e4 >= 1.7 and s_closed["running"] is True,
          f"{pc_e4:.2f} → {s_closed['elapsed']:.2f}")
    tab_cl, _ = room_tabata()
    check("폰을 닫아도 방 상태 running 유지", tab_cl.get("running") is True and tab_cl.get("paused") is False,
          str(tab_cl.get("running")) + "/" + str(tab_cl.get("paused")))

    # ------------------------------------------------------------------
    section("6. 단독(연동 없음)에서는 숨기면 예전처럼 그 기기 타바타가 일시정지")
    solo, solo_ctx = open_page("solo", 390, 844)
    check("단독 기기: 연동 안 됨", st(solo)["sync"]["connected"] is False)
    solo.click("#hubCards .hub-card[data-mode='tabata']")
    solo.wait_for_timeout(300)
    solo.click("#tabStart")
    solo.wait_for_timeout(800)
    s_solo = st(solo)
    check("단독: 타바타 시작", s_solo["running"] is True and s_solo["paused"] is False,
          f"{s_solo['running']}/{s_solo['paused']}")
    solo_wave = set_hidden(solo, True)
    solo.wait_for_timeout(350)
    s_solo_h = st(solo)
    check("단독: 숨기면 일시정지 (예전 그대로)", s_solo_h["running"] is True and s_solo_h["paused"] is True,
          f"{s_solo_h['running']}/{s_solo_h['paused']}")
    e_hold = s_solo_h["elapsed"]
    solo.wait_for_timeout(600)
    check("단독: 숨은 동안 경과 멈춤", abs(st(solo)["elapsed"] - e_hold) < 0.15,
          f"{e_hold:.2f} → {st(solo)['elapsed']:.2f}")
    set_hidden(solo, False)
    solo.wait_for_timeout(300)
    s_solo_v = st(solo)
    check("단독: 돌아와도 일시정지 유지 (자동 재시작 없음)",
          s_solo_v["paused"] is True and s_solo_v["running"] is True,
          f"{s_solo_v['running']}/{s_solo_v['paused']}")
    solo_ctx.close()

    # ------------------------------------------------------------------
    section("7. 서킷 30초 타이머 — 연동 중 숨겨도 멈추지 않고 돌아오면 따라잡음")
    phone2, phone2_ctx = open_page("phone2", 390, 844)
    phone2.click("#syncBtn")
    phone2.wait_for_timeout(250)
    phone2.fill("#syncRoom", ROOM)
    phone2.click("#syncConnect")
    phone2.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
    if phone2.is_visible("#syncModal.show"):
        phone2.click("#syncClose")
        phone2.wait_for_timeout(250)
    phone2.evaluate("() => { if (CircuitPickTest.state().view !== 'home') { document.querySelector('#brandHome').click(); } }")
    phone2.wait_for_timeout(400)
    phone2.click("#hubCards .hub-card[data-mode='circuit']")
    phone2.wait_for_timeout(200)
    phone2.click("#startBtn")
    phone2.wait_for_function("() => CircuitPickTest.state().cards.length === 4", timeout=15000)
    phone2.wait_for_timeout(200)
    phone2.click("#timerBtn")
    phone2.wait_for_timeout(400)
    s_t = st(phone2)
    check("서킷: 30초 타이머 시작", s_t["timer"]["running"] is True and s_t["timer"]["paused"] is False,
          str(s_t["timer"]))
    set_hidden(phone2, True)
    phone2.wait_for_timeout(1500)
    s_th = st(phone2)
    check("서킷: 숨겨도 타이머 running 유지 · 멈추지 않음",
          s_th["timer"]["running"] is True and s_th["timer"]["paused"] is False and s_th["vis"]["syncedHidden"] is True,
          str(s_th["timer"]))
    set_hidden(phone2, False)
    phone2.wait_for_timeout(400)
    s_tb = st(phone2)
    left1 = s_tb["timer"]["leftMs"]
    phone2.wait_for_timeout(900)
    left2 = st(phone2)["timer"]["leftMs"]
    check("서킷: 돌아오면 타이머가 다시 흐름 (남은 시간 감소)",
          s_tb["timer"]["running"] and left2 < left1 - 500, f"{left1} → {left2}")
    check("서킷: 타이머 바 표시 유지", s_tb["timer"]["bar"] is True, str(s_tb["timer"]["bar"]))
    phone2.click("#tbStop")
    phone2_ctx.close()

    section("8. 콘솔 오류")
    check("콘솔 오류 0", not CONSOLE, str(CONSOLE[:5]))

    pc_ctx.close()
    browser.close()

if httpd:
    httpd.shutdown()

print("\n--- 최종 ---")
passed = sum(1 for _, ok, _ in results if ok)
print(f"검증 {passed} / {len(results)} 통과")
for n, ok, d in results:
    if not ok:
        print("  ✗", n, "|", d)
sys.exit(0 if passed == len(results) else 1)
