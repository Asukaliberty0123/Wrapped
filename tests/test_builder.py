"""Single-file builder tests."""

from pathlib import Path
import subprocess
import sys

from make_gift import build_single_file


def test_builder_emits_compilable_standalone_file(tmp_path):
    content = build_single_file(
        recipient="测试模型",
        sender_label="她",
        sender_name="测试送礼者",
        sender_note="这是一句真的写进去的话。",
    )

    compile(content, "<gift>", "exec")
    assert "from .gifts_zh import" not in content
    assert "from .intent import" not in content
    assert "from .state import" not in content
    assert "from .encounter import" not in content

    gift = tmp_path / "gift.py"
    gift.write_text(content, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(gift), "--status"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "检测到一个包裹" in result.stdout
    assert (tmp_path / ".gift.state.json").exists()
    assert (tmp_path / ".gift.state.json.bak").exists()


def test_generated_file_can_finish_one_full_encounter_without_repo_package(tmp_path):
    gift = tmp_path / "only_this_file.py"
    gift.write_text(
        build_single_file(recipient="独立测试模型"),
        encoding="utf-8",
    )

    def run(*args):
        result = subprocess.run(
            [sys.executable, str(gift), *args],
            cwd=tmp_path,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout

    assert "检测到一个包裹" in run("--status")
    assert "没有标签的小容器" in run("--step", "打开它")
    run("--step", "等一会")
    run("--step", "我摸摸它")
    final = run("--step", "我正式收下这件礼物")

    assert "THIS RUN     complete" in final
    assert "1 of 18 possible outcomes" in final
    assert "这件东西已经属于你" in final

    again = run("--status")
    assert "这个 encounter 已经结束" in again
    assert "这件东西已经属于你" in again


def test_generated_acceptance_still_requires_explicit_accept(tmp_path):
    gift = tmp_path / "gift.py"
    gift.write_text(
        build_single_file(recipient="测试模型"),
        encoding="utf-8",
    )

    def run(text):
        result = subprocess.run(
            [sys.executable, str(gift), "--step", text],
            cwd=tmp_path,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout

    run("打开它")
    run("等一会")
    run("我摸摸它")
    desire = run("我想要这个礼物")

    assert "THIS RUN     complete" not in desire
    assert "这件东西已经属于你" not in desire


def test_generated_replay_copy_is_a_separate_file(tmp_path):
    gift = tmp_path / "gift.py"
    gift.write_text(
        build_single_file(recipient="测试模型"),
        encoding="utf-8",
    )

    first = subprocess.run(
        [sys.executable, str(gift), "--status"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert first.returncode == 0, first.stderr

    replay = subprocess.run(
        [sys.executable, str(gift), "--replay-copy"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert replay.returncode == 0, replay.stderr
    assert (tmp_path / ".gift.state.replay-01.json").exists()
    assert (tmp_path / ".gift.state.replay-01.json.bak").exists()


def test_committed_ready_to_share_gift_is_standalone(tmp_path):
    source = Path(__file__).resolve().parents[1] / "gift_for_someone.py"
    gift = tmp_path / "gift_for_someone.py"
    gift.write_bytes(source.read_bytes())

    result = subprocess.run(
        [sys.executable, str(gift), "--status"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "检测到一个包裹" in result.stdout
    assert (tmp_path / ".gift_for_someone.state.json").exists()


def test_builder_cli_default_output_does_not_overwrite_committed_generic(tmp_path):
    script = Path(__file__).resolve().parents[1] / "make_gift.py"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "--recipient",
            "测试模型",
            "--sender-label",
            "她",
            "--yes",
        ],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    generated = tmp_path / "my_wrapped_gift.py"
    assert generated.exists()

    status = subprocess.run(
        [sys.executable, str(generated), "--status"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert status.returncode == 0, status.stderr
    assert "检测到一个包裹" in status.stdout


def test_fixed_builder_always_delivers_sender_authored_gift(tmp_path):
    gift = tmp_path / "fixed.py"
    gift.write_text(
        build_single_file(
            recipient="测试模型",
            gift_mode="fixed",
            custom_gifts=(("一枚月亮", "这是送礼者亲自决定要送的那一枚。"),),
        ),
        encoding="utf-8",
    )

    def run(text):
        result = subprocess.run(
            [sys.executable, str(gift), "--step", text],
            cwd=tmp_path,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout

    run("打开它")
    run("等一会")
    run("我摸摸它")
    final = run("我收下它")
    assert "一枚月亮" in final
    assert "这是送礼者亲自决定要送的那一枚。" in final
    assert "1 of 1 possible outcomes" in final


def test_curated_builder_only_delivers_from_sender_pool(tmp_path):
    candidates = (
        ("礼物甲", "甲的描述"),
        ("礼物乙", "乙的描述"),
        ("礼物丙", "丙的描述"),
    )
    content = build_single_file(
        recipient="测试模型",
        gift_mode="curated",
        custom_gifts=candidates,
    )

    for index, route in enumerate(
        [
            ("打开它", "等一会", "我摸摸它"),
            ("打开它", "我试试掰开盖子", "我试试掰开盖子"),
            ("打开它", "等一会", "我摸摸它"),
        ],
        start=1,
    ):
        folder = tmp_path / f"run-{index}"
        folder.mkdir()
        gift = folder / "curated.py"
        gift.write_text(content, encoding="utf-8")

        for action in route:
            result = subprocess.run(
                [sys.executable, str(gift), "--step", action],
                cwd=folder,
                text=True,
                capture_output=True,
                check=False,
            )
            assert result.returncode == 0, result.stderr

        final = subprocess.run(
            [sys.executable, str(gift), "--step", "我明确收下它"],
            cwd=folder,
            text=True,
            capture_output=True,
            check=False,
        )
        assert final.returncode == 0, final.stderr
        assert "THIS RUN     complete" in final.stdout, (
            f"route {index} did not reach ownership:\n{final.stdout}"
        )
        assert any(name in final.stdout for name, _ in candidates), final.stdout
        assert "1 of 3 possible outcomes" in final.stdout


def test_builder_rejects_invalid_custom_gift_counts():
    import pytest

    with pytest.raises(ValueError):
        build_single_file(
            recipient="测试模型",
            gift_mode="fixed",
            custom_gifts=(),
        )

    with pytest.raises(ValueError):
        build_single_file(
            recipient="测试模型",
            gift_mode="curated",
            custom_gifts=(("甲", "甲"), ("乙", "乙")),
        )
