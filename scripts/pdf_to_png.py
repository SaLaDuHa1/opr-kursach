# -*- coding: utf-8 -*-
import os
import fitz
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCREENS = os.path.join(ROOT, "report", "screens")

JOBS = [
    ("excel_model.pdf", "fig_1_1_excel_model.png"),
    ("excel_result.pdf", "fig_1_2_excel_result.png"),
    ("excel_sensitivity.pdf", "fig_1_3_excel_sensitivity.png"),
]

DPI = 220


def crop_white(path, pad=18):
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg)
    bbox = diff.getbbox()
    if bbox:
        left = max(bbox[0] - pad, 0)
        top = max(bbox[1] - pad, 0)
        right = min(bbox[2] + pad, im.width)
        bottom = min(bbox[3] + pad, im.height)
        im = im.crop((left, top, right, bottom))
    im.save(path, "PNG", optimize=True)
    return im.size


for pdf_name, png_name in JOBS:
    pdf = os.path.join(SCREENS, pdf_name)
    png = os.path.join(SCREENS, png_name)
    doc = fitz.open(pdf)
    page = doc[0]
    pix = page.get_pixmap(dpi=DPI, alpha=False)
    pix.save(png)
    doc.close()
    size = crop_white(png)
    print(png_name, size, os.path.getsize(png), "bytes")
