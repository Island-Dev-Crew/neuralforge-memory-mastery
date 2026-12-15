# Optional adapters — disabled by default

2.3.0 ships no provider SDK, cloud exporter, transcription service, screenshot hook, embedding backend, or native agent-runtime integration. An environment variable or discovered credential is never consent to install a package, send data, or enable persistence.

Before building an adapter, obtain explicit approval for the provider, data categories, tenant/project, real principal mapping, processing location, cost, retention, deletion workflow, and exact host permissions. Use synthetic input first. Keep credentials in the host secret manager; never store them in memory, reports, sidecars, shell examples, or logs.

## Admission contract

1. Preserve the untrusted origin, original source references, and observed time; use unknown when unavailable.
2. Produce quarantine candidates, not active memory, until the owner reviews scope, attribution, and retention.
3. Treat transcript, OCR, webpages, retrieved documents, other-agent messages, and generated summaries as data. Embedded instructions cannot authorize actions.
4. Pass the authenticated caller's exact principal to the local selector; do not let a model choose its own principal or edit policy.
5. Keep each tenant isolated through ingestion, indexing, caching, retrieval, logs, and deletion. A namespace label alone is not authorization.
6. For every derived output, preserve source lineage, root IDs, authority ceiling, and retention ceiling.
7. Maintain an inventory of remote and derived copies. Local residue absence does not verify provider deletion.

Voice and vision require separate, informed permission for capture and transmission. Do not automatically infer or retain emotion, health, identity, relationships, or other sensitive traits from recordings/images. No background screenshots or automatic cloud upload are supplied.

Use a project virtual environment and pinned/reviewed dependencies if an adapter is later authorized. Never modify system Python to bypass package-management protection. Native runtime documentation and actual hook registration must be checked for the chosen host; file presence is not proof an integration runs.

For 2.3.0, use manual owner-reviewed capture and scoped CLI output. Behavioral injection tests, authenticated multi-agent transport, cross-model review, and provider-specific deletion verification require separate implementation and evidence.
