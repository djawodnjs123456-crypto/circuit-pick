#!/usr/bin/env python3
"""CIRCUIT PICK v62 (Patch 1.0.62) 검수용 콘택트 시트 — 자전거 복근 운동(bicycle) 진짜 양발 교차 페달링 2컷

  downloads/cp-v62-bicycle-sheet.png
    · row 1  새 bicycle 2컷 순환: ① 가까운 무릎 가슴으로 접고 먼 다리 쭉 → ② 먼 무릎 접고 가까운 다리 쭉 → ① → ② (480ms)
    · row 2  다리 확대 비교: 이전 v56 ②·③ ↔ 새 ①·②
    · row 3  실루엣 겹침(① 파랑 ↔ ② 빨강) + 수치 카드
  빨간 세로 점선 = 머리카락 중심 X=114.5 기준선 · 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OLD_DIR = os.path.join(ROOT, "build", "ex-raw-v62")   # 이전 v56 프레임 백업 (bicycle_1/2/3.webp)
OUT = os.path.join(WS, "downloads", "cp-v62-bicycle-sheet.png")


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v62 = _load("v62", "make-ex-art-v62.py")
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

AXIS_X = 114.5


def im(name):
    return Image.open(os.path.join(EX, name + ".webp")).convert("RGBA")


def im_old(name):
    return Image.open(os.path.join(OLD_DIR, name + ".webp")).convert("RGBA")


def zoom_legs(sheet, img, x, top, label, note, col, status, box=(185, 210, 470, 430)):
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


def overlay_panel(sheet, x, top, a_img, b_img, label, note, axis_x=AXIS_X):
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
    d = v62.drift()
    per = {m["name"]: m for m in d["per"]}
    old1, old2, old3 = im_old("bicycle_1"), im_old("bicycle_2"), im_old("bicycle_3")

    n = 4
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    title_h = 158
    sec_h = 28
    cap_h = 62
    row_h = sec_h + CELL + cap_h + 14
    zoom_h = sec_h + 206 + 62 + 16
    H = title_h + row_h + zoom_h + row_h - cap_h + PAD + 10
    sheet = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(sheet)

    dr.text((PAD, 10), fit(dr, "서킷픽 Patch 1.0.62 (v62) — 자전거 복근 운동(bicycle) 진짜 양발 교차 페달링 2컷", f(23, True), W - PAD * 2),
            font=f(23, True), fill=TXT)
    sub = "빨간 세로 점선 = 머리카락 중심 X=114.5 기준선 · 빨간 가로선 = 바닥선 y=450 · 480ms 순환 · 새 원본 gen_bicycle_v62_A_c.png · B_c.png (build/ex-raw-v62)"
    dr.text((PAD, 46), fit(dr, sub, f(13), W - PAD * 2), font=f(13), fill=SUB)
    dr.text((PAD, 68), fit(dr, f"bicycle  Δhair_x {d['dx']:.2f}px · Δscale(√A) {d['dscale']:.2f}% · Δfloor_y {d['dfloor']:.0f}px · Δhead_top {d['dtop']:.0f}px — 두 컷 모두 hair_x 114.50 · top 183 · bottom 450", f(12, True), W - PAD * 2),
            font=f(12, True), fill=GREEN)
    dr.text((PAD, 88), fit(dr, "고친 것: 이전 v56 은 ③·④ 가 두 발이 나란히 위로 솟아 '둘이 같이 위아래로 까딱' → v62 는 한쪽 무릎은 가슴으로 바싹 접고 반대 다리는 길게 쭉 뻗는 자세를 좌우(앞↔뒤 다리) 교대로", f(11), W - PAD * 2),
            font=f(11), fill=SUB)
    dr.text((PAD, 106), fit(dr, "EX_FRAMES.bicycle = [bicycle_1, bicycle_2] 2컷 반복 (중립 제거) · 바뀐 파일 2장 + bicycle_3.webp 삭제 · 고유 프레임 148 → 147장", f(11), W - PAD * 2),
            font=f(11), fill=SUB)

    top = title_h
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "① 자전거 복근 운동 (bicycle) 2컷 — ① 앞다리 무릎 접기 + 뒤다리 쭉(낮게) → ② 뒤다리 무릎 접기 + 앞다리 쭉 → ① → 480ms", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    cuts = [("bicycle_1", "① 앞다리 무릎 접기 · 뒤다리 쭉", "bicycle_1.webp · 새 그림", GOLD),
            ("bicycle_2", "② 뒤다리 무릎 접기 · 앞다리 쭉", "bicycle_2.webp · 새 그림", GOLD),
            ("bicycle_1", "③ ① 재사용", "bicycle_1.webp · 480ms", BLUE),
            ("bicycle_2", "④ ② 재사용", "bicycle_2.webp · 480ms", BLUE)]
    for i, (nm, lab, note, col) in enumerate(cuts):
        x = PAD + i * (CELL + GAP)
        panel(sheet, im(nm), x, top, AXIS_X, "①②③④"[i])
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        m = per[nm]
        dd.text((x + 2, top + CELL + 40), fit(dd, f"hair_x {m['hair_cx']:.2f} · √A {m['sqrtA']:.1f} · top {m['top']} · bottom {m['bottom']}", f(11), CELL - 4), font=f(11), fill=col)
    top += CELL + cap_h + 14

    # ── row 2: 다리 확대 비교 (이전 v56 ②·③ ↔ 새 ①·②)
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "② 다리 확대 비교 — 이전 v56: 두 발이 함께 위로(②·③) ↔ 새 v62: 한쪽 무릎 접고 반대 다리 쭉 (①·②)", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    zoom_legs(sheet, old2, PAD, top, "이전 ② (v56)", "한쪽 무릎↑ 반대 다리↑ · 발 2개가 같이 위로", (185, 28, 28), "✗ 이전 그림 (교체됨)")
    zoom_legs(sheet, old3, PAD + (CELL + GAP), top, "이전 ③ (v56)", "한쪽 다리 옆으로 · 무릎은 그대로 · 발 2개 나란히", (185, 28, 28), "✗ 이전 그림 (삭제됨)")
    zoom_legs(sheet, im("bicycle_1"), PAD + 2 * (CELL + GAP), top, "새 ① (v62)", "앞무릎 가슴으로 바싹 접힘 · 뒤다리 길게 쭉", GREEN, "✓ v62 ①")
    zoom_legs(sheet, im("bicycle_2"), PAD + 3 * (CELL + GAP), top, "새 ② (v62)", "뒤무릎 접힘 · 앞다리 길게 쭉", GREEN, "✓ v62 ②")
    top += 206 + 62 + 16

    # ── row 3: 실루엣 겹침 + 수치 카드
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "③ 실루엣 겹침 — ①(파랑) ↔ ②(빨강): 머리·몸통·바닥은 그대로, 다리만 교차", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    overlay_panel(sheet, PAD, top, im("bicycle_1"), im("bicycle_2"), "①(파랑) ↔ ②(빨강) 겹침", "몸통·머리·바닥선 고정 · 다리만 교차")
    stat_card(sheet, PAD + CELL + GAP, top, "bicycle v62 수치",
              [("Δhair_x", f"{d['dx']:.2f}px", GREEN),
               ("Δscale(√A)", f"{d['dscale']:.2f}%", GREEN),
               ("Δfloor_y", f"{d['dfloor']:.0f}px", GREEN),
               ("Δhead_top", f"{d['dtop']:.0f}px", GREEN),
               ("머리카락 X", "114.50", BLUE),
               ("꼭대기 / 바닥", "183 / 450", BLUE)],
              ["두 컷 모두 같은 중립 원본에서", "다리만 고친 형제 컷 → 공유 변환",
               "1벌로 크기·위치 고정.",
               "②컷은 발끝이 살짝 올라가도", "머리·바닥은 0px 고정."])
    # 안내 메모
    dd = ImageDraw.Draw(sheet)
    x3 = PAD + 2 * (CELL + GAP)
    mx = x3
    notes = ["읽는 법: 480ms 마다 ①↔② 교대 —", "① 앞다리 무릎 접힘 + 뒤다리 쭉(낮게)", "② 뒤다리 무릎 접힘 + 앞다리 쭉",
             "→ 한쪽 무릎이 들어오면 반대 다리가", "길게 펴지는 '자전거 페달' 동작.",
             "· EX_FRAMES.bicycle 2컷 [_1,_2]", "· bicycle_3.webp 삭제(sw 프리캐시 포함)", "· 고유 프레임 147장 · 65세트 유지"]
    dd.rounded_rectangle([mx + 4, top + 8, mx + CELL * 2 + GAP - 4, top + 30 + 20 * len(notes) + 10], radius=12,
                         fill=(255, 255, 255), outline=(186, 196, 212), width=2)
    yy = top + 18
    for i, t in enumerate(notes):
        dd.text((mx + 14, yy), fit(dd, t, f(12, True) if i == 0 else f(12), CELL * 2 + GAP - 28),
                font=f(12, True) if i == 0 else f(12), fill=TXT if i == 0 else SUB)
        yy += 20

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print("saved", OUT, sheet.size)
    print(f"bicycle: dx={d['dx']:.2f} dscale={d['dscale']:.2f}% floor={d['dfloor']} top={d['dtop']} per={per}")


if __name__ == "__main__":
    main()
