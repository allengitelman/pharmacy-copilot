from __future__ import annotations

import csv
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from app.models.schemas import FormularyEntry, ReimbursementEntry, SupplierQuote, VolumeEntry

T = TypeVar("T", bound=BaseModel)


def _to_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "y"}


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _parse_rows(path: Path, model: type[T]) -> list[T]:
    parsed: list[T] = []
    for row in _read_csv(path):
        normalized = {
            key: value.strip() if isinstance(value, str) else value
            for key, value in row.items()
        }
        if model is FormularyEntry:
            normalized["prior_auth_required"] = _to_bool(row.get("prior_auth_required"))
            normalized["step_therapy_required"] = _to_bool(row.get("step_therapy_required"))
        parsed.append(model.model_validate(normalized))
    return parsed


def load_demo_data(base_dir: Path) -> tuple[
    list[FormularyEntry],
    list[ReimbursementEntry],
    list[SupplierQuote],
    list[VolumeEntry],
]:
    data_dir = base_dir / "data_samples"
    return (
        _parse_rows(data_dir / "formulary.csv", FormularyEntry),
        _parse_rows(data_dir / "reimbursements.csv", ReimbursementEntry),
        _parse_rows(data_dir / "supplier_quotes.csv", SupplierQuote),
        _parse_rows(data_dir / "pharmacy_volume.csv", VolumeEntry),
    )
