#!/usr/bin/env python3
"""
CIRCUIT PICK ⚡ 초능력 피구 카드 일러스트 생성기 (v23)
------------------------------------------------------------
`img/dodge_{id}.webp` 512×512(투명 배경)를 만듭니다.

★ 2026-12-14 사용자 지시: "일러스트는 그 능력과 맞게 해줘야해! 꼭 태권도랑 연관있지 않아도 돼!"
  → 도복 입은 아이를 기준 그림으로 쓰지 않고, 초능력 자체의 판타지/게임 카드 느낌으로 그립니다.

준비물
  · `images` 명령
  · Pillow

실행
  python3 tests/make-dodge-art.py                 # 없는 그림만 만들기
  python3 tests/make-dodge-art.py lefthand magnet # 골라서 다시 만들기
  python3 tests/make-dodge-art.py --all           # 10장 전부 다시 만들기
"""
import os
import subprocess
import sys
from collections import deque

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)                       # 작업 디렉터리(workspace)
ART_DIR = os.path.join(ROOT, "img")
RAW_DIR = os.path.join(ROOT, "build", "dodge-raw")
STYLE = ("premium fantasy trading-card illustration, one clear centered subject, dramatic glowing magic effects, "
         "rich saturated colors, crisp clean vector-painted shapes, soft rim light, "
         "pure white background, no text, no letters, no numbers, no watermark, no frame")

# core.js DODGE.CARDS 순서 그대로 (10종) — 능력 하나에 그림 하나
PROMPTS = {
    # ⭐️ 1성
    "lefthand": "a giant glowing electric-blue LEFT HAND made of light, fingers spread, hurling a blazing red "
                "dodgeball forward with a swirling air trail, small left-hand glyphs shining around it, "
                "dynamic diagonal composition",
    "magnet": "a huge horseshoe magnet with glowing red and blue poles, powerful visible magnetic field arcs pulling "
              "a red dodgeball and a silhouetted player toward it",
    "snowflake": "a huge sparkling blue snowflake made of glowing ice crystal magic, delicate frost patterns "
                 "spreading outward with tiny glittering snowflakes, magical winter aura",
    "castle": "a magical floating castle tower of pale pink stone and blue crystal spires, glowing golden windows, "
              "sparkles and a ribbon of starlight spiraling around it, mysterious dreamy atmosphere",
    "ball": "a single glowing energy dodgeball being summoned out of a swirl of golden magical light, sparks and "
            "power rings radiating from the new ball, cinematic spotlight",
    "bounce": "a glowing energy dodgeball slamming into the ground and bouncing up with a shockwave ring of dust "
              "and light, sparks flying, low angle impact",
    "twohand": "two glowing hands cupping a blazing energy dodgeball between them, powerful light bursting through "
               "the fingers, dynamic both-hands throw pose",
    "duckwalk": "a cute chibi wizard ducking low in a comic squat walk, glowing magical duck footprints trailing behind, "
                "playful purple sparkles",
    "silence": "a mysterious violet magic padlock sealing a pair of glowing lips, runes and purple mist swirling "
               "around it, hush spell",
    # ⭐️⭐️ 2성
    "shield": "a massive radiant golden energy shield shaped like a hexagonal barrier, blue runes glowing on its face, "
              "a red dodgeball smashing into it with bright sparks and cracking light",
    "rescue": "warm golden angel wings of healing light spreading wide, lifting a fallen silhouetted figure up by the "
              "hand, soft holy glow and rising light particles",
    "doubleball": "two burning dodgeballs wrapped in orange flames and blue lightning, flying side by side with long "
                  "fire and electric trails, explosive energy",
    "missile": "a dodgeball transformed into a fiery missile, blazing exhaust flames and smoke trail behind it, "
               "glowing white-hot core, rushing forward at high speed",
    "deathmatch": "two hands facing each other in a rock-paper-scissors duel, one hand wreathed in blazing red fire and "
                 "the other crackling with blue lightning, a violent clash of flame and electric energy between them",
    "wall": "a massive solid square block barricade wall of stone and glowing blue steel bursting up out of the ground, "
            "cracked earth and dust flying, powerful protective barrier energy",
    "carousel": "a dazzling enchanted carousel spinning with glowing rainbow lights, ornate golden horses and sparkling "
                "magic dust swirling around it, hypnotic dizzy spiral of light",
    "jail": "a dark iron prison cage with heavy bars and glowing golden magic chains wrapped around it, "
            "eerie violet light and floating runic locks, ominous magical prison",
    "seizure": "glowing crimson magical hands and red telekinetic beams pulling several dodgeballs through the air "
               "toward one side, energy trails and floating orbs",
    "magician": "a wizard's staff with a glowing purple crystal, swirling violet magic smoke where a cute green frog "
                "is appearing, sparkles and magic runes",
    "king": "an ornate golden royal crown above a majestic golden throne, crackling lightning and radiant light "
            "around it, regal and menacing fantasy power",
    "invade": "a silhouetted athlete leaping over a glowing boundary line on one leg, dashing into the enemy side, "
              "bright blue and red energy boundary, motion streaks and dust",
    "nullify": "a violet and blue counter barrier spell shattering an incoming wave of enemy magic energy into "
               "flying glass shards and sparks, defensive magic circle",
    "bind": "glowing golden magical ropes and chains wrapping tightly around a struggling silhouette, golden runes "
            "and sparks, binding spell",
    "comeback": "a golden-glowing hand firmly catching a burning dodgeball, golden life energy exploding outward, "
                "dramatic comeback moment",
    "bomb": "a menacing red dodgeball turned into a lit bomb with a burning fuse, sparks and scorching heat waves, "
            "dangerous crackling energy",
    "double": "two radiant golden phoenix spirits of life soaring up at the same time, brilliant wings of light and "
              "feathers, glorious revival",
    "chance": "a heroic figure twisting mid-air to dodge a barrage of glowing dodgeballs streaking past, golden "
              "afterimages and speed lines, dramatic near miss",
    # ⭐️⭐️⭐️ 3성 (2026-12-14: '타임 스톱'은 빼고 구성)
    "divine": "a majestic pillar of golden light pouring down from a stormy sky, a radiant phoenix of light with huge "
              "wings rising inside the beam, holy rays and floating feathers",
    "ice": "a burst of razor-sharp blue ice crystals and a swirling frost storm spreading outward, frozen shards "
           "and cold mist, glowing cyan runes in the ice, freezing cold atmosphere",
    "ironbody": "a diamond-hard golden invincible barrier dome of faceted crystal armor wrapping around a heroic "
                "silhouette, brilliant white-gold sparks and unbreakable shine"
}


def cutout(im, tol=236):
    """가장자리에서 이어진 흰 배경만 투명하게 (그림 속 밝은 부분은 유지)"""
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
    """512×512 투명 WebP (카드마다 같은 비율로 가운데)"""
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
    picked = [a for a in argv if not a.startswith("--")]
    ids = picked or list(PROMPTS)
    for i in ids:
        if i not in PROMPTS:
            print("모르는 초능력:", i)
            continue
        dst = os.path.join(ART_DIR, "dodge_" + i + ".webp")
        if os.path.exists(dst) and not want_all and i not in picked:
            print("skip", i, "(이미 있음 — 다시 만들려면 id를 직접 지정)")
            continue
        raw = os.path.join(RAW_DIR, i + ".png")
        prompt = PROMPTS[i] + ", " + STYLE
        subprocess.run(["images", prompt, "--out", os.path.relpath(raw, WS).replace(os.sep, "/")],
                       check=True, cwd=WS)
        size = normalize(raw, dst)
        os.remove(raw)
        print("ok  %-12s %5.1f KB" % (i, size / 1024), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
