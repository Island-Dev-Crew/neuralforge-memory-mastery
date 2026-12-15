# Forge Recall

Check which notes were valid on a date or plan a read-only migration. The standalone package includes the tool, docs, example files and [license](LICENSE). Python 3.10+ is the only runtime dependency for the commands below.

> Preview a claim from my existing memory store. Check its validity date and source IDs before showing any text.

[Check a claim before citing it](examples/claude-code-enhancement.md) · [Review an existing notebook before import](examples/openclaw-enhancement.md)

## Try the sample

Run from this package directory. These examples use bundled synthetic records and a demonstration grant.

```sh
python3 scripts/memory_tool.py --root "$PWD/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --tenant demo --project sample --subject synthetic-service --attribute color --preview
```

Expect one record, `sample-service`, with 31 UTF-8 body bytes. Copy the reviewed `selection_sha256` value. Replace `--preview` with `--expect-selection HASH --max-bytes 31`, substituting that value for HASH. The note says blue. Repeat with a budget of 30 and the command returns `body_byte_limit` without any note. Never copy demo grants to a live project.

## Next steps

Read the [skill](SKILL.md), [setup instructions](INSTALL_PROMPT.md), [workflows](docs/workflows.md) and [contract](docs/memory-contract.md). The host is responsible for identity and tool access. [Adapters](docs/adapters.md) and cross-model certification remain separate work.

[Collection and release history](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery) · [Research](docs/research-basis.md) · [Migration](docs/migration.md)
