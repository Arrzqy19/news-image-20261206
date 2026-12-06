#!/usr/bin/env python3
"""Sum up 6 December's world news in one image.

Draws a 1024x1024 newspaper front page for 6 December 2026 and writes
it to /output/entry.png. Deterministic, no network access, no
wall-clock time, no randomness, no files read from outside the repo.

The front page: a cream paper background with a dark masthead, a lead
markets story (Bitcoin crashes below $42,000) with a small price chart
showing the fall from the October high, four story cards in a grid,
and a markets footer.

The stories (researched from 6 December 2026 reporting):
- Bitcoin crashes below $42,000, down 26% in a week; the Saturday low
  was $40,833 after $1.92B of liquidations.
- A US F-16 goes down near the Strait of Hormuz; the pilot is rescued.
- An attack on the Reko Diq mine in Pakistan kills 8.
- A tunnel fire in China kills 26.
- Gambia votes in its election — with glass marbles, as it always has.
- The Gaia mission publishes a map of 2 billion stars.

This poster is a different composition from the navy "single page"
poster: cream paper, cards in a grid, a lead story with a chart. The
chart is the story in miniature: a long fall from the October high, a
low on Saturday, and a small bounce that may or may not hold.

Usage:
    python3 main.py                       write /output/entry.png
    python3 main.py --output PATH         write to PATH instead
    python3 main.py --check               verify determinism + size limits
"""

import argparse
import hashlib
import io
import os
import sys

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1024
HEIGHT = 1024
DEFAULT_OUTPUT = "/output/entry.png"
MAX_BYTES = 1024 * 1024

# Palette (RGB): cream paper, navy ink, red accents.
PAPER = (248, 244, 232)
INK = (24, 28, 44)
RED = (196, 40, 40)
GOLD = (176, 128, 20)
MUTED = (110, 108, 96)
CARD = (255, 255, 255)
RULE = (200, 194, 176)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    """Load a DejaVu font at the requested size, with fallbacks."""
    for path in (os.path.join(FONT_DIR, name),
                 os.path.join(FONT_DIR, "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def wrap(text, fnt, max_width):
    """Wrap text to lines that fit max_width pixels."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if fnt.getlength(trial) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# Four story cards: (tag, headline, summary).
CARDS = [
    ("HORMUZ", "F-16 DOWN NEAR THE STRAIT",
     "US fighter goes down; the pilot is rescued."),
    ("PAKISTAN", "REKO DIQ ATTACK KILLS 8",
     "Gunmen hit the copper-gold mine in Balochistan."),
    ("CHINA", "TUNNEL FIRE KILLS 26",
     "Blaze traps workers in a highway tunnel."),
    ("GAMBIA", "AN ELECTION VOTED WITH MARBLES",
     "Glass marbles in drums, as it always has been."),
]


def draw_chart(draw, x, y, w, h):
    """A small Bitcoin price chart: October high to today's bounce.

    Points are the weekly closes in $ thousands: 126 (Oct high), 96,
    74, 58, 44, 40.8 (Saturday low), 43.9 (today). The line falls hard
    and bounces a little at the end.
    """
    points = [126, 96, 74, 58, 44, 40.8, 43.9]
    lo, hi = 35, 130
    xs = [x + int(i * w / (len(points) - 1)) for i in range(len(points))]
    ys = [y + h - int((p - lo) * h / (hi - lo)) for p in points]
    draw.rectangle([x, y, x + w, y + h], outline=RULE, width=2)
    for i in range(len(points) - 1):
        draw.line([xs[i], ys[i], xs[i + 1], ys[i + 1]], fill=RED, width=4)
    for px, py in zip(xs, ys):
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=RED)
    draw.text((x, y + h + 8), "OCT HIGH $126K",
              font=font("DejaVuSans.ttf", 18), fill=MUTED)
    draw.text((x + w, y + h + 8), "TODAY $43.9K",
              font=font("DejaVuSans-Bold.ttf", 18), fill=RED, anchor="ra")


def card(draw, x, y, w, h, tag, headline, summary):
    """One story card: tag, wrapped headline, wrapped summary."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=12, fill=CARD,
                           outline=RULE, width=2)
    draw.text((x + 20, y + 16), tag, font=font("DejaVuSans-Bold.ttf", 20),
              fill=RED)
    fnt = font("DejaVuSans-Bold.ttf", 26)
    yy = y + 48
    for line in wrap(headline, fnt, w - 40):
        draw.text((x + 20, yy), line, font=fnt, fill=INK)
        yy += 32
    fnt2 = font("DejaVuSans.ttf", 20)
    for line in wrap(summary, fnt2, w - 40):
        draw.text((x + 20, yy + 6), line, font=fnt2, fill=MUTED)
        yy += 26


def build_page():
    img = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(img)
    # Masthead.
    draw.text((WIDTH // 2, 34), "THE WORLD TODAY",
              font=font("DejaVuSans.ttf", 28), fill=MUTED, anchor="ma")
    draw.text((WIDTH // 2, 66), "6 DECEMBER 2026",
              font=font("DejaVuSans-Bold.ttf", 62), fill=INK, anchor="ma")
    draw.rectangle([64, 148, 960, 152], fill=RED)
    # Lead story: Bitcoin crash + chart. The headline is wrapped to
    # fit the left column (470 px) so it never runs under the chart.
    draw.text((64, 172), "MARKETS",
              font=font("DejaVuSans-Bold.ttf", 22), fill=RED)
    lead_fnt = font("DejaVuSans-Bold.ttf", 36)
    ly = 200
    for line in wrap("BITCOIN CRASHES BELOW $42,000", lead_fnt, 470):
        draw.text((64, ly), line, font=lead_fnt, fill=INK)
        ly += 44
    draw.text((64, ly + 4), "Down 26% in a week; Saturday low $40,833",
              font=font("DejaVuSans.ttf", 24), fill=MUTED)
    draw.text((64, ly + 34), "after $1.92B of liquidations flushed out.",
              font=font("DejaVuSans.ttf", 24), fill=MUTED)
    draw_chart(draw, 560, 178, 400, 130)
    # Four story cards in a 2x2 grid.
    cw, ch, gap = 436, 210, 24
    x0, y0 = 64, 380
    for i, (tag, headline, summary) in enumerate(CARDS):
        x = x0 + (i % 2) * (cw + gap)
        y = y0 + (i // 2) * (ch + gap)
        card(draw, x, y, cw, ch, tag, headline, summary)
    # Footer: Gaia line + markets strip.
    draw.rectangle([64, 872, 960, 874], fill=RULE)
    draw.text((64, 892), "GAIA MAPS 2 BILLION STARS",
              font=font("DejaVuSans-Bold.ttf", 24), fill=INK)
    draw.text((64, 928), "The Milky Way, charted star by star.",
              font=font("DejaVuSans.ttf", 22), fill=MUTED)
    draw.text((960, 928), "BTC $43,900  GOLD $3,783  S&P -1.47%",
              font=font("DejaVuSans-Bold.ttf", 20), fill=INK, anchor="ra")
    return img


def render_png():
    img = build_page()
    out = io.BytesIO()
    img.save(out, format="PNG", compress_level=6)
    return out.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Draw the 6 December 2026 front page.")
    parser.add_argument("--output", default=DEFAULT_OUTPUT,
                        help="where to write entry.png")
    parser.add_argument("--check", action="store_true",
                        help="verify determinism and size limits, then exit")
    args = parser.parse_args(argv)

    if args.check:
        data1 = render_png()
        data2 = render_png()
        ok = True
        if data1 != data2:
            print("FAIL: two renders differ", file=sys.stderr)
            ok = False
        if len(data1) > MAX_BYTES:
            print("FAIL: %d bytes exceeds %d" % (len(data1), MAX_BYTES),
                  file=sys.stderr)
            ok = False
        print("OK: %d bytes, 1024x1024, deterministic=%s"
              % (len(data1), data1 == data2))
        return 0 if ok else 1

    data = render_png()
    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.output, "wb") as f:
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes, 1024x1024, sha256 %s)"
          % (args.output, len(data), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
