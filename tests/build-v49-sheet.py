#!/usr/bin/env python3
"""CIRCUIT PICK v49 검수용 콘택트 시트 → downloads/cp-v49-sheet.png"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v49-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

CELL = 300
PAD = 18
LBL = 46
HDR = 64
BG = (246, 247, 250)
CHK1, CHK2 = (255, 255, 255), (232, 236, 243)
TXT = (17, 24, 39)
SUB = (71, 85, 105)


def f(size, bold=False):
    p = FONT_B if bold and os.path.exists(FONT_B) else FONT
    return ImageFont.truetype(p, size)


def checker(w, h, c=15):
    im = Image.new("RGB", (w, h), CHK1)
    d = ImageDraw.Draw(im)
    for y in range(0, h, c):
        for x in range(0, w, c):
            if ((x // c) + (y // c)) % 2:
                d.rectangle([x, y, x + c - 1, y + c - 1], fill=CHK2)
    return im


def cell(src, label, sub=""):
    im = Image.open(os.path.join(EX, src)).convert("RGBA")
    im.thumbnail((CELL - 16, CELL - 16), Image.LANCZOS)
    box = checker(CELL, CELL)
    ox, oy = (CELL - im.width) // 2, (CELL - im.height) // 2
    box.paste(im, (ox, oy), im)
    out = Image.new("RGB", (CELL, CELL + LBL + (22 if sub else 0)), (255, 255, 255))
    out.paste(box, (0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, CELL - 1, out.height - 1], outline=(203, 213, 225), width=2)
    bf = f(21, True)
    tw = d.textlength(label, font=bf)
    d.text(((CELL - tw) / 2, CELL + 9), label, font=bf, fill=TXT)
    if sub:
        sf = f(15)
        sw = d.textlength(sub, font=sf)
        d.text(((CELL - sw) / 2, CELL + LBL + 2), sub, font=sf, fill=SUB)
    return out


def row(images, title=None):
    w = len(images) * CELL + (len(images) - 1) * PAD
    h = max(i.height for i in images) + (HDR if title else 0)
    out = Image.new("RGB", (max(w, 900), h), BG)
    d = ImageDraw.Draw(out)
    y = 0
    if title:
        d.text((4, 14), title, font=f(28, True), fill=TXT)
        y = HDR
    x = 0
    for im in images:
        out.paste(im, (x, y))
        x += CELL + PAD
    return out


W = 2000
sections = []

# 1) jog 수정
sections.append(row([
    cell("jog.webp", "제자리 달리기 (기존 jog.webp)", "오른팔↑ · 왼무릎↑"),
    cell("jog_1.webp", "제자리 달리기 (새 jog_1.webp)", "왼팔↑ · 오른무릎↑ (반대)"),
], "① 제자리 달리기 (jog) 수정 — 반대 발·반대 팔"))

# 2) 정적 1컷 홀드 6종
sections.append(row([
    cell("horsestance.webp", "기마 서기 버티기", "horsestance · 정적 1컷"),
    cell("kneeplank.webp", "무릎 대고 플랭크", "kneeplank · 정적 1컷"),
    cell("onelegbalance.webp", "한 발 들고 균형 잡기", "onelegbalance · 정적 1컷"),
    cell("deephold.webp", "제자리 쪼그려 앉아 버티기", "deephold · 정적 1컷"),
    cell("kickhold.webp", "무릎 들고 버티기", "kickhold · 정적 1컷"),
    cell("chestlift.webp", "엎드려 손 떼고 가슴 들기", "chestlift · 정적 1컷"),
], "② 새 정적 1컷 홀드 6종 (초급) — 동작 없이 한 장 고정"))

# 3) 동적 2컷 5세트
pairs = [
    ("highknee_slow", "무릎 높이 들기", "왼무릎↑ · 오른팔↑", "오른무릎↑ · 왼팔↑"),
    ("spotpunch", "제자리 주먹 지르기", "왼팔 지르기 · 오른주먹 허리", "오른팔 지르기 · 왼주먹 허리"),
    ("lowblock", "아래막기", "왼팔 아래막기 · 오른주먹 허리", "오른팔 아래막기 · 왼주먹 허리"),
    ("midblock", "몸통막기", "왼팔 몸통막기 · 오른주먹 허리", "오른팔 몸통막기 · 왼주먹 허리"),
    ("highblock", "얼굴막기", "왼팔 얼굴막기 · 오른주먹 허리", "오른팔 얼굴막기 · 왼주먹 허리"),
]
sec3 = [
    row([cell(f"{pid}_1.webp", f"{name} ①", s1), cell(f"{pid}_2.webp", f"{name} ②", s2)],
        "③ 동적 2컷 애니메이션 5세트 (초급) — 480ms 순환 (①→②)" if i == 0 else None)
    for i, (pid, name, s1, s2) in enumerate(pairs)
]

all_rows = sections + sec3
width = max(s.width for s in all_rows)
title_h = 96
total_h = title_h + sum(s.height + 26 for s in all_rows) + 20
sheet = Image.new("RGB", (width + 32, total_h), BG)
d = ImageDraw.Draw(sheet)
d.text((16, 18), "서킷픽 v49 (Patch 1.0.49) — 2단계-B 초급 캐릭터 그림 검수 시트", font=f(38, True), fill=TXT)
y = title_h
for s in all_rows:
    sheet.paste(s, (16, y))
    y += s.height + 26

sheet.save(OUT)
print("saved", OUT, sheet.size)
