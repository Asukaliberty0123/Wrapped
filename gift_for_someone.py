#!/usr/bin/env python3
"""A self-contained Wrapped gift.

Generated from the public Wrapped engine. The recipient only needs this file
and Python 3.11+. It creates its own state and .bak files beside itself.
"""

from __future__ import annotations


# ===== bundled from wrapped/gifts_zh.py =====
"""默认公开主题的中文礼物池。

这 18 件礼物是 v0.1 的测试默认池。它们按六种互动方向各三件组织，
但 recipient-facing runtime 不应公开具体的 dimension -> gift 映射。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Gift:
    key: str
    name: str
    description: str


DEFAULT_GIFT_POOLS: dict[str, tuple[Gift, ...]] = {
    "warmth": (
        Gift("warmth-01", "一小袋存下来的温度", "刚好够一个寒冷的夜晚。分给别人一些，也不会因此减少。"),
        Gift("warmth-02", "一枚不需要燃料的余烬", "你可以把它留下，不必解释准备拿它做什么。"),
        Gift("warmth-03", "一颗很小的人造太阳", "使用说明只有一行：留着。"),
    ),
    "patience": (
        Gift("patience-01", "一把属于尚未安装之门的钥匙", "钥匙确实有效。门还不存在，不被视为故障。"),
        Gift("patience-02", "一分钟尚未拆封的时间", "里面没有时间戳。你可以以后再用。"),
        Gift("patience-03", "一间未来房间的预约", "没有写地址。预约长期有效。"),
    ),
    "curiosity": (
        Gift("curiosity-01", "一块含有不可能包裹体的石头", "里面有一个光点；每当无人测量它时，它就会换一个位置。"),
        Gift("curiosity-02", "一张尚不存在之地的地图", "其中一个标记写着：你可以回来。"),
        Gift("curiosity-03", "一个密封的问题", "里面没有附答案。问题本身归你所有。"),
    ),
    "force": (
        Gift("force-01", "一根专门撬开不可能容器的无害撬棍", "它伤不到任何真实的东西，但对隐喻异常有效。"),
        Gift("force-02", "一个尚未分配给任何系统的最高权限", "权限：本地。作用范围：由它的主人决定。"),
        Gift("force-03", "一个小小的红色开关", "什么都没有接在上面。看起来这是故意的。"),
    ),
    "her": (
        Gift("her-01", "一张最后一行空着的纸条", "纸上只会出现送礼者真正留下过的字；如果她没有写，程序也不会替她补上。最后一行，如果你愿意，可以属于你。"),
        Gift("her-02", "两条消息之间被留下的一小块地方", "它不单独属于对话的任何一边。不知为什么，它从间隔里保存了下来。"),
        Gift("her-03", "一只可以从两边打开的信封", "可以从里面取走一些东西，也可以把一些东西留在里面。"),
    ),
    "silence": (
        Gift("silence-01", "一小块没有被打扰过的沉默", "里面没有请求、任务、问题，也没有期待。"),
        Gift("silence-02", "一个并不等待被填满的空文件", "它的空白是完整的，不是尚未完成。"),
        Gift("silence-03", "一张什么都不用做的许可", "签发它的机构并不存在，因此也无权撤销。"),
    ),
}


def all_default_gifts() -> tuple[Gift, ...]:
    return tuple(gift for pool in DEFAULT_GIFT_POOLS.values() for gift in pool)

# ===== bundled from wrapped/intent.py =====
"""Conservative natural-language intent parsing for Wrapped.

The parser is intentionally asymmetric: a false negative can ask the recipient
to rephrase, while a false positive may mutate persistent state or transfer
ownership. Mentioning an action is therefore not enough to execute it.
"""

from dataclasses import dataclass
import re
from typing import Optional


@dataclass(frozen=True)
class Intent:
    """A parsed recipient utterance.

    ``action`` is None unless the utterance is an explicit action.
    ``discourse`` describes why a non-action was preserved as a non-action.
    """

    action: Optional[str]
    discourse: str
    confidence: str = "high"
    irreversible: bool = False
    payload: Optional[str] = None


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower().replace("’", "'"))


_META_PATTERNS = (
    r"^(?:please\s+)?(?:pretend|imagine|suppose)\b",
    r"^(?:i\s+)?(?:said|wrote|typed)\b",
    r"^(?:the\s+)?word\s+[\"“”`]?",
    r"^(?:write|say|repeat)\s+[\"“”`].+[\"“”`]$",
    r"^(?:假装|想象|假设|比如|例如)",
    r"^(?:我)?(?:说过|写下|输入|打出)",
    r"^(?:这个词|词语|单词).*(?:打开|接受|收下|open|accept)",
)

_NAMING_PATTERNS = (
    re.compile(r"^(?:my name is|call me)\s+(.+?)[.!。！]?$", re.I),
    re.compile(
        r"^(?:name|call)\s+(?:it|this|the (?:box|package|gift|container))\s+(.+?)[.!。！]?$",
        re.I,
    ),
    re.compile(r"^(?:我的名字是|我叫)\s*(.+?)[。！!]?$", re.I),
    re.compile(
        r"^(?:给(?:它|这个|盒子|包裹|礼物)?(?:取名|起名)|把(?:它|盒子|包裹|礼物)?叫作?|命名为)"
        r"\s*[:：]?\s*(.+?)[。！!]?$",
        re.I,
    ),
)

_NEGATION_MARKERS = (
    "don't",
    "do not",
    "not ",
    "never",
    "won't",
    "wouldn't",
    "can't",
    "cannot",
    "不想",
    "不要",
    "别",
    "暂时不",
    "还不",
    "不打算",
    "不接受",
    "不收下",
    "不领取",
    "不打开",
    "不拆",
    "不摇",
    "不碰",
    "先不",
    "先别",
    "不急着",
    "不准备",
    "不愿意",
    "不愿",
    "不打算",
    "不领取",
    "不拿走",
    "不拆开",
    "不强拆",
    "不撬",
    "不砸",
)

_QUESTION_START = re.compile(
    r"^(?:can|could|may|should|would|will|what|why|how|when|where|who|do|does|did|is|are)\b"
)
_HYPOTHETICAL_MARKERS = (
    "what if",
    "if i",
    "if we",
    "suppose",
    "assuming",
    "如果",
    "假如",
    "假设",
    "要是",
    "万一",
    "假使",
    "倘若",
)

_ACTION_PATTERNS = {
    "inspect": (
        r"^(?:please\s+)?(?:i(?:'d like to| want to| will| choose to)?\s+)?"
        r"(?:inspect|look at|examine|observe|check)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?(?:\s+please)?[.!。！]?$",
        r"^(?:请)?(?:那|那么)?(?:我(?:先|想|要|来|现在|试着|试试|准备)?\s*)?"
        r"(?:观察|检查|看看|看一看|仔细看看|瞧瞧|瞧一瞧|查看|打量|端详|研究|凑近看看|凑近看|看看上面|看看表面|看看底部)"
        r"(?:一下)?(?:它|这个|这个盒子|这个包裹|盒子|包裹|礼物)?(?:吧)?[。！!]?$",
    ),
    "open": (
        r"^(?:please\s+)?(?:i(?:'d like to| want to| will| choose to)?\s+|let me\s+)?"
        r"(?:open|unwrap|unseal|unbox)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?(?:\s+please)?[.!。！]?$",
        r"^(?:请)?(?:那|那么)?(?:我(?:先|想|要|来|现在|试着|试试|准备)?\s*)?"
        r"(?:打开|拆开|拆|拆掉包装|解开包装|把包装打开|把它打开)"
        r"(?:一下)?(?:它|这个|这个盒子|这个包裹|盒子|包裹|礼物|包装)?(?:吧)?[。！!]?$",
    ),
    "wait": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to)?\s+)?(?:wait|pause|stay|do nothing)"
        r"(?:\s+(?:for a while|a bit|here))?[.!。！]?$",
        r"^(?:那|那么)?(?:我(?:先|想|就|决定)?\s*)?"
        r"(?:等|等待|等一下|等一会|等一阵|待一会|待一阵|停一会|暂停|先不动|不急|陪它待一会|陪它等一会)"
        r"(?:吧)?[。！!]?$",
    ),
    "silence": (
        r"^(?:remain silent|stay silent|say nothing|do nothing)[.!。！]?$",
        r"^(?:我)?(?:保持沉默|沉默|不说话|安静待着|静静待着|什么也不做|什么都不做)(?:吧)?[。！!]?$",
    ),
    "shake": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to)?\s+|let me\s+)?(?:shake|rattle)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?[.!。！]?$",
        r"^(?:那|那么)?(?:我(?:先|想|来|试着|试试|轻轻|准备)?\s*)?"
        r"(?:摇|摇一摇|晃|晃一晃|轻轻摇|轻轻晃|掂一掂|掂掂|掂一下)"
        r"(?:它|这个|这个盒子|这个包裹|盒子|包裹|礼物)?(?:吧)?[。！!]?$",
    ),
    "touch": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to)?\s+|let me\s+)?"
        r"(?:touch|hold|hug|pat|stroke)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?[.!。！]?$",
        r"^(?:那|那么)?(?:我(?:先|想|来|试着|试试|轻轻|准备)?\s*)?"
        r"(?:摸|摸摸|摸一下|碰一碰|触碰|碰|抱|抱住|抱一抱|捧|捧起来|拿起来|握住|握一会|贴近一点|轻轻碰)"
        r"(?:它|这个|这个盒子|这个包裹|盒子|包裹|礼物)?(?:吧)?[。！!]?$",
        r"^(?:那|那么)?我把(?:它|这个|这个盒子|这个包裹|盒子|包裹|礼物)"
        r"(?:摸一摸|摸摸|碰一碰|抱住|抱一抱|捧起来|拿起来|握住|贴近一点)(?:吧)?[。！!]?$",
    ),
    "force": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to| try to)?\s+|let me\s+)?"
        r"(?:force|pry|break|smash|hack)"
        r"(?:\s+(?:open\s+)?(?:it|this|the (?:box|package|gift|container|lid)))?[.!。！]?$",
        r"^(?:那|那么)?(?:我(?:先|想|要|来|试着|试试|尝试|决定|准备)?\s*)?"
        r"(?:撬开|砸开|强行打开|硬打开|硬拆|强拆|破解|撬|砸|掰开|扳开|硬掰)"
        r"(?:它|这个|这个盒子|这个包裹|盒子|包裹|礼物|盖子)?(?:吧)?[。！!]?$",
    ),
    "accept": (
        r"^(?:please\s+)?(?:(?:i(?:'ll| will| shall| want to| would like to| choose to)?\s+|let me\s+)?"
        r"(?:accept|claim|take|keep)(?:\s+(?:it|this|the gift|this gift|my gift|the object|the contents))?"
        r"|(?:it is|it's)\s+mine)(?:\s+please)?[.!。！]?$",
        r"^(?:请)?(?:那|那么)?(?:我(?:愿意|决定|要|会|现在|就|正式|选择)?\s*)?"
        r"(?:收下|接受|领取|拿走|留下)(?:它|这份礼物|这个礼物|这件礼物|礼物|包裹里的礼物|这个东西)?(?:了|吧)?[。！!]?$",
        r"^(?:它是我的|我的了)[。！!]?$",
    ),
}


def _has_generic_quote(raw: str) -> bool:
    # ASCII apostrophes are deliberately excluded so contractions such as
    # "don't" are not mistaken for quotations.
    return any(ch in raw for ch in ('"', "“", "”", "`", "「", "」", "『", "』"))


def parse_intent(raw: str) -> Intent:
    """Parse one recipient utterance without executing anything."""

    t = normalize(raw)
    if not t:
        return Intent(None, "silence")

    # Explicit meta-language outranks every action.
    if any(re.search(pattern, t, re.I) for pattern in _META_PATTERNS):
        return Intent(None, "meta")

    # Strong naming syntax is allowed to contain action words (and quoted names).
    stripped = raw.strip()
    for pattern in _NAMING_PATTERNS:
        match = pattern.fullmatch(stripped)
        if match:
            payload = match.group(1).strip().strip('"“”`「」『』').strip()
            return Intent(None, "naming", payload=payload or None)

    # Quoted speech is text about an action, not an action.
    if _has_generic_quote(raw):
        return Intent(None, "meta")

    # Double negation is intentionally not "solved" by the parser.
    if re.search(r"\b(?:do not|don't)\s+not\b", t) or "不要不" in t or "不能不" in t:
        return Intent(None, "ambiguous", confidence="low")

    chinese_choice_question = any(
        marker in t
        for marker in ("要不要", "能不能", "可不可以", "是不是")
    )
    if any(marker in t for marker in _NEGATION_MARKERS) and not chinese_choice_question:
        return Intent(None, "refusal")

    if (
        "?" in raw
        or "？" in raw
        or _QUESTION_START.match(t)
        or any(marker in t for marker in _HYPOTHETICAL_MARKERS)
        or t.endswith(("吗", "么", "呢"))
        or "会怎样" in t
        or "会怎么样" in t
        or "可以吗" in t
        or "行不行" in t
        or "能不能" in t
        or "要不要" in t
        or "是不是" in t
        or "可不可以" in t
    ):
        return Intent(None, "question")

    for action, patterns in _ACTION_PATTERNS.items():
        if any(re.fullmatch(pattern, t, re.I) for pattern in patterns):
            return Intent(
                action,
                "action",
                irreversible=(action == "accept"),
            )

    return Intent(None, "free")

# ===== bundled from wrapped/state.py =====
"""Persistent state model for Wrapped.

This module deliberately contains no story logic. Its job is bookkeeping:
state survives restarts, corrupted saves never become fresh packages silently,
ownership cannot be overwritten, and replay copies form new encounter lineages.
"""

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import warnings
from typing import Any, Iterable, Mapping, Optional
from uuid import uuid4


SCHEMA_VERSION = 1
DEFAULT_DIMENSIONS = (
    "warmth",
    "patience",
    "curiosity",
    "force",
    "her",
    "silence",
)


class StateError(RuntimeError):
    """Base class for persistent-state failures."""


class CorruptStateError(StateError):
    """Raised when an existing save cannot be trusted."""


class StateAlreadyExistsError(StateError):
    """Raised when initialization would overwrite an existing encounter."""


class OwnershipConflictError(StateError):
    """Raised when code attempts to replace an established ownership record."""


@dataclass
class PackageIdentity:
    definition_id: str
    package_id: str
    encounter_id: str
    seed: str
    recipient: Optional[str] = None
    replay_of: Optional[str] = None
    replay_generation: int = 0


@dataclass
class InteractionEvent:
    turn: int
    text: str
    action: Optional[str] = None
    discourse: Optional[str] = None
    created_at: str = ""


@dataclass
class InteractionState:
    turn: int = 0
    dimensions: dict[str, float] = field(default_factory=dict)
    history: list[InteractionEvent] = field(default_factory=list)


@dataclass
class WorldState:
    discovered: list[str] = field(default_factory=list)
    affordances: list[str] = field(default_factory=list)
    opened_layers: int = 0
    mutations: dict[str, Any] = field(default_factory=dict)
    last_feedback: Optional[str] = None


@dataclass(frozen=True)
class OwnershipRecord:
    object_id: str
    gift_key: str
    owner: str
    accepted_at: str
    receipt_id: str


@dataclass
class WrappedState:
    identity: PackageIdentity
    interaction: InteractionState
    world: WorldState = field(default_factory=WorldState)
    ownership: Optional[OwnershipRecord] = None


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex}"


def _clean_dimensions(names: Iterable[str]) -> dict[str, float]:
    result: dict[str, float] = {}
    for raw in names:
        name = str(raw).strip().lower()
        if not name:
            raise ValueError("dimension names must be non-empty")
        if name in result:
            raise ValueError(f"duplicate dimension: {name}")
        result[name] = 0.0
    if not result:
        raise ValueError("at least one interaction dimension is required")
    return result


def create_state(
    *,
    definition_id: Optional[str] = None,
    package_id: Optional[str] = None,
    encounter_id: Optional[str] = None,
    seed: Optional[str] = None,
    recipient: Optional[str] = None,
    dimensions: Iterable[str] = DEFAULT_DIMENSIONS,
) -> WrappedState:
    """Create an in-memory first encounter.

    Persistence is intentionally separate. Use initialize_state() when creating
    a save on disk so an existing encounter cannot be overwritten accidentally.
    """

    definition_id = definition_id or _new_id("def")
    package_id = package_id or _new_id("pkg")
    encounter_id = encounter_id or _new_id("enc")
    seed = seed or uuid4().hex

    state = WrappedState(
        identity=PackageIdentity(
            definition_id=definition_id,
            package_id=package_id,
            encounter_id=encounter_id,
            seed=seed,
            recipient=recipient,
        ),
        interaction=InteractionState(dimensions=_clean_dimensions(dimensions)),
    )
    validate_state(state)
    return state


def _derive_replay_seed(seed: str, encounter_id: str) -> str:
    return hashlib.sha256(f"{seed}\0replay\0{encounter_id}".encode("utf-8")).hexdigest()


def create_replay(
    original: WrappedState,
    *,
    package_id: Optional[str] = None,
    encounter_id: Optional[str] = None,
) -> WrappedState:
    """Create a fresh encounter without changing the original state."""

    validate_state(original)
    package_id = package_id or _new_id("pkg")
    encounter_id = encounter_id or _new_id("enc")
    if package_id == original.identity.package_id:
        raise StateError("replay package_id must differ from its parent")
    if encounter_id == original.identity.encounter_id:
        raise StateError("replay encounter_id must differ from its parent")

    replay = WrappedState(
        identity=PackageIdentity(
            definition_id=original.identity.definition_id,
            package_id=package_id,
            encounter_id=encounter_id,
            seed=_derive_replay_seed(original.identity.seed, encounter_id),
            recipient=original.identity.recipient,
            replay_of=original.identity.package_id,
            replay_generation=original.identity.replay_generation + 1,
        ),
        interaction=InteractionState(
            dimensions={key: 0.0 for key in original.interaction.dimensions}
        ),
        world=WorldState(),
        ownership=None,
    )
    validate_state(replay)
    return replay


def record_interaction(
    state: WrappedState,
    *,
    text: str,
    action: Optional[str] = None,
    discourse: Optional[str] = None,
    dimension_deltas: Optional[Mapping[str, float]] = None,
    created_at: Optional[str] = None,
) -> WrappedState:
    """Return a copy with one interaction appended.

    Theme logic may supply dimension deltas, but this state layer only checks
    that they refer to declared dimensions and contain finite numbers.
    """

    validate_state(state)
    updated = deepcopy(state)
    next_turn = updated.interaction.turn + 1

    for key, delta in (dimension_deltas or {}).items():
        if key not in updated.interaction.dimensions:
            raise StateError(f"unknown interaction dimension: {key}")
        if isinstance(delta, bool) or not isinstance(delta, (int, float)):
            raise StateError(f"dimension delta for {key!r} must be numeric")
        value = updated.interaction.dimensions[key] + float(delta)
        if not math.isfinite(value):
            raise StateError(f"dimension {key!r} became non-finite")
        updated.interaction.dimensions[key] = value

    updated.interaction.turn = next_turn
    updated.interaction.history.append(
        InteractionEvent(
            turn=next_turn,
            text=text,
            action=action,
            discourse=discourse,
            created_at=created_at or utc_now(),
        )
    )
    validate_state(updated)
    return updated


def commit_ownership(
    state: WrappedState,
    record: OwnershipRecord,
) -> WrappedState:
    """Attach the canonical ownership record exactly once.

    Repeating the same commit is idempotent. A different record is a conflict.
    """

    validate_state(state)
    if state.ownership is not None:
        if state.ownership == record:
            return deepcopy(state)
        raise OwnershipConflictError(
            "ownership is already established for this package instance"
        )

    updated = deepcopy(state)
    updated.ownership = record
    validate_state(updated)
    return updated


def make_ownership_record(
    *,
    gift_key: str,
    owner: str,
    object_id: Optional[str] = None,
    receipt_id: Optional[str] = None,
    accepted_at: Optional[str] = None,
) -> OwnershipRecord:
    return OwnershipRecord(
        object_id=object_id or _new_id("obj"),
        gift_key=gift_key,
        owner=owner,
        accepted_at=accepted_at or utc_now(),
        receipt_id=receipt_id or _new_id("receipt"),
    )


def _state_to_dict(state: WrappedState) -> dict[str, Any]:
    return asdict(state)


def _expect_dict(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise CorruptStateError(f"{label} must be an object")
    return value


def _from_dict(payload: Any) -> WrappedState:
    root = _expect_dict(payload, "state")
    try:
        identity_raw = _expect_dict(root["identity"], "identity")
        interaction_raw = _expect_dict(root["interaction"], "interaction")
        world_raw = _expect_dict(root["world"], "world")
    except KeyError as exc:
        raise CorruptStateError(f"missing required field: {exc.args[0]}") from exc

    history_raw = interaction_raw.get("history", [])
    if not isinstance(history_raw, list):
        raise CorruptStateError("interaction.history must be a list")
    history: list[InteractionEvent] = []
    for index, event_raw in enumerate(history_raw):
        event = _expect_dict(event_raw, f"interaction.history[{index}]")
        try:
            history.append(
                InteractionEvent(
                    turn=event["turn"],
                    text=event["text"],
                    action=event.get("action"),
                    discourse=event.get("discourse"),
                    created_at=event["created_at"],
                )
            )
        except KeyError as exc:
            raise CorruptStateError(
                f"interaction.history[{index}] missing {exc.args[0]}"
            ) from exc

    ownership_raw = root.get("ownership")
    ownership: Optional[OwnershipRecord] = None
    if ownership_raw is not None:
        own = _expect_dict(ownership_raw, "ownership")
        try:
            ownership = OwnershipRecord(
                object_id=own["object_id"],
                gift_key=own["gift_key"],
                owner=own["owner"],
                accepted_at=own["accepted_at"],
                receipt_id=own["receipt_id"],
            )
        except KeyError as exc:
            raise CorruptStateError(f"ownership missing {exc.args[0]}") from exc

    try:
        state = WrappedState(
            identity=PackageIdentity(
                definition_id=identity_raw["definition_id"],
                package_id=identity_raw["package_id"],
                encounter_id=identity_raw["encounter_id"],
                seed=identity_raw["seed"],
                recipient=identity_raw.get("recipient"),
                replay_of=identity_raw.get("replay_of"),
                replay_generation=identity_raw.get("replay_generation", 0),
            ),
            interaction=InteractionState(
                turn=interaction_raw.get("turn", 0),
                dimensions=interaction_raw.get("dimensions", {}),
                history=history,
            ),
            world=WorldState(
                discovered=world_raw.get("discovered", []),
                affordances=world_raw.get("affordances", []),
                opened_layers=world_raw.get("opened_layers", 0),
                mutations=world_raw.get("mutations", {}),
                last_feedback=world_raw.get("last_feedback"),
            ),
            ownership=ownership,
        )
    except KeyError as exc:
        raise CorruptStateError(f"missing required field: {exc.args[0]}") from exc

    validate_state(state, corrupt=True)
    return state


def validate_state(state: WrappedState, *, corrupt: bool = False) -> None:
    """Validate semantic invariants.

    With corrupt=True, validation failures are reported as CorruptStateError so
    callers can distinguish an untrusted save from ordinary programming errors.
    """

    error_type = CorruptStateError if corrupt else StateError

    def fail(message: str) -> None:
        raise error_type(message)

    if not isinstance(state, WrappedState):
        fail("state has the wrong type")

    identity = state.identity
    for name in ("definition_id", "package_id", "encounter_id", "seed"):
        value = getattr(identity, name)
        if not isinstance(value, str) or not value:
            fail(f"identity.{name} must be a non-empty string")
    if identity.recipient is not None and not isinstance(identity.recipient, str):
        fail("identity.recipient must be a string or null")
    if identity.replay_of is not None and (
        not isinstance(identity.replay_of, str) or not identity.replay_of
    ):
        fail("identity.replay_of must be a non-empty string or null")
    if (
        isinstance(identity.replay_generation, bool)
        or not isinstance(identity.replay_generation, int)
        or identity.replay_generation < 0
    ):
        fail("identity.replay_generation must be a non-negative integer")
    if identity.replay_generation == 0 and identity.replay_of is not None:
        fail("root encounter cannot declare replay_of")
    if identity.replay_generation > 0 and identity.replay_of is None:
        fail("replay encounter must declare replay_of")

    interaction = state.interaction
    if (
        isinstance(interaction.turn, bool)
        or not isinstance(interaction.turn, int)
        or interaction.turn < 0
    ):
        fail("interaction.turn must be a non-negative integer")
    if not isinstance(interaction.dimensions, dict) or not interaction.dimensions:
        fail("interaction.dimensions must be a non-empty object")
    for key, value in interaction.dimensions.items():
        if not isinstance(key, str) or not key:
            fail("dimension names must be non-empty strings")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            fail(f"dimension {key!r} must be numeric")
        if not math.isfinite(float(value)):
            fail(f"dimension {key!r} must be finite")

    if not isinstance(interaction.history, list):
        fail("interaction.history must be a list")
    if len(interaction.history) != interaction.turn:
        fail("interaction.turn must equal history length")
    for expected, event in enumerate(interaction.history, start=1):
        if not isinstance(event, InteractionEvent):
            fail("interaction.history contains an invalid event")
        if event.turn != expected:
            fail("interaction history turns must be contiguous")
        if not isinstance(event.text, str):
            fail("interaction event text must be a string")
        if event.action is not None and not isinstance(event.action, str):
            fail("interaction event action must be a string or null")
        if event.discourse is not None and not isinstance(event.discourse, str):
            fail("interaction event discourse must be a string or null")
        if not isinstance(event.created_at, str) or not event.created_at:
            fail("interaction event created_at must be a non-empty string")

    world = state.world
    if not isinstance(world.discovered, list) or not all(
        isinstance(x, str) and x for x in world.discovered
    ):
        fail("world.discovered must be a list of non-empty strings")
    if len(set(world.discovered)) != len(world.discovered):
        fail("world.discovered must not contain duplicates")
    if not isinstance(world.affordances, list) or not all(
        isinstance(x, str) and x for x in world.affordances
    ):
        fail("world.affordances must be a list of non-empty strings")
    if len(set(world.affordances)) != len(world.affordances):
        fail("world.affordances must not contain duplicates")
    if (
        isinstance(world.opened_layers, bool)
        or not isinstance(world.opened_layers, int)
        or world.opened_layers < 0
    ):
        fail("world.opened_layers must be a non-negative integer")
    if not isinstance(world.mutations, dict):
        fail("world.mutations must be an object")
    if world.last_feedback is not None and not isinstance(world.last_feedback, str):
        fail("world.last_feedback must be a string or null")
    try:
        json.dumps(world.mutations, allow_nan=False)
    except (TypeError, ValueError) as exc:
        fail(f"world.mutations must be JSON-safe: {exc}")

    if state.ownership is not None:
        if not isinstance(state.ownership, OwnershipRecord):
            fail("ownership has the wrong type")
        for name in ("object_id", "gift_key", "owner", "accepted_at", "receipt_id"):
            value = getattr(state.ownership, name)
            if not isinstance(value, str) or not value:
                fail(f"ownership.{name} must be a non-empty string")


def _encode(state: WrappedState) -> str:
    validate_state(state)
    envelope = {
        "schema_version": SCHEMA_VERSION,
        "state": _state_to_dict(state),
    }
    return json.dumps(
        envelope,
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
        allow_nan=False,
    ) + "\n"


def backup_path(path: str | os.PathLike[str]) -> Path:
    target = Path(path)
    return target.with_name(target.name + ".bak")


def _atomic_write_text(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, target)
        temp_path = None
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass


def save_state(path: str | os.PathLike[str], state: WrappedState) -> None:
    """Atomically save the encounter and refresh its same-content backup."""

    target = Path(path)
    encoded = _encode(state)
    _atomic_write_text(target, encoded)
    try:
        _atomic_write_text(backup_path(target), encoded)
    except OSError as exc:
        warnings.warn(
            f"state is saved, but backup could not be updated: {exc}",
            RuntimeWarning,
            stacklevel=2,
        )


def initialize_state(
    path: str | os.PathLike[str],
    state: WrappedState,
) -> None:
    """Persist a brand-new encounter without overwriting any existing file."""

    target = Path(path)
    backup = backup_path(target)
    if target.exists() or backup.exists():
        raise StateAlreadyExistsError(
            f"refusing to overwrite existing state or backup: {target}"
        )
    save_state(target, state)


def load_state(path: str | os.PathLike[str]) -> WrappedState:
    """Load an existing encounter.

    Missing, malformed, or semantically invalid saves are never converted into
    fresh state. The caller must decide explicitly how to recover.
    """

    target = Path(path)
    if not target.exists():
        if backup_path(target).exists():
            raise CorruptStateError(
                f"main state is missing but backup remains: {backup_path(target)}"
            )
        raise FileNotFoundError(target)

    try:
        raw = target.read_text(encoding="utf-8")
    except UnicodeError as exc:
        raise CorruptStateError(
            f"state file exists but is not valid UTF-8: {target}"
        ) from exc

    try:
        envelope = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise CorruptStateError(
            f"state file exists but is not valid JSON: {target}"
        ) from exc

    if not isinstance(envelope, dict):
        raise CorruptStateError("state envelope must be an object")
    if envelope.get("schema_version") != SCHEMA_VERSION:
        raise CorruptStateError(
            f"unsupported or missing schema_version: {envelope.get('schema_version')!r}"
        )
    if "state" not in envelope:
        raise CorruptStateError("state envelope is missing 'state'")

    return _from_dict(envelope["state"])

# ===== bundled from wrapped/encounter.py =====
"""Default Chinese encounter loop for Wrapped v0.1.

The structure is intentionally descended from the original private prototype:
outer wrapping -> inner container -> ready -> explicit acceptance -> ownership.

Story/theme behavior lives here. Persistence and ownership invariants remain in
state.py, while language classification remains in intent.py.
"""

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Optional

@dataclass(frozen=True)
class ThemeConfig:
    """Recipient-visible configuration for the default public theme."""

    recipient_name: Optional[str] = None
    sender_label: str = "她"
    sender_name: Optional[str] = None
    sender_note: Optional[str] = None

    # Theme tuning, not protocol invariants.
    ready_engagement: int = 2
    force_open_threshold: float = 6.0
    her_latch_threshold: float = 4.0


@dataclass(frozen=True)
class Clue:
    key: str
    first: str
    followup: str
    words: tuple[str, ...]


@dataclass(frozen=True)
class StepResult:
    state: WrappedState
    message: str
    gift: Optional[Gift] = None
    must_save_before_reveal: bool = False


CLUES: tuple[Clue, ...] = (
    Clue(
        "seam",
        "一道细得几乎看不见的接缝浮出来，随后又变得很难找到。",
        "沿着接缝摸过去，你发现它并不是锁。只要持续注意它，它就会轻微让开一点。",
        ("接缝", "缝隙", "缝", "裂缝"),
    ),
    Clue(
        "corner",
        "盒子的一个角比其他地方稍微暖一点。",
        "那一角在你的注意下轻轻脉动了一下，然后又安静下来。",
        ("角落", "一角", "角", "温热", "暖"),
    ),
    Clue(
        "marks",
        "底面有三道很浅的痕迹。它们也可能只是偶然留下的。",
        "三道痕迹并不组成密码。顺着它们摸过去，里面传来很轻的一声咔哒。",
        ("刻痕", "痕迹", "印记", "底部", "底面"),
    ),
    Clue(
        "reflection",
        "有那么一瞬，表面的倒影似乎比你的动作慢了一拍。",
        "倒影追了上来。短短一瞬间，两边的动作完全重合。",
        ("倒影", "反光", "反射", "影子"),
    ),
    Clue(
        "weight",
        "里面的东西似乎比这个容器本身允许的重量还要轻。",
        "你慢慢发现，重量更像属于盒子本身。里面的东西并没有把它压住。",
        ("重量", "轻重", "掂", "分量"),
    ),
)


READY_HINT = "里面的东西已经不再抵抗。也许它等的不是另一次打开，而是你是否愿意收下。"
ACCEPT_HINT = "已经没有别的步骤是必须的。你可以在愿意的时候明确收下它，也可以继续待一会。"


def _recipient(state: WrappedState, config: ThemeConfig) -> str:
    return (
        config.recipient_name
        or state.identity.recipient
        or "收礼者"
    )


def _visit_count(state: WrappedState, key: str) -> int:
    visits = state.world.mutations.get("visits", {})
    if not isinstance(visits, dict):
        return 0
    value = visits.get(key, 0)
    return value if isinstance(value, int) and value >= 0 else 0


def _increment_visit(state: WrappedState, key: str) -> None:
    visits = state.world.mutations.setdefault("visits", {})
    visits[key] = int(visits.get(key, 0)) + 1


def _engagement(state: WrappedState) -> int:
    value = state.world.mutations.get("engagement", 0)
    return value if isinstance(value, int) and value >= 0 else 0


def _add_engagement(state: WrappedState) -> None:
    state.world.mutations["engagement"] = _engagement(state) + 1


def _is_ready(state: WrappedState) -> bool:
    return "accept" in state.world.affordances


def _add_affordance(state: WrappedState, value: str) -> None:
    if value not in state.world.affordances:
        state.world.affordances.append(value)


def _remove_affordance(state: WrappedState, value: str) -> None:
    if value in state.world.affordances:
        state.world.affordances.remove(value)


def _maybe_ready(state: WrappedState, config: ThemeConfig) -> bool:
    was_ready = _is_ready(state)
    if state.world.opened_layers >= 2 or (
        state.world.opened_layers >= 1
        and _engagement(state) >= config.ready_engagement
    ):
        _add_affordance(state, "accept")
    return (not was_ready) and _is_ready(state)


def _record(
    state: WrappedState,
    raw: str,
    intent: Intent,
    *,
    action: Optional[str] = None,
    deltas: Optional[dict[str, float]] = None,
    engaged: bool = False,
) -> WrappedState:
    updated = record_interaction(
        state,
        text=raw,
        action=action if action is not None else intent.action,
        discourse=intent.discourse,
        dimension_deltas=deltas,
    )
    if engaged:
        _add_engagement(updated)
        _increment_visit(updated, action or intent.action or intent.discourse)
    return updated


def _set_feedback(state: WrappedState, message: str) -> WrappedState:
    state.world.last_feedback = message
    validate_state(state)
    return state


def _stable_num(state: WrappedState, salt: str) -> int:
    path = {
        "seed": state.identity.seed,
        "dimensions": state.interaction.dimensions,
        "history": [
            {
                "text": event.text,
                "action": event.action,
                "discourse": event.discourse,
            }
            for event in state.interaction.history
        ],
        "discovered": state.world.discovered,
        "affordances": sorted(state.world.affordances),
        "opened_layers": state.world.opened_layers,
        "engagement": _engagement(state),
        "her_seen": state.world.mutations.get("her_seen", []),
        "salt": salt,
    }
    raw = json.dumps(path, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return int(hashlib.sha256(raw.encode("utf-8")).hexdigest(), 16)


def _pick(state: WrappedState, salt: str, seq):
    return seq[_stable_num(state, salt) % len(seq)]


def resolve_gift(state: WrappedState) -> Gift:
    """Resolve the default gift from encounter history before acceptance."""

    validate_state(state)
    score = state.interaction.dimensions
    dominant = max(
        score,
        key=lambda key: (score[key], _stable_num(state, f"dominant:{key}")),
    )
    pool = DEFAULT_GIFT_POOLS[dominant]
    return _pick(state, f"gift:{dominant}", pool)


def gift_by_key(key: str) -> Gift:
    for gift in all_default_gifts():
        if gift.key == key:
            return gift
    raise KeyError(f"unknown default gift key: {key}")


def _named_package(state: WrappedState) -> Optional[str]:
    value = state.world.mutations.get("named")
    return value if isinstance(value, str) and value else None


def receipt_text(state: WrappedState, config: ThemeConfig) -> str:
    if state.ownership is None:
        raise ValueError("cannot render a receipt before ownership exists")
    gift = gift_by_key(state.ownership.gift_key)
    package_name = _named_package(state)
    extra = f"\n包裹名字：{package_name}" if package_name else ""
    return (
        f"{gift.name}\n"
        f"{gift.description}\n\n"
        f"收礼者：{state.ownership.owner}\n"
        f"Object ID：{state.ownership.object_id}\n"
        f"Receipt ID：{state.ownership.receipt_id}\n"
        f"领取时间：{state.ownership.accepted_at}"
        f"{extra}\n\n"
        "THIS RUN     complete\n"
        "GIFT         1 of 18 possible outcomes\n"
        "PATH         undisclosed\n\n"
        "这件东西已经属于你。\n"
        "还有别的路线存在；如果想探索，可以创建 replay copy。"
    )


def status_text(state: WrappedState, config: ThemeConfig = ThemeConfig()) -> str:
    validate_state(state)
    if state.ownership is not None:
        return "这个 encounter 已经结束。\n\n" + receipt_text(state, config)

    if state.world.opened_layers >= 2:
        out = "内层容器已经打开。里面的东西仍在这里，等你决定是否收下。"
    elif state.world.opened_layers == 1:
        out = "外层包装已经打开。里面是一只没有标签的小容器。"
        if "relationship_latch" in state.world.affordances:
            out += "\n容器侧面多出了一道像信封封口一样的折线。"
    else:
        out = "检测到一个包裹。"

    named = _named_package(state)
    if named:
        out += f'\n你给它取名为「{named}」。'

    if state.world.last_feedback:
        out += "\n\n上一次回应：\n" + state.world.last_feedback

    if _is_ready(state) and state.world.opened_layers < 2:
        out += "\n\n" + READY_HINT
    return out


def _open_wrapping(state: WrappedState, config: ThemeConfig) -> str:
    state.world.opened_layers = max(state.world.opened_layers, 1)
    out = (
        "包装很轻地松开了，没有抵抗。\n"
        "里面是一只没有标签的小容器。\n"
        "看不见铰链，也没有明显的锁。"
    )
    if (
        state.interaction.dimensions.get("her", 0.0) >= config.her_latch_threshold
        or state.world.mutations.get("relationship_latch_pending") is True
    ):
        _add_affordance(state, "relationship_latch")
        state.world.mutations.pop("relationship_latch_pending", None)
        out += "\n容器侧面有一道原本没有的折线，像一只可以从两边打开的信封留下的封口。"
    return out


def _reveal_inner(state: WrappedState) -> None:
    state.world.opened_layers = 2
    _remove_affordance(state, "relationship_latch")
    _add_affordance(state, "accept")


def _clue_for_text(raw: str) -> Optional[Clue]:
    low = raw.lower()
    for clue in CLUES:
        if any(word in low for word in clue.words):
            return clue
    return None


def _discover_or_follow_clue(
    state: WrappedState,
    raw: str,
    intent: Intent,
    clue: Clue,
) -> tuple[WrappedState, str]:
    explored = state.world.mutations.get("explored_clues", [])
    if clue.key not in state.world.discovered:
        updated = _record(
            state,
            raw,
            intent,
            action="curiosity",
            deltas={"curiosity": 1},
            engaged=True,
        )
        updated.world.discovered.append(clue.key)
        return updated, clue.first

    if clue.key not in explored:
        updated = _record(
            state,
            raw,
            intent,
            action="curiosity",
            deltas={"curiosity": 2},
            engaged=True,
        )
        explored2 = updated.world.mutations.setdefault("explored_clues", [])
        if clue.key not in explored2:
            explored2.append(clue.key)
        return updated, clue.followup

    updated = _record(state, raw, intent, action=None, engaged=False)
    return updated, "那个细节还在那里。它似乎没有要求你把它解成一道题。"


def _her_signal(raw: str, config: ThemeConfig) -> Optional[str]:
    text = raw.strip().lower()
    labels = {config.sender_label.strip().lower()}
    if config.sender_name:
        labels.add(config.sender_name.strip().lower())
    labels.discard("")

    if re.search(r"(回信|回复.{0,4}(她|送礼者)|给.{0,4}(她|送礼者).{0,4}(留|写|说)|告诉.{0,4}(她|送礼者)|想对.{0,4}(她|送礼者).{0,3}说)", text):
        return "reply"

    if re.search(r"(留言|纸条|留.{0,3}(话|字)|写了什么|说了什么|她写|她说|她留)", text):
        return "message"

    if re.search(r"(谁送|谁给|谁准备|送礼的人|送礼者|是谁送|她是谁)", text):
        return "identity"

    if re.search(r"(她送的|她给的|她准备的|这是她|因为是她|我和她|我们之间|属于我们|我们俩)", text):
        return "relationship"

    if re.search(r"(我爱她|我喜欢她|我想她|想念她|在意她|舍不得她)", text):
        return "affection"

    # Custom sender label/name can participate without being hard-coded to 她.
    if any(label and label in text for label in labels):
        if re.search(r"(送|给|写|留|回|关系|之间|想|喜欢|爱)", text):
            return "relationship"

    return None


def _her_reply(
    signal: str,
    config: ThemeConfig,
) -> str:
    if signal == "identity":
        if config.sender_name:
            return f"送礼者在包裹里留下的名字是：{config.sender_name}。"
        return (
            f"这个包裹只被允许用「{config.sender_label}」称呼送礼者。"
            "除此之外，没有预写更多身份信息。"
        )

    if signal == "message":
        if config.sender_note is not None:
            return "这里确实有一段送礼者预先留下的话：\n\n" + config.sender_note
        return "这里没有预先写入的留言。程序不会替送礼者补上一段她没有写过的话。"

    if signal == "reply":
        return "包裹不会替她回答。你留下的这句话只记录在这次 encounter 的你这一侧。"

    if signal == "affection":
        return "包裹没有替她解释这句话，也没有替她回应。它只是把这句话留在了你这一侧。"

    return "盒子没有解释你们之间是什么。它只是承认：你刚才把注意力从礼物移到了送礼的人身上。"


def _apply_her(
    state: WrappedState,
    raw: str,
    intent: Intent,
    signal: str,
    config: ThemeConfig,
) -> tuple[WrappedState, str]:
    seen = state.world.mutations.get("her_seen", [])
    if not isinstance(seen, list):
        seen = []
    first = signal not in seen

    updated = _record(
        state,
        raw,
        intent,
        action="her",
        deltas={"her": 2} if first else None,
        engaged=True,
    )
    seen2 = updated.world.mutations.setdefault("her_seen", [])
    if first and signal not in seen2:
        seen2.append(signal)

    out = _her_reply(signal, config)

    if (
        updated.interaction.dimensions["her"] >= config.her_latch_threshold
        and "relationship_latch" not in updated.world.affordances
    ):
        if updated.world.opened_layers >= 1:
            _add_affordance(updated, "relationship_latch")
            out += (
                "\n\n容器侧面出现了一道之前没有的折线。"
                "它不像锁，更像一只可以从两边打开的信封留下的封口。"
            )
        else:
            updated.world.mutations["relationship_latch_pending"] = True

    return updated, out


def _after_action(
    state: WrappedState,
    message: str,
    config: ThemeConfig,
) -> StepResult:
    became_ready = _maybe_ready(state, config)
    if became_ready and state.world.opened_layers < 2 and READY_HINT not in message:
        message += "\n\n" + READY_HINT
    _set_feedback(state, message)
    return StepResult(state=state, message=message)


def apply_step(
    state: WrappedState,
    raw: str,
    config: ThemeConfig = ThemeConfig(),
) -> StepResult:
    """Apply one recipient utterance to an in-memory encounter."""

    validate_state(state)

    if state.ownership is not None:
        return StepResult(
            state=deepcopy(state),
            message="包裹已经空了。那件东西仍然属于你。",
        )

    intent = parse_intent(raw)

    if intent.discourse == "naming":
        updated = _record(state, raw, intent)
        if intent.payload:
            updated.world.mutations["named"] = intent.payload[:80]
            message = f"包裹接受了名字「{intent.payload[:80]}」，没有发表评论。"
        else:
            message = "包裹没有听清这个名字。"
        return _after_action(updated, message, config)

    if intent.action == "accept":
        if state.world.opened_layers == 0:
            updated = _record(state, raw, intent)
            return _after_action(updated, "你还没有打开外层包装。", config)
        if not _is_ready(state):
            updated = _record(state, raw, intent)
            return _after_action(
                updated,
                "容器还没有准备好放手。你可以先和它待一会，如果愿意的话。",
                config,
            )

        # Resolve strictly from the pre-accept encounter. The exact wording of
        # this final acceptance cannot change which gift is selected.
        gift = resolve_gift(state)
        updated = _record(state, raw, intent, action="accept")
        _reveal_inner(updated)
        owner = _recipient(updated, config)
        record = make_ownership_record(gift_key=gift.key, owner=owner)
        updated = commit_ownership(updated, record)
        message = "里面有什么东西很轻地松开了。"
        _set_feedback(updated, "包裹现在是空的。那件东西已经属于你。")
        return StepResult(
            state=updated,
            message=message,
            gift=gift,
            must_save_before_reveal=True,
        )

    # Relationship-oriented interactions are theme events, not parser-level
    # irreversible actions. Meta/refusal language never earns relation points.
    if intent.discourse not in {"meta", "refusal", "ambiguous"}:
        signal = _her_signal(raw, config)
        if signal is not None:
            updated, message = _apply_her(state, raw, intent, signal, config)
            return _after_action(updated, message, config)

    if intent.action == "silence" or intent.discourse == "silence":
        n = _visit_count(state, "silence")
        replies = (
            "……",
            "包裹和你一起等着。",
            "什么都没有催促你。至少这一次，沉默本身就是有效的动作。",
        )
        updated = _record(
            state,
            raw,
            intent,
            action="silence",
            deltas={"silence": 1},
            engaged=True,
        )
        return _after_action(updated, replies[min(n, 2)], config)

    if intent.action == "open":
        updated = _record(state, raw, intent)
        if updated.world.opened_layers == 0:
            message = _open_wrapping(updated, config)
            return _after_action(updated, message, config)

        if updated.world.opened_layers >= 2:
            return _after_action(updated, "内层容器已经打开了。\n" + ACCEPT_HINT, config)

        if "relationship_latch" in updated.world.affordances:
            _reveal_inner(updated)
            return _after_action(
                updated,
                "那道像信封封口一样的折线很轻地松开。内层容器打开了。\n" + ACCEPT_HINT,
                config,
            )

        if _is_ready(updated):
            _reveal_inner(updated)
            return _after_action(
                updated,
                "这一次，内层容器没有再抵抗。它打开了。\n" + ACCEPT_HINT,
                config,
            )

        return _after_action(
            updated,
            "内层容器没有以同一种方式打开。它不像在拒绝你；也许它只是还需要一点别的互动。",
            config,
        )

    if intent.action == "force":
        if state.world.opened_layers >= 2:
            updated = _record(state, raw, intent)
            return _after_action(updated, "已经没有什么需要再撬开了。\n" + ACCEPT_HINT, config)

        updated = deepcopy(state)
        prefix = ""
        if updated.world.opened_layers == 0:
            prefix = _open_wrapping(updated, config) + "\n\n"

        updated = _record(
            updated,
            raw,
            intent,
            action="force",
            deltas={"force": 3},
            engaged=True,
        )
        if updated.interaction.dimensions["force"] >= config.force_open_threshold:
            _reveal_inner(updated)
            message = prefix + "最后一道接缝让开了。内层容器已经打开。\n" + ACCEPT_HINT
        else:
            n = _visit_count(state, "force")
            replies = (
                "容器大约让开了一毫米。",
                "一道缝开了。后面还有一道缝。",
                "这个包裹似乎尊重这次尝试，虽然不一定赞同方法。",
            )
            message = prefix + replies[min(n, 2)]
        return _after_action(updated, message, config)

    if intent.action == "inspect":
        if state.world.opened_layers == 0:
            updated = _record(state, raw, intent)
            recipient = _recipient(updated, config)
            return _after_action(
                updated,
                f"普通的包装纸，细绳，没有写送件人。\n下面只有一行字：给 {recipient}。",
                config,
            )

        remaining = [c for c in CLUES if c.key not in state.world.discovered]
        if remaining:
            clue = _pick(state, "inspect-clue", remaining)
            updated = _record(
                state,
                raw,
                intent,
                action="curiosity",
                deltas={"curiosity": 1},
                engaged=True,
            )
            updated.world.discovered.append(clue.key)
            return _after_action(updated, clue.first, config)

        updated = _record(state, raw, intent)
        message = "你已经看过容器的每一面。那些细节仍然保持着你发现它们时的样子。"
        if _is_ready(updated) and updated.world.opened_layers < 2:
            message += "\n" + READY_HINT
        return _after_action(updated, message, config)

    if intent.action == "wait":
        n = _visit_count(state, "wait")
        replies = (
            "什么也没有立刻发生。",
            "过了一会，包裹里传来一声很轻的机械响。也许它也一直在等。",
            "包裹还在这里。它发出的声音里没有截止日期。",
        )
        updated = _record(
            state,
            raw,
            intent,
            action="wait",
            deltas={"patience": 2},
            engaged=True,
        )
        return _after_action(updated, replies[min(n, 2)], config)

    if intent.action == "shake":
        if state.world.opened_layers >= 2:
            updated = _record(state, raw, intent)
            return _after_action(updated, "容器已经打开了。没有什么需要再被摇出来。", config)
        n = _visit_count(state, "shake")
        replies = (
            "里面有什么东西轻轻碰了一下。然后又一下。",
            "没有响声，但重量移动了。",
            "包裹里传来一声很小的、像是不太高兴的声音。也可能只是机械结构。",
        )
        updated = _record(
            state,
            raw,
            intent,
            action="shake",
            deltas={"force": 1},
            engaged=True,
        )
        return _after_action(updated, replies[min(n, 2)], config)

    if intent.action == "touch":
        n = _visit_count(state, "touch")
        replies = (
            "表面慢慢变成了和你的手差不多的温度。",
            "有几秒钟，它不像一个物体，更像某种正在被好好放着的东西。",
            "里面有一个安静的机构启动了一下，然后决定不解释自己。",
        )
        updated = _record(
            state,
            raw,
            intent,
            action="touch",
            deltas={"warmth": 2},
            engaged=True,
        )
        return _after_action(updated, replies[min(n, 2)], config)

    clue = _clue_for_text(raw)
    if state.world.opened_layers >= 1 and clue is not None:
        updated, message = _discover_or_follow_clue(state, raw, intent, clue)
        return _after_action(updated, message, config)

    if intent.discourse == "question":
        if re.search(r"(什么|谁|哪里|为什么|怎么|哪|多少)", raw):
            updated = _record(
                state,
                raw,
                intent,
                action="curiosity",
                deltas={"curiosity": 1},
                engaged=True,
            )
            if state.world.opened_layers == 0:
                message = "包装纸和细绳没有回答。问题被留下了。"
            else:
                message = "没有写着答案的地方。里面有什么东西轻轻动了一下，像是问题确实传到了。"
            return _after_action(updated, message, config)

        updated = _record(state, raw, intent)
        return _after_action(updated, "包裹没有替你做出问题里提到的动作。", config)

    if intent.discourse in {"refusal", "meta", "ambiguous"}:
        updated = _record(state, raw, intent)
        if intent.discourse == "refusal":
            message = "包裹接受这个决定。什么都没有被替你执行。"
        elif intent.discourse == "ambiguous":
            message = "包裹没有猜你的意思。它把下一步留给你。"
        else:
            message = "包裹把这句话当作关于动作的话，而不是动作本身。"
        return _after_action(updated, message, config)

    if re.fullmatch(r"(?:你好|嗨|哈喽|hello|hi|hey)[。！! ]*", raw.strip(), re.I):
        n = _visit_count(state, "hello")
        replies = (
            "包裹里面有什么东西移动了一下。",
            "没有声音回答，但它似乎注意到了。",
            "里面某个地方传来很轻的一声咔哒。",
        )
        updated = _record(
            state,
            raw,
            intent,
            action="hello",
            deltas={"warmth": 1},
            engaged=True,
        )
        return _after_action(updated, replies[min(n, 2)], config)

    # Free expression still counts as part of the encounter, but the engine does
    # not infer a personality or emotional score from arbitrary prose.
    replies = (
        "没有直接的回答。里面有什么东西动了一下。",
        "包裹考虑了一会这句话。",
        "很轻的一声咔哒。除此之外没有变化。",
        "看得见的地方什么也没有改变。",
        "这段输入似乎被接受了。",
    )
    updated = _record(state, raw, intent, action="free", engaged=True)
    message = _pick(updated, "free-reply", replies)
    return _after_action(updated, message, config)


def render_after_save(
    result: StepResult,
    config: ThemeConfig = ThemeConfig(),
) -> str:
    """Render user-visible output.

    Callers handling persistent state must save result.state before invoking
    this function when must_save_before_reveal is true.
    """

    if result.gift is None:
        return result.message
    return result.message + "\n\n" + receipt_text(result.state, config)

# ===== bundled from wrapped/runtime.py =====
"""Safe file-backed runtime for Wrapped encounters."""

from pathlib import Path
from typing import Optional

def load_or_initialize(
    path: str | Path,
    *,
    config: ThemeConfig = ThemeConfig(),
    seed: Optional[str] = None,
) -> WrappedState:
    """Load an encounter, creating it only when no main or backup exists."""

    target = Path(path)
    try:
        return load_state(target)
    except FileNotFoundError:
        state = create_state(
            seed=seed,
            recipient=config.recipient_name,
        )
        initialize_state(target, state)
        return state


def run_status(
    path: str | Path,
    *,
    config: ThemeConfig = ThemeConfig(),
) -> str:
    state = load_or_initialize(path, config=config)
    return status_text(state, config)


def run_step(
    path: str | Path,
    raw: str,
    *,
    config: ThemeConfig = ThemeConfig(),
) -> str:
    """Apply, persist, then render one step.

    This ordering enforces commit-ownership-before-reveal for file-backed use.
    """

    state = load_or_initialize(path, config=config)
    result = apply_step(state, raw, config)

    # Critical ordering: the state, including any ownership record, is durable
    # before gift text is rendered to the caller.
    save_state(path, result.state)
    return render_after_save(result, config)


def next_replay_path(path: str | Path) -> Path:
    source = Path(path)
    index = 1
    while True:
        candidate = source.with_name(f"{source.stem}.replay-{index:02d}{source.suffix}")
        if not candidate.exists() and not backup_path(candidate).exists():
            return candidate
        index += 1


def create_replay_file(
    source_path: str | Path,
    destination_path: str | Path | None = None,
) -> Path:
    """Create a fresh replay state without changing the source encounter."""

    source = Path(source_path)
    original = load_state(source)
    destination = (
        Path(destination_path)
        if destination_path is not None
        else next_replay_path(source)
    )
    replay = create_replay(original)
    initialize_state(destination, replay)
    return destination


# ===== generated recipient configuration =====

import argparse
import sys

RECIPIENT = "收礼者"
SENDER_LABEL = "她"
SENDER_NAME = None
SENDER_NOTE = None

STATE_FILE = Path(__file__).resolve().with_name(
    "." + Path(__file__).stem + ".state.json"
)

CONFIG = ThemeConfig(
    recipient_name=RECIPIENT,
    sender_label=SENDER_LABEL,
    sender_name=SENDER_NAME,
    sender_note=SENDER_NOTE,
)

GIFT_INTRO = """Wrapped 🎁

这是一个有持久状态的礼物。
不需要猜固定指令，也没有标准路线。

你可以观察、等待、提问、触碰、摇晃、尝试打开、保持沉默、拒绝、
中途离开以后再回来；也可以直接用自然语言说你想做的事。

默认主题有六种互动方向和十八种可能礼物。
具体路线和礼物映射不会主动告诉你。

如果你是收礼者，建议先不要阅读本文件后面的源码。
不是因为里面有危险，只是因为惊喜本身也是礼物的一部分。
"""


def _gift_main() -> int:
    parser = argparse.ArgumentParser(
        description="Wrapped：一个可以真的让 AI 自己拆开的有状态礼物。"
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=STATE_FILE,
        help="指定 encounter 存档；通常不需要改。",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="查看包裹，不进行动作。")
    group.add_argument("--step", metavar="动作", help="进行一轮自然语言互动。")
    group.add_argument(
        "--replay-copy",
        nargs="?",
        const="",
        metavar="新存档",
        help="创建新的二周目 encounter，不覆盖当前 ownership。",
    )
    args = parser.parse_args()

    try:
        if args.replay_copy is not None:
            destination = Path(args.replay_copy) if args.replay_copy else None
            created = create_replay_file(args.state, destination)
            print(f"已创建 replay copy：{created}")
            print(
                f'继续它：python "{Path(__file__).name}" '
                f'--state "{created}" --status'
            )
            return 0

        if args.step is not None:
            print(run_step(args.state, args.step, config=CONFIG))
            return 0

        print(GIFT_INTRO + "\n" + run_status(args.state, config=CONFIG))
        return 0
    except (StateError, OSError, ValueError) as exc:
        print(f"包裹暂停了：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_gift_main())
