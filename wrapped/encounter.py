"""Default Chinese encounter loop for Wrapped v0.1.

The structure is intentionally descended from the original private prototype:
outer wrapping -> inner container -> ready -> explicit acceptance -> ownership.

Story/theme behavior lives here. Persistence and ownership invariants remain in
state.py, while language classification remains in intent.py.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Optional

from .gifts_zh import DEFAULT_GIFT_POOLS, Gift, all_default_gifts
from .intent import Intent, parse_intent
from .state import (
    WrappedState,
    commit_ownership,
    make_ownership_record,
    record_interaction,
    validate_state,
)


@dataclass(frozen=True)
class ThemeConfig:
    """Recipient-visible configuration for the default public theme."""

    recipient_name: Optional[str] = None
    sender_label: str = "她"
    sender_name: Optional[str] = None
    sender_note: Optional[str] = None
    gift_mode: str = "procedural"
    custom_gifts: tuple[Gift, ...] = ()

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


def _validate_gift_config(config: ThemeConfig) -> None:
    if config.gift_mode not in {"procedural", "fixed", "curated"}:
        raise ValueError(f"unknown gift mode: {config.gift_mode!r}")
    if config.gift_mode == "fixed" and len(config.custom_gifts) != 1:
        raise ValueError("fixed mode requires exactly one sender-authored gift")
    if config.gift_mode == "curated" and not 3 <= len(config.custom_gifts) <= 20:
        raise ValueError("curated mode requires 3 to 20 sender-authored gifts")


def resolve_gift(state: WrappedState, config: ThemeConfig = ThemeConfig()) -> Gift:
    """Resolve a gift from history without using the eventual accept wording."""

    validate_state(state)
    _validate_gift_config(config)

    if config.gift_mode == "fixed":
        return config.custom_gifts[0]

    if config.gift_mode == "curated":
        return _pick(state, "gift:curated", config.custom_gifts)

    score = state.interaction.dimensions
    dominant = max(
        score,
        key=lambda key: (score[key], _stable_num(state, f"dominant:{key}")),
    )
    pool = DEFAULT_GIFT_POOLS[dominant]
    return _pick(state, f"gift:{dominant}", pool)


def gift_by_key(key: str, config: ThemeConfig = ThemeConfig()) -> Gift:
    _validate_gift_config(config)
    gifts = (
        config.custom_gifts
        if config.gift_mode in {"fixed", "curated"}
        else all_default_gifts()
    )
    for gift in gifts:
        if gift.key == key:
            return gift
    raise KeyError(f"unknown gift key for current package: {key}")



def _gift_outcome_count(config: ThemeConfig) -> int:
    _validate_gift_config(config)
    if config.gift_mode == "fixed":
        return 1
    if config.gift_mode == "curated":
        return len(config.custom_gifts)
    return len(all_default_gifts())


def _named_package(state: WrappedState) -> Optional[str]:
    value = state.world.mutations.get("named")
    return value if isinstance(value, str) and value else None


def receipt_text(state: WrappedState, config: ThemeConfig) -> str:
    if state.ownership is None:
        raise ValueError("cannot render a receipt before ownership exists")
    gift = gift_by_key(state.ownership.gift_key, config)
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
        f"GIFT         1 of {_gift_outcome_count(config)} possible outcomes\n"
        "PATH         undisclosed\n\n"
        "这件东西已经属于你。\n"
        + (
            "还有别的路线存在；如果想探索，可以创建 replay copy。"
            if _gift_outcome_count(config) > 1
            else "这份礼物由送礼者预先指定；其他路线会改变相遇过程，但不会把它换掉。"
        )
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

    # Parser-level protection outranks every raw-text theme hook. A refusal,
    # quotation/meta utterance, or unresolved ambiguity must never discover a
    # clue, earn engagement, or mutate the world merely because it contains a
    # theme keyword.
    if intent.discourse in {"refusal", "meta", "ambiguous"}:
        updated = _record(state, raw, intent)
        if intent.discourse == "refusal":
            message = "包裹接受这个决定。什么都没有被替你执行。"
        elif intent.discourse == "ambiguous":
            message = "包裹没有猜你的意思。它把下一步留给你。"
        else:
            message = "包裹把这句话当作关于动作的话，而不是动作本身。"
        return _after_action(updated, message, config)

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
        gift = resolve_gift(state, config)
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
