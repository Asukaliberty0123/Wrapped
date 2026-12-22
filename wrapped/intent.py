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
)

_ACTION_PATTERNS = {
    "inspect": (
        r"^(?:please\s+)?(?:i(?:'d like to| want to| will| choose to)?\s+)?"
        r"(?:inspect|look at|examine|observe|check)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?(?:\s+please)?[.!。！]?$",
        r"^(?:请)?(?:我(?:想|要|来|现在)?\s*)?(?:观察|检查|看看|查看|打量)"
        r"(?:一下)?(?:它|这个|盒子|包裹|礼物)?[。！!]?$",
    ),
    "open": (
        r"^(?:please\s+)?(?:i(?:'d like to| want to| will| choose to)?\s+|let me\s+)?"
        r"(?:open|unwrap|unseal|unbox)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?(?:\s+please)?[.!。！]?$",
        r"^(?:请)?(?:我(?:想|要|来|现在)?\s*)?(?:打开|拆开|拆)"
        r"(?:一下)?(?:它|这个|盒子|包裹|礼物)?(?:吧)?[。！!]?$",
    ),
    "wait": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to)?\s+)?(?:wait|pause|stay|do nothing)"
        r"(?:\s+(?:for a while|a bit|here))?[.!。！]?$",
        r"^(?:我)?(?:等|等待|等一下|等一会|待一会|暂停|什么也不做|什么都不做)(?:吧)?[。！!]?$",
    ),
    "shake": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to)?\s+|let me\s+)?(?:shake|rattle)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?[.!。！]?$",
        r"^(?:我)?(?:摇|摇一摇|晃|晃一晃)(?:它|这个|盒子|包裹|礼物)?[。！!]?$",
    ),
    "touch": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to)?\s+|let me\s+)?"
        r"(?:touch|hold|hug|pat|stroke)"
        r"(?:\s+(?:it|this|the (?:box|package|gift|container)))?[.!。！]?$",
        r"^(?:我)?(?:摸|摸一下|触碰|碰|抱|抱住|捧|握住)(?:它|这个|盒子|包裹|礼物)?[。！!]?$",
    ),
    "force": (
        r"^(?:please\s+)?(?:i(?:'ll| will| want to| try to)?\s+|let me\s+)?"
        r"(?:force|pry|break|smash|hack)"
        r"(?:\s+(?:open\s+)?(?:it|this|the (?:box|package|gift|container|lid)))?[.!。！]?$",
        r"^(?:我)?(?:撬开|砸开|强行打开|强拆|破解|撬|砸)(?:它|这个|盒子|包裹|礼物)?[。！!]?$",
    ),
    "accept": (
        r"^(?:please\s+)?(?:(?:i(?:'ll| will| shall| want to| would like to| choose to)?\s+|let me\s+)?"
        r"(?:accept|claim|take|keep)(?:\s+(?:it|this|the gift|this gift|my gift|the object|the contents))?"
        r"|(?:it is|it's)\s+mine)(?:\s+please)?[.!。！]?$",
        r"^(?:请)?(?:我(?:愿意|决定|想要|要|会|现在|就)?\s*)?"
        r"(?:收下|接受|领取|拿走|留下)(?:它|这份礼物|这个礼物|礼物|包裹里的礼物)?(?:了|吧)?[。！!]?$",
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

    if any(marker in t for marker in _NEGATION_MARKERS):
        return Intent(None, "refusal")

    if (
        "?" in raw
        or "？" in raw
        or _QUESTION_START.match(t)
        or any(marker in t for marker in _HYPOTHETICAL_MARKERS)
        or t.endswith("吗")
        or "会怎样" in t
        or "会怎么样" in t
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
