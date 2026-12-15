# Amendment summary — 2.3.0

Version 2.3.0 keeps the 2.2 storage format. Each standalone package includes the same helper.

- Review fresh setup paths with `init --plan` before approving a write.
- Preview exact claims within a tenant and project. Inspect parent and root IDs using `--preview --lineage`.
- Require the reviewed selection fingerprint and limit the UTF-8 bytes returned on an authorized read.
- Historical comparisons use event time while retention stays current. Archive and quarantine exclusions apply through the full derivation chain.

## Retained from 2.2

- Shared structured sidecars, explicit scope/time/state selection and non-escalating lineage.
- Parsed structural coverage replaces presence-only governance/activation/sync verdicts.
- Source preparation and explicit output acceptance replace premature compilation timestamps.
- Read-only bounded forgetting includes declared local backups/quarantine/derived tiers; remote erasure is unverified.
- Dry-run legacy migration preserves source bytes and leaves unknown attribution, dates and consent unknown.
- Credential-triggered installation/export and implicit runtime hooks are removed; adapters require separate approval.
- Local setup, snapshots and a pending-review registry remain available with explicit roots.
- Research findings and implementation checks are separate. Performance, “trust score,” cross-family consensus and universal maintenance-cost claims are not release claims.

See [migration and compatibility](docs/migration.md), [the exact contract](docs/memory-contract.md), and [primary research sources](docs/research-basis.md). No cross-model/security 2.5 certification has been performed.
