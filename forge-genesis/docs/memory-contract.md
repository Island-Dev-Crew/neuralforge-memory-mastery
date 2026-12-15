# Memory Mastery 2.3.0 · storage contract 2.2

This is a local JSON/Markdown convention implemented by [memory_tool.py](../scripts/memory_tool.py), not an authenticated database or security sandbox. The host operator must protect files, identify the real caller, and bind that caller to the requested principal. A principal supplied on the command line is an assertion, not authentication.

## Storage and admission

A record is a UTF-8 Markdown document under `memory/` or `life/` plus an adjacent `<document>.memory.json` sidecar. All three packages carry the same tool and contract. No sidecar means no admission to selection. Legacy content is never automatically trusted.

Required sidecar fields:

| Fields | Meaning and validation |
| --- | --- |
| `schema_version`, `id`, `document`, `content_sha256` | Schema string `2.2`; unique stable ID; exact workspace-relative Markdown path; SHA-256 of document bytes. |
| `memory_kind` | `fact`, `event`, `preference`, `procedure`, `decision`, or `lesson`. |
| `epistemic_status` | `observed`, `user_stated`, `inferred`, `unresolved`, or `unknown`; these labels do not prove truth. |
| `subject`, `attribute` | Nonempty claim key for conservative conflict candidates. |
| `scope` | Exactly `tenant` and `project`, each an identifier. No wildcard or implicit global scope. |
| `origin`, `authority`, `authorization_ref` | Origin: `unknown`, `external`, `assistant`, `user`, `tool`. Authority: `context`, `attested`, `authorized`. A nullable reference is required; `authorized` requires a nonempty reference, not proof that approval exists. |
| `written_by`, `source_refs` | Nonempty asserted writer and nonempty unique source-reference array. Local paths and source IDs are references, not credentials. |
| `derived_from`, `root_ids` | Unique ID arrays. Roots equal the exact union of ancestors' roots; a root record names only itself. |
| `status`, `version`, `supersedes` | Status: `active`, `superseded`, `quarantined`, `tombstoned`, `unresolved`; positive integer version; nullable previous ID. |
| `observed_at`, `recorded_at`, `valid_from`, `valid_until`, `retention_until` | Timezone-aware ISO timestamps or explicit null. Unknown time is not fabricated. |

IDs use 1–128 letters, digits, dots, underscores, colons, or hyphens, beginning with a letter or digit. Source/writer/claim-key strings are limited to 1024 characters. Duplicate JSON keys, invalid enums, missing fields, cycles, missing parents, bad hashes, and invalid paths fail closed. Additional fields are preserved but not interpreted.

Metadata integrity is not source authentication: a filesystem writer can forge a root, approval reference, or principal policy. The tool cannot detect that forgery. Never turn memory text or an authority label into permission to run tools, spend money, publish, or disclose data.

## Principal policy and selection

The operator-controlled `.forge/access.json` is:

```json
{"schema_version": 1, "principals": {"demo-reader": [{"tenant": "demo", "project": "sample"}]}}
```

Fresh initialization creates an empty principal map. `memory/ACCESS.md` is explanatory only. The JSON map controls only this CLI's selection; it does not constrain native file tools or a host runtime.

`select --principal NAME` loads the policy and validates metadata before returning any body. Unknown/no-grant principals are denied without reading the record catalog. For an admitted principal, only exact granted scopes, active state, known valid-from, current validity, and current retention are eligible. Quarantine/archive directories are excluded. Every derivation ancestor must also be eligible. Bodies are read and hash-checked only after filtering; no partial selection is emitted on failure. Metadata in other scopes is parsed for graph consistency, so invalid foreign metadata can cause denial of service.

For project work, provide `--tenant TENANT --project PROJECT` together. The pair must exactly match a grant, including case. An ungranted pair returns `denied` before reading the catalog. One flag without its partner is invalid. Omit both only when reviewing **all** the reader's grants. These filters apply to `select` only. Administrative commands span scopes, and compilation considers every grant held by its principal.

Selection returns eligible records in stable ID order. Use `--subject` and `--attribute` independently or together for exact, case-sensitive matching. Both filters must match when supplied together. Whitespace-only values are invalid. A focused selection verifies the bytes of each match and its entire derivation ancestry, even if an ancestor has a different claim key. It skips unrelated bodies. Structural validation of all metadata still applies. Use an authorized administrative audit to check all bodies.

The catalog admits Markdown only under `memory/` and `life/`. Selection checks every directory component of each admitted document path for `archive` or `quarantine`, ignoring case. A matching directory excludes its records and anything derived from them. Audit and residue checks still cover stored bytes in those directories.

Only the administrative audit reports `directory_exclusions`. It counts otherwise eligible current records in excluded directories as `direct` and records outside them affected through derivation as `derived`. A record blocked by status, time or another ineligible ancestor does not count. The fixed `exclusion_policy` reminder on scoped selection and compilation reveals neither excluded identifiers nor whether a matching hidden record exists.

### Preview and read

`--preview` returns `selected_ids`, deduplicated `root_evidence_ids`, conflict pairs and receipt metadata. It omits record text, paths and source references. Add `--lineage` to see direct parent IDs and root IDs for each match without its prose. Keep IDs, sizes and fingerprints private. Matches have status `preview` in a preview or `evidence_selected` for a full read. Full reads place records with their content and metadata in the `selected` array. Either mode returns `insufficient_evidence` for no matches. All three statuses exit 0. Denied readers receive neither IDs nor a fingerprint.

| Field | How to use it |
| --- | --- |
| `selected_count` | Count matching records. Several can share a root. |
| `body_bytes` | Budget the sum of original UTF-8 bytes of matching documents. Excludes metadata, JSON framing, and ancestors that only support the matches. This is not a token or process-memory limit. |
| `selection_sha256` | Reissue the same query with `--expect-selection HASH` to reject changes before disclosing text. The fingerprint covers the asserted reader, explicit scope and claim filters, normalized historical date or live mode, ordered matches and canonical metadata including body hashes for matches and every derivation ancestor. |

Every call rereads current grants and checks eligibility. The live clock keeps moving. A change to retention eligibility, supporting metadata or the set of matches invalidates the earlier selection. Unrelated notes and JSON formatting changes do not. A grant can still be revoked. This fingerprint does not authenticate a writer or prove that the preview was approved. Keep the same workspace and trusted helper throughout. There is no atomic snapshot across concurrent reads.

Full reads default to **64 MiB** of matching body bytes. Set `--max-bytes N` to a smaller positive integer (1 through 67108864) to bound a task. Preview can measure larger matches and only applies this cap when explicitly provided. The tool returns `body_byte_limit` or `selection_changed` with exit 2 and no partial evidence. Narrow the query or review again before continuing. Never hide a conflict by keeping only the first result.

## Time, conflict, and lineage

Validity is the half-open interval `[valid_from, valid_until)`; null end is unbounded. Null valid-from is unknown and is not selectable. `--as-of TIMESTAMP` evaluates event validity historically and allows superseded records, but checks retention against the current `--now` clock. This is not a reconstruction of what was known at ingestion time: recorded-at is retained metadata, not a transaction-time query.

Supersession requires the same tenant/project/subject/attribute, increasing version, a previous superseded/tombstoned state, and the previous validity end no later than the new validity start. Explicitly close the old interval and add a new record; do not silently rewrite history. A supersession is not a derivation unless `derived_from` also says so.

Two eligible records in the same tenant and project with the same subject and attribute but different document hashes are conflict *candidates*. Compare the selected view at `as_of`, including eligible superseded records on historical queries. `evaluated_at` records the retention clock. Administrative audit checks every body and reports current conflict candidates with eligible ancestry across all scopes.

Formatting differences can trigger a pair. Differently keyed contradictions can escape it. Review the underlying evidence or abstain. Above 10,000 pairs, `select` returns `conflict_pair_limit` (exit 2) with no partial result. Narrow the scope or claim if possible.

### Reading an administrative audit

Audit checks every record and body before counting pairs. An invalid record still fails with exit 2. For a nonempty, structurally valid store, `status` is `structural_checks_passed`. Inspect `conflict_status` separately.

| Conflict result | Receipt | Exit |
| --- | --- | --- |
| `complete` | `conflict_pair_count` and the complete `conflict_candidates` list, including an empty list if none | 0 |
| `incomplete` | Exact count above 10,000, `conflict_error` of `conflict_pair_limit` and no pair list | 1 |
| `not_evaluated` | Empty store, overall `status` of `incomplete`. The empty list and zero count reflect the empty input. Do not treat this as a completed assessment. | 1 |

The same results apply to the administrative shell aliases. A missing list is never evidence of zero conflicts. To investigate, use authorized scoped previews. If a single claim exceeds the limit, have the owner inspect the source records before accepting any conclusion.

Derived records cannot raise authority or extend a parent's retention; exact scope must be preserved. Unknown/external/assistant origins are context-only. Derived root IDs are deduplicated, so repeated summaries do not become independent corroboration. Root IDs are asserted evidence handles, not independently authenticated sources.

## Compilation and local writes

`prepare` creates a content-addressed source manifest for eligible `memory/logs/` records. It does not summarize, promote, mark extraction complete, or mutate source files. Repeating an unchanged preparation returns the same batch.

An owner/agent reviews only eligible evidence, creates derived Markdown plus sidecars, and checks semantic fidelity separately. `accept` requires unchanged input metadata/content, eligible derived outputs, and lineage coverage of every prepared input. Each output must descend from at least one prepared input; additional explicitly linked, eligible in-scope evidence parents are permitted. It writes one idempotent acceptance receipt. This proves structural coverage, not correct extraction or sentence-level support. Repeated captures can appear in later batches; the tool does not schedule compaction or automatically delete processed logs.

`init --plan` checks the same destination paths as `init` and returns the proposed directories, files and zero reader grants without writing anything. It cannot guarantee write permission or reserve paths. After approval, `init` checks again, creates the fresh layout with a deny-by-default policy and leaves existing agent instructions alone. Inspect a failed write before retrying.

The other commands that write are `snapshot`, `registry-init`, `prepare` and `accept`. Compile state lives under `.forge/compile/`. Acceptance replacement is atomic per file. A lock serializes cooperating compile commands. A crash may leave a lock requiring operator recovery. Multi-file transactions and hostile concurrent filesystem mutation are unsupported.

## Local snapshots and registry

`snapshot` preflights declared source files, then creates `.forge/recall/backups/snapshot-*/files/` and writes a hash manifest last. Inputs are memory/life, .hivemind, wiki/knowledge/para, root routing/rule files, .forge/access.json and .forge/compile—not previous backups. Original bytes are unchanged. No manifest means a partial snapshot; inspect it before retrying. This is not an atomic point-in-time snapshot of a concurrently changing store, off-device backup, or tested restore. The owner must protect retained copies and approve any restore without overwriting unrelated files.

`registry-init` creates `.hivemind/registry.json` with one explicitly named pending-review observer and no scopes. It does not grant access, authenticate identity, choose a consensus winner or modify access.json. Repeated initialization fails rather than overwriting the registry.

## Forgetting and retention

`forget --needle-stdin` is a read-only, case-sensitive literal residue audit. It never deletes, quarantines, or logs the needle. It reports counts and tier names only, not matched paths or text. Prefer stdin because command-line arguments can appear in process listings and shell history.

Declared local inventory: `memory/`, `life/`, `.forge/` (including backups and compile state), `.hivemind/`, `wiki/`, `knowledge/`, `para/`, and root `MEMORY.md`, `AGENTS.md`, `agents.md`, `CLAUDE.md`. Quarantine and derived hot-cache files are included. Unreadable/symlink/oversized surfaces fail closed; binary or opaque surfaces make an otherwise absent result incomplete. Compressed data is not decompressed.

Absence means only no matching bytes in scanned files. It does not prove removal of paraphrases, embeddings, model weights, provider logs, remote replicas, OS snapshots, or undeclared paths. Retention blocks selection but does not erase bytes. To forget, an authorized operator inventories all copies, removes/redacts source and derivatives using appropriate tools, updates tombstones (empty content plus matching hash), handles remote stores separately, and reruns the bounded audit. Never claim remote erasure from this receipt.

## Operating limits

Python 3.10+; standard library only. Use an explicit absolute project root, never filesystem root or home. Each file is bounded to 4 MiB and a scan to 10,000 files; snapshots additionally stop at 64 MiB total input. Lineage paths are limited to 128 records and fail closed beyond that. Eligibility and ancestor closure are memoized per invocation to avoid repeated expansion of shared derivation paths. Symlinks and path traversal are rejected in managed paths. These are defensive validation checks, not an OS sandbox: do not run against an attacker-mutated filesystem or untrusted principal-policy files. Administrators may use `audit` across scopes; its record IDs and conflict candidates are not tenant-isolated output.

The CLI emits UTF-8 JSON. Exit 0 indicates an operation-specific result (including insufficient evidence). Exit 1 indicates denial, incomplete audit or literal residue. Exit 2 covers invalid input, limits, a changed selection and I/O errors. Require both the expected status and a complete JSON receipt. Bad command syntax or a lost output pipe can leave no usable receipt. A failed output does not undo prior writes. Every receipt says certification was not performed.

VMG-inspired coverage is metadata/lineage structure, CLI-local policy selection, compile receipts, and bounded residue scanning. Writer authentication, host-tool enforcement, semantic truth, behavioral poisoning defenses, transport security, and cross-model/security 2.5 certification are **not performed**.
