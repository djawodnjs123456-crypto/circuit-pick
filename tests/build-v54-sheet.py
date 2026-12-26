#!/usr/bin/env python3
"""CIRCUIT PICK v54 (Patch 1.0.54) 검수용 콘택트 시트 2장 → downloads/cp-v54-sheet-1.png / -2.png

  · 남은 '움직이는' 정적 1컷 21종목 → 2~3컷 애니메이션 (애니 44 → 65세트)
  · 빨간 세로 점선 = 중심선 x=240 / 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT1 = os.path.join(WS, "downloads", "cp-v54-sheet-1.png")
OUT2 = os.path.join(WS, "downloads", "cp-v54-sheet-2.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v54", os.path.join(ROOT, "tests", "make-ex-art-v54.py"))
v54 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v54)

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
BLUE = (30, 64, 175)
SC = CELL / 480.0

# (제목, 세트 id, 프레임 라벨들, 파일들, 비고)
ROWS = [
    ("팔굽혀펴기", "pushup",
     ["① 팔 편 하이 플랭크", "② 팔꿈치 굽혀 가슴 바닥 가까이"],
     ["pushup_1", "pushup_2"], "고정 3/4 옆(오른쪽) · 왼쪽 발끝 X 공유 · 바닥 450"),
    ("박수 팔굽혀펴기", "clappush",
     ["① 팔꿈치 굽혀 내려간 자세", "② 팔 펴고 손뼉 치기 (공중)"],
     ["clappush_1", "clappush_2"], "고정 3/4 옆(오른쪽) · 왼쪽 발끝 X 공유 · 바닥 450"),
    ("엎드려 무릎 당기기", "climber",
     ["① 무릎 가슴 쪽으로 당기기", "② 하이 플랭크"],
     ["climber_1", "climber_2"], "고정 3/4(머리 왼쪽) · 오른쪽 발끝 X 공유 · 바닥 450"),
    ("달리기 자세 무릎 당기기", "sprinter",
     ["① 오른쪽 무릎 앞으로", "② 왼쪽 무릎 앞으로"],
     ["sprinter_1", "sprinter_2"], "정면 3/4 · 좌우 정확 미러 (머리 X 일치)"),
    ("와이드 스쿼트", "sumo",
     ["① 와이드 서기 (허리손)", "② 깊은 수모 스쿼트 (허리손)"],
     ["sumo_1", "sumo_2"], "정면 · 허리손 · 머리 X 240 · 바닥 450"),
    ("런지 (앞뒤 굽히기)", "lunge",
     ["① 서기 (허리손)", "② 깊은 앞뒤 런지 (허리손)"],
     ["lunge_1", "lunge_2"], "고정 3/4 · 허리손 · 머리 X 240 · 바닥 450"),
    ("뒤로 대각선 런지", "reverselunge",
     ["① 왼쪽 뒤로 런지 (허리손)", "② 오른쪽 뒤로 런지 (허리손)"],
     ["reverselunge_1", "reverselunge_2"], "정면 3/4 · 허리손 · 좌우 정확 미러 x=240"),
    ("드롭 스쿼트", "dropsquat",
     ["① 좁게 서기 (허리손)", "② 넓게 앉아 손 바닥 짚기"],
     ["dropsquat_1", "dropsquat_2"], "정면 · 머리 X 240 · 바닥 450"),
    ("스쿼트 + 팔꿈치 교차", "squatelbow",
     ["① 오른팔꿈치 → 왼무릎", "② 왼팔꿈치 → 오른무릎"],
     ["squatelbow_1", "squatelbow_2"], "정면 · 머리 X 240 · 좌우 정확 미러 x=240"),
    ("플랭크 어깨 터치", "shouldertap",
     ["① 한 손으로 반대 어깨", "② 반대 손으로 반대 어깨"],
     ["shouldertap_1", "shouldertap_2"], "고정 3/4 플랭크 · 좌우 정확 미러 x=240"),
    ("손 짚고 앞으로 걷기", "inchworm",
     ["① 손 짚고 피크 접기", "② 하이 플랭크"],
     ["inchworm_1", "inchworm_2"], "고정 3/4 옆(오른쪽) · 왼쪽 발끝 X 공유 · 바닥 450"),
    ("힌두 푸쉬업", "hindupush",
     ["① 엉덩이 높은 V자", "② 가슴 들고 낮게 스우프"],
     ["hindupush_1", "hindupush_2"], "고정 3/4 옆(오른쪽) · 왼쪽 발끝 X 공유 · 바닥 450"),
    ("팔 크게 돌리기", "armcircle",
     ["① 팔 옆으로 (T)", "② 팔 위로", "③ 팔 앞아래로"],
     ["armcircle_1", "armcircle_2", "armcircle_3"], "정면 · 머리 X 240 · 바닥 450 · 3컷 순환"),
    ("자전거 복근 운동", "bicycle",
     ["① 한쪽 무릎 팔꿈치 쪽", "② 반대 무릎 팔꿈치 쪽"],
     ["bicycle_1", "bicycle_2"], "고정 누운 3/4 · 가로 중심 240 · 바닥 450"),
    ("앉아서 허리 비틀기", "russian",
     ["① 오른쪽 비틀기", "② 왼쪽 비틀기"],
     ["russian_1", "russian_2"], "고정 앉은 3/4 · 발끝 X 공유 · 바닥 450"),
    ("누워서 팔다리 교차", "deadbug",
     ["① 한쪽 팔 + 반대 다리", "② 반대 팔 + 반대 다리"],
     ["deadbug_1", "deadbug_2"], "고정 누운 3/4 · 가로 중심 240 · 바닥 450"),
    ("무릎 팔꿈치 교차", "crossknee",
     ["① 왼팔꿈치 → 오른무릎", "② 오른팔꿈치 → 왼무릎"],
     ["crossknee_1", "crossknee_2"], "정면 · 머리 X 240 · 좌우 정확 미러 x=240"),
    ("누워서 발뒤꿈치 터치", "heeltouch",
     ["① 한쪽 손으로 발뒤꿈치", "② 반대 손으로 발뒤꿈치"],
     ["heeltouch_1", "heeltouch_2"], "고정 누운 3/4 · 가로 중심 240 · 바닥 450"),
    ("누워서 다리 들기", "legraise",
     ["① 다리 바닥 위 낮게", "② 다리 90° 수직"],
     ["legraise_1", "legraise_2"], "고정 누운 옆 · 머리 X 240 · 바닥 450 (머리카락 기준)"),
    ("플랭크 다리 벌려 뛰기", "plankjack",
     ["① 다리 모아 플랭크", "② 다리 벌려 플랭크"],
     ["plankjack_1", "plankjack_2"], "정면 3/4 플랭크 · 머리 X 240 · 바닥 450"),
    ("V자 윗몸 일으키기", "vup",
     ["① 누워 팔·다리 쭉", "② V자 접기"],
     ["vup_1", "vup_2"], "고정 누운 옆 · 머리 X 240 · 바닥 450"),
]

SHEETS = [
    (OUT1, "1/2", 0, 11, "팔굽혀펴기·박수 팔굽혀펴기·플랭크 계열 + 서기/스쿼트 계열"),
    (OUT2, "2/2", 11, 21, "힌두 푸쉬업·팔 돌리기·누운 자세 계열·V자"),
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
    dr = v54.drift_of(sid)
    if dr is not None:
        if dr["mirror"]:
            line = f"좌우 정확 미러 x=240 (지터 0px) · Δ크기 {dr['dscale']:.2f}% · Δ바닥 {dr['dfloor']:.1f}px"
            d.text((2, 22), fit(d, line, f(12), bw - 4), font=f(12, True), fill=BLUE)
        else:
            line = f"Δ머리X {dr['dx']:.1f}px · Δ머리Y {dr['dy']:.1f}px · Δ크기 {dr['dscale']:.2f}% · Δ바닥 {dr['dfloor']:.1f}px"
            if dr["meas"] == "hair":
                line = "머리카락 기준 → " + line
            d.text((2, 22), fit(d, line, f(12), bw - 4), font=f(12, True), fill=GREEN)
    d.text((2 + bw - d.textlength(note, font=f(10)), 24), "", font=f(10), fill=SUB)
    top0 = LBL_H + SUB_H - 6
    for i, fn in enumerate(files):
        p = os.path.join(EX, fn + ".webp")
        x = i * (CELL + GAP)
        if not os.path.exists(p):
            dd = ImageDraw.Draw(blk)
            dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(220, 60, 60), width=2)
            dd.text((x + 30, top0 + CELL // 2), fn + " MISSING", font=f(14, True), fill=(200, 40, 40))
            continue
        im = Image.open(p).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
        box = checker(CELL, CELL)
        box.paste(im, (0, 0), im)
        blk.paste(box, (x, top0))
        dd = ImageDraw.Draw(blk)
        dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
        fy = top0 + int(v54.FLOOR_Y * SC)
        cx = x + int(round(v54.CX * SC))
        dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=1)
        for yy in range(top0, top0 + CELL, 12):
            dd.line([cx, yy, cx, min(yy + 6, top0 + CELL - 1)], fill=(248, 113, 113), width=1)
        lab = f"{labels[i] if i < len(labels) else fn}"
        lf = f(13)
        lw = dd.textlength(lab, font=lf)
        dd.text((x + (CELL - lw) / 2, top0 + CELL + 3), lab, font=lf, fill=SUB)
    return blk


def main():
    os.makedirs(os.path.dirname(OUT1), exist_ok=True)
    for out, part, a, b, sub in SHEETS:
        rows = ROWS[a:b]
        blocks = [make_block(sid, name, labels, files, note) for (name, sid, labels, files, note) in rows]
        COLS = 2
        col_w = 3 * CELL + 2 * GAP + 26
        W = PAD * 2 + COLS * col_w - 26
        title_h = 104
        row_h = LBL_H + SUB_H - 6 + CELL + 22 + 16
        rows_grid = (len(blocks) + COLS - 1) // COLS
        H = title_h + rows_grid * row_h + PAD
        sheet = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(sheet)
        d.text((PAD, 12), f"서킷픽 Patch 1.0.54 (v54) — 남은 '움직이는' 정적 1컷 21종목 → 애니메이션 ({part})",
               font=f(28, True), fill=TXT)
        d.text((PAD, 52), "빨간 세로 점선 = 중심선 x=240  ·  빨간 가로선 = 바닥선 y=450  ·  초록 숫자 = 저장된 WebP 재측정 드리프트",
               font=f(15), fill=SUB)
        d.text((PAD, 74), f"{sub}  ·  애니메이션 44 → 65세트 (움직이는 21세트 추가, 진짜 정적 홀드 11종목은 1컷 유지)",
               font=f(15), fill=SUB)
        for i, blk in enumerate(blocks):
            cx = PAD + (i % COLS) * col_w
            cy = title_h + (i // COLS) * row_h
            sheet.paste(blk, (cx, cy))
        sheet.save(out)
        print("saved", out, sheet.size)


if __name__ == "__main__":
    main()
