"""
Решение фиксированной ЛП-задачи двумя методами:
1) симплекс-метод (собственная реализация табличного симплекса);
2) метод внутренних точек (SciPy linprog, HiGHS-IPM).
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from scipy.optimize import linprog

from .schemas import (
    BaseSolution,
    IterationStep,
    MethodSolution,
    N_PRODUCTS,
    SolveRequest,
)

BINDING_TOL = 1e-6
SIMPLEX_TOL = 1e-9
MAX_SIMPLEX_ITERS = 1000
MAX_IPM_ITERS = 100
IPM_TOL = 1e-8

VAR_NAMES = {0: "y1 (x1)", 1: "y2 (x2)", 2: "y3 (x3)", 3: "s (slack)"}

SolverMethod = Literal["simplex", "interior_point"]

METHOD_LABELS = {
    "simplex": "Симплекс-метод",
    "interior_point": "Метод внутренних точек (HiGHS-IPM)",
}


def _iteration_step(
    iteration: int,
    label: str,
    y: np.ndarray,
    c: list[float] | np.ndarray,
    a: list[float] | np.ndarray,
    P: list[float] | np.ndarray,
    M: float,
    description: str,
    *,
    entering: str | None = None,
    leaving: str | None = None,
    pivot: float | None = None,
    mu: float | None = None,
    duality_gap: float | None = None,
) -> IterationStep:
    """Упаковывает состояние алгоритма на одной итерации в схему ответа."""
    x = np.asarray(y, dtype=float) + np.asarray(P, dtype=float)
    profit = float(np.dot(c, x))
    used = float(np.dot(a, x))
    return IterationStep(
        iteration=iteration,
        label=label,
        entering=entering,
        leaving=leaving,
        pivot=pivot,
        mu=mu,
        duality_gap=duality_gap,
        plan=[float(v) for v in x],
        profit=profit,
        material_used=used,
        material_slack=float(M - used),
        description=description,
    )


def min_material_for_program(a: list[float], p: list[float]) -> float:
    """Минимальный расход материала для выполнения программы P."""
    return float(sum(ai * pi for ai, pi in zip(a, p)))


def _solve_simplex(
    c: list[float],
    a: list[float],
    M: float,
    P: list[float],
) -> tuple[str, np.ndarray | None, float | None, list[IterationStep]]:
    """
    Табличный симплекс-метод для max c·x при a·x <= M, x >= P.

    Замена y_i = x_i - P_i >= 0 приводит к задаче:
      max c·y + const
      a·y + s = S,  y >= 0, s >= 0,
    где S = M - a·P.
    """
    S = float(M - sum(ai * pi for ai, pi in zip(a, P)))
    if S < -BINDING_TOL:
        return "infeasible", None, None, []
    if S < 0:
        S = 0.0

    # Переменные: y1, y2, y3, s  (n=4). Базис изначально — s.
    n_y = N_PRODUCTS
    n_vars = n_y + 1  # + slack
    c_y = np.array(c, dtype=float)
    a_y = np.array(a, dtype=float)

    # Таблица: строки ограничений + строка целевой (max → храним -z для удобства pivot)
    # Столбцы: y1,y2,y3,s | RHS
    # Уравнение: a1 y1 + a2 y2 + a3 y3 + s = S
    tableau = np.zeros((2, n_vars + 1), dtype=float)
    tableau[0, :n_y] = a_y
    tableau[0, n_y] = 1.0  # slack
    tableau[0, -1] = S
    # Целевая строка для max: z - c·y = 0  → в таблице коэффициенты -c (правило ввода max)
    tableau[1, :n_y] = -c_y
    tableau[1, n_y] = 0.0
    tableau[1, -1] = 0.0

    basic = [n_y]  # базисная переменная строки 0 — slack
    iterations = [
        _iteration_step(
            0,
            "Начальная таблица",
            np.zeros(n_y),
            c_y,
            a_y,
            P,
            M,
            "Базис: slack s; план совпадает с минимальной программой P.",
        )
    ]

    for _ in range(MAX_SIMPLEX_ITERS):
        # Входящая: самый отрицательный коэффициент в z-строке (max)
        obj_row = tableau[1, :-1]
        entering = int(np.argmin(obj_row))
        if obj_row[entering] >= -SIMPLEX_TOL:
            break  # оптимум

        col = tableau[:-1, entering]
        rhs = tableau[:-1, -1]
        ratios = []
        for i in range(len(col)):
            if col[i] > SIMPLEX_TOL:
                ratios.append(rhs[i] / col[i])
            else:
                ratios.append(np.inf)
        leaving_row = int(np.argmin(ratios))
        if not np.isfinite(ratios[leaving_row]):
            return "unbounded", None, None, iterations

        entering_name = VAR_NAMES.get(entering, f"y{entering + 1}")
        leaving_name = VAR_NAMES.get(basic[leaving_row], f"y{basic[leaving_row] + 1}")
        pivot = float(tableau[leaving_row, entering])
        tableau[leaving_row, :] /= pivot
        for i in range(tableau.shape[0]):
            if i == leaving_row:
                continue
            tableau[i, :] -= tableau[i, entering] * tableau[leaving_row, :]

        basic[leaving_row] = entering
        y_now = np.zeros(n_y)
        for row_idx, var_idx in enumerate(basic):
            if var_idx < n_y:
                y_now[var_idx] = max(0.0, float(tableau[row_idx, -1]))
        step_no = len(iterations)
        iterations.append(
            _iteration_step(
                step_no,
                f"Пивот {step_no}",
                y_now,
                c_y,
                a_y,
                P,
                M,
                f"Вводим {entering_name}, выводим {leaving_name}; ведущий элемент {pivot:.6g}.",
                entering=entering_name,
                leaving=leaving_name,
                pivot=pivot,
            )
        )
    else:
        return "error", None, None, iterations

    y = np.zeros(n_y, dtype=float)
    for row_idx, var_idx in enumerate(basic):
        if var_idx < n_y:
            y[var_idx] = max(0.0, float(tableau[row_idx, -1]))

    x = y + np.array(P, dtype=float)
    profit = float(np.dot(c, x))
    return "optimal", x, profit, iterations


def _interior_point_iterations(
    c: list[float],
    a: list[float],
    S: float,
    P: list[float],
    M: float,
) -> list[IterationStep]:
    """
    Журнал итераций primal-dual метода внутренних точек.

    Итоговый ответ всё равно берётся из SciPy HiGHS-IPM, а этот расчёт
    используется только для наглядного показа промежуточных состояний:
    μ, двойственного разрыва, невязок и текущего плана.
    Решается задача max c·y при a·y + s = S, y, s >= 0 (y = x − P).
    """
    c_arr = np.asarray(c, dtype=float)
    a_arr = np.asarray(a, dtype=float)
    P_arr = np.asarray(P, dtype=float)
    n = len(c_arr)
    if S <= SIMPLEX_TOL:
        return []

    def record(k: int, label: str, y, s, lam, z, note: str) -> IterationStep:
        gap = float(np.dot(y, z) + s * lam)
        mu = gap / (n + 1)
        rp = float(np.dot(a_arr, y) + s - S)
        rd = a_arr * lam - z - c_arr
        residual = max(abs(rp), float(np.max(np.abs(rd))))
        return _iteration_step(
            k,
            label,
            y,
            c_arr,
            a_arr,
            P_arr,
            M,
            f"{note}; μ={mu:.3e}, разрыв={gap:.3e}, невязка={residual:.2e}",
            mu=mu,
            duality_gap=gap,
        )

    def fraction(v, dv) -> float:
        mask = dv < 0
        if not np.any(mask):
            return 1.0
        return min(1.0, 0.99 * float(np.min(-v[mask] / dv[mask])))

    iterations: list[IterationStep] = []
    try:
        y = np.full(n, S / (2.0 * float(np.sum(a_arr))))
        s = float(S - np.dot(a_arr, y))
        lam = float(np.max(c_arr / a_arr)) + 1.0
        z = a_arr * lam - c_arr
        iterations.append(
            record(0, "Начальная точка", y, s, lam, z, "Строго внутренний старт")
        )

        for k in range(1, MAX_IPM_ITERS + 1):
            rp = float(np.dot(a_arr, y) + s - S)
            rd = a_arr * lam - z - c_arr
            gap = float(np.dot(y, z) + s * lam)
            mu = gap / (n + 1)
            if (
                gap < IPM_TOL
                and abs(rp) < IPM_TOL * max(1.0, abs(S))
                and float(np.max(np.abs(rd))) < IPM_TOL
            ):
                break

            # Ньютоновское направление для системы ККТ с параметром σ.
            sigma = 0.1
            rc_y = y * z - sigma * mu
            rc_s = s * lam - sigma * mu
            g = -rp + float(np.sum(a_arr * (rc_y + y * rd) / z))
            ada = float(np.sum(a_arr * a_arr * y / z))
            dlam = (-rc_s - lam * g) / (s + lam * ada)
            dz = a_arr * dlam + rd
            dy = (-rc_y - y * dz) / z
            ds = -rp - float(np.dot(a_arr, dy))

            alpha_p = min(
                fraction(y, dy),
                fraction(np.array([s]), np.array([ds])),
            )
            alpha_d = min(
                fraction(np.array([lam]), np.array([dlam])),
                fraction(z, dz),
            )
            if alpha_p <= 0 or alpha_d <= 0:
                break

            y = y + alpha_p * dy
            s = s + alpha_p * ds
            lam = lam + alpha_d * dlam
            z = z + alpha_d * dz
            iterations.append(
                record(
                    k,
                    f"Итерация {k}",
                    y,
                    s,
                    lam,
                    z,
                    f"Шаг {k}: ньютоновское направление при σ = 0,1",
                )
            )
    except (FloatingPointError, ValueError, ZeroDivisionError):
        # Журнал нужен только для отображения — на итоговый ответ не влияем.
        pass
    return iterations


def _solve_interior_point(
    c: list[float],
    a: list[float],
    M: float,
    P: list[float],
) -> tuple[str, np.ndarray | None, float | None, list[IterationStep]]:
    """Метод внутренних точек через SciPy HiGHS-IPM."""
    S = float(M - sum(ai * pi for ai, pi in zip(a, P)))
    if S < -BINDING_TOL:
        return "infeasible", None, None, []
    iterations = _interior_point_iterations(c, a, S, P, M)

    c_obj = -np.array(c, dtype=float)
    A_ub = np.array([a], dtype=float)
    b_ub = np.array([M], dtype=float)
    bounds = [(float(P[i]), None) for i in range(N_PRODUCTS)]

    res = linprog(
        c_obj,
        A_ub=A_ub,
        b_ub=b_ub,
        bounds=bounds,
        method="highs-ipm",
    )

    if res.status == 0:
        x = np.asarray(res.x, dtype=float)
        profit = float(np.dot(c, x))
        return "optimal", x, profit, iterations
    if res.status == 2:
        return "infeasible", None, None, iterations
    if res.status == 3:
        return "unbounded", None, None, iterations
    return "error", None, None, iterations


def _solve_lp(
    c: list[float],
    a: list[float],
    M: float,
    P: list[float],
    method: SolverMethod = "simplex",
) -> tuple[str, np.ndarray | None, float | None, list[IterationStep]]:
    if method == "simplex":
        return _solve_simplex(c, a, M, P)
    return _solve_interior_point(c, a, M, P)


def _binding_constraints(
    x: np.ndarray,
    a: list[float],
    M: float,
    P: list[float],
) -> list[str]:
    binding: list[str] = []
    used = float(np.dot(a, x))
    if abs(used - M) <= BINDING_TOL * max(1.0, abs(M)):
        binding.append("material")
    for i in range(N_PRODUCTS):
        if abs(x[i] - P[i]) <= BINDING_TOL * max(1.0, abs(P[i])):
            binding.append(f"min_x{i + 1}")
    return binding


def _shadow_price_material(
    c: list[float],
    a: list[float],
    M: float,
    P: list[float],
    base_profit: float,
    method: SolverMethod = "simplex",
) -> float:
    status_plus, _, profit_plus, _ = _solve_lp(c, a, M + 1.0, P, method=method)
    if status_plus != "optimal" or profit_plus is None:
        return 0.0
    delta = (profit_plus - base_profit) / 1.0
    return float(max(0.0, delta))


def _pack_solution(
    status: str,
    x: np.ndarray | None,
    profit: float | None,
    c: list[float],
    a: list[float],
    M: float,
    P: list[float],
    min_needed: float,
    method: SolverMethod,
    iterations: list[IterationStep],
) -> BaseSolution:
    label = METHOD_LABELS[method]

    if status == "infeasible":
        return BaseSolution(
            status="infeasible",
            method=method,
            method_label=label,
            message=(
                f"Решение несовместно ({label}): минимальная программа требует "
                f"{min_needed:.6f} кг материала, а лимит M = {M:.6f} кг. "
                f"Необходимо не менее {min_needed:.6f} кг."
            ),
            min_material_required=min_needed,
            iterations=iterations,
        )

    if status == "unbounded":
        return BaseSolution(
            status="unbounded",
            method=method,
            method_label=label,
            message=(
                f"Целевая функция неограничена ({label}). При положительных a_i "
                "и конечном M это практически не возникает."
            ),
            min_material_required=min_needed,
            iterations=iterations,
        )

    if status != "optimal" or x is None or profit is None:
        return BaseSolution(
            status="error",
            method=method,
            method_label=label,
            message=f"Не удалось решить задачу методом «{label}».",
            min_material_required=min_needed,
            iterations=iterations,
        )

    used = float(np.dot(a, x))
    slack = float(M - used)
    binding = _binding_constraints(x, a, M, P)
    shadow = (
        _shadow_price_material(c, a, M, P, profit, method=method)
        if "material" in binding
        else 0.0
    )

    return BaseSolution(
        status="optimal",
        method=method,
        method_label=label,
        plan=[float(xi) for xi in x],
        profit=float(profit),
        material_used=used,
        material_slack=slack,
        shadow_price_material=float(shadow),
        binding_constraints=binding,
        message=f"Найдено оптимальное решение ({label}).",
        min_material_required=min_needed,
        iterations=iterations,
    )


def solve_problem(
    req: SolveRequest,
    method: SolverMethod = "simplex",
) -> BaseSolution:
    """Расчёт одним методом (по умолчанию симплекс — для сценариев)."""
    c = list(req.prices)
    a = list(req.material_per_unit)
    M = float(req.material_limit)
    P = list(req.min_output)
    min_needed = min_material_for_program(a, P)

    if min_needed > M + BINDING_TOL:
        return BaseSolution(
            status="infeasible",
            method=method,
            method_label=METHOD_LABELS[method],
            message=(
                f"Решение несовместно: минимальная программа требует "
                f"{min_needed:.6f} кг материала, а лимит M = {M:.6f} кг. "
                f"Необходимо не менее {min_needed:.6f} кг."
            ),
            min_material_required=min_needed,
        )

    status, x, profit, iterations = _solve_lp(c, a, M, P, method=method)
    return _pack_solution(
        status, x, profit, c, a, M, P, min_needed, method, iterations
    )


def solve_both_methods(req: SolveRequest) -> tuple[BaseSolution, MethodSolution]:
    """
    Решает задачу двумя методами.
    base — результат симплекс-метода (основной для сценариев);
    methods — оба результата для сравнения.
    """
    simplex = solve_problem(req, method="simplex")
    interior = solve_problem(req, method="interior_point")

    agree = False
    if (
        simplex.status == "optimal"
        and interior.status == "optimal"
        and simplex.plan is not None
        and interior.plan is not None
        and simplex.profit is not None
        and interior.profit is not None
    ):
        agree = (
            abs(simplex.profit - interior.profit) <= 1e-3
            and all(
                abs(simplex.plan[i] - interior.plan[i]) <= 1e-2
                for i in range(N_PRODUCTS)
            )
        )
    elif simplex.status == interior.status and simplex.status != "optimal":
        agree = True

    methods = MethodSolution(
        simplex=simplex,
        interior_point=interior,
        agree=agree,
        note=(
            "Задача решена двумя методами: симплекс-метод и метод внутренних точек. "
            "Сценарии пересчитываются симплекс-методом."
        ),
    )
    return simplex, methods


def build_formula(req: SolveRequest) -> dict:
    """Текстовое представление фиксированной модели с подставленными числами."""
    c, a, M, P = req.prices, req.material_per_unit, req.material_limit, req.min_output
    return {
        "objective": f"max F = {c[0]}·x1 + {c[1]}·x2 + {c[2]}·x3",
        "material_constraint": f"{a[0]}·x1 + {a[1]}·x2 + {a[2]}·x3 ≤ {M}",
        "min_output": [f"x1 ≥ {P[0]}", f"x2 ≥ {P[1]}", f"x3 ≥ {P[2]}"],
        "nonnegativity": "x1, x2, x3 ≥ 0",
        "note": (
            "Прибыль с единицы изделия равна оптовой цене (себестоимость в условии отсутствует). "
            "Скелет задачи фиксирован: 3 изделия, 1 материал."
        ),
        "methods": [
            METHOD_LABELS["simplex"],
            METHOD_LABELS["interior_point"],
        ],
        "n_variables": N_PRODUCTS,
        "n_material_constraints": 1,
    }
