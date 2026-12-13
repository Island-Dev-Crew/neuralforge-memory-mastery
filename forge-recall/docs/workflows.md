# Local workflows

All commands use the script shipped inside this package. Python 3.10+ is required; no dependency installation is needed. Replace PACKAGE and /absolute/workspace with reviewed absolute paths. Relative roots, home, filesystem root, symlinks in managed paths, and invalid input are rejected.

## Fresh setup

After explicit owner approval: `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace init`.

The target must already exist and have no memory/life/routing store or access policy. Existing AGENTS.md is preserved. Initialization creates directories, a routing note, and a deny-by-default JSON policy. No memory facts, runtime hooks, schedules, or cloud connections are created. A fresh empty audit is incomplete, not a readiness pass. A failed initialization may leave partial new directories; inspect before retrying.

## Existing memory

Start with read-only `migrate`, then the owner review in [migration.md](migration.md). For an admitted store: `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace audit`. An audit is administrative and may expose record IDs across scopes. It does not authenticate the caller.

For scoped recall, replace NAME with the confirmed reader and choose the exact subject and attribute stored in your records.

```sh
python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace select \
  --principal NAME --subject synthetic-service --attribute color --preview
```

Both filters are optional and case-sensitive. Preview checks the matching files and ancestors but returns IDs without bodies. Keep these IDs private. Stop on denial, invalid data or insufficient evidence. For conflicts, identify the sources that would settle them. Request full records only within the approved scope by repeating the query without `--preview`. Recheck the returned IDs because the files can change between calls.

Use `--as-of` after `select` for historical event validity. Only use `--now` before the command for synthetic tests. It overrides the clock that enforces retention. Integrations must prevent callers from changing that clock or accessing files outside their grants.

## Compilation

1. Run `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace prepare --principal demo-reader`.
2. Read the returned manifest and only its eligible source documents. Review extraction semantically; retain raw source IDs.
3. Create new derived Markdown and adjacent sidecars under memory/wiki or life. Do not grant new authority. All prepared inputs must appear transitively in output lineage.
4. Run `audit`, then `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace accept --principal demo-reader --batch BATCH_SHA256 --outputs OUTPUT_ID`.
5. Check JSON status and receipt. Inputs changed since prepare, missing outputs, invalid lineage, denied scopes, and stale state fail closed. Preparation alone is not completion.

There is no LLM invocation, token estimator, background job, implicit promotion, or automatic source deletion. Extraction quality remains a separate review. Acceptance covers source IDs, not each individual claim.

## Multi-agent review

Maintain a human-reviewed registry using the package templates and exact principal grants. Each transport remains external and must authenticate participants; shared filesystem access does not prove identity. Do not copy untrusted peer text into system instructions.

Conductor/worker/peer are coordination roles, not truth ranks. Preserve competing claims. Resolve a conflict through attributable source evidence and an explicit updated version/validity interval, not conductor-wins, last-write-wins, model-family count, or session count. Repeated roots count once; distinct roots still need source-quality review.

A proposed cross-scope transfer is a new authorization decision. This version rejects cross-scope derivation rather than implementing declassification. Independently reviewed sanitized exports and authenticated remote replication are deferred.

## Local snapshot and registry

After owner approval, run `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace snapshot`. It preserves declared local bytes under .forge/recall/backups with a hash manifest; original files stay unchanged. Keep an independent recoverable backup when needed. A local snapshot is neither atomic across changing source files nor remote protection. Backups remain in the local forgetting inventory.

For approved shared-memory planning, run `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace registry-init --principal demo-reader --runtime generic`. The pending-review observer entry grants no access and starts no transport. Use explicit owner review to maintain the registry and separate access policy.

## Forgetting

Supply a literal through stdin: `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace forget --needle-stdin`. Enter the exact literal and end stdin without adding unintended trailing characters. The CLI never saves the needle or matches. This audit does not perform deletion.

Keep authorized deletion/recovery records content-free. Include source files, sidecars, derived summaries, cache, quarantine, local backups, compile input copies, and shared event files in the inventory. Separately handle undeclared backup locations and remote providers. Consult [memory-contract.md](memory-contract.md) for precisely bounded outcomes.
