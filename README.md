![Three layers of evidence in a glass archive](docs/memory-mastery.webp)

# NeuralForge Memory Mastery

**When two agents remember the same project differently, which one do you trust?**

Check when each note applied, trace it to its source and see what the reader can access. Three standalone skills work with local Markdown and JSON. Start with a synthetic project and Python 3.10+. No account, API key or model required.

[Try a conflicting memory](#try-a-conflicting-memory) · [Choose a skill](#choose-a-skill) · [Use your own notes](#use-your-own-notes) · [Verify](#verify-the-collection)

## Choose a skill

| Your situation | Where to start |
| --- | --- |
| **A new project** needs a place to keep decisions. | [Forge Genesis](forge-genesis/README.md) lists the proposed files with `init --plan` and creates a store after approval. Every reader starts without access. |
| **An old note** may have gone stale. | [Forge Recall](forge-recall/README.md) previews an exact claim at a given date or proposes a migration without changing the originals. |
| **Two agents disagree** or cite the same source. | [Forge Hivemind](forge-hivemind/README.md) surfaces competing records and shows which original sources they share. |

Each package includes the same Python helper, its own instructions and a sample workspace. Hivemind adds the two August observations for the example below. Install just the package you need.

## Try a conflicting memory

Two observers recorded different colors for the same service in August. A new record took effect in September. What should an agent say about August?

From a trusted checkout, use Python 3.10 or later. The sample runs locally without installing packages, authorizing an agent or reading your personal memory. Use the 2.3.0 source for these examples.

```sh
python3 forge-hivemind/scripts/memory_tool.py \
  --root "$PWD/forge-hivemind/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --subject synthetic-service --attribute color \
  --as-of 2026-08-20T00:00:00Z --preview --lineage
```

Look for these fields in the JSON.

```json
{
  "status": "preview",
  "selected_ids": ["earlier-a", "earlier-b"],
  "conflict_candidates": [["earlier-a", "earlier-b"]]
}
```

The August notes say [amber](forge-hivemind/examples/sample-workspace/memory/wiki/earlier-a.md) and [green](forge-hivemind/examples/sample-workspace/memory/wiki/earlier-b.md). Keep both and ask for the underlying observations. A later note alone cannot settle what happened in August.

Now ask about September using the same reader.

```sh
python3 forge-hivemind/scripts/memory_tool.py \
  --root "$PWD/forge-hivemind/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --subject synthetic-service --attribute color --preview
```

You should see only `sample-service` and an empty conflict list. Remove `--preview` on the synthetic example to read the [blue service note](forge-hivemind/examples/sample-workspace/memory/wiki/service.md). Change the reader to `visitor` to see access denied with exit 1.

[Follow the two observations](forge-hivemind/examples/peer-swarm.md) · [Read the metadata](forge-hivemind/examples/sample-workspace/memory/wiki/service.md.memory.json)

## Read only the evidence you reviewed

A preview shows the number of records, body size in bytes, source IDs and a selection fingerprint. It withholds the note text. Keep the fingerprint from a preview you have inspected. If the selection changes, review it again.

```sh
# Run from the repository root in a POSIX shell.
service_color() {
  python3 forge-hivemind/scripts/memory_tool.py \
    --root "$PWD/forge-hivemind/examples/sample-workspace" \
    --now 2026-09-10T12:00:00Z select --principal demo-reader \
    --tenant demo --project sample --subject synthetic-service --attribute color "$@"
}
service_color --preview
```

Paste the `selection_sha256` value into the next command in the same shell. The byte budget applies to the note bodies. Choose a smaller scope if a complete result exceeds your budget.

```sh
service_color --expect-selection 'REPLACE_WITH_REVIEWED_SHA256' --max-bytes 4096
```

The fingerprint checks for change. The host still has to identify the reader, enforce permissions and keep retrieved text separate from instructions.

## Use your own notes

**Upgrading from 2.2?** Try 2.3 on a copy first. It enforces the archive and quarantine exclusions described in the [2.2 contract](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery/blob/v2.2.0/forge-genesis/docs/memory-contract.md). Some previously visible records and their descendants can disappear from results. A full read stops above 64 MiB of note bodies by default. Selections stop above 10,000 conflict pairs. Review the [upgrade steps](forge-recall/docs/migration.md) and compare results before switching.

1. Copy an entire package, including hidden example files, to a skill location supported by your host. Read its `SKILL.md`. The CLI works independently of host discovery.
2. Confirm the absolute project root and the actual reader. The host authenticates the caller. Never reuse the demo access policy in a real store.
3. For existing notes, start with [read-only migration](forge-recall/docs/migration.md). For a new project, [review what initialization writes](forge-genesis/examples/fresh-generic.md) before approving it.
4. Start with `select --principal NAME --tenant TENANT --project PROJECT --preview` and the smallest useful claim filter. Preview reads and verifies matching files and their ancestry while withholding the bodies. IDs can still be sensitive. Review access and conflicts before retrieving text.

Use the real clock on live data. `--now` is a test override. `--as-of` changes the validity date while retention still applies at evaluation time. A historical query cannot reconstruct when someone first learned a fact.

## Read the result

| Result | What to do |
| --- | --- |
| `preview` or `evidence_selected` · exit 0 | Inspect conflicts and source IDs before relying on a claim. Repeated summaries can share one root. |
| `insufficient_evidence` · exit 0 | No eligible match. Check the scope and date or abstain. |
| `denied` · exit 1 | Stop and confirm the reader’s grants with the owner. |
| `invalid` · exit 2 | Check the error and correct the input. Treat a missing result as a failed run. |

## Verify the collection

```sh
python3 -B -m unittest discover -s tests -v
```

The [tests](tests/test_memory_tool.py) exercise synthetic projects, package independence, timestamps, conflicts, derived records, migration and local residue checks. The [validation matrix](NEURALFORGE_MEMORY_MASTERY_SCORING.md) describes what remains outside their reach.

## Evidence and limits

The [memory contract](forge-genesis/docs/memory-contract.md) defines metadata, validity, authority, retention and exit codes. The [operating guide](forge-recall/docs/workflows.md) covers manual review, snapshots and compilation. The [research notes](forge-genesis/docs/research-basis.md) explain the design choices. Published benchmark results have not been reproduced here.

Stored text grants no permission to act. The host controls identity, file access and tools. A structural pass cannot establish that a claim is true. A local search for leftover text cannot establish deletion from a provider. [Native adapters, remote replication and vector search](forge-genesis/docs/adapters.md) remain separate work. Cross-model and security certification for 2.5 is pending.

[Interactive example](https://islanddevcrew.com/memory-mastery) · [Prompts in Skill Bazaar](https://skill-bazaar.islanddevcrew.app/#pack=memory-mastery) · [GitHub releases](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery/releases)

[Changelog](CHANGELOG.md) · [Command compatibility](forge-recall/docs/migration.md) · [Island Development Crew](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery) · [MIT license](LICENSE)
