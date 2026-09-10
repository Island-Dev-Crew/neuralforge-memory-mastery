# forge-recall 2.2.0

Use when reviewing, migrating, or maintaining an existing local agent-memory store, including stale or conflicting notes.

This standalone package contains Markdown workflows and an identical dependency-free Python 3.10+ local memory-contract tool. It does not install a provider backend, native runtime hook, or security sandbox.

Read [SKILL.md](SKILL.md), [contract](docs/memory-contract.md), [workflows](docs/workflows.md), [migration](docs/migration.md), [optional adapters](docs/adapters.md), and [research basis](docs/research-basis.md).

## Synthetic smoke test

From this package directory, run:

```sh
python3 scripts/memory_tool.py --root "$PWD/examples/sample-workspace" --now 2026-09-10T12:00:00Z audit
python3 scripts/memory_tool.py --root "$PWD/examples/sample-workspace" --now 2026-09-10T12:00:00Z select --principal demo-reader
```

The example contains synthetic data and a demo-only grant. Never copy that policy into a live store without owner review. For live use, provide an explicit project root and principal; fresh initialization denies everyone until the owner supplies grants.

A passing structural check is not authentication, semantic validation, remote erasure, or cross-model certification. 2.5 certification remains deferred.

Source and release history: [Island-Dev-Crew/neuralforge-memory-mastery](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery). MIT license is preserved in the collection root.
