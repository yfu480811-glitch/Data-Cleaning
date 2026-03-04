"""Export helpers for cleaned data and human-inspection samples."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any


def export_clean_jsonl(records: list[dict[str, Any]], output_dir: str | Path = "outputs/clean") -> str:
    """Export final cleaned records to ``clean.jsonl`` under output_dir."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "clean.jsonl"
    _write_jsonl(records, path)
    return str(path)


def export_sample_jsonl(
    kept_records: list[dict[str, Any]],
    dropped_records: list[dict[str, Any]],
    output_dir: str | Path = "outputs/clean",
    sample_size: int = 50,
    seed: int = 42,
) -> dict[str, str]:
    """Export sampled kept/dropped records for manual QA."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    kept_sample = _sample_records(kept_records, sample_size, rng)
    dropped_sample = _sample_records(dropped_records, sample_size, rng)

    kept_path = out_dir / "samples_kept.jsonl"
    dropped_path = out_dir / "samples_dropped.jsonl"

    _write_jsonl(kept_sample, kept_path)
    _write_jsonl(dropped_sample, dropped_path)

    return {
        "samples_kept_path": str(kept_path),
        "samples_dropped_path": str(dropped_path),
    }


def _sample_records(records: list[dict[str, Any]], sample_size: int, rng: random.Random) -> list[dict[str, Any]]:
    if len(records) <= sample_size:
        return list(records)
    idx = sorted(rng.sample(range(len(records)), sample_size))
    return [records[i] for i in idx]


def _write_jsonl(records: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
