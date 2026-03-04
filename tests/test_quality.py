from llm_data_cleaner.quality import quality_filter, quality_score


def test_quality_score_in_range():
    record = {
        "prompt": "请解释牛顿第一定律",
        "response": "物体在不受外力时保持静止或匀速直线运动。",
        "full_text": "请解释牛顿第一定律\n物体在不受外力时保持静止或匀速直线运动。",
    }
    score = quality_score(record)
    assert 0.0 <= score <= 1.0


def test_quality_filter_threshold_logic():
    good = {
        "prompt": "简述二叉树遍历",
        "response": "常见有前序、中序、后序和层序遍历。",
        "full_text": "简述二叉树遍历\n常见有前序、中序、后序和层序遍历。",
    }
    bad = {
        "prompt": "?",
        "response": "ok",
        "full_text": "??????ok!!!!!!",
    }

    keep_good, _ = quality_filter(good, threshold=0.3)
    keep_bad, reason_bad = quality_filter(bad, threshold=0.9)

    assert keep_good is True
    assert keep_bad is False
    assert reason_bad == "low_quality_score"
