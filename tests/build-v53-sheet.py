#!/usr/bin/env python3
"""CIRCUIT PICK v53 (Patch 1.0.53 — 피날레) 검수용 콘택트 시트 → downloads/cp-v53-sheet.png

  · 상급 마지막 이모지 14종목 (전 프레임 29장) → 전체 76/76 종목 100% 일러스트
  · 빨간 세로 점선 = 세로 중심선 x=240 / 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v53-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v53", os.path.join(ROOT, "tests", "make-ex-art-v53.py"))
v53 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v53)

CELL = 236
GAP = 8
PAD = 26
LBL_H = 30
SUB_H = 22
BG = (244, 246, 250)
CHK1, CHK2 = (255, 255, 255), (236, 240, 246)
TXT = (17, 24, 39)
SUB = (71, 85, 105)
GREEN = (22, 101, 52)
SC = CELL / 480.0

# (제목, 세트 id, 프레임 라벨들, 파일들, 비고)
ROWS = [
    ("반버피", "halfburpee",
     ["① 깊은 스쿼트 · 손 바닥", "② 하이 플랭크"],
     ["halfburpee_1", "halfburpee_2"], "고정 옆모습(오른쪽) · 머리 크기 일치 · 바닥 450"),
    ("스파이더 클라이머", "spiderclimber",
     ["① 무릎 팔 바깥으로 당기기", "② 하이 플랭크"],
     ["spiderclimber_1", "spiderclimber_2"], "고정 옆모습(오른쪽) · 발끝 X 공유 · 바닥 450"),
    ("제자리 스타 점프", "starjump",
     ["① 웅크린 준비 자세", "② 공중 별 모양 X 점프"],
     ["starjump_1", "starjump_2"], "정면 · 머리 X 240 · 공중 컷 머리 꼭대기 18"),
    ("제자리 개구리 점프", "frogjump",
     ["① 개구리 스쿼트 · 손끝 바닥", "② 위로 쭉 뛰어오르기"],
     ["frogjump_1", "frogjump_2"], "정면 3/4 · 머리 X 240 · 공중 컷 머리 꼭대기 18"),
    ("와이드 스쿼트 점프", "widejumpsquat",
     ["① 넓은 수모 스쿼트 (허리손)", "② 공중 점프 (허리손)"],
     ["widejumpsquat_1", "widejumpsquat_2"], "정면 · 허리손 · 머리 X 240 · 공중 컷 머리 꼭대기 18"),
    ("점프 런지", "jumplunge",
     ["① 깊은 런지 (허리손)", "② 공중 가위 런지 (허리손)"],
     ["jumplunge_1", "jumplunge_2"], "고정 옆모습(오른쪽) · 허리손 · 공중 컷 머리 꼭대기 18"),
    ("니턱 점프", "tuckjump",
     ["① 쿼터 스쿼트 준비", "② 무릎 가슴에 턱 · 손으로 무릎"],
     ["tuckjump_1", "tuckjump_2"], "정면 3/4 · 머리 X 240 · 공중 컷 머리 꼭대기 18"),
    ("한 발 스쿼트", "pistolsquat",
     ["① 한 발로 서기 · 팔 앞으로", "② 한 발 깊은 스쿼트 · 다리 앞으로 수평"],
     ["pistolsquat_1", "pistolsquat_2"], "3/4 옆모습(오른쪽) · 머리 X 240 · 바닥 450"),
    ("다이아몬드 푸쉬업", "diamondpush",
     ["① 팔 편 하이 플랭크 · 손 세모", "② 팔꿈치 굽혀 가슴 가까이"],
     ["diamondpush_1", "diamondpush_2"], "높은 3/4 정면 옆 · 발끝 X 공유 · 바닥 450"),
    ("파이크 푸쉬업", "pikepush",
     ["① 엉덩이 높은 V자", "② 팔꿈치 굽혀 정수리 바닥 가까이"],
     ["pikepush_1", "pikepush_2"], "고정 옆모습(오른쪽) · 발끝 X 공유 · 머리는 머리카락으로 일치"),
    ("슬로우 푸쉬업", "slowpush",
     ["① 하이 플랭크 (팔 폄)", "② 바닥 직전 아주 낮게 버티기"],
     ["slowpush_1", "slowpush_2"], "고정 옆모습(오른쪽) · 발끝 X 공유 · 바닥 450"),
    ("잭나이프", "jackknife",
     ["① 누워서 팔·다리 쭉 뻗기", "② V자 접기 · 손이 발끝으로"],
     ["jackknife_1", "jackknife_2"], "고정 옆모습 · 가로 중심 240 · 바닥 450"),
    ("연속 이단 앞차기", "doublefrontkick",
     ["① 앞차기 · 주먹 가드", "② 공중 이단 앞차기 · 주먹 가드"],
     ["doublefrontkick_1", "doublefrontkick_2"], "고정 옆모습(오른쪽) · 머리 X 240 · 공중 컷 머리 꼭대기 18"),
    ("버피 + 앞차기 콤보", "burpeefrontkick",
     ["① 스쿼트 · 손 바닥", "② 하이 플랭크", "③ 일어나 앞차기 · 주먹 가드"],
     ["burpeefrontkick_1", "burpeefrontkick_2", "burpeefrontkick_3"], "고정 옆모습(오른쪽) · 머리 크기 일치 · 바닥 450"),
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


def make_block(sid, name, labels, files, note):
    n = len(files)
    bw = n * CELL + (n - 1) * GAP
    bh = LBL_H + SUB_H + CELL + 22
    blk = Image.new("RGB", (bw, bh), (255, 255, 255))
    d = ImageDraw.Draw(blk)
    d.text((2, 0), name, font=f(18, True), fill=TXT)
    nw = d.textlength(name, font=f(18, True))
    d.text((2 + nw + 8, 6), sid, font=f(12), fill=SUB)
    dr = v53.drift_of(sid)
    if dr is not None:
        line = f"Δ머리X {dr['dx']:.1f}px · Δ머리Y {dr['dy']:.1f}px · Δ크기 {dr['dscale']:.2f}% · Δ바닥 {dr['dfloor']:.1f}px"
        if dr["meas"] == "hair":
            line = "머리카락 기준 → " + line
        d.text((2, 22), fit(d, line, f(12), bw - 4), font=f(12, True), fill=GREEN)
    top0 = LBL_H + SUB_H - 6
    for i, fn in enumerate(files):
        im = Image.open(os.path.join(EX, fn + ".webp")).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
        box = checker(CELL, CELL)
        box.paste(im, (0, 0), im)
        x = i * (CELL + GAP)
        blk.paste(box, (x, top0))
        dd = ImageDraw.Draw(blk)
        dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
        fy = top0 + int(v53.FLOOR_Y * SC)
        cx = x + int(round(v53.CX * SC))
        dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=1)
        for yy in range(top0, top0 + CELL, 12):
            dd.line([cx, yy, cx, min(yy + 6, top0 + CELL - 1)], fill=(248, 113, 113), width=1)
        lab = f"{labels[i] if i < len(labels) else fn}"
        lf = f(13)
        lw = dd.textlength(lab, font=lf)
        dd.text((x + (CELL - lw) / 2, top0 + CELL + 3), lab, font=lf, fill=SUB)
    return blk


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    blocks = [make_block(sid, name, labels, files, note) for (name, sid, labels, files, note) in ROWS]
    COLS = 2
    col_w = 3 * CELL + 2 * GAP + 26
    W = PAD * 2 + COLS * col_w - 26
    title_h = 104
    row_h = LBL_H + SUB_H - 6 + CELL + 22 + 16
    rows_grid = (len(blocks) + COLS - 1) // COLS
    H = title_h + rows_grid * row_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 12), "서킷픽 Patch 1.0.53 (v53 · 피날레) — 상급 마지막 이모지 14종목 완성 → 76/76 올클리어",
           font=f(28, True), fill=TXT)
    d.text((PAD, 52), "빨간 세로 점선 = 중심선 x=240  ·  빨간 가로선 = 바닥선 y=450  ·  초록 숫자 = 저장된 WebP 재측정 드리프트",
           font=f(15), fill=SUB)
    d.text((PAD, 74), "초급 32/32 · 중급 30/30 · 상급 30/30 — 전체 76/76 일러스트 완성 (남은 이모지 0) · 애니메이션 44세트",
           font=f(15), fill=SUB)
    for i, blk in enumerate(blocks):
        cx = PAD + (i % COLS) * col_w
        cy = title_h + (i // COLS) * row_h
        sheet.paste(blk, (cx, cy))
    sheet.save(OUT)
    print("saved", OUT, sheet.size)


if __name__ == "__main__":
    main()
