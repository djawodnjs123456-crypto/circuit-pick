#!/usr/bin/env python3
"""CIRCUIT PICK v59 (Patch 1.0.59) 검수용 콘택트 시트

  downloads/cp-v59-sheet.png
    · row 1  와이드 스쿼트(sumo)         ① 넓게 서기(허리손) ↔ ② 깊은 수모 스쿼트(허리손) — 머리 꼭대기 79px 하강
    · row 2  플랭크 어깨 터치(shouldertap) 4컷 순환 ① 양 손 바닥 → ② 오른손이 왼쪽 어깨 → ③ ① → ④ 왼손이 오른쪽 어깨
    · row 3  누워서 팔다리 교차(deadbug)   4컷 순환 ① 중립 → ② 앞다리 내려옴+먼팔 → ③ ① → ④ 뒷다리 내려옴+가까운팔
  빨간 세로 점선 = 머리(머리카락) 중심 X 기준선 · 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v59-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

BG = (244, 246, 250)
CHK1, CHK2 = (255, 255, 255), (236, 240, 246)
TXT = (17, 24, 39)
SUB = (71, 85, 105)
GREEN = (22, 101, 52)
BLUE = (30, 64, 175)
RED = (239, 68, 68)
GOLD = (180, 83, 9)
GAP = 10
PAD = 26
FLOOR_Y = 450.0
CELL = 250


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v59 = _load("v59", "make-ex-art-v59.py")
v56 = _load("v56", "make-ex-art-v56.py")


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def checker(w, h, c=12):
    im = Image.new("RGB", (w, h), CHK1)
    d = ImageDraw.Draw(im)
    for y in range(0, h, c):
        for x in range(0, w, c):
            if ((x // c) + (y // c)) % 2:
                d.rectangle([x, y, x + c - 1, y + c - 1], fill=CHK2)
    return im


def fit(d, text, font, maxw):
    if d.textlength(text, font=font) <= maxw:
        return text
    while len(text) > 4 and d.textlength(text + "…", font=font) > maxw:
        text = text[:-1]
    return text + "…"


def wrap_lines(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split(" "):
        cand = (cur + " " + w) if cur else w
        if d.textlength(cand, font=font) <= maxw:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def dashed_v(dd, x, y0, y1, color=RED, step=12):
    for yy in range(y0, y1, step):
        dd.line([x, yy, x, min(yy + 6, y1 - 1)], fill=color, width=1)


def dashed_h(dd, x0, x1, y, color=RED, step=12):
    for xx in range(x0, x1, step):
        dd.line([xx, y, min(xx + 6, x1 - 1), y], fill=color, width=1)


def panel(sheet, img, x, top0, axis_x, num, cell=CELL):
    sc = cell / 480.0
    im = img.resize((cell, cell), Image.LANCZOS)
    box = checker(cell, cell)
    box.paste(im, (0, 0), im)
    sheet.paste(box, (x, top0))
    dd = ImageDraw.Draw(sheet)
    dd.rectangle([x, top0, x + cell - 1, top0 + cell - 1], outline=(186, 196, 212), width=2)
    fy = top0 + int(FLOOR_Y * sc)
    cx = x + int(round(axis_x * sc))
    dd.line([x, fy, x + cell - 1, fy], fill=(252, 165, 165), width=1)
    dashed_v(dd, cx, top0, top0 + cell)
    dd.text((x + 5, top0 + 4), num, font=f(19, True), fill=TXT)


def head_top_line(sheet, x, top0, y480, cell=CELL):
    dd = ImageDraw.Draw(sheet)
    sc = cell / 480.0
    yy = top0 + int(round(y480 * sc))
    dashed_h(dd, x + 2, x + cell - 2, yy, color=(37, 99, 235), step=10)
    return yy


def main():
    d = v59.drift()
    su, st, db = d["sumo"], d["shouldertap"], d["deadbug"]
    su1, su2 = su["per"]
    st_ms = {m["name"]: m for m in st["per"]}
    db_ms = {m["name"]: m for m in db["per"]}

    def im(name):
        return Image.open(os.path.join(EX, name + ".webp")).convert("RGBA")

    n = 4
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    # ── 레이아웃 높이 ──
    title_h = 150
    sec_h = 30
    cap_h = 60
    row_h = sec_h + CELL + cap_h + 16
    H = title_h + row_h * 3 + PAD
    sheet = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(sheet)

    dr.text((PAD, 12), "서킷픽 Patch 1.0.59 (v59) — 와이드 스쿼트 · 플랭크 어깨 터치 4컷 · 누워서 팔다리 교차 4컷",
            font=f(25, True), fill=TXT)
    sub = ("빨간 세로 점선 = 머리(머리카락) 중심 X 기준선 (sumo·shouldertap 240/335.5 · deadbug 90)  ·  빨간 가로선 = 바닥선 y=450  ·  480ms 순환  ·  파란 점선 = 머리 꼭대기 높이")
    dr.text((PAD, 48), fit(dr, sub, f(13), W - PAD * 2), font=f(13), fill=SUB)
    lines = [
        (f"sumo  Δhead_x {su['dx']:.2f}px · Δscale {su['dscale']:.2f}% · Δfloor_y {su['dfloor']:.0f}px · Δhead_top {su['dtop']:.0f}px (서기↔깊은 앉기, 의도) — 서기 머리 꼭대기 y={su1['top']} ↔ 앉기 y={su2['top']}",
         GREEN),
        (f"shouldertap  Δhead_x {st['dx']:.2f}px · Δscale {st['dscale']:.2f}% · Δhead_top {st['dtop']:.2f}px (머리 꼭대기 y={st_ms['shouldertap_1']['top']} 그대로) · 짚은 손 접점 그대로 (가까운 손 450 · 먼 손 433)",
         GREEN),
        (f"deadbug  Δhair_x {db['dx']:.2f}px · Δhair_top {db['dtop']:.2f}px · Δfloor_y {db['dfloor']:.0f}px · 머리카락 너비 {db_ms['deadbug_1']['w']}px(기준) · 공유 변환 1벌(스케일 Δ0.00%) — ④ √A {db_ms['deadbug_3']['sqrtA']:.1f}는 팔이 턱을 가려 낮게 측정",
         GREEN),
    ]
    yy = 68
    for t, col in lines:
        dr.text((PAD, yy), fit(dr, t, f(12, True), W - PAD * 2), font=f(12, True), fill=col)
        yy += 20
    dr.text((PAD, yy + 2), "EX_FRAMES.shouldertap = [shouldertap_1, _2, _1, _3] · EX_FRAMES.deadbug = [deadbug_1, _2, _1, _3] · EX_FRAMES.sumo = [sumo_1, _2]  (새 그림 7장 + 중립 deadbug_1 재사용)",
            font=f(11), fill=SUB)

    top = title_h
    # ── row 1: sumo ──
    dr.text((PAD, top + 2), fit(dr, "① 와이드 스쿼트 (sumo) — 넓게 서기(허리손) ↔ 깊은 수모 스쿼트(허리손) · 머리 중심 X=240 · 머리 크기 일치", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    x = PAD
    panel(sheet, im("sumo_1"), x, top, 240.0, "①")
    y1 = head_top_line(sheet, x, top, su1["top"])
    dr = ImageDraw.Draw(sheet)
    dr.text((x + 2, top + CELL + 4), "① 넓게 서기 (허리손)", font=f(13, True), fill=TXT)
    dr.text((x + 2, top + CELL + 23), "sumo_1.webp · 다리 펴고 키 큼", font=f(11), fill=SUB)
    dr.text((x + 2, top + CELL + 40), f"head_x {su1['cx']:.2f} · √A {su1['sqrtA']:.1f} · top {su1['top']} · bottom {su1['bottom']}", font=f(11), fill=GREEN)

    x += CELL + GAP
    panel(sheet, im("sumo_2"), x, top, 240.0, "②")
    y2 = head_top_line(sheet, x, top, su2["top"])
    dr = ImageDraw.Draw(sheet)
    dr.text((x + 2, top + CELL + 4), "② 깊은 수모 스쿼트 (허리손)", font=f(13, True), fill=TXT)
    dr.text((x + 2, top + CELL + 23), "sumo_2.webp · 엉덩이 바닥 가까이", font=f(11), fill=SUB)
    dr.text((x + 2, top + CELL + 40), f"head_x {su2['cx']:.2f} · √A {su2['sqrtA']:.1f} · top {su2['top']} · bottom {su2['bottom']}", font=f(11), fill=GREEN)

    # ③ 높이 비교 (① 파랑 · ② 빨강 겹침)
    x += CELL + GAP
    a = np.array(im("sumo_1")).astype(np.int32)
    b = np.array(im("sumo_2")).astype(np.int32)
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
    dd.text((x + 5, top + 4), "Δ", font=f(19, True), fill=TXT)
    dd.line([x, top + int(FLOOR_Y * CELL / 480), x + CELL - 1, top + int(FLOOR_Y * CELL / 480)], fill=(252, 165, 165), width=1)
    dashed_v(dd, x + int(240 * CELL / 480), top, top + CELL)
    dd.text((x + 2, top + CELL + 4), "①(파랑) ↔ ②(빨강) 높이 비교", font=f(13, True), fill=TXT)
    dd.text((x + 2, top + CELL + 23), f"머리 꼭대기 {su1['top']} → {su2['top']} = {su2['top'] - su1['top']}px 하강", font=f(11, True), fill=GOLD)
    dd.text((x + 2, top + CELL + 40), "바닥선 450 · 머리 중심 X=240 그대로", font=f(11), fill=BLUE)

    # ④ ②의 키 차이 수치
    x += CELL + GAP
    items = [
        ("서기 높이", f"{449 - su1['top']}px"),
        ("앉기 높이", f"{449 - su2['top']}px"),
        ("머리 하강", f"{su2['top'] - su1['top']}px"),
        ("Δscale (√A)", f"{su['dscale']:.2f}%"),
        ("Δhead_x", f"{su['dx']:.2f}px"),
        ("Δfloor_y", f"{su['dfloor']:.0f}px"),
    ]
    dd = ImageDraw.Draw(sheet)
    dd.rounded_rectangle([x + 4, top + 10, x + CELL - 4, top + 150], radius=12, fill=(255, 255, 255), outline=(186, 196, 212), width=2)
    yy2 = top + 20
    for k, v in items:
        dd.text((x + 16, yy2), k, font=f(12), fill=SUB)
        dd.text((x + CELL - 16 - dd.textlength(v, font=f(14, True)), yy2 - 1), v, font=f(14, True), fill=GOLD if k == "머리 하강" else GREEN)
        yy2 += 21
    dd.text((x + 12, top + 162), "①은 서기(다리 거의 폄)·②는 깊은 앉기 —", font=f(11), fill=SUB)
    dd.text((x + 12, top + 178), "허리손·넓은 발·앞모습 동일, 높이만 79px 차.", font=f(11), fill=SUB)

    top += CELL + cap_h + 16
    # ── row 2: shouldertap ──
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "② 플랭크 어깨 터치 (shouldertap) — 4컷 순환: ① 양 손 바닥(중립) → ② 오른손이 왼쪽 어깨 → ③ ① → ④ 왼손이 오른쪽 어깨 · 머리 중심 X=335.5", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    st_cuts = [("shouldertap_1", "① 양 손 바닥 (중립)", "shouldertap_1.webp · 두 손 다 바닥에", "중립"),
               ("shouldertap_2", "② 오른손 → 왼쪽 어깨", "shouldertap_2.webp · 왼손으로 버팀", "오른손"),
               ("shouldertap_1", "③ ① 재사용 (양 손 바닥)", "shouldertap_1.webp · 480ms", "중립"),
               ("shouldertap_3", "④ 왼손 → 오른쪽 어깨", "shouldertap_3.webp · 오른손으로 버팀", "왼손")]
    for i, (nm, lab, note, tag) in enumerate(st_cuts):
        x = PAD + i * (CELL + GAP)
        panel(sheet, im(nm), x, top, 335.5, "①②③④"[i])
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        m = st_ms[nm]
        col = BLUE if nm == "shouldertap_1" else GOLD
        dd.text((x + 2, top + CELL + 40), fit(dd, f"head_x {m['cx']:.2f} · top {m['top']} · √A {m['sqrtA']:.1f} · bottom {m['bottom']}", f(11), CELL - 4), font=f(11), fill=col)
    top += CELL + cap_h + 16

    # ── row 3: deadbug ──
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "③ 누워서 팔다리 교차 (deadbug) — 4컷: ① 중립 → ② 앞다리 내려옴+먼팔 → ③ ① → ④ 뒷다리 내려옴+가까운팔 · 머리카락 X=90", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    db_cuts = [("deadbug_1", "① 중립 (양팔 ↑ · 양무릎 탁상)", "deadbug_1.webp · 기존 중립 그대로", "중립"),
               ("deadbug_2", "② 앞다리 ↓ + 먼팔 머리 위", "deadbug_2.webp · 앞다리 바닥 가까이", "앞다리"),
               ("deadbug_1", "③ ① 재사용 (중립)", "deadbug_1.webp · 480ms", "중립"),
               ("deadbug_3", "④ 뒷다리 ↓ + 가까운팔 머리 위", "deadbug_3.webp · 뒷다리 바닥 가까이", "뒷다리")]
    for i, (nm, lab, note, tag) in enumerate(db_cuts):
        x = PAD + i * (CELL + GAP)
        panel(sheet, im(nm), x, top, 90.0, "①②③④"[i])
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        m = db_ms[nm]
        col = BLUE if nm == "deadbug_1" else GOLD
        dd.text((x + 2, top + CELL + 40), fit(dd, f"hair_x {m['cx']:.2f} · top {m['top']} · √A {m['sqrtA']:.1f} · bottom {m['bottom']}", f(11), CELL - 4), font=f(11), fill=col)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print("saved", OUT, sheet.size)
    print(f"sumo: dx={su['dx']:.2f} scale={su['dscale']:.2f}% floor={su['dfloor']} top={su['dtop']}")
    print(f"shouldertap: dx={st['dx']:.2f} scale={st['dscale']:.2f}% top={st['dtop']} bottoms={[m['bottom'] for m in st['per']]}")
    print(f"deadbug: dx={db['dx']:.2f} width={db['dw']:.2f}% top={db['dtop']} floor={db['dfloor']}")


if __name__ == "__main__":
    main()
