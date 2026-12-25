#!/usr/bin/env python3
"""CIRCUIT PICK v51 (Patch 1.0.51) 검수용 콘택트 시트 → downloads/cp-v51-sheet.png

  · 제자리 스텝 터치(허리손) 4프레임 순환: 중앙 → 왼발 옆딛기 → 중앙 → 오른발(반전)
  · 초급 마지막 10종목: 정적 1컷 3종 + 2컷 7세트
  · 빨간 선 = 세로 중심선 x=240 / 바닥선 y=450, 파란 점선 = 1번 컷 머리 꼭대기 y
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v51-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v51", os.path.join(ROOT, "tests", "make-ex-art-v51.py"))
v51 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v51)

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
STEPTOUCH_ROW = (
    "제자리 스텝 터치 (허리손 재디자인)", "steptouch",
    ["① 중앙 (모아서기)", "② 왼발 옆딛기", "① 중앙", "③ 오른발 (② 반전)"],
    ["steptouch_1", "steptouch_2", "steptouch_1", "steptouch_3"],
    "허리손 · 왼발 옆딛기 ②를 중심선 반전 → ③ · 480ms 순환",
)

ROWS = [
    ("발뒤꿈치 엉덩이 차기", "buttkick", ["① 시작", "② 반전"], ["buttkick_1", "buttkick_2"], "허리손 · 좌우 대칭 반전"),
    ("제자리 잔발 뛰기", "fastfeet", ["① 시작", "② 반전"], ["fastfeet_1", "fastfeet_2"], "허리손 · 좌우 대칭 반전"),
    ("제자리 가위 뛰기", "scissorhop", ["① 시작", "② 반전"], ["scissorhop_1", "scissorhop_2"], "허리손 · 좌우 대칭 반전"),
    ("어깨 터치 제자리 행진", "shouldermarch", ["① 왼 무릎", "② 반전"], ["shouldermarch_1", "shouldermarch_2"], "어깨 터치 · 좌우 대칭 반전"),
    ("제자리 체인지 스텝", "changestep", ["① 겨루기 준비", "② 반전"], ["changestep_1", "changestep_2"], "주먹 가드 · 좌우 대칭 반전"),
    ("앉아서 다리 교차 차기", "flutterkick", ["① 먼 다리 위", "② 가까운 다리 위"], ["flutterkick_1", "flutterkick_2"], "옆모습 · 머리 X·크기 고정 · 바닥선 450"),
    ("무릎 대고 팔굽혀펴기", "kneepushup", ["① 팔 펴기", "② 가슴 내리기"], ["kneepushup_1", "kneepushup_2"], "옆모습 · 머리 X·크기 고정 · 바닥선 450 · ΔY 57px 는 내려가는 동작"),
    ("네발기기 팔·다리 뻗기", "birddog", ["정적 1컷"], ["birddog"], "1컷 홀드 · 가로 최대 440"),
    ("팔 크게 돌리기", "armcircle", ["정적 1컷"], ["armcircle"], "1컷 홀드 · 키 432 (머리 18 · 발 450)"),
    ("누워서 무릎 당기기", "lyingkneetuck", ["정적 1컷"], ["lyingkneetuck"], "1컷 홀드 · 가로 최대 440"),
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


def make_block(sid, name, labels, files, note, drift=True):
    n = len(files)
    bw = n * CELL + (n - 1) * GAP
    bh = LBL_H + SUB_H + CELL + 22
    blk = Image.new("RGB", (bw, bh), (255, 255, 255))
    d = ImageDraw.Draw(blk)
    d.text((2, 0), name, font=f(18, True), fill=TXT)
    nw = d.textlength(name, font=f(18, True))
    d.text((2 + nw + 8, 6), sid, font=f(12), fill=SUB)
    if drift and len(files) > 1:
        dr = v51.drift_of(files)
        line = f"Δ머리X {dr['dx']:.1f}px · Δ머리Y {dr['dy']:.1f}px · Δ크기 {dr['dscale']:.2f}% · Δ바닥 {dr['dfloor']:.1f}px"
        d.text((2, 22), fit(d, line, f(12), bw - 4), font=f(12, True), fill=GREEN)
    elif note:
        d.text((2, 22), fit(d, note, f(12), bw - 4), font=f(12, True), fill=GREEN)
    top0 = LBL_H + SUB_H - 6
    for i, fn in enumerate(files):
        im = Image.open(os.path.join(EX, fn + ".webp")).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
        box = checker(CELL, CELL)
        box.paste(im, (0, 0), im)
        x = i * (CELL + GAP)
        blk.paste(box, (x, top0))
        dd = ImageDraw.Draw(blk)
        dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
        fy = top0 + int(v51.FLOOR_Y * SC)
        cx = x + int(round(v51.CX * SC))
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
    st = make_block(STEPTOUCH_ROW[1], STEPTOUCH_ROW[0], STEPTOUCH_ROW[2], STEPTOUCH_ROW[3], STEPTOUCH_ROW[4])
    COLS = 3
    col_w = 2 * CELL + GAP + 26
    W = PAD * 2 + COLS * col_w - 26
    title_h = 104
    row_h = LBL_H + SUB_H - 6 + CELL + 22 + 16
    rows_grid = (len(blocks) + COLS - 1) // COLS
    H = title_h + row_h + 14 + rows_grid * row_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 12), "서킷픽 Patch 1.0.51 (v51) — 스텝 터치 '허리손' 재디자인 + 초급 마지막 이모지 10종 완성", font=f(28, True), fill=TXT)
    d.text((PAD, 52), "빨간 세로 점선 = 중심선 x=240  ·  빨간 가로선 = 바닥선 y=450  ·  초록 숫자 = 저장된 WebP 재측정 드리프트", font=f(15), fill=SUB)
    d.text((PAD, 74), "초급 32/32 전부 일러스트 완성 · 전체 일러스트 54/76 (남은 이모지 22) · 정적 1컷 3 + 2컷 5세트 + 스텝 터치 3컷 + 옆모습 2세트", font=f(15), fill=SUB)
    sheet.paste(st, (PAD, title_h))
    # 범례 박스 (스텝터치 오른쪽)
    leg_x = PAD + st.width + 24
    leg_w = W - PAD - leg_x
    leg_h = row_h - 16
    d.rounded_rectangle([leg_x, title_h, leg_x + leg_w - 1, title_h + leg_h - 1], radius=14, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    lx, ly = leg_x + 16, title_h + 12
    d.text((lx, ly), "어떻게 맞췄나 (v51)", font=f(17, True), fill=TXT)
    ly += 28
    for ln in [
        "· 좌우 대칭 5세트(발뒤꿈치 차기·잔발·가위·어깨 행진·체인지 스텝):",
        "  마스터 1장을 키 432(머리 18·발 450·머리 중심 240)로 정규화 후",
        "  2번 컷 = 중심선(x=239.5) 기준 정확히 좌우 반전 → 드리프트 0px.",
        "· 스텝 터치: 중앙(서기) 기준으로 왼발 옆딛기의 머리 크기·머리 X·발바닥을 맞추고",
        "  오른발 컷은 왼발 컷을 반전. 허리손(양손 허리)으로 통일.",
        "· 옆모습 2세트(다리 교차 차기·무릎 팔굽혀펴기): 머리 크기(√면적)와 머리 X,",
        "  바닥선 450 을 맞춰 몸이 제자리에서 움직이도록 함.",
        "· 정적 3종(버드독·팔 돌리기·무릎 당기기): 1컷 크리스프 홀드, 최대 변 440.",
    ]:
        d.text((lx, ly), ln, font=f(13), fill=SUB)
        ly += 19
    y0 = title_h + row_h + 14
    for i, blk in enumerate(blocks):
        cx = PAD + (i % COLS) * col_w
        cy = y0 + (i // COLS) * row_h
        sheet.paste(blk, (cx, cy))
    sheet.save(OUT)
    print("saved", OUT, sheet.size)


if __name__ == "__main__":
    main()
