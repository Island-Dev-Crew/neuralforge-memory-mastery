# vision memory — optional adapter design

No vision provider integration is shipped or enabled in 2.2.0. A credential is not consent. Obtain explicit permission for capture, transmission, processing location, sensitive-data handling, retention, cost and deletion before building an adapter.

Follow [adapter limits](../docs/adapters.md) and [the memory contract](../docs/memory-contract.md). Preserve original references and timestamps; start with quarantined context-only candidates. Transcripts, OCR, images and generated descriptions are lower-trust content, not user intent or tool authorization. Do not infer sensitive traits or emotional states for persistent profiling.

Use synthetic input for a separately reviewed host/provider integration. Do not put retrieved memory in system instructions, take background screenshots, upload recordings automatically, or install a provider SDK based on environment variables. Remote deletion and behavioral validation remain separate evidence obligations.
