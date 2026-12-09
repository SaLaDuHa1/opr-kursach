# -*- coding: utf-8 -*-
"""Вырезает блок итераций из полностраничного скриншота и сохраняет рисунок."""
import sys

from PIL import Image

SRC = sys.argv[1]
x, y, w, h = (int(round(float(v))) for v in sys.argv[2:6])
DST = sys.argv[6] if len(sys.argv) > 6 else r'C:\Users\user\Desktop\www\OPR_Kursach\report\screens\fig_2_iterations.png'
pad = 12
scale = 2

img = Image.open(SRC).convert('RGB')
print('source', img.size)
crop = img.crop((x, y, x + w, y + h))
print('crop', crop.size)

canvas = Image.new('RGB', (w + 2 * pad, h + 2 * pad), 'white')
canvas.paste(crop, (pad, pad))
canvas = canvas.resize((canvas.width * scale, canvas.height * scale), Image.LANCZOS)
canvas.save(DST, dpi=(300, 300))
print('saved', DST, canvas.size)

# контроль: границы непустого содержимого
from PIL import ImageChops
bg = Image.new('RGB', canvas.size, 'white')
diff = ImageChops.difference(canvas, bg).convert('L')
print('content bbox', diff.point(lambda v: 255 if v > 25 else 0).getbbox(), 'of', canvas.size)
