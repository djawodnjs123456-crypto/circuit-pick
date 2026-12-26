#!/usr/bin/env python3
"""CIRCUIT PICK v56 (Patch 1.0.56) 검수용 콘택트 시트 → downloads/cp-v56-sheet.png

  · 5종목 2컷 → 4컷 순환 업그레이드 (EX_FRAMES.{id} = [_1, _2, _1, _3], 480ms 순환)
      bicycle · deadbug · heeltouch · russian · squatelbow
  · 빨간 세로 점선 = 머리 중심선 X (세트별 고정값) / 빨간 가로선 = 바닥선 y=450
  · 컷마다 머리 중심 X · 머리 크기 √면적 · 머리카락 너비 · 바닥점 실측 표시
"""
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v56-sheet.png")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

spec = importlib.util.spec_from_file_location("v56", os.path.join(ROOT, "tests", "make-ex-art-v56.py"))
v56 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v56)

CELL = 210
GAP = 8
PAD = 24
HDR = 30
BG = (244, 246, 250)
CHK1, CHK2 = (255, 255, 255), (236, 240, 246)
TXT = (17, 24, 39)
SUB = (71, 85, 105)
GREEN = (22, 101, 52)
BLUE = (30, 64, 175)
RED = (239, 68, 68)
PURPLE = (91, 33, 182)
SC = CELL / 480.0

# (id, 한글 이름, 앵커 X, 앵커 종류, [ (컷번호, 파일, 라벨, 비고, 종류) ])
ROWS = [
    dict(id="bicycle", ko="자전거 복근 운동", cx=114.5, kind="hair", cuts=[
        ("①", "bicycle_1", "중립 준비", "무릎 90° 양굽힘 · 머리 뒤 손", "base"),
        ("②", "bicycle_2", "한쪽 교차", "한쪽 무릎↑ · 반대 다리 펴기", "act"),
        ("③", "bicycle_1", "중립 준비 (=①)", "① 재사용", "reuse"),
        ("④", "bicycle_3", "반대쪽 교차", "다리 교대", "act"),
    ]),
    dict(id="deadbug", ko="누워서 팔다리 교차", cx=80.0, kind="hair", cuts=[
        ("①", "deadbug_1", "중립 준비", "양팔 수직 ↑ · 양무릎 탁상 90°", "base"),
        ("②", "deadbug_2", "오른팔 뻗기", "오른팔(아래팔) overhead · 다리 펴기", "act"),
        ("③", "deadbug_1", "중립 준비 (=①)", "① 재사용", "reuse"),
        ("④", "deadbug_3", "왼팔 뻗기", "왼팔(위팔) overhead · 반대 방향", "act"),
    ]),
    dict(id="heeltouch", ko="누워서 발뒤꿈치 터치", cx=90.0, kind="hair", cuts=[
        ("①", "heeltouch_1", "가운데 준비", "양손 허리 옆 · 어깨 살짝 들기", "base"),
        ("②", "heeltouch_2", "한쪽 터치", "가까운 손→뒤꿈치 · 반대 손은 허리 옆", "act"),
        ("③", "heeltouch_1", "가운데 준비 (=①)", "① 재사용", "reuse"),
        ("④", "heeltouch_3", "반대쪽 터치", "먼 손→반대 뒤꿈치 · 든 팔 없음", "act"),
    ]),
    dict(id="russian", ko="앉아서 허리 비틀기", cx=339.0, kind="head", cuts=[
        ("①", "russian_1", "정면 중앙 준비", "V자 앉기 · 양손 가슴 앞 모음", "base"),
        ("②", "russian_2", "오른쪽 비틀기", "상체 오른쪽 twist · 양손 옆으로", "act"),
        ("③", "russian_1", "정면 중앙 준비 (=①)", "① 재사용", "reuse"),
        ("④", "russian_3", "왼쪽 비틀기", "상체 왼쪽 twist · 양손 옆으로", "act"),
    ]),
    dict(id="squatelbow", ko="스쿼트 + 팔꿈치 교차", cx=240.0, kind="head", cuts=[
        ("①", "squatelbow_1", "스쿼트 중앙 준비", "깊은 스쿼트 · 양손 머리 뒤 팔꿈치 벌림", "base"),
        ("②", "squatelbow_2", "오른팔꿈치→왼무릎", "정면 스쿼트에서 교차", "act"),
        ("③", "squatelbow_1", "스쿼트 중앙 준비 (=①)", "① 재사용", "reuse"),
        ("④", "squatelbow_3", "왼팔꿈치→오른무릎", "②의 x=240 정확 미러", "act"),
    ]),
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
    drifts = {sd["id"]: v56.drift_set(sd) for sd in v56.SETS}
    ncol = 4
    W = PAD * 2 + ncol * CELL + (ncol - 1) * GAP
    title_h = 152
    row_h = HDR + CELL + 46
    H = title_h + len(ROWS) * row_h + 10
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 10), "서킷픽 Patch 1.0.56 (v56) — 5종목 4컷 순환 업그레이드", font=f(22, True), fill=TXT)
    d.text((PAD, 44), "자전거 복근 · 누워서 팔다리 교차 · 누워서 발뒤꿈치 터치 · 앉아서 허리 비틀기 · 스쿼트 + 팔꿈치 교차  (팔 크게 돌리기 제외)",
           font=f(13, True), fill=PURPLE)
    d.text((PAD, 68), "빨간 세로 점선 = 머리 중심선 X (세트별 고정)  ·  빨간 가로선 = 바닥선 y=450  ·  480ms 순환: ① → ② → ③(①) → ④ → ① …",
           font=f(12), fill=SUB)
    d.text((PAD, 86), "EX_FRAMES.{id} = [id_1(중립), id_2(한쪽), id_1(중립 재사용), id_3(반대쪽)]  ·  480×480 RGBA WebP q90  ·  흰 배경 플러드필 → 도복 흰색 보존",
           font=f(11), fill=SUB)
    d.text((PAD, 106), "드리프트 (저장 WebP 재측정): 5세트 모두 Δhead_x 0.00px · Δfloor_y 0~1px · 머리카락 너비 Δ 0.00% (russian 1.13%) · 머리 √면적 Δ 0.04~0.85%",
           font=f(11, True), fill=GREEN)
    d.text((PAD, 123), "deadbug √면적 7.39% 는 ② 컷에서 팔이 머리카락 아래를 가려 면적이 줄어든 것 — 머리카락 너비 90px·중심 X 80.0 은 모든 컷에서 동일",
           font=f(10.5), fill=SUB)
    y0 = title_h
    for r, row in enumerate(ROWS):
        sid = row["id"]
        dr = drifts[sid]
        y = y0 + r * row_h
        # 행 헤더
        name = f"{row['ko']}  ({sid})"
        d.text((PAD, y), name, font=f(16, True), fill=PURPLE)
        nx = PAD + d.textlength(name, font=f(16, True)) + 18
        m = (f"Δhead_x {dr['dx']:.2f}px · Δ√A {dr['dscale']:.2f}% · Δhair_w {dr['dscale_w']:.2f}% · "
             f"Δfloor_y {dr['dfloor']:.2f}px · Δhead_top {dr['dtop']:.0f}px")
        d.text((nx, y + 3), m, font=f(11.5, True), fill=GREEN)
        top0 = y + HDR - 4
        for i, (num, fn, lab, note, kind) in enumerate(row["cuts"]):
            x = PAD + i * (CELL + GAP)
            p = os.path.join(EX, fn + ".webp")
            im = Image.open(p).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
            box = checker(CELL, CELL)
            box.paste(im, (0, 0), im)
            sheet.paste(box, (x, top0))
            dd = ImageDraw.Draw(sheet)
            dd.rectangle([x, top0, x + CELL - 1, top0 + CELL - 1], outline=(186, 196, 212), width=2)
            fy = top0 + int(v56.FLOOR_Y * SC)
            cx = x + int(round(row["cx"] * SC))
            dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=2)
            for yy in range(top0, top0 + CELL, 12):
                dd.line([cx, yy, cx, min(yy + 6, top0 + CELL - 1)], fill=RED, width=1)
            dd.text((x + 4, top0 + 4), num, font=f(18, True), fill=TXT)
            if kind == "reuse":
                dd.text((x + CELL - 58, top0 + 6), "REUSE", font=f(11, True), fill=SUB)
            lab_txt = f"{num} {lab}"
            dd.text((x + 2, top0 + CELL + 3), fit(dd, lab_txt, f(12, True), CELL - 4), font=f(12, True), fill=TXT)
            dd.text((x + 2, top0 + CELL + 20), fit(dd, note, f(10.5), CELL - 4), font=f(10.5), fill=SUB)
            pp = next(q for q in dr["per"] if q["name"] == fn)
            px = pp[dr["key"]]
            metric = f"x {px:.1f} · √A {pp['sqrtA']:.1f} · hair_w {pp['hair_w']} · y {pp['bottom']}"
            col = BLUE if kind == "act" else (SUB if kind == "reuse" else GREEN)
            dd.text((x + 2, top0 + CELL + 34), fit(dd, metric, f(10), CELL - 4), font=f(10), fill=col)
    sheet.save(OUT)
    print("saved", OUT, sheet.size)


if __name__ == "__main__":
    main()
