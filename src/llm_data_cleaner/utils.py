"""Utility metrics used by filtering and statistics."""

from __future__ import annotations

import string


def cjk_ratio(text: str) -> float:
    """Return ratio of CJK characters among all non-space characters."""
    chars = [ch for ch in text if not ch.isspace()]
    if not chars:
        return 0.0
    cjk_count = sum(1 for ch in chars if _is_cjk(ch))
    return cjk_count / len(chars)


def punct_ratio(text: str) -> float:
    """Return punctuation ratio among all non-space characters."""
    chars = [ch for ch in text if not ch.isspace()]
    if not chars:
        return 0.0
    punct_count = sum(1 for ch in chars if ch in string.punctuation or _is_cjk_punct(ch))
    return punct_count / len(chars)


def repeat_char_score(text: str) -> float:
    """Score repeated-char spam by longest run divided by text length."""
    compact = "".join(ch for ch in text if not ch.isspace())
    if not compact:
        return 0.0

    longest = 1
    current = 1
    for i in range(1, len(compact)):
        if compact[i] == compact[i - 1]:
            current += 1
            if current > longest:
                longest = current
        else:
            current = 1
    return longest / len(compact)


def _is_cjk(ch: str) -> bool:
    code = ord(ch)
    return (
        0x4E00 <= code <= 0x9FFF
        or 0x3400 <= code <= 0x4DBF
        or 0x20000 <= code <= 0x2A6DF
        or 0x2A700 <= code <= 0x2B73F
        or 0x2B740 <= code <= 0x2B81F
        or 0x2B820 <= code <= 0x2CEAF
        or 0xF900 <= code <= 0xFAFF
    )


def _is_cjk_punct(ch: str) -> bool:
    code = ord(ch)
    return 0x3000 <= code <= 0x303F
