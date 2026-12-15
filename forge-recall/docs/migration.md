# Upgrading to 2.3.0

## From 2.2

Keep your existing `2.2` sidecars, principal policy and compile manifests. Replace only the reviewed package, preserving old copies outside the live store. No record conversion is required. Existing CLI commands still work. Check scripts that parse receipts for new fields and the `2.3.0` helper version.

With administrative authorization, check the [audit receipt](memory-contract.md#reading-an-administrative-audit) for `directory_exclusions`. Review active notes beneath archive or quarantine directories. They and their descendants are now excluded from selection and compilation. Historical conflicts use event time. More than 10,000 conflict pairs or 64 MiB of matched text stop a full read. Use scoped [preview and read](memory-contract.md#preview-and-read) before retrieving larger stores. The administrative audit retains the structural result and exact conflict count on pair overflow, omits the list and exits 1.

## From 2.0/2.1

This release keeps legacy Markdown intact but changes executable contracts. Do not copy a new package over a live memory directory.

1. Pin and review the package version. Inventory memory roots, runtime hooks, backups, provider copies, permissions, and retention.
2. Create an owner-reviewed recoverable backup outside the live store. Record its location/retention in your deletion inventory; do not expose its contents in a report.
3. Disable old automatic raw-file injection and credential-triggered integrations only with the owner's approval. The new package does not discover or remove installed hooks.
4. Run `python3 PACKAGE/scripts/memory_tool.py --root /absolute/workspace migrate`. This command is always dry-run: there is no apply flag.
5. Review proposed sidecars. Legacy paths and hashes are evidence of files only. Origin, writer, scope, source authority, consent, and dates remain unknown; status is quarantined and authority context.
6. The owner chooses real tenant/project, source references, valid time, retention, and current state. Preserve original bytes, create new sidecars explicitly, and document the review. Do not invent historical approvals or backdate observation.
7. Create an explicit `.forge/access.json` policy from the packaged example, with only approved principals/scopes. No policy is inferred from prose ACCESS.md.
8. Run `audit`, then `select --principal NAME` on synthetic and approved content. Empty/unknown evidence is a valid reason to abstain.
9. Migrate a copy first; compare source hashes before and after; retain rollback instructions. Re-enable only separately verified runtime adapters.

Unsidecarred notes, indexes, old HOTCACHE, and native provider stores are not selected by the CLI. The migration proposal includes Markdown under memory/life, not a parser for every native backend. Unknown valid-from prevents selection even if a record is manually made active.

Old `compile.sh ROOT` without a subcommand is rejected. Use explicit `prepare` then `accept`; no last-compiled timestamp is trusted as proof of extraction. The old wire-hooks entry point now fails closed without writes. Snapshot and registry initialization remain explicit local operations with safer contracts. Lint/activation aliases report structural checks only; sync-check requires an explicit principal and selects local evidence, not remote sync status.

Rollback means restoring the owner-controlled snapshot and reviewing host settings. Do not silently reinstall old automatic integrations. No destructive migration or remote-store migration is shipped.

## Command and capability compatibility

| Previous entry/capability | 2.3.0 local path | Deliberate change |
| --- | --- | --- |
| scaffold.sh ROOT [TEMPLATES] | scaffold.sh ROOT / tool init | Fresh layout retained; no template-path argument, AGENTS overwrite or implied activation. |
| activate.sh ROOT | Administrative audit alias | Structural coverage only; empty store is incomplete. |
| vmg-check.sh ROOT --all / --provenance | Parsed audit | No GOVERNED verdict or writer authentication claim. |
| vmg-check.sh ROOT --forget LITERAL | Read-only residue audit; prefer tool forget --needle-stdin | Includes quarantine/backups/derived tiers; no deletion or remote erasure. |
| lint.sh / hygiene-lint.sh ROOT | Parsed audit + exact-key conflict candidates | Orphan/backlink/bloat heuristics removed; manual format/link review remains. No semantic contradiction classifier. |
| compile.sh ROOT | compile.sh ROOT prepare/accept --principal NAME ... | Working source manifests and explicit acceptance; no LLM execution or automatic last-compiled advancement. |
| backup.sh ROOT [TARGET] | backup.sh ROOT / tool snapshot | Bounded declared-memory snapshot; rejects arbitrary external targets; no recursive backups-of-backups. |
| registry-init.sh ROOT AGENT_ID RUNTIME | Same explicit positional interface / tool registry-init | Pending-review local registry retained; no grants or conductor winner. |
| sync-check.sh ROOT AGENT_ID | sync-check.sh ROOT --principal ID | Scoped local selection, not event exchange or an all-synced verdict. |
| conflict-report.sh ROOT | Administrative parsed audit | Candidate IDs only; no raw conflict-body dump or semantic winner. |
| wire-hooks.sh; generated capture/injection | Explicit host adapter design | Automatic wiring retired; script fails without writes. Previously installed hooks are not automatically removed. |
| Credential-triggered voice/vision/vector setup | Explicit opt-in adapter design | No SDK install, recording, screenshot, embedding backend or cloud export. |
| Role/vote/recency consensus; skill rewriting | Root evidence plus owner review | No automatic truth winner, cross-scope declassification or agent-skill mutation. |
| detect-runtime.sh ROOT | Existing read-only file-presence heuristic | Detection is not version, native integration or security evidence. |

Legacy Markdown and Git history remain. Dry-run migration preserves one parseable plain or quoted `id:` as a claimed ID requiring review; invalid/ambiguous/duplicate IDs, including sidecar collisions, fail closed. Files without IDs receive explicitly provisional path-derived mappings. This is a conservative line parser, not a full YAML/native-store importer. Legacy lineage/version/approval prose is **unresolved, not imported**: original bytes remain, but the owner must reconcile actual parent roots and identity mappings before admission. Quarantined proposal roots do not establish independent evidence.
