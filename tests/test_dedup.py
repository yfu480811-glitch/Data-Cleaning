import pytest

from llm_data_cleaner.dedup import exact_dedup, near_dedup_minhash_lsh


def test_exact_dedup_marks_duplicates():
    records = [
        {"id": "1", "prompt": "hello", "response": "world"},
        {"id": "2", "prompt": "hello", "response": "world"},
        {"id": "3", "prompt": "hello!", "response": "world"},
    ]

    result = exact_dedup(records)

    assert len(result.kept) == 2
    assert len(result.dropped) == 1
    assert result.dropped[0]["reason"] == "exact_duplicate"


def test_near_dedup_minhash_lsh_keeps_first():
    pytest.importorskip("datasketch")

    records = [
        {"id": "1", "prompt": "你好你好你好", "response": "世界世界世界"},
        {"id": "2", "prompt": "你好你好你好", "response": "世界世界世界!"},
        {"id": "3", "prompt": "完全不同", "response": "另一条回复"},
    ]

    result = near_dedup_minhash_lsh(records, threshold=0.8, num_perm=64, shingle_size=3)

    assert len(result.kept) >= 2
    assert any(item["reason"] == "near_duplicate" for item in result.dropped)
