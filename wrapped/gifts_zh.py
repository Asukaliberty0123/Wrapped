"""默认公开主题的中文礼物池。

这 18 件礼物是 v0.1 的测试默认池。它们按六种互动方向各三件组织，
但 recipient-facing runtime 不应公开具体的 dimension -> gift 映射。
"""

from __future__ import annotations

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
