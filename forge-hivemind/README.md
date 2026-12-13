# Forge Hivemind

Trace shared sources and surface disagreements between agents. The standalone package includes the tool, docs, example files and [license](LICENSE). Python 3.10+ is the only runtime dependency for the commands below.

> Compare two agents’ claims within the approved scope. Show shared roots and unresolved conflicts without choosing a winner.

[When two agents disagree](examples/peer-swarm.md) · [When two summaries agree](examples/conductor-pattern.md)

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
