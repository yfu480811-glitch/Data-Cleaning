"""Basic filtering rules for normalized records."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .utils import cjk_ratio, punct_ratio, repeat_char_score


@dataclass
class BasicFilterConfig:
    """Config for basic text quality filtering."""

    min_prompt_chars: int = 3
    min_response_chars: int = 3
    min_cjk_ratio: float = 0.0
    max_punct_ratio: float = 0.7
    max_repeat_char_score: float = 0.35
    bad_short_answers: set[str] = field(default_factory=lambda: {"不知道", "无", "暂无", "ok", "好的"})
    bad_short_answer_max_chars: int = 8

    @classmethod
    def from_yaml(cls, root: dict[str, Any]) -> "BasicFilterConfig":
        """Build config from YAML root object."""
        data = root.get("basic_filter", {}) if isinstance(root, dict) else {}
        if not isinstance(data, dict):
            data = {}

        answers = data.get("bad_short_answers")
        if isinstance(answers, list):
            answer_set = {str(item).strip().lower() for item in answers if str(item).strip()}
        else:
            answer_set = {"不知道", "无", "暂无", "ok", "好的"}

        return cls(
            min_prompt_chars=int(data.get("min_prompt_chars", 3)),
            min_response_chars=int(data.get("min_response_chars", 3)),
            min_cjk_ratio=float(data.get("min_cjk_ratio", 0.0)),
            max_punct_ratio=float(data.get("max_punct_ratio", 0.7)),
            max_repeat_char_score=float(data.get("max_repeat_char_score", 0.35)),
            bad_short_answers=answer_set,
            bad_short_answer_max_chars=int(data.get("bad_short_answer_max_chars", 8)),
        )


def basic_filter(record: dict[str, Any], config: BasicFilterConfig) -> tuple[bool, str | None]:
    """Return whether record is kept and optional drop reason."""
    prompt = str(record.get("prompt", "")).strip()
    response = str(record.get("response", "")).strip()
    full_text = str(record.get("full_text", f"{prompt}\n{response}"))

    if len(prompt) < config.min_prompt_chars:
        return False, "too_short_prompt"

    if len(response) < config.min_response_chars:
        return False, "too_short_response"

    if cjk_ratio(full_text) < config.min_cjk_ratio:
        return False, "low_cjk_ratio"

    if punct_ratio(full_text) > config.max_punct_ratio:
        return False, "high_punct_ratio"

    if repeat_char_score(full_text) > config.max_repeat_char_score:
        return False, "repeat_char_spam"

    if len(response) <= config.bad_short_answer_max_chars and response.lower() in config.bad_short_answers:
        return False, "bad_short_answer"

    return True, None
