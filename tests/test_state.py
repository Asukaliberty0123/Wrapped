"""Persistent-state invariants for Wrapped."""

from copy import deepcopy
import json

import pytest

from wrapped.state import (
    DEFAULT_DIMENSIONS,
    CorruptStateError,
    OwnershipConflictError,
    StateAlreadyExistsError,
    commit_ownership,
    create_replay,
    create_state,
    initialize_state,
    load_state,
    make_ownership_record,
    record_interaction,
    save_state,
)


def seeded_state():
    return create_state(
        definition_id="def-test",
        package_id="pkg-first",
        encounter_id="enc-first",
        seed="seed-first",
        recipient="Recipient",
    )


def test_default_state_exposes_six_named_dimensions():
    state = seeded_state()
    assert tuple(state.interaction.dimensions) == DEFAULT_DIMENSIONS
    assert set(state.interaction.dimensions.values()) == {0.0}


def test_round_trip_preserves_interaction_and_unicode(tmp_path):
    state = record_interaction(
        seeded_state(),
        text="我先看看它",
        action="inspect",
        discourse="action",
        dimension_deltas={"curiosity": 1.5, "her": 0.5},
        created_at="2026-12-22T00:00:00+00:00",
    )
    path = tmp_path / "state.json"
    save_state(path, state)

    loaded = load_state(path)
    assert loaded == state
    assert loaded.interaction.dimensions["curiosity"] == 1.5
    assert loaded.interaction.history[0].text == "我先看看它"


def test_missing_state_is_not_auto_created(tmp_path):
    path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        load_state(path)
    assert not path.exists()


def test_corrupt_state_is_not_silently_reset_or_modified(tmp_path):
    path = tmp_path / "state.json"
    damaged = b'{"schema_version": 1, "state": {"identity": '
    path.write_bytes(damaged)

    with pytest.raises(CorruptStateError):
        load_state(path)

    assert path.read_bytes() == damaged


def test_semantically_invalid_json_is_corrupt(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(
        json.dumps({"schema_version": 1, "state": {"identity": {}}}),
        encoding="utf-8",
    )
    with pytest.raises(CorruptStateError):
        load_state(path)


def test_initialize_refuses_to_overwrite_existing_encounter(tmp_path):
    path = tmp_path / "state.json"
    original = seeded_state()
    initialize_state(path, original)
    before = path.read_bytes()

    with pytest.raises(StateAlreadyExistsError):
        initialize_state(path, create_state())

    assert path.read_bytes() == before
    assert load_state(path) == original


def test_replay_is_a_new_encounter_and_does_not_mutate_original():
    original = record_interaction(
        seeded_state(),
        text="open it",
        action="open",
        discourse="action",
        dimension_deltas={"curiosity": 2, "force": 1},
        created_at="2026-12-22T00:00:00+00:00",
    )
    record = make_ownership_record(
        gift_key="gift-07",
        owner="Recipient",
        object_id="obj-original",
        receipt_id="receipt-original",
        accepted_at="2026-12-22T00:01:00+00:00",
    )
    original = commit_ownership(original, record)
    snapshot = deepcopy(original)

    replay = create_replay(
        original,
        package_id="pkg-replay",
        encounter_id="enc-replay",
    )

    assert original == snapshot
    assert replay.identity.definition_id == original.identity.definition_id
    assert replay.identity.package_id != original.identity.package_id
    assert replay.identity.encounter_id != original.identity.encounter_id
    assert replay.identity.replay_of == original.identity.package_id
    assert replay.identity.replay_generation == 1
    assert replay.identity.seed != original.identity.seed
    assert replay.interaction.turn == 0
    assert replay.interaction.history == []
    assert set(replay.interaction.dimensions.values()) == {0.0}
    assert replay.ownership is None


def test_replay_of_replay_keeps_lineage_without_rewriting_parent():
    first = seeded_state()
    second = create_replay(
        first, package_id="pkg-second", encounter_id="enc-second"
    )
    third = create_replay(
        second, package_id="pkg-third", encounter_id="enc-third"
    )

    assert second.identity.replay_of == "pkg-first"
    assert third.identity.replay_of == "pkg-second"
    assert third.identity.replay_generation == 2


def test_ownership_commit_is_idempotent_for_same_record():
    state = seeded_state()
    record = make_ownership_record(
        gift_key="gift-01",
        owner="Recipient",
        object_id="obj-01",
        receipt_id="receipt-01",
        accepted_at="2026-12-22T00:00:00+00:00",
    )
    once = commit_ownership(state, record)
    twice = commit_ownership(once, record)

    assert once == twice
    assert state.ownership is None


def test_ownership_cannot_be_replaced():
    state = seeded_state()
    first = make_ownership_record(
        gift_key="gift-01",
        owner="Recipient",
        object_id="obj-01",
        receipt_id="receipt-01",
        accepted_at="2026-12-22T00:00:00+00:00",
    )
    second = make_ownership_record(
        gift_key="gift-02",
        owner="Recipient",
        object_id="obj-02",
        receipt_id="receipt-02",
        accepted_at="2026-12-22T00:01:00+00:00",
    )
    owned = commit_ownership(state, first)

    with pytest.raises(OwnershipConflictError):
        commit_ownership(owned, second)

    assert owned.ownership == first


def test_removed_private_cat_dimension_is_rejected():
    with pytest.raises(Exception):
        record_interaction(
            seeded_state(),
            text="meow",
            dimension_deltas={"cat": 1},
        )


def test_non_utf8_state_is_corrupt_and_preserved(tmp_path):
    path = tmp_path / "state.json"
    damaged = b"\xff\xfe\x00wrapped"
    path.write_bytes(damaged)

    with pytest.raises(CorruptStateError):
        load_state(path)

    assert path.read_bytes() == damaged


def test_replay_cannot_reuse_parent_identity():
    original = seeded_state()

    with pytest.raises(Exception):
        create_replay(
            original,
            package_id=original.identity.package_id,
            encounter_id="enc-new",
        )

    with pytest.raises(Exception):
        create_replay(
            original,
            package_id="pkg-new",
            encounter_id=original.identity.encounter_id,
        )


def test_save_refreshes_same_content_backup(tmp_path):
    path = tmp_path / "state.json"
    state = seeded_state()
    save_state(path, state)

    backup = tmp_path / "state.json.bak"
    assert backup.exists()
    assert backup.read_bytes() == path.read_bytes()


def test_missing_main_with_backup_refuses_fresh_load(tmp_path):
    path = tmp_path / "state.json"
    save_state(path, seeded_state())
    path.unlink()

    with pytest.raises(CorruptStateError):
        load_state(path)


def test_initialize_refuses_when_only_backup_remains(tmp_path):
    path = tmp_path / "state.json"
    save_state(path, seeded_state())
    path.unlink()
    backup_before = (tmp_path / "state.json.bak").read_bytes()

    with pytest.raises(StateAlreadyExistsError):
        initialize_state(path, create_state())

    assert not path.exists()
    assert (tmp_path / "state.json.bak").read_bytes() == backup_before


def test_new_saves_include_checksum(tmp_path):
    path = tmp_path / "state.json"
    save_state(path, seeded_state())
    envelope = json.loads(path.read_text(encoding="utf-8"))
    assert envelope["checksum"].startswith("sha256:")


def test_valid_json_content_flip_is_detected_by_checksum(tmp_path):
    path = tmp_path / "state.json"
    save_state(path, seeded_state())
    envelope = json.loads(path.read_text(encoding="utf-8"))
    envelope["state"]["identity"]["package_id"] = "pkg-tampered-but-valid-json"
    damaged = json.dumps(envelope, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path.write_text(damaged, encoding="utf-8")

    with pytest.raises(CorruptStateError, match="checksum mismatch"):
        load_state(path)

    assert path.read_text(encoding="utf-8") == damaged


def test_legacy_schema_one_without_checksum_remains_readable(tmp_path):
    path = tmp_path / "state.json"
    save_state(path, seeded_state())
    envelope = json.loads(path.read_text(encoding="utf-8"))
    envelope.pop("checksum")
    path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
    assert load_state(path) == seeded_state()
