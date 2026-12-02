#!/usr/bin/env python3
"""
CIRCUIT PICK 43종목 캐릭터 일러스트 생성기
------------------------------------------------
`img/ex/{id}.webp` 512×512(투명 배경)를 다시 만들 때 씁니다.

준비물
  · `images` 명령 (프롬프트 + --edit 로 같은 캐릭터를 유지)
  · Pillow

원본 캐릭터 기준: img/ex/frontkick.webp (앞차기 아이돌 샘플)
실행
  python3 tests/make-ex-art.py                # 없는 그림만 만들기
  python3 tests/make-ex-art.py squat plank     # 골라서 다시 만들기
  python3 tests/make-ex-art.py --all           # 43장 전부 다시 만들기
"""
import os
import subprocess
import sys
from collections import deque

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)                       # 작업 디렉터리(workspace)
EX_DIR = os.path.join(ROOT, "img", "ex")
RAW_DIR = os.path.join(ROOT, "build", "ex-raw")
BASE = os.path.join(os.path.basename(ROOT), "img", "ex", "frontkick.webp")   # 기준 그림
STYLE = ("keeping the exact same cute Korean Taekwondo kid character in white dobok and black belt, "
         "clean modern 2D game-card vector illustration, crisp lines, pure white background, no text, centered")

# DECK(core.js) 순서 그대로 43종목
PROMPTS = {
    # ── 유산소 ──
    "jog": "running in place with knees lifted, both elbows bent and pumping",
    "jumpingjack": "doing a jumping jack with both arms raised overhead and legs spread wide",
    "kneeup": "high knee running in place, lifting one knee up to belly height, opposite arm bent forward",
    "steptouch": "doing an aerobic step touch, standing with one leg stretched out to the side and toes pointed, one arm raised overhead",
    "sideskip": "side skipping to the left with both feet apart, arms swinging naturally",
    "shadowrun": "sprinting in place at top speed, leaning slightly forward, arms pumping fast",
    "shuttle": "sprinting forward in a shuttle run, one arm forward and one arm back, moving fast",
    "burpee": "finishing a burpee with an explosive jump, both arms raised overhead, body extended",
    # ── 하체 ──
    "squat": "doing a deep bodyweight squat with both arms extended straight forward",
    "lunge": "in a deep forward lunge, front knee bent 90 degrees, back knee low, hands on hips",
    "wallsit": "sitting in a wall sit with the back flat against a plain white wall, knees bent at a right angle like sitting on an invisible chair, both arms stretched straight forward",
    "calf": "reaching high up on tiptoes, both arms stretched overhead and both heels lifted off the ground, body stretched tall, excited happy face",
    "sumo": "in a wide sumo squat with feet far apart and hands together in front of the chest",
    "flamingo": "standing on one leg with the other knee lifted high, both arms out to the sides for balance",
    "bridge": "doing a hip bridge seen from the side, lying with the upper back and head on the floor, knees bent and feet flat, hips lifted high so the body slopes straight from shoulders to knees",
    "stairs": "stepping up onto a stair step, one foot raised high on the step, arms swinging",
    "tigerjump": "doing a tiger jump in mid air with knees tucked up and both hands shaped like tiger claws",
    "jumpsquat": "jumping high out of a squat, arms swung back and legs slightly bent in mid air",
    # ── 상체 ──
    "pushup": "holding the top of a push-up with the body a straight line from head to heels, both arms straight and palms on the floor under the shoulders, toes on the floor",
    "wallpush": "doing a wall push-up leaning against a wall with both palms flat on the wall, elbows bent",
    "shouldertap": "holding a high plank while one hand taps the opposite shoulder",
    "armcircle": "standing with both arms stretched out to the sides drawing big circles",
    "towelrow": "standing and pulling a towel with both hands toward the chest, elbows pulled back",
    "superman": "lying on the stomach in a superman pose with arms and legs lifted off the floor",
    "clappush": "launching off the floor in a clap push-up, body straight in the air above the ground, both hands clapped together under the chest",
    # ── 코어 ──
    "plank": "holding a forearm plank with the body in one straight line from head to heels",
    "crunch": "doing a crunch lying on the back with knees bent and shoulders lifted off the floor",
    "bicycle": "doing a bicycle crunch lying on the back, torso curled up, one elbow reaching toward the opposite bent knee while the other leg extends straight",
    "russian": "seated in a russian twist with knees bent and torso rotated to one side, both hands clasped together at one hip",
    "legraise": "lying on the back doing a leg raise with both legs lifted straight up",
    "sideplank": "holding a side plank propped on one bent forearm, hips lifted high and body a straight diagonal line, the top arm pointing up to the sky",
    "deadbug": "doing the dead bug exercise on the back, one arm and the opposite leg extended out",
    "plankjack": "holding a plank with legs jumped wide apart in a plank jack",
    "vup": "doing a V-up, sitting up with both arms and legs raised to form a V shape",
    # ── 태권도 ──
    "frontkick": None,  # 기준 그림 그대로 사용
    "roundkick": "doing a roundhouse kick with the supporting foot turned and the kicking leg whipping horizontally across",
    "sidekick": "doing a side kick with the body turned sideways and the kicking leg extended to the side, foot blade leading",
    "backkick": "doing a back kick facing away, striking straight backward with the heel while looking over the shoulder",
    "fastkick": "doing rapid alternating front kicks, one knee raised high with the other foot planted",
    "poomsae": "in a taekwondo poomsae front stance punching forward with one fist, the other fist at the waist",
    "stance": "switching stance from a horse riding stance to a long front stance with both fists ready at the belt",
    "footstep": "doing quick light footwork, tapping the ball of the front foot forward with both fists up in guard",
    "spin360": "performing a 360 degree jumping spin kick in mid air with the whole body rotating",
}


def cutout(im, tol=236):
    """가장자리에서 이어진 흰 배경만 투명하게 (도복의 흰색은 유지)"""
    im = im.convert("RGB")
    w, h = im.size
    px = im.load()
    bg = bytearray(w * h)
    dq = deque()

    def is_bg(x, y):
        r, g, b = px[x, y]
        return r >= tol and g >= tol and b >= tol

    for x in range(w):
        for y in (0, h - 1):
            if not bg[y * w + x] and is_bg(x, y):
                bg[y * w + x] = 1
                dq.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not bg[y * w + x] and is_bg(x, y):
                bg[y * w + x] = 1
                dq.append((x, y))
    while dq:
        x, y = dq.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny * w + nx] and is_bg(nx, ny):
                bg[ny * w + nx] = 1
                dq.append((nx, ny))
    mask = Image.frombytes("L", (w, h), bytes(255 if not v else 0 for v in bg))
    mask = mask.filter(ImageFilter.GaussianBlur(0.8))
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def normalize(src, dst, size=512, box=470, quality=86):
    """512×512 투명 WebP (캐릭터를 중앙에, 카드마다 같은 비율로)"""
    im = cutout(Image.open(src))
    bbox = im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    im.thumbnail((box, box), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    canvas.save(dst, "WEBP", quality=quality, method=6)
    return os.path.getsize(dst)


def main(argv):
    os.makedirs(RAW_DIR, exist_ok=True)
    want_all = "--all" in argv
    ids = [a for a in argv if not a.startswith("--")] or list(PROMPTS)
    for i in ids:
        if i not in PROMPTS:
            print("모르는 종목:", i)
            continue
        dst = os.path.join(EX_DIR, i + ".webp")
        if PROMPTS[i] is None:
            print("skip", i, "(기준 그림 유지)")
            continue
        if os.path.exists(dst) and not want_all and not [a for a in argv if a == i]:
            print("skip", i, "(이미 있음 — 다시 만들려면 id를 직접 지정)")
            continue
        raw = os.path.join(RAW_DIR, i + ".png")
        prompt = PROMPTS[i] + ", " + STYLE
        subprocess.run(["images", prompt, "--edit", BASE,
                        "--out", os.path.relpath(raw, WS).replace(os.sep, "/")],
                       check=True, cwd=WS)
        size = normalize(raw, dst)
        os.remove(raw)
        print("ok  %-12s %5.1f KB" % (i, size / 1024))


if __name__ == "__main__":
    main(sys.argv[1:])
