#!/usr/bin/env python3
"""CIRCUIT PICK v57 (Patch 1.0.57) 검수용 콘택트 시트 → downloads/cp-v57-reverselunge-sheet.png

  · 뒤로 대각선 런지(reverselunge) ②↔③ 무릎 각도 자연스럽게 수정
    EX_FRAMES.reverselunge = [_1, _2, _3, _1, _4, _5] (480ms 순환)
  · 빨간 세로 점선 = 중심선 x=240 / 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v57-reverselunge-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v57", os.path.join(ROOT, "tests", "make-ex-art-v57.py"))
v57 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v57)

CELL = 220
GAP = 10
PAD = 26
BG = (244, 246, 250)
CHK1, CHK2 = (255, 255, 255), (236, 240, 246)
TXT = (17, 24, 39)
SUB = (71, 85, 105)
GREEN = (22, 101, 52)
BLUE = (30, 64, 175)
RED = (239, 68, 68)
SC = CELL / 480.0

# (컷 번호, 파일, 라벨, 비고)
CUTS = [
    ("①", "reverselunge_1", "서기 (허리손)", "정면 · 발 어깨너비"),
    ("②", "reverselunge_2", "왼발 뒤 대각선으로 넘기기 (중간)", "왼발 들림 · 오른발목 뒤로"),
    ("③", "reverselunge_3", "깊은 커시 런지 (왼발)", "오른무릎 정면 · 왼무릎 뒤로 내려앉음"),
    ("④", "reverselunge_1", "서기 복귀 (=①)", "① 재사용 · 2컷/3컷 중앙 경유"),
    ("⑤", "reverselunge_4", "오른발 뒤로 넘기기 (=② 미러)", "x=240 정확 좌우 반전"),
    ("⑥", "reverselunge_5", "오른발 깊은 커시 런지 (=③ 미러)", "x=240 정확 좌우 반전"),
]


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


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    dr = v57.drift()
    per = {p["name"]: p for p in dr["per"]}
    n = len(CUTS)
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    title_h = 132
    cell_h = CELL + 26 + 22 + 26
    H = title_h + cell_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 12), "서킷픽 Patch 1.0.57 (v57) — 뒤로 대각선 런지(reverselunge) ②↔③ 무릎 각도 수정",
           font=f(27, True), fill=TXT)
    d.text((PAD, 52), "빨간 세로 점선 = 중심선 x=240  ·  빨간 가로선 = 바닥선 y=450  ·  480ms 순환: ①→②→③→④(①)→⑤→⑥→①…",
           font=f(15), fill=SUB)
    line1 = (f"고정 드리프트 (저장 WebP 재측정): Δhead_x {dr['dx']:.2f}px · Δhead_scale {dr['dscale']:.2f}% · "
             f"Δfloor_y {dr['dfloor']:.2f}px · Δhead_top {dr['dy']:.0f}px (서기↔런지 높이 변화) · 미러 ⑤=②·⑥=③ x=240 정확 반전"
             f" (shift 0px)")
    d.text((PAD, 76), line1, font=f(14, True), fill=GREEN)
    d.text((PAD, 98), "EX_FRAMES.reverselunge = ['img/ex/reverselunge_1.webp', '…_2.webp', '…_3.webp', '…_1.webp', '…_4.webp', '…_5.webp']  ·  "
                      "공통: 머리 중심 X=240 · 머리 크기(√면적) 일치 · 바닥 y=450 · 허리손(정면)",
           font=f(13), fill=SUB)
    top0 = title_h
    for i, (num, fn, lab, note) in enumerate(CUTS):
        x = PAD + i * (CELL + GAP)
        p = os.path.join(EX, fn + ".webp")
        im = Image.open(p).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
        box = checker(CELL, CELL)
        box.paste(im, (0, 0), im)
        sheet.paste(box, (x, top0))
        dd = ImageDraw.Draw(sheet)
        dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
        fy = top0 + int(v57.FLOOR_Y * SC)
        cx = x + int(round(v57.CX * SC))
        dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=1)
        for yy in range(top0, top0 + CELL, 12):
            dd.line([cx, yy, cx, min(yy + 6, top0 + CELL - 1)], fill=RED, width=1)
        dd.text((x + 4, top0 + 4), num, font=f(18, True), fill=TXT)
        # 라벨
        lab_txt = f"{num} {lab}"
        dd.text((x + 2, top0 + CELL + 4), fit(dd, lab_txt, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top0 + CELL + 24), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        pp = per[fn]
        metric = f"head_x {pp['cx']:.2f} · √A {pp['sqrtA']:.1f} · bottom {pp['bottom']}"
        dd.text((x + 2, top0 + CELL + 42), fit(dd, metric, f(11), CELL - 4), font=f(11), fill=BLUE if fn.endswith(("_4", "_5")) else GREEN)
    sheet.save(OUT)
    print("saved", OUT, sheet.size)
    print(f"drift: dx={dr['dx']:.2f}px scale={dr['dscale']:.2f}% floor={dr['dfloor']:.2f}px top={dr['dy']:.0f}px")


if __name__ == "__main__":
    main()
