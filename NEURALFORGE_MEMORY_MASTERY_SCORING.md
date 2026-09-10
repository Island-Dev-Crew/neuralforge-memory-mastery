# Validation coverage, not a product score

2.2.0 does not assign itself a benchmark, trust, security or production-readiness score. This replaces the earlier editorial scoring sheet; history is preserved in Git.

| Evidence category | Current local mechanism | What it does not establish |
| --- | --- | --- |
| Structure | Strict sidecars, IDs, hashes, lineage, versions and negative inputs | Source authenticity or semantic truth |
| Selection | Explicit principal scope, state, validity and retention | Authentication, native file-tool isolation or semantic answer quality |
| Compilation | Source manifests, unchanged-input checks and idempotent accept | Accurate extraction, sentence-level entailment or model safety |
| Forgetting | Content-free local literal inventory and read-error negatives | Paraphrase removal, provider deletion or universal erasure |
| Migration | Byte preservation, simple-ID handling, dry-run quarantined proposals | Automatic identity/lineage reconciliation or invented consent |
| Packaging | Identical helpers; copied standalone packages; manifest and local-link checks | Native host discovery or every Python/platform combination |
| Research | Version-pinned primary sources in packaged research-basis.md | Reproduction of reported paper scores |
| Security/model certification | Not performed | Cross-model/security 2.5 certification remains deferred |

Run `python3 -m unittest discover -s tests -v` at the collection root. Fixtures contain synthetic data only. Inspect exact test output and execution environment; a count alone does not prove all behavior. Behavioral poisoning, cross-family comparisons, provider integrations and hostile OS concurrency need separate evaluation.

The [memory contract](forge-genesis/docs/memory-contract.md) states administrative versus scoped output boundaries and all not-checked fields. The [migration guide](forge-recall/docs/migration.md) lists retained, replaced and removed legacy behavior.
