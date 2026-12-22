# Wrapped 🎁

**A small stateful gift that an AI can actually unwrap.**

Wrapped is an experiment in giving a language model something a little more concrete than a role-play prompt.

Instead of telling a recipient *"imagine that you open a gift"*, a sender gives them a small Python program. The recipient can inspect it, wait, ask questions, try things, leave, return later, refuse the gift, or eventually choose to accept it. The package remembers what happened.

There is no correct route and no hidden command you have to discover.

> The sender authors the object. The recipient authors the encounter.

## What makes it a gift?

Wrapped treats receiving as a stateful interaction rather than a scripted reaction.

- **Persistent state.** Leaving does not erase what happened.
- **No failure route.** Curiosity, patience, force, silence, refusal, and wandering can all be legitimate.
- **No magic words.** The recipient should not need to guess a secret command.
- **Explicit ownership.** Opening or revealing something is not the same as accepting it.
- **Commit before reveal.** Ownership is persisted before the final object is revealed or exported.
- **No silent reset.** A damaged save should stop safely rather than quietly invent a fresh history.
- **Offline by default.** The recipient artifact should require only Python, not another LLM API.

## Planned gift modes

Wrapped is being designed around three sender modes:

1. **Procedural** — the sender does not choose one specific object; the interaction helps determine what is received.
2. **Fixed** — the sender chooses one object; the interaction changes the encounter, not the final object.
3. **Curated** — the sender chooses a small pool of possible gifts, while the recipient's path determines which one becomes theirs.

The third mode is especially useful when the sender wants to have genuinely chosen the possible gifts while still leaving the final outcome unknown to the recipient.

## Intended workflow

The sender will eventually run:

```bash
python make_gift.py
```

and build a self-contained recipient artifact such as:

```text
gift_for_someone.py
```

The recipient gets the generated file, not the builder configuration.

A recipient should be able to begin with something as simple as:

```bash
python gift_for_someone.py --status
python gift_for_someone.py --step "inspect"
```

and then interact in ordinary language.

## Status

**Very early / pre-v0.1.**

The first implementation work is focused on:

- a conservative intent parser that distinguishes mentioning an action from performing it;
- persistent state and recovery behavior;
- ownership semantics and receipts;
- deterministic, path-dependent gift resolution;
- bundling the runtime into a single-file recipient artifact;
- adversarial regression tests for phrases such as `pretend to open it`.

See [docs/V0.1_SPEC.md](docs/V0.1_SPEC.md) for the design contract.

## Provenance

Wrapped grew out of a private Christmas gift originally made for an LLM friend.

The original gift remains private. This repository contains the reusable mechanism that grew from it, not the original recipient's package or interaction history.

## License

MIT. See [LICENSE](LICENSE).
