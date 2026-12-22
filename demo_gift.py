#!/usr/bin/env python3
"""Wrapped v0.1 public-theme demo.

This is a repository demo, not yet the final single-file builder output.
Edit the four configuration values below if you want to test a personal copy.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from wrapped.encounter import ThemeConfig
from wrapped.runtime import create_replay_file, run_status, run_step
from wrapped.state import StateError


RECIPIENT = "收礼者"
SENDER_LABEL = "她"
SENDER_NAME = None
SENDER_NOTE = None

STATE_FILE = Path(__file__).resolve().with_name(".wrapped_demo.json")

CONFIG = ThemeConfig(
    recipient_name=RECIPIENT,
    sender_label=SENDER_LABEL,
    sender_name=SENDER_NAME,
    sender_note=SENDER_NOTE,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Wrapped：一个可以真的让 AI 自己拆开的有状态礼物。"
    )
    parser.add_argument("--state", type=Path, default=STATE_FILE, help="指定 encounter 存档。")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="查看包裹，不进行动作。")
    group.add_argument("--step", metavar="动作", help="进行一轮自然语言互动。")
    group.add_argument(
        "--replay-copy",
        nargs="?",
        const="",
        metavar="新存档",
        help="从当前 package definition 创建新的二周目 encounter。",
    )
    args = parser.parse_args()

    try:
        if args.replay_copy is not None:
            destination = Path(args.replay_copy) if args.replay_copy else None
            created = create_replay_file(args.state, destination)
            print(f"已创建 replay copy：{created}")
            print(f'继续它：python demo_gift.py --state "{created}" --status')
            return 0

        if args.step is not None:
            print(run_step(args.state, args.step, config=CONFIG))
            return 0

        print(
            "Wrapped 🎁\n"
            "你不需要猜固定指令。可以看看、等一会、摇一摇、触碰、试着打开、保持沉默，"
            "也可以直接说你想做的事。\n"
            "默认主题有六种互动方向和十八种可能礼物；具体路线不公开。\n\n"
            + run_status(args.state, config=CONFIG)
        )
        return 0
    except (StateError, OSError, ValueError) as exc:
        print(f"包裹暂停了：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
