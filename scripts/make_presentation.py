# -*- coding: utf-8 -*-
"""Генерация презентации по курсовому проекту (ОПР).

Запуск:
    .venv\\Scripts\\python.exe scripts\\make_presentation.py
"""

from __future__ import annotations

import os

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from pptx.oxml.ns import qn

# --------------------------------------------------------------------------
# Палитра и шрифты
# --------------------------------------------------------------------------
NAVY = RGBColor(0x0A, 0x3A, 0x74)
BLUE = RGBColor(0x0B, 0x53, 0x95)
BLUE_SOFT = RGBColor(0x14, 0x49, 0x8C)
TEAL = RGBColor(0x0D, 0x6E, 0x6E)
TEAL_SOFT = RGBColor(0x7F, 0xD1, 0xD1)
INK = RGBColor(0x15, 0x29, 0x3D)
MUTED = RGBColor(0x5B, 0x70, 0x83)
LINE = RGBColor(0xD5, 0xE2, 0xEE)
PAGE = RGBColor(0xF6, 0xFA, 0xFD)
PANEL = RGBColor(0xE9, 0xF1, 0xF8)
CHIP = RGBColor(0xEA, 0xF3, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CODE_BG = RGBColor(0x10, 0x2A, 0x44)

FONT = "Segoe UI"
MONO = "Consolas"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "Презентация — ОПР (Гордич Д. В., ИСТ-41).pptx")

TOTAL = 13
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


# --------------------------------------------------------------------------
# Базовые помощники
# --------------------------------------------------------------------------
def T(text, size=12, color=INK, bold=False, italic=False, font=FONT):
    return (text, {"size": size, "color": color, "bold": bold, "italic": italic, "font": font})


def add_tb(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, margins=(0, 0, 0, 0), fill=None):
    """paras: список dict(runs=[...], align=..., line=..., space_before=..., space_after=...)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(v) for v in margins]
    if fill is not None:
        box.fill.solid()
        box.fill.fore_color.rgb = fill
        box.line.fill.background()
    else:
        box.fill.background()
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = para.get("align", PP_ALIGN.LEFT)
        if para.get("line") is not None:
            p.line_spacing = para["line"]
        if para.get("space_before") is not None:
            p.space_before = Pt(para["space_before"])
        if para.get("space_after") is not None:
            p.space_after = Pt(para["space_after"])
        for run in para["runs"]:
            text, st = run
            r = p.add_run()
            r.text = text
            f = r.font
            f.name = st.get("font", FONT)
            f.size = Pt(st.get("size", 12))
            f.bold = st.get("bold", False)
            f.italic = st.get("italic", False)
            f.color.rgb = st.get("color", INK)
        if para.get("bullet"):
            apply_bullet(p, para.get("bullet_color", TEAL), para.get("bullet_indent", 0.22))
    return box


def text(slide, x, y, w, h, s, size=12, color=INK, bold=False, italic=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT, line=None):
    return add_tb(slide, x, y, w, h,
                  [{"runs": [T(s, size, color, bold, italic, font)], "align": align, "line": line}],
                  anchor=anchor)


def apply_bullet(p, color=TEAL, indent=0.22):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(-int(Inches(indent))))
    buClr = etree.SubElement(pPr, qn("a:buClr"))
    clr = etree.SubElement(buClr, qn("a:srgbClr"))
    clr.set("val", str(color))
    buFont = etree.SubElement(pPr, qn("a:buFont"))
    buFont.set("typeface", "Arial")
    buChar = etree.SubElement(pPr, qn("a:buChar"))
    buChar.set("char", "•")


def shape(slide, kind, x, y, w, h, fill=WHITE, line=None, lw=0.75, radius=0.05):
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    return sh


def card(slide, x, y, w, h, fill=WHITE, border=LINE, radius=0.055, lw=0.75):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=border, lw=lw, radius=radius)


def connector(slide, x1, y1, x2, y2, color=LINE, width=1.0, dash=False, arrow=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    try:
        c.shadow.inherit = False
    except Exception:
        pass
    if dash:
        c.line.dash_style = 4  # MSO_LINE_DASH_STYLE.DASH
    if arrow:
        ln = c.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return c


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def header(slide, kicker, title):
    text(slide, 0.55, 0.33, 11.0, 0.26, kicker.upper(), size=10, color=TEAL, bold=True)
    text(slide, 0.55, 0.6, 12.25, 0.62, title, size=25, color=INK, bold=True)
    shape(slide, MSO_SHAPE.RECTANGLE, 0.55, 1.29, 0.58, 0.05, fill=TEAL)
    shape(slide, MSO_SHAPE.RECTANGLE, 1.2, 1.305, 11.58, 0.012, fill=LINE)


def footer(slide, num):
    shape(slide, MSO_SHAPE.RECTANGLE, 0.55, 7.03, 12.23, 0.01, fill=LINE)
    text(slide, 0.55, 7.1, 8.0, 0.22, "ОПР · Гордич Д. В. · ИСТ-41", size=8.5, color=MUTED)
    text(slide, 11.3, 7.1, 1.48, 0.22, f"{num} / {TOTAL}", size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)


def new_slide(kicker, title, num):
    s = prs.slides.add_slide(BLANK)
    set_bg(s, PAGE)
    header(s, kicker, title)
    footer(s, num)
    return s


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def panel_label(slide, x, y, w, label, color=BLUE):
    text(slide, x, y, w, 0.26, label.upper(), size=9, color=color, bold=True)


def uml_box(slide, x, y, w, h, name, lines, accent=BLUE, body_size=8.6):
    shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=WHITE, line=LINE, lw=1.0)
    shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, 0.29, fill=accent, line=None)
    text(slide, x + 0.09, y + 0.035, w - 0.14, 0.23, name, size=9.8, color=WHITE, bold=True)
    paras = [{"runs": [T(ln, body_size, RGBColor(0x33, 0x50, 0x6C))], "line": 1.0,
              "space_after": 1} for ln in lines]
    add_tb(slide, x + 0.1, y + 0.34, w - 0.16, h - 0.38, paras)


# --------------------------------------------------------------------------
# 1. Титульный слайд
# --------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
set_bg(s, NAVY)
# декоративные фигуры
shape(s, MSO_SHAPE.OVAL, 9.55, -2.55, 6.6, 6.6, fill=BLUE_SOFT, line=None)
shape(s, MSO_SHAPE.OVAL, 11.55, 5.35, 2.35, 2.35, fill=None, line=RGBColor(0x2C, 0x6B, 0xA8), lw=1.5)
shape(s, MSO_SHAPE.OVAL, 8.85, 5.9, 0.34, 0.34, fill=TEAL, line=None)
shape(s, MSO_SHAPE.RECTANGLE, 12.2, 1.55, 0.7, 0.7, fill=TEAL, line=None)
s.shapes[-1].rotation = 45

text(s, 0.85, 0.72, 8.6, 0.24,
     "УЧРЕЖДЕНИЕ ОБРАЗОВАНИЯ «БАРАНОВИЧСКИЙ ГОСУДАРСТВЕННЫЙ УНИВЕРСИТЕТ»",
     size=9.5, color=RGBColor(0x9D, 0xB8, 0xD4), bold=True)
text(s, 0.87, 1.18, 8.0, 0.28, "КУРСОВОЙ ПРОЕКТ · ОПТИМИЗАЦИЯ ПРОЕКТНЫХ РЕШЕНИЙ",
     size=10.5, color=TEAL_SOFT, bold=True)
text(s, 0.85, 1.62, 8.55, 2.05,
     "Разработка клиент-серверного приложения для построения плана выпуска трёх видов изделий",
     size=34, color=WHITE, bold=True, line=1.02)
shape(s, MSO_SHAPE.RECTANGLE, 0.88, 3.92, 1.05, 0.06, fill=TEAL)
text(s, 0.87, 4.14, 7.9, 0.8,
     "Автоматизация оптимизации производственной программы предприятия\nи анализа чувствительности оптимального плана",
     size=14, color=RGBColor(0xC9, 0xDC, 0xEC), line=1.15)

text(s, 0.87, 5.42, 7.6, 0.26, "ВЫПОЛНИЛ", size=9, color=RGBColor(0x8F, 0xAD, 0xCB), bold=True)
text(s, 0.87, 5.66, 7.6, 0.28, "Гордич Д. В., группа ИСТ-41", size=13.5, color=WHITE, bold=True)
text(s, 0.87, 6.08, 7.6, 0.26, "ПРОВЕРИЛА", size=9, color=RGBColor(0x8F, 0xAD, 0xCB), bold=True)
text(s, 0.87, 6.32, 7.6, 0.28, "Наранович О. И.", size=13.5, color=WHITE, bold=True)
text(s, 9.6, 6.72, 3.1, 0.28, "Барановичи · 2026", size=11, color=RGBColor(0xB9, 0xCE, 0xE2),
     align=PP_ALIGN.RIGHT)
notes(s, "Добрый день! Представляю курсовой проект по дисциплине «Оптимизация проектных решений». "
         "Тема — разработка клиент-серверного приложения для построения плана выпуска трёх видов изделий. "
         "Автор — Гордич Д. В., группа ИСТ-41, руководитель — Наранович О. И.")

# --------------------------------------------------------------------------
# 2. Тема, цель и задачи
# --------------------------------------------------------------------------
s = new_slide("Постановка задачи", "Тема, цель и задачи работы", 2)

card(s, 0.55, 1.5, 12.23, 1.22, fill=WHITE)
shape(s, MSO_SHAPE.RECTANGLE, 0.55, 1.5, 0.075, 1.22, fill=TEAL, line=None)
text(s, 0.83, 1.62, 2.0, 0.2, "ТЕМА РАБОТЫ", size=8.5, color=TEAL, bold=True)
text(s, 0.83, 1.83, 11.7, 0.62,
     "«Разработка клиент-серверного приложения для построения плана выпуска трёх видов изделий»",
     size=16.5, color=INK, bold=True)

card(s, 0.55, 2.92, 5.05, 2.62)
text(s, 0.82, 3.08, 4.5, 0.22, "ЦЕЛЬ", size=9, color=TEAL, bold=True)
text(s, 0.82, 3.35, 4.52, 2.0,
     "Решение задачи оптимального производственного планирования для предприятия, выпускающего "
     "несколько видов изделий при ограниченных материальных ресурсах, анализ чувствительности "
     "решения и определение теневой цены ресурса.",
     size=11.5, color=INK, line=1.18)

card(s, 5.72, 2.92, 7.06, 2.62)
text(s, 5.99, 3.08, 4.5, 0.22, "ЗАДАЧИ", size=9, color=TEAL, bold=True)
tasks = [
    "изучить основы линейного программирования, двойственности и анализа чувствительности;",
    "построить экономико-математическую модель задачи;",
    "обосновать и реализовать два независимых метода решения;",
    "разработать клиент-серверное приложение с защитой истории расчётов;",
    "провести анализ чувствительности и подготовить отчётность.",
]
add_tb(s, 5.99, 3.36, 6.55, 2.05,
       [{"runs": [T(t_, 10.5, INK)], "line": 1.1, "space_after": 4, "bullet": True} for t_ in tasks])

mini = [
    ("ОБЪЕКТ", "процесс планирования и оптимизации производственной программы"),
    ("ПРЕДМЕТ", "методы линейного программирования и анализа чувствительности"),
    ("РЕЗУЛЬТАТ", "веб-приложение FastAPI + React с базой расчётов"),
]
for i, (k, v) in enumerate(mini):
    x = 0.55 + i * 4.14
    card(s, x, 5.78, 3.95, 1.02, fill=WHITE)
    text(s, x + 0.22, 5.9, 3.5, 0.2, k, size=8, color=TEAL, bold=True)
    text(s, x + 0.22, 6.1, 3.55, 0.62, v, size=9.8, color=INK, line=1.05)
notes(s, "Цель работы — оптимизировать производственную программу и оценить устойчивость решения. "
         "Для этого построена модель, реализованы два метода, создано приложение и проведён анализ чувствительности.")

# --------------------------------------------------------------------------
# 3. Математическая модель
# --------------------------------------------------------------------------
s = new_slide("Модель", "Экономико-математическая модель", 3)

# исходные данные
card(s, 0.55, 1.5, 5.3, 1.9, fill=WHITE)
text(s, 0.8, 1.62, 4.8, 0.2, "ИСХОДНЫЕ ДАННЫЕ", size=8.5, color=TEAL, bold=True)
cols = [3.55, 4.4, 5.25]
text(s, 0.8, 1.93, 2.4, 0.2, "Показатель", size=8.2, color=MUTED, bold=True)
for x, h in zip(cols, ["П1", "П2", "П3"]):
    text(s, x - 0.3, 1.93, 0.6, 0.2, h, size=8.2, color=MUTED, bold=True, align=PP_ALIGN.CENTER)
rows = [
    ("Прибыль c, ден. ед.", ["8", "11", "9"]),
    ("Норма расхода a, кг", ["7", "9", "12"]),
    ("Программа P, шт.", ["3000", "2000", "1000"]),
]
for i, (label, vals) in enumerate(rows):
    y = 2.2 + i * 0.27
    connector(s, 0.8, y - 0.04, 5.6, y - 0.04, color=LINE, width=0.6)
    text(s, 0.8, y, 2.55, 0.2, label, size=8.8, color=INK)
    for x, v in zip(cols, vals):
        text(s, x - 0.3, y - 0.01, 0.6, 0.22, v, size=9.8, color=INK, bold=True, align=PP_ALIGN.CENTER)
text(s, 0.8, 3.05, 4.8, 0.24, "Лимит материала: M = 72 000 кг/мес.", size=9.5, color=TEAL, bold=True)

# каноническая форма
card(s, 0.55, 3.55, 5.3, 2.8, fill=WHITE)
text(s, 0.8, 3.67, 4.8, 0.2, "КАНОНИЧЕСКАЯ ФОРМА", size=8.5, color=TEAL, bold=True)
text(s, 0.8, 3.92, 4.85, 0.3, "yᵢ = xᵢ − Pᵢ ≥ 0", size=17, color=BLUE, bold=True)
text(s, 0.8, 4.3, 4.85, 0.26, "S = M − a·P = 72 000 − 51 000 = 21 000", size=12.5, color=INK)
text(s, 0.8, 4.65, 4.85, 0.28, "a·y + s = S,   y, s ≥ 0", size=14.5, color=INK)
text(s, 0.8, 5.0, 4.85, 0.28, "F = c·y + c·P → max", size=14.5, color=INK)
text(s, 0.8, 5.45, 4.85, 0.62,
     "Начальный базис — slack s; план совпадает с минимальной программой P.",
     size=9, color=MUTED, line=1.1)

# модель
card(s, 6.05, 1.5, 6.78, 2.8, fill=WHITE)
text(s, 6.3, 1.62, 6.2, 0.2, "ЦЕЛЕВАЯ ФУНКЦИЯ И ОГРАНИЧЕНИЯ", size=8.5, color=TEAL, bold=True)
text(s, 6.3, 1.92, 6.25, 0.4, "F(x) = 8x₁ + 11x₂ + 9x₃ → max", size=20, color=BLUE, bold=True)
text(s, 6.3, 2.42, 6.25, 0.3, "7x₁ + 9x₂ + 12x₃ ≤ 72 000", size=16.5, color=INK)
text(s, 6.3, 2.78, 6.25, 0.28, "x₁ ≥ 3000,   x₂ ≥ 2000,   x₃ ≥ 1000", size=14.5, color=INK)
text(s, 6.3, 3.1, 6.25, 0.26, "x₁, x₂, x₃ ≥ 0", size=14.5, color=INK)
text(s, 6.3, 3.55, 6.25, 0.26, "3 переменные · 4 ограничения · линейная модель", size=9, color=MUTED)

# двойственная оценка
card(s, 6.05, 4.45, 6.78, 1.9, fill=PANEL, border=LINE)
text(s, 6.3, 4.57, 6.2, 0.2, "ДВОЙСТВЕННАЯ ОЦЕНКА РЕСУРСА", size=8.5, color=TEAL, bold=True)
text(s, 6.3, 4.83, 6.2, 0.36, "λ_M = ΔF / ΔM ≈ 1,22 ден. ед./кг", size=18, color=TEAL, bold=True)
text(s, 6.3, 5.3, 6.2, 0.5,
     "Прирост максимальной прибыли при увеличении запаса материала на 1 кг.",
     size=9.8, color=INK, line=1.15)
text(s, 6.3, 5.92, 6.2, 0.22, "Двойственная задача решается симплекс-методом.", size=8.5, color=MUTED)
notes(s, "Модель линейная: максимизируем прибыль F = 8x1 + 11x2 + 9x3 при ограничении по материалу "
         "7x1 + 9x2 + 12x3 ≤ 72 000 и минимальной программе. После подстановки y = x − P получаем "
         "каноническую форму со свободным остатком S = 21 000 кг. Теневая цена материала — около 1,22 ден. ед. за кг.")

# --------------------------------------------------------------------------
# 4. Методы решения
# --------------------------------------------------------------------------
s = new_slide("Алгоритмы", "Методы решения задачи", 4)

left_steps = [
    ("Каноническая форма", "подстановка y = x − P, добавление slack s"),
    ("Стартовый базис", "slack s; план совпадает с программой P"),
    ("Входящая переменная", "минимальный коэффициент в z-строке"),
    ("Выходящая переменная", "минимальное отношение RHS / столбец"),
    ("Пивот", "нормировка строки и исключение из остальных"),
    ("Критерий оптимума", "в z-строке нет отрицательных коэффициентов"),
]
right_steps = [
    ("Старт", "строго внутренняя точка допустимой области"),
    ("Переменные", "план y, slack s, двойственные λ и z"),
    ("Барьерный параметр", "μ = (y·z + s·λ) / (n + 1)"),
    ("Шаг Ньютона", "уменьшает μ и двойственный разрыв"),
    ("Остановка", "двойственный разрыв меньше допуска"),
    ("Верификация", "ответ проверяется linprog(method=\"highs-ipm\")"),
]

card(s, 0.55, 1.5, 5.95, 4.55, fill=WHITE)
shape(s, MSO_SHAPE.RECTANGLE, 0.55, 1.5, 5.95, 0.055, fill=BLUE, line=None)
text(s, 0.8, 1.63, 5.3, 0.24, "СИМПЛЕКС-МЕТОД", size=12.5, color=BLUE, bold=True)
text(s, 0.8, 1.9, 5.3, 0.2, "собственная табличная реализация", size=8.6, color=MUTED)
y = 2.18
for i, (title_, desc) in enumerate(left_steps):
    text(s, 0.8, y, 0.38, 0.22, f"0{i + 1}", size=9.5, color=TEAL, bold=True)
    text(s, 1.22, y - 0.02, 5.0, 0.24, title_, size=9.8, color=INK, bold=True)
    text(s, 1.22, y + 0.2, 5.05, 0.24, desc, size=8.7, color=MUTED)
    y += 0.55
card(s, 0.75, 5.5, 5.55, 0.42, fill=CHIP, border=None)
text(s, 0.9, 5.59, 5.3, 0.24, "База: 1 пивот (y₂ вместо s) — оптимум найден.", size=8.8, color=INK)

card(s, 6.7, 1.5, 6.13, 4.55, fill=WHITE)
shape(s, MSO_SHAPE.RECTANGLE, 6.7, 1.5, 6.13, 0.055, fill=TEAL, line=None)
text(s, 6.95, 1.63, 5.5, 0.24, "МЕТОД ВНУТРЕННИХ ТОЧЕК", size=12.5, color=TEAL, bold=True)
text(s, 6.95, 1.9, 5.5, 0.2, "SciPy HiGHS-IPM · прямо-двойственная схема", size=8.6, color=MUTED)
y = 2.18
for i, (title_, desc) in enumerate(right_steps):
    text(s, 6.95, y, 0.38, 0.22, f"0{i + 1}", size=9.5, color=TEAL, bold=True)
    text(s, 7.37, y - 0.02, 5.1, 0.24, title_, size=9.8, color=INK, bold=True)
    text(s, 7.37, y + 0.2, 5.15, 0.24, desc, size=8.7, color=MUTED)
    y += 0.55
card(s, 6.9, 5.5, 5.7, 0.42, fill=CHIP, border=None)
text(s, 7.05, 5.59, 5.4, 0.24, "База: 15 состояний журнала, μ и разрыв убывают.", size=8.8, color=INK)

card(s, 0.55, 6.15, 12.28, 0.52, fill=WHITE, border=LINE)
shape(s, MSO_SHAPE.RECTANGLE, 0.55, 6.15, 0.07, 0.52, fill=TEAL, line=None)
text(s, 0.8, 6.27, 11.9, 0.28,
     "Методы независимы. Совпадение x = (3000; 4333,33; 1000) и F = 80 666,67 ден. ед. подтверждает корректность расчётов.",
     size=9.6, color=INK)
notes(s, "Симплекс-метод собственный: приводим задачу к канонической форме, стартуем с slack-переменной, "
         "выбираем входящую и выходящую переменные по минимальному отношению, делаем пивот. "
         "Метод внутренних точек идёт изнутри области, уменьшая барьер μ и двойственный разрыв; "
         "итоговый ответ сверяется с SciPy HiGHS-IPM. На базовых данных оба метода дают один и тот же план.")

# --------------------------------------------------------------------------
# 5. Алгоритм работы приложения
# --------------------------------------------------------------------------
s = new_slide("Алгоритм", "Как работает приложение: конвейер расчёта", 5)

flow = [
    ("Ввод и валидация", "Pydantic проверяет c, a, M, P: нормы a > 0, остальные значения ≥ 0"),
    ("Проверка совместности", "S = M − a·P; если S < 0 — статус «несовместна» и минимально необходимый M"),
    ("Два независимых метода", "симплекс и HiGHS-IPM; сравнение плана, прибыли и теневой цены"),
    ("Сценарии ±10 %", "8 по программе, 8 по ценам, 1 по лимиту материала = 17 сценариев"),
    ("Теневая цена", "λ = max(0, F(M+1) − F(M)) — прирост прибыли на 1 кг ресурса"),
    ("Сохранение и вывод", "SQLite, графики Recharts, экспорт CSV/TXT и текстовый отчёт"),
]
shape(s, MSO_SHAPE.RECTANGLE, 0.82, 1.78, 0.015, 4.25, fill=LINE, line=None)
for i, (title_, desc) in enumerate(flow):
    y = 1.62 + i * 0.78
    shape(s, MSO_SHAPE.OVAL, 0.665, y, 0.34, 0.34, fill=TEAL, line=None)
    text(s, 0.665, y + 0.065, 0.34, 0.22, str(i + 1), size=9.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, 1.18, y - 0.02, 6.2, 0.26, title_, size=11.2, color=INK, bold=True)
    text(s, 1.18, y + 0.25, 6.45, 0.42, desc, size=9.3, color=MUTED, line=1.05)

card(s, 8.15, 1.5, 4.68, 2.35, fill=WHITE)
text(s, 8.4, 1.62, 4.1, 0.2, "БАЗОВЫЙ РЕЗУЛЬТАТ", size=8.5, color=TEAL, bold=True)
text(s, 8.4, 1.92, 4.2, 0.26, "x = (3000; 4333,33; 1000)", size=11, color=BLUE, bold=True)
text(s, 8.4, 2.3, 4.2, 0.26, "F = 80 666,67 ден. ед.", size=11, color=INK, bold=True)
text(s, 8.4, 2.68, 4.2, 0.26, "λ = 1,22 ден. ед./кг", size=11, color=INK, bold=True)
text(s, 8.4, 3.06, 4.2, 0.22, "Материал: 72 000 / 72 000 кг · остаток 0", size=8.8, color=MUTED)
text(s, 8.4, 3.32, 4.2, 0.22, "Статус: optimal · методы согласованы", size=8.8, color=MUTED)

card(s, 8.15, 4.0, 4.68, 2.35, fill=WHITE)
text(s, 8.4, 4.12, 4.1, 0.2, "КРИТЕРИИ КОРРЕКТНОСТИ", size=8.5, color=TEAL, bold=True)
checks = [
    "статус optimal у обоих методов;",
    "совпадение плана и прибыли;",
    "расход материала не превышает M;",
    "все 17 сценариев пересчитаны;",
    "история сохранена в SQLite.",
]
add_tb(s, 8.4, 4.4, 4.2, 1.8,
       [{"runs": [T(t_, 9.2, INK)], "line": 1.05, "space_after": 4, "bullet": True} for t_ in checks])
notes(s, "Алгоритм работы: валидация параметров, проверка совместности через свободный остаток S, "
         "расчёт двумя методами, генерация 17 сценариев, расчёт теневой цены конечной разностью и сохранение. "
         "Корректность подтверждается статусом, совпадением методов и балансом материала.")

# --------------------------------------------------------------------------
# 6. Средства разработки
# --------------------------------------------------------------------------
s = new_slide("Инструменты", "Средства разработки", 6)

columns = [
    ("СЕРВЕРНАЯ ЧАСТЬ", BLUE, [
        ("Python 3.11+", "язык серверной логики"),
        ("FastAPI + Uvicorn", "REST API и автодокументация"),
        ("Pydantic", "валидация входных данных"),
        ("SciPy · HiGHS", "метод внутренних точек"),
        ("SQLAlchemy", "ORM для работы с БД"),
    ]),
    ("КЛИЕНТСКАЯ ЧАСТЬ", TEAL, [
        ("React + TypeScript", "интерфейс и типизация данных"),
        ("Node.js + Vite", "среда выполнения и сборка"),
        ("Recharts", "интерактивные графики"),
        ("File System Access API", "сохранение отчётов в папку"),
    ]),
    ("ДАННЫЕ И ИНСТРУМЕНТЫ", INK, [
        ("SQLite", "встроенная реляционная СУБД"),
        ("pytest", "автотесты серверной части"),
        ("VS Code / Cursor", "среда разработки"),
        ("draw.io", "UML- и ER-диаграммы"),
        ("Markdown", "README и docs/DIAGRAMS.md"),
    ]),
]

for i, (name, color, items) in enumerate(columns):
    x = 0.55 + i * 4.15
    w = 3.95
    card(s, x, 1.5, w, 4.72, fill=WHITE)
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.5, w, 0.5, fill=color, line=None, radius=0.12)
    text(s, x + 0.24, 1.6, w - 0.4, 0.28, name, size=10.5, color=WHITE, bold=True)
    y = 2.18
    for tech, purpose in items:
        text(s, x + 0.24, y, w - 0.42, 0.24, tech, size=11, color=INK, bold=True)
        text(s, x + 0.24, y + 0.235, w - 0.42, 0.22, purpose, size=9, color=MUTED)
        y += 0.78

card(s, 0.55, 6.38, 12.23, 0.5, fill=CHIP, border=None)
text(s, 0.78, 6.49, 11.8, 0.26,
     "Клиент и сервер обмениваются данными по HTTP через REST API; история расчётов хранится в SQLite.",
     size=10, color=INK)
notes(s, "Стек выбран из практических соображений: Python и SciPy дают готовые численные методы, "
         "FastAPI — быстрый REST API, React и TypeScript — удобный интерфейс, SQLite не требует отдельного сервера. "
         "Диаграммы строились в draw.io, документация — в Markdown.")

# --------------------------------------------------------------------------
# 7. Архитектура решения
# --------------------------------------------------------------------------
s = new_slide("Архитектура", "Как устроено приложение", 7)

panel_defs = [
    (0.55, 3.45, "КЛИЕНТ · БРАУЗЕР", "React + TypeScript", BLUE,
     ["Форма ввода параметров", "Таблицы и графики Recharts", "ApiClient · запросы к API", "Экспорт CSV / TXT"]),
    (4.55, 4.7, "СЕРВЕР · FASTAPI", "Python 3.11+", TEAL,
     ["Auth · Bearer-токен", "Pydantic-схемы", "SimplexSolver", "InteriorPointSolver", "ScenariosModule · 17 сценариев"]),
    (9.8, 2.98, "ДАННЫЕ", "SQLite", INK,
     ["SQLAlchemy ORM", "Таблица history", "Входные данные и результаты"]),
]
for x, w, title, sub, color, items in panel_defs:
    card(s, x, 1.5, w, 4.55, fill=WHITE)
    text(s, x + 0.25, 1.66, w - 0.4, 0.24, title, size=9.5, color=color, bold=True)
    text(s, x + 0.25, 1.9, w - 0.4, 0.22, sub, size=8.5, color=MUTED)
    y = 2.28
    for it in items:
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.22, y, w - 0.44, 0.52, fill=CHIP, line=None, radius=0.18)
        text(s, x + 0.38, y + 0.13, w - 0.66, 0.3, it, size=9.6, color=INK, bold=True)
        y += 0.63

connector(s, 4.0, 3.5, 4.55, 3.5, color=BLUE, width=1.75, arrow=True)
text(s, 3.86, 3.15, 0.95, 0.24, "HTTP / JSON", size=8, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
connector(s, 9.25, 3.5, 9.8, 3.5, color=TEAL, width=1.75, arrow=True)
text(s, 9.18, 3.15, 0.7, 0.24, "SQL", size=8, color=TEAL, bold=True, align=PP_ALIGN.CENTER)

# поток работы
steps = [("1", "Ввод параметров"), ("2", "Расчёт и сценарии"), ("3", "Анализ и графики"), ("4", "Экспорт отчёта")]
x = 0.55
for i, (n, label) in enumerate(steps):
    w = 2.72
    card(s, x, 6.25, w, 0.55, fill=WHITE)
    shape(s, MSO_SHAPE.OVAL, x + 0.14, 6.36, 0.33, 0.33, fill=TEAL, line=None)
    text(s, x + 0.14, 6.405, 0.33, 0.2, n, size=9.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, x + 0.56, 6.4, w - 0.65, 0.26, label, size=9.8, color=INK, bold=True)
    if i < 3:
        text(s, x + w + 0.02, 6.38, 0.36, 0.26, "→", size=14, color=LINE, bold=True, align=PP_ALIGN.CENTER)
    x += 3.11

notes(s, "Архитектура клиент-серверная: браузерный клиент на React обращается к REST API FastAPI. "
         "Сервер проверяет токен, валидирует параметры схемами Pydantic, запускает решатели, считает сценарии "
         "и сохраняет историю в SQLite через SQLAlchemy.")

# --------------------------------------------------------------------------
# 8. Диаграмма классов
# --------------------------------------------------------------------------
s = new_slide("UML · диаграмма классов", "Диаграмма классов", 8)

# панели
for x, w, label, color in [
    (0.45, 3.05, "Клиент", BLUE),
    (3.72, 5.5, "Сервер · FastAPI", TEAL),
    (9.44, 3.45, "Хранение", INK),
]:
    card(s, x, 1.5, w, 4.92, fill=PANEL, border=LINE)
    panel_label(s, x + 0.17, 1.6, w - 0.3, label, color)

# клиент
uml_box(s, 0.62, 2.12, 2.7, 1.55, "ReactApp",
        ["– form: SolveInput", "– result: SolveResponse", "– token: string", "+ onSubmit(), openHistory()"], accent=BLUE)
uml_box(s, 0.62, 3.95, 2.7, 1.55, "ApiClient",
        ["+ login(), logout()", "+ solve()", "+ fetchHistory()", "+ saveReportToFolder()"], accent=BLUE)
connector(s, 1.97, 3.67, 1.97, 3.95, color=BLUE, width=1.2, arrow=True)
text(s, 2.06, 3.72, 1.2, 0.2, "использует", size=8, color=MUTED)

# сервер
uml_box(s, 3.9, 2.08, 3.2, 0.95, "FastAPIApp",
        ["POST /api/solve · POST /api/login", "GET /api/history   (REST API)"], accent=TEAL, body_size=8.3)
uml_box(s, 7.4, 2.08, 1.6, 0.87, "AuthModule",
        ["login() · logout()", "verify_token()"], accent=TEAL, body_size=8.0)
uml_box(s, 3.9, 3.52, 2.3, 1.12, "Schemas",
        ["SolveRequest", "BaseSolution / MethodSolution", "SolveResponse"], accent=TEAL, body_size=8.2)
uml_box(s, 6.7, 3.52, 2.3, 1.12, "SolverModule",
        ["SimplexSolver.solve()", "InteriorPointSolver.solve()", "журналы итераций"], accent=TEAL, body_size=8.2)
uml_box(s, 6.7, 4.95, 2.3, 1.15, "ScenariosModule",
        ["build_all()", "shadow_price()", "17 сценариев а / б / в"], accent=TEAL, body_size=8.2)
card(s, 3.9, 4.95, 2.3, 1.15, fill=WHITE, border=LINE)
text(s, 4.03, 5.03, 2.05, 0.24, "Группы сценариев", size=8.5, color=TEAL, bold=True)
text(s, 4.03, 5.29, 2.05, 0.72, "а — программа\nб — цены\nв — лимит материала", size=8.4, color=INK, line=1.05)

connector(s, 7.1, 2.55, 7.4, 2.55, color=TEAL, width=1.2, arrow=True)
connector(s, 4.55, 3.03, 4.55, 3.52, color=TEAL, width=1.2, arrow=True)
connector(s, 6.3, 3.05, 7.15, 3.52, color=TEAL, width=1.2, arrow=True)
connector(s, 7.85, 4.64, 7.85, 4.95, color=TEAL, width=1.2, arrow=True)

# данные
uml_box(s, 9.62, 2.12, 3.1, 1.32, "Database",
        ["SQLite · SQLAlchemy", "connection / session"], accent=INK)
uml_box(s, 9.62, 3.86, 3.1, 1.62, "CalculationHistory",
        ["id, created_at", "input_json", "result_json"], accent=INK)
connector(s, 11.17, 3.44, 11.17, 3.86, color=INK, width=1.2, arrow=True)
text(s, 11.28, 3.53, 1.0, 0.2, "хранит", size=8, color=MUTED)

# клиент -> сервер (шина в зазоре панелей)
connector(s, 3.32, 4.65, 3.6, 4.65, color=BLUE, width=1.4)
connector(s, 3.6, 4.65, 3.6, 2.55, color=BLUE, width=1.4)
connector(s, 3.6, 2.55, 3.9, 2.55, color=BLUE, width=1.4, arrow=True)
text(s, 3.64, 4.7, 1.0, 0.18, "HTTP / api", size=8, color=BLUE, bold=True)

# сервер -> БД (пунктир, сохранение истории)
connector(s, 7.1, 3.05, 9.62, 3.2, color=TEAL, width=1.2, dash=True, arrow=True)
text(s, 8.58, 3.2, 0.6, 0.18, "save", size=8, color=TEAL, bold=True)

text(s, 0.62, 5.72, 2.7, 0.55,
     "Клиент обращается к API по HTTP; токен хранится в браузере.",
     size=8.3, color=MUTED, line=1.05)
text(s, 9.62, 5.68, 3.1, 0.55,
     "Запись создаётся после каждого успешного расчёта.",
     size=8.3, color=MUTED, line=1.05)

text(s, 0.55, 6.55, 12.2, 0.36,
     "Ключевая идея: React-клиент через ApiClient обращается к REST API; FastAPI валидирует запрос, "
     "запускает решатель и сценарии, сохраняет историю в SQLite.",
     size=9.8, color=INK)
notes(s, "Диаграмма классов показывает четыре группы: клиент (ReactApp, ApiClient), сервер (FastAPIApp, AuthModule, Schemas), "
         "вычислительные модули (SolverModule, ScenariosModule) и хранение (Database, CalculationHistory). "
         "Стрелки — зависимости и вызовы, пунктир — сохранение истории.")

# --------------------------------------------------------------------------
# 9. Sequence-диаграмма (готовая схема)
# --------------------------------------------------------------------------
s = new_slide("UML · диаграмма последовательности", "Sequence-диаграмма: расчёт задачи", 9)

# тёмная панель: фон изображения чёрный, поэтому края не видны
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.55, 1.42, 6.55, 5.35,
      fill=RGBColor(0x00, 0x00, 0x00), line=RGBColor(0x1E, 0x33, 0x50), lw=0.75, radius=0.02)
img_h = 5.15
img_w = img_h * 974 / 853
s.shapes.add_picture(os.path.join(ROOT, "report", "screens", "seq_user.png"),
                     Inches(0.55 + (6.55 - img_w) / 2), Inches(1.52), height=Inches(img_h))

card(s, 7.3, 1.42, 5.48, 5.35, fill=WHITE)
text(s, 7.55, 1.56, 4.9, 0.2, "ЧТО ПРОИСХОДИТ", size=8.5, color=TEAL, bold=True)
steps = [
    "Пользователь задаёт параметры и нажимает «Рассчитать»",
    "ApiClient отправляет POST /api/solve с параметрами",
    "FastAPI проверяет данные схемами Pydantic",
    "solve_both_methods(): симплекс и HiGHS-IPM",
    "Считаются 17 сценариев и теневая цена",
    "История сохраняется в SQLite, ответ возвращается клиенту",
]
for i, t_ in enumerate(steps):
    y = 1.9 + i * 0.6
    shape(s, MSO_SHAPE.OVAL, 7.55, y + 0.02, 0.27, 0.27, fill=TEAL, line=None)
    text(s, 7.55, y + 0.075, 0.27, 0.2, str(i + 1), size=8, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, 7.96, y, 4.55, 0.5, t_, size=9.4, color=INK, line=1.05)

card(s, 7.55, 5.55, 4.98, 0.9, fill=CHIP, border=None)
text(s, 7.72, 5.64, 4.6, 0.2, "БАЗОВЫЙ РЕЗУЛЬТАТ", size=7.8, color=TEAL, bold=True)
text(s, 7.72, 5.85, 4.6, 0.5,
     "x = (3000; 4333,33; 1000)\nF = 80 666,67 ден. ед. · λ = 1,22 ден. ед./кг",
     size=8.8, color=INK, line=1.1)
notes(s, "На слайде — готовая Sequence-диаграмма расчёта. Пользователь запускает расчёт, ApiClient отправляет "
         "POST /api/solve, FastAPI валидирует данные, вызываются симплекс-метод и метод внутренних точек, "
         "считаются сценарии и теневая цена, история сохраняется в SQLite, ответ возвращается клиенту.")

# --------------------------------------------------------------------------
# 10. Руководство пользователя — запуск
# --------------------------------------------------------------------------
s = new_slide("Руководство пользователя", "Запуск, вход и ввод данных", 10)

steps = [
    ("Запуск сервера", [("Из каталога backend: ", False), ("uvicorn app.main:app --reload --port 8000", True)]),
    ("Запуск клиента", [("Из каталога frontend: ", False), ("npm run dev", True)]),
    ("Открыть приложение", [("Адрес в браузере Chrome или Edge: ", False), ("http://127.0.0.1:5173", True)]),
    ("Вход в систему", [("Логин ", False), ("admin", True), (" / пароль ", False), ("opr2026", True),
                        (" — нужен для истории расчётов", False)]),
    ("Ввод параметров", [("Задайте c1–c3, a1–a3, M и P1–P3, нажмите ", False), ("«Сбросить к условию задачи»", True),
                         (" и ", False), ("«Рассчитать»", True)]),
]
shape(s, MSO_SHAPE.RECTANGLE, 0.82, 1.78, 0.015, 4.55, fill=LINE, line=None)
for i, (title, runs) in enumerate(steps):
    y = 1.62 + i * 0.97
    shape(s, MSO_SHAPE.OVAL, 0.665, y, 0.36, 0.36, fill=TEAL, line=None)
    text(s, 0.665, y + 0.075, 0.36, 0.22, str(i + 1), size=10, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, 1.18, y - 0.01, 6.0, 0.26, title, size=11.5, color=INK, bold=True)
    add_tb(s, 1.18, y + 0.26, 6.45, 0.62,
           [{"runs": [T(t_, 9.2, MUTED if not code else BLUE, bold=code,
                        font=MONO if code else FONT) for t_, code in runs], "line": 1.1}])

card(s, 7.95, 1.52, 4.83, 5.3, fill=WHITE)
s.shapes.add_picture(os.path.join(ROOT, "report", "screens", "fig_2_16_input.png"),
                     Inches(8.1), Inches(1.67), width=Inches(4.55))
text(s, 8.1, 5.55, 4.55, 0.24, "Рис. 1. Панель ввода параметров", size=8.8, color=MUTED, italic=True)
text(s, 8.1, 5.9, 4.55, 0.75,
     "Значения по умолчанию: c = (8; 11; 9), a = (7; 9; 12), M = 72 000, P = (3000; 2000; 1000).",
     size=9, color=INK, line=1.1)
notes(s, "Сначала запускаем backend и frontend, открываем адрес 5173. Для доступа к истории входим как admin / opr2026. "
         "Расчёт доступен и без входа. Параметры можно менять, кнопка сброса возвращает условие задачи.")

# --------------------------------------------------------------------------
# 11. Руководство пользователя — расчёт и анализ
# --------------------------------------------------------------------------
s = new_slide("Руководство пользователя", "Расчёт, анализ и экспорт", 11)

steps = [
    ("Сравнение методов", [("Проверьте совпадение симплекс-метода и метода внутренних точек — ", False),
                           ("индикатор согласованности", True)]),
    ("Базовый расчёт", [("План x1–x3, прибыль F, расход и остаток материала, ", False), ("теневая цена", True)]),
    ("Пошаговые итерации", [("Пивоты симплекс-метода и параметр барьера μ метода внутренних точек", False)]),
    ("Сценарии чувствительности", [("17 сценариев: ", False), ("«а»", True), (" — программа, ", False), ("«б»", True),
                                    (" — цены, ", False), ("«в»", True), (" — лимит материала", False)]),
    ("Экспорт и выход", [("«Экспорт CSV», «Сохранить в папку…» (CSV + TXT), затем ", False), ("«Выйти»", True)]),
]
shape(s, MSO_SHAPE.RECTANGLE, 0.82, 1.78, 0.015, 4.55, fill=LINE, line=None)
for i, (title, runs) in enumerate(steps):
    y = 1.62 + i * 0.97
    shape(s, MSO_SHAPE.OVAL, 0.665, y, 0.36, 0.36, fill=TEAL, line=None)
    text(s, 0.665, y + 0.075, 0.36, 0.22, str(i + 6), size=10, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, 1.18, y - 0.01, 6.0, 0.26, title, size=11.5, color=INK, bold=True)
    add_tb(s, 1.18, y + 0.26, 6.45, 0.62,
           [{"runs": [T(t_, 9.2, BLUE if code else MUTED, bold=code) for t_, code in runs], "line": 1.1}])

card(s, 7.95, 1.52, 4.83, 5.3, fill=WHITE)
s.shapes.add_picture(os.path.join(ROOT, "report", "screens", "fig_2_22_scenarios_a.png"),
                     Inches(8.1), Inches(1.67), width=Inches(4.55))
text(s, 8.1, 4.32, 4.55, 0.24, "Рис. 2. Сценарии группы «а»: изменение программы", size=8.8, color=MUTED, italic=True)
card(s, 8.1, 4.72, 4.55, 1.85, fill=CHIP, border=None)
text(s, 8.28, 4.88, 4.2, 0.22, "БАЗОВЫЙ РЕЗУЛЬТАТ", size=8.2, color=TEAL, bold=True)
text(s, 8.28, 5.12, 4.2, 1.35,
     "x = (3000; 4333,33; 1000) изделий\nF = 80 666,67 ден. ед.\nλ = 1,22 ден. ед./кг",
     size=10.5, color=INK, line=1.3)
notes(s, "После расчёта сравниваем два метода, смотрим базовый план и итерации, затем сценарии а, б, в. "
         "Результаты можно выгрузить в CSV или сохранить отчёт в папку. Завершаем работу кнопкой «Выйти».")

# --------------------------------------------------------------------------
# 12. Заключение
# --------------------------------------------------------------------------
s = new_slide("Итоги", "Заключение", 12)

kpis = [
    ("80 666,67", "максимальная прибыль, ден. ед.", 16),
    ("(3000; 4333,33; 1000)", "оптимальный план x1, x2, x3", 12.5),
    ("1,22", "теневая цена материала, ден. ед./кг", 16),
    ("17", "сценариев чувствительности", 16),
]
for i, (value, label, size) in enumerate(kpis):
    x = 0.55 + i * 3.1
    card(s, x, 1.5, 2.95, 1.25, fill=WHITE)
    shape(s, MSO_SHAPE.RECTANGLE, x, 1.5, 2.95, 0.055, fill=TEAL, line=None)
    text(s, x + 0.2, 1.68, 2.6, 0.44, value, size=size, color=BLUE, bold=True)
    text(s, x + 0.2, 2.15, 2.6, 0.45, label, size=8.6, color=MUTED, line=1.0)

card(s, 0.55, 2.95, 6.0, 3.2, fill=WHITE)
text(s, 0.8, 3.1, 5.6, 0.24, "ЧТО СДЕЛАНО", size=9, color=TEAL, bold=True)
done = [
    "построена экономико-математическая модель задачи ЛП;",
    "реализованы симплекс-метод и метод внутренних точек — результаты совпали;",
    "разработано приложение FastAPI + React + SQLite;",
    "добавлены авторизация, журнал истории, графики и экспорт CSV/TXT;",
    "выполнен анализ чувствительности ±10 % и рассчитаны теневые цены.",
]
add_tb(s, 0.8, 3.38, 5.5, 2.6,
       [{"runs": [T(t_, 10, INK)], "line": 1.1, "space_after": 5, "bullet": True} for t_ in done])

card(s, 6.72, 2.95, 6.06, 3.2, fill=WHITE)
text(s, 6.97, 3.1, 5.6, 0.24, "ЗНАЧИМОСТЬ И РАЗВИТИЕ", size=9, color=TEAL, bold=True)
text(s, 6.97, 3.38, 5.55, 1.1,
     "Приложение применимо в планово-экономических отделах предприятий и в учебном процессе "
     "для изучения методов линейного программирования.",
     size=9.8, color=INK, line=1.1)
text(s, 6.97, 4.45, 5.55, 0.22, "Направления развития:", size=9.2, color=INK, bold=True)
text(s, 6.97, 4.7, 5.55, 1.25,
     "• больше изделий и ограничений;\n• целочисленное и многокритериальное программирование;\n"
     "• интеграция с учётными системами предприятия;\n• расширение отчётности.",
     size=9.2, color=MUTED, line=1.15)

shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.55, 6.34, 12.23, 0.55, fill=TEAL, line=None, radius=0.15)
text(s, 0.55, 6.45, 12.23, 0.3,
     "Цель достигнута — все задачи курсового проекта выполнены полностью.",
     size=12, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
notes(s, "Цель достигнута. Оба метода дали одинаковый план и прибыль, анализ чувствительности показал влияние цен и программ. "
         "Приложение готово к использованию, определены направления развития.")

# --------------------------------------------------------------------------
# 10. Финальный слайд
# --------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
set_bg(s, NAVY)
shape(s, MSO_SHAPE.OVAL, -1.9, 4.3, 4.4, 4.4, fill=BLUE_SOFT, line=None)
shape(s, MSO_SHAPE.OVAL, 10.9, -2.2, 5.4, 5.4, fill=None, line=RGBColor(0x2C, 0x6B, 0xA8), lw=1.5)
shape(s, MSO_SHAPE.RECTANGLE, 11.85, 4.75, 0.65, 0.65, fill=TEAL, line=None)
s.shapes[-1].rotation = 45
text(s, 1.0, 2.05, 8.0, 0.26, "КУРСОВОЙ ПРОЕКТ · ОПТИМИЗАЦИЯ ПРОЕКТНЫХ РЕШЕНИЙ",
     size=10.5, color=TEAL_SOFT, bold=True)
text(s, 1.0, 2.4, 11.0, 0.9, "Спасибо за внимание!", size=44, color=WHITE, bold=True)
shape(s, MSO_SHAPE.RECTANGLE, 1.02, 3.52, 1.0, 0.06, fill=TEAL)
text(s, 1.0, 3.75, 10.6, 0.6,
     "Разработка клиент-серверного приложения для построения плана выпуска трёх видов изделий",
     size=14, color=RGBColor(0xC9, 0xDC, 0xEC), line=1.15)
text(s, 1.0, 4.75, 8.0, 0.28, "Гордич Д. В., группа ИСТ-41", size=12.5, color=WHITE, bold=True)
text(s, 1.0, 5.1, 8.0, 0.28, "Проверила: Наранович О. И.", size=11, color=RGBColor(0xB9, 0xCE, 0xE2))
text(s, 10.0, 6.75, 2.7, 0.28, "Барановичи · 2026", size=10.5, color=RGBColor(0x9D, 0xB8, 0xD4),
     align=PP_ALIGN.RIGHT)
notes(s, "Спасибо за внимание! Готов ответить на вопросы.")

# --------------------------------------------------------------------------
prs.save(OUT)
print("Сохранено:", OUT)
print("Слайдов:", len(prs.slides.__iter__.__self__._sldIdLst))
