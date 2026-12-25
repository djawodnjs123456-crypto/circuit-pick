#!/usr/bin/env python3
"""CIRCUIT PICK v50 (Patch 1.0.50) 검수용 콘택트 시트 → downloads/cp-v50-check-sheet.png

17종 애니메이션의 대표 컷 쌍을 나란히 놓고
  · 빨간 가로선 = 바닥선 y=450
  · 빨간 세로선 = 세로 중심선 x=240
  · 파란 점선 = 1번 컷 머리 꼭대기 y
  · 세트 제목 옆 = 고정 전 → 후 드리프트(Δ머리X·Δ머리Y·Δ크기%·Δ바닥Y)
를 한 장에 담는다.
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v50-check-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v50", os.path.join(ROOT, "tests", "make-ex-art-v50.py"))
v50 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v50)

# (세트 id, 한글 이름, 프레임들, 비고)
ROWS = [
    ("burpee", "버피테스트", ["burpee_1", "burpee_2", "burpee_3"], "4단계 1→2→1→3 · 자세 3종(스쿼트·플랭크·점프) — 머리 크기만 일치, ΔX·ΔY 는 동작"),
    ("jumpsquat", "점프 스쿼트", ["jumpsquat_1", "jumpsquat"], "B · 공중 컷은 머리 꼭대기 18 고정 → 발 10px 공중"),
    ("toetap", "발끝 톡톡 (정면)", ["toetap_1", "toetap_2"], "A · 중심선(x=240) 완전 반전"),
    ("jog", "제자리 달리기", ["jog", "jog_1"], "A · 중심선(x=240) 완전 반전"),
    ("jumpingjack", "팔벌려높이뛰기", ["jumpingjack_1", "jumpingjack"], "B · 머리 X·크기 고정, 발 450 · ΔY 2px 는 몸 펴짐"),
    ("steptouch", "제자리 스텝 터치", ["steptouch_1", "steptouch"], "B · 머리 X·크기 고정, 발 450 · ΔY 3px 는 옆 굽히기"),
    ("squat", "스쿼트 (앉았다 일어나기)", ["squat_1", "squat"], "B · 머리 X·크기 고정, 발 450 · ΔY 70px 는 앉는 동작"),
    ("calf", "까치발 들기", ["calf_1", "calf"], "B · 머리 X·크기 고정, 발 450 · ΔY 47px 는 까치발+손 올리기"),
    ("frontkick", "앞차기", ["frontkick_1", "frontkick"], "B · 머리 X·크기 고정, 발 450"),
    ("highknee_slow", "무릎 높이 들기", ["highknee_slow_1", "highknee_slow_2"], "A · 중심선(x=240) 완전 반전"),
    ("spotpunch", "제자리 주먹 지르기", ["spotpunch_1", "spotpunch_2"], "A · 중심선(x=240) 완전 반전"),
    ("lowblock", "아래막기", ["lowblock_1", "lowblock_2"], "A · 중심선(x=240) 완전 반전"),
    ("midblock", "몸통막기", ["midblock_1", "midblock_2"], "A · 중심선(x=240) 완전 반전"),
    ("highblock", "얼굴막기", ["highblock_1", "highblock_2"], "A · 중심선(x=240) 완전 반전"),
    ("bridge", "엉덩이 들기 (브릿지)", ["bridge_1", "bridge"], "C · 머리·어깨·발 고정, 엉덩이만 들기"),
    ("superman", "엎드려 팔다리 들기", ["superman_1", "superman"], "C · 머리 크기·허리(벨트) X 고정 · ΔX·ΔY 108px 는 아치 동작"),
    ("crunch", "윗몸 말아올리기", ["crunch_1", "crunch"], "C · 머리 크기·발·엉덩이 바닥 고정 · ΔX·ΔY 는 말아올리기"),
]

CELL = 262
GAP = 8
PAD = 26
LBL_H = 30
SUB_H = 38
BG = (244, 246, 250)
CHK1, CHK2 = (255, 255, 255), (236, 240, 246)
TXT = (17, 24, 39)
SUB = (71, 85, 105)
RED = (239, 68, 68)
BLUE = (37, 99, 235)

SC = CELL / 480.0


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def checker(w, h, c=14):
    im = Image.new("RGB", (w, h), CHK1)
    d = ImageDraw.Draw(im)
    for y in range(0, h, c):
        for x in range(0, w, c):
            if ((x // c) + (y // c)) % 2:
                d.rectangle([x, y, x + c - 1, y + c - 1], fill=CHK2)
    return im


def drift(sid, files):
    sets = dict(v50.SETS)
    fl = sets[sid]
    before = v50.drift_of(fl, v50.SRC_DIR)
    after = v50.drift_of(fl, v50.OUT_DIR)
    return before, after


def fmt(d):
    return f"ΔX {d['dx']:.1f}px · ΔY {d['dy']:.1f}px · Δ크기 {d['dscale']:.2f}% · Δ바닥 {d['dfloor']:.1f}px"


def fit(d, text, font, maxw):
    if d.textlength(text, font=font) <= maxw:
        return text
    while len(text) > 4 and d.textlength(text + "…", font=font) > maxw:
        text = text[:-1]
    return text + "…"


def make_block(sid, name, frames, note):
    before, after = drift(sid, frames)
    n = len(frames)
    bw = n * CELL + (n - 1) * GAP
    bh = LBL_H + SUB_H + CELL + 20
    blk = Image.new("RGB", (bw, bh), (255, 255, 255))
    d = ImageDraw.Draw(blk)
    # 1행: 제목 + id
    d.text((2, 0), name, font=f(19, True), fill=TXT)
    nw = d.textlength(name, font=f(19, True))
    d.text((2 + nw + 8, 6), sid, font=f(13), fill=SUB)
    # 2행: 고정 후 드리프트
    d.text((2, LBL_H - 2), "고정 후  " + fmt(after), font=f(13, True), fill=(22, 101, 52))
    # 3행: 고정 전 드리프트 + 비고
    line3 = "고정 전  " + fmt(before) + ("   ·   " + note if note else "")
    d.text((2, LBL_H + 18), fit(d, line3, f(12), bw - 4), font=f(12), fill=SUB)
    # 컷들
    top0 = LBL_H + SUB_H
    m0 = v50.measure(v50.load_rgba(os.path.join(EX, frames[0] + ".webp")))
    for i, fn in enumerate(frames):
        im = Image.open(os.path.join(EX, fn + ".webp")).convert("RGBA")
        im = im.resize((CELL, CELL), Image.LANCZOS)
        box = checker(CELL, CELL)
        box.paste(im, (0, 0), im)
        x = i * (CELL + GAP)
        blk.paste(box, (x, top0))
        dd = ImageDraw.Draw(blk)
        dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
        # 바닥선 (y=450) · 세로 중심선 (x=240) · 머리 꼭대기 점선
        fy = top0 + int(v50.FLOOR_Y * SC)
        cx = x + int(round(v50.CX * SC))
        dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=2)
        dd.line([x + CELL // 2, top0, x + CELL // 2, top0 + CELL - 1], fill=(252, 190, 190), width=1)
        dd.line([cx, top0, cx, top0 + CELL - 1], fill=(248, 113, 113), width=1)
        hy = top0 + int(m0["head_top"] * SC)
        for xx in range(x, x + CELL, 12):
            dd.line([xx, hy, min(xx + 6, x + CELL - 1), hy], fill=(147, 197, 253), width=1)
        # 컷 이름
        lab = f"① {fn}.webp" if i == 0 else (f"② {fn}.webp" if i == 1 else f"③ {fn}.webp")
        lf = f(13)
        lw = dd.textlength(lab, font=lf)
        dd.text((x + (CELL - lw) / 2, top0 + CELL + 3), lab, font=lf, fill=SUB)
    return blk


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    COLS = 3
    blocks = [make_block(*r) for r in ROWS]
    bw2 = 2 * CELL + GAP
    # 1행: burpee(3컷) + 범례 / 나머지 16세트는 3열
    title_h = 104
    margin = PAD
    col_w = max(bw2, max(b.width for b in blocks[1:])) + 18
    W = margin * 2 + COLS * col_w - 18
    assert W >= margin * 2 + blocks[0].width + 22 + 700, W

    # 높이 계산: burpee 행 따로, 나머지 16개 3열 (6행 → 마지막 줄 범례)
    row_h = LBL_H + SUB_H + CELL + 20 + 18
    burpee_blk = blocks[0]
    rest = blocks[1:]
    rows_rest = (len(rest) + COLS - 1) // COLS
    H = title_h + row_h + 20 + rows_rest * row_h + PAD
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((margin, 14), "서킷픽 Patch 1.0.50 (v50) — 17종 애니메이션 위치·크기 0px 고정 검수 시트", font=f(30, True), fill=TXT)
    d.text((margin, 54),
           "빨간 가로선 = 바닥선 y=450  ·  빨간 세로선 = 세로 중심선 x=240  ·  파란 점선 = 1번 컷 머리 꼭대기 y",
           font=f(16), fill=SUB)
    d.text((margin, 76),
           "A = 기준 컷 1장을 중심선(x=240) 기준 완전 좌우 반전  ·  B = 머리 크기(√면적) 일치 후 머리 중심 X·바닥선 고정  ·  C = 머리 크기 일치 + 머리/발/벨트 앵커·바닥선 고정",
           font=f(16), fill=SUB)
    # 범례 박스 (1행 burpee 오른쪽)
    leg_x = margin + burpee_blk.width + 22
    leg_w = W - margin - leg_x
    leg_h = row_h - 18
    d.rounded_rectangle([leg_x, title_h, leg_x + leg_w - 1, title_h + leg_h - 1], radius=14, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    lx = leg_x + 16
    ly = title_h + 12
    d.text((lx, ly), "어떻게 맞췄나 (v50)", font=f(18, True), fill=TXT)
    ly += 30
    for ln in [
        "· 그림을 새로 그리지 않고, 각 컷의 머리(머리카락+얼굴)와 바닥·벨트를 측정해",
        "  스케일(확대/축소)과 이동만으로 정확히 겹쳤습니다 (premultiplied Lanczos4).",
        "· A 그룹(7세트): 깨끗한 기준 컷 1장을 정규화(키 432 · 머리 끝 18 · 발 450 · 머리중심 240)한 뒤",
        "  2번 컷 = 그 컷을 세로 중심선 기준 완전 반전 → 머리 X·Y·크기·발 앵커 드리프트 0px.",
        "  (원본 머리를 덧붙이는 방식은 머리카락 실루엣이 비대칭이라 이음선이 보여 완전 반전 채택)",
        "· B 그룹(6세트): 서기 컷 기준으로 동작 컷의 머리 크기를 일치(±1.2% 이내)시키고",
        "  머리 중심 X=240 · 발바닥 450 고정. 공중 컷(점프 스쿼트)은 머리 꼭대기 고정 → 발만 10px 공중.",
        "· C 그룹(3세트)+버피: 머리 크기를 맞추고 바닥 접촉 부위(머리·어깨·발·벨트·배)를 같은 자리에 고정.",
        "· 시트의 숫자는 저장된 WebP 를 다시 측정한 값입니다 (480 표시 좌표).",
    ]:
        d.text((lx, ly), ln, font=f(14), fill=SUB)
        ly += 21
    sheet.paste(burpee_blk, (margin, title_h))
    # 나머지
    y = title_h + row_h + 20
    for i, blk in enumerate(rest):
        cx = margin + (i % COLS) * col_w
        cy = y + (i // COLS) * row_h
        sheet.paste(blk, (cx, cy))
    sheet.save(OUT)
    print("saved", OUT, sheet.size)


if __name__ == "__main__":
    main()
