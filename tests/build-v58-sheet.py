#!/usr/bin/env python3
"""CIRCUIT PICK v58 (Patch 1.0.58) 검수용 콘택트 시트 2종

  1) downloads/cp-v58-heeltouch-sheet.png
     · 누워서 발뒤꿈치 터치(heeltouch) 4컷 → 2컷 반복
       EX_FRAMES.heeltouch = [heeltouch_1, heeltouch_2] (기존 그림 그대로 재사용 · 3·4번 컷 제거)
     · ① 준비(손 허리 옆) → ② 같은쪽 손 → 같은쪽 뒤꿈치 터치 → ① → ② … (480ms)
     · 빨간 세로 점선 = 머리카락 중심 X=90 (누운 자세 기준선) · 빨간 가로선 = 바닥선 y=450
  2) downloads/cp-v58-reverselunge-4cut-sheet.png
     · 뒤로 대각선 런지(reverselunge) 6컷 → 4컷 순환
       EX_FRAMES.reverselunge = [_1 서기, _3 왼발 깊은 커시 런지, _1 서기, _5 오른발 깊은 커시 런지(= _3 미러)]
     · 빨간 세로 점선 = 중심선 x=240 · 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT_HT = os.path.join(WS, "downloads", "cp-v58-heeltouch-sheet.png")
OUT_RL = os.path.join(WS, "downloads", "cp-v58-reverselunge-4cut-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

BG = (244, 246, 250)
CHK1, CHK2 = (255, 255, 255), (236, 240, 246)
TXT = (17, 24, 39)
SUB = (71, 85, 105)
GREEN = (22, 101, 52)
BLUE = (30, 64, 175)
RED = (239, 68, 68)
GAP = 10
PAD = 26
HT_AXIS_X = 90.0      # v56 heeltouch 기준: 머리카락 덩어리 중심 X
FLOOR_Y = 450.0


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
    """공백 단위로 maxw 안에 들어오게 줄 나눔"""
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


def panel(sheet, img, x, top0, cell, axis_x, num):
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


# ── 1) heeltouch 2컷 ─────────────────────────────────────────────────────────
def build_heeltouch():
    a = Image.open(os.path.join(EX, "heeltouch_1.webp")).convert("RGBA")
    b = Image.open(os.path.join(EX, "heeltouch_2.webp")).convert("RGBA")
    ma = v56.measure_saved("heeltouch_1")
    mb = v56.measure_saved("heeltouch_2")
    xs = [ma["hair_cx"], mb["hair_cx"]]
    sc = [ma["sqrtA"], mb["sqrtA"]]
    ss = [ma["hair_w"], mb["hair_w"]]
    dx = max(xs) - min(xs)
    dscale = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
    dw = (max(ss) - min(ss)) / (sum(ss) / len(ss)) * 100.0
    dfloor = max(ma["bottom"], mb["bottom"]) - min(ma["bottom"], mb["bottom"])

    aa = np.array(a).astype(int)
    bb = np.array(b).astype(int)
    ch = np.abs(aa - bb).max(axis=2) > 80
    diff_px = int(ch.sum())
    main = ch.copy()
    main[:, :260] = False
    main[:340, :] = False
    main_px = int(main.sum())
    ys, xd = np.where(main)
    bbox = (int(xd.min()), int(ys.min()), int(xd.max()), int(ys.max())) if main_px else (0, 0, 0, 0)

    CELL = 280
    n = 3
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    title_h = 162
    cell_h = CELL + 26 + 22 + 22 + 22
    H = title_h + cell_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 12), "서킷픽 Patch 1.0.58 (v58) — 누워서 발뒤꿈치 터치(heeltouch) 2컷 반복",
           font=f(27, True), fill=TXT)
    d.text((PAD, 52), "빨간 세로 점선 = 머리카락 중심 X=90 (누운 자세 기준선)  ·  빨간 가로선 = 바닥선 y=450  ·  480ms 순환: ①→②→①→②…",
           font=f(15), fill=SUB)
    line1 = (f"고정 드리프트 (저장 WebP 재측정): Δhair_x {dx:.2f}px · Δscale(√면적) {dscale:.2f}% · Δhair_w {dw:.2f}% · "
             f"Δfloor_y {dfloor:.0f}px · 움직임 ①→②: 변경 픽셀 {diff_px:,}px 중 {main_px:,}px이 팔·뒤꿈치 (x {bbox[0]}~{bbox[2]} · y {bbox[1]}~{bbox[3]})")
    EXLINE = "EX_FRAMES.heeltouch = ['img/ex/heeltouch_1.webp', 'img/ex/heeltouch_2.webp']  ·  기존 그림 그대로 재사용(바이트 동일) · 3·4번 컷(_1 재사용 · _3) 제거"
    yy = 76
    for ln in wrap_lines(d, line1, f(14, True), W - PAD * 2):
        d.text((PAD, yy), ln, font=f(14, True), fill=GREEN)
        yy += 21
    for ln in wrap_lines(d, EXLINE, f(13), W - PAD * 2):
        d.text((PAD, yy), ln, font=f(13), fill=SUB)
        yy += 19
    top0 = title_h

    # ① ② ③(바뀐 부분)
    x = PAD
    panel(sheet, a, x, top0, CELL, HT_AXIS_X, "①")
    dd = ImageDraw.Draw(sheet)
    dd.text((x + 2, top0 + CELL + 4), "① 준비 (허리 옆에 손)", font=f(14, True), fill=TXT)
    dd.text((x + 2, top0 + CELL + 26), "heeltouch_1.webp · 손은 뒤꿈치에서 떨어져 바닥", font=f(11), fill=SUB)
    dd.text((x + 2, top0 + CELL + 44), f"hair_x {ma['hair_cx']:.2f} · √A {ma['sqrtA']:.1f} · bottom {ma['bottom']}", font=f(11), fill=GREEN)

    x = PAD + CELL + GAP
    panel(sheet, b, x, top0, CELL, HT_AXIS_X, "②")
    dd = ImageDraw.Draw(sheet)
    dd.text((x + 2, top0 + CELL + 4), "② 같은쪽 손으로 같은쪽 뒤꿈치 터치", font=f(14, True), fill=TXT)
    dd.text((x + 2, top0 + CELL + 26), "heeltouch_2.webp · 손끝이 뒤꿈치에 닿음", font=f(11), fill=SUB)
    dd.text((x + 2, top0 + CELL + 44), f"hair_x {mb['hair_cx']:.2f} · √A {mb['sqrtA']:.1f} · bottom {mb['bottom']}", font=f(11), fill=GREEN)

    # ③ 바뀐 부분 오버레이
    x = PAD + 2 * (CELL + GAP)
    vis = np.array(b).copy()
    vis[ch] = [239, 68, 68, 235]
    vis_im = Image.fromarray(vis)
    scv = CELL / 480.0
    im = vis_im.resize((CELL, CELL), Image.LANCZOS)
    box = checker(CELL, CELL)
    box.paste(im, (0, 0), im)
    sheet.paste(box, (x, top0))
    dd = ImageDraw.Draw(sheet)
    dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
    fy = top0 + int(FLOOR_Y * scv)
    cx = x + int(round(HT_AXIS_X * scv))
    dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=1)
    dashed_v(dd, cx, top0, top0 + CELL)
    dd.text((x + 5, top0 + 4), "Δ", font=f(19, True), fill=TXT)
    dd.text((x + 2, top0 + CELL + 4), "①→② 바뀐 부분 (빨강)", font=f(14, True), fill=TXT)
    dd.text((x + 2, top0 + CELL + 26), f"{main_px:,}px 변경 · 팔·뒤꿈치 x {bbox[0]}~{bbox[2]} · y {bbox[1]}~{bbox[3]}", font=f(11), fill=SUB)
    dd.text((x + 2, top0 + CELL + 44), "머리·몸통 고정, 팔만 뒤꿈치로 이동", font=f(11), fill=BLUE)

    os.makedirs(os.path.dirname(OUT_HT), exist_ok=True)
    sheet.save(OUT_HT)
    print("saved", OUT_HT, sheet.size)
    print(f"heeltouch drift: dx={dx:.2f}px scale={dscale:.2f}% hair_w={dw:.2f}% floor={dfloor}px diff={diff_px}px main={main_px}px bbox={bbox}")


# ── 2) reverselunge 4컷 ──────────────────────────────────────────────────────
def build_reverselunge():
    v57 = _load("v57", "make-ex-art-v57.py")
    dr = v57.drift()
    per = {p["name"]: p for p in dr["per"]}
    sel = [per["reverselunge_1"], per["reverselunge_3"], per["reverselunge_5"]]
    xs = [p["cx"] for p in sel]
    sc = [p["sqrtA"] for p in sel]
    dx = max(xs) - min(xs)
    dscale = (max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0
    dfloor = max(p["bottom"] for p in sel) - min(p["bottom"] for p in sel)
    dtop = max(p["top"] for p in sel) - min(p["top"] for p in sel)

    a3 = np.array(Image.open(os.path.join(EX, "reverselunge_3.webp")).convert("RGBA")).astype(int)
    a5 = np.array(Image.open(os.path.join(EX, "reverselunge_5.webp")).convert("RGBA")).astype(int)
    mir_diff = float(np.abs(a5 - a3[:, ::-1]).mean())

    CUTS = [
        ("①", "reverselunge_1", "서기 (허리손)", "정면 · 발 어깨너비"),
        ("②", "reverselunge_3", "왼발 깊은 커시 런지", "오른무릎 정면 · 왼무릎 뒤로 내려앉음"),
        ("③", "reverselunge_1", "서기 복귀 (=①)", "① 재사용 · 480ms"),
        ("④", "reverselunge_5", "오른발 깊은 커시 런지 (=② 미러)", "x=240 정확 좌우 반전"),
    ]
    CELL = 220
    n = len(CUTS)
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    title_h = 162
    cell_h = CELL + 26 + 22 + 22
    H = title_h + cell_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 12), "서킷픽 Patch 1.0.58 (v58) — 뒤로 대각선 런지(reverselunge) 4컷 순환",
           font=f(27, True), fill=TXT)
    d.text((PAD, 52), "빨간 세로 점선 = 중심선 x=240  ·  빨간 가로선 = 바닥선 y=450  ·  480ms 순환: ①→②→③(①)→④→①…",
           font=f(15), fill=SUB)
    line1 = (f"고정 드리프트 (저장 WebP 재측정): Δhead_x {dx:.2f}px · Δhead_scale {dscale:.2f}% · "
             f"Δfloor_y {dfloor:.0f}px · Δhead_top {dtop:.0f}px (서기↔런지, 의도) · 미러 ④=② x=240 정확 반전 (mean diff {mir_diff:.2f})")
    EXLINE = ("EX_FRAMES.reverselunge = ['img/ex/reverselunge_1.webp', '…_3.webp', '…_1.webp', '…_5.webp']  ·  중간 동작 _2·_4 제거 · "
              "공통: 머리 중심 X=240 · 머리 크기(√면적) 일치 · 바닥 y=450 · 허리손(정면)")
    yy = 76
    for ln in wrap_lines(d, line1, f(14, True), W - PAD * 2):
        d.text((PAD, yy), ln, font=f(14, True), fill=GREEN)
        yy += 21
    for ln in wrap_lines(d, EXLINE, f(12), W - PAD * 2):
        d.text((PAD, yy), ln, font=f(12), fill=SUB)
        yy += 18
    top0 = title_h
    for i, (num, fn, lab, note) in enumerate(CUTS):
        x = PAD + i * (CELL + GAP)
        im = Image.open(os.path.join(EX, fn + ".webp")).convert("RGBA")
        panel(sheet, im, x, top0, CELL, 240.0, num)
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top0 + CELL + 4), fit(dd, f"{num} {lab}", f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top0 + CELL + 24), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        pp = per[fn]
        metric = f"head_x {pp['cx']:.2f} · √A {pp['sqrtA']:.1f} · bottom {pp['bottom']}"
        dd.text((x + 2, top0 + CELL + 42), fit(dd, metric, f(11), CELL - 4), font=f(11), fill=BLUE if fn.endswith("_5") else GREEN)
    os.makedirs(os.path.dirname(OUT_RL), exist_ok=True)
    sheet.save(OUT_RL)
    print("saved", OUT_RL, sheet.size)
    print(f"reverselunge drift: dx={dx:.2f}px scale={dscale:.2f}% floor={dfloor}px top={dtop}px mirror_diff={mir_diff:.3f}")


if __name__ == "__main__":
    build_heeltouch()
    build_reverselunge()
