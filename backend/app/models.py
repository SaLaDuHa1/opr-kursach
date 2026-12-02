"""ORM-модели для истории расчётов."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CalculationHistory(Base):
    __tablename__ = "calculation_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    # Входные данные (JSON-строки для простоты)
    prices_json: Mapped[str] = mapped_column(Text, nullable=False)
    material_per_unit_json: Mapped[str] = mapped_column(Text, nullable=False)
    material_limit: Mapped[float] = mapped_column(Float, nullable=False)
    min_output_json: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[str] = mapped_column(String(32), nullable=False)
    profit: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Полный JSON ответа SolveResponse
    result_json: Mapped[str] = mapped_column(Text, nullable=False)
