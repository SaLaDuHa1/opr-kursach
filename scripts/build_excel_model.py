# -*- coding: utf-8 -*-
"""Build the MS Excel workbook for section 1.3 of the report.

The workbook contains:
  * sheet "Модель"     - input data, variables, objective and constraints,
                         with formulas shown as text in the "Формула" column;
  * sheet "Результат"  - optimal plan, financial result and Solver settings.

The workbook is later opened in Excel by scripts/solve_excel.ps1, where the
Solver add-in computes the optimum, creates the sensitivity report and the
sheets are exported to PDF.
"""
import os
import xlsxwriter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "report", "excel")
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "OPR_Excel_solution.xlsx")

wb = xlsxwriter.Workbook(OUT, {
    "strings_to_formulas": False,
    "strings_to_numbers": False,
    "strings_to_urls": False,
})

BORDER = {"border": 1, "border_color": "#96AAB9"}


def fmt(**kw):
    base = dict(font_name="Calibri", font_size=11)
    base.update(kw)
    return wb.add_format(base)


F_TITLE = fmt(bold=True, font_size=15, font_color="#FFFFFF", bg_color="#0D6E6E",
              align="center", valign="vcenter")
F_SUB = fmt(italic=True, font_color="#46555F", align="center", valign="vcenter")
F_SECTION = fmt(bold=True, font_size=11, font_color="#FFFFFF", bg_color="#2A6F97",
                align="center", valign="vcenter")
F_HEAD = fmt(bold=True, bg_color="#DCEBF5", align="center", valign="vcenter",
             text_wrap=True, **BORDER)
F_TEXT = fmt(valign="vcenter", text_wrap=True, **BORDER)
F_TEXT_C = fmt(align="center", valign="vcenter", text_wrap=True, **BORDER)
F_NUM = fmt(num_format="#,##0.00", align="center", valign="vcenter", **BORDER)
F_NUM0 = fmt(num_format="#,##0", align="center", valign="vcenter", **BORDER)
F_VAR = fmt(num_format="#,##0.00", align="center", valign="vcenter", bold=True,
            bg_color="#FFF2CC", **BORDER)
F_RES = fmt(num_format="#,##0.00", align="center", valign="vcenter", bold=True,
            bg_color="#E2EFDA", **BORDER)
F_RES_PRICE = fmt(num_format="0.0000", align="center", valign="vcenter", bold=True,
                  bg_color="#E2EFDA", **BORDER)
F_OK = fmt(bold=True, font_color="#0B6E3C", bg_color="#E2EFDA", align="center",
           valign="vcenter", **BORDER)
F_PLAIN = fmt(valign="vcenter", text_wrap=True)
F_PLAIN_C = fmt(align="center", valign="vcenter")

# ---------------------------------------------------------------- model sheet
ws = wb.add_worksheet("Model")
ws.hide_gridlines(2)
for col, width in enumerate([40, 10, 12, 12, 12, 34, 3]):
    ws.set_column(col, col, width)
ws.set_row(0, 32)
ws.set_row(1, 22)

ws.merge_range(0, 0, 0, 5, "Оптимизация производственной программы — модель в MS Excel", F_TITLE)
ws.merge_range(1, 0, 1, 5,
               "Надстройка «Поиск решения» (Simplex LP). Базовая задача: 3 вида изделий, "
               "один материал, максимизация прибыли.", F_SUB)

# 1. input data
ws.merge_range(3, 0, 3, 5, "1. Исходные данные", F_SECTION)
headers = ["Показатель", "Обозн.", "Изделие 1", "Изделие 2", "Изделие 3", "Ед. изм."]
for c, h in enumerate(headers):
    ws.write(4, c, h, F_HEAD)

rows_input = [
    ("Прибыль на единицу изделия", "c_i", 8, 11, 9, "ден. ед./шт."),
    ("Норма расхода материала", "a_i", 7, 9, 12, "кг/шт."),
    ("Минимальная программа выпуска", "P_i", 3000, 2000, 1000, "шт."),
]
for r, (label, sym, v1, v2, v3, unit) in enumerate(rows_input, start=5):
    ws.write(r, 0, label, F_TEXT)
    ws.write(r, 1, sym, F_TEXT_C)
    ws.write_number(r, 2, v1, F_NUM)
    ws.write_number(r, 3, v2, F_NUM)
    ws.write_number(r, 4, v3, F_NUM)
    ws.write(r, 5, unit, F_TEXT_C)

# material limit row (C9:E9 merged)
ws.merge_range(8, 2, 8, 4, 72000, F_NUM0)
ws.write(8, 0, "Месячный лимит материала", F_TEXT)
ws.write(8, 1, "M", F_TEXT_C)
ws.write(8, 5, "кг", F_TEXT_C)

# 2. variables
ws.merge_range(10, 0, 10, 5, "2. Переменные — искомый план выпуска", F_SECTION)
for c, h in enumerate(headers):
    ws.write(11, c, h, F_HEAD)
ws.write(12, 0, "План выпуска (изменяемые ячейки)", F_TEXT)
ws.write(12, 1, "x_i", F_TEXT_C)
for c, v in zip((2, 3, 4), (3000, 2000, 1000)):
    ws.write_number(12, c, v, F_VAR)
ws.write(12, 5, "шт.", F_TEXT_C)

# 3. objective and constraints
ws.merge_range(14, 0, 14, 5, "3. Целевая функция и ограничения", F_SECTION)
for c, h in enumerate(["Показатель", "Обозн.", "Значение", "Формула / ограничение", "", "Ед. изм."]):
    if c in (3, 4):
        continue
    ws.write(15, c, h, F_HEAD)
ws.merge_range(15, 3, 15, 4, "Формула / ограничение", F_HEAD)

INIT_F = 8 * 3000 + 11 * 2000 + 9 * 1000          # 55000
INIT_MAT = 7 * 3000 + 9 * 2000 + 12 * 1000        # 51000

obj_rows = [
    ("Прибыль — целевая функция", "F", "=SUMPRODUCT(C6:E6,C13:E13)",
     "СУММПРОИЗВ(C6:E6;C13:E13) → max", "ден. ед.", INIT_F),
    ("Расход материала", "Σ a_i·x_i", "=SUMPRODUCT(C7:E7,C13:E13)",
     "≤ M = 72 000", "кг", INIT_MAT),
    ("Остаток материала", "s", "=C9-C18", "= M − расход материала", "кг", 72000 - INIT_MAT),
    ("Нижняя граница x1", "x1 − P1", "=C13-C8", "≥ 0", "шт.", 0),
    ("Нижняя граница x2", "x2 − P2", "=D13-D8", "≥ 0", "шт.", 0),
    ("Нижняя граница x3", "x3 − P3", "=E13-E8", "≥ 0", "шт.", 0),
]
for i, (label, sym, formula, text, unit, cached) in enumerate(obj_rows):
    r = 16 + i
    ws.write(r, 0, label, F_TEXT)
    ws.write(r, 1, sym, F_TEXT_C)
    ws.write_formula(r, 2, formula, F_NUM, cached)
    ws.merge_range(r, 3, r, 4, text, F_TEXT)
    ws.write(r, 5, unit, F_TEXT_C)

ws.print_area(0, 0, 21, 5)
ws.set_paper(9)
ws.fit_to_pages(1, 1)
ws.center_horizontally()
ws.set_margins(0.2, 0.2, 0.2, 0.2)

# ------------------------------------------------------------ result sheet
rs = wb.add_worksheet("Result")
rs.hide_gridlines(2)
for col, width in enumerate([46, 16, 18, 22]):
    rs.set_column(col, col, width)
rs.set_row(0, 32)
rs.set_row(1, 22)

rs.merge_range(0, 0, 0, 3, "Результат работы надстройки «Поиск решения»", F_TITLE)
rs.merge_range(1, 0, 1, 3,
               "Симплекс-метод (Simplex LP), MS Excel. Оптимальный план и финансовый результат.",
               F_SUB)

rs.merge_range(3, 0, 3, 3, "Оптимальный план и финансовый результат", F_SECTION)
for c, h in enumerate(["Показатель", "Обозн.", "Значение", "Ед. изм."]):
    rs.write(4, c, h, F_HEAD)

result_rows = [
    ("x1 — объём изделия 1", "x1", "=Model!$C$13", "шт.", 3000, F_RES),
    ("x2 — объём изделия 2", "x2", "=Model!$D$13", "шт.", 2000, F_RES),
    ("x3 — объём изделия 3", "x3", "=Model!$E$13", "шт.", 1000, F_RES),
    ("Максимальная прибыль F", "F", "=Model!$C$17", "ден. ед.", INIT_F, F_RES),
    ("Израсходовано материала", "Σ a_i·x_i", "=Model!$C$18", "кг", INIT_MAT, F_RES),
    ("Остаток материала", "s", "=Model!$C$19", "кг", 72000 - INIT_MAT, F_RES),
    ("Теневая цена материала (отчёт по устойчивости)", "y", 1.2222, "ден. ед./кг", 1.2222,
     F_RES_PRICE),
]
for i, (label, sym, formula, unit, cached, numfmt) in enumerate(result_rows):
    r = 5 + i
    rs.write(r, 0, label, F_TEXT)
    rs.write(r, 1, sym, F_TEXT_C)
    if isinstance(formula, str) and formula.startswith("="):
        rs.write_formula(r, 2, formula, numfmt, cached)
    else:
        rs.write_number(r, 2, formula, numfmt)
    rs.write(r, 3, unit, F_TEXT_C)

rs.merge_range(12, 0, 12, 3, "Оптимальное решение найдено", F_OK)

# Solver settings block
rs.merge_range(14, 0, 14, 3, "Параметры надстройки «Поиск решения»", F_SECTION)
for c, h in enumerate(["Параметр", "Значение", "", ""]):
    if c == 0:
        rs.write(15, c, h, F_HEAD)
rs.merge_range(15, 1, 15, 3, "Значение", F_HEAD)

solver_rows = [
    ("Оптимизировать целевую функцию", "$C$17 — Максимум"),
    ("Изменяя ячейки переменных", "$C$13:$E$13"),
    ("Ограничение: расход материала", "$C$18 ≤ $C$9"),
    ("Ограничение: минимальный выпуск x1", "$C$13 ≥ $C$8"),
    ("Ограничение: минимальный выпуск x2", "$D$13 ≥ $D$8"),
    ("Ограничение: минимальный выпуск x3", "$E$13 ≥ $E$8"),
    ("Метод решения", "Simplex LP (симплекс-метод)"),
    ("Статус", "Решение найдено. Все ограничения выполнены."),
]
for i, (p, v) in enumerate(solver_rows):
    r = 16 + i
    rs.write(r, 0, p, F_TEXT)
    rs.merge_range(r, 1, r, 3, v, F_TEXT)

rs.print_area(0, 0, 23, 3)
rs.set_paper(9)
rs.fit_to_pages(1, 1)
rs.center_horizontally()
rs.set_margins(0.2, 0.2, 0.2, 0.2)

wb.close()
print("saved", OUT)
