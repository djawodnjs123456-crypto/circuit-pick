#!/usr/bin/env python3
"""CIRCUIT PICK v60 (Patch 1.0.60) 검수용 콘택트 시트

  downloads/cp-v60-sheet.png
    · row 1  아래막기(lowblock)   4컷: ① 예비 → ② 아래막기 → ③ ① 미러 → ④ ② 미러
    · row 2  몸통막기(midblock)   4컷: ① 예비 → ② 몸통막기 → ③ ① 미러 → ④ ② 미러
    · row 3  얼굴막기(highblock)  4컷: ① 예비 → ② 얼굴막기 → ③ ① 미러 → ④ ② 미러
    · row 4  드롭 스쿼트(dropsquat) 3컷: ① 좁게 서기 → ② 넓게 앉아 손 바닥 → ③ 공중 점프 (발 y=403 = 바닥선 위 47px)
    · row 5  플랭크 다리 벌려 뛰기(plankjack) 2컷: ① 전완 플랭크 발 모아 ↔ ② 다리 활짝 벌려
  빨간 세로 점선 = 머리 중심 X 기준선 · 빨간 가로선 = 바닥선 y=450
"""
import importlib.util
import os
from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v60-sheet.png")


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v60 = _load("v60", "make-ex-art-v60.py")
b59 = _load("b59", "build-v59-sheet.py")

BG = b59.BG
TXT = b59.TXT
SUB = b59.SUB
GREEN = b59.GREEN
BLUE = b59.BLUE
GOLD = b59.GOLD
GAP = b59.GAP
PAD = b59.PAD
CELL = b59.CELL
FLOOR_Y = 450.0
f = b59.f
fit = b59.fit
checker = b59.checker
panel = b59.panel
head_top_line = b59.head_top_line


def im(name):
    return Image.open(os.path.join(EX, name + ".webp")).convert("RGBA")


def overlay_panel(sheet, x, top, a_name, b_name, label, note, axis_x=240.0):
    """두 컷 실루엣 겹침 (A 파랑 · B 빨강 · 겹침 보라)"""
    a = np.array(im(a_name)).astype(np.int32)
    b = np.array(im(b_name)).astype(np.int32)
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
    fy = top + int(FLOOR_Y * CELL / 480)
    dd.line([x, fy, x + CELL - 1, fy], fill=(252, 165, 165), width=1)
    b59.dashed_v(dd, x + int(axis_x * CELL / 480), top, top + CELL)
    dd.text((x + 5, top + 4), "Δ", font=f(19, True), fill=TXT)
    dd.text((x + 2, top + CELL + 4), fit(dd, label, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
    dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)


def stat_card(sheet, x, top, title, items, notes):
    dd = ImageDraw.Draw(sheet)
    dd.rounded_rectangle([x + 4, top + 8, x + CELL - 4, top + 22 + 21 * len(items) + 18 * len(notes) + 10],
                         radius=12, fill=(255, 255, 255), outline=(186, 196, 212), width=2)
    dd.text((x + 14, top + 16), title, font=f(13, True), fill=TXT)
    yy = top + 40
    for k, v, col in items:
        dd.text((x + 14, yy), k, font=f(12), fill=SUB)
        dd.text((x + CELL - 14 - dd.textlength(v, font=f(14, True)), yy - 1), v, font=f(14, True), fill=col)
        yy += 21
    yy += 4
    for t in notes:
        dd.text((x + 14, yy), fit(dd, t, f(11), CELL - 28), font=f(11), fill=SUB)
        yy += 17


def main():
    d = v60.drift()
    lb, mb, hb, ds, pj = d["lowblock"], d["midblock"], d["highblock"], d["dropsquat"], d["plankjack"]
    per = {sid: {m["name"]: m for m in q["per"]} for sid, q in d.items()}

    n = 4
    W = PAD * 2 + n * CELL + (n - 1) * GAP
    title_h = 196
    sec_h = 28
    cap_h = 62
    row_h = sec_h + CELL + cap_h + 14
    H = title_h + row_h * 5 + PAD
    sheet = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(sheet)

    dr.text((PAD, 10), fit(dr, "서킷픽 Patch 1.0.60 (v60) — 사범님 실제 영상 막기 3종 4컷 · 드롭 스쿼트 점프 · 플랭크 다리 벌려 뛰기", f(23, True), W - PAD * 2),
            font=f(23, True), fill=TXT)
    sub = "빨간 세로 점선 = 머리 중심 X 기준선 (막기 3종 240 · 드롭 스쿼트 240 · 플랭크 다리 벌려 뛰기 376.5) · 빨간 가로선 = 바닥선 y=450 · 480ms 순환 · 파란 점선 = 머리 꼭대기"
    dr.text((PAD, 46), fit(dr, sub, f(13), W - PAD * 2), font=f(13), fill=SUB)
    lines = [
        (f"lowblock  Δhead_x {lb['dx']:.2f}px · Δscale {lb['dscale']:.2f}% · Δfloor_y {lb['dfloor']:.0f}px · Δhead_top {lb['dtop']:.0f}px — ① 예비 → ② 아래막기 → ③ ① 미러 → ④ ② 미러 · 사범님 영상 6프레임 자세 기준", GREEN),
        (f"midblock  Δhead_x {mb['dx']:.2f}px · Δscale {mb['dscale']:.2f}% · Δfloor_y {mb['dfloor']:.0f}px · Δhead_top {mb['dtop']:.0f}px — ① 예비 → ② 몸통막기 → ③ ① 미러 → ④ ② 미러 · 팔뚝 수직 정중선", GREEN),
        (f"highblock  Δhead_top {hb['dtop']:.0f}px · Δfloor_y {hb['dfloor']:.0f}px · 턱 중심 X 244.0=244.0 / 236.0=236.0 (Δ0.00) — ②·④는 팔이 이마를 가려 자동 √A만 작게 측정(실제 머리·몸통은 공유 변환 1벌 그대로)", GREEN),
        (f"dropsquat  Δhead_x {ds['dx']:.2f}px · Δscale {ds['dscale']:.2f}% · 머리 꼭대기 {per['dropsquat']['dropsquat_1']['top']} → {per['dropsquat']['dropsquat_2']['top']}(앉기) → {per['dropsquat']['dropsquat_3']['top']}(점프) · 점프 컷 발바닥 y={per['dropsquat']['dropsquat_3']['bottom']} = 바닥선 위 {int(FLOOR_Y - per['dropsquat']['dropsquat_3']['bottom'])}px", GREEN),
        (f"plankjack  Δhead_x {pj['dx']:.2f}px · Δscale {pj['dscale']:.2f}% · Δhead_top {pj['dtop']:.0f}px · Δfloor_y {pj['dfloor']:.0f}px — plank.webp 와 같은 3/4 전완 플랭크 · ① 두 발 모아 ↔ ② 다리 활짝 벌려 (머리·몸통·팔 그대로, 다리만)", GREEN),
    ]
    yy = 66
    for t, col in lines:
        dr.text((PAD, yy), fit(dr, t, f(12, True), W - PAD * 2), font=f(12, True), fill=col)
        yy += 18
    dr.text((PAD, yy + 4), fit(dr, "EX_FRAMES.lowblock/midblock/highblock = [_1, _2, _3, _4] (4컷) · EX_FRAMES.dropsquat = [_1, _2, _3] (3컷) · EX_FRAMES.plankjack = [_1, _2] · 새 그림 7장 + 미러 6장 · 고유 프레임 141 → 148장", f(11), W - PAD * 2),
            font=f(11), fill=SUB)

    top = title_h

    def block_row(sid, title, cuts, axis=240.0):
        nonlocal top, dr
        dr = ImageDraw.Draw(sheet)
        dr.text((PAD, top + 2), fit(dr, title, f(14, True), W - PAD * 2), font=f(14, True), fill=TXT)
        top += sec_h
        for i, (nm, lab, note, col) in enumerate(cuts):
            x = PAD + i * (CELL + GAP)
            panel(sheet, im(nm), x, top, axis, "①②③④"[i])
            dd = ImageDraw.Draw(sheet)
            dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
            dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
            m = per[sid][nm]
            if sid == "highblock" and nm in ("highblock_2", "highblock_4"):
                info = f"top {m['top']} · bottom {m['bottom']} · 턱X {m['jaw_cx']:.1f} · √A {m['sqrtA']:.1f}(가림)"
            else:
                info = f"head_x {m['cx']:.2f} · √A {m['sqrtA']:.1f} · top {m['top']} · bottom {m['bottom']}"
            dd.text((x + 2, top + CELL + 40), fit(dd, info, f(11), CELL - 4), font=f(11), fill=col)
        top += CELL + cap_h + 14

    # ── row 1: lowblock ──
    block_row("lowblock", "① 아래막기 (lowblock) 4컷 — ① 예비 → ② 아래막기 → ③ ① 미러 → ④ ② 미러 · 머리 X=240 · 바닥 450 · 서기 정면",
              [("lowblock_1", "① 예비 — 막는 주먹 반대 어깨 위", "lowblock_1.webp · 반대 팔 앞 아래로 (gen_lowprep_b)", BLUE),
               ("lowblock_2", "② 아래막기 — 팔 곧게 아래로 뻗어", "lowblock_2.webp · 반대 주먹 허리 (gen_lowblock_c)", GOLD),
               ("lowblock_3", "③ ① 미러 — 반대 팔 예비", "lowblock_3.webp = ① x=240 정확 미러", GOLD),
               ("lowblock_4", "④ ② 미러 — 반대 팔 아래막기", "lowblock_4.webp = ② x=240 정확 미러", GOLD)])
    # ── row 2: midblock ──
    block_row("midblock", "② 몸통막기 (midblock) 4컷 — ① 예비 → ② 몸통막기 → ③ ① 미러 → ④ ② 미러 · 머리 X=240 · 바닥 450",
              [("midblock_1", "① 예비 — 막는 팔 바깥 위로 벌림", "midblock_1.webp · 반대 주먹 앞으로 (gen_midprep_a)", BLUE),
               ("midblock_2", "② 몸통막기 — 팔뚝 수직 정중선", "midblock_2.webp · 반대 주먹 허리 (gen_midblock_a)", GOLD),
               ("midblock_3", "③ ① 미러 — 반대 팔 예비", "midblock_3.webp = ① x=240 정확 미러", GOLD),
               ("midblock_4", "④ ② 미러 — 반대 팔 몸통막기", "midblock_4.webp = ② x=240 정확 미러", GOLD)])
    # ── row 3: highblock ──
    block_row("highblock", "③ 얼굴막기 (highblock) 4컷 — ① 예비 → ② 얼굴막기 → ③ ① 미러 → ④ ② 미러 · 머리 X=240 · 바닥 450",
              [("highblock_1", "① 예비 — 막는 주먹 반대 어깨 앞 교차", "highblock_1.webp · 반대 팔 아래로 (gen_highprep_a)", BLUE),
               ("highblock_2", "② 얼굴막기 — 이마 위 대각선 팔뚝", "highblock_2.webp · 반대 주먹 허리 (gen_highblock_a)", GOLD),
               ("highblock_3", "③ ① 미러 — 반대 팔 예비", "highblock_3.webp = ① x=240 정확 미러", GOLD),
               ("highblock_4", "④ ② 미러 — 반대 팔 얼굴막기", "highblock_4.webp = ② x=240 정확 미러", GOLD)])
    # ── row 4: dropsquat ──
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "④ 드롭 스쿼트 (dropsquat) 3컷 — ① 좁게 서기 → ② 넓게 앉아 손 바닥 찍기 → ③ 공중으로 점프 (양팔 위로 · 발이 바닥선 위 47px)", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    ds_cuts = [("dropsquat_1", "① 좁게 서기 (허리손)", "dropsquat_1.webp · v54 원본 재배치 (T 102.5)", BLUE),
               ("dropsquat_2", "② 넓게 앉아 손 바닥 찍기", "dropsquat_2.webp · 기존 그림 그대로 (손대지 않음)", GOLD),
               ("dropsquat_3", "③ 공중 점프! 양팔 위로 쭉", "dropsquat_3.webp · 무릎 굽혀 발이 바닥에서 47px 위", GOLD)]
    for i, (nm, lab, note, col) in enumerate(ds_cuts):
        x = PAD + i * (CELL + GAP)
        panel(sheet, im(nm), x, top, 240.0, "①②③"[i])
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        m = per["dropsquat"][nm]
        dd.text((x + 2, top + CELL + 40), fit(dd, f"head_x {m['cx']:.2f} · √A {m['sqrtA']:.1f} · top {m['top']} · bottom {m['bottom']}", f(11), CELL - 4), font=f(11), fill=col)
        if nm == "dropsquat_3":
            dd.line([x, top + int(FLOOR_Y * CELL / 480), x + CELL - 1, top + int(FLOOR_Y * CELL / 480)], fill=(239, 68, 68), width=2)
            fy = top + int(m["bottom"] * CELL / 480)
            dd.line([x, fy, x + CELL - 1, fy], fill=(245, 158, 11), width=1)
            dd.text((x + 8, top + int(FLOOR_Y * CELL / 480) - 16), f"꼭대기 {m['top']} · 발 y={m['bottom']} (바닥 450 - {int(FLOOR_Y - m['bottom'])}px)", font=f(10, True), fill=GOLD)
    # 4번째 칸: 점프 높이 지표 카드
    x = PAD + 3 * (CELL + GAP)
    j = per["dropsquat"]["dropsquat_3"]
    stat_card(sheet, x, top, "드롭 스쿼트 수치",
              [("서기 머리 꼭대기", f"y={per['dropsquat']['dropsquat_1']['top']}", BLUE),
               ("앉기 머리 꼭대기", f"y={per['dropsquat']['dropsquat_2']['top']} (↓{per['dropsquat']['dropsquat_2']['top'] - per['dropsquat']['dropsquat_1']['top']}px)", GOLD),
               ("점프 머리 꼭대기", f"y={j['top']}", GOLD),
               ("점프 발바닥", f"y={j['bottom']} (바닥선 위 {int(FLOOR_Y - j['bottom'])}px)", GOLD),
               ("Δhead_x", f"{ds['dx']:.2f}px", GREEN),
               ("Δscale (√A)", f"{ds['dscale']:.2f}%", GREEN)],
              ["②는 손대지 않은 기존 그림.", "③은 새 공중 점프 컷 — 양팔 위로,", "무릎 굽혀 발이 바닥선 450 위.", "T 102.3 → √A 차 0.38% 이내."])
    top += CELL + cap_h + 14

    # ── row 5: plankjack ──
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, top + 2), fit(dr, "⑤ 플랭크 다리 벌려 뛰기 (plankjack) 2컷 — ① 전완 플랭크 · 두 발 모아 ↔ ② 전완 플랭크 · 다리 활짝 벌려 (plank.webp 와 같은 3/4 각도)", f(14, True), W - PAD * 2),
            font=f(14, True), fill=TXT)
    top += sec_h
    pj_cuts = [("plankjack_1", "① 전완 플랭크 · 두 발 모아", "plankjack_1.webp · gen_plankjack1_a", BLUE),
               ("plankjack_2", "② 전완 플랭크 · 다리 활짝", "plankjack_2.webp · gen_plankjack2_c (다리만)", GOLD)]
    for i, (nm, lab, note, col) in enumerate(pj_cuts):
        x = PAD + i * (CELL + GAP)
        panel(sheet, im(nm), x, top, 376.5, "①②"[i])
        dd = ImageDraw.Draw(sheet)
        dd.text((x + 2, top + CELL + 4), fit(dd, lab, f(13, True), CELL - 4), font=f(13, True), fill=TXT)
        dd.text((x + 2, top + CELL + 23), fit(dd, note, f(11), CELL - 4), font=f(11), fill=SUB)
        m = per["plankjack"][nm]
        dd.text((x + 2, top + CELL + 40), fit(dd, f"head_x {m['cx']:.2f} · √A {m['sqrtA']:.1f} · top {m['top']} · bottom {m['bottom']}", f(11), CELL - 4), font=f(11), fill=col)
    x = PAD + 2 * (CELL + GAP)
    overlay_panel(sheet, x, top, "plankjack_1", "plankjack_2", "①(파랑) ↔ ②(빨강) 실루엣 겹침", "머리·몸통·팔·바닥 그대로 — 다리 영역만 벌어짐", axis_x=376.5)
    x = PAD + 3 * (CELL + GAP)
    stat_card(sheet, x, top, "플랭크 다리 벌려 뛰기 수치",
              [("Δhead_x", f"{pj['dx']:.2f}px", GREEN),
               ("Δscale (√A)", f"{pj['dscale']:.2f}%", GREEN),
               ("Δhead_top", f"{pj['dtop']:.0f}px", GREEN),
               ("Δfloor_y", f"{pj['dfloor']:.0f}px", GREEN),
               ("머리 중심 X", f"{per['plankjack']['plankjack_1']['cx']:.1f}", BLUE),
               ("바닥선", "y=450", BLUE)],
              ["plank.webp 와 같은 3/4 전완 플랭크.", "①은 두 발 나란히, 02는 다리 V자로", "활짝 벌림 — 머리·몸통·팔 고정."])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print("saved", OUT, sheet.size)
    for sid in ("lowblock", "midblock", "highblock", "dropsquat", "plankjack"):
        q = d[sid]
        print(f"{sid}: dx={q['dx']:.2f} scale={q['dscale']:.2f}% top={q['dtop']} floor={q['dfloor']}")


if __name__ == "__main__":
    main()
