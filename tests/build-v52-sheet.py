#!/usr/bin/env python3
"""CIRCUIT PICK v52 (Patch 1.0.52) 검수용 콘택트 시트 → downloads/cp-v52-sheet.png

  · 제자리 잔발 뛰기(넓고 낮은 자세 · 허리손) — 영상 기준 재디자인
  · 제자리 가위 뛰기(고정 옆모습 오른쪽 보기 · 허리손) — 영상 기준 재디자인
  · 중급 마지막 이모지 8종: 빠른 하이니 · 스텝 버피(3컷) · 싱글 브릿지 · 제자리 뒤로 런지 ·
    스쿼트 펄스 · 플랭크 업다운 · 누워서 발뒤꿈치 터치 · 높게 앞차기
  · 빨간 선 = 세로 중심선 x=240 / 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v52-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v52", os.path.join(ROOT, "tests", "make-ex-art-v52.py"))
v52 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v52)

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
    ("제자리 잔발 뛰기 (영상 기준 재디자인)", "fastfeet",
     ["① 넓고 낮은 자세 · 오른발 뒤꿈치 살짝", "② 반전 · 왼발 뒤꿈치 살짝"],
     ["fastfeet_1", "fastfeet_2"], "허리손 · 넓은 스탠스 · 무릎 깊게 굽힘 · 발끝으로 · 좌우 반전"),
    ("제자리 가위 뛰기 (영상 기준 재디자인)", "scissorhop",
     ["① 앞다리 오른발 · 뒷발 바닥", "② 뒷다리 왼발 · 뒤꿈치 높이"],
     ["scissorhop_1", "scissorhop_2"], "고정 옆모습(오른쪽 보기) · 허리손 · 얕은 무릎 · 반전 없음"),
    ("빠른 하이니", "highknee_fast",
     ["① 오른 무릎 (왼 주먹 앞)", "② 반전 (왼 무릎)"],
     ["highknee_fast_1", "highknee_fast_2"], "무릎 허리 위로 · 달리기 팔 펌핑 · 좌우 반전"),
    ("스텝 버피", "stepburpee",
     ["① 서기", "② 스쿼트 · 손 바닥", "③ 스텝 플랭크"],
     ["stepburpee_1", "stepburpee_2", "stepburpee_3"], "고정 옆모습(오른쪽) · 머리 크기 일치 · 바닥 450"),
    ("싱글 브릿지", "singlebridge",
     ["정적 1컷"],
     ["singlebridge"], "한 발 바닥 · 다른 다리 45° 위로 · 엉덩이 높이"),
    ("제자리 뒤로 런지", "revlunge_straight",
     ["① 서기 (허리손)", "② 뒤로 디디고 90°"],
     ["revlunge_straight_1", "revlunge_straight_2"], "고정 옆모습(오른쪽) · 허리손 · 뒤 무릎 바닥 바로 위"),
    ("스쿼트 펄스", "squatpulse",
     ["① 낮은 스쿼트", "② 30px 더 내려앉은 펄스"],
     ["squatpulse_1", "squatpulse_2"], "허리손 · 머리 X·크기 고정 · 머리만 30px 아래로"),
    ("플랭크 업다운", "plankupdown",
     ["① 팔뚝 플랭크", "② 팔 편 하이 플랭크"],
     ["plankupdown_1", "plankupdown_2"], "고정 옆모습(오른쪽) · 발끝 X·바닥 450 · 머리 크기 일치"),
    ("누워서 발뒤꿈치 터치", "heeltouch",
     ["정적 1컷"],
     ["heeltouch"], "누워 무릎 굽히고 상체 살짝 · 손이 발뒤꿈치로"),
    ("높게 앞차기", "highfrontkick",
     ["① 무릎 챔버 · 주먹 가드", "② 높은 앞차기 · 앞축"],
     ["highfrontkick_1", "highfrontkick_2"], "고정 옆모습(오른쪽) · 발차기 발 머리 높이 · 주먹 가드"),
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
    if len(files) > 1:
        if sid == "stepburpee":
            df = [files[0], files[1]]
        else:
            df = files
        dr = v52.drift_of(df, mirror=sid in v52.MIRROR_IDS)
        line = f"Δ머리X {dr['dx']:.1f}px · Δ머리Y {dr['dy']:.1f}px · Δ크기 {dr['dscale']:.2f}% · Δ바닥 {dr['dfloor']:.1f}px"
        if sid in v52.MIRROR_IDS:
            line = "좌우 반전(중심선 대칭) → " + line
        d.text((2, 22), fit(d, line, f(12), bw - 4), font=f(12, True), fill=GREEN)
    elif note:
        d.text((2, 22), fit(d, note, f(12), bw - 4), font=f(12, True), fill=GREEN)
    if note and len(files) > 1:
        pass
    top0 = LBL_H + SUB_H - 6
    for i, fn in enumerate(files):
        im = Image.open(os.path.join(EX, fn + ".webp")).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
        box = checker(CELL, CELL)
        box.paste(im, (0, 0), im)
        x = i * (CELL + GAP)
        blk.paste(box, (x, top0))
        dd = ImageDraw.Draw(blk)
        dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
        fy = top0 + int(v52.FLOOR_Y * SC)
        cx = x + int(round(v52.CX * SC))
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
    d.text((PAD, 12), "서킷픽 Patch 1.0.52 (v52) — 잔발·가위뛰기(영상 기준) 재디자인 + 중급 마지막 이모지 8종 완성",
           font=f(28, True), fill=TXT)
    d.text((PAD, 52), "빨간 세로 점선 = 중심선 x=240  ·  빨간 가로선 = 바닥선 y=450  ·  초록 숫자 = 저장된 WebP 재측정 드리프트",
           font=f(15), fill=SUB)
    d.text((PAD, 74), "초급 32/32 · 중급 30/30 전부 일러스트(이모지 0) · 전체 일러스트 62/76 (남은 이모지 14, 모두 상급)",
           font=f(15), fill=SUB)
    for i, blk in enumerate(blocks):
        cx = PAD + (i % COLS) * col_w
        cy = title_h + (i // COLS) * row_h
        sheet.paste(blk, (cx, cy))
    sheet.save(OUT)
    print("saved", OUT, sheet.size)


if __name__ == "__main__":
    main()
