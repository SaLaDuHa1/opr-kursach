"""Автотесты backend: база, сценарий (в), несовместность, фиксированный скелет."""

from __future__ import annotations

import pytest

from app.schemas import N_PRODUCTS, SolveRequest
from app.solver import (
    build_formula,
    min_material_for_program,
    solve_both_methods,
    solve_problem,
)
from app.scenarios import solve_with_scenarios


def _default_req(**overrides) -> SolveRequest:
    data = dict(
        prices=[8.0, 11.0, 9.0],
        material_per_unit=[7.0, 9.0, 12.0],
        material_limit=72000.0,
        min_output=[3000.0, 2000.0, 1000.0],
    )
    data.update(overrides)
    return SolveRequest(**data)


def test_base_solution():
    """База: x=[3000, 4333.33..., 1000], profit≈80666.67, shadow≈11/9."""
    req = _default_req()
    sol = solve_problem(req)

    assert sol.status == "optimal"
    assert sol.plan is not None
    assert sol.plan[0] == pytest.approx(3000.0, rel=1e-6, abs=1e-4)
    assert sol.plan[1] == pytest.approx(4333.333333, rel=1e-6, abs=1e-3)
    assert sol.plan[2] == pytest.approx(1000.0, rel=1e-6, abs=1e-4)
    assert sol.profit == pytest.approx(80666.666667, rel=1e-6, abs=1e-2)
    assert sol.material_used == pytest.approx(72000.0, rel=1e-6, abs=1e-2)
    assert sol.material_slack == pytest.approx(0.0, abs=1e-2)
    assert sol.shadow_price_material == pytest.approx(11 / 9, rel=1e-4, abs=1e-4)
    assert "material" in sol.binding_constraints
    assert "min_x1" in sol.binding_constraints
    assert "min_x3" in sol.binding_constraints


def test_scenario_c_material_plus_10():
    """Сценарий (в): M=79200 → x2≈5133.33, profit≈89466.67, shadow≈11/9."""
    req = _default_req(material_limit=79200.0)
    sol = solve_problem(req)

    assert sol.status == "optimal"
    assert sol.plan is not None
    assert sol.plan[0] == pytest.approx(3000.0, rel=1e-6, abs=1e-4)
    assert sol.plan[1] == pytest.approx(5133.333333, rel=1e-6, abs=1e-3)
    assert sol.plan[2] == pytest.approx(1000.0, rel=1e-6, abs=1e-4)
    assert sol.profit == pytest.approx(89466.666667, rel=1e-6, abs=1e-2)
    assert sol.shadow_price_material == pytest.approx(11 / 9, rel=1e-4, abs=1e-4)

    # Через сценарии от базы M=72000
    base_req = _default_req()
    base, _methods, scenarios = solve_with_scenarios(base_req)
    assert base.status == "optimal"
    assert scenarios.c.status == "optimal"
    assert scenarios.c.plan is not None
    assert scenarios.c.plan[1] == pytest.approx(5133.333333, rel=1e-6, abs=1e-3)
    assert scenarios.c.profit == pytest.approx(89466.666667, rel=1e-6, abs=1e-2)
    assert scenarios.c.shadow_price_at_new_M == pytest.approx(
        11 / 9, rel=1e-4, abs=1e-4
    )
    assert scenarios.c.material_limit_used == pytest.approx(79200.0)


def test_infeasible_when_M_too_small():
    """Несовместность: M меньше sum(a_i * P_i)."""
    a = [7.0, 9.0, 12.0]
    P = [3000.0, 2000.0, 1000.0]
    needed = min_material_for_program(a, P)
    assert needed == pytest.approx(51000.0)

    req = _default_req(material_limit=needed - 1.0)
    sol = solve_problem(req)

    assert sol.status == "infeasible"
    assert sol.min_material_required == pytest.approx(needed)
    assert sol.message is not None
    assert "несовмест" in sol.message.lower() or "Несовмест" in sol.message
    assert sol.plan is None


def test_skeleton_fixed_three_vars_one_material():
    """Скелет не меняется: всегда 3 переменные и одно ограничение по материалу."""
    req = _default_req(prices=[1.0, 2.0, 3.0], material_limit=100000.0)
    formula = build_formula(req)
    assert formula["n_variables"] == N_PRODUCTS == 3
    assert formula["n_material_constraints"] == 1

    with pytest.raises(Exception):
        SolveRequest(
            prices=[8.0, 11.0],  # только 2
            material_per_unit=[7.0, 9.0, 12.0],
            material_limit=72000.0,
            min_output=[3000.0, 2000.0, 1000.0],
        )

    with pytest.raises(Exception):
        SolveRequest(
            prices=[8.0, 11.0, 9.0, 5.0],  # 4 изделия
            material_per_unit=[7.0, 9.0, 12.0, 1.0],
            material_limit=72000.0,
            min_output=[3000.0, 2000.0, 1000.0, 0.0],
        )

    sol = solve_problem(req)
    assert sol.status == "optimal"
    assert sol.plan is not None
    assert len(sol.plan) == 3


def test_validation_a_must_be_positive():
    with pytest.raises(Exception):
        SolveRequest(
            prices=[8.0, 11.0, 9.0],
            material_per_unit=[7.0, 0.0, 12.0],
            material_limit=72000.0,
            min_output=[3000.0, 2000.0, 1000.0],
        )


def test_both_methods_agree_on_base():
    """Симплекс и метод внутренних точек дают согласованное решение."""
    req = _default_req()
    simplex, methods = solve_both_methods(req)
    assert simplex.status == "optimal"
    assert methods.simplex.status == "optimal"
    assert methods.interior_point.status == "optimal"
    assert methods.agree is True
    assert methods.simplex.plan is not None
    assert methods.interior_point.plan is not None
    assert methods.simplex.plan[1] == pytest.approx(4333.333333, rel=1e-5, abs=1e-2)
    assert methods.interior_point.plan[1] == pytest.approx(
        4333.333333, rel=1e-5, abs=1e-2
    )
    assert "Симплекс" in (methods.simplex.method_label or "")
    assert "внутренних точек" in (methods.interior_point.method_label or "")


def test_interior_point_alone():
    sol = solve_problem(_default_req(), method="interior_point")
    assert sol.status == "optimal"
    assert sol.profit == pytest.approx(80666.666667, rel=1e-5, abs=1e-1)
