import csv, random, subprocess, os, shutil
from PIL import Image, ImageDraw, ImageFont


import math, wave, array

SR = 44100
def tone(buf, t0, freq, dur, vol, decay=6.0):
    i0 = int(t0 * SR)
    for i in range(int(dur * SR)):
        if i0 + i >= len(buf): break
        t = i / SR
        buf[i0 + i] += vol * math.sin(2 * math.pi * freq * t) * math.exp(-decay * t)

def make_audio(n_questions, path):
    total = n_questions * 8
    buf = [0.0] * (total * SR)
    # soft background arpeggio
    chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    step = 0.5
    for k in range(int(total / step)):
        ch = chords[(k // 6) % 4]
        tone(buf, k * step, ch[k % 3] * 0.5, 0.45, 0.05, decay=4.0)
    for q in range(n_questions):
        base = q * 8
        for c in range(5):                       # tick every second
            f = 1700 if c == 4 else 1100
            tone(buf, base + c, f, 0.09, 0.45, decay=35)
        for f in (523.3, 659.3, 784.0, 1046.5):  # correct-answer chime
            tone(buf, base + 5, f, 0.9, 0.22, decay=5)
    peak = max(1.0, max(abs(x) for x in buf))
    pcm = array.array("h", (int(x / peak * 30000) for x in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())

W, H = 1080, 1920
PER_VIDEO = 5
FONTS = ["/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf"]

def font(size):
    for p in FONTS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size, layout_engine=ImageFont.Layout.RAQM)
            except Exception:
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

def frame(num, q, opts, correct_idx, count, path):
    img = Image.new("RGB", (W, H), (18, 28, 64))
    d = ImageDraw.Draw(img)
    d.text((W//2, 120), "অসম সাধাৰণ জ্ঞান কুইজ", font=font(66), fill=(255, 205, 60), anchor="mm")
    d.text((W//2, 220), f"প্ৰশ্ন {num}", font=font(48), fill=(180, 190, 220), anchor="mm")
    f = font(62)
    lines = wrap(d, q, f, W - 160)
    y = 540 - (len(lines) - 1) * 45
    for line in lines:
        d.text((W//2, y), line, font=f, fill="white", anchor="mm"); y += 90
    fo = font(54); y = 800
    for i, o in enumerate(opts):
        col = (45, 60, 120)
        if correct_idx is not None:
            col = (30, 150, 80) if i == correct_idx else (40, 45, 70)
        d.rounded_rectangle((80, y, W-80, y+170), 40, fill=col)
        d.text((150, y+85), "কখগঘ"[i], font=font(60), fill=(255, 205, 60), anchor="mm")
        d.text((230, y+85), o, font=fo, fill="white", anchor="lm")
        y += 210
    if correct_idx is None:
        d.ellipse((W//2-100, 1680, W//2+100, 1880), outline=(255, 205, 60), width=10)
        d.text((W//2, 1780), str(count), font=font(110), fill="white", anchor="mm")
    else:
        d.text((W//2, 1780), "শুদ্ধ উত্তৰ", font=font(70), fill=(90, 220, 140), anchor="mm")
    img.save(path)

rows = list(csv.DictReader(open("questions.csv", encoding="utf-8")))
start = int(open("progress.txt").read()) if os.path.exists("progress.txt") else 0
batch = [rows[(start + i) % len(rows)] for i in range(PER_VIDEO)]
open("progress.txt", "w").write(str((start + PER_VIDEO) % len(rows)))

shutil.rmtree("tmp", ignore_errors=True); os.makedirs("tmp")
items = []
for n, r in enumerate(batch, 1):
    opts = [r["correct"], r["wrong1"], r["wrong2"], r["wrong3"]]
    random.shuffle(opts)
    ci = opts.index(r["correct"])
    for c in range(5, 0, -1):
        p = f"tmp/q{n}_{c}.png"; frame(n, r["question"], opts, None, c, p); items.append((p, 1))
    p = f"tmp/q{n}_a.png"; frame(n, r["question"], opts, ci, 0, p); items.append((p, 3))

with open("tmp/list.txt", "w") as f:
    for p, dur in items:
        f.write(f"file '{os.path.abspath(p)}'\nduration {dur}\n")
    f.write(f"file '{os.path.abspath(items[-1][0])}'\n")

make_audio(len(batch), "tmp/audio.wav")
cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "tmp/list.txt", "-i", "tmp/audio.wav",
       "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-c:a", "aac", "-shortest", "out.mp4"]
subprocess.run(cmd, check=True)

part = start // PER_VIDEO + 1
open("title.txt", "w", encoding="utf-8").write(f"অসম সাধাৰণ জ্ঞান কুইজ #{part} | Assam GK Quiz #Shorts #Assam")
print("done")
