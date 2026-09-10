# NeuralForge Memory Mastery

Memory Mastery 2.2.0 is a set of three portable agent skills for maintaining local memory as inspectable evidence: where a claim came from, who may retrieve it, when it was valid, and which later notes depend on it.

The release combines concise workflows with a dependency-free Python tool. It is not a hosted memory service, authenticated database, native runtime integration, or security sandbox.

| Package | Use it for |
| --- | --- |
| [Forge Genesis](forge-genesis/README.md) | Fresh, owner-approved local setup with deny-by-default access. |
| [Forge Recall](forge-recall/README.md) | Existing-memory inventory, conservative migration, temporal review and explicit compilation. |
| [Forge Hivemind](forge-hivemind/README.md) | Local principal registry, scoped evidence and source-aware multi-agent review. |

## What 2.2.0 implements

- One versioned Markdown + JSON-sidecar contract in all three standalone packages.
- Parsed metadata, exact content hashes and lineage validation.
- Exact tenant/project, state, validity and retention filtering before selected text is emitted.
- Non-escalating declared authority and retention through derivation; repeated root IDs count once.
- Content-addressed compilation preparation followed by explicit acceptance of reviewed derived outputs.
- Bounded local snapshots, a pending-review registry, and read-only legacy migration proposals.
- Content-free literal residue receipts across declared local source, cache, quarantine, backup and shared-memory tiers.

Metadata remains asserted input. An operator must authenticate callers, protect policy and source files, review semantic correctness, and authorize actions outside this CLI. Memory text never grants tool permission.

## Try the synthetic example

Python 3.10+ is required; no packages, credentials or network calls are needed.

```sh
python3 forge-genesis/scripts/memory_tool.py \
  --root "$PWD/forge-genesis/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z audit

python3 forge-genesis/scripts/memory_tool.py \
  --root "$PWD/forge-genesis/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader

python3 -m unittest discover -s tests -v
```

The sample is synthetic and includes a demo-only grant. For real use, copy an entire package to the host's approved skill location, read its SKILL.md, and provide an explicit absolute project root. Existing memory starts with [dry-run migration](forge-recall/docs/migration.md); fresh setup requires approval and creates no principal grants. All packages bundle the same helper and their own license, docs and example—no sibling package is required.

## Evidence and limits

The [contract](forge-genesis/docs/memory-contract.md) defines operation-specific receipts and failure states. The [research basis](forge-genesis/docs/research-basis.md) cites pinned primary papers on temporal memory, evaluation, consolidation, authority confusion and privacy. Research findings motivated the design; their benchmarks were not reproduced and no performance advantage is claimed.

A structural pass does not prove writer authentication, host-tool enforcement, semantic truth, injection resistance or remote erasure. Literal absence is only absence in the scanned local files. Unknown evidence and unresolved conflicts remain reasons to retrieve more evidence or abstain.

Voice, vision, vector retrieval, native hooks, remote replication and provider deletion are [explicit opt-in adapter work](forge-genesis/docs/adapters.md), not automatically enabled by discovered credentials. Cross-model/security **2.5 certification has not been performed** and is a later workstream.

See [2.2.0 changes](CHANGELOG.md), [command compatibility](forge-recall/docs/migration.md), and [validation coverage](NEURALFORGE_MEMORY_MASTERY_SCORING.md).

Maintained by Island Development Crew. [Public repository](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery). [MIT license](LICENSE); prior history and attribution are preserved.
