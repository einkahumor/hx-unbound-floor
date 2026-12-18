import sys
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
w, h = 400, 240
cols = 2
rows = (len(files) + 1) // 2
m = Image.new("RGB", (cols * w, rows * (h + 16)), "white")
d = ImageDraw.Draw(m)
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((w, h))
    x, y = (i % cols) * w, (i // cols) * (h + 16)
    m.paste(im, (x, y + 16))
    d.text((x + 4, y + 2), f.split("/")[-1], fill="black")
m.save(out)
