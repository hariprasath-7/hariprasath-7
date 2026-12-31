#!/usr/bin/env python3
"""Generate sleek, dual-theme (Noir Champagne Dark & Warm Pearl Light) animated GIFs
for hariprasath-7's GitHub profile README (v3 Cinematic Edition).
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
FONT_DIR = Path(r"C:\Windows\Fonts")

FONT_BOLD = str(FONT_DIR / "segoeuib.ttf")
FONT_REG = str(FONT_DIR / "segoeui.ttf")
FONT_MONO = str(FONT_DIR / "consolab.ttf")
FONT_MONO_REG = str(FONT_DIR / "consola.ttf")

THEMES = {
    "dark": {
        "outer": (13, 17, 23),        # matches GitHub dark canvas #0D1117 seamlessly
        "card": (13, 12, 16),
        "surface": (22, 20, 27),
        "surface_hi": (36, 30, 21),
        "border": (54, 45, 30),
        "rail": (42, 36, 26),
        "gold_hi": (252, 231, 178),
        "gold_mid": (229, 183, 99),
        "gold_deep": (184, 131, 46),
        "ink": (250, 248, 244),
        "ink_muted": (168, 162, 158),
        "ink_dim": (120, 113, 108),
        "acc_work": (52, 211, 153),
        "acc_stack": (96, 165, 250),
        "acc_tel": (192, 132, 252),
        "glow_mix": 0.16,
    },
    "light": {
        "outer": (255, 255, 255),     # matches GitHub light canvas seamlessly
        "card": (250, 247, 242),
        "surface": (255, 255, 255),
        "surface_hi": (245, 237, 222),
        "border": (224, 212, 192),
        "rail": (214, 200, 176),
        "gold_hi": (184, 131, 46),
        "gold_mid": (158, 110, 30),
        "gold_deep": (124, 83, 18),
        "ink": (20, 18, 16),
        "ink_muted": (87, 83, 78),
        "ink_dim": (120, 113, 108),
        "acc_work": (5, 150, 105),
        "acc_stack": (37, 99, 235),
        "acc_tel": (126, 34, 206),
        "glow_mix": 0.10,
    },
}


def lerp_c(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def save_gif(frames: list[Image.Image], path: Path, duration_ms: int = 65) -> None:
    pal_frames = [
        f.convert("P", palette=Image.Palette.ADAPTIVE, colors=64, dither=Image.Dither.NONE)
        for f in frames
    ]
    pal_frames[0].save(
        path,
        save_all=True,
        append_images=pal_frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"[gif] {path.name:34s} {path.stat().st_size/1024:6.1f} KB")


def draw_chapter_gif(
    stem: str,
    chapter_num: str,
    title: str,
    subtitle: str,
    accent_key: str,
    theme_name: str,
) -> None:
    t = THEMES[theme_name]
    accent = t[accent_key]
    w, h = 860, 76
    n_frames = 28
    f_eyebrow = ImageFont.truetype(FONT_MONO, 12)
    f_title = ImageFont.truetype(FONT_BOLD, 24)
    f_sub = ImageFont.truetype(FONT_MONO_REG, 12)

    # Keep particles in the clean center breathing lane (never colliding with text)
    particles = [
        (0.39, 0.25, 1.4, 1),
        (0.45, 0.72, 1.7, -1),
        (0.51, 0.36, 1.3, 1),
        (0.56, 0.65, 1.9, -1),
        (0.61, 0.28, 1.2, 1),
        (0.48, 0.54, 1.5, -1),
    ]

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=14, fill=255)

    frames: list[Image.Image] = []
    for i in range(n_frames):
        p = i / n_frames
        ang = p * math.tau

        img = Image.new("RGB", (w, h), t["card"])
        glow = Image.new("RGB", (w, h), (0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gx = int(190 + math.sin(ang) * 85)
        pulse = 0.55 + 0.45 * math.sin(ang)
        gd.ellipse((gx - 220, -40, gx + 220, h + 40), fill=(int(255 * pulse), int(255 * pulse), int(255 * pulse)))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=24))
        img = Image.composite(
            Image.blend(img, Image.new("RGB", (w, h), accent), t["glow_mix"]),
            img,
            glow.convert("L"),
        )

        d = ImageDraw.Draw(img)

        # Clean center drifting dust motes
        for px, py, rad, dir_ in particles:
            x = int((px + math.sin(ang + py * 6) * 0.03 * dir_) * w)
            y = int((py + math.cos(ang + px * 8) * 0.12) * h)
            alpha = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(ang * 2 + py * 10))
            pc = lerp_c(t["card"], t["gold_mid"], alpha * 0.78)
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=pc)

        # Sweeping metallic light beam on top & bottom edges
        beam_x = int(-200 + p * (w + 400))
        beam_w = 220
        for off in range(beam_w):
            dist = abs(off - beam_w / 2) / (beam_w / 2)
            strength = max(0.0, 1.0 - dist) ** 1.7
            bx = beam_x + off
            if 12 <= bx < w - 12:
                d.line([(bx, 0), (bx, 2)], fill=lerp_c(t["border"], t["gold_hi"], strength))
                d.line([(bx, h - 2), (bx, h - 1)], fill=lerp_c(t["border"], accent, strength * 0.9))

        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=14, outline=t["border"], width=1)

        bar_col = lerp_c(t["gold_deep"], t["gold_hi"], 0.5 + 0.5 * math.sin(ang))
        d.rounded_rectangle((20, 19, 24, h - 19), radius=2, fill=bar_col)

        d.text((38, 16), f"CHAPTER {chapter_num}", font=f_eyebrow, fill=accent)
        rule_len = int(28 + 18 * (0.5 + 0.5 * math.sin(ang)))
        d.line([(126, 22), (126 + rule_len, 22)], fill=lerp_c(t["gold_deep"], t["gold_hi"], 0.5), width=1)
        d.text((38, 34), title, font=f_title, fill=t["ink"])

        bbox = d.textbbox((0, 0), subtitle, font=f_sub)
        sw = bbox[2] - bbox[0]
        d.text((w - 28 - sw, 38), subtitle, font=f_sub, fill=t["ink_muted"])

        for k in range(3):
            dx = w - 32 - (2 - k) * 11
            phase = 0.5 + 0.5 * math.sin(ang * 2 - k * 0.9)
            dc = lerp_c(t["border"], t["gold_hi"] if k == 2 else accent, phase)
            d.ellipse((dx - 2.5, 22 - 2.5, dx + 2.5, 22 + 2.5), fill=dc)

        out = Image.new("RGB", (w, h), t["outer"])
        out.paste(img, (0, 0), mask)
        frames.append(out)

    save_gif(frames, ASSETS_DIR / f"{stem}-{theme_name}.gif", duration_ms=65)


def draw_build_loop_gif(theme_name: str) -> None:
    t = THEMES[theme_name]
    w, h = 860, 134
    n_frames = 42
    stages = [
        ("01", "IDEA", "Problem & scope"),
        ("02", "ARCHITECT", "Schema & agents"),
        ("03", "BUILD", "FastAPI + React"),
        ("04", "EVALUATE", "pytest & RAG eval"),
        ("05", "SHIP", "Docker & Vercel"),
        ("06", "ITERATE", "Telemetry & v2"),
    ]
    f_hdr = ImageFont.truetype(FONT_MONO, 11)
    f_num = ImageFont.truetype(FONT_MONO, 10)
    f_lbl = ImageFont.truetype(FONT_BOLD, 14)
    f_sub = ImageFont.truetype(FONT_REG, 10)

    n = len(stages)
    cw, ch, gap, start_x, cy = 124, 62, 14, 22, 44
    centers_x = [start_x + i * (cw + gap) + cw / 2 for i in range(n)]

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=16, fill=255)

    frames: list[Image.Image] = []
    for fi in range(n_frames):
        p = fi / n_frames
        pos = p * n
        img = Image.new("RGB", (w, h), t["card"])
        d = ImageDraw.Draw(img)

        d.text((22, 16), "ENGINEERING BUILD LOOP", font=f_hdr, fill=t["gold_mid"])
        hdr_right = "continuous shipping cadence"
        rb = d.textbbox((0, 0), hdr_right, font=f_sub)
        d.text((w - 22 - (rb[2] - rb[0]), 16), hdr_right, font=f_sub, fill=t["ink_dim"])

        for i in range(n - 1):
            x1 = start_x + i * (cw + gap) + cw
            x2 = x1 + gap
            ym = cy + ch // 2
            d.line([(x1 + 1, ym), (x2 - 2, ym)], fill=t["border"], width=2)
            d.polygon([(x2 - 5, ym - 3), (x2 - 1, ym), (x2 - 5, ym + 3)], fill=t["gold_deep"])

        rail_y = h - 14
        d.line([(centers_x[-1], cy + ch + 4), (centers_x[-1], rail_y)], fill=t["rail"], width=1)
        d.line([(centers_x[0], rail_y), (centers_x[-1], rail_y)], fill=t["rail"], width=1)
        d.line([(centers_x[0], rail_y), (centers_x[0], cy + ch + 4)], fill=t["rail"], width=1)

        ret_p = (p + 0.5) % 1.0
        rx = int(centers_x[-1] - ret_p * (centers_x[-1] - centers_x[0]))
        for off in range(-28, 29):
            px = rx + off
            if centers_x[0] <= px <= centers_x[-1]:
                st = max(0.0, 1.0 - abs(off) / 28.0) ** 2
                d.point((px, rail_y), fill=lerp_c(t["rail"], t["gold_hi"], st))
                d.point((px, rail_y - 1), fill=lerp_c(t["card"], t["gold_mid"], st * 0.7))

        for i, (num, label, sub) in enumerate(stages):
            x0 = start_x + i * (cw + gap)
            dist = min(abs(pos - i), abs(pos - i - n), abs(pos - i + n))
            heat = max(0.0, 1.0 - dist / 0.85) ** 1.5

            bg = lerp_c(t["surface"], t["surface_hi"], heat * 0.9)
            border = lerp_c(t["border"], t["gold_hi"], heat)
            lbl_col = lerp_c(t["ink_muted"], t["ink"], 0.45 + 0.55 * heat)
            num_col = lerp_c(t["ink_dim"], t["gold_hi"], heat)

            d.rounded_rectangle((x0, cy, x0 + cw, cy + ch), radius=10, fill=bg, outline=border, width=1)
            if heat > 0.25:
                d.line([(x0 + 12, cy + 1), (x0 + cw - 12, cy + 1)], fill=lerp_c(t["gold_deep"], t["gold_hi"], heat), width=2)

            d.ellipse((x0 + cw - 15, cy + 10, x0 + cw - 9, cy + 16), fill=lerp_c(t["border"], t["gold_hi"], heat))
            d.text((x0 + 12, cy + 8), num, font=f_num, fill=num_col)
            d.text((x0 + 12, cy + 23), label, font=f_lbl, fill=lbl_col)
            d.text((x0 + 12, cy + 43), sub, font=f_sub, fill=lerp_c(t["ink_dim"], t["ink_muted"], heat))

        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=16, outline=t["border"], width=1)

        out = Image.new("RGB", (w, h), t["outer"])
        out.paste(img, (0, 0), mask)
        frames.append(out)

    save_gif(frames, ASSETS_DIR / f"build-loop-{theme_name}.gif", duration_ms=65)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    # Remove old single-theme GIFs
    for stale in ASSETS_DIR.glob("*.gif"):
        stale.unlink()
    chapters = [
        ("chapter-01-journey", "01", "ABOUT & JOURNEY", "origin  ·  IIT Madras  ·  Magizh Tech", "gold_mid"),
        ("chapter-02-projects", "02", "FEATURED WORK", "live apps  ·  RAG agents  ·  vision", "acc_work"),
        ("chapter-03-stack", "03", "TECH ARSENAL", "production stack  ·  18 core tools", "acc_stack"),
        ("chapter-04-telemetry", "04", "LIVE TELEMETRY", "auto-synced daily via GitHub Actions", "acc_tel"),
        ("chapter-05-connect", "05", "CONNECT", "open to AI & Full-Stack roles", "gold_hi"),
    ]
    for theme_name in ("dark", "light"):
        for stem, num, title, sub, acc_key in chapters:
            draw_chapter_gif(stem, num, title, sub, acc_key, theme_name)
        draw_build_loop_gif(theme_name)


if __name__ == "__main__":
    main()
