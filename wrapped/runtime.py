"""Safe file-backed runtime for Wrapped encounters."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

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
