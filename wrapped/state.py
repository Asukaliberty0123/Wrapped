"""Persistent state model for Wrapped.

This module deliberately contains no story logic. Its job is bookkeeping:
state survives restarts, corrupted saves never become fresh packages silently,
ownership cannot be overwritten, and replay copies form new encounter lineages.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import hmac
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


def _state_checksum(payload: dict[str, Any]) -> str:
    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def _encode(state: WrappedState) -> str:
    validate_state(state)
    payload = _state_to_dict(state)
    envelope = {
        "schema_version": SCHEMA_VERSION,
        "state": payload,
        "checksum": _state_checksum(payload),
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

    checksum = envelope.get("checksum")
    if checksum is not None:
        if not isinstance(checksum, str) or not checksum.startswith("sha256:"):
            raise CorruptStateError("state checksum has an invalid format")
        try:
            expected = _state_checksum(_expect_dict(envelope["state"], "state"))
        except (TypeError, ValueError) as exc:
            raise CorruptStateError("state cannot be checksummed") from exc
        if not hmac.compare_digest(checksum, expected):
            raise CorruptStateError("state checksum mismatch")

    return _from_dict(envelope["state"])
