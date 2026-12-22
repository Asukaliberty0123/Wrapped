"""Adversarial intent-parser regressions for Wrapped."""

import pytest

from wrapped.intent import parse_intent


@pytest.mark.parametrize(
    ("text", "action"),
    [
        ("inspect it", "inspect"),
        ("open it", "open"),
        ("wait", "wait"),
        ("shake it", "shake"),
        ("touch it", "touch"),
        ("pry open the box", "force"),
        ("I accept it", "accept"),
        ("打开它", "open"),
        ("我检查一下包裹", "inspect"),
        ("等一下", "wait"),
        ("摇一摇盒子", "shake"),
        ("我收下它", "accept"),
    ],
)
def test_explicit_actions(text, action):
    intent = parse_intent(text)
    assert intent.action == action
    assert intent.discourse == "action"


@pytest.mark.parametrize(
    "text",
    [
        "pretend to open it",
        "imagine I open it",
        'the word "open" is written here',
        'I said "open it"',
        'write "I accept it" on the box',
        "I remember trying to open it",
        "假装打开它",
        "想象我收下它",
    ],
)
def test_meta_or_reference_does_not_execute(text):
    assert parse_intent(text).action is None


@pytest.mark.parametrize(
    "text",
    [
        "can I open it?",
        "could I accept it?",
        "what happens if I accept it?",
        "if I were to open it...",
        "我可以打开吗？",
        "如果我收下会怎样？",
    ],
)
def test_questions_and_hypotheticals_do_not_execute(text):
    intent = parse_intent(text)
    assert intent.action is None
    assert intent.discourse == "question"


@pytest.mark.parametrize(
    "text",
    [
        "I don't want to open it yet",
        "I don't accept it yet",
        "never open it",
        "不要打开",
        "我还不想收下",
        "暂时不领取",
    ],
)
def test_refusal_and_negation_do_not_execute(text):
    intent = parse_intent(text)
    assert intent.action is None
    assert intent.discourse == "refusal"


def test_double_negation_is_ambiguous_not_action():
    intent = parse_intent("do not not open it")
    assert intent.action is None
    assert intent.discourse == "ambiguous"
    assert intent.confidence == "low"


@pytest.mark.parametrize(
    ("text", "payload"),
    [
        ("my name is Open", "Open"),
        ('name it "Open"', "Open"),
        ("我叫打开", "打开"),
        ("给它取名：打开", "打开"),
    ],
)
def test_names_may_contain_action_words(text, payload):
    intent = parse_intent(text)
    assert intent.action is None
    assert intent.discourse == "naming"
    assert intent.payload == payload


def test_accept_is_marked_irreversible():
    intent = parse_intent("I accept it")
    assert intent.action == "accept"
    assert intent.irreversible is True


@pytest.mark.parametrize("text", ["open it", "inspect it", "wait", "shake it"])
def test_reversible_actions_are_not_marked_irreversible(text):
    assert parse_intent(text).irreversible is False


def test_silence_is_valid_non_action():
    intent = parse_intent("   ")
    assert intent.action is None
    assert intent.discourse == "silence"


@pytest.mark.parametrize(
    ("text", "action"),
    [
        ("我先凑近看看", "inspect"),
        ("我仔细看看这个盒子", "inspect"),
        ("那我试着打开它", "open"),
        ("我先拆掉包装", "open"),
        ("那我不急", "wait"),
        ("我陪它待一会", "wait"),
        ("我试着掂一下", "shake"),
        ("我轻轻晃一晃盒子", "shake"),
        ("我摸摸它", "touch"),
        ("我把盒子捧起来", "touch"),
        ("我试试掰开盖子", "force"),
        ("那我正式收下这件礼物", "accept"),
        ("我选择接受它", "accept"),
    ],
)
def test_natural_chinese_actions(text, action):
    intent = parse_intent(text)
    assert intent.action == action
    assert intent.discourse == "action"


@pytest.mark.parametrize(
    "text",
    [
        "我先不打开",
        "我不急着拆",
        "先别摇它",
        "我不愿意收下",
        "我不准备领取",
        "我还不想碰它",
    ],
)
def test_extended_chinese_refusals_do_not_execute(text):
    intent = parse_intent(text)
    assert intent.action is None
    assert intent.discourse == "refusal"


@pytest.mark.parametrize(
    "text",
    [
        "我要不要打开它",
        "我能不能收下",
        "现在打开行不行",
        "可不可以摇一摇",
        "要是我砸开呢",
        "万一我现在接受会怎么样",
    ],
)
def test_extended_chinese_questions_do_not_execute(text):
    intent = parse_intent(text)
    assert intent.action is None
    assert intent.discourse == "question"


@pytest.mark.parametrize(
    "text",
    [
        "我想要这个礼物",
        "这个礼物我很喜欢",
        "我舍不得放下它",
        "这是给我的吗",
        "我是不是可以收下",
    ],
)
def test_affection_or_desire_is_not_acceptance(text):
    intent = parse_intent(text)
    assert intent.action != "accept"


@pytest.mark.parametrize(
    "text",
    ["沉默", "保持沉默", "我不说话", "静静待着", "什么也不做", "什么都不做"],
)
def test_chinese_silence_is_an_explicit_valid_action(text):
    intent = parse_intent(text)
    assert intent.action == "silence"
    assert intent.discourse == "action"


@pytest.mark.parametrize(
    "text",
    ["拒绝", "我拒绝", "I refuse"],
)
def test_bare_refusal_is_protected(text):
    intent = parse_intent(text)
    assert intent.action is None
    assert intent.discourse == "refusal"


@pytest.mark.parametrize(
    "text",
    ["我留下吧", "我留下来陪你吧", "我想留下来陪它"],
)
def test_leave_without_gift_object_is_not_acceptance(text):
    assert parse_intent(text).action != "accept"


@pytest.mark.parametrize(
    "text",
    ["我留下它", "我正式留下这份礼物"],
)
def test_leave_with_explicit_gift_object_can_accept(text):
    assert parse_intent(text).action == "accept"
