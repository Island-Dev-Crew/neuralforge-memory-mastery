# Architecture — 2.2.0

The six-layer vocabulary is an organizational model, not six implemented backend services.

| Layer | Local convention | Implemented boundary |
| --- | --- | --- |
| Routing | MEMORY.md pointers | Initialization creates a non-factual routing note; no raw injection hook. |
| Capture | memory/logs | Sidecar admission and source hashes; no automatic session capture. |
| Compile | memory/wiki | Explicit prepare/accept receipts; semantic extraction is owner-reviewed. |
| Durable | life/projects, areas, resources, archive | Selection excludes archive and quarantine folders and anything derived from them. |
| Graph | derived_from and root_ids | Local DAG validation and deduplicated root evidence; no graph database. |
| Recall | scoped select output | Deterministic scope/status/validity filtering; no vector ranking or answer generation. |

Each package includes an identical standard-library Python tool. [The contract](memory-contract.md) defines exact behavior; [workflows](workflows.md) separate local writes from manual review; [adapters](adapters.md) describes deferred integrations. No sibling installation is required.

Caches, summaries, and peer messages are derived data, not new authority. Metadata is asserted input; the host owns authentication and permissions. The scripts do not sandbox native tools. The research basis motivates design choices but does not certify the implementation.
