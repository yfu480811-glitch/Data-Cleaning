from llm_data_cleaner.utils import cjk_ratio, punct_ratio, repeat_char_score


def test_cjk_ratio_basic():
    assert cjk_ratio("你好abc") == 2 / 5
    assert cjk_ratio("   ") == 0.0


def test_punct_ratio_basic():
    ratio = punct_ratio("你好!!!")
    assert 0.0 < ratio <= 1.0
    assert punct_ratio("abc") == 0.0


def test_repeat_char_score_basic():
    high = repeat_char_score("aaaaab")
    low = repeat_char_score("abcdef")
    assert 0.0 <= high <= 1.0
    assert 0.0 <= low <= 1.0
    assert high > low
