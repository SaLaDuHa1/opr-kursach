"""FastAPI-приложение: API расчёта ЛП-задачи для одного пользователя."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .auth import (
    AUTH_USERNAME,
    issue_token,
    require_user,
    revoke_token,
    verify_credentials,
)
from .db import get_db, init_db
from .models import CalculationHistory
from .scenarios import solve_with_scenarios
from .schemas import (
    DEFAULT_MATERIAL_LIMIT,
    DEFAULT_MATERIAL_PER_UNIT,
    DEFAULT_MIN_OUTPUT,
    DEFAULT_PRICES,
    DefaultsResponse,
    HistoryDetail,
    HistoryItem,
    LoginRequest,
    LoginResponse,
    SolveRequest,
    SolveResponse,
)
from .solver import build_formula

app = FastAPI(
    title="ОПР — оптимизация производственной программы",
    description=(
        "Клиент-серверное приложение для фиксированной ЛП-задачи: "
        "3 изделия, 1 материал, max прибыли. "
        "Методы: симплекс-метод и метод внутренних точек."
    ),
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.post("/api/login", response_model=LoginResponse)
def login(body: LoginRequest) -> LoginResponse:
    if not verify_credentials(body.username, body.password):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = issue_token()
    return LoginResponse(token=token, username=AUTH_USERNAME)


@app.post("/api/logout")
def logout(token: Annotated[str, Depends(require_user)]) -> dict:
    revoke_token(token)
    return {"ok": True, "message": "Выход выполнен"}


@app.get("/api/me")
def me(token: Annotated[str, Depends(require_user)]) -> dict:
    return {"username": AUTH_USERNAME, "authenticated": True}


@app.get("/api/defaults", response_model=DefaultsResponse)
def get_defaults() -> DefaultsResponse:
    return DefaultsResponse(
        prices=list(DEFAULT_PRICES),
        material_per_unit=list(DEFAULT_MATERIAL_PER_UNIT),
        material_limit=DEFAULT_MATERIAL_LIMIT,
        min_output=list(DEFAULT_MIN_OUTPUT),
    )


@app.post("/api/solve", response_model=SolveResponse)
def solve(req: SolveRequest, db: Session = Depends(get_db)) -> SolveResponse:
    base, methods, scenarios = solve_with_scenarios(req)
    formula = build_formula(req)
    response = SolveResponse(
        base=base,
        methods=methods,
        scenarios=scenarios,
        input=req,
        formula=formula,
    )

    row = CalculationHistory(
        created_at=datetime.now(timezone.utc),
        prices_json=json.dumps(req.prices),
        material_per_unit_json=json.dumps(req.material_per_unit),
        material_limit=req.material_limit,
        min_output_json=json.dumps(req.min_output),
        status=base.status,
        profit=base.profit,
        result_json=response.model_dump_json(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return response


@app.get("/api/history", response_model=list[HistoryItem])
def history_list(
    _: Annotated[str, Depends(require_user)],
    limit: int = 20,
    db: Session = Depends(get_db),
) -> list[HistoryItem]:
    limit = max(1, min(limit, 100))
    rows = (
        db.query(CalculationHistory)
        .order_by(CalculationHistory.created_at.desc())
        .limit(limit)
        .all()
    )
    items: list[HistoryItem] = []
    for r in rows:
        items.append(
            HistoryItem(
                id=r.id,
                created_at=r.created_at,
                prices=json.loads(r.prices_json),
                material_per_unit=json.loads(r.material_per_unit_json),
                material_limit=r.material_limit,
                min_output=json.loads(r.min_output_json),
                status=r.status,
                profit=r.profit,
            )
        )
    return items


@app.get("/api/history/{item_id}", response_model=HistoryDetail)
def history_detail(
    item_id: int,
    _: Annotated[str, Depends(require_user)],
    db: Session = Depends(get_db),
) -> HistoryDetail:
    row = db.get(CalculationHistory, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Расчёт не найден")
    result = SolveResponse.model_validate_json(row.result_json)
    return HistoryDetail(
        id=row.id,
        created_at=row.created_at,
        input=result.input,
        result=result,
    )


def _csv_rows_from_result(result: SolveResponse) -> list[list[str]]:
    rows: list[list[str]] = []
    rows.append(
        [
            "scenario",
            "description",
            "status",
            "method",
            "x1",
            "x2",
            "x3",
            "profit",
            "material_used",
            "material_slack",
            "shadow_price_material",
            "profit_delta",
            "binding_constraints",
            "message",
        ]
    )

    def add_row(
        name: str,
        description: str,
        status: str,
        method: str | None,
        plan: list[float] | None,
        profit: float | None,
        used: float | None,
        slack: float | None,
        shadow: float | None,
        delta: float | None,
        binding: list[str],
        message: str | None,
    ) -> None:
        p = plan or [None, None, None]
        rows.append(
            [
                name,
                description,
                status,
                method or "",
                "" if p[0] is None else repr(p[0]),
                "" if p[1] is None else repr(p[1]),
                "" if p[2] is None else repr(p[2]),
                "" if profit is None else repr(profit),
                "" if used is None else repr(used),
                "" if slack is None else repr(slack),
                "" if shadow is None else repr(shadow),
                "" if delta is None else repr(delta),
                ";".join(binding),
                message or "",
            ]
        )

    for m_name, m_sol in (
        ("method_simplex", result.methods.simplex),
        ("method_interior_point", result.methods.interior_point),
    ):
        add_row(
            m_name,
            m_sol.method_label or m_name,
            m_sol.status,
            m_sol.method,
            m_sol.plan,
            m_sol.profit,
            m_sol.material_used,
            m_sol.material_slack,
            m_sol.shadow_price_material,
            0.0 if m_sol.status == "optimal" else None,
            m_sol.binding_constraints,
            m_sol.message,
        )

    b = result.base
    add_row(
        "base",
        "Базовый расчёт (симплекс)",
        b.status,
        b.method,
        b.plan,
        b.profit,
        b.material_used,
        b.material_slack,
        b.shadow_price_material,
        0.0 if b.status == "optimal" else None,
        b.binding_constraints,
        b.message,
    )

    for s in result.scenarios.a:
        add_row(
            s.id,
            s.description,
            s.status,
            "simplex",
            s.plan,
            s.profit,
            s.material_used,
            s.material_slack,
            s.shadow_price_material,
            s.profit_delta,
            s.binding_constraints,
            s.message,
        )
    for s in result.scenarios.b:
        add_row(
            s.id,
            s.description,
            s.status,
            "simplex",
            s.plan,
            s.profit,
            s.material_used,
            s.material_slack,
            s.shadow_price_material,
            s.profit_delta,
            s.binding_constraints,
            s.message,
        )
    c = result.scenarios.c
    add_row(
        c.id,
        c.description,
        c.status,
        "simplex",
        c.plan,
        c.profit,
        c.material_used,
        c.material_slack,
        c.shadow_price_at_new_M or c.shadow_price_material,
        c.profit_delta,
        c.binding_constraints,
        c.message,
    )
    return rows


@app.get("/api/history/{item_id}/export.csv")
def history_export_csv(
    item_id: int,
    _: Annotated[str, Depends(require_user)],
    db: Session = Depends(get_db),
) -> StreamingResponse:
    row = db.get(CalculationHistory, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Расчёт не найден")
    result = SolveResponse.model_validate_json(row.result_json)
    return _streaming_csv(result, filename=f"calculation_{item_id}.csv")


@app.post("/api/export.csv")
def export_csv_from_body(req: SolveRequest) -> StreamingResponse:
    """Экспорт CSV без сохранения (по текущим входным данным)."""
    base, methods, scenarios = solve_with_scenarios(req)
    response = SolveResponse(
        base=base,
        methods=methods,
        scenarios=scenarios,
        input=req,
        formula=build_formula(req),
    )
    return _streaming_csv(response, filename="calculation.csv")


def _streaming_csv(result: SolveResponse, filename: str) -> StreamingResponse:
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    for r in _csv_rows_from_result(result):
        writer.writerow(r)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


# --------------------------------------------------------------------------
# Собранный фронтенд (frontend/dist) раздаётся тем же сервисом.
# В локальной разработке каталога может не быть — тогда работает Vite.
# --------------------------------------------------------------------------
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=_FRONTEND_DIST, html=True), name="frontend")
