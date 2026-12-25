#!/usr/bin/env python3
"""CIRCUIT PICK v50 (Patch 1.0.50) — 17종 애니메이션 고정 미리보기 MP4
→ downloads/cp-v50-anim-locked.mp4

· 1920×1080 · 흰 배경 · 6×3 격자(17세트 + 범례)
· 480ms(0.48s) 마다 컷이 바뀜 · 20칸 = 9.6초 → 2컷 세트 10사이클 / 버피 4단계 5사이클 (딱 맞게 반복)
· 셀마다 빨간 바닥선 y=450 · 빨간 중심선 x=240 · 파란 점선 머리 꼭대기
· H.264 yuv420p · +faststart
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v50-anim-locked.mp4")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

W, H = 1920, 1080
FPS = 25
STEP = 0.48
SLOTS = 20          # 20 × 0.48s = 9.6s (2컷 세트 10사이클 · 버피 4단계 5사이클)

# (id, 한글 이름, 프레임 순환 배열(EX_FRAMES 와 동일), 고정 후 드리프트 문구)
GRID = [
    ("burpee", "버피테스트", ["burpee_1", "burpee_2", "burpee_1", "burpee_3"], "머리 크기 일치 · 바닥 450"),
    ("jumpsquat", "점프 스쿼트", ["jumpsquat_1", "jumpsquat"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.04% · 바닥 450"),
    ("toetap", "발끝 톡톡 (정면)", ["toetap_1", "toetap_2"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.16% · 바닥 450"),
    ("jog", "제자리 달리기", ["jog", "jog_1"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.02% · 바닥 450"),
    ("jumpingjack", "팔벌려높이뛰기", ["jumpingjack_1", "jumpingjack"], "ΔX 0.5 · ΔY 2.0 · Δ크기 0.29% · 바닥 450"),
    ("steptouch", "제자리 스텝 터치", ["steptouch_1", "steptouch"], "ΔX 0.0 · ΔY 3.0 · Δ크기 0.97% · 바닥 450"),
    ("squat", "스쿼트 (앉았다 일어나기)", ["squat_1", "squat"], "ΔX 0.0 · Δ크기 0.60% · 바닥 450"),
    ("calf", "까치발 들기", ["calf_1", "calf"], "ΔX 0.0 · Δ크기 1.11% · 바닥 450"),
    ("frontkick", "앞차기", ["frontkick_1", "frontkick"], "ΔX 0.5 · ΔY 2.0 · Δ크기 0.14% · 바닥 450"),
    ("highknee_slow", "무릎 높이 들기", ["highknee_slow_1", "highknee_slow_2"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.10% · 바닥 450"),
    ("spotpunch", "제자리 주먹 지르기", ["spotpunch_1", "spotpunch_2"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.01% · 바닥 450"),
    ("lowblock", "아래막기", ["lowblock_1", "lowblock_2"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.17% · 바닥 450"),
    ("midblock", "몸통막기", ["midblock_1", "midblock_2"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.03% · 바닥 450"),
    ("highblock", "얼굴막기", ["highblock_1", "highblock_2"], "ΔX 0.0 · ΔY 0.0 · Δ크기 0.22% · 바닥 450"),
    ("bridge", "엉덩이 들기 (브릿지)", ["bridge_1", "bridge"], "ΔX 0.5 · ΔY 1.0 · Δ크기 0.56% · 바닥 450"),
    ("superman", "엎드려 팔다리 들기", ["superman_1", "superman"], "머리 크기 일치 · 허리(벨트) X 고정"),
    ("crunch", "윗몸 말아올리기", ["crunch_1", "crunch"], "머리 크기 일치 · 발·엉덩이 바닥 450"),
]


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


TITLE_H = 92
M = 26
GAP_X = 14
GAP_Y = 12
COLS, ROWS = 6, 3
CELL_W = (W - M * 2 - GAP_X * (COLS - 1)) // COLS
CELL_H = (H - TITLE_H - M - GAP_Y * (ROWS - 1)) // ROWS
NAME_H = 24
DRIFT_H = 20
ART = min(CELL_W - 16, CELL_H - NAME_H - DRIFT_H - 14)
SC = ART / 480.0

# 프레임 이미지 미리 로드(셀 크기로)
IMGS = {}
for sid, name, seq, _ in GRID:
    for fn in set(seq):
        im = Image.open(os.path.join(EX, fn + ".webp")).convert("RGBA").resize((ART, ART), Image.LANCZOS)
        IMGS[fn] = im

BASE = Image.new("RGB", (W, H), (255, 255, 255))
d0 = ImageDraw.Draw(BASE)
d0.text((M, 14), "서킷픽 Patch 1.0.50 (v50) — 17종 애니메이션 위치·크기 0px 고정", font=font(38, True), fill=(17, 24, 39))
rt = "480ms / 컷  ·  9.6초 반복  ·  빨간선 = 바닥 450 / 중심 240  ·  파란 점선 = 머리 꼭대기"
rw = d0.textlength(rt, font=font(19))
d0.text((W - M - rw, 26), rt, font=font(19), fill=(71, 85, 105))
d0.line([(M, TITLE_H - 10), (W - M, TITLE_H - 10)], fill=(203, 213, 225), width=2)

# 고정 테두리 + 제목/드리프트 문구는 미리 그려 둔다
CELLS = []
for i, (sid, name, seq, drift) in enumerate(GRID):
    cx = M + (i % COLS) * (CELL_W + GAP_X)
    cy = TITLE_H + (i // COLS) * (CELL_H + GAP_Y)
    d0.rounded_rectangle([cx, cy, cx + CELL_W - 1, cy + CELL_H - 1], radius=16, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    nf = font(20, True)
    nw = d0.textlength(name, font=nf)
    d0.text((cx + (CELL_W - nw) / 2, cy + CELL_H - NAME_H - DRIFT_H - 2), name, font=nf, fill=(17, 24, 39))
    df = font(13)
    dw = d0.textlength(drift, font=df)
    d0.text((cx + (CELL_W - dw) / 2, cy + CELL_H - DRIFT_H - 1), drift, font=df, fill=(22, 101, 52))
    CELLS.append((cx, cy))

# 18번째 칸: 범례
lx = M + 5 * (CELL_W + GAP_X)
ly = TITLE_H + 2 * (CELL_H + GAP_Y)
d0.rounded_rectangle([lx, ly, lx + CELL_W - 1, ly + CELL_H - 1], radius=16, fill=(248, 250, 252), outline=(203, 213, 225), width=2)
d0.text((lx + 16, ly + 14), "어떻게 고정했나", font=font(21, True), fill=(17, 24, 39))
legend = [
    "A (7세트) — 기준 컷 1장을",
    "  중심선 x=240 으로 완전 반전",
    "  → 머리 X·Y·크기·발 0px",
    "B (6세트) — 머리 크기 일치 후",
    "  머리 중심 X=240 · 발 450",
    "C (3세트)+버피 — 머리 크기 맞추고",
    "  머리·발·벨트·배 앵커·바닥 고정",
    "그림 재생성 없이 측정·스케일·이동만",
    "→ 480×480 WebP (premultiplied Lanczos)",
    "자세 바뀌는 컷(스쿼트·버피)의 머리",
    "높이 변화는 동작 자체입니다.",
]
ly2 = ly + 48
for ln in legend:
    d0.text((lx + 16, ly2), ln, font=font(14), fill=(71, 85, 105))
    ly2 += 22


def draw_slot(slot):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    for i, (sid, name, seq, _) in enumerate(GRID):
        cx, cy = CELLS[i]
        k = slot % len(seq)
        fn = seq[k]
        ax = cx + (CELL_W - ART) // 2
        ay = cy + 8
        # 옅은 바닥/중심선
        fy = ay + int(450 * SC)
        cxm = ax + int(240 * SC)
        d.line([ax, fy, ax + ART - 1, fy], fill=(255, 205, 205), width=2)
        d.line([cxm, ay, cxm, ay + ART - 1], fill=(255, 222, 222), width=1)
        im.paste(IMGS[fn], (ax, ay), IMGS[fn])
        # ①②③ 배지
        badge = "①②③④"[k]
        ncol = (37, 99, 235) if k % 2 == 0 else (234, 88, 12)
        d.rounded_rectangle([cx + 10, cy + 10, cx + 46, cy + 46], radius=10, fill=ncol)
        bw = d.textlength(badge, font=font(22, True))
        d.text((cx + 28 - bw / 2, cy + 14), badge, font=font(22, True), fill=(255, 255, 255))
        # 컷 이름
        lf = font(12)
        lw = d.textlength(fn + ".webp", font=lf)
        d.text((cx + (CELL_W - lw) / 2, cy + 6), fn + ".webp", font=lf, fill=(148, 163, 184))
    return im


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", OUT],
        stdin=subprocess.PIPE)
    per_slot = round(STEP * FPS)      # 0.48 × 25 = 12 프레임
    cache = {}
    for slot in range(SLOTS):
        if slot not in cache:
            cache[slot] = draw_slot(slot).tobytes()
        for _ in range(per_slot):
            proc.stdin.write(cache[slot])
    proc.stdin.close()
    rc = proc.wait()
    print("saved", OUT, os.path.getsize(OUT) // 1024, "KB", "frames", SLOTS * per_slot, "rc", rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
