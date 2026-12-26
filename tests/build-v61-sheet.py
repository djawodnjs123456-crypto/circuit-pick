#!/usr/bin/env python3
"""CIRCUIT PICK v61 (Patch 1.0.61) 검수용 콘택트 시트 — 누워서 팔다리 교차(deadbug) ② 다리 겹침 수정

  downloads/cp-v61-deadbug-sheet.png
    · row 1  deadbug 4컷 순환: ① 중립 → ② 앞다리 내려옴+먼팔(새 그림) → ③ ① → ④ 뒷다리 내려옴+가까운팔
    · row 2  확대 비교: 이전 ②(다리 겹침·발 2개) ↔ 새 ②(다리 1개씩 깔끔) + 실루엣 겹침(② vs ④) + 수치 카드
  빨간 세로 점선 = 머리카락 중심 X=90 기준선 · 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OLD2 = os.path.join(ROOT, "build", "ex-raw-v61", "old_deadbug_2.webp")
OUT = os.path.join(WS, "downloads", "cp-v61-deadbug-sheet.png")


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v61 = _load("v61", "make-ex-art-v61.py")
b59 = _load("b59", "build-v59-sheet.py")

BG = b59.BG
TXT = b59.TXT
SUB = b59.SUB
GREEN = b59.GREEN
BLUE = b59.BLUE
GOLD = b59.GOLD
GAP = b59.GAP
PAD = b59.PAD
CELL = b59.CELL
FLOOR_Y = 450.0
f = b59.f
fit = b59.fit
checker = b59.checker
panel = b59.panel

v59 = v61.v59
v54 = v61.v54


def im(name):
    return Image.open(os.path.join(EX, name + ".webp")).convert("RGBA")


def zoom_legs(sheet, img, x, top, label, note, col, status, box=(180, 150, 480, 460)):
    """다리 영역 확대 (480 좌표계 box)"""
    crop = img.crop(box)
    cw, ch = crop.size
    scale = CELL / float(cw)
    h = int(ch * scale)
    big = crop.resize((CELL, h), Image.LANCZOS)
    bg = checker(CELL, h)
    bg.paste(big, (0, 0), big)
    sheet.paste(bg, (x, top))
    dd = ImageDraw.Draw(sheet)
    dd.rectangle([x, top, x + CELL - 1, top + h - 1], outline=(186, 196, 212), width=2)
    dd.text((x + 2, top + h + 4), fit(dd, label, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
    dd.text((x + 2, top + h + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
    dd.text((x + 2, top + h + 40), fit(dd, status, f(11, True), CELL - 4), font=f(11, True), fill=col)


def overlay_panel(sheet, x, top, a_img, b_img, label, note, axis_x=90.0):
    a = np.array(a_img).astype(np.int32)
    b = np.array(b_img).astype(np.int32)
    vis = np.zeros((480, 480, 4), dtype=np.int32)
    ma = a[..., 3] > 40
    mb = b[..., 3] > 40
    vis[ma] = [37, 99, 235, 90]
    vis[mb] = [239, 68, 68, 90]
    vis[ma & mb] = [120, 60, 160, 150]
    box = checker(CELL, CELL)
    ov = Image.fromarray(vis.astype(np.uint8), "RGBA").resize((CELL, CELL), Image.LANCZOS)
    box.paste(ov, (0, 0), ov)
    sheet.paste(box, (x, top))
    dd = ImageDraw.Draw(sheet)
    dd.rectangle([x, top, x + CELL - 1, top + CELL - 1], outline=(186, 196, 212), width=2)
    fy = top + int(FLOOR_Y * CELL / 480)
    dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=1)
    b59.dashed_v(dd, x + int(axis_x * CELL / 480), top, top + CELL)
    dd.text((x + 5, top + 4), "Δ", font=f(19, True), fill=TXT)
    dd.text((x + 2, top + CELL + 4), fit(dd, label, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
    dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)


def stat_card(sheet, x, top, title, items, notes):
    dd = ImageDraw.Draw(sheet)
    dd.rounded_rectangle([x + 4, top + 8, x + CELL - 4, top + 30 + 21 * len(items) + 17 * len(notes) + 10],
                         radius=12, fill=(255, 255, 255), outline=(186, 196, 212), width=2)
    dd.text((x + 14, top + 16), title, font=f(13, True), fill=TXT)
    yy = top + 40
    for k, v, col in items:
        dd.text((x + 14, yy), k, font=f(12), fill=SUB)
        dd.text((x + CELL - 14 - dd.textlength(v, font=f(14, True)), yy - 1), v, font=f(14, True), fill=col)
        yy += 21
    yy += 4
    for t in notes:
        dd.text((x + 14, yy), fit(dd, t, f(11), CELL - 28), font=f(11), fill=SUB)
        yy += 17


def main():
    d = v59.drift()["deadbug"]
    per = {m["name"]: m for m in d["per"]}
    old2 = Image.open(OLD2).convert("RGBA")

    n = 4
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    title_h = 150
    sec_h = 28
    cap_h = 62
    row_h = sec_h + CELL + cap_h + 14
    zoom_h = sec_h + 292 + 62 + 16
    H = title_h + row_h + zoom_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(sheet)

    dr.text((PAD, 10), fit(dr, "서킷픽 Patch 1.0.61 (v61) — 누워서 팔다리 교차(deadbug) ②번 다리 겹침 수정", f(23, True), W - PAD * 2),
            font=f(23, True), fill=TXT)
    sub = "빨간 세로 점선 = 머리카락 중심 X=90 기준선 · 빨간 가로선 = 바닥선 y=450 · 480ms 순환 · 새 원본 gen_dbg_2_b.png (build/ex-raw-v61) · v59 공유 변환 1벌 그대로"
    dr.text((PAD, 46), fit(dr, sub, f(13), W - PAD * 2), font=f(13), fill=SUB)
    dr.text((PAD, 68), fit(dr, f"deadbug  Δhair_x {d['dx']:.2f}px · Δhair_top {d['dtop']:.0f}px · Δfloor_y {d['dfloor']:.0f}px · 머리카락 DX 90.00 · 꼭대기 330 · 바닥 451 — ②만 새 그림, ①·③·④ 그대로", f(12, True), W - PAD * 2),
            font=f(12, True), fill=GREEN)
    dr.text((PAD, 88), fit(dr, "고친 것: 이전 ②는 굽힌 다리 위에 발이 두 개 겹쳐 그려지고 내려온 다리와 뒤엉킴 → 새 ②는 탁상 90° 굽힌 뒤(back)다리 1개(발 1개) + 앞(near)다리 바닥 가까이 일자로 내려옴(발 1개), 두 다리 사이 흰 여백 분리", f(11), W - PAD * 2),
            font=f(11), fill=SUB)
    dr.text((PAD, 106), fit(dr, "EX_FRAMES.deadbug = [deadbug_1, deadbug_2, deadbug_1, deadbug_3] 그대로 · 바뀐 파일 1장(img/ex/deadbug_2.webp) · 고유 프레임 148장 유지", f(11), W - PAD * 2),
            font=f(11), fill=SUB)

    top = title_h
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "① 누워서 팔다리 교차 (deadbug) 4컷 — ① 중립 → ② 앞다리 ↓ + 먼팔 머리 위(새 그림) → ③ ① 재사용 → ④ 뒷다리 ↓ + 가까운팔 머리 위", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    cuts = [("deadbug_1", "① 중립 (양팔 ↑ · 양무릎 탁상)", "deadbug_1.webp · 기존 중립 그대로", BLUE),
            ("deadbug_2", "② 앞다리 ↓ + 먼팔 머리 위", "deadbug_2.webp · 새 그림 (겹침 없음)", GOLD),
            ("deadbug_1", "③ ① 재사용 (중립)", "deadbug_1.webp · 480ms", BLUE),
            ("deadbug_3", "④ 뒷다리 ↓ + 가까운팔 머리 위", "deadbug_3.webp · 기존 그대로", GOLD)]
    for i, (nm, lab, note, col) in enumerate(cuts):
        x = PAD + i * (CELL + GAP)
        panel(sheet, im(nm), x, top, 90.0, "①②③④"[i])
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        m = per[nm]
        dd.text((x + 2, top + CELL + 40), fit(dd, f"hair_x {m['cx']:.2f} · √A {m['sqrtA']:.1f} · top {m['top']} · bottom {m['bottom']}", f(11), CELL - 4), font=f(11), fill=col)
    top += CELL + cap_h + 14

    # ── row 2: 확대 비교 ──
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "② 확대 비교 — 이전 ②(다리 겹침·발 2개) ↔ 새 ②(다리 1개씩 깔끔) · 실루엣 겹침(②↔④) · 수치", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    zoom_legs(sheet, old2, PAD, top, "이전 ② (v59·v60) — 다리 겹침", "탁상 다리 위 발 2개 · 내려온 다리와 뒤엉킴", (185, 28, 28), "✗ 이전 그림 (교체됨)")
    x2 = PAD + (CELL + GAP)
    zoom_legs(sheet, im("deadbug_2"), x2, top, "새 ② (v61) — 다리 분리", "굽힌 다리 1개 + 내려온 앞다리 1개", GREEN, "✓ v61 새 그림")
    x3 = PAD + 2 * (CELL + GAP)
    overlay_panel(sheet, x3, top, im("deadbug_2"), im("deadbug_3"), "②(파랑) ↔ ④(빨강) 실루엣 겹침", "머리카락·몸통·바닥선 그대로, 팔다리만 교차", axis_x=90.0)
    x4 = PAD + 3 * (CELL + GAP)
    stat_card(sheet, x4, top, "deadbug v61 수치",
              [("Δhair_x", f"{d['dx']:.2f}px", GREEN),
               ("Δhair_top", f"{d['dtop']:.0f}px", GREEN),
               ("Δfloor_y", f"{d['dfloor']:.0f}px", GREEN),
               ("머리카락 X", "90.00", BLUE),
               ("꼭대기 / 바닥", "330 / 451", BLUE),
               ("② √A", f"{per['deadbug_2']['sqrtA']:.1f}", GREEN)],
              ["②만 새 원본으로 재배치.", "①·③·④는 손대지 않음.", "공유 변환 1벌 → 크기·위치 고정.", "(④ √A 77.1은 팔이 턱을 가려", "낮게 측정되는 기존 값)"])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print("saved", OUT, sheet.size)
    print(f"deadbug: dx={d['dx']:.2f} dtop={d['dtop']} floor={d['dfloor']} per={per}")


if __name__ == "__main__":
    main()
