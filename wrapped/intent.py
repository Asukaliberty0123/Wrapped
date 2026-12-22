"""Conservative natural-language intent parsing for Wrapped.

The parser is intentionally asymmetric: a false negative can ask the recipient
to rephrase, while a false positive may mutate persistent state or transfer
ownership. Mentioning an action is therefore not enough to execute it.
"""

from __future__ import annotations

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
    "拒绝",
    "我拒绝",
    "i refuse",
    "refuse",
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
        r"^(?:请)?(?:那|那么)?(?:我(?:(?:愿意|决定|要|会|现在|就|正式|明确|选择)\s*)*)?"
        r"(?:收下|接受|领取|拿走)(?:它|这份礼物|这个礼物|这件礼物|礼物|包裹里的礼物|这个东西)?(?:了|吧)?[。！!]?$",
        r"^(?:请)?(?:那|那么)?(?:我(?:(?:愿意|决定|要|会|现在|就|正式|明确|选择)\s*)*)?"
        r"留下(?:它|这份礼物|这个礼物|这件礼物|礼物|包裹里的礼物|这个东西)(?:了|吧)?[。！!]?$",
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
