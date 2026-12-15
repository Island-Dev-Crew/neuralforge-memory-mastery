# Research basis and evidence limits

This is the research review from 2.2.0. Version 2.3.0 adds local controls and tests without claiming a new literature review or independent benchmark results.

Reviewed 2026-09-09–10. Primary sources informed the design; no paper benchmark was reproduced here. The implementation is a deterministic local contract, not a reproduction of any cited system.

| Source (pinned paper version) | Relevant evidence | Release design inference |
| --- | --- | --- |
| [LongMemEval, v2, 2025-03-04](https://arxiv.org/abs/2410.10813v2) | Evaluation separates extraction, multi-session reasoning, temporal reasoning, knowledge updates, and abstention. | Test temporal validity, explicit updates, and insufficient evidence separately. |
| [MemoryAgentBench, v4, 2026-06-28](https://arxiv.org/abs/2507.05257v4) | Incremental memory evaluation includes accurate retrieval, test-time learning, long-range understanding, and selective forgetting. | A structure check cannot stand in for lifecycle or answer-quality evaluation. |
| [MemoryArena, v1, 2026-02-18](https://arxiv.org/abs/2602.16313v1) | Evaluates memory and action in multi-session agent tasks. | Keep model/action evaluation outside the local CLI's claims. |
| [Are We Ready For An Agent-Native Memory System?, v1, 2026-06-23](https://arxiv.org/abs/2606.24775v1) | Compares memory systems and studies preservation/maintenance tradeoffs. | Preserve source evidence and localize updates. No universal “18x rule” is asserted. |
| [SimpleMem, v3, 2026-01-29](https://arxiv.org/abs/2601.02553v3) | Proposes semantic compression, online synthesis, and intent-aware retrieval. | Keep compilation explicit and auditable; no “lossless” or performance guarantee is inherited. |
| [Hindsight, ACL demo, 2026](https://aclanthology.org/2026.acl-demo.27/) | Distinguishes world knowledge, experiences, observations, and opinions in its memory design. | Track memory kind and epistemic status instead of flattening every statement into a fact. |
| [MemR3, v1, 2025-12-23](https://arxiv.org/abs/2512.20237v1) | Proposes reflective retrieval with evidence-gap decisions. | Document retrieve-more/abstain choices without pretending a deterministic selector implements reflective reasoning. |
| [Verifiable Memory Governance survey, v2, 2026-06-11](https://arxiv.org/abs/2604.16548v2) | Organizes governance around five primitives. | Report concrete coverage and missing enforcement, not a GOVERNED verdict. |
| [TMA-NM, v1, 2026-06-23](https://arxiv.org/abs/2606.24322v1) | Examines authenticated origin, non-escalating derivation, and root evidence under stated trust assumptions. | Reject structural authority escalation and deduplicate roots, while disclosing that file metadata is unauthenticated. |
| [MemSecBench, v1, 2026-07-29](https://arxiv.org/abs/2607.27080v1) | Separates write, execute, and forget checkpoints, including benign preservation. | Add negative fixtures for stored instructions and residual copies; no attack-success claim follows from a passing fixture. |
| [AuthMem-Bench, v2, 2026-08-04](https://arxiv.org/abs/2608.01679v2) | Studies authority collapse during consolidation across adapted configurations. | Separate source content from user intent and keep authorization outside memory prose. |
| [Deployment-Time Memorization, v2, 2026-07-09](https://arxiv.org/abs/2606.10062v2) | Studies privacy risks from retained and derived agent memory. | Include local derived tiers/backups in residue inventory and avoid equating literal absence with erasure. |

These are author-reported research findings in differing tasks, models, datasets, and assumptions. Their scores are not comparable release benchmarks. Some are preprints; dates above identify the inspected version, not peer-review certification. This source set is a bounded review, not a claim to cover every paper available.

The local suite tests synthetic structure, scope, time, lineage, compile acceptance, path handling, migration, and residue behavior. It does not test real providers, native runtime hooks, authenticated users, hostile OS-level mutation, embedding quality, semantic abstention calibration, model resistance to injection, or cross-family behavior. Cross-model/security 2.5 certification remains a later workstream.
