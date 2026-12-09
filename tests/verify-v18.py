#!/usr/bin/env python3
"""
CIRCUIT PICK v18 · 종목 이름 변경 · 2종목 제거 · 난이도 재분류 검증
------------------------------------------------
v17에서 넣은 신규 3종목 중
  · dropsquat  → 드롭 스쿼트   (하체 BOSS, 고급)
  · hindupush  → 힌두 푸쉬업   (상체 BOSS, 고급)
  · starcrunch → 제거 (기존 '누워서 팔다리 교차'와 겹침)
에 더해, v18에서
  · fastkick(연속 앞차기) · jumptwist(허리 비틀며 뛰기) 영구 제거 → 35종목
  · 난이도를 횟수가 아니라 동작 자체의 어려움으로 재분류 — 한 동작은 한 난이도에만
    (초급 11 · 중급 13 · 고급 11)
가 된 것을 확인합니다.

1) 단위 테스트(tests/index.html) 전부 통과
2) 종목 덱: 35종목(유산소 7 · 하체 10 · 상체 6 · 코어 10 · 태권도 2), 난이도 11/13/11
   · 한 동작은 t 키 하나만 · 두 신규 종목 이름·tip·고급 전용 · 제거 3종목 없음 · 일러스트 35장
   · 🎲 랜덤(ALL)에서 초급/중급/고급 장수 지정 뽑기
3) 홈: ● Patch 1.0.18 배지 · js ?v=18 · "35종목 랜덤 카드 뽑기"
4) 서비스 워커: 캐시 circuitpick-v18 · 그림 35장 프리캐시(제거 3종목 없음)
5) 2종목만 남긴 덱에서 2장 뽑아 카드 이름·tip 확인
   → downloads/circuitpick-v18-new2.png (390x844) · downloads/circuitpick-v18-new2-tv.png (1280x720)
6) --live: 라이브(index.html · sw.js · js/core.js)의 Patch 1.0.18 · circuitpick-v18 · 새 이름 확인
   → downloads/circuitpick-v18-live.png

실제 도장 방(cp_0000)은 건드리지 않습니다 — 이 스크립트는 RTDB에 접속/기록하지 않습니다.

실행:
  python3 tests/verify-v18.py                     # 로컬 파일 검증(+ 단위 테스트)
  python3 tests/verify-v18.py --live              # 로컬 + 라이브 배포 확인
  python3 tests/verify-v18.py --live-only         # 라이브만
"""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

LIVE = "https://djawodnjs123456-crypto.github.io/circuit-pick/"
PATCH = "Patch 1.0.18"
CACHE = "circuitpick-v18"
NEW = [("dropsquat", "드롭 스쿼트", "발 모았다 벌려 앉으며 바닥 찍고 점프"),
       ("hindupush", "힌두 푸쉬업", "엉덩이 높이 들었다 바닥 훑고 올라오기")]

PORT = 8833
BASE = f"http://127.0.0.1:{PORT}"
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


def clear_local(page, url):
    page.goto(url, wait_until="load")
    page.evaluate("() => localStorage.clear()")
    page.reload(wait_until="load")
    page.wait_for_timeout(350)


def new_page(browser, w, h, url, mobile=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=mobile, has_touch=mobile)
    p = ctx.new_page()
    errs = []
    p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    clear_local(p, url)
    return ctx, p, errs


def force_two(page):
    """신규 2종목만 남기도록 저장 후 새로고침 (그 브라우저 컨텍스트에만 적용)"""
    page.evaluate("""(keep) => {
        localStorage.setItem('cp_disabled_v2', JSON.stringify({
            circuit: CircuitCore.DECK.map(e => e.id).filter(id => keep.indexOf(id) < 0), rope: []
        }));
        localStorage.setItem('cp_settings_v1', JSON.stringify({mode: 'circuit', count: 2, difficulty: 'all'}));
    }""", [n[0] for n in NEW])
    page.reload(wait_until="load")
    page.wait_for_timeout(400)


def deal_and_flip(page, label, shot=None):
    page.click("#hubCards .hub-card[data-mode='circuit']")
    page.wait_for_timeout(300)
    page.click("#startBtn")
    page.wait_for_function("""() => {
        const g = document.querySelector('#grid');
        return g && g.dataset.phase === 'dealt' && document.querySelectorAll('.card').length === 2;
    }""", timeout=20000)
    page.wait_for_timeout(250)
    page.click("#flipAllBtn")
    page.wait_for_function("() => document.querySelectorAll('.card.flipped').length === 2", timeout=9000)
    page.wait_for_timeout(450)
    names = page.eval_on_selector_all(".card .bname", "els => els.map(e => e.textContent.trim())")
    tips = page.eval_on_selector_all(".card .btip", "els => els.map(e => e.textContent.trim())")
    check(f"{label} 카드 2장 이름 = 드롭 스쿼트 · 힌두 푸쉬업",
          sorted(names) == sorted([n[1] for n in NEW]), str(names))
    check(f"{label} 카드 tip = 영상 원명 기준 설명",
          sorted(tips) == sorted([n[2] for n in NEW]), str(tips))
    art = page.eval_on_selector_all(".card .exart img, .card img", "els => els.map(e => e.getAttribute('src') || '')")
    check(f"{label} 카드 그림 로드(깨짐 없음)",
          page.eval_on_selector_all(".card img", "els => els.every(e => e.complete && e.naturalWidth > 0)"), str(art))
    if shot:
        page.screenshot(path=shot)
        print("     📸 " + os.path.relpath(shot, WS))


def fetch_text(url, tag=""):
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(url + f"{sep}_={int(time.time())}", headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def run_local(browser):
    section("1. 단위 테스트 (tests/index.html)")
    c0 = browser.new_context(viewport={"width": 1280, "height": 720})
    p0 = c0.new_page()
    p0.goto(BASE + "/tests/index.html", wait_until="load")
    p0.wait_for_function("() => window.__testResults && window.__testResults.total > 0", timeout=15000)
    tr = p0.evaluate("() => window.__testResults")
    fails = p0.evaluate("() => (window.__testResults.fails || window.__testResults.failedList || [])")
    check("단위 테스트 전부 통과", tr["failed"] == 0, f"{tr['total'] - tr['failed']} / {tr['total']} {fails}")
    check("단위 테스트 항목 수 400 이상", tr["total"] >= 400, str(tr["total"]))
    c0.close()

    section("2. 종목 덱 데이터 (35종목 · 드롭 스쿼트/힌두 푸쉬업 · 제거 3종목 없음)")
    c1, p1, e1 = new_page(browser, 1280, 720, BASE + "/index.html")
    deck = p1.evaluate("""() => CircuitCore.DECK.map(e => ({id: e.id, name: e.name, cat: e.cat,
        tip: e.tip, boss: !!e.boss, t: e.t}))""")
    by = {d["id"]: d for d in deck}
    check("서킷 종목 35개", len(deck) == 35, str(len(deck)))
    cats = {}
    for d in deck:
        cats[d["cat"]] = cats.get(d["cat"], 0) + 1
    check("분류 7·10·6·10·2 (유산소·하체·상체·코어·태권도)",
          [cats.get(k) for k in ("cardio", "lower", "upper", "core", "taekwondo")] == [7, 10, 6, 10, 2], str(cats))
    for i, name, tip in NEW:
        d = by.get(i) or {}
        check(f"{name}: 이름·tip·분류·BOSS·고급 전용",
              d.get("name") == name and d.get("tip") == tip and d.get("boss") is True
              and d.get("cat") == ("lower" if i == "dropsquat" else "upper")
              and list(d.get("t") or {}) == ["a"],
              json.dumps(d, ensure_ascii=False))
    for gone in ("starcrunch", "fastkick", "jumptwist"):
        check(f"제거된 {gone} 없음", gone not in by)
    check("제거된 이름이 덱에 안 남음",
          not any(n in d["name"] for d in deck for n in ("스타 크런치", "연속 앞차기", "허리 비틀며")))
    tiers = p1.evaluate("""() => ['beginner','intermediate','advanced'].map(d => CircuitCore.deckFor(d).length)""")
    check("난이도별 덱 11 · 13 · 11", tiers == [11, 13, 11], str(tiers))
    single = p1.evaluate("""() => CircuitCore.DECK.filter(e => Object.keys(e.t).length !== 1).map(e => e.id)""")
    check("한 동작은 한 난이도에만 (t 키 1개)", single == [], str(single))
    per = p1.evaluate("""() => ['beginner','intermediate','advanced'].map(d => {
        const ids = CircuitCore.deckFor(d).map(e => e.id);
        return {
          dropsquat: ids.indexOf('dropsquat') >= 0, hindupush: ids.indexOf('hindupush') >= 0,
          fastkick: ids.indexOf('fastkick') >= 0, jumptwist: ids.indexOf('jumptwist') >= 0
        };
    })""")
    check("드롭 스쿼트·힌두 푸쉬업 = 고급에만",
          all(not t["dropsquat"] and not t["hindupush"] for t in per[:2]) and per[2]["dropsquat"] and per[2]["hindupush"], str(per))
    check("연속 앞차기·허리 비틀며 뛰기는 어느 난이도에도 없음",
          all(not t["fastkick"] and not t["jumptwist"] for t in per), str(per))
    mix = p1.evaluate("""() => {
        function seeded(seed){ var s=seed>>>0; return function(){ s=(s*1664525+1013904223)>>>0; return s/4294967296; }; }
        const cards = CircuitCore.draw({count:8, difficulty:'all', mix:{b:3,i:3,a:2}, rng:seeded(13)});
        const cnt = {beginner:0, intermediate:0, advanced:0};
        cards.forEach(c => cnt[c.tier]++);
        return {n: cards.length, cnt, ok: cards.every(c => !!CircuitCore.deckFor(c.tier).find(e => e.id === c.id))};
    }""")
    check("🎲 랜덤(ALL): 초급3·중급3·고급2 = 8장, 카드 난이도 = 종목 난이도",
          mix["n"] == 8 and mix["cnt"] == {"beginner": 3, "intermediate": 3, "advanced": 2} and mix["ok"], str(mix))
    check("JS 오류 0", len(e1) == 0, " | ".join(e1[:2]))
    c1.close()

    section("3. 홈 · 종목 수 표기 · 배지")
    html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    check(f"index.html 에 '{PATCH} 🔄'", f"{PATCH} 🔄" in html)
    check("index.html 스크립트 ?v=18 (core·sfx·app 3개)",
          all(f"js/{n}.js?v=18" in html for n in ("core", "sfx", "app")) and "?v=17" not in html)
    check("홈 문구 '35종목 랜덤 카드 뽑기'", "35종목 랜덤 카드 뽑기" in html)
    check("install.html '서킷 35종목'", "서킷 35종목" in open(os.path.join(ROOT, "install.html"), encoding="utf-8").read())
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    check("README 35종목 · 코어 10 · 초급 11 · 중급 13 · 고급 11",
          "35종목" in readme and "코어 10" in readme and "초급 (11)" in readme
          and "중급 (13)" in readme and "고급 (11)" in readme)
    c3, p3, e3 = new_page(browser, 1280, 720, BASE + "/index.html")
    badge = p3.inner_text("#patchRefresh")
    check(f"화면 배지 '{PATCH} 🔄'", PATCH in badge, badge)
    check("새로 받은 core.js 로 2종목 이름이 화면 데이터에 있음", p3.evaluate(
        "() => CircuitCore.DECK.some(e => e.name === '드롭 스쿼트') && CircuitCore.DECK.some(e => e.name === '힌두 푸쉬업')"))
    c3.close()

    section("4. 서비스 워커 캐시 " + CACHE)
    swsrc = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    check("sw.js CACHE = " + CACHE, re.search(r"CACHE\s*=\s*'([^']+)'", swsrc).group(1) == CACHE)
    check("sw.js 프리캐시에 제거 3종목 없음",
          not any(x in swsrc for x in ("starcrunch", "fastkick", "jumptwist")))
    c4, p4, e4 = new_page(browser, 1280, 720, BASE + "/index.html")
    sw = p4.evaluate("""async () => {
        if (!('serviceWorker' in navigator)) return { ok: false, why: 'no sw' };
        await navigator.serviceWorker.register('sw.js');
        const reg = await navigator.serviceWorker.ready;
        const keys = await caches.keys();
        const name = keys.find(k => k.indexOf('circuitpick') === 0);
        const cache = await caches.open(name);
        const urls = (await cache.keys()).map(r => new URL(r.url).pathname);
        return { ok: !!reg.active, name, images: urls.filter(u => u.indexOf('/img/ex/') >= 0).length,
                 gone: urls.filter(u => /(starcrunch|fastkick|jumptwist)\.webp$/.test(u)) };
    }""")
    check("서비스 워커 활성", sw.get("ok") is True, str(sw))
    check("캐시 이름 " + CACHE, sw.get("name") == CACHE, str(sw.get("name")))
    check("그림 35장 프리캐시 · 제거 3종목 그림 없음", sw.get("images") == 35 and sw.get("gone") == [],
          f"images={sw.get('images')} gone={sw.get('gone')}")
    c4.close()

    section("5. 2종목 뽑기 화면 (390x844 · 1280x720)")
    c5, p5, e5 = new_page(browser, 390, 844, BASE + "/index.html", mobile=True)
    force_two(p5)
    deal_and_flip(p5, "폰 390x844", os.path.join(SHOTS, "circuitpick-v18-new2.png"))
    check("폰: 가로 넘침 없음 · JS 오류 0",
          p5.evaluate("""() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)
              <= innerWidth + 1""") and len(e5) == 0, " | ".join(e5[:2]))
    c5.close()

    c6, p6, e6 = new_page(browser, 1280, 720, BASE + "/index.html")
    force_two(p6)
    deal_and_flip(p6, "TV 1280x720", os.path.join(SHOTS, "circuitpick-v18-new2-tv.png"))
    check("TV: JS 오류 0", len(e6) == 0, " | ".join(e6[:2]))
    c6.close()


def run_live(browser):
    section("6. 라이브 " + LIVE)
    idx = fetch_text(LIVE + "index.html")
    swsrc = fetch_text(LIVE + "sw.js")
    core = fetch_text(LIVE + "js/core.js")
    check(f"라이브 index.html '{PATCH}'", PATCH in idx, idx[:80])
    check("라이브 index.html ?v=18", "js/core.js?v=18" in idx)
    check("라이브 index.html '35종목'", "35종목 랜덤 카드 뽑기" in idx)
    check("라이브 sw.js CACHE = " + CACHE,
          re.search(r"CACHE\s*=\s*'([^']+)'", swsrc).group(1) == CACHE)
    check("라이브 js/core.js 새 이름 2종목 · 제거 3종목 없음",
          all(f"name: '{name}'" in core for _, name, _ in NEW)
          and not any(x in core for x in ("starcrunch", "fastkick", "jumptwist")))

    c7, p7, e7 = new_page(browser, 390, 844, LIVE, mobile=True)
    badge = p7.inner_text("#patchRefresh")
    check("라이브 화면 배지 " + PATCH, PATCH in badge, badge)
    force_two(p7)
    deal_and_flip(p7, "라이브 폰 390x844", os.path.join(SHOTS, "circuitpick-v18-live.png"))
    check("라이브: JS 오류 0", len(e7) == 0, " | ".join(e7[:2]))
    c7.close()


def run():
    live = "--live" in sys.argv
    live_only = "--live-only" in sys.argv
    httpd = None
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if not live_only:
            httpd = serve()
            run_local(browser)
        if live or live_only:
            run_live(browser)
        browser.close()
    if httpd:
        httpd.shutdown()

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} / {len(results)} 통과" + ("" if failed else "  — 전부 통과!"))
    for name, ok, detail in failed:
        print("  ✗ " + name + "  << " + detail)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(run())
