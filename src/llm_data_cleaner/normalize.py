"""Text normalization for unified records."""

from __future__ import annotations

import re
from typing import Any


_INVISIBLE_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NL_RE = re.compile(r"\n{3,}")


def normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    """Normalize prompt/response text and prepare derived fields.

    - trims surrounding whitespace
    - unifies line breaks to ``\n``
    - removes simple invisible characters
    - collapses repeated spaces/newlines
    - adds ``full_text = prompt + "\n" + response``
    """
    normalized = dict(record)
    prompt = _normalize_text(str(record.get("prompt", "")))
    response = _normalize_text(str(record.get("response", "")))

    normalized["prompt"] = prompt
    normalized["response"] = response
    normalized["full_text"] = f"{prompt}\n{response}".strip()
    return normalized


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _INVISIBLE_RE.sub("", text)
    text = _MULTI_SPACE_RE.sub(" ", text)
    text = _MULTI_NL_RE.sub("\n\n", text)
    return text.strip()
