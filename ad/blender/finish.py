"""Turn rendered Blender frames into the finished 1080x1920 ad (text, grade, grain, end card, music).
Usage: python3 finish.py FRAMES_DIR OUT.mp4
"""
import numpy as np, subprocess, sys, math, wave, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FR, OUT = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(FR + "/f*.png"))
W, H, FPS = 1080, 1920, 24
END = 3.8                                   # seconds of end card after the 3D shot
N3 = len(files); N = N3 + int(END * FPS); DUR = N / FPS
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F = lambda p, s: ImageFont.truetype(p, s)
CREAM, INK, RUBY = (246, 238, 224), (38, 24, 20), (168, 22, 48)
ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))
rng = np.random.default_rng(3)
grain = [rng.normal(0, 6, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1) for _ in range(10)]
yy, xx = np.mgrid[0:H, 0:W]
d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
vign = (1 - 0.30 * np.clip(d, 0, 1) ** 2)[..., None]

def load(i):
    im = Image.open(files[min(i, N3 - 1)]).convert("RGB").resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(1.2, 60, 2))

def fade(t, a, b, fi=0.45, fo=0.35):
    return ease((t - a) / fi) * (1 - ease((t - (b - fo)) / fo))

def text(dr, xy, s, font, fill, a, anchor="la", shadow=True):
    if a <= 0: return
    x, y = xy; y += (1 - a) * 26
    if shadow: dr.text((x + 2, y + 3), s, font=font, fill=(0, 0, 0, int(120 * a)), anchor=anchor)
    dr.text((x, y), s, font=font, fill=fill + (int(255 * a),), anchor=anchor)

def top_shade(dr, a, h=640, k=110):
    for y in range(h): dr.line([(0, y), (W, y)], fill=(0, 0, 0, int(k * a * (1 - y / h) ** 1.5)))

last = load(N3 - 1)
def frame(i):
    t = i / FPS
    img = load(i) if i < N3 else last
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    a = fade(t, 0.3, 2.5)
    if a > 0:
        top_shade(dr, a)
        text(dr, (W / 2, 200), "It starts with", F(SERIF_I, 80), CREAM, a, "ma")
        text(dr, (W / 2, 300), "something real.", F(SERIF_B, 96), CREAM, fade(t, 0.6, 2.5), "ma")
    labs = [("Ruby pomegranate", 2.6), ("Crisp red apple", 3.0), ("Slow-baked granola", 3.5), ("Dark chocolate crunch", 4.0)]
    if 2.5 < t < 6.0:
        top_shade(dr, fade(t, 2.5, 6.0), 720, 90)
    for k, (lab, t0) in enumerate(labs):
        a = fade(t, t0, 6.0)
        if a > 0:
            f = F(SANS, 42); tw = dr.textlength(lab.upper(), font=f); y = 150 + k * 108 + (1 - a) * 26
            dr.rounded_rectangle([70, y, 70 + tw + 56, y + 80], radius=40, fill=CREAM + (int(235 * a),))
            dr.text((98, y + 40), lab.upper(), font=f, fill=INK + (int(255 * a),), anchor="lm")
    a = fade(t, 6.2, 10.0)
    if a > 0:
        top_shade(dr, a, 560, 90)
        for k, w in enumerate(["Crunch.", "Cream.", "Crisp."]):
            text(dr, (W / 2, 150 + k * 112), w, F(SERIF_B if k != 1 else SERIF_I, 96), CREAM,
                 fade(t, 6.2 + 0.45 * k, 10.0), "ma")
    base = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    arr = np.asarray(base).astype(np.float32)
    arr = arr * vign + grain[i % 10]
    if t >= 9.9:                                # end card
        e = ease((t - 9.9) / 0.7)
        card = Image.new("RGB", (W, H), CREAM)
        R = 400; c = last.crop((W / 2 - 430, H / 2 - 430, W / 2 + 430, H / 2 + 430)).resize((2 * R, 2 * R), Image.LANCZOS)
        s = 1 + 0.04 * ease((t - 9.9) / END); cs = int(2 * R * s)
        m = Image.new("L", (cs, cs), 0); ImageDraw.Draw(m).ellipse([0, 0, cs - 1, cs - 1], fill=255)
        card.paste(c.resize((cs, cs)), (W // 2 - cs // 2, 560 - cs // 2), m)
        cd = ImageDraw.Draw(card, "RGBA")
        cd.ellipse([W // 2 - R - 14, 560 - R - 14, W // 2 + R + 14, 560 + R + 14], outline=RUBY + (255,), width=4)
        text(cd, (W / 2, 1060), "Made fresh,", F(SERIF_B, 92), INK, ease((t - 10.3) / 0.5), "ma", False)
        text(cd, (W / 2, 1170), "every morning.", F(SERIF_I, 92), RUBY, ease((t - 10.6) / 0.5), "ma", False)
        b = ease((t - 11.1) / 0.5)
        if b > 0:
            bf = F(SANS, 50); lab = "ORDER YOURS TODAY"; tw = cd.textlength(lab, font=bf); y = 1420 + (1 - b) * 24
            cd.rounded_rectangle([W / 2 - tw / 2 - 60, y, W / 2 + tw / 2 + 60, y + 120], radius=60, fill=RUBY + (int(255 * b),))
            cd.text((W / 2, y + 60), lab, font=bf, fill=CREAM + (int(255 * b),), anchor="mm")
        text(cd, (W / 2, 1640), "Link in bio  ·  Delivered fresh", F(SERIF_I, 48), INK, ease((t - 11.6) / 0.5), "ma", False)
        carr = np.asarray(card).astype(np.float32) + grain[i % 10] * 0.5
        arr = arr * (1 - e) + carr * e
    g = min(1, t / 0.3, (DUR - t) / 0.5)
    return np.clip(arr * g, 0, 255).astype(np.uint8)

# original soft music bed
sr = 44100; ts = np.arange(int(sr * DUR)) / sr; au = np.zeros_like(ts)
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 60], [55, 59, 62, 67]]
for ci, ch in enumerate(chords * 2):
    st = ci * 1.75; seg = (ts >= st) & (ts < st + 2.2)
    env = np.clip((ts - st) / 0.5, 0, 1) * np.clip((st + 2.2 - ts) / 0.6, 0, 1)
    for n in ch:
        f = hz(n); au += seg * env * 0.05 * (np.sin(2 * np.pi * f * ts) + 0.3 * np.sin(4 * np.pi * f * ts + 0.4))
    for k, n in enumerate([ch[0] + 12, ch[2] + 12, ch[1] + 12, ch[3] + 12]):
        ps = st + k * 0.44; m = (ts >= ps) & (ts - ps < 1.5)
        au += m * 0.07 * np.exp(-(ts - ps) * 5) * np.sin(2 * np.pi * hz(n) * ts)
# soft "tick" foley as ingredients land (pomegranate, then crunchy bits)
for t0, t1, cnt in [(0.6, 2.8, 26), (2.7, 4.2, 10), (3.9, 6.2, 30)]:
    for _ in range(cnt):
        p = int(sr * rng.uniform(t0, t1)); L = int(sr * 0.03)
        if p + L < ts.size: au[p:p + L] += rng.normal(0, 0.05, L) * np.exp(-np.arange(L) / (sr * 0.006))
au += 0.003 * rng.normal(size=ts.size)
au *= np.clip(ts / 0.8, 0, 1) * np.clip((DUR - ts) / 1.5, 0, 1)
au = au / np.abs(au).max() * 0.6
st = np.stack([au, np.roll(au, 300)], 1)
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((st * 32767).astype(np.int16).tobytes())

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-i", OUT + ".wav", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                      "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                     stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait()
import os; os.remove(OUT + ".wav"); print("done", p.returncode, N, "frames")
