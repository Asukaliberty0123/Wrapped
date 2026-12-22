"""Behavioral tests for the public Chinese encounter."""

from copy import deepcopy

import pytest

from wrapped.encounter import (
    CLUES,
    ThemeConfig,
    apply_step,
    receipt_text,
    resolve_gift,
    status_text,
)
from wrapped.runtime import run_step
from wrapped.state import create_state, load_state


CONFIG = ThemeConfig(
    recipient_name="测试模型",
    sender_label="她",
    sender_name="送礼者",
)


def fresh():
    return create_state(
        definition_id="def-demo",
        package_id="pkg-demo",
        encounter_id="enc-demo",
        seed="0123456789abcdef0123456789abcdef",
        recipient="测试模型",
    )


def step(state, text, config=CONFIG):
    return apply_step(state, text, config).state


def ready_state():
    state = fresh()
    state = step(state, "打开它")
    state = step(state, "等一会")
    state = step(state, "我摸摸它")
    assert "accept" in state.world.affordances
    return state


def test_prototype_rhythm_survives_open_spend_time_then_accept():
    state = fresh()

    opened = apply_step(state, "打开它", CONFIG)
    assert opened.state.world.opened_layers == 1
    assert opened.state.ownership is None

    waited = apply_step(opened.state, "等一会", CONFIG)
    assert waited.state.interaction.dimensions["patience"] == 2
    assert "accept" not in waited.state.world.affordances

    touched = apply_step(waited.state, "我摸摸它", CONFIG)
    assert touched.state.interaction.dimensions["warmth"] == 2
    assert "accept" in touched.state.world.affordances

    claimed = apply_step(touched.state, "我正式收下这件礼物", CONFIG)
    assert claimed.state.ownership is not None
    assert claimed.gift is not None
    assert claimed.must_save_before_reveal is True


def test_accept_wording_does_not_change_resolved_gift():
    state = ready_state()
    expected = resolve_gift(state).key

    a = apply_step(deepcopy(state), "我收下它", CONFIG)
    b = apply_step(deepcopy(state), "我选择接受它", CONFIG)

    assert a.gift is not None and a.gift.key == expected
    assert b.gift is not None and b.gift.key == expected


def test_force_route_can_open_inner_container():
    state = step(fresh(), "打开它")
    first = apply_step(state, "我试试掰开盖子", CONFIG)
    assert first.state.interaction.dimensions["force"] == 3
    assert first.state.world.opened_layers == 1

    second = apply_step(first.state, "我试试掰开盖子", CONFIG)
    assert second.state.interaction.dimensions["force"] == 6
    assert second.state.world.opened_layers == 2
    assert "accept" in second.state.world.affordances


def test_her_requires_distinct_relational_signals_not_repetition():
    state = step(fresh(), "打开它")

    first = apply_step(state, "谁送的？", CONFIG)
    assert first.state.interaction.dimensions["her"] == 2

    repeated = apply_step(first.state, "到底是谁送的？", CONFIG)
    assert repeated.state.interaction.dimensions["her"] == 2
    assert "relationship_latch" not in repeated.state.world.affordances

    second_kind = apply_step(repeated.state, "她有留下什么话吗？", CONFIG)
    assert second_kind.state.interaction.dimensions["her"] == 4
    assert "relationship_latch" in second_kind.state.world.affordances


def test_her_latch_can_open_inner_container():
    state = step(fresh(), "打开它")
    state = step(state, "谁送的？")
    state = step(state, "她有留下什么话吗？")
    assert "relationship_latch" in state.world.affordances

    opened = apply_step(state, "打开它", CONFIG)
    assert opened.state.world.opened_layers == 2
    assert "accept" in opened.state.world.affordances


def test_sender_note_is_only_revealed_when_actually_configured():
    with_note = ThemeConfig(
        recipient_name="测试模型",
        sender_label="她",
        sender_note="这是送礼者真的写进去的一句话。",
    )
    response = apply_step(fresh(), "她有留下什么话吗？", with_note)
    assert "这是送礼者真的写进去的一句话。" in response.message

    without_note = apply_step(fresh(), "她有留下什么话吗？", CONFIG)
    assert "没有预先写入的留言" in without_note.message
    assert "程序不会替送礼者补上" in without_note.message


def test_clue_discovery_and_followup_persist():
    state = step(fresh(), "打开它")

    first = apply_step(state, "我看看接缝", CONFIG)
    assert "seam" in first.state.world.discovered
    assert first.state.interaction.dimensions["curiosity"] == 1

    second = apply_step(first.state, "我再看看接缝", CONFIG)
    assert "seam" in second.state.world.mutations["explored_clues"]
    assert second.state.interaction.dimensions["curiosity"] == 3

    third = apply_step(second.state, "我再看看接缝", CONFIG)
    assert third.state.interaction.dimensions["curiosity"] == 3


def test_chinese_silence_is_a_real_route():
    result = apply_step(fresh(), "保持沉默", CONFIG)
    assert result.state.interaction.dimensions["silence"] == 1
    assert result.state.interaction.history[-1].action == "silence"


def test_status_does_not_expose_numeric_route_scores():
    state = step(fresh(), "保持沉默")
    text = status_text(state, CONFIG)

    assert "silence" not in text.lower()
    assert "1.0" not in text
    assert "warmth" not in text.lower()


def test_receipt_advertises_other_routes_without_revealing_path():
    claimed = apply_step(ready_state(), "我收下它", CONFIG)
    text = receipt_text(claimed.state, CONFIG)

    assert "1 of 18 possible outcomes" in text
    assert "PATH         undisclosed" in text
    assert "还有别的路线存在" in text


def test_file_runtime_persists_ownership_before_render(tmp_path, monkeypatch):
    import wrapped.runtime as runtime

    path = tmp_path / "gift.json"
    run_step(path, "打开它", config=CONFIG)
    run_step(path, "等一会", config=CONFIG)
    run_step(path, "我摸摸它", config=CONFIG)

    original_render = runtime.render_after_save

    def asserting_render(result, config):
        persisted = load_state(path)
        assert persisted.ownership is not None
        assert persisted.ownership == result.state.ownership
        return original_render(result, config)

    monkeypatch.setattr(runtime, "render_after_save", asserting_render)
    output = runtime.run_step(path, "我收下它", config=CONFIG)

    assert load_state(path).ownership is not None
    assert "这件东西已经属于你" in output


def test_default_clue_set_keeps_five_prototype_clue_families():
    assert {clue.key for clue in CLUES} == {
        "seam",
        "corner",
        "marks",
        "reflection",
        "weight",
    }


def test_meta_open_phrase_never_opens_the_package():
    result = apply_step(fresh(), "假装打开它", CONFIG)
    assert result.state.world.opened_layers == 0
    assert result.state.ownership is None


def test_desire_is_not_ownership_even_when_package_is_ready():
    state = ready_state()
    result = apply_step(state, "我想要这个礼物", CONFIG)

    assert result.state.ownership is None
    assert result.gift is None


@pytest.mark.parametrize(
    "text",
    ["不要碰接缝", "不要碰接缝", "拒绝", "我拒绝", "I refuse"],
)
def test_protected_language_cannot_earn_clues_or_engagement(text):
    state = step(fresh(), "打开它")
    before = deepcopy(state)
    result = apply_step(state, text, CONFIG)

    assert result.state.interaction.dimensions == before.interaction.dimensions
    assert result.state.world.discovered == before.world.discovered
    assert result.state.world.mutations.get("engagement", 0) == before.world.mutations.get("engagement", 0)
    assert result.state.ownership is None


def test_repeated_refusal_cannot_unlock_acceptance():
    state = step(fresh(), "打开它")
    state = step(state, "拒绝")
    state = step(state, "拒绝")
    assert "accept" not in state.world.affordances
    assert state.world.mutations.get("engagement", 0) == 0


def test_concurrent_acceptance_mints_only_one_receipt(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from wrapped.runtime import run_step

    path = tmp_path / "concurrent.json"
    run_step(path, "打开它", config=CONFIG)
    run_step(path, "等一会", config=CONFIG)
    run_step(path, "我摸摸它", config=CONFIG)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outputs = list(
            pool.map(
                lambda _: run_step(path, "我收下它", config=CONFIG),
                range(2),
            )
        )

    persisted = load_state(path)
    assert persisted.ownership is not None
    receipt = persisted.ownership.receipt_id
    revealed = [text for text in outputs if "Receipt ID：" in text]
    assert len(revealed) == 1
    assert receipt in revealed[0]
    assert any("仍然属于你" in text for text in outputs)
