"""Input/output helpers for dataset loading and JSONL writing."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class LoadResult:
    """Loaded records plus skipped-row diagnostics."""

    records: list[dict[str, Any]]
    skipped: list[dict[str, Any]]


def load_dataset_records(
    dataset_name: str,
    split: str,
    *,
    streaming: bool = False,
    max_samples: int | None = None,
    required_fields: list[str] | None = None,
) -> LoadResult:
    """Load records from Hugging Face datasets with defensive error handling.

    Args:
        dataset_name: Dataset identifier/path accepted by ``datasets.load_dataset``.
        split: Dataset split name.
        streaming: Whether to use streaming mode (default: ``False``).
        max_samples: Optional sample cap for truncation.
        required_fields: Optional fields required for each row.

    Returns:
        ``LoadResult`` containing valid rows and skipped-row reasons.
    """
    required = set(required_fields or [])
    records: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    try:
        from datasets import load_dataset

        dataset = load_dataset(dataset_name, split=split, streaming=streaming)
    except Exception as exc:  # noqa: BLE001
        return LoadResult(
            records=[],
            skipped=[{"id": "dataset", "reason": "load_failed", "meta": {"error": str(exc)}}],
        )

    for idx, row in enumerate(dataset):
        if max_samples is not None and len(records) >= max_samples:
            break

        if not isinstance(row, dict):
            skipped.append({"id": str(idx), "reason": "invalid_record", "meta": {}})
            continue

        if required:
            missing = [field for field in required if not _present(row.get(field))]
            if missing:
                skipped.append(
                    {
                        "id": str(idx),
                        "reason": "missing_fields",
                        "meta": {"missing_fields": missing},
                    }
                )
                continue

        records.append(dict(row))

    return LoadResult(records=records, skipped=skipped)


def write_jsonl(records: list[dict[str, Any]], output_path: str | Path) -> None:
    """Write JSONL file with UTF-8 encoding."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_json(payload: dict[str, Any], output_path: str | Path) -> None:
    """Write a single JSON object with UTF-8 encoding."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True
