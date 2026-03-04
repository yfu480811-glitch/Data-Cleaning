"""Statistics tracking for pipeline stages."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class StatsTracker:
    """Track stage counts, drop reasons, and distributions."""

    stage_counts: dict[str, dict[str, int]] = field(default_factory=dict)
    reason_counts: Counter[str] = field(default_factory=Counter)
    lengths: dict[str, list[int]] = field(default_factory=lambda: defaultdict(list))
    quality_scores: list[float] = field(default_factory=list)

    def record_stage(self, stage: str, input_count: int, output_count: int) -> None:
        dropped = max(0, int(input_count) - int(output_count))
        drop_rate = round(dropped / int(input_count), 6) if int(input_count) > 0 else 0.0
        self.stage_counts[stage] = {
            "input": int(input_count),
            "output": int(output_count),
            "dropped": dropped,
            "drop_rate": drop_rate,
        }

    def record_drop(self, reason: str) -> None:
        self.reason_counts[reason] += 1

    def record_lengths(self, record: dict[str, Any]) -> None:
        prompt = str(record.get("prompt", ""))
        response = str(record.get("response", ""))
        full_text = str(record.get("full_text", f"{prompt}\n{response}"))
        self.lengths["prompt"].append(len(prompt))
        self.lengths["response"].append(len(response))
        self.lengths["full_text"].append(len(full_text))

    def record_quality_score(self, score: float) -> None:
        self.quality_scores.append(float(score))

    def to_summary(
        self,
        raw_count: int,
        after_basic_filter_count: int,
        after_dedup_count: int,
        after_quality_filter_count: int,
    ) -> dict[str, Any]:
        dedup_before = int(after_basic_filter_count)
        dedup_after = int(after_dedup_count)
        dedup_dropped = max(0, dedup_before - dedup_after)
        dedup_drop_rate = round(dedup_dropped / dedup_before, 6) if dedup_before else 0.0

        return {
            "overview": {
                "raw_count": int(raw_count),
                "after_basic_filter_count": int(after_basic_filter_count),
                "after_dedup_count": int(after_dedup_count),
                "after_quality_filter_count": int(after_quality_filter_count),
            },
            "stages": self.stage_counts,
            "drop_reasons": {
                "total_dropped": int(sum(self.reason_counts.values())),
                "by_reason": dict(self.reason_counts),
            },
            "dedup": {
                "before": dedup_before,
                "after": dedup_after,
                "dropped": dedup_dropped,
                "drop_rate": dedup_drop_rate,
            },
            "quality": _quality_summary(self.quality_scores),
            "length": {name: _describe(values) for name, values in self.lengths.items()},
        }


def _describe(values: list[int]) -> dict[str, float | int]:
    if not values:
        return {"count": 0, "min": 0, "max": 0, "avg": 0.0, "p50": 0, "p90": 0}
    sorted_values = sorted(values)
    total = sum(sorted_values)
    return {
        "count": len(sorted_values),
        "min": min(sorted_values),
        "max": max(sorted_values),
        "avg": round(total / len(sorted_values), 4),
        "p50": int(_quantile(sorted_values, 0.5)),
        "p90": int(_quantile(sorted_values, 0.9)),
    }


def _quality_summary(scores: list[float]) -> dict[str, Any]:
    if not scores:
        return {
            "count": 0,
            "mean": 0.0,
            "p50": 0.0,
            "p90": 0.0,
            "histogram": {"0.0-0.2": 0, "0.2-0.4": 0, "0.4-0.6": 0, "0.6-0.8": 0, "0.8-1.0": 0},
        }

    sorted_scores = sorted(scores)
    mean = sum(sorted_scores) / len(sorted_scores)

    return {
        "count": len(sorted_scores),
        "mean": round(mean, 6),
        "p50": round(_quantile(sorted_scores, 0.5), 6),
        "p90": round(_quantile(sorted_scores, 0.9), 6),
        "histogram": _histogram(sorted_scores),
    }


def _quantile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        return 0.0
    if q <= 0:
        return sorted_values[0]
    if q >= 1:
        return sorted_values[-1]
    idx = int(round((len(sorted_values) - 1) * q))
    return sorted_values[idx]


def _histogram(scores: list[float]) -> dict[str, int]:
    bins = {"0.0-0.2": 0, "0.2-0.4": 0, "0.4-0.6": 0, "0.6-0.8": 0, "0.8-1.0": 0}
    for score in scores:
        if score < 0.2:
            bins["0.0-0.2"] += 1
        elif score < 0.4:
            bins["0.2-0.4"] += 1
        elif score < 0.6:
            bins["0.4-0.6"] += 1
        elif score < 0.8:
            bins["0.6-0.8"] += 1
        else:
            bins["0.8-1.0"] += 1
    return bins
