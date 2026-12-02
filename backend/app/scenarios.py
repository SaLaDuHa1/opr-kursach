"""Сценарии чувствительности — все пересчитываются solver'ом."""

from __future__ import annotations

from .schemas import (
    BaseSolution,
    MethodSolution,
    ScenarioResult,
    ScenariosBundle,
    SolveRequest,
)
from .solver import solve_both_methods, solve_problem


def _with_overrides(
    base: SolveRequest,
    *,
    prices: list[float] | None = None,
    material_per_unit: list[float] | None = None,
    material_limit: float | None = None,
    min_output: list[float] | None = None,
) -> SolveRequest:
    return SolveRequest(
        prices=prices if prices is not None else list(base.prices),
        material_per_unit=(
            material_per_unit
            if material_per_unit is not None
            else list(base.material_per_unit)
        ),
        material_limit=(
            material_limit if material_limit is not None else base.material_limit
        ),
        min_output=min_output if min_output is not None else list(base.min_output),
    )


def _to_scenario(
    sid: str,
    description: str,
    sol: BaseSolution,
    base_profit: float | None,
    *,
    material_limit_used: float | None = None,
    include_shadow_at_new_m: bool = False,
) -> ScenarioResult:
    profit_delta = None
    if sol.status == "optimal" and sol.profit is not None and base_profit is not None:
        profit_delta = sol.profit - base_profit

    return ScenarioResult(
        id=sid,
        description=description,
        status=sol.status,
        plan=sol.plan,
        profit=sol.profit,
        material_used=sol.material_used,
        material_slack=sol.material_slack,
        shadow_price_material=sol.shadow_price_material,
        binding_constraints=sol.binding_constraints,
        profit_delta=profit_delta,
        message=sol.message,
        min_material_required=sol.min_material_required,
        shadow_price_at_new_M=(
            sol.shadow_price_material if include_shadow_at_new_m else None
        ),
        material_limit_used=material_limit_used,
    )


def run_scenarios(req: SolveRequest, base: BaseSolution) -> ScenariosBundle:
    """Запускает все сценарии a, b, c относительно базового решения."""
    base_profit = base.profit if base.status == "optimal" else None

    # --- Сценарии (а): ±10% к программе ---
    scenarios_a: list[ScenarioResult] = []
    for i in range(3):
        for factor, label in ((1.1, "+10%"), (0.9, "−10%")):
            new_p = list(req.min_output)
            new_p[i] = req.min_output[i] * factor
            sid = f"a_P{i + 1}_{'up' if factor > 1 else 'down'}"
            desc = (
                f"Программа изделия {i + 1}: P{i + 1} {label} "
                f"({req.min_output[i]} → {new_p[i]})"
            )
            sol = solve_problem(_with_overrides(req, min_output=new_p))
            scenarios_a.append(_to_scenario(sid, desc, sol, base_profit))

    for factor, label, tag in ((1.1, "+10%", "all_up"), (0.9, "−10%", "all_down")):
        new_p = [p * factor for p in req.min_output]
        sid = f"a_P_{tag}"
        desc = f"Все программы одновременно {label}: P = {new_p}"
        sol = solve_problem(_with_overrides(req, min_output=new_p))
        scenarios_a.append(_to_scenario(sid, desc, sol, base_profit))

    # --- Сценарии (б): ±10% к ценам ---
    scenarios_b: list[ScenarioResult] = []
    for i in range(3):
        for factor, label in ((1.1, "+10%"), (0.9, "−10%")):
            new_c = list(req.prices)
            new_c[i] = req.prices[i] * factor
            sid = f"b_c{i + 1}_{'up' if factor > 1 else 'down'}"
            desc = (
                f"Прибыль с единицы изделия {i + 1}: c{i + 1} {label} "
                f"({req.prices[i]} → {new_c[i]})"
            )
            sol = solve_problem(_with_overrides(req, prices=new_c))
            scenarios_b.append(_to_scenario(sid, desc, sol, base_profit))

    for factor, label, tag in ((1.1, "+10%", "all_up"), (0.9, "−10%", "all_down")):
        new_c = [ci * factor for ci in req.prices]
        sid = f"b_c_{tag}"
        desc = f"Прибыль с единицы всех изделий одновременно {label}: c = {new_c}"
        sol = solve_problem(_with_overrides(req, prices=new_c))
        scenarios_b.append(_to_scenario(sid, desc, sol, base_profit))

    # --- Сценарий (в): M' = M * 1.1 ---
    M_new = req.material_limit * 1.1
    sol_c = solve_problem(_with_overrides(req, material_limit=M_new))
    scenario_c = _to_scenario(
        "c_M_up",
        f"Месячный лимит материала +10%: M' = {req.material_limit} × 1.1 = {M_new}",
        sol_c,
        base_profit,
        material_limit_used=M_new,
        include_shadow_at_new_m=True,
    )

    return ScenariosBundle(a=scenarios_a, b=scenarios_b, c=scenario_c)


def solve_with_scenarios(
    req: SolveRequest,
) -> tuple[BaseSolution, MethodSolution, ScenariosBundle]:
    base, methods = solve_both_methods(req)
    # Сценарии пересчитываются симплекс-методом
    scenarios = run_scenarios(req, base)
    return base, methods, scenarios
