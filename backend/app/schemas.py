"""Pydantic-схемы входных данных и ответов API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


N_PRODUCTS = 3

DEFAULT_PRICES = [8.0, 11.0, 9.0]
DEFAULT_MATERIAL_PER_UNIT = [7.0, 9.0, 12.0]
DEFAULT_MATERIAL_LIMIT = 72000.0
DEFAULT_MIN_OUTPUT = [3000.0, 2000.0, 1000.0]


class SolveRequest(BaseModel):
    """Входные данные задачи (скелет фиксирован: 3 изделия, 1 материал)."""

    prices: list[float] = Field(
        ...,
        min_length=N_PRODUCTS,
        max_length=N_PRODUCTS,
        description="Прибыль с единицы изделия (равна оптовой цене, себестоимость не задана): c1, c2, c3",
    )
    material_per_unit: list[float] = Field(
        ...,
        min_length=N_PRODUCTS,
        max_length=N_PRODUCTS,
        description="Расход материала на единицу: a1, a2, a3",
    )
    material_limit: float = Field(..., ge=0, description="Месячный лимит материала M")
    min_output: list[float] = Field(
        ...,
        min_length=N_PRODUCTS,
        max_length=N_PRODUCTS,
        description="Минимальная программа выпуска: P1, P2, P3",
    )

    @field_validator("prices")
    @classmethod
    def validate_prices(cls, v: list[float]) -> list[float]:
        if len(v) != N_PRODUCTS:
            raise ValueError(f"Ожидается ровно {N_PRODUCTS} цены")
        for i, c in enumerate(v, start=1):
            if c < 0:
                raise ValueError(f"c{i} должна быть неотрицательной")
        return v

    @field_validator("material_per_unit")
    @classmethod
    def validate_material_per_unit(cls, v: list[float]) -> list[float]:
        if len(v) != N_PRODUCTS:
            raise ValueError(f"Ожидается ровно {N_PRODUCTS} нормы расхода")
        for i, a in enumerate(v, start=1):
            if a <= 0:
                raise ValueError(f"a{i} должна быть строго положительной (a_i > 0)")
        return v

    @field_validator("min_output")
    @classmethod
    def validate_min_output(cls, v: list[float]) -> list[float]:
        if len(v) != N_PRODUCTS:
            raise ValueError(f"Ожидается ровно {N_PRODUCTS} значения программы")
        for i, p in enumerate(v, start=1):
            if p < 0:
                raise ValueError(f"P{i} должна быть неотрицательной")
        return v

    @model_validator(mode="after")
    def check_skeleton(self) -> SolveRequest:
        if (
            len(self.prices) != N_PRODUCTS
            or len(self.material_per_unit) != N_PRODUCTS
            or len(self.min_output) != N_PRODUCTS
        ):
            raise ValueError(
                "Скелет задачи фиксирован: ровно 3 изделия и один вид материала"
            )
        return self


class DefaultsResponse(BaseModel):
    prices: list[float]
    material_per_unit: list[float]
    material_limit: float
    min_output: list[float]
    note: str = (
        "Прибыль с единицы изделия равна оптовой цене (себестоимость в условии отсутствует). "
        "Скелет: 3 изделия, 1 материал, max прибыли."
    )


SolutionStatus = Literal["optimal", "infeasible", "unbounded", "error"]
SolverMethodName = Literal["simplex", "interior_point"]


class IterationStep(BaseModel):
    """Одно состояние алгоритма на одной итерации."""

    iteration: int
    label: str
    # Симплекс-метод: вводимая/выводимая переменная и ведущий элемент.
    entering: str | None = None
    leaving: str | None = None
    pivot: float | None = None
    # Метод внутренних точек: параметр барьера и двойственный разрыв.
    mu: float | None = None
    duality_gap: float | None = None
    plan: list[float] = Field(default_factory=list)
    profit: float | None = None
    material_used: float | None = None
    material_slack: float | None = None
    description: str = ""


class BaseSolution(BaseModel):
    status: SolutionStatus
    method: SolverMethodName | None = None
    method_label: str | None = None
    plan: list[float] | None = None
    profit: float | None = None
    material_used: float | None = None
    material_slack: float | None = None
    shadow_price_material: float | None = None
    binding_constraints: list[str] = Field(default_factory=list)
    message: str | None = None
    min_material_required: float | None = None
    iterations: list[IterationStep] = Field(default_factory=list)


class MethodSolution(BaseModel):
    simplex: BaseSolution
    interior_point: BaseSolution
    agree: bool
    note: str


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str
    message: str = "Вход выполнен"


class ScenarioResult(BaseModel):
    id: str
    description: str
    status: SolutionStatus
    plan: list[float] | None = None
    profit: float | None = None
    material_used: float | None = None
    material_slack: float | None = None
    shadow_price_material: float | None = None
    binding_constraints: list[str] = Field(default_factory=list)
    profit_delta: float | None = None
    message: str | None = None
    min_material_required: float | None = None
    # Для сценария (в) — явная теневая цена при M'
    shadow_price_at_new_M: float | None = None
    material_limit_used: float | None = None


class ScenariosBundle(BaseModel):
    a: list[ScenarioResult]
    b: list[ScenarioResult]
    c: ScenarioResult


class SolveResponse(BaseModel):
    base: BaseSolution
    methods: MethodSolution
    scenarios: ScenariosBundle
    input: SolveRequest
    formula: dict


class HistoryItem(BaseModel):
    id: int
    created_at: datetime
    prices: list[float]
    material_per_unit: list[float]
    material_limit: float
    min_output: list[float]
    status: str
    profit: float | None


class HistoryDetail(BaseModel):
    id: int
    created_at: datetime
    input: SolveRequest
    result: SolveResponse
