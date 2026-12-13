# Changelog

## Unreleased

Development receipts identify the helper as `2.2.0+focused-recall`. Package and storage versions stay at their existing baselines until a release is chosen.

- Added `select --preview` and exact subject and attribute filters. Focused queries verify matches and ancestors. The administrative audit still checks all records.
- Historical conflict reporting now uses the requested validity date. Retention uses the evaluation clock. Empty historical timestamps are invalid.
- Selection excludes archive and quarantine folders throughout both record trees. Derived notes inherit those exclusions. Review any project that previously relied on active notes inside these folders.
- Conflict receipts stop above 10,000 pairs to bound output. They return an explicit error without a partial result.
- Added a historical disagreement to the Hivemind sample and distinct workflows for all three packages.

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
