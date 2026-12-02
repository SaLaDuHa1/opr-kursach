# -*- coding: utf-8 -*-
"""Приблизительная проверка переполнения текстовых блоков в pptx."""

import os
import sys

from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPTX = os.path.join(ROOT, "report", "Презентация — ОПР (Гордич Д. В., ИСТ-41).pptx")

FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
_cache = {}


def font(pt, bold):
    key = (round(pt * 4), bold)
    if key not in _cache:
        px = max(6, int(round(pt * 96 / 72)))
        _cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, px)
    return _cache[key]


def text_width_pt(s, pt, bold):
    return font(pt, bold).getlength(s) * 72 / 96


def para_metrics(p):
    runs = [r for r in p.runs if r.text]
    if not runs:
        return 0.0, 0.0
    sizes = [r.font.size.pt if r.font.size else 18 for r in runs]
    max_size = max(sizes)
    bold = any(r.font.bold for r in runs)
    full = "".join(r.text for r in runs)
    line_sp = p.line_spacing if isinstance(p.line_spacing, float) else 1.0
    width = sum(text_width_pt(r.text, r.font.size.pt if r.font.size else 18, bool(r.font.bold)) for r in runs)
    before = p.space_before.pt if p.space_before else 0
    after = p.space_after.pt if p.space_after else 0
    return width, max_size * 1.2 * line_sp, before, after, full, max_size, bold


prs = Presentation(PPTX)
problems = []
for idx, slide in enumerate(prs.slides, 1):
    for sh in slide.shapes:
        if not sh.has_text_frame or not sh.text_frame.text.strip():
            continue
        tf = sh.text_frame
        ml = tf.margin_left or 0
        mr = tf.margin_right or 0
        mt = tf.margin_top or 0
        mb = tf.margin_bottom or 0
        inner_w = Emu(sh.width - ml - mr).pt
        inner_h = Emu(sh.height - mt - mb).pt
        total_h = 0.0
        for p in tf.paragraphs:
            m = para_metrics(p)
            if not m:
                continue
            width, line_h, before, after, full, size, bold = m
            lines = max(1, int(width / max(inner_w, 1)) + (1 if width % max(inner_w, 1) else 0))
            # более аккуратно: ceil
            import math
            lines = max(1, math.ceil(width / max(inner_w, 1)))
            total_h += before + after + lines * line_h
        if total_h > inner_h + 1.5:
            problems.append((idx, round(total_h, 1), round(inner_h, 1), sh.text_frame.text[:70].replace("\n", " / ")))

print("Слайдов:", len(prs.slides))
if not problems:
    print("Переполнений не обнаружено.")
else:
    print("Возможные переполнения (нужно, есть):")
    for p in problems:
        print(f"  слайд {p[0]}: {p[1]}pt > {p[2]}pt :: {p[3]}")
