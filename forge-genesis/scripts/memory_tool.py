#!/usr/bin/env python3
"""Memory Mastery local contracts with focused recall. Python 3.10+, standard library only.

Canonical source: forge-genesis/scripts/memory_tool.py. Identical copies are
distributed in every package. This helper is not an adversarial OS sandbox.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile

VERSION = "2.3.0"
SCHEMA = "2.2"
SIDECAR = ".memory.json"
MAX_BYTES = 4 * 1024 * 1024
MAX_BODY_BYTES = 64 * 1024 * 1024
MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024
SHA256 = re.compile("[a-f0-9]{64}")
EXCLUSION_POLICY = ("Records inside archive or quarantine directories and their descendants "
                    "are excluded. Ask an administrator to review the audit counts.")
MAX_FILES = 10000
MAX_CONFLICT_PAIRS = 10000
MAX_LINEAGE_DEPTH = 128
AUTHORITY = {"context": 0, "attested": 1, "authorized": 2}
STATES = {"active", "superseded", "quarantined", "tombstoned", "unresolved"}
NOT_CHECKED = ["writer_authentication", "runtime_enforcement", "semantic_truth",
               "model_behavior", "remote_replicas", "cross_model_certification"]
TIERS = ("memory", "life", ".forge", ".hivemind", "wiki", "knowledge", "para")
ROOT_FILES = ("MEMORY.md", "AGENTS.md", "agents.md", "CLAUDE.md")
REQUIRED = {
    "schema_version", "id", "document", "content_sha256", "memory_kind",
    "epistemic_status", "subject", "attribute", "scope", "origin", "authority",
    "authorization_ref", "written_by", "source_refs", "derived_from", "root_ids",
    "status", "version", "supersedes", "observed_at", "recorded_at", "valid_from",
    "valid_until", "retention_until",
}


class ContractError(Exception):
    pass


def need(condition, code):
    if not condition:
        raise ContractError(code)


def stamp(value):
    need(isinstance(value, str), "invalid_timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ContractError("invalid_timestamp") from None
    need(parsed.tzinfo is not None and "T" in value, "invalid_timestamp")
    return parsed.astimezone(timezone.utc)


def identifier(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value))


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 1024


def strings(value, required=False, ids=False):
    return (isinstance(value, list) and (bool(value) or not required)
            and all(identifier(x) if ids else nonempty(x) for x in value)
            and len(set(value)) == len(value))


def scope_ok(value):
    return (isinstance(value, dict) and set(value) == {"tenant", "project"}
            and all(identifier(v) for v in value.values()))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
            + "\n").encode("utf-8")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate_json_key")
        result[key] = value
    return result


class Store:
    def __init__(self, path, now):
        candidate = Path(path)
        need(candidate.is_absolute(), "root_must_be_absolute")
        need(candidate.exists() and candidate.is_dir(), "root_missing")
        need(not candidate.is_symlink(), "symlink_not_supported")
        self.root = candidate.resolve()
        need(self.root not in (Path("/"), Path.home().resolve()), "broad_root_rejected")
        need(len(self.root.parts) >= 3, "broad_root_rejected")
        self.now = stamp(now)
        self.now_text = self.now.isoformat().replace("+00:00", "Z")

    def path(self, relative, exists=True):
        need(isinstance(relative, str) and "\\" not in relative and "\x00" not in relative,
             "unsafe_path")
        pure = PurePosixPath(relative)
        need(relative and not pure.is_absolute() and all(x not in ("..", ".") for x in pure.parts),
             "unsafe_path")
        need(str(pure) == relative, "unsafe_path")
        target = self.root.joinpath(*pure.parts)
        for part in [target, *target.parents]:
            if part == self.root:
                break
            need(not part.is_symlink(), "symlink_not_supported")
        if exists:
            need(target.exists(), "file_missing")
        return target

    def read(self, relative):
        target = self.path(relative)
        info = target.stat()
        need(stat.S_ISREG(info.st_mode), "regular_file_required")
        need(info.st_mode & 0o444, "unreadable_file")
        need(info.st_size <= MAX_BYTES, "file_size_limit")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(target, flags)
            with os.fdopen(fd, "rb") as stream:
                data = stream.read(MAX_BYTES + 1)
        except OSError:
            raise ContractError("unreadable_file") from None
        need(len(data) <= MAX_BYTES, "file_size_limit")
        return data

    def load(self, relative):
        try:
            return json.loads(self.read(relative).decode("utf-8"), object_pairs_hook=unique_keys,
                              parse_constant=lambda _: (_ for _ in ()).throw(ContractError("invalid_json")))
        except (UnicodeError, ValueError):
            raise ContractError("invalid_json") from None

    def files(self, tiers):
        found = []
        for tier in tiers:
            path = self.path(tier, exists=False)
            if not path.exists():
                continue
            if path.is_file():
                found.append(tier)
                continue
            need(path.is_dir(), "regular_directory_required")
            need(path.stat().st_mode & 0o444 and path.stat().st_mode & 0o111, "unreadable_directory")
            def onerror(_):
                raise ContractError("unreadable_directory")
            for directory, dirs, files in os.walk(path, followlinks=False, onerror=onerror):
                dirs.sort()
                files.sort()
                for name in dirs:
                    item = Path(directory) / name
                    need(not item.is_symlink(), "symlink_not_supported")
                    mode = item.stat().st_mode
                    need(mode & 0o444 and mode & 0o111, "unreadable_directory")
                for name in files:
                    item = Path(directory) / name
                    need(not item.is_symlink(), "symlink_not_supported")
                    need(item.is_file(), "regular_file_required")
                    found.append(item.relative_to(self.root).as_posix())
                    need(len(found) <= MAX_FILES, "file_count_limit")
        return sorted(found)

    def write(self, relative, value, replace=False):
        need(relative.startswith(".forge/compile/"), "write_scope_rejected")
        target = self.path(relative, exists=False)
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path(relative, exists=False)
        data = encoded(value)
        if target.exists() and not replace:
            need(self.read(relative) == data, "existing_file_differs")
            return
        if target.exists():
            self.read(relative)
        fd, temporary = tempfile.mkstemp(prefix=".write-", dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @contextmanager
    def compile_lock(self):
        directory = self.path(".forge/compile", exists=False)
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = self.path(".forge/compile/lock", exists=False)
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise ContractError("compile_busy_manual_recovery_required") from None
        os.close(fd)
        try:
            yield
        finally:
            path.unlink()

    def records(self):
        need(self.path("memory", exists=False).is_dir(), "memory_directory_missing")
        records = {}
        for sidecar in self.files(("memory", "life")):
            if not sidecar.endswith(SIDECAR):
                continue
            record = self.load(sidecar)
            validate_record(record)
            self.path(record["document"], exists=False)
            need(sidecar == record["document"] + SIDECAR, "sidecar_document_mismatch")
            need(record["document"].startswith(("memory/", "life/"))
                 and record["document"].endswith(".md"), "document_scope_rejected")
            need(record["id"] not in records, "duplicate_id")
            records[record["id"]] = record
        validate_lineage(records)
        return records

    def body(self, record):
        data = self.read(record["document"])
        need(digest(data) == record["content_sha256"], "content_hash_mismatch")
        if record["status"] == "tombstoned":
            need(not data.strip(), "tombstone_contains_content")
        try:
            return data.decode("utf-8"), len(data)
        except UnicodeError:
            raise ContractError("document_not_utf8") from None

    def allowed(self, principal):
        need(identifier(principal), "invalid_principal")
        policy = self.load(".forge/access.json")
        need(isinstance(policy, dict) and policy.get("schema_version") == 1
             and type(policy.get("schema_version")) is int
             and isinstance(policy.get("principals"), dict), "invalid_access_policy")
        for actor, scopes in policy["principals"].items():
            need(identifier(actor) and isinstance(scopes, list)
                 and all(scope_ok(scope) for scope in scopes), "invalid_access_policy")
        return policy["principals"].get(principal, [])


def validate_record(r):
    need(isinstance(r, dict) and REQUIRED <= r.keys(), "missing_record_fields")
    need(r["schema_version"] == SCHEMA, "unsupported_schema")
    need(identifier(r["id"]) and nonempty(r["written_by"]), "invalid_attribution")
    need(nonempty(r["subject"]) and nonempty(r["attribute"]), "invalid_claim_key")
    need(isinstance(r["content_sha256"], str)
         and SHA256.fullmatch(r["content_sha256"]), "invalid_content_hash")
    need(r["memory_kind"] in ("fact", "event", "preference", "procedure", "decision", "lesson"), "invalid_kind")
    need(r["epistemic_status"] in ("observed", "user_stated", "inferred", "unresolved", "unknown"), "invalid_epistemic_status")
    need(scope_ok(r["scope"]), "invalid_scope")
    need(r["origin"] in ("unknown", "external", "assistant", "user", "tool"), "invalid_origin")
    need(r["authority"] in AUTHORITY, "invalid_authority")
    need(r["authorization_ref"] is None or nonempty(r["authorization_ref"]), "invalid_authorization_ref")
    if r["origin"] in ("unknown", "external", "assistant"):
        need(r["authority"] == "context", "origin_authority_mismatch")
    if r["authority"] == "authorized":
        need(nonempty(r["authorization_ref"]), "authorization_ref_required")
    need(strings(r["source_refs"], required=True), "invalid_source_refs")
    need(strings(r["derived_from"], ids=True) and strings(r["root_ids"], required=True, ids=True), "invalid_lineage")
    need(r["status"] in STATES, "invalid_status")
    need(type(r["version"]) is int and r["version"] >= 1, "invalid_version")
    need(r["supersedes"] is None or identifier(r["supersedes"]), "invalid_supersedes")
    for key in ("observed_at", "recorded_at", "valid_from", "valid_until", "retention_until"):
        if r[key] is not None:
            stamp(r[key])
    if r["valid_from"] and r["valid_until"]:
        need(stamp(r["valid_from"]) < stamp(r["valid_until"]), "invalid_validity_interval")


def validate_lineage(records):
    visiting, visited, depths = set(), set(), {}
    def visit(uid, depth=1):
        need(depth <= MAX_LINEAGE_DEPTH, "lineage_depth_limit")
        need(uid not in visiting, "lineage_cycle")
        if uid in visited:
            return
        visiting.add(uid)
        r = records[uid]
        roots = set()
        for parent in r["derived_from"]:
            need(parent in records, "missing_lineage_parent")
            visit(parent, depth + 1)
            p = records[parent]
            need(r["scope"] == p["scope"], "lineage_scope_mismatch")
            need(AUTHORITY[r["authority"]] <= AUTHORITY[p["authority"]], "authority_escalation")
            if p["retention_until"]:
                need(r["retention_until"] is not None
                     and stamp(r["retention_until"]) <= stamp(p["retention_until"]), "retention_escalation")
            roots.update(p["root_ids"])
        depths[uid] = 1 + max((depths[parent] for parent in r["derived_from"]), default=0)
        need(depths[uid] <= MAX_LINEAGE_DEPTH, "lineage_depth_limit")
        if not r["derived_from"]:
            roots = {uid}
        need(set(r["root_ids"]) == roots, "root_evidence_mismatch")
        if r["supersedes"]:
            previous = records.get(r["supersedes"])
            need(previous is not None, "missing_prior_version")
            need(previous["scope"] == r["scope"] and previous["subject"] == r["subject"]
                 and previous["attribute"] == r["attribute"], "supersession_key_mismatch")
            need(previous["version"] < r["version"], "invalid_version_order")
            need(previous["status"] in ("superseded", "tombstoned")
                 and previous["valid_until"] is not None and r["valid_from"] is not None
                 and stamp(previous["valid_until"]) <= stamp(r["valid_from"]),
                 "supersession_not_closed")
        visiting.remove(uid)
        visited.add(uid)
    for uid in sorted(records):
        visit(uid)


def scope_key(scope):
    return scope["tenant"], scope["project"]


def eligible(r, scopes, now, moment):
    as_of = moment or now
    if scopes is not None and scope_key(r["scope"]) not in scopes:
        return False
    if r["status"] not in ({"active", "superseded"} if moment is not None else {"active"}):
        return False
    if r["retention_until"] and stamp(r["retention_until"]) <= now:
        return False
    if r["valid_from"] is None or stamp(r["valid_from"]) > as_of:
        return False
    if r["valid_until"] and stamp(r["valid_until"]) <= as_of:
        return False
    return True


def eligible_records(records, scopes, now, moment=None):
    """Apply one event clock to every record and its complete ancestry."""
    @lru_cache(maxsize=None)
    def disposition(uid):
        r = records[uid]
        if not eligible(r, scopes, now, moment):
            return "ineligible"
        parents = {disposition(parent) for parent in r["derived_from"]}
        if "ineligible" in parents:
            return "ineligible"
        if any(part.casefold() in {"archive", "quarantine"}
               for part in PurePosixPath(r["document"]).parts[1:-1]):
            return "direct"
        return "derived" if parents & {"direct", "derived"} else "eligible"

    selected = []
    excluded = {"direct": 0, "derived": 0}
    for uid, row in sorted(records.items()):
        outcome = disposition(uid)
        if outcome == "eligible":
            selected.append(row)
        elif outcome in excluded:
            excluded[outcome] += 1
    return selected, excluded


def eligible_selection(store, principal, scope=None, moment=None):
    scopes = {scope_key(s) for s in store.allowed(principal)}
    if scope is not None:
        scopes.intersection_update({scope_key(scope)})
    if not scopes:
        return None, {}
    records = store.records()
    selected, _ = eligible_records(records, scopes, store.now, moment)
    return selected, records


def select_records(store, principal):
    """Compilation still verifies every eligible record in all granted scopes."""
    selected, records = eligible_selection(store, principal)
    for row in selected or ():
        store.body(row)
    return selected, records


def selection_filters(args):
    moment = stamp(args.as_of) if args.as_of is not None else None
    scope = None
    if args.tenant is not None or args.project is not None:
        scope = {"tenant": args.tenant, "project": args.project}
        need(scope_ok(scope), "invalid_scope_filter")
    for value in (args.subject, args.attribute):
        need(value is None or nonempty(value), "invalid_claim_filter")
    need(not args.lineage or args.preview, "lineage_requires_preview")
    if args.expect_selection is not None:
        need(SHA256.fullmatch(args.expect_selection), "invalid_selection_hash")
    limit = None if args.preview else MAX_BODY_BYTES
    if args.max_bytes is not None:
        need(re.fullmatch("[1-9][0-9]{0,7}", args.max_bytes)
             and int(args.max_bytes) <= MAX_BODY_BYTES, "invalid_byte_limit")
        limit = int(args.max_bytes)
    return moment, scope, limit


def supporting_ids(selected, records):
    # Narrowing the answer must never drop checks on the evidence it uses.
    required = {r["id"] for r in selected}
    pending = list(required)
    while pending:
        for parent in records[pending.pop()]["derived_from"]:
            if parent not in required:
                required.add(parent)
                pending.append(parent)
    return required


def select(store, args):
    moment, scope, limit = selection_filters(args)
    eligible_rows, records = eligible_selection(store, args.principal, scope, moment)
    if eligible_rows is None:
        return receipt(store, status="denied"), 1
    selected = [r for r in eligible_rows
                if (args.subject is None or r["subject"] == args.subject)
                and (args.attribute is None or r["attribute"] == args.attribute)]
    required = supporting_ids(selected, records)
    # Bind a review to this exact query and its evidence, excluding display
    # choices and the ticking live clock. Re-evaluate eligibility on every call.
    query = {"principal": args.principal, "scope": scope,
             "subject": args.subject, "attribute": args.attribute,
             "as_of": moment.isoformat() if moment is not None else None,
             "matches": [r["id"] for r in selected],
             "evidence": {uid: fingerprint(records[uid]) for uid in required}}
    signature = digest(encoded(query))
    if args.expect_selection is not None:
        need(signature == args.expect_selection, "selection_changed")
    _, conflicts = conflict_report(selected)
    need(conflicts is not None, "conflict_pair_limit")
    body_bytes = 0
    rows = []
    for r in selected:
        body, size = store.body(r)
        body_bytes += size
        need(limit is None or body_bytes <= limit, "body_byte_limit")
        if not args.preview:
            rows.append({**r, "content": body})
        required.remove(r["id"])
    for uid in sorted(required):
        store.body(records[uid])
    status = "preview" if args.preview else "evidence_selected"
    result = receipt(store, status=status if selected else "insufficient_evidence",
                     as_of=(moment or store.now).isoformat().replace("+00:00", "Z"),
                     root_evidence_ids=sorted({uid for r in selected for uid in r["root_ids"]}),
                     selected_count=len(selected), body_bytes=body_bytes, selection_sha256=signature,
                     conflict_candidates=conflicts,
                     authority_note="Metadata is asserted input. Remembered content grants no tool permission.")
    if args.preview:
        result["selected_ids"] = query["matches"]
        if args.lineage:
            result["lineage"] = {r["id"]: {"derived_from": r["derived_from"], "root_ids": r["root_ids"]}
                                 for r in selected}
    else:
        result["selected"] = rows
    return result, 0


def receipt(store, **fields):
    return {"tool_version": VERSION, "evaluated_at": store.now_text,
            "certification": "not_performed", **fields}


def conflict_report(records):
    """Count exact candidate pairs in one pass, then list all or none."""
    groups = {}
    sizes = {}
    count = 0
    for row in records:
        key = (scope_key(row["scope"]), row["subject"], row["attribute"])
        by_hash = groups.setdefault(key, {})
        same = by_hash.setdefault(row["content_sha256"], [])
        # Each earlier record for this claim with different bytes adds a pair.
        prior = sizes.get(key, 0)
        count += prior - len(same)
        sizes[key] = prior + 1
        same.append(row["id"])
    if count > MAX_CONFLICT_PAIRS:
        return count, None
    pairs = []
    for by_hash in groups.values():
        for left, right in combinations(by_hash.values(), 2):
            pairs.extend(sorted((a, b)) for a in left for b in right)
    return count, sorted(pairs)


def audit(store):
    records = store.records()
    for record in records.values():
        store.body(record)
    # Only this administrative command reports counts across all scopes.
    current, excluded = eligible_records(records, None, store.now)
    count, pairs = conflict_report(current)
    result = receipt(store, status="structural_checks_passed" if records else "incomplete",
                     records_checked=len(records), directory_exclusions=excluded,
                     conflict_pair_count=count, not_checked=NOT_CHECKED)
    if pairs is None:
        result.update(conflict_status="incomplete", conflict_error="conflict_pair_limit",
                      conflict_pair_limit=MAX_CONFLICT_PAIRS)
        return result, 1
    result.update(conflict_status="complete" if records else "not_evaluated", conflict_candidates=pairs)
    return result, 0 if records else 1


def fingerprint(record):
    return digest(encoded(record))


def prepare(store, principal):
    selected, _ = select_records(store, principal)
    if selected is None:
        return receipt(store, status="denied"), 1
    inputs = [r for r in selected if r["document"].startswith("memory/logs/")]
    need(bool(inputs), "no_eligible_captures")
    manifest = {"schema_version": 1, "principal": principal,
                "inputs": [{"id": r["id"], "document": r["document"],
                            "sha256": r["content_sha256"], "record_sha256": fingerprint(r)}
                           for r in inputs]}
    batch = digest(encoded(manifest))
    with store.compile_lock():
        store.write(f".forge/compile/batches/{batch}.json", manifest)
    return receipt(store, status="prepared", batch_id=batch, input_ids=[r["id"] for r in inputs],
                   manifest=f".forge/compile/batches/{batch}.json",
                   next_step="Read scoped source documents; validate derived outputs; explicitly accept."), 0


def accept(store, principal, batch, output_ids):
    need(SHA256.fullmatch(batch), "invalid_batch_id")
    selected, records = select_records(store, principal)
    if selected is None:
        return receipt(store, status="denied"), 1
    available = {r["id"]: r for r in selected}
    with store.compile_lock():
        manifest = store.load(f".forge/compile/batches/{batch}.json")
        need(digest(encoded(manifest)) == batch, "batch_manifest_changed")
        need(manifest.get("principal") == principal, "batch_principal_mismatch")
        source_ids = set()
        for item in manifest["inputs"]:
            r = available.get(item["id"])
            need(r is not None and fingerprint(r) == item["record_sha256"], "batch_inputs_changed")
            source_ids.add(r["id"])
        need(bool(output_ids) and len(set(output_ids)) == len(output_ids), "invalid_output_ids")
        outputs = [available.get(uid) for uid in output_ids]
        need(all(r is not None and r["id"] not in source_ids
                 and not r["document"].startswith("memory/logs/") for r in outputs), "invalid_outputs")
        @lru_cache(maxsize=None)
        def ancestors(uid):
            result = set(records[uid]["derived_from"])
            for parent in records[uid]["derived_from"]:
                result.update(ancestors(parent))
            return frozenset(result)
        need(all(ancestors(r["id"]) & source_ids for r in outputs), "output_unrelated_to_batch")
        coverage = set().union(*(ancestors(r["id"]) for r in outputs))
        need(source_ids <= coverage, "outputs_do_not_cover_inputs")
        entry = {"inputs": {uid: fingerprint(available[uid]) for uid in sorted(source_ids)},
                 "outputs": {r["id"]: fingerprint(r) for r in outputs}}
        path = ".forge/compile/accepted.json"
        state = store.load(path) if store.path(path, exists=False).exists() else {"schema_version": 1, "batches": {}}
        need(isinstance(state, dict) and state.get("schema_version") == 1
             and isinstance(state.get("batches"), dict), "invalid_accepted_state")
        if batch in state["batches"]:
            need(state["batches"][batch] == entry, "accepted_batch_differs")
            status = "already_accepted"
        else:
            state["batches"][batch] = entry
            store.write(path, state, replace=True)
            status = "accepted"
    return receipt(store, status=status, batch_id=batch, output_ids=sorted(output_ids),
                   not_checked=["semantic_extraction_quality", "model_behavior"]), 0


def forget(store, needle):
    need(isinstance(needle, str) and bool(needle.strip()) and len(needle) <= 4096, "invalid_needle")
    need(store.path("memory", exists=False).is_dir(), "memory_directory_missing")
    hits, opaque, scanned = 0, 0, 0
    counts = {}
    for path in store.files((*TIERS, *ROOT_FILES)):
        data = store.read(path)
        scanned += 1
        try:
            content = data.decode("utf-8")
            if "\x00" in content:
                opaque += 1
        except UnicodeError:
            opaque += 1
            content = ""
        if needle.encode("utf-8") in data:
            hits += 1
            tier = path.split("/")[0] if "/" in path else "root_documents"
            counts[tier] = counts.get(tier, 0) + 1
    status = ("literal_residue_found" if hits else
              "incomplete" if opaque or not scanned else "no_literal_residue_in_scanned_files")
    return receipt(store, status=status, matching_files=hits, matching_tiers=counts,
                   scanned_files=scanned, opaque_files=opaque, erasure_verified=False,
                   not_checked=["semantic_equivalence", "remote_replicas", "provider_logs",
                                "OS_snapshots", "model_weights", "undeclared_paths"]), int(bool(hits or opaque or not scanned))


def migrate(store):
    need(store.path("memory", exists=False).is_dir(), "memory_directory_missing")
    files = store.files(("memory", "life"))
    proposals = []
    occupied = set()
    for sidecar in files:
        if sidecar.endswith(SIDECAR):
            existing = store.load(sidecar)
            need(isinstance(existing, dict) and identifier(existing.get("id")), "invalid_existing_identity")
            need(existing["id"] not in occupied, "duplicate_migration_id")
            occupied.add(existing["id"])
    existing_files = set(files)
    for path in files:
        if not path.endswith(".md") or path + SIDECAR in existing_files:
            continue
        if Path(path).name.startswith("."):
            continue
        raw = store.read(path)
        try:
            legacy_text = raw.decode("utf-8")
        except UnicodeError:
            raise ContractError("document_not_utf8") from None
        claimed_ids = re.findall(r"(?m)^[ \t]*id[ \t]*:[ \t]*(.*)$", legacy_text)
        need(len(claimed_ids) <= 1, "ambiguous_legacy_identity")
        uid = "legacy-" + digest(path.encode())[:24]
        identity_review = "provisional_path_mapping"
        if claimed_ids:
            candidate = claimed_ids[0].split("#", 1)[0].strip()
            if len(candidate) >= 2 and candidate[0] == candidate[-1] and candidate[0] in ("'", '"'):
                candidate = candidate[1:-1]
            need(identifier(candidate), "invalid_legacy_identity")
            uid = candidate
            identity_review = "preserved_claimed_id_requires_review"
        need(uid not in occupied, "duplicate_migration_id")
        occupied.add(uid)
        record = {
            "schema_version": SCHEMA, "id": uid, "document": path,
            "content_sha256": digest(raw), "memory_kind": "fact",
            "epistemic_status": "unknown", "subject": "unknown", "attribute": "unknown",
            "scope": {"tenant": "unknown", "project": "unknown"},
            "origin": "unknown", "authority": "context", "authorization_ref": None,
            "written_by": "unknown", "source_refs": ["legacy-path:" + path],
            "derived_from": [], "root_ids": [uid], "status": "quarantined",
            "version": 1, "supersedes": None, "observed_at": None, "recorded_at": None,
            "valid_from": None, "valid_until": None, "retention_until": None,
        }
        proposals.append({"sidecar": path + SIDECAR, "record": record,
                          "identity_review": identity_review,
                          "lineage_review": "unresolved_not_imported"})
    return receipt(store, status="dry_run_only", proposals=proposals,
                   unchanged="All source bytes; authority, consent and scope require owner review."), 0


def write_new(store, relative, data):
    target = store.path(relative, exists=False)
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    store.path(relative, exists=False)
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def snapshot(store):
    need(store.path("memory", exists=False).is_dir(), "memory_directory_missing")
    tiers = ("memory", "life", ".hivemind", "wiki", "knowledge", "para",
             ".forge/access.json", ".forge/compile", *ROOT_FILES)
    sources = {}
    total = 0
    for path in store.files(tiers):
        data = store.read(path)
        total += len(data)
        need(total <= MAX_SNAPSHOT_BYTES, "snapshot_size_limit")
        sources[path] = data
    need(bool(sources), "empty_snapshot")
    # Preflight data before creating any backup; no recursive backups of backups.
    parent = store.path(".forge/recall/backups", exists=False)
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    directory = Path(tempfile.mkdtemp(prefix="snapshot-", dir=parent))
    relative = directory.relative_to(store.root).as_posix()
    manifest = {"schema_version": 1, "captured_at": store.now_text,
                "files": {p: digest(data) for p, data in sorted(sources.items())}}
    for path, data in sources.items():
        write_new(store, relative + "/files/" + path, data)
    # A manifest is written last; absence means a partial, unaccepted snapshot.
    write_new(store, relative + "/manifest.json", encoded(manifest))
    return receipt(store, status="local_snapshot_created", snapshot=relative,
                   files_copied=len(sources), bytes_copied=total,
                   not_checked=["concurrent_source_mutation", "remote_copies", "restore_execution"]), 0


def registry_init(store, principal, runtime):
    need(identifier(principal) and identifier(runtime), "invalid_registry_identity")
    need(store.path("memory", exists=False).is_dir(), "memory_directory_missing")
    path = ".hivemind/registry.json"
    need(not store.path(path, exists=False).exists(), "registry_already_exists")
    value = {"schema_version": 1, "created_at": store.now_text,
             "principals": {principal: {"runtime": runtime, "role": "observer",
                                       "status": "pending_review", "scopes": []}}}
    write_new(store, path, encoded(value))
    return receipt(store, status="local_registry_initialized",
                   not_checked=["identity_authentication", "transport", "consensus"],
                   authority_note="Registry membership grants no memory or tool access."), 0


def initialize(store, plan=False):
    # Preflight every destination before the first write; existing agent rules stay untouched.
    directories = ["memory", "memory/logs", "memory/wiki", "memory/connections", "memory/recall",
                   "memory/quarantine", "life", "life/projects", "life/areas", "life/resources", "life/archive"]
    files = {
        ".forge/access.json": encoded({"schema_version": 1, "principals": {}}),
        "MEMORY.md": b"# Memory routing\n\nNo memory has been admitted. Use the packaged memory_tool.py select command.\n",
    }
    for relative in ("memory", "life", "MEMORY.md", ".forge/access.json"):
        need(not store.path(relative, exists=False).exists(), "existing_memory_use_migration")
    forge = store.path(".forge", exists=False)
    if forge.exists():
        need(forge.is_dir(), "regular_directory_required")
    else:
        directories.append(".forge")
    for relative in directories:
        store.path(relative, exists=False)
    if plan:
        return receipt(store, status="planned", directories=directories, files=list(files),
                       reader_grants=0, not_checked=["write_permissions", "concurrent_changes"]), 0
    for relative in directories:
        store.path(relative, exists=False).mkdir(mode=0o700)
    # Exclusive creation: never replace an existing policy or routing document.
    for relative, data in files.items():
        write_new(store, relative, data)
    return receipt(store, status="initialized_no_runtime_hooks",
                   next_step="Owner reviews explicit scopes and records before selection.",
                   not_checked=NOT_CHECKED), 0


def execute(args):
    store = Store(args.root, args.now)
    if args.command == "init":
        return initialize(store, args.plan)
    if args.command == "snapshot":
        return snapshot(store)
    if args.command == "registry-init":
        return registry_init(store, args.principal, args.runtime)
    if args.command == "audit":
        return audit(store)
    if args.command == "select":
        return select(store, args)
    if args.command == "prepare":
        return prepare(store, args.principal)
    if args.command == "accept":
        return accept(store, args.principal, args.batch, args.outputs)
    if args.command == "forget":
        return forget(store, sys.stdin.read(4097) if args.needle_stdin else args.needle)
    if args.command == "migrate":
        return migrate(store)
    raise ContractError("unknown_command")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="Explicit absolute workspace directory; never home or filesystem root")
    parser.add_argument("--now", default=datetime.now(timezone.utc).isoformat(), help="Timezone-aware evaluation clock")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("snapshot", help="Explicit local byte-copy snapshot; includes no remote backup")
    registry_parser = sub.add_parser("registry-init", help="Create a local pending-review registry; grants no authority")
    registry_parser.add_argument("--principal", required=True)
    registry_parser.add_argument("--runtime", required=True)
    init = sub.add_parser("init", help="Plan with --plan or create a fresh local store with no grants")
    init.add_argument("--plan", action="store_true", help="Show proposed paths without writing anything")
    sub.add_parser("audit", help="Check all scopes and report structural and conflict results separately",
                   description="Administrative read of all records. Incomplete conflict lists exit 1.")
    reader = sub.add_parser("select", help="Preview scoped evidence or read a reviewed selection",
                            description="Start with --tenant, --project and --preview. Supply both scope "
                                        "filters together. Omitting both includes every grant. Omitting "
                                        "--preview requests bodies. Check a reviewed fingerprint with "
                                        "--expect-selection.")
    reader.add_argument("--principal", required=True)
    reader.add_argument("--tenant", help="Exact authorized tenant, requires --project")
    reader.add_argument("--project", help="Exact authorized project, requires --tenant")
    reader.add_argument("--as-of", help="Historical event time; retention still checked against --now")
    reader.add_argument("--subject", help="Exact, case-sensitive subject")
    reader.add_argument("--attribute", help="Exact, case-sensitive attribute")
    reader.add_argument("--preview", action="store_true", help="Verify matches and show IDs without record text")
    reader.add_argument("--lineage", action="store_true", help="Map parents and roots by ID during --preview")
    reader.add_argument("--expect-selection", metavar="HASH", help="Require the reviewed selection_sha256")
    reader.add_argument("--max-bytes", metavar="N", help="Limit total matched UTF-8 body bytes (1 to 67108864)")
    prepare_parser = sub.add_parser("prepare", help="Create an idempotent source manifest; does not accept extraction")
    prepare_parser.add_argument("--principal", required=True)
    accept_parser = sub.add_parser("accept", help="Accept checked derived outputs; no LLM execution")
    accept_parser.add_argument("--principal", required=True)
    accept_parser.add_argument("--batch", required=True)
    accept_parser.add_argument("--outputs", nargs="+", required=True)
    forget_parser = sub.add_parser("forget", help="Read-only bounded literal residue audit; does not delete")
    needles = forget_parser.add_mutually_exclusive_group(required=True)
    needles.add_argument("--needle", help="Literal needle; prefer stdin for sensitive text")
    needles.add_argument("--needle-stdin", action="store_true")
    sub.add_parser("migrate", help="Read-only legacy-sidecar proposal; never apply or invent consent")
    args = parser.parse_args()
    try:
        try:
            result, code = execute(args)
        except ContractError as exc:
            result, code = {"status": "invalid", "error": str(exc), "certification": "not_performed"}, 2
        # A constant reminder cannot reveal the existence of hidden evidence.
        if args.command in ("select", "prepare", "accept") and result["status"] != "denied":
            result["exclusion_policy"] = EXCLUSION_POLICY
        payload = encoded(result)
    except (OSError, RecursionError, TypeError, KeyError, ValueError, OverflowError):
        payload, code = encoded({"status": "invalid", "error": "unreadable_or_invalid_input",
                                 "certification": "not_performed"}), 2
    # Emit UTF-8 even on ASCII hosts. Unbuffered writes detect a lost reader
    # here, before interpreter shutdown can turn a verdict into exit 120.
    try:
        remaining = memoryview(payload)
        while remaining:
            written = os.write(1, remaining)
            if not written:
                return 2
            remaining = remaining[written:]
    except OSError:
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
