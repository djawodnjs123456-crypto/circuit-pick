#!/usr/bin/env python3
"""
CIRCUIT PICK v44 (Patch 1.0.44) · 🛡️ 방의 시트 덮어쓰기 방지 — 새 기기가 시트를 지우지 않는다
================================================================================
새 PC·브라우저(기본 1시트)가 같은 방에 들어와도 사용자가 만든 시트(예: 8시부)가 사라지지 않는지
폰 + 새 PC 두 컨텍스트를 테스트 방(기본 9944, 0000 은 절대 건드리지 않음)에 동시 연결해 확인합니다.
  0) 버전: Patch 1.0.44 · sw circuitpick-v44 · ?v=44 · 0000 방 지문(변경 없음) 기록
  1) 폰: 뽑기 시트 3장(기본 + 8시부 + 9시부) · 8시부에 한 칸 뽑기 → 방에 3장
  2) 새 PC(A, 저장값 없는 첫 실행) 연결 → 폰의 3장을 그대로 받아옴 (기본 뽑기 끼어들지 않음)
  3) PC(A)가 화면 전환·도구 탭으로 상태를 올려도 폰의 시트 3장 그대로
  4) '새 기기의 기본 한 장' 스냅샷을 방에 직접 올려도(원래 버그 상황) 시트가 지워지지 않고,
     쓰던 폰이 방을 다시 채웁니다(heal)
  5) 폰에서 시트 삭제 → PC(A)·방에서도 그 시트만 사라짐
  6) 새 컨텍스트 PC(B) 연결 → 지운 시트가 되살아나지 않음 (2장만)
  7) ⚡ 초능력 피구: 폰이 만든 팀 시트(1반)·뽑은 손패가 새 PC에 그대로 · 기본 두 팀 스냅샷에도 안 지워짐
  8) 콘솔 오류 0 · 0000 방 지문 그대로 · 테스트 방 정리

실행:
  python3 tests/verify-v44-sheet-merge.py                  # 로컬 (127.0.0.1:8894)
  python3 tests/verify-v44-sheet-merge.py https://.../     # 라이브
"""
import functools, hashlib, http.server, json, mimetypes, os, socketserver, sys, threading, time, urllib.request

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
ROOM = sys.argv[2] if len(sys.argv) > 2 else "9944"
if ROOM in ("0000", "0126"):
    print("0000·0126 방은 쓰지 않습니다.")
    sys.exit(2)
DB = "https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/dojangs/"
RTDB = DB + "cp_" + ROOM
ROOM_MAIN = DB + "cp_0000"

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
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def rtdb(url, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url + ".json", data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read().decode()
        date = r.headers.get("Date")
    return (json.loads(raw) if raw and raw != "null" else None), date


def server_ms():
    """RTDB 서버 시각(ms) — 스냅샷 updatedAt 을 맞추는 데 씁니다"""
    import email.utils
    _, date = rtdb(RTDB)
    return int(email.utils.parsedate_to_datetime(date).timestamp() * 1000)


def room_state():
    st, _ = rtdb(RTDB + "/state")
    return st


def room_draw_titles():
    st = room_state() or {}
    return [s.get("title", "") for s in ((st.get("draw") or {}).get("sheets") or [])]


def room_dodge_titles():
    st = room_state() or {}
    return [s.get("title", "") for s in ((st.get("dodge") or {}).get("sheets") or [])]


def fingerprint(node):
    raw, _ = rtdb(node.lower().replace("https://chaoreum-default-rtdb.asia-southeast1.firebasedatabase.app/", ""))
    return hashlib.sha1(json.dumps(raw, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


CONSOLE = []


def hook_console(pg, label):
    def on_msg(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(f"{label}: {m.text}")
    pg.on("console", on_msg)
    pg.on("pageerror", lambda e: CONSOLE.append(f"{label}: pageerror: {e}"))


def st(pg):
    return pg.evaluate("() => (window.CircuitPickTest ? CircuitPickTest.state() : null)")


def draw_sheets(pg):
    return [s["title"] for s in pg.evaluate("() => CircuitPickTest.state().draw.sheetStore")]


def draw_ids(pg):
    return {s["title"]: s["id"] for s in pg.evaluate("() => CircuitPickTest.state().draw.sheetStore")}


def dodge_sheets(pg):
    return [s["title"] for s in pg.evaluate("() => CircuitPickTest.state().dodge.sheetStore")]


def wait_draw(pg, want, timeout=8000):
    try:
        pg.wait_for_function(
            "(w) => JSON.stringify(CircuitPickTest.state().draw.sheetStore.map(s => s.title)) === JSON.stringify(w)",
            arg=want, timeout=timeout)
        return True
    except Exception:
        return False


def wait_dodge(pg, want, timeout=8000):
    try:
        pg.wait_for_function(
            "(w) => JSON.stringify(CircuitPickTest.state().dodge.sheetStore.map(s => s.title)) === JSON.stringify(w)",
            arg=want, timeout=timeout)
        return True
    except Exception:
        return False


def close_draw_cfg(pg):
    """뽑기 ⚙️ 설정 창이 열려 있으면 닫습니다 (다른 탭을 누를 수 있게)"""
    try:
        if pg.evaluate("() => !!document.querySelector('#drawCfgModal.show')"):
            pg.click("#drawCfgBack")
            pg.wait_for_timeout(250)
    except Exception:
        pass


def open_tool(pg, tool):
    close_draw_cfg(pg)
    if st(pg)["view"] != "dice":
        if st(pg)["view"] != "home":
            pg.click("#backBtn")
        pg.wait_for_timeout(200)
        pg.click("#hubCards .hub-card[data-mode='dice']")
        pg.wait_for_timeout(200)
    pg.click(f"#toolsTabs .tool-tab[data-tool='{tool}']")
    pg.wait_for_timeout(250)


with sync_playwright() as p:
    browser = p.chromium.launch()

    def open_page(label, w, h):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        hook_console(pg, label)
        pg.goto(BASE, wait_until="load")
        pg.wait_for_function("() => window.CircuitPickTest", timeout=30000)
        return pg

    section("0. 준비 — 테스트 방 초기화 · 버전 · 0000 방 지문 기록")
    rtdb(RTDB, "DELETE")
    try:
        fp_main_before = fingerprint(ROOM_MAIN + "/state")
    except Exception as e:
        fp_main_before = "읽기실패:" + str(e)
    check("0000 방 지문 기록 (검증 끝에 그대로인지 비교)", isinstance(fp_main_before, str), fp_main_before)

    phone = open_page("phone", 390, 844)
    tag = phone.evaluate("() => (document.querySelector('#patchRefresh') || {}).textContent || ''")
    check("Patch 1.0.44 배지", "Patch 1.0.44" in tag, tag)
    scripts = phone.evaluate("() => [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'))")
    check("스크립트 ?v=44 (core·app)", any("core.js?v=44" in s for s in scripts) and any("app.js?v=44" in s for s in scripts), str(scripts))
    swtxt = phone.evaluate("() => fetch('sw.js').then(r => r.text())")
    check("sw.js circuitpick-v44", "circuitpick-v44" in swtxt)

    phone.click("#syncBtn")
    phone.wait_for_timeout(250)
    phone.fill("#syncRoom", ROOM)
    phone.click("#syncConnect")
    phone.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
    if phone.is_visible("#syncModal.show"):
        phone.click("#syncClose")
        phone.wait_for_timeout(200)
    check(f"폰 {ROOM} 방 연결", st(phone)["sync"]["connected"] is True)

    # ------------------------------------------------------------------
    section("1. 폰: 뽑기 시트 3장 (기본 · 8시부 · 9시부) + 8시부에 한 칸 뽑기")
    open_tool(phone, "draw")
    check("폰: 처음엔 기본 한 장", draw_sheets(phone) == ["기본 뽑기"], draw_sheets(phone))

    for title in ("8시부", "9시부"):
        phone.click("#drawSheets .draw-sheet.add")
        phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
        phone.wait_for_timeout(150)
        phone.fill("#drawSheetTitle", title)
        phone.press("#drawSheetTitle", "Tab")
        phone.wait_for_timeout(250)
        phone.click("#drawCfgBack")
        phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === false", timeout=5000)
        phone.wait_for_timeout(200)
    check("폰: 시트 3장 (기본 · 8시부 · 9시부)", draw_sheets(phone) == ["기본 뽑기", "8시부", "9시부"], draw_sheets(phone))

    ids = draw_ids(phone)
    phone.click(f"#drawSheets .draw-sheet[data-sheet='{ids['8시부']}']")
    phone.wait_for_timeout(300)
    phone.fill("#drawPickNo", "1")
    phone.click("#drawPickBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.overlay.shown", timeout=6000)
    phone.click("#drawOvOk")
    phone.wait_for_timeout(400)
    opened = phone.evaluate("() => CircuitPickTest.state().draw.opened")
    check("폰: 8시부에 한 칸 뽑힘", opened == [1], str(opened))
    phone.wait_for_timeout(600)
    check("방(RTDB)에 폰의 시트 3장", room_draw_titles() == ["기본 뽑기", "8시부", "9시부"], str(room_draw_titles()))

    # ------------------------------------------------------------------
    section("2. 새 PC(A) — 저장값 없는 첫 실행으로 연결 → 폰의 시트 3장을 그대로 받아옴")
    pcA = open_page("pcA", 1280, 800)
    check("PC(A): 처음엔 기본 한 장(저장값 없음)", draw_sheets(pcA) == ["기본 뽑기"], draw_sheets(pcA))
    pcA.click("#syncBtn")
    pcA.wait_for_timeout(250)
    pcA.fill("#syncRoom", ROOM)
    pcA.click("#syncConnect")
    pcA.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
    if pcA.is_visible("#syncModal.show"):
        pcA.click("#syncClose")
        pcA.wait_for_timeout(200)
    check("PC(A): 연결됨", st(pcA)["sync"]["connected"] is True)
    okA = wait_draw(pcA, ["기본 뽑기", "8시부", "9시부"], 8000)
    check("PC(A): 폰의 시트 3장을 그대로 받아옴", okA, draw_sheets(pcA))
    check("PC(A): 자기 기본 시트가 목록에 끼지 않음 (3장)", len(draw_sheets(pcA)) == 3, draw_sheets(pcA))
    pcA.wait_for_timeout(500)
    check("폰: 그대로 3장 (지워지지 않음)", draw_sheets(phone) == ["기본 뽑기", "8시부", "9시부"], draw_sheets(phone))
    check("방: 여전히 3장", room_draw_titles() == ["기본 뽑기", "8시부", "9시부"], str(room_draw_titles()))

    # ------------------------------------------------------------------
    section("3. PC(A)에서 화면 전환·도구 탭 (상태 올리기) → 폰 시트 그대로")
    pcA.click("#backBtn")
    pcA.wait_for_timeout(300)
    pcA.click("#hubCards .hub-card[data-mode='dice']")
    pcA.wait_for_timeout(300)
    pcA.click("#toolsTabs .tool-tab[data-tool='draw']")
    pcA.wait_for_timeout(400)
    pcA.click("#toolsTabs .tool-tab[data-tool='dice']")
    pcA.wait_for_timeout(700)
    check("PC(A) 상태 올린 뒤에도 폰 3장", draw_sheets(phone) == ["기본 뽑기", "8시부", "9시부"], draw_sheets(phone))
    check("PC(A) 상태 올린 뒤에도 PC(A) 3장", draw_sheets(pcA) == ["기본 뽑기", "8시부", "9시부"], draw_sheets(pcA))
    check("방: 3장 유지", room_draw_titles() == ["기본 뽑기", "8시부", "9시부"], str(room_draw_titles()))
    back_opened = phone.evaluate("() => CircuitPickTest.state().draw.sheetStore.filter(s => s.title === '8시부')[0].left")
    check("폰: 8시부 뽑힌 칸도 그대로 (남은 칸 49)", back_opened == 49, str(back_opened))

    # ------------------------------------------------------------------
    section("4. '새 기기의 기본 한 장' 스냅샷을 방에 직접 올려보기 (원래 버그 상황)")
    cur = room_state() or {}
    d = cur.get("draw") or {}
    inject = json.loads(json.dumps(cur))
    inject["draw"] = {
        "theme": "classic",
        "names": ["100포인트", "50포인트", "30포인트", "10포인트", "다음 기회에!"],
        "counts": [1, 3, 6, 30, 10],
        "board": "01234012340123401234012340123401234012340123401234",
        "open": "00000000000000000000000000000000000000000000000000",
        "ev": {"i": 0, "r": 0, "at": 0},
        "sheetId": "sPr00001",
        "sheetTitle": "기본 뽑기",
        "sheets": [{
            "id": "sPr00001", "title": "기본 뽑기", "theme": "classic",
            "names": ["100포인트", "50포인트", "30포인트", "10포인트", "다음 기회에!"],
            "counts": [1, 3, 6, 30, 10],
            "board": "01234012340123401234012340123401234012340123401234",
            "open": "00000000000000000000000000000000000000000000000000",
            "ev": {"i": 0, "r": 0, "at": 0}
        }],
        "deletedIds": [],
        "pristine": 1
    }
    inject["senderId"] = "freshdevice01"
    inject["updatedAt"] = server_ms() + 200
    rtdb(RTDB + "/state", "PUT", inject)
    phone.wait_for_timeout(2500)
    check("폰: 새 기기의 기본 한 장이 시트를 지우지 않음", draw_sheets(phone) == ["기본 뽑기", "8시부", "9시부"], draw_sheets(phone))
    check("폰: 8시부 뽑힌 칸도 살아 있음", phone.evaluate("() => CircuitPickTest.state().draw.sheetStore.filter(s => s.title === '8시부')[0].left") == 49,
          str(phone.evaluate("() => CircuitPickTest.state().draw.sheetStore")))
    pcA.wait_for_timeout(1200)
    check("PC(A): 시트 3장 유지", draw_sheets(pcA) == ["기본 뽑기", "8시부", "9시부"], draw_sheets(pcA))
    rt = room_draw_titles()
    check("방: 쓰던 폰이 다시 채워 3장", rt == ["기본 뽑기", "8시부", "9시부"], str(rt))

    # ------------------------------------------------------------------
    section("5. 폰에서 시트 삭제 (9시부) → PC(A)·방에서도 그 시트만 사라짐")
    open_tool(phone, "draw")
    ids = draw_ids(phone)
    phone.click(f"#drawSheets .draw-sheet[data-sheet='{ids['9시부']}']")
    phone.wait_for_timeout(300)
    phone.click("#drawCfgBtn")
    phone.wait_for_function("() => CircuitPickTest.state().draw.cfgOpen === true", timeout=5000)
    phone.wait_for_timeout(200)
    phone.click("#drawSheetDelBtn")
    phone.wait_for_timeout(150)
    phone.click("#drawSheetDelBtn")
    phone.wait_for_timeout(800)
    close_draw_cfg(phone)
    check("폰: 2장 (기본 · 8시부)", draw_sheets(phone) == ["기본 뽑기", "8시부"], draw_sheets(phone))
    okA = wait_draw(pcA, ["기본 뽑기", "8시부"], 8000)
    check("PC(A): 지운 9시부가 사라지고 2장", okA, draw_sheets(pcA))
    check("방: 2장", room_draw_titles() == ["기본 뽑기", "8시부"], str(room_draw_titles()))

    # ------------------------------------------------------------------
    section("6. 새 컨텍스트 PC(B) — 지운 시트가 되살아나지 않음")
    pcB = open_page("pcB", 1280, 800)
    pcB.click("#syncBtn")
    pcB.wait_for_timeout(250)
    pcB.fill("#syncRoom", ROOM)
    pcB.click("#syncConnect")
    pcB.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=30000)
    if pcB.is_visible("#syncModal.show"):
        pcB.click("#syncClose")
        pcB.wait_for_timeout(200)
    okB = wait_draw(pcB, ["기본 뽑기", "8시부"], 8000)
    check("PC(B): 2장만 받음 (9시부 없음)", okB, draw_sheets(pcB))
    pcB.wait_for_timeout(1200)
    check("폰: 여전히 2장 (되살아나지 않음)", draw_sheets(phone) == ["기본 뽑기", "8시부"], draw_sheets(phone))
    check("방: 2장 유지", room_draw_titles() == ["기본 뽑기", "8시부"], str(room_draw_titles()))

    # ------------------------------------------------------------------
    section("7. ⚡ 초능력 피구 — 폰이 만든 팀 시트·뽑은 손패가 새 PC에 그대로")
    open_tool(phone, "dodge")
    phone.wait_for_timeout(400)
    check("폰: 피구 기본 두 팀", dodge_sheets(phone) == ["🔵 청팀", "🔴 홍팀"], dodge_sheets(phone))
    phone.click("#dodgeSheetAdd")
    phone.wait_for_timeout(400)
    if phone.is_visible("#dodgeRenameInput"):
        phone.fill("#dodgeRenameInput", "1반")
        phone.click("#dodgeRenameOk")
    phone.wait_for_timeout(500)
    check("폰: 팀 시트 3장 (1반 추가)", dodge_sheets(phone) == ["🔵 청팀", "🔴 홍팀", "1반"], dodge_sheets(phone))
    phone.click("#dodgeDrawBtn")
    phone.wait_for_timeout(900)
    hand = phone.evaluate("() => (CircuitPickTest.state().dodge.sheetStore.filter(s => s.title === '1반')[0] || {})")
    check("폰: 1반에서 카드 3장 뽑힘", len(hand.get("hand") or []) == 3, json.dumps(hand.get("hand"), ensure_ascii=False))
    okB = wait_dodge(pcB, ["🔵 청팀", "🔴 홍팀", "1반"], 8000)
    check("PC(B): 폰의 팀 시트 3장 그대로", okB, dodge_sheets(pcB))
    check("방: 팀 시트 3장", room_dodge_titles() == ["🔵 청팀", "🔴 홍팀", "1반"], str(room_dodge_titles()))

    cur = room_state() or {}
    inject = json.loads(json.dumps(cur))
    inject["dodge"] = {
        "id": "tPr00001", "title": "🔵 청팀", "drawCount": 3, "hand": [],
        "sheets": [
            {"id": "tPr00001", "title": "🔵 청팀", "drawCount": 3, "hand": []},
            {"id": "tPr00002", "title": "🔴 홍팀", "drawCount": 3, "hand": []}
        ],
        "vs": {"on": 0, "a": "tPr00001", "b": "tPr00002"},
        "deletedIds": [],
        "pristine": 1,
        "ev": {"kind": "", "i": 0, "at": 0}
    }
    inject["senderId"] = "freshdevice02"
    inject["updatedAt"] = server_ms() + 200
    rtdb(RTDB + "/state", "PUT", inject)
    phone.wait_for_timeout(2500)
    check("폰: 새 기기의 기본 두 팀이 피구 시트를 지우지 않음", dodge_sheets(phone) == ["🔵 청팀", "🔴 홍팀", "1반"], dodge_sheets(phone))
    hand2 = phone.evaluate("() => (CircuitPickTest.state().dodge.sheetStore.filter(s => s.title === '1반')[0] || {})")
    check("폰: 1반 손패 3장도 그대로", len(hand2.get("hand") or []) == 3, json.dumps(hand2.get("hand"), ensure_ascii=False))
    pcB.wait_for_timeout(1500)
    check("PC(B): 팀 시트 3장 유지", dodge_sheets(pcB) == ["🔵 청팀", "🔴 홍팀", "1반"], dodge_sheets(pcB))
    rdt = room_dodge_titles()
    check("방: 쓰던 폰이 다시 채워 3팀", rdt == ["🔵 청팀", "🔴 홍팀", "1반"], str(rdt))

    section("7-1. 폰에서 팀 시트 삭제 (1반) → PC(B)·방에서도 그 팀만 사라짐")
    open_tool(phone, "dodge")
    dids = {s["title"]: s["id"] for s in phone.evaluate("() => CircuitPickTest.state().dodge.sheetStore")}
    phone.click(f"#dodgeSheets .dodge-sheet[data-sheet='{dids['1반']}']")
    phone.wait_for_timeout(350)
    phone.click("#dodgeSheetDel")
    phone.wait_for_timeout(200)
    phone.click("#dodgeSheetDel")
    phone.wait_for_timeout(900)
    check("폰: 팀 2팀 (1반 삭제)", dodge_sheets(phone) == ["🔵 청팀", "🔴 홍팀"], dodge_sheets(phone))
    okB = wait_dodge(pcB, ["🔵 청팀", "🔴 홍팀"], 8000)
    check("PC(B): 1반 사라지고 2팀", okB, dodge_sheets(pcB))
    check("방: 2팀", room_dodge_titles() == ["🔵 청팀", "🔴 홍팀"], str(room_dodge_titles()))
    check("폰: 뽑기 시트 2장은 그대로 (피구 삭제가 뽑기에 영향 없음)",
          draw_sheets(phone) == ["기본 뽑기", "8시부"], draw_sheets(phone))

    # ------------------------------------------------------------------
    section("8. 마무리 — 콘솔 오류 · 0000 방 무사 · 테스트 방 정리")
    check("콘솔·페이지 오류 0", len(CONSOLE) == 0, str(CONSOLE[:4]))
    try:
        fp_main_after = fingerprint(ROOM_MAIN + "/state")
    except Exception as e:
        fp_main_after = "읽기실패:" + str(e)
    check("0000 방 그대로 (지문 비교)", fp_main_before == fp_main_after, f"{fp_main_before} → {fp_main_after}")
    rtdb(RTDB, "DELETE")
    rest, _ = rtdb(RTDB + "/state")
    check(f"{ROOM} 테스트 방 정리", rest is None, str(rest))

    for pg in (phone, pcA, pcB):
        pg.context.close()
    browser.close()

print("\n" + "=" * 74)
passed = sum(1 for _, ok, _ in results if ok)
print(f"E2E 결과 {passed} / {len(results)} 통과 · {time.time() - T0:.1f}s")
for name, ok, detail in results:
    if not ok:
        print("  ✗", name, "|", detail)
if httpd:
    httpd.shutdown()
sys.exit(0 if passed == len(results) else 1)
