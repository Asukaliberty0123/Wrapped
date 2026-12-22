"""Default Chinese gift-pool regressions."""

from wrapped.gifts_zh import DEFAULT_GIFT_POOLS, all_default_gifts
from wrapped.state import DEFAULT_DIMENSIONS


def test_default_pool_has_three_gifts_per_dimension():
    assert tuple(DEFAULT_GIFT_POOLS) == DEFAULT_DIMENSIONS
    assert all(len(pool) == 3 for pool in DEFAULT_GIFT_POOLS.values())
    assert len(all_default_gifts()) == 18


def test_default_gift_keys_are_unique():
    keys = [gift.key for gift in all_default_gifts()]
    assert len(keys) == len(set(keys))


def test_public_pool_has_her_and_no_cat():
    assert "her" in DEFAULT_GIFT_POOLS
    assert "cat" not in DEFAULT_GIFT_POOLS


def test_default_gifts_are_chinese_first():
    names = [gift.name for gift in all_default_gifts()]
    assert "一小袋存下来的温度" in names
    assert "一张最后一行空着的纸条" in names
    assert "一小块没有被打扰过的沉默" in names
