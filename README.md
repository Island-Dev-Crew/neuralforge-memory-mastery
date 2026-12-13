# NeuralForge Memory Mastery

**What did the agent know, when was it valid, and which notes back it up?** Ask those questions before letting a saved note influence the next decision. Three standalone skills work with local Markdown files and JSON metadata. You choose which project and reader to use.

[Try a conflicting memory](#try-a-conflicting-memory) · [Choose a skill](#choose-a-skill) · [Use your own notes](#use-your-own-notes) · [Verify](#verify-the-collection)

## Choose a skill

| Your situation | Where to start |
| --- | --- |
| **A new project** needs a place to keep decisions. | [Forge Genesis](forge-genesis/README.md) creates an empty store after approval. Every reader starts without access. |
| **An old note** may have gone stale. | [Forge Recall](forge-recall/README.md) previews an exact claim at a given date or proposes a migration without changing the originals. |
| **Two agents disagree** or cite the same source. | [Forge Hivemind](forge-hivemind/README.md) surfaces competing records and shows which original sources they share. |

Each package includes its own copy of the same Python helper, documentation and synthetic data. Install just the one you need.

## Try a conflicting memory

Two observers recorded different colors for the same service in August. A new record took effect in September. What should an agent say about August?

From a trusted checkout, use Python 3.10 or later. The sample runs locally without installing packages, authorizing an agent or reading your personal memory. The commands below use the updated source on this branch. The published 2.2.0 archive predates the preview flags.

```sh
python3 forge-hivemind/scripts/memory_tool.py \
  --root "$PWD/forge-hivemind/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --subject synthetic-service --attribute color \
  --as-of 2026-08-20T00:00:00Z --preview
```

Look for these fields in the JSON.

```json
{
  "status": "preview",
  "selected_ids": ["earlier-a", "earlier-b"],
  "conflict_candidates": [["earlier-a", "earlier-b"]]
}
```

The two records disagree. Keep both and ask for the underlying observations. A later note alone cannot settle what happened in August.

Now ask about September using the same reader.

```sh
python3 forge-hivemind/scripts/memory_tool.py \
  --root "$PWD/forge-hivemind/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --subject synthetic-service --attribute color --preview
```

You should see only `sample-service` and an empty conflict list. Remove `--preview` on the synthetic example to read the [blue service note](forge-hivemind/examples/sample-workspace/memory/wiki/service.md). Change the reader to `visitor` to see access denied with exit 1.

[Follow the two observations](forge-hivemind/examples/peer-swarm.md) · [Read the metadata](forge-hivemind/examples/sample-workspace/memory/wiki/service.md.memory.json)

## Use your own notes

1. Copy an entire package, including hidden example files, to a skill location supported by your host. Read its `SKILL.md`. The CLI works independently of host discovery.
2. Confirm the absolute project root and the actual reader. The host authenticates the caller. Never reuse the demo access policy in a real store.
3. For existing notes, start with [read-only migration](forge-recall/docs/migration.md). For a new project, [review what initialization writes](forge-genesis/examples/fresh-generic.md) before approving it.
4. Use `select --principal NAME --preview` with the smallest useful claim filter. Preview reads and verifies matching files and their ancestry while withholding the bodies. IDs can still be sensitive. Review access and conflicts before retrieving text.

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

[Changelog](CHANGELOG.md) · [Command compatibility](forge-recall/docs/migration.md) · [Island Development Crew](https://github.com/Island-Dev-Crew/neuralforge-memory-mastery) · [MIT license](LICENSE)
