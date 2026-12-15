# Changelog

## 2.3.0 — 2026-12-14

### Review before writing or reading

- Genesis now offers `init --plan`. It lists proposed writes, checks for an existing store and leaves the workspace unchanged.
- Recall can narrow a reader with many grants to exactly one `--tenant` and `--project`. Supplying only one is invalid. An ungranted pair returns `denied` before catalog access.
- Hivemind adds `select --preview --lineage` to show direct parent and root IDs per match without returning note bodies.
- Inspect `selected_count` and `body_bytes` before choosing a note budget. Use `--expect-selection HASH` to reject changes to the query, matches or supporting records. Every read checks current permission and retention.
- Limit matched body text with `--max-bytes N`. Full reads now stop above 64 MiB by default. Reduce scope if needed. No partial evidence is returned on overflow.
- UTF-8 receipts work under ASCII output settings. A lost output pipe returns exit 2. Check workspace state before retrying a write.
- Git now preserves LF on sample notes and scripts, so automatic newline conversion no longer invalidates the supplied content hashes.

### Selection and compatibility

The three package identifiers are unchanged. Each package has a revised `SKILL.md` description and an updated Codex starter prompt in `agents/openai.yaml`. Existing 2.2 sidecars, access policies and compilation manifests require no conversion. **The same command can return different results or exit codes.** Review the [upgrade notes](forge-recall/docs/migration.md) on a copy before switching.

- Added `select --preview` and exact subject and attribute filters. Focused queries verify matches and ancestors. The administrative audit still checks all records.
- Historical conflict reporting now uses the requested validity date. Retention uses the evaluation clock. Empty historical timestamps are invalid.
- The 2.2 contract excluded archive and quarantine folders, but its helper checked only two top-level paths under `memory/`. Selection and compilation now apply that rule throughout both record trees, including `life/archive/`, nested folders, case variants and their derived notes.
- Administrative audits report the counts of otherwise eligible records excluded directly or through ancestry. Scoped receipts explain the policy without revealing excluded records.
- Above 10,000 conflict pairs, selection stops with exit 2. A successful structural audit still reports the exact pair count and `conflict_status` of `incomplete`, omits the pair list and exits 1. Check both results before relying on an audit.
- Added a historical disagreement to the Hivemind sample and distinct workflows for all three packages.

Local checks exercise synthetic data. No model benchmark, runtime isolation or cross-model security certification is claimed.

## 2.2.0 — source prepared 2026-09-10

This entry describes local source changes, not proof of publication or certification.

### Added

- Identical standalone Python 3.10+ standard-library tool, contract docs and synthetic examples in Genesis, Recall and Hivemind.
- Versioned sidecars, exact content hashes, scope/state/time selection, validity intervals, explicit supersession and lineage ceilings.
- Root-evidence deduplication without assuming authenticated source identity.
- Explicit compile prepare/accept, bounded local snapshot, and pending-review local registry.
- Read-only legacy migration with conservative ID preservation/provisional mapping, unresolved lineage review and no fabricated authority or consent.
- Read-only literal residue audit including declared local backups, quarantine and derived tiers, with stdin input and content-free receipts.
- Deterministic synthetic negative tests and standalone packaging checks.

### Changed

- GOVERNED/fully activated/all synced and editorial trust-score claims are replaced with operation-specific structural coverage.
- Runtime hooks, voice/vision, vectors and cloud export require separately approved adapters; credentials never trigger installation.
- Historical heuristic and automatic-consensus instructions are superseded by conservative evidence/validity review.
- Primary research versions and implementation limitations are documented separately.
- Valid skill frontmatter and optional host UI metadata are included.

### Compatibility and deferred work

See the complete [command/capability matrix](forge-recall/docs/migration.md). Legacy memory is not rewritten automatically. Local setup, snapshots, scoped selection and registry remain usable; unsafe implicit writes are not retained as defaults.

No native runtime adapter, provider SDK, embedding service, authenticated multi-agent transport, remote erasure verification or model benchmark is included. Cross-model/security 2.5 certification is not performed. Prior 2.0/2.1 source and claims remain in Git history, not current operational guidance.
