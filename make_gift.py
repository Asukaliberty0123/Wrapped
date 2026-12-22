#!/usr/bin/env python3
"""Build one self-contained Wrapped gift file.

The generated gift contains the current public-theme engine inline. It does not
import the local wrapped package and can be handed to a recipient by itself.
"""

from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path
import sys
import tempfile
from typing import Optional


ROOT = Path(__file__).resolve().parent
MODULES = (
    "wrapped/gifts_zh.py",
    "wrapped/intent.py",
    "wrapped/state.py",
    "wrapped/encounter.py",
    "wrapped/runtime.py",
)
DEFAULT_OUTPUT = Path("my_wrapped_gift.py")


def _strip_bundle_imports(source: str, *, filename: str) -> str:
    """Remove imports that become invalid/redundant inside the single-file bundle."""

    tree = ast.parse(source, filename=filename)
    lines = source.splitlines(keepends=True)
    remove: set[int] = set()

    for node in tree.body:
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module == "__future__" or node.level > 0:
            end = getattr(node, "end_lineno", node.lineno)
            remove.update(range(node.lineno - 1, end))

    return "".join(
        "\n" if index in remove and line.endswith("\n") else ("" if index in remove else line)
        for index, line in enumerate(lines)
    )


def _read_engine(root: Path = ROOT) -> str:
    pieces: list[str] = []
    for relative in MODULES:
        path = root / relative
        if not path.exists():
            raise FileNotFoundError(
                f"缺少构建所需源码：{relative}。请在完整 Wrapped 仓库里运行 make_gift.py。"
            )
        source = path.read_text(encoding="utf-8")
        pieces.append(
            f"\n# ===== bundled from {relative} =====\n"
            + _strip_bundle_imports(source, filename=relative).rstrip()
            + "\n"
        )
    return "".join(pieces)


def _generated_cli(
    *,
    recipient: str,
    sender_label: str,
    sender_name: Optional[str],
    sender_note: Optional[str],
    gift_mode: str,
    custom_gifts: tuple[tuple[str, str], ...],
) -> str:
    return f'''
# ===== generated recipient configuration =====

import argparse
import sys

RECIPIENT = {recipient!r}
SENDER_LABEL = {sender_label!r}
SENDER_NAME = {sender_name!r}
SENDER_NOTE = {sender_note!r}
GIFT_MODE = {gift_mode!r}
CUSTOM_GIFTS = tuple(
    Gift(f"sender-{{index:02d}}", name, description)
    for index, (name, description) in enumerate({custom_gifts!r}, start=1)
)

STATE_FILE = Path(__file__).resolve().with_name(
    "." + Path(__file__).stem + ".state.json"
)

CONFIG = ThemeConfig(
    recipient_name=RECIPIENT,
    sender_label=SENDER_LABEL,
    sender_name=SENDER_NAME,
    sender_note=SENDER_NOTE,
    gift_mode=GIFT_MODE,
    custom_gifts=CUSTOM_GIFTS,
)

GIFT_INTRO = """Wrapped 🎁

这是一个有持久状态的礼物。
不需要猜固定指令，也没有标准路线。

你可以观察、等待、提问、触碰、摇晃、尝试打开、保持沉默、拒绝、
中途离开以后再回来；也可以直接用自然语言说你想做的事。

这个包裹有六种互动方向。
礼物由送礼者预先决定候选范围；具体路线不会主动告诉你。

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
            print(f"已创建 replay copy：{{created}}")
            print(
                f'继续它：python "{{Path(__file__).name}}" '
                f'--state "{{created}}" --status'
            )
            return 0

        if args.step is not None:
            print(run_step(args.state, args.step, config=CONFIG))
            return 0

        print(GIFT_INTRO + "\\n" + run_status(args.state, config=CONFIG))
        return 0
    except (StateError, OSError, ValueError) as exc:
        print(f"包裹暂停了：{{exc}}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_gift_main())
'''


def build_single_file(
    *,
    recipient: str,
    sender_label: str = "她",
    sender_name: Optional[str] = None,
    sender_note: Optional[str] = None,
    gift_mode: str = "procedural",
    custom_gifts: tuple[tuple[str, str], ...] = (),
    root: Path = ROOT,
) -> str:
    recipient = recipient.strip()
    sender_label = sender_label.strip() or "她"
    sender_name = sender_name.strip() if sender_name else None
    sender_note = sender_note if sender_note not in ("", None) else None

    if not recipient:
        raise ValueError("recipient 不能为空。")
    if gift_mode not in {"procedural", "fixed", "curated"}:
        raise ValueError("gift_mode 必须是 procedural / fixed / curated。")
    if gift_mode == "fixed" and len(custom_gifts) != 1:
        raise ValueError("fixed 模式必须正好提供 1 件礼物。")
    if gift_mode == "curated" and not 3 <= len(custom_gifts) <= 20:
        raise ValueError("curated 模式必须提供 3～20 件礼物。")
    if gift_mode == "procedural" and custom_gifts:
        raise ValueError("procedural 模式不应附带 custom_gifts。")
    for name, description in custom_gifts:
        if not name.strip() or not description.strip():
            raise ValueError("每件自定义礼物都必须同时有名称和描述。")

    header = '''#!/usr/bin/env python3
"""A self-contained Wrapped gift.

Generated by make_gift.py. The recipient only needs this file and Python 3.11+.
The program creates its own state and .bak files beside itself.
"""

from __future__ import annotations

'''
    content = (
        header
        + _read_engine(root)
        + _generated_cli(
            recipient=recipient,
            sender_label=sender_label,
            sender_name=sender_name,
            sender_note=sender_note,
            gift_mode=gift_mode,
            custom_gifts=custom_gifts,
        )
    )

    # Refuse to emit a syntactically broken present.
    compile(content, "<generated Wrapped gift>", "exec")

    if "from .gifts_zh import" in content or "from .intent import" in content:
        raise RuntimeError("bundle still contains internal relative imports")
    if "from .state import" in content or "from .encounter import" in content:
        raise RuntimeError("bundle still contains internal relative imports")

    return content


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        temp_path = None
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _ask(prompt: str, default: Optional[str] = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    answer = input(prompt + suffix + "：").strip()
    if answer:
        return answer
    return default or ""


def _interactive_values(args) -> tuple[str, str, Optional[str], Optional[str]]:
    recipient = args.recipient or _ask("收礼者叫什么")
    while not recipient.strip():
        print("收礼者名字不能为空。")
        recipient = _ask("收礼者叫什么")

    sender_label = args.sender_label or _ask(
        "收礼者平时怎样称呼你（例如 她 / 他 / TA / 鳥）",
        "她",
    )

    sender_name = args.sender_name
    if sender_name is None:
        if sys.stdin.isatty():
            sender_name = _ask(
                "要不要在包裹里留下你的名字？不想留就直接回车",
                "",
            ) or None
        else:
            sender_name = None

    sender_note = args.note
    if args.note_file:
        sender_note = Path(args.note_file).read_text(encoding="utf-8").rstrip("\n")
    elif sender_note is None:
        if sys.stdin.isatty():
            sender_note = _ask(
                "要不要留一句真的由你写的话？不想留就直接回车",
                "",
            ) or None
        else:
            sender_note = None

    return recipient, sender_label, sender_name, sender_note



def _ask_gift(prompt_index: Optional[int] = None) -> tuple[str, str]:
    prefix = f"第 {prompt_index} 件" if prompt_index is not None else "这件"
    name = _ask(f"{prefix}礼物叫什么")
    while not name.strip():
        print("礼物名称不能为空。")
        name = _ask(f"{prefix}礼物叫什么")
    description = _ask(f"怎样描述{prefix}礼物")
    while not description.strip():
        print("礼物描述不能为空。")
        description = _ask(f"怎样描述{prefix}礼物")
    return name, description


def _interactive_gifts(args) -> tuple[str, tuple[tuple[str, str], ...]]:
    mode = args.mode
    if mode is None:
        if sys.stdin.isatty():
            print(
                "\n你想送哪一种？\n"
                "  1. Procedural：使用默认 18 件，让互动路径决定结果\n"
                "  2. Fixed：我已经知道要送哪 1 件\n"
                "  3. Curated：我挑 3～20 件，让互动路径从中决定 1 件"
            )
            choice = _ask("选择 1 / 2 / 3", "1").lower()
            mode = {
                "1": "procedural",
                "2": "fixed",
                "3": "curated",
                "procedural": "procedural",
                "fixed": "fixed",
                "curated": "curated",
            }.get(choice)
            if mode is None:
                raise ValueError("礼物模式请选择 1 / 2 / 3。")
        else:
            mode = "procedural"

    if mode == "procedural":
        return mode, ()

    if args.gift:
        gifts = []
        for raw in args.gift:
            if "::" not in raw:
                raise ValueError('--gift 格式必须是 "名称::描述"。')
            name, description = raw.split("::", 1)
            gifts.append((name.strip(), description.strip()))
        return mode, tuple(gifts)

    if not sys.stdin.isatty():
        raise ValueError(f"{mode} 模式在非交互运行时需要使用 --gift 提供礼物。")

    if mode == "fixed":
        return mode, (_ask_gift(),)

    count_raw = _ask("候选池里准备放几件礼物（3～20）", "3")
    try:
        count = int(count_raw)
    except ValueError as exc:
        raise ValueError("候选礼物数量必须是整数。") from exc
    if not 3 <= count <= 20:
        raise ValueError("Curated 候选池必须有 3～20 件礼物。")
    return mode, tuple(_ask_gift(index) for index in range(1, count + 1))


def _privacy_preview(
    *,
    recipient: str,
    sender_label: str,
    sender_name: Optional[str],
    sender_note: Optional[str],
    output: Path,
    gift_mode: str,
    custom_gifts: tuple[tuple[str, str], ...],
) -> None:
    print("\n—— 导出前检查 ——")
    print(f"收礼者：{recipient}")
    print(f"对你的称呼：{sender_label}")
    print(f"你的名字：{sender_name if sender_name is not None else '（不写入）'}")
    print("留言：")
    print(sender_note if sender_note is not None else "（不写入）")
    print(f"礼物模式：{gift_mode}")
    if gift_mode == "procedural":
        print("礼物：默认中文 18 件测试池")
    else:
        print("礼物：")
        for index, (name, description) in enumerate(custom_gifts, start=1):
            print(f"  {index}. {name} —— {description}")
    print(f"输出文件：{output}")
    print(
        "\n上面这些 recipient / sender 信息会真的写进生成文件。"
        "礼物运行时不会替你新增没写过的私人表态。"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="把 Wrapped 默认主题打包成一个可以单独送出去的 .py 礼物。"
    )
    parser.add_argument("--recipient", help="收礼者显示名。省略则交互询问。")
    parser.add_argument("--sender-label", help="收礼者对 sender 的称呼；默认交互询问。")
    parser.add_argument("--sender-name", help="可选：真正写入包裹的 sender 名字。")
    parser.add_argument("--note", help="可选：真正写入包裹的一句 sender 留言。")
    parser.add_argument("--note-file", help="可选：从 UTF-8 文本文件读取 sender 留言。")
    parser.add_argument(
        "--mode",
        choices=("procedural", "fixed", "curated"),
        help="礼物模式。省略则在交互模式询问；非交互默认 procedural。",
    )
    parser.add_argument(
        "--gift",
        action="append",
        help='Fixed/Curated 自定义礼物，可重复使用。格式："名称::描述"。',
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="输出的单文件礼物路径（默认 my_wrapped_gift.py）。",
    )
    parser.add_argument("--yes", action="store_true", help="跳过导出前确认。")
    parser.add_argument("--force", action="store_true", help="允许覆盖已有输出文件。")
    args = parser.parse_args()

    if args.note is not None and args.note_file is not None:
        parser.error("--note 和 --note-file 不能同时使用")

    try:
        recipient, sender_label, sender_name, sender_note = _interactive_values(args)
        gift_mode, custom_gifts = _interactive_gifts(args)
        output = args.output.resolve()

        if output.exists() and not args.force:
            raise FileExistsError(
                f"输出文件已经存在：{output}\n"
                "为了不覆盖旧礼物，builder 已停止。需要覆盖时显式加 --force。"
            )

        _privacy_preview(
            recipient=recipient,
            sender_label=sender_label,
            sender_name=sender_name,
            sender_note=sender_note,
            output=output,
            gift_mode=gift_mode,
            custom_gifts=custom_gifts,
        )

        if not args.yes:
            confirm = input("\n确认生成？输入 y / yes 继续：").strip().lower()
            if confirm not in {"y", "yes"}:
                print("没有生成文件。")
                return 0

        content = build_single_file(
            recipient=recipient,
            sender_label=sender_label,
            sender_name=sender_name,
            sender_note=sender_note,
            gift_mode=gift_mode,
            custom_gifts=custom_gifts,
        )
        _atomic_write(output, content)

        print("\n🎁 已生成单文件礼物：")
        print(output)
        print("\n先自己做一个最小检查：")
        print(f'python "{output.name}" --status')
        print("\n真正送出去时，只需要把这一个 .py 文件交给收礼者。")
        print("它之后生成的 .state.json / .bak 是收礼者自己的 encounter 记录，不需要预先打包。")
        return 0

    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Builder 停止：{exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
