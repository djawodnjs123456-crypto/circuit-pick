#!/usr/bin/env python3
"""CIRCUIT PICK v49 동적 2컷 미리보기 MP4 → downloads/cp-v49-anim-preview.mp4

3×2 그리드 · 480ms 마다 ①↔② · 4 사이클 × 3회 반복 · 흰 배경 + 한글 라벨
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EX = os.path.join(ROOT, "img", "ex")
OUT = os.path.join(WS, "downloads", "cp-v49-anim-preview.mp4")
FONT = "/workspace/scratch/tmpfonts/NotoSansKR-500.ttf"
FONT_B = "/workspace/scratch/tmpfonts/NotoSansKR-800.ttf"

W, H = 1600, 1000
FPS = 30
STEP = 0.48          # 480ms per frame
GRID = [
    ("jog", "제자리 달리기", ["jog.webp", "jog_1.webp"], "오른팔↑ · 왼무릎  ↔  왼팔↑ · 오른무릎"),
    ("highknee_slow", "무릎 높이 들기", ["highknee_slow_1.webp", "highknee_slow_2.webp"], "왼무릎↑ · 오른팔  ↔  오른무릎↑ · 왼팔"),
    ("spotpunch", "제자리 주먹 지르기", ["spotpunch_1.webp", "spotpunch_2.webp"], "왼팔 지르기  ↔  오른팔 지르기"),
    ("lowblock", "아래막기", ["lowblock_1.webp", "lowblock_2.webp"], "왼팔 아래막기  ↔  오른팔 아래막기"),
    ("midblock", "몸통막기", ["midblock_1.webp", "midblock_2.webp"], "왼팔 몸통막기  ↔  오른팔 몸통막기"),
    ("highblock", "얼굴막기", ["highblock_1.webp", "highblock_2.webp"], "왼팔 얼굴막기  ↔  오른팔 얼굴막기"),
]


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def load_frames(pair):
    out = []
    for n in pair:
        im = Image.open(os.path.join(EX, n)).convert("RGBA")
        if im.size != (480, 480):
            im = im.resize((480, 480), Image.LANCZOS)
        out.append(im)
    return out


PAIR_IMGS = {g[0]: load_frames(g[2]) for g in GRID}

TITLE_H = 110
M = 36
COLS, ROWS = 3, 2
GAP = 22
CELL_W = (W - M * 2 - GAP * (COLS - 1)) // COLS
CELL_H = (H - TITLE_H - M - GAP * (ROWS - 1)) // ROWS

BASE = Image.new("RGB", (W, H), (255, 255, 255))
d0 = ImageDraw.Draw(BASE)
d0.text((M, 26), "서킷픽 v49 — 새 동적 2컷 미리보기", font=font(44, True), fill=(17, 24, 39))
tw = d0.textlength("480ms 마다 ①↔② 순환 · 4사이클 × 3회 반복", font=font(22))
d0.text((W - M - tw, 44), "480ms 마다 ①↔② 순환 · 4사이클 × 3회 반복", font=font(22), fill=(71, 85, 105))
d0.line([(M, TITLE_H - 14), (W - M, TITLE_H - 14)], fill=(203, 213, 225), width=2)

# 각 셀의 고정 테두리/제목 영역
CELLS = []
for i, (pid, name, pair, cue) in enumerate(GRID):
    cx = M + (i % COLS) * (CELL_W + GAP)
    cy = TITLE_H + (i // COLS) * (CELL_H + GAP)
    CELLS.append((i, pid, name, cue, cx, cy))


def draw_frame(state):
    """state = 0 → ①, 1 → ②"""
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    for i, pid, name, cue, cx, cy in CELLS:
        # 카드
        d.rounded_rectangle([cx, cy, cx + CELL_W - 1, cy + CELL_H - 1], radius=24, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        # 그림
        art = PAIR_IMGS[pid][state].resize((CELL_H - 150, CELL_H - 150), Image.LANCZOS)
        ax = cx + (CELL_W - art.width) // 2
        ay = cy + 10
        im.paste(art, (ax, ay), art)
        # ① / ② 배지
        badge = "①" if state == 0 else "②"
        bc = (37, 99, 235) if state == 0 else (234, 88, 12)
        d.rounded_rectangle([cx + 16, cy + 16, cx + 58, cy + 60], radius=14, fill=bc)
        d.text((cx + 24, cy + 20), badge, font=font(24, True), fill=(255, 255, 255))
        # 이름 · 안내
        nf = font(28, True)
        nw = d.textlength(name, font=nf)
        d.text((cx + (CELL_W - nw) / 2, cy + CELL_H - 92), name, font=nf, fill=(17, 24, 39))
        cf = font(17)
        cw = d.textlength(cue, font=cf)
        d.text((cx + (CELL_W - cw) / 2, cy + CELL_H - 48), cue, font=cf, fill=(71, 85, 105))
    return im


def main():
    # 4 사이클(= 8 상태) × 3회 반복 → 24 상태, 마지막에 ① 1초 정지
    states = [s % 2 for s in range(8)] * 3
    durations = [STEP] * len(states) + [1.0]
    states = states + [0]

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", OUT],
        stdin=subprocess.PIPE)
    cache = {}
    for st, dur in zip(states, durations):
        if st not in cache:
            cache[st] = draw_frame(st).tobytes()
        n = max(1, round(dur * FPS))
        for _ in range(n):
            proc.stdin.write(cache[st])
    proc.stdin.close()
    rc = proc.wait()
    print("saved", OUT, os.path.getsize(OUT) // 1024, "KB", "rc", rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
