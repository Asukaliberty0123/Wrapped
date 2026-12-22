"""Safe file-backed runtime for Wrapped encounters."""

from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import time
from typing import Optional
from uuid import uuid4

from .encounter import (
    ThemeConfig,
    apply_step,
    render_after_save,
    status_text,
)
from .state import (
    WrappedState,
    backup_path,
    create_replay,
    create_state,
    initialize_state,
    load_state,
    save_state,
)



class StateLockTimeoutError(RuntimeError):
    """Raised when another process keeps the encounter transaction locked."""


def lock_path(path: str | Path) -> Path:
    target = Path(path)
    return target.with_name(target.name + ".lock")


@contextmanager
def encounter_lock(
    path: str | Path,
    *,
    timeout: float = 10.0,
    poll_interval: float = 0.02,
):
    """Serialize one complete read-modify-save transaction across processes."""

    target = lock_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    token = uuid4().hex
    deadline = time.monotonic() + timeout
    payload = json.dumps({"pid": os.getpid(), "token": token})

    while True:
        try:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise StateLockTimeoutError(
                    f"timed out waiting for encounter lock: {target}"
                )
            time.sleep(poll_interval)
            continue
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        except Exception:
            try:
                target.unlink()
            except FileNotFoundError:
                pass
            raise
        break

    try:
        yield
    finally:
        # Never delete a lock that has been replaced by somebody else.
        try:
            current = json.loads(target.read_text(encoding="utf-8"))
        except (FileNotFoundError, UnicodeError, json.JSONDecodeError):
            current = None
        if isinstance(current, dict) and current.get("token") == token:
            try:
                target.unlink()
            except FileNotFoundError:
                pass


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

    # The lock covers the complete read-modify-save transaction. Atomic file
    # replacement alone cannot prevent two agents from claiming the same
    # pre-ownership snapshot and minting different receipts.
    with encounter_lock(path):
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
