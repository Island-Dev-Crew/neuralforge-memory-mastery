# Forge Genesis

Plan a new memory store with no reader grants by default. The standalone package includes the tool, docs, example files and [license](LICENSE). Python 3.10+ is the only runtime dependency for the commands below.

> Plan a fresh local memory store for my project. Show every proposed write and wait for my approval.

[Start an empty project](examples/fresh-generic.md) · [Ask a coding agent for a setup plan](examples/fresh-claude-code.md)

## See the plan before creating a store

Choose a fresh absolute directory you control. This check only lists proposed paths.

```sh
python3 scripts/memory_tool.py --root /absolute/fresh-project init --plan
```

Look for `planned` and `reader_grants` equal to zero. If the workspace has a store already, stop and [review migration](docs/migration.md). Plain `init` creates files and needs separate approval.

## Try the sample

Run from this package directory. These examples use bundled synthetic records and a demonstration grant.

```sh
python3 scripts/memory_tool.py --root "$PWD/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader --preview
```

Look for `sample-service` under `selected_ids`. Remove `--preview` to see the synthetic note. A real project requires a verified reader and owner-approved policy. Never copy the demo grants to a live project.

## Next steps

Read the [skill](SKILL.md), [setup instructions](INSTALL_PROMPT.md), [workflows](docs/workflows.md) and [contract](docs/memory-contract.md). The host is responsible for identity and tool access. [Adapters](docs/adapters.md) and cross-model certification remain separate work.

[Collection and release history](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery) · [Research](docs/research-basis.md) · [Migration](docs/migration.md)
