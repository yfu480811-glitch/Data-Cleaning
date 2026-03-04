"""Dataset adaptation into a unified training schema."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


UnifiedRecord = dict[str, Any]


@dataclass
class AdaptResult:
    """Result of adapting one raw dataset record."""

    record: UnifiedRecord | None
    error: dict[str, Any] | None = None


class DatasetAdapter:
    """Convert source dataset rows into the unified schema.

    Unified schema:
    ``{"id": str, "prompt": str, "response": str, "source": str, "meta": dict}``

    Supports:
    - Belle-like fields: ``instruction/input/output`` (and similar aliases)
    - User-provided ``field_mapping`` from YAML, such as:
      - ``prompt_field`` / ``response_field``
      - ``instruction`` / ``input`` / ``output``
    """

    _PROMPT_CANDIDATES = (
        "prompt",
        "instruction",
        "question",
        "query",
    )
    _INPUT_CANDIDATES = (
        "input",
        "context",
        "extra_input",
    )
    _RESPONSE_CANDIDATES = (
        "response",
        "output",
        "answer",
        "target",
    )

    def __init__(self, field_mapping: dict[str, str] | None = None, source: str = "unknown") -> None:
        self.field_mapping = field_mapping or {}
        self.source = source

    def adapt(self, raw: dict[str, Any], record_id: str) -> AdaptResult:
        """Adapt one raw row into unified schema."""
        if not isinstance(raw, dict):
            return AdaptResult(
                record=None,
                error={"id": str(record_id), "reason": "invalid_record", "meta": {}},
            )

        prompt, response, missing = self._extract_prompt_response(raw)
        if missing:
            return AdaptResult(
                record=None,
                error={
                    "id": str(record_id),
                    "reason": "missing_fields",
                    "meta": {"missing_fields": missing},
                },
            )

        return AdaptResult(
            record={
                "id": str(record_id),
                "prompt": prompt,
                "response": response,
                "source": self.source,
                "meta": {},
            }
        )

    def _extract_prompt_response(self, raw: dict[str, Any]) -> tuple[str, str, list[str]]:
        prompt_field = self.field_mapping.get("prompt_field")
        response_field = self.field_mapping.get("response_field")

        if prompt_field and response_field:
            prompt = self._to_text(raw.get(prompt_field))
            response = self._to_text(raw.get(response_field))
            missing = [
                key
                for key, value in ((prompt_field, prompt), (response_field, response))
                if not value
            ]
            return prompt, response, missing

        instruction_key = self.field_mapping.get("instruction", "instruction")
        input_key = self.field_mapping.get("input", "input")
        output_key = self.field_mapping.get("output", "output")

        instruction = self._to_text(raw.get(instruction_key)) or self._first_text(raw, self._PROMPT_CANDIDATES)
        extra_input = self._to_text(raw.get(input_key)) or self._first_text(raw, self._INPUT_CANDIDATES)
        response = self._to_text(raw.get(output_key)) or self._first_text(raw, self._RESPONSE_CANDIDATES)

        prompt = instruction
        if extra_input:
            prompt = f"{instruction}\n{extra_input}" if instruction else extra_input

        missing: list[str] = []
        if not prompt:
            missing.append("prompt")
        if not response:
            missing.append("response")
        return prompt, response, missing

    @staticmethod
    def _to_text(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return str(value).strip()

    @classmethod
    def _first_text(cls, raw: dict[str, Any], keys: tuple[str, ...]) -> str:
        for key in keys:
            text = cls._to_text(raw.get(key))
            if text:
                return text
        return ""
