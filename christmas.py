"""A Christmas wish animated in Python."""
import argparse
import math
import random
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
W, H, FPS, SECONDS = 720, 1280, 30, 22
PANEL_Y = 930
GOLD, PINK, WHITE = (255, 214, 102), (255, 150, 190), (240, 244, 255)


def font(file, size):
    return ImageFont.truetype(str(HERE / "fonts" / file), size)


MONO = font("DejaVuSansMono-Bold.ttf", 20)
CODE = font("DejaVuSansMono.ttf", 18)
SMALL = font("DejaVuSansMono-Bold.ttf", 12)


def clamp(x):
    return max(0.0, min(1.0, x))


def build_snow():
    rng = random.Random(12)
    return [(rng.uniform(0, W), rng.uniform(0, PANEL_Y), rng.uniform(25, 75),
             rng.uniform(0, 6.3), rng.choice("..**+")) for _ in range(120)]


def star_points(cx, cy, radius):
    return [(cx + math.cos(-math.pi / 2 + i * math.pi / 5) * radius * (1 if i % 2 == 0 else 0.45),
             cy + math.sin(-math.pi / 2 + i * math.pi / 5) * radius * (1 if i % 2 == 0 else 0.45))
            for i in range(10)]


def load_cat():
    """The cat picture, enlarged and placed at the bottom right."""
    art = Image.open(HERE / "assets" / "cat.png").convert("RGBA")
    art = art.crop(art.getbbox())
    width = 440
    art = art.resize((width, round(art.height * width / art.width)), Image.Resampling.LANCZOS)
    return art.filter(ImageFilter.UnsharpMask(1.5, 90, 2))


def pixel_order(art, size):
    """Give each small square of the picture its own arrival time, bottom first."""
    rng = np.random.default_rng(25)
    cols, rows = art.width // size + 1, art.height // size + 1
    height = 1 - np.arange(rows)[:, None] / rows
    return 1.2 + height * 4.5 + rng.random((rows, cols)) * 1.3


def load_tree():
    """The pixel-art tree, enlarged without losing its crisp squares."""
    art = Image.open(HERE / "assets" / "tree.png").convert("RGBA")
    height = 500
    big = art.resize((art.width * 6, art.height * 6), Image.Resampling.NEAREST)
    return big.resize((round(art.width * height / art.height), height), Image.Resampling.LANCZOS)


def twinkle(art, t):
    """Make the tree's red baubles and gold star pulse."""
    px = np.array(art).astype(np.int16)
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    lit = (r > 150) & (b < 110) & ((g < 90) | (g > 170))
    ys = np.arange(art.height)[:, None] // 45
    boost = (55 * np.maximum(0, np.sin(t * 4 + ys * 1.9))).astype(np.int16)
    px[..., :3] += (lit * boost)[..., None]
    return Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))


def draw_pixels(frame, art, order, at, t, size, sharp_at):
    """Build a picture pixel by pixel, then sharpen it to full detail."""
    full = (order.shape[1] * size, order.shape[0] * size)
    blocks = art.resize(order.shape[::-1], Image.Resampling.BOX).resize(
        full, Image.Resampling.NEAREST).crop((0, 0) + art.size)
    shown = Image.fromarray(((order <= t) * 255).astype(np.uint8)).resize(
        full, Image.Resampling.NEAREST).crop((0, 0) + art.size)
    picture = Image.blend(blocks, art, clamp((t - sharp_at) / 1.2))
    mask = Image.fromarray(np.minimum(np.array(shown), np.array(picture)[:, :, 3]))
    frame.paste(picture, at, mask)


def heart(d, x, y, r, col):
    d.ellipse((x - r, y - r, x, y), fill=col)
    d.ellipse((x, y - r, x + r, y), fill=col)
    d.polygon([(x - r * 0.95, y - r * 0.3), (x + r * 0.95, y - r * 0.3), (x, y + r)], fill=col)


def draw_scene(d, t):
    """Fairy lights and floating hearts."""
    colors = [(255, 80, 90), GOLD, (90, 190, 255), PINK, (120, 235, 140)]
    points = [(x, 20 + 22 * abs(math.sin(x / 115))) for x in range(0, W + 1, 36)]
    d.line(points, fill=(80, 100, 90), width=2)
    for i, (x, y) in enumerate(points):
        k = 0.55 + 0.45 * math.sin(t * 4 + i * 1.7)
        d.ellipse((x - 6, y, x + 6, y + 15), fill=tuple(int(v * k) for v in colors[i % 5]))
    if t > 11:
        for i, x in enumerate((60, 665, 130, 620, 690)):
            k = ((t - 11) / 4 + i * 0.21) % 1
            heart(d, x + math.sin(t * 2 + i) * 12, 520 - 180 * k, 16 * (1 - k * 0.6), PINK)


def draw_meow(d, t):
    if 9.0 < t < 10.8 or 16 < t < 17.8:
        d.rounded_rectangle((560, 350, 705, 410), 22, fill=WHITE)
        d.polygon([(585, 405), (560, 445), (620, 408)], fill=WHITE)
        d.text((632, 380), "meow!", font=MONO, fill=(40, 30, 60), anchor="mm")


def title_layer(text, size, color, y):
    """Glowing script text on a transparent layer, shrunk to fit the screen."""
    face = font("pacifico-latin-400-normal.woff", size)
    while face.getlength(text) > W - 70 and size > 24:
        size -= 4
        face = font("pacifico-latin-400-normal.woff", size)
    layer = Image.new("RGBA", (W, H))
    ImageDraw.Draw(layer).text((W / 2, y), text, font=face, fill=color + (255,), anchor="mm")
    glow = layer.filter(ImageFilter.GaussianBlur(12))
    glow.alpha_composite(layer)
    return glow


def wipe(frame, layer, progress):
    """Reveal a title from left to right, like handwriting."""
    if progress <= 0:
        return
    left, top, right, bottom = layer.getbbox()
    edge = int(left + (right - left) * clamp(progress)) + 1
    part = layer.crop((left, top, edge, bottom))
    frame.paste(part, (left, top), part)


def highlight(line):
    if line.lstrip().startswith("#"):
        return (110, 135, 165)
    if line.lstrip().startswith(("def ", "for ", "while ", "if ", "return")):
        return (255, 120, 135)
    if '"' in line:
        return (165, 230, 140)
    return (195, 215, 255)


def code_lines(name):
    return f'''# a little wish, written in Python
FRIEND = "{name}"

def build(cat):
    for pixel in cat:
        draw(pixel)

def decorate(tree):
    for pixel in tree:
        draw(pixel)

def snow():
    for flake in sky:
        flake.fall()

def wish(friend):
    write("Merry Christmas")
    write(friend)

def main():
    decorate(tree)
    build(cat)
    snow()
    wish(FRIEND)
    # may your year be bright :)

main()'''.split("\n")


def draw_panel(d, lines, t):
    d.rectangle((0, PANEL_Y, W, H), fill=(13, 17, 30))
    d.rectangle((0, PANEL_Y, W, PANEL_Y + 42), fill=(24, 30, 50))
    for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse((20 + i * 24, PANEL_Y + 14, 34 + i * 24, PANEL_Y + 28), fill=col)
    d.text((110, PANEL_Y + 11), "christmas.py", font=CODE, fill=WHITE)
    d.text((W - 20, PANEL_Y + 11), "● running", font=CODE, fill=(80, 220, 130), anchor="ra")
    typed = int(t * sum(len(s) + 1 for s in lines) / (SECONDS - 4))
    shown = []
    for s in lines:
        if typed <= 0:
            break
        shown.append(s[:typed])
        typed -= len(s) + 1
    visible = 12
    first = max(0, len(shown) - visible)
    for row, s in enumerate(shown[first:]):
        y = PANEL_Y + 56 + row * 24
        d.text((20, y), f"{first + row + 1:>2}", font=CODE, fill=(70, 82, 110))
        d.text((66, y), s, font=CODE, fill=highlight(s))
    if shown and int(t * 3) % 2 == 0:
        x = 66 + CODE.getlength(shown[-1])
        y = PANEL_Y + 56 + (len(shown) - first - 1) * 24
        d.rectangle((x + 2, y + 2, x + 11, y + 21), fill=WHITE)


def make_music(path):
    """'We Wish You a Merry Christmas' (traditional), as soft bells."""
    rate, beat = 44100, 0.43
    midi = dict(D=62, E=64, F=66, G=67, A=69, B=71, C=72, d=74, e=76)
    tune = ("D1 G1 G.5 A.5 G.5 F.5 E1 E1 E1 A1 A.5 B.5 A.5 G.5 F1 D1 D1 "
            "B1 B.5 C.5 B.5 A.5 G1 E1 D.5 D.5 E1 A1 F1 G2 ").split()
    audio = np.zeros(rate * SECONDS)
    at, i = 0.4, 0
    while at < SECONDS - 1:
        note, length = tune[i % len(tune)][0], float(tune[i % len(tune)][1:])
        hz = 440 * 2 ** ((midi[note] + 12 - 69) / 12)
        start = int(at * rate)
        n = min(int(1.4 * rate), len(audio) - start)
        s = np.arange(n) / rate
        tone = np.sin(2 * np.pi * hz * s) + 0.3 * np.sin(4 * np.pi * hz * s) * np.exp(-4 * s)
        audio[start:start + n] += tone * np.exp(-3.2 * s) * np.minimum(1, s * 200)
        at += length * beat
        i += 1
    audio *= np.minimum(1, (SECONDS - np.arange(len(audio)) / rate) / 2)
    audio *= 0.7 / np.abs(audio).max()
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((audio * 32767).astype(np.int16).tobytes())


def render(name, out, progress=lambda done: None):
    """Make the video for one name and save it to `out`."""
    snow, lines = build_snow(), code_lines(name)
    art = load_cat()
    order = pixel_order(art, 6) + 1.3  # the cat follows the tree
    tree = load_tree()
    tree_order = pixel_order(tree, 8)
    merry = title_layer("Merry Christmas", 82, GOLD, 118)
    who = title_layer(name, 120, PINK, 250)

    ramp = np.linspace(0, 1, H)[:, None, None]
    sky = (np.array([5, 8, 24]) * (1 - ramp) + np.array([20, 30, 62]) * ramp)
    sky = Image.fromarray(np.repeat(sky, W, axis=1).astype(np.uint8))

    out = Path(out)
    music = out.with_suffix(".wav")
    make_music(music)
    ffmpeg = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", str(music), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)

    for n in range(FPS * SECONDS):
        t = n / FPS
        frame = sky.copy()
        d = ImageDraw.Draw(frame)
        for x, y, speed, phase, ch in snow:
            d.text(((x + math.sin(t + phase) * 14) % W, (y + speed * t) % PANEL_Y),
                   ch, font=MONO, fill=(150, 170, 215))
        d.ellipse((-120, 868, 840, 1100), fill=(205, 218, 245))
        draw_scene(d, t)
        draw_pixels(frame, twinkle(tree, t), tree_order, (6, 915 - tree.height), t, 8, 6.8)
        draw_pixels(frame, art, order, (W - art.width - 2, 920 - art.height), t, 6, 8.4)
        draw_meow(d, t)
        wipe(frame, merry, (t - 6.5) / 2.0)
        wipe(frame, who, (t - 9.0) / 1.8)
        draw_panel(d, lines, t)
        ffmpeg.stdin.write(frame.tobytes())
        progress((n + 1) / (FPS * SECONDS))

    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg failed")
    music.unlink()


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--name", default="Nidhi")
    out = HERE / "merry_christmas.mp4"
    render(args.parse_args().name, out)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
