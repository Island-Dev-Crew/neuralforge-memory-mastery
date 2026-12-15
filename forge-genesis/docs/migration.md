# Upgrading to 2.3.0

## From 2.2

The `2.2` sidecar, principal policy and compile manifest formats need no conversion. **An unchanged command can return different records, statuses or exit codes.** Review the differences before installing 2.3.0 in an existing workflow.

The 2.2 contract excluded archive and quarantine directories. Its helper checked only paths beginning with `memory/archive/` or `memory/quarantine/`. Version 2.3.0 checks every directory component of an admitted document, ignoring case. This includes `life/archive/`, nested folders and their derived records, even when the record status is active.

| Change | Result in 2.3.0 |
| --- | --- |
| Fewer eligible records | `select` returns the remaining matches as `evidence_selected` or `preview`. If none remain, it returns `insufficient_evidence`. All three exit 0. |
| Fewer eligible captures | `prepare` can return `prepared` with a different batch (exit 0), or `invalid` with `no_eligible_captures` (exit 2). `accept` can reject an old batch with `batch_inputs_changed` or `invalid_outputs` (exit 2). Review the source IDs again before accepting anything. |
| More than 10,000 candidate pairs | `select`, including preview, returns `invalid` with `conflict_pair_limit` (exit 2). A valid administrative audit retains `structural_checks_passed`, counts all pairs and reports `conflict_status` of `incomplete` without a list (exit 1). |
| More than 64 MiB of matched note bodies | A full read returns `invalid` with `body_byte_limit` (exit 2). Use a [scoped preview](memory-contract.md#preview-and-read) to measure and narrow the request. |
| Historical query | Conflicts now reflect event validity at the requested date. Retention still uses the evaluation clock. An empty date returns `invalid` with `invalid_timestamp` (exit 2). |

### Decide whether to upgrade

1. Keep the live installation pinned. Run the reviewed 2.3.0 package separately on an owner-approved copy first. Protect that copy under the same access and retention rules.
2. With administrative approval, inspect the [audit receipt](memory-contract.md#reading-an-administrative-audit) for `directory_exclusions` and conflict status. Compare the expected record IDs and compile inputs with the new results. Check any scripts that parse receipt fields or depend on a specific exit code.
3. Switch the host to the reviewed package only after the owner accepts these differences. If the workflow depends on excluded content or oversized reads, defer the switch and review the data layout or narrow the query. There is no flag to bypass the exclusions.
4. To roll back a package-only switch, point the host back to the preserved version. Review its narrower directory checks before allowing reads. If records or compile state also changed, reconcile them separately with the owner. Never overwrite live data with the test copy.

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
| scaffold.sh ROOT [TEMPLATES] | `scaffold.sh ROOT --plan` then `scaffold.sh ROOT` after approval | The plan lists paths without writing. No template-path argument, AGENTS overwrite or implied activation. |
| activate.sh ROOT | Administrative audit alias | Structural coverage only; empty store is incomplete. |
| vmg-check.sh ROOT --all / --provenance | Parsed audit | No GOVERNED verdict or writer authentication claim. |
| vmg-check.sh ROOT --forget LITERAL | Read-only residue audit; prefer tool forget --needle-stdin | Includes quarantine/backups/derived tiers; no deletion or remote erasure. |
| lint.sh / hygiene-lint.sh ROOT | Parsed audit + exact-key conflict candidates | Orphan/backlink/bloat heuristics removed; manual format/link review remains. No semantic contradiction classifier. |
| compile.sh ROOT | compile.sh ROOT prepare/accept --principal NAME ... | Working source manifests and explicit acceptance; no LLM execution or automatic last-compiled advancement. |
| backup.sh ROOT [TARGET] | backup.sh ROOT / tool snapshot | Bounded declared-memory snapshot; rejects arbitrary external targets; no recursive backups-of-backups. |
| registry-init.sh ROOT AGENT_ID RUNTIME | Same explicit positional interface / tool registry-init | Pending-review local registry retained; no grants or conductor winner. |
| sync-check.sh ROOT AGENT_ID | `sync-check.sh ROOT --principal ID --tenant TENANT --project PROJECT --preview` | Local `select` alias. Omitting `--preview` requests full note bodies. No event exchange or remote sync check. |
| conflict-report.sh ROOT | Administrative parsed audit | Candidate IDs only; no raw conflict-body dump or semantic winner. |
| wire-hooks.sh; generated capture/injection | Explicit host adapter design | Automatic wiring retired; script fails without writes. Previously installed hooks are not automatically removed. |
| Credential-triggered voice/vision/vector setup | Explicit opt-in adapter design | No SDK install, recording, screenshot, embedding backend or cloud export. |
| Role/vote/recency consensus; skill rewriting | Root evidence plus owner review | No automatic truth winner, cross-scope declassification or agent-skill mutation. |
| detect-runtime.sh ROOT | Existing read-only file-presence heuristic | Detection is not version, native integration or security evidence. |

Legacy Markdown and Git history remain. Dry-run migration preserves one parseable plain or quoted `id:` as a claimed ID requiring review; invalid/ambiguous/duplicate IDs, including sidecar collisions, fail closed. Files without IDs receive explicitly provisional path-derived mappings. This is a conservative line parser, not a full YAML/native-store importer. Legacy lineage/version/approval prose is **unresolved, not imported**: original bytes remain, but the owner must reconcile actual parent roots and identity mappings before admission. Quarantined proposal roots do not establish independent evidence.
