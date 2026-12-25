#!/usr/bin/env python3
"""
CIRCUIT PICK v50 (Patch 1.0.50) — 17종 애니메이션 '위치·크기 0px 고정' (Pixel-Perfect Anchor & Scale Lock)
================================================================================
v47~v49 는 컷마다 따로 그리거나 '유니온 바운딩 박스(440px)' 로만 맞춰서, 컷이 바뀔 때
머리 중심 X / 머리 꼭대기 Y / 머리 크기(스케일) / 바닥선이 몇십 px 씩 튀었다.

v50 은 그림을 새로 그리지 않고, 각 프레임에서 머리(머리카락+얼굴 피부)와 바닥선을
측정해 '스케일 + 이동' 만으로 정확히 겹친다.

  Group A — 좌우 대칭 7세트 (toetap·jog·highknee_slow·spotpunch·lowblock·midblock·highblock)
    · 세트마다 가장 깔끔한 기준 컷 1장을 마스터로 삼아
      머리 중심 X → 239.5 (캔버스 세로 중심선), 키 432px(머리 끝 18 · 발바닥 450) 로 정규화
    · 2번 컷 = 마스터를 세로 중심선(X=239.5) 기준 정확히 좌우 반전
      + 얼굴/머리카락은 반전하지 않은 원본 머리를 그대로 덧붙임(아트웍이 좌우 반전으로
        이질감이 없는지 시각 확인 후 결정) → 머리 X·Y·크기·발 앵커 드리프트 0px
  Group B — 제자리 세로/동작 6세트 (jumpingjack·steptouch·squat·calf·frontkick·jumpsquat)
    · 기준(서기) 컷: 키 432px · 발바닥 450 · 머리 중심 239.5
    · 2번 컷: 머리 크기(√머리면적)를 기준 컷과 일치하도록 스케일 → 머리 중심 X 239.5,
      바닥 접촉 발을 450 에 고정 (jumpsquat 공중 컷은 머리 꼭대기 18 고정 → 발이 10px 공중)
  Group C — 바닥 3세트 (bridge·crunch·superman) + burpee 4단계
    · bridge  : 머리·어깨·발이 그대로인 채 엉덩이만 들리도록 머리 크기·X·바닥선 고정
    · crunch  : 발·엉덩이(바닥) 를 기준으로 머리 크기를 맞춰 상체만 말아올림
    · superman: 머리 크기를 맞추고 허리(벨트) X + 배·엉덩이 바닥선 고정 → 위로만 아치
    · burpee  : burpee_1(스쿼트)·burpee_2(엉덩이 들기/플랭크)·burpee_3(점프) 머리 크기 동일,
      스쿼트·점프는 머리 중심 X 239.5, 플랭크는 바닥선 450 에 나란히

입력: build/ex-v50-orig/*.webp  (v49 원본 백업 — 재실행해도 같은 결과)
출력: img/ex/*.webp (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v50.py
      python3 tests/make-ex-art-v50.py --drift   # 전/후 드리프트 표만 출력
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "build", "ex-v50-orig")
OUT_DIR = os.path.join(ROOT, "img", "ex")
WORK_DIR = os.path.join(ROOT, "build", "ex-v50-work")

SIZE = 480
CX = 240.0            # 세로 중심선 — 캔버스 중심이자 좌우 반전 축 (x' = 480 - x)
FLOOR_Y = 450.0       # 바닥선 (발바닥 / 바닥 접촉 경계, 연속 좌표)
TOP_Y = 18.0          # 서기 자세 머리 꼭대기 경계
STAND_H = 432.0       # 서기 자세 키 (18 ~ 450)
MAX_TALL = 440.0      # 계단식 동작 컷이 넘지 않을 최대 높이 (꼭대기 ≥ 10px)
QUALITY = 90

# ── 세트 정의 ────────────────────────────────────────────────────────────────
GROUP_A = [  # (세트, 기준(마스터) 컷, 반전 컷)
    ("toetap", "toetap_1", "toetap_2"),
    ("jog", "jog", "jog_1"),
    ("highknee_slow", "highknee_slow_1", "highknee_slow_2"),
    ("spotpunch", "spotpunch_1", "spotpunch_2"),
    ("lowblock", "lowblock_1", "lowblock_2"),
    ("midblock", "midblock_1", "midblock_2"),
    ("highblock", "highblock_1", "highblock_2"),
]

GROUP_B = [  # (세트, 기준(서기) 컷, 동작 컷, 동작 컷 세로 기준)
    ("jumpingjack", "jumpingjack_1", "jumpingjack", "ground"),
    ("steptouch", "steptouch_1", "steptouch", "ground"),
    ("squat", "squat_1", "squat", "ground"),
    ("calf", "calf_1", "calf", "ground"),
    ("frontkick", "frontkick_1", "frontkick", "ground"),
    ("jumpsquat", "jumpsquat_1", "jumpsquat", "top"),
]

BURPEE_ID = "burpee"
BURPEE_FRAMES = ["burpee_1", "burpee_2", "burpee_3"]
BURPEE_TARGET_SQRTA = 88.3   # burpee_3 이 440px 안에 들어오는 최대 공통 머리 크기

SETS = [
    ("burpee", ["burpee_1", "burpee_2", "burpee_3"]),
    ("jumpsquat", ["jumpsquat_1", "jumpsquat"]),
    ("toetap", ["toetap_1", "toetap_2"]),
    ("jog", ["jog", "jog_1"]),
    ("jumpingjack", ["jumpingjack_1", "jumpingjack"]),
    ("steptouch", ["steptouch_1", "steptouch"]),
    ("squat", ["squat_1", "squat"]),
    ("calf", ["calf_1", "calf"]),
    ("bridge", ["bridge_1", "bridge"]),
    ("superman", ["superman_1", "superman"]),
    ("crunch", ["crunch_1", "crunch"]),
    ("frontkick", ["frontkick_1", "frontkick"]),
    ("highknee_slow", ["highknee_slow_1", "highknee_slow_2"]),
    ("spotpunch", ["spotpunch_1", "spotpunch_2"]),
    ("lowblock", ["lowblock_1", "lowblock_2"]),
    ("midblock", ["midblock_1", "midblock_2"]),
    ("highblock", ["highblock_1", "highblock_2"]),
]


# ── 측정 ─────────────────────────────────────────────────────────────────────
def load_rgba(path):
    return np.array(Image.open(path).convert("RGBA"))


def recon(marker, mask, iters=24):
    """형태학적 재구성: marker(머리카락 덩어리)에서 mask(어두운 픽셀) 안쪽만 따라 키움."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    cur = marker.copy()
    for _ in range(iters):
        nxt = cv2.dilate(cur, k) & mask
        if np.array_equal(nxt, cur):
            break
        cur = nxt
    return cur


def measure(arr):
    """머리(머리카락+얼굴) / 몸 전체 / 바닥선 측정."""
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = 0.299 * r + 0.587 * g + 0.114 * b
    ys, xs = np.where(al > 0)
    bx0, bx1, by0, by1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    H = by1 - by0 + 1

    dark = ((L < 100) & (al > 0)).astype(np.uint8)
    hair_o = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hair_o, 8)
    cands = []
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        x, y, w, h = map(int, stats[i, :4])
        if area >= 500 and y <= by0 + 0.30 * H:      # 머리카락은 몸 맨 위쪽
            cands.append((area, i))
    if not cands:
        raise SystemExit("head hair not found")
    area, hi = max(cands)
    hx, hy, hw, hh = map(int, stats[hi, :4])
    hair_marker = (lab == hi).astype(np.uint8)

    skin = ((al > 0) & (r > 170) & (r - b > 50) & (g - b > 20) & (r > g + 15)).astype(np.uint8)
    skin_o = cv2.morphologyEx(skin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n2, lab2, stats2, _ = cv2.connectedComponentsWithStats(skin_o, 8)
    hcx, hcy = hx + hw / 2.0, hy + hh / 2.0
    best = None
    for i in range(1, n2):
        area2 = int(stats2[i, cv2.CC_STAT_AREA])
        if area2 < 400:
            continue
        x, y, w, h = map(int, stats2[i, :4])
        oy = max(0, max(hy, y) - min(hy + hh, y + h))
        cx2, cy2 = x + w / 2.0, y + h / 2.0
        dist = ((cx2 - hcx) ** 2 + (cy2 - hcy) ** 2) ** 0.5
        if dist <= 0.9 * max(hw, hh) + 30 and oy <= 0.35 * hh:
            score = area2 - dist * 8
            if best is None or score > best[0]:
                best = (score, i)
    if best is None:
        raise SystemExit("face not found")
    fi = best[1]
    fx, fy, fw, fh = map(int, stats2[fi, :4])
    fa = int(stats2[fi, cv2.CC_STAT_AREA])
    face_marker = (lab2 == fi).astype(np.uint8)

    # 머리 마스크: 머리카락 덩어리 + 얼굴(피부) + 두 검은 외곽선까지 재구성 → 구멍 메움
    rec_hair = recon(hair_marker, dark)
    rec_face = recon(face_marker, ((dark | skin) & al).astype(np.uint8))
    hm = np.clip(rec_hair + rec_face, 0, 1).astype(np.uint8)
    hm = cv2.morphologyEx(hm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    # 구멍(눈·입 등) 메움
    flood = hm.copy()
    ff = np.zeros((hm.shape[0] + 2, hm.shape[1] + 2), np.uint8)
    inv = (1 - hm).astype(np.uint8)
    cv2.floodFill(inv, ff, (0, 0), 0)
    hm = np.clip(hm + inv, 0, 1).astype(np.uint8)

    ux0, uy0 = min(hx, fx), min(hy, fy)
    ux1, uy1 = max(hx + hw, fx + fw), max(hy + hh, fy + fh)
    return dict(
        size=(arr.shape[1], arr.shape[0]),
        body=(bx0, by0, bx1, by1),
        head=(ux0, uy0, ux1 - ux0, uy1 - uy0),
        hair=(hx, hy, hw, hh), face=(fx, fy, fw, fh),
        head_area=int(area + fa),
        sqrtA=float((area + fa) ** 0.5),
        head_cx=float((ux0 + ux1) / 2.0),
        head_top=int(uy0), chin=int(uy1),
        head_mask=hm,
    )


# ── 변환 ─────────────────────────────────────────────────────────────────────
def warp_pm(arr, s, tx, ty):
    """premultiplied-alpha Lanczos4 affine warp → 480×480 RGBA."""
    src = arr.astype(np.float32)
    a = src[..., 3:4] / 255.0
    pm = src.copy()
    pm[..., :3] *= a
    M = np.float32([[s, 0, tx], [0, s, ty]])
    out = cv2.warpAffine(pm, M, (SIZE, SIZE), flags=cv2.INTER_LANCZOS4,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    out = np.clip(out, 0, None)
    ao = out[..., 3:4]
    rgb = np.where(ao > 0.4, out[..., :3] * 255.0 / np.maximum(ao, 1e-3), 0.0)
    res = np.concatenate([np.clip(rgb, 0, 255), np.clip(ao, 0, 255)], axis=-1)
    return res.round().astype(np.uint8)


def warp_mask(mask, s, tx, ty):
    M = np.float32([[s, 0, tx], [0, s, ty]])
    return cv2.warpAffine(mask.astype(np.float32), M, (SIZE, SIZE), flags=cv2.INTER_LINEAR)


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def to_premult(arr):
    f = arr.astype(np.float32)
    a = f[..., 3:4] / 255.0
    p = f.copy()
    p[..., :3] *= a
    return p


def from_premult(p):
    ao = p[..., 3:4]
    rgb = np.where(ao > 0.4, p[..., :3] * 255.0 / np.maximum(ao, 1e-3), 0.0)
    return np.concatenate([np.clip(rgb, 0, 255), np.clip(ao, 0, 255)], axis=-1).round().astype(np.uint8)


def mirror_with_head(out1, headmask_out):
    """세로 중심선(X=239.5) 대칭 반전 + 반전되지 않은 원본 머리(외곽선 포함)를 덧붙임."""
    flipped = out1[:, ::-1].copy()
    m = (headmask_out > 0.5).astype(np.uint8)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=1)
    # 단단한 마스크 — 머리 실루엣 픽셀은 100% 원본(out1) 그대로 (면적·외곽선 변화 0)
    out2 = flipped.copy()
    out2[m > 0] = out1[m > 0]
    return out2


def mirror_plain(out1):
    return out1[:, ::-1].copy()


# ── 세트별 배치 ──────────────────────────────────────────────────────────────
def build_group_a(keep_head=False):
    log = []
    for sid, master, mate in GROUP_A:
        arr = load_rgba(os.path.join(SRC_DIR, master + ".webp"))
        m = measure(arr)
        x0, y0, x1, y1 = m["body"]
        h = y1 - y0 + 1
        s = STAND_H / h
        ty = TOP_Y - s * (y0 - 0.5)
        tx = CX - s * m["head_cx"]
        # 측정 bbox 중심이 정확히 240.0 에 오도록 1px 단위 미세 보정
        for _ in range(5):
            out1 = warp_pm(arr, s, tx, ty)
            err = CX - measure(out1)["head_cx"]
            if abs(err) < 0.4:
                break
            tx += err
        hm = warp_mask(m["head_mask"], s, tx, ty)
        hm = (hm > 0.5).astype(np.float32)
        out2 = mirror_with_head(out1, hm) if keep_head else mirror_plain(out1)
        save_webp(out1, master)
        save_webp(out2, mate)
        log.append(f"  A {sid:14s} master={master:16s} s={s:.4f} tx={tx:7.2f} ty={ty:7.2f}  -> {master}.webp / {mate}.webp")
    return log


def build_group_b():
    log = []
    for sid, ref, other, mode in GROUP_B:
        a1 = load_rgba(os.path.join(SRC_DIR, ref + ".webp"))
        a2 = load_rgba(os.path.join(SRC_DIR, other + ".webp"))
        m1, m2 = measure(a1), measure(a2)
        x0, y0, x1, y1 = m1["body"]
        h1 = y1 - y0 + 1
        X0, Y0, X1, Y1 = m2["body"]
        h2 = Y1 - Y0 + 1
        k1 = min(STAND_H / h1, (MAX_TALL / h2) * m2["sqrtA"] / m1["sqrtA"])
        k2 = k1 * m1["sqrtA"] / m2["sqrtA"]
        # 기준(서기) 컷: 발바닥 450, 머리 중심 240.0 (1px 단위 미세 보정)
        tx1 = CX - k1 * m1["head_cx"]
        ty1 = FLOOR_Y - k1 * (y1 + 0.5)
        for _ in range(5):
            out1 = warp_pm(a1, k1, tx1, ty1)
            err = CX - measure(out1)["head_cx"]
            if abs(err) < 0.4:
                break
            tx1 += err
        # 동작 컷: 머리 중심 240.0, 세로는 ground(발바닥 450) 또는 top(머리 꼭대기 18)
        tx2 = CX - k2 * m2["head_cx"]
        if mode == "ground":
            ty2 = FLOOR_Y - k2 * (Y1 + 0.5)
        else:
            ty2 = TOP_Y - k2 * (Y0 - 0.5)
        for _ in range(5):
            out2 = warp_pm(a2, k2, tx2, ty2)
            err = CX - measure(out2)["head_cx"]
            if abs(err) < 0.4:
                break
            tx2 += err
        save_webp(out1, ref)
        save_webp(out2, other)
        log.append(f"  B {sid:14s} k1={k1:.4f} k2={k2:.4f} h1={h1 * k1:5.1f} h2={h2 * k2:5.1f} mode2={mode:6s} -> {ref}.webp / {other}.webp")
    return log


def build_group_c():
    log = []
    # bridge: 기준 bridge_1(내리기) 그대로, 2번(bridge, 들기)은 머리 크기·머리 X·바닥선 고정
    for sid, f1, f2 in [("bridge", "bridge_1", "bridge"), ("crunch", "crunch_1", "crunch")]:
        a1 = load_rgba(os.path.join(SRC_DIR, f1 + ".webp"))
        a2 = load_rgba(os.path.join(SRC_DIR, f2 + ".webp"))
        m1, m2 = measure(a1), measure(a2)
        k1 = 1.0
        _, _, _, y1 = m1["body"]
        X0, Y0, X1, Y1 = m2["body"]
        k2 = k1 * m1["sqrtA"] / m2["sqrtA"]
        if sid == "bridge":
            tx1, tx2 = 0.0, 0.0          # 이미 머리·발 X 일치 (같은 X 로 미세 보정)
            tx1 = m1["head_cx"] - (m1["head_cx"] + 0.0)  # 0 유지
            tx2 = (m1["head_cx"] + tx1) - k2 * m2["head_cx"]
        else:
            # crunch: 바닥의 두 발(왼쪽) 중심 X 를 기준으로 — 실측 결과 tx=0
            tx1, tx2 = 0.0, 0.0
        ty1 = FLOOR_Y - k1 * (y1 + 0.5)
        ty2 = FLOOR_Y - k2 * (Y1 + 0.5)
        out1 = warp_pm(a1, k1, tx1, ty1)
        out2 = warp_pm(a2, k2, tx2, ty2)
        save_webp(out1, f1)
        save_webp(out2, f2)
        log.append(f"  C {sid:14s} k1={k1:.4f} k2={k2:.4f} tx1={tx1:6.2f} tx2={tx2:6.2f} ty1={ty1:7.2f} ty2={ty2:7.2f}")

    # superman: 머리 크기 일치 + 벨트(허리) X 고정 + 배·엉덩이 바닥선 고정
    a1 = load_rgba(os.path.join(SRC_DIR, "superman_1.webp"))
    a2 = load_rgba(os.path.join(SRC_DIR, "superman.webp"))
    m1, m2 = measure(a1), measure(a2)
    k1 = 1.0
    _, _, _, y1 = m1["body"]
    X0, Y0, X1, Y1 = m2["body"]
    k2 = k1 * m1["sqrtA"] / m2["sqrtA"]
    ty1 = FLOOR_Y - k1 * (y1 + 0.5)
    # 벨트 덩어리 중심 (어두운 성분 중 머리카락 다음으로 큰 것)
    def belt_centroid(arr, m):
        a = arr.astype(np.int32)
        al = (a[..., 3] > 40)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        L = 0.299 * r + 0.587 * g + 0.114 * b
        dark = ((L < 100) & al).astype(np.uint8)
        do = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        n, lab, stats, cent = cv2.connectedComponentsWithStats(do, 8)
        hm = m["head_mask"]
        best = None
        for i in range(1, n):
            area = int(stats[i, cv2.CC_STAT_AREA])
            if area < 800 or area > 8000:
                continue
            ys, xs = np.where(lab == i)
            if hm[ys, xs].mean() > 0.5:      # 머리카락 성분 제외
                continue
            if best is None or area > best[0]:
                best = (area, float(cent[i][0]), float(cent[i][1]))
        return best
    b1 = belt_centroid(a1, m1)
    b2 = belt_centroid(a2, m2)
    tx1 = 0.0
    belt1_x = b1[1] + tx1
    belt1_y = b1[2] + ty1
    tx2 = belt1_x - k2 * b2[1]
    # 세로: 엉덩이/배 접촉선 — 기준 컷의 벨트 아래 끝(y1)에 2번 컷의 몸통(벨트 꼬리 제외) 바닥을 맞춤
    # 2번 컷 아래로 늘어진 벨트 꼬리는 15px 정도 바닥선 위/아래로 자연스럽게 둔다
    ty2 = belt1_y - k2 * b2[2] + 5.0
    out1 = warp_pm(a1, k1, tx1, ty1)
    out2 = warp_pm(a2, k2, tx2, ty2)
    save_webp(out1, "superman_1")
    save_webp(out2, "superman")
    log.append(f"  C {'superman':14s} k1={k1:.4f} k2={k2:.4f} belt1={b1} belt2={b2} tx2={tx2:6.2f} ty2={ty2:7.2f}")
    return log


def build_burpee():
    log = []
    T = BURPEE_TARGET_SQRTA
    for name in BURPEE_FRAMES:
        arr = load_rgba(os.path.join(SRC_DIR, name + ".webp"))
        m = measure(arr)
        x0, y0, x1, y1 = m["body"]
        s = T / m["sqrtA"]
        if name == "burpee_2":
            # 플랭크: 가로 중심(바운딩 박스 중심) 239.5, 바닥선 450
            tx = CX - s * ((x0 + x1) / 2.0)
        else:
            tx = CX - s * m["head_cx"]
        ty = FLOOR_Y - s * (y1 + 0.5)
        out = warp_pm(arr, s, tx, ty)
        save_webp(out, name)
        log.append(f"  D burpee {name:10s} s={s:.4f} tx={tx:7.2f} ty={ty:7.2f} h={((y1 - y0 + 1) * s):5.1f}")
    return log


# ── 드리프트 표 (전/후) ──────────────────────────────────────────────────────
def drift_of(files, dir_):
    """세트 프레임들을 480 표시 좌표로 측정해 드리프트 계산."""
    cxs, tops, scales, bots = [], [], [], []
    for f in files:
        p = os.path.join(dir_, f + ".webp")
        arr = load_rgba(p)
        df = 480.0 / arr.shape[1]          # 512 파일은 480 박스에 contain 표시 → 0.9375
        m = measure(arr)
        cxs.append(m["head_cx"] * df)
        tops.append(m["head_top"] * df)
        scales.append(m["sqrtA"] * df)
        bots.append(m["body"][3] * df)
    mean_s = sum(scales) / len(scales)
    return dict(
        dx=max(cxs) - min(cxs),
        dy=max(tops) - min(tops),
        dscale=(max(scales) - min(scales)) / mean_s * 100.0,
        dfloor=max(bots) - min(bots),
    )


def print_drift(which):
    print(f"\n드리프트 — {which}")
    print(f"{'세트':14s} {'Δhead_x':>8s} {'Δhead_y':>8s} {'Δhead_scale':>11s} {'Δfloor_y':>9s}")
    tot = []
    for sid, files in SETS:
        if which == "BEFORE":
            d = drift_of(files, SRC_DIR)
        else:
            d = drift_of(files, OUT_DIR)
        tot.append(d)
        print(f"{sid:14s} {d['dx']:7.1f}px {d['dy']:7.1f}px {d['dscale']:9.2f}% {d['dfloor']:7.1f}px")
    return tot


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(WORK_DIR, exist_ok=True)
    if "--drift" in sys.argv:
        print_drift("BEFORE")
        print_drift("AFTER")
        sys.exit(0)
    print("== Group A (좌우 대칭 7세트: 마스터 정규화 + 중심선 반전) ==")
    for ln in build_group_a(keep_head=("--keep-head" in sys.argv)):
        print(ln)
    print("== Group B (제자리 6세트: 머리 크기 일치 + 머리 X/바닥선 고정) ==")
    for ln in build_group_b():
        print(ln)
    print("== Group C (바닥 3세트) ==")
    for ln in build_group_c():
        print(ln)
    print("== burpee (4단계) ==")
    for ln in build_burpee():
        print(ln)
    print_drift("BEFORE")
    print_drift("AFTER")
