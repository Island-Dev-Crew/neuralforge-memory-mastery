# Local selection, external transport — 2.3.0

Start with `bash scripts/sync-check.sh ROOT --principal NAME --tenant TENANT --project PROJECT --preview --lineage`. This local `select` alias forwards every filter. Omitting both scope flags includes every grant. Omitting `--preview` requests bodies. For an approved read, replace both preview flags with `--expect-selection HASH --max-bytes N` using the reviewed fingerprint and note budget.

This helper does not authenticate peers, exchange events, reconcile replicas or prove all agents are synced. Build a transport only with separate approval, exact tenant scope, source-preserving admission, replay handling and provider-specific deletion evidence.

Read [the contract](../docs/memory-contract.md), [workflows](../docs/workflows.md), and [adapter limits](../docs/adapters.md) before acting. Report exact local evidence and remaining owner actions. Cross-model/security 2.5 certification is not performed.
