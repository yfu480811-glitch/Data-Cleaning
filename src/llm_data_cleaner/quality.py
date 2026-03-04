"""Quality scoring and filtering for cleaned records.

Design notes:
- We intentionally use lightweight, interpretable features so scoring is fast and
  stable on 5k+ samples without extra heavy model dependencies.
- Features capture common low-quality patterns for instruction tuning corpora:
  1) Length reasonableness: too short or too long texts are often noisy.
  2) CJK ratio: for Chinese-focused datasets, very low CJK ratio may indicate
     language mismatch or garbage text.
  3) Punctuation ratio: extreme punctuation density usually indicates malformed
     records (symbol spam, artifacts).
  4) Repetition: high repeated-character / repeated n-gram patterns indicate
     copied spam or decoding artifacts.
- Final score is a weighted sum in [0, 1] and each component remains explainable.
"""

from __future__ import annotations

from typing import Any

from .utils import cjk_ratio, punct_ratio, repeat_char_score


def quality_score(record: dict[str, Any]) -> float:
    """Return an interpretable quality score in range [0, 1]."""
    prompt = str(record.get("prompt", ""))
    response = str(record.get("response", ""))
    text = str(record.get("full_text", f"{prompt}\n{response}")).strip()

    # 1) Length reasonableness: ideal around practical instruction/answer lengths.
    length = len(text)
    length_component = _length_score(length)

    # 2) Language composition signal.
    cjk_component = _bounded(cjk_ratio(text), 0.0, 1.0)

    # 3) Penalize punctuation-dense content.
    punct_component = 1.0 - _bounded(punct_ratio(text), 0.0, 1.0)

    # 4) Penalize character-level and n-gram-level repetition.
    char_rep = repeat_char_score(text)
    ngram_rep = _repeat_ngram_score(text, n=3)
    repetition_component = 1.0 - _bounded((char_rep + ngram_rep) / 2.0, 0.0, 1.0)

    # Weighted sum; weights emphasize readability/repetition while keeping signals balanced.
    score = (
        0.30 * length_component
        + 0.20 * cjk_component
        + 0.20 * punct_component
        + 0.30 * repetition_component
    )
    return round(_bounded(score, 0.0, 1.0), 6)


def quality_filter(record: dict[str, Any], threshold: float) -> tuple[bool, str | None]:
    """Keep record if quality score >= threshold, else drop with reason."""
    score = quality_score(record)
    if score < float(threshold):
        return False, "low_quality_score"
    return True, None


def _length_score(length: int) -> float:
    if length <= 0:
        return 0.0
    if length < 20:
        return length / 20.0
    if length <= 2000:
        return 1.0
    if length >= 4000:
        return 0.0
    return 1.0 - ((length - 2000) / 2000.0)


def _repeat_ngram_score(text: str, n: int = 3) -> float:
    compact = "".join(ch for ch in text if not ch.isspace())
    if not compact:
        return 0.0
    if len(compact) < n:
        return 0.0

    total = len(compact) - n + 1
    seen: dict[str, int] = {}
    for i in range(total):
        gram = compact[i : i + n]
        seen[gram] = seen.get(gram, 0) + 1

    repeated = sum(count - 1 for count in seen.values() if count > 1)
    return repeated / total if total > 0 else 0.0


def _bounded(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))
