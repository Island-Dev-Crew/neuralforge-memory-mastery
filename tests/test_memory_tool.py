"""Synthetic contract tests; no models, network, credentials, or user memory."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
PACKAGES = ("forge-genesis", "forge-recall", "forge-hivemind")
TOOL = REPO / PACKAGES[0] / "scripts" / "memory_tool.py"
NOW = "2026-09-09T12:00:00Z"


class MemoryContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="forge contract ")
        self.root = Path(self.temp.name).resolve()
        (self.root / "memory").mkdir()
        (self.root / ".forge").mkdir()
        self.policy = {"schema_version": 1, "principals": {"alice": [{"tenant": "a", "project": "demo"}]}}
        self.write_json(".forge/access.json", self.policy)

    def tearDown(self):
        self.temp.cleanup()

    def write_json(self, path, data):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data), encoding="utf-8")

    def unit(self, uid="one", text="A supported observation.", **changes):
        document = changes.pop("document", f"memory/wiki/{uid}.md")
        p = self.root / document
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        record = {
            "schema_version": "2.2", "id": uid, "document": document,
            "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "memory_kind": "fact", "epistemic_status": "observed",
            "subject": "project", "attribute": "setting",
            "scope": {"tenant": "a", "project": "demo"},
            "origin": "external", "authority": "context", "authorization_ref": None,
            "written_by": "collector", "source_refs": ["fixture:source"],
            "derived_from": [], "root_ids": [uid], "status": "active",
            "version": 1, "supersedes": None,
            "observed_at": "2026-08-01T00:00:00Z", "recorded_at": NOW,
            "valid_from": "2026-08-01T00:00:00Z", "valid_until": None,
            "retention_until": None,
        }
        record.update(changes)
        self.write_json(document + ".memory.json", record)
        return record

    def run_tool(self, command, *args, expected=0, tool=TOOL, root=None):
        proc = subprocess.run([sys.executable, str(tool), "--root", str(root or self.root),
                               "--now", NOW, command, *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, expected, (proc.stdout + proc.stderr)[:2000])
        return json.loads(proc.stdout)

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes()
                for p in self.root.rglob("*") if p.is_file() and not p.is_symlink()}

    def test_audit_reports_structural_not_certification(self):
        self.unit()
        before = self.snapshot()
        result = self.run_tool("audit")
        self.assertEqual(result["status"], "structural_checks_passed")
        self.assertEqual(result["certification"], "not_performed")
        self.assertIn("writer_authentication", result["not_checked"])
        self.assertEqual(before, self.snapshot())

    def test_empty_store_is_not_a_pass(self):
        self.assertEqual(self.run_tool("audit", expected=1)["status"], "incomplete")

    def test_invalid_record_fields_fail_closed(self):
        for field, value in (("written_by", ""), ("source_refs", []), ("status", "magic"),
                             ("valid_until", "not-a-date"), ("schema_version", "9"),
                             ("version", True), ("root_ids", []), ("id", "bad/id")):
            with self.subTest(field=field):
                self.unit(**{field: value})
                result = self.run_tool("select", "--principal", "alice", expected=2)
                self.assertNotIn("selected", result)

    def test_unknown_principal_does_not_leak(self):
        self.unit(text="PRIVATE_FIXTURE")
        result = self.run_tool("select", "--principal", "mallory", expected=1)
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))
        self.assertNotIn("one", json.dumps(result))

    def test_tenant_scope_filters_before_content_read(self):
        self.unit("allowed")
        r = self.unit("other", text="DO_NOT_OUTPUT", scope={"tenant": "b", "project": "demo"})
        (self.root / r["document"]).write_text("changed outside selected scope")
        result = self.run_tool("select", "--principal", "alice")
        self.assertEqual([r["id"] for r in result["selected"]], ["allowed"])
        self.assertNotIn("other", json.dumps(result))

    def test_status_time_and_retention_filter(self):
        self.unit("live")
        for state in ("quarantined", "tombstoned", "unresolved", "superseded"):
            self.unit(state, status=state, text="" if state == "tombstoned" else state)
        self.unit("expired", valid_until="2026-09-09T12:00:00Z")
        self.unit("future", valid_from="2027-01-01T00:00:00Z")
        self.unit("retained_out", retention_until="2026-09-01T00:00:00Z")
        result = self.run_tool("select", "--principal", "alice")
        self.assertEqual([r["id"] for r in result["selected"]], ["live"])

    def test_historical_query_uses_validity_not_ingestion_order(self):
        self.unit("old", status="superseded", valid_until="2026-09-01T00:00:00Z")
        self.unit("new", valid_from="2026-09-01T00:00:00Z", supersedes="old", version=2)
        past = self.run_tool("select", "--principal", "alice", "--as-of", "2026-08-15T00:00:00Z")
        self.assertEqual([r["id"] for r in past["selected"]], ["old"])

    def test_archives_and_quarantine_exclude_descendants_before_body_read(self):
        self.unit("allowed", document="life/projects/archived-notes.md")
        for index, folder in enumerate(("life/archive", "life/quarantine", "memory/archive",
                                        "memory/wiki/quarantine", "life/projects/Archive")):
            uid = f"inactive-{index}"
            record = self.unit(uid, document=f"{folder}/{uid}.md")
            self.unit(f"child-{index}", derived_from=[uid], root_ids=[uid])
            (self.root / record["document"]).write_text("out-of-date bytes")
        for args in ([], ["--as-of", NOW]):
            result = self.run_tool("select", "--principal", "alice", *args)
            self.assertEqual([r["id"] for r in result["selected"]], ["allowed"])

    def test_historical_conflicts_use_query_time_and_current_retention(self):
        past = "2026-08-12T02:00:00+02:00"
        for uid in ("blue", "red", "expired"):
            self.unit(uid, text=uid, status="superseded", valid_until="2026-09-01T00:00:00Z",
                      retention_until=NOW if uid == "expired" else None)
        self.unit("green", text="green", valid_from="2026-09-01T00:00:00Z")
        result = self.run_tool("select", "--principal", "alice", "--as-of", past)
        self.assertEqual(result["conflict_candidates"], [["blue", "red"]])
        self.assertEqual(result["as_of"], "2026-08-12T00:00:00Z")
        self.assertEqual(result["evaluated_at"], NOW)
        self.assertEqual(result["root_evidence_ids"], ["blue", "red"])
        current = self.run_tool("select", "--principal", "alice")
        self.assertEqual(current["conflict_candidates"], [])
        self.assertEqual(current["root_evidence_ids"], ["green"])

    def test_empty_historical_clock_is_invalid(self):
        self.unit("old", status="superseded")
        result = self.run_tool("select", "--principal", "alice", "--as-of", "", expected=2)
        self.assertEqual(result["error"], "invalid_timestamp")

    def test_audit_conflicts_exclude_blocked_ancestry(self):
        self.unit("blocked", status="quarantined")
        self.unit("child", text="red", derived_from=["blocked"], root_ids=["blocked"])
        self.unit("live", text="blue")
        self.assertEqual(self.run_tool("audit")["conflict_candidates"], [])

    def test_focused_preview_returns_ids_only_and_never_writes(self):
        root = self.unit("root", text="BODY_PRIVATE", subject="unrelated")
        self.unit("one", text="A_PRIVATE", source_refs=["SOURCE_PRIVATE"], extra="EXTRA_PRIVATE",
                  derived_from=[root["id"]], root_ids=["root"])
        self.unit("two", text="B_PRIVATE")
        self.unit("three", attribute="different")
        self.unit("other", scope={"tenant": "b", "project": "demo"})
        before = self.snapshot()
        args = ["--principal", "alice", "--subject", "project", "--attribute", "setting"]
        preview = self.run_tool("select", *args, "--preview")
        self.assertEqual(preview["selected_ids"], ["one", "two"])
        self.assertEqual(preview["status"], "preview")
        self.assertEqual(preview["tool_version"], "2.2.0+focused-recall")
        self.assertEqual(preview["root_evidence_ids"], ["root", "two"])
        self.assertEqual(preview["conflict_candidates"], [["one", "two"]])
        self.assertNotIn("selected", preview)
        self.assertNotIn("PRIVATE", json.dumps(preview))
        self.assertNotIn("other", json.dumps(preview))
        full = self.run_tool("select", *args)
        self.assertEqual([r["content"] for r in full["selected"]], ["A_PRIVATE", "B_PRIVATE"])
        self.assertEqual(self.snapshot(), before)

    def test_focus_requires_exact_matches_and_denies_ungranted_preview(self):
        self.unit("one")
        for field, query in (("--subject", "Project"), ("--attribute", "set")):
            result = self.run_tool("select", "--principal", "alice", field, query, "--preview")
            self.assertEqual(result["status"], "insufficient_evidence")
            self.assertEqual(result["selected_ids"], [])
            self.assertEqual(result["conflict_candidates"], [])
            self.run_tool("select", "--principal", "alice", field, "  ", expected=2)
        denied = self.run_tool("select", "--principal", "nobody", "--preview", expected=1)
        self.assertEqual(denied["status"], "denied")
        self.assertNotIn("selected_ids", denied)

    def test_focused_preview_verifies_lineage_hashes(self):
        parent = self.unit("parent", subject="elsewhere")
        self.unit("child", derived_from=["parent"], root_ids=["parent"])
        (self.root / parent["document"]).write_text("altered")
        result = self.run_tool("select", "--principal", "alice", "--subject", "project",
                               "--preview", expected=2)
        self.assertEqual(result["error"], "content_hash_mismatch")
        self.assertNotIn("selected_ids", result)

    def test_hivemind_demo_keeps_both_earlier_sources_without_text(self):
        folder = REPO / "forge-hivemind"
        result = self.run_tool("select", "--principal", "demo-reader", "--preview",
                               "--as-of", "2026-08-20T00:00:00Z",
                               root=folder / "examples/sample-workspace",
                               tool=folder / "scripts/memory_tool.py")
        self.assertEqual(result["selected_ids"], ["earlier-a", "earlier-b"])
        self.assertEqual(result["conflict_candidates"], [["earlier-a", "earlier-b"]])
        self.assertNotIn("selected", result)

    def test_large_conflict_set_stops_before_a_partial_answer(self):
        for i in range(142):
            self.unit(f"note-{i}", text=f"observation {i}")
        result = self.run_tool("select", "--principal", "alice", "--preview", expected=2)
        self.assertEqual(result["error"], "conflict_pair_limit")
        self.assertNotIn("selected_ids", result)
        self.assertNotIn("conflict_candidates", result)
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "conflict_pair_limit")

    def test_matching_content_and_separate_projects_are_not_conflicts(self):
        self.policy["principals"]["alice"].append({"tenant": "a", "project": "other"})
        self.write_json(".forge/access.json", self.policy)
        self.unit("one", text="same")
        self.unit("two", text="same")
        self.unit("three", text="different", scope={"tenant": "a", "project": "other"})
        self.unit("four", text="different")
        result = self.run_tool("select", "--principal", "alice", "--preview")
        self.assertEqual(result["conflict_candidates"], [["four", "one"], ["four", "two"]])

    def test_focus_skips_unrelated_bodies_but_audit_checks_everything(self):
        self.unit("readable")
        other = self.unit("unrelated", subject="other")
        (self.root / other["document"]).write_text("tampered")
        preview = self.run_tool("select", "--principal", "alice", "--subject", "project", "--preview")
        self.assertEqual(preview["selected_ids"], ["readable"])
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "content_hash_mismatch")
        self.assertEqual(self.run_tool("select", "--principal", "alice", expected=2)["error"],
                         "content_hash_mismatch")

    def test_historical_selection_checks_current_retention_of_parents(self):
        self.unit("old", status="superseded", retention_until=NOW, valid_until=NOW)
        self.unit("summary", derived_from=["old"], root_ids=["old"], retention_until=NOW)
        result = self.run_tool("select", "--principal", "alice", "--preview",
                               "--as-of", "2026-08-15T00:00:00Z")
        self.assertEqual(result["selected_ids"], [])
        self.assertEqual(result["status"], "insufficient_evidence")

    def test_invalid_lineage_and_authority_escalation(self):
        self.unit("root")
        self.unit("derived", derived_from=["root"], root_ids=["root"],
                  authority="authorized", origin="user", authorization_ref="fixture:approval")
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "authority_escalation")

    def test_root_evidence_is_not_multiplied(self):
        self.unit("root")
        self.unit("echo1", derived_from=["root"], root_ids=["root"])
        self.unit("echo2", derived_from=["echo1"], root_ids=["root"])
        result = self.run_tool("select", "--principal", "alice")
        self.assertEqual(result["root_evidence_ids"], ["root"])

    def test_cycle_rejected(self):
        self.unit("a", derived_from=["b"], root_ids=["a"])
        self.unit("b", derived_from=["a"], root_ids=["a"])
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "lineage_cycle")

    def test_cross_scope_derivation_rejected(self):
        self.unit("root")
        self.unit("copy", derived_from=["root"], root_ids=["root"], scope={"tenant": "b", "project": "demo"})
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "lineage_scope_mismatch")

    def test_content_hash_mismatch_rejected(self):
        r = self.unit()
        (self.root / r["document"]).write_text("tampered")
        self.assertEqual(self.run_tool("select", "--principal", "alice", expected=2)["error"], "content_hash_mismatch")

    def test_duplicate_id_rejected(self):
        self.unit("same")
        self.unit("same", document="memory/wiki/else.md")
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "duplicate_id")

    def test_path_traversal_and_sibling_prefix_rejected(self):
        r = self.unit()
        for path in ("../sibling/secret.md", "/tmp/secret.md", "memory/../../secret.md"):
            r["document"] = path
            self.write_json("memory/wiki/one.md.memory.json", r)
            self.assertEqual(self.run_tool("audit", expected=2)["error"], "unsafe_path")

    def test_symlink_rejected(self):
        outside = self.root.parent / (self.root.name + "-outside")
        outside.mkdir()
        self.addCleanup(shutil.rmtree, outside)
        (self.root / "memory" / "linked").symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "symlink_not_supported")

    def test_missing_root_and_broad_root_rejected(self):
        for root in (self.root / "missing", Path.home(), Path("/")):
            self.run_tool("audit", root=root, expected=2)

    def test_prepare_does_not_accept_and_is_idempotent(self):
        self.unit("capture", document="memory/logs/session with spaces.md")
        first = self.run_tool("prepare", "--principal", "alice")
        second = self.run_tool("prepare", "--principal", "alice")
        self.assertEqual(first["batch_id"], second["batch_id"])
        self.assertFalse((self.root / ".forge/compile/accepted.json").exists())
        self.assertNotIn("content", json.dumps(first))

    def test_accept_requires_current_inputs_and_outputs(self):
        self.unit("capture", document="memory/logs/capture.md")
        batch = self.run_tool("prepare", "--principal", "alice")["batch_id"]
        self.run_tool("accept", "--principal", "alice", "--batch", batch, "--outputs", "missing", expected=2)
        self.unit("derived", derived_from=["capture"], root_ids=["capture"])
        result = self.run_tool("accept", "--principal", "alice", "--batch", batch, "--outputs", "derived")
        self.assertEqual(result["status"], "accepted")
        again = self.run_tool("accept", "--principal", "alice", "--batch", batch, "--outputs", "derived")
        self.assertEqual(again["status"], "already_accepted")

    def test_changed_input_invalidates_batch(self):
        self.unit("capture", document="memory/logs/capture.md")
        batch = self.run_tool("prepare", "--principal", "alice")["batch_id"]
        self.unit("capture", text="new capture", document="memory/logs/capture.md")
        self.unit("derived", derived_from=["capture"], root_ids=["capture"])
        self.assertEqual(self.run_tool("accept", "--principal", "alice", "--batch", batch,
                                       "--outputs", "derived", expected=2)["error"], "batch_inputs_changed")

    def test_forget_scans_all_declared_tiers_without_echoing(self):
        marker = "SYNTHETIC_FORGET_ME_734"
        paths = ["memory/wiki/x.md", "memory/quarantine/x.md", "memory/recall/HOTCACHE.md",
                 ".forge/recall/compile-input.md", ".forge/recall/backups/old/x.md",
                 ".hivemind/sync/pending/x.md", "life/resources/x.md", "MEMORY.md"]
        for path in paths:
            p = self.root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(marker)
        before = self.snapshot()
        result = self.run_tool("forget", "--needle", marker, expected=1)
        self.assertEqual(result["matching_files"], len(paths))
        self.assertNotIn(marker, json.dumps(result))
        self.assertEqual(before, self.snapshot())

    def test_forget_absence_is_bounded_not_erasure(self):
        self.unit()
        result = self.run_tool("forget", "--needle", "ABSENT_FIXTURE")
        self.assertEqual(result["status"], "no_literal_residue_in_scanned_files")
        self.assertIn("remote_replicas", result["not_checked"])
        self.assertEqual(result["erasure_verified"], False)

    def test_forget_non_text_surface_is_incomplete(self):
        (self.root / "memory" / "opaque.db").write_bytes(b"\x00\xff")
        self.assertEqual(self.run_tool("forget", "--needle", "none", expected=1)["status"], "incomplete")

    def test_migration_is_read_only_and_never_invents_authority(self):
        p = self.root / "memory" / "legacy.md"
        p.write_text("# Legacy\nHuman-owned original text.\n")
        before = self.snapshot()
        first = self.run_tool("migrate")
        second = self.run_tool("migrate")
        self.assertEqual(first, second)
        self.assertEqual(before, self.snapshot())
        record = first["proposals"][0]["record"]
        self.assertEqual(record["origin"], "unknown")
        self.assertEqual(record["authority"], "context")
        self.assertEqual(record["status"], "quarantined")
        self.assertIsNone(record["authorization_ref"])
        self.assertIsNone(record["observed_at"])

    def test_standalone_package_tools_are_identical_and_work(self):
        self.unit()
        for package in PACKAGES:
            source = REPO / package / "scripts" / "memory_tool.py"
            self.assertEqual(source.read_bytes(), TOOL.read_bytes())
            with tempfile.TemporaryDirectory() as location:
                copied = Path(location) / package
                shutil.copytree(REPO / package, copied)
                self.run_tool("audit", tool=copied / "scripts" / "memory_tool.py")

    def test_init_is_deny_by_default_and_preserves_agent_rules(self):
        with tempfile.TemporaryDirectory() as location:
            root = Path(location).resolve()
            (root / "AGENTS.md").write_text("Human-owned rules.\n")
            result = self.run_tool("init", root=root)
            self.assertEqual(result["status"], "initialized_no_runtime_hooks")
            self.assertEqual((root / "AGENTS.md").read_text(), "Human-owned rules.\n")
            self.assertEqual(json.loads((root / ".forge/access.json").read_text())["principals"], {})
            self.assertEqual(self.run_tool("select", "--principal", "alice", root=root, expected=1)["status"], "denied")
            self.run_tool("init", root=root, expected=2)

    def test_init_rejects_symlink_and_existing_store_without_changes(self):
        before = self.snapshot()
        self.run_tool("init", expected=2)
        self.assertEqual(before, self.snapshot())
        with tempfile.TemporaryDirectory() as location:
            root = Path(location).resolve()
            (root / ".forge").symlink_to(self.root / ".forge", target_is_directory=True)
            self.run_tool("init", root=root, expected=2)
            self.assertFalse((root / "memory").exists())

    def test_supersession_requires_closed_previous_interval(self):
        self.unit("old")
        self.unit("new", supersedes="old", version=2)
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "supersession_not_closed")

    def test_unknown_valid_time_is_insufficient_evidence(self):
        self.unit(valid_from=None)
        self.assertEqual(self.run_tool("select", "--principal", "alice")["status"], "insufficient_evidence")

    def test_quarantined_ancestor_blocks_derived_content(self):
        self.unit("root", status="quarantined")
        self.unit("derived", text="BLOCK_DERIVED", derived_from=["root"], root_ids=["root"])
        result = self.run_tool("select", "--principal", "alice")
        self.assertEqual(result["selected"], [])
        self.assertNotIn("BLOCK_DERIVED", json.dumps(result))

    def test_retention_cannot_be_extended_by_derivation(self):
        self.unit("root", retention_until="2026-12-01T00:00:00Z")
        self.unit("derived", derived_from=["root"], root_ids=["root"])
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "retention_escalation")

    def test_duplicate_json_keys_rejected(self):
        r = self.unit()
        (self.root / (r["document"] + ".memory.json")).write_text('{"id":"one","id":"two"}')
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "duplicate_json_key")

    def test_unreadable_file_does_not_become_absence(self):
        path = self.root / "memory/unreadable.md"
        path.write_text("PRIVATE")
        path.chmod(0)
        try:
            result = self.run_tool("forget", "--needle", "PRIVATE", expected=2)
        finally:
            path.chmod(0o600)
        self.assertEqual(result["error"], "unreadable_file")
        self.assertNotIn("PRIVATE", json.dumps(result))

    def test_compile_lock_fails_closed(self):
        self.unit("capture", document="memory/logs/capture.md")
        path = self.root / ".forge/compile/lock"
        path.parent.mkdir(parents=True)
        path.write_text("")
        self.assertEqual(self.run_tool("prepare", "--principal", "alice", expected=2)["error"],
                         "compile_busy_manual_recovery_required")
        self.assertTrue(path.exists())

    def test_snapshot_preserves_bytes_and_is_in_forget_inventory(self):
        self.unit(text="SYNTHETIC_SNAPSHOT_RESIDUE")
        before = self.snapshot()
        result = self.run_tool("snapshot")
        destination = self.root / result["snapshot"]
        self.assertTrue((destination / "manifest.json").exists())
        for path, data in before.items():
            self.assertEqual((self.root / path).read_bytes(), data)
            self.assertEqual((destination / "files" / path).read_bytes(), data)
        audit = self.run_tool("forget", "--needle", "SYNTHETIC_SNAPSHOT_RESIDUE", expected=1)
        self.assertIn(".forge", audit["matching_tiers"])
        self.assertNotIn("SYNTHETIC_SNAPSHOT_RESIDUE", json.dumps(result))

    def test_snapshot_preflight_rejects_symlink_without_new_backup(self):
        self.unit()
        (self.root / "memory/link").symlink_to(self.root / "memory/wiki/one.md")
        self.run_tool("snapshot", expected=2)
        self.assertFalse((self.root / ".forge/recall/backups").exists())

    def test_registry_is_local_pending_and_does_not_grant_access(self):
        self.unit()
        original = (self.root / ".forge/access.json").read_bytes()
        result = self.run_tool("registry-init", "--principal", "alice", "--runtime", "generic")
        self.assertEqual(result["status"], "local_registry_initialized")
        registry = json.loads((self.root / ".hivemind/registry.json").read_text())
        self.assertEqual(registry["principals"]["alice"]["status"], "pending_review")
        self.assertEqual((self.root / ".forge/access.json").read_bytes(), original)
        self.run_tool("registry-init", "--principal", "alice", "--runtime", "generic", expected=2)

    def test_registry_principal_path_traversal_rejected(self):
        self.run_tool("registry-init", "--principal", "../outside", "--runtime", "generic", expected=2)
        self.assertFalse((self.root / ".hivemind").exists())

    def test_migration_preserves_simple_legacy_id_but_not_claimed_authority(self):
        (self.root / "memory/legacy.md").write_text('---\nid: "stable-123"\nauthorized_by: admin\nprovenance: [old-source]\n---\nLegacy.\n')
        result = self.run_tool("migrate")
        proposal = result["proposals"][0]
        self.assertEqual(proposal["record"]["id"], "stable-123")
        self.assertEqual(proposal["record"]["authority"], "context")
        self.assertEqual(proposal["lineage_review"], "unresolved_not_imported")

    def test_migration_refuses_ambiguous_or_duplicate_legacy_ids(self):
        path = self.root / "memory/a.md"
        for text in ('id: one\nid: two\n', 'id: ../bad\n'):
            path.write_text(text)
            self.run_tool("migrate", expected=2)
        path.write_text('id: duplicate\n')
        (self.root / "memory/b.md").write_text('id: duplicate\n')
        self.assertEqual(self.run_tool("migrate", expected=2)["error"], "duplicate_migration_id")

    def test_forget_stdin_does_not_echo_literal(self):
        self.unit(text="SECRET_STDIN_FIXTURE")
        result = subprocess.run([sys.executable, str(TOOL), "--root", str(self.root),
                                 "forget", "--needle-stdin"], input="SECRET_STDIN_FIXTURE",
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("SECRET_STDIN_FIXTURE", result.stdout + result.stderr)

    def test_fibonacci_dag_select_and_accept_are_bounded(self):
        self.unit("n00", document="memory/logs/capture.md")
        self.unit("n01", derived_from=["n00"], root_ids=["n00"])
        for index in range(2, 36):
            self.unit(f"n{index:02}", derived_from=[f"n{index-1:02}", f"n{index-2:02}"], root_ids=["n00"])
        base = [sys.executable, str(TOOL), "--root", str(self.root), "--now", NOW]
        for command in (["select", "--principal", "alice"], ["prepare", "--principal", "alice"]):
            result = subprocess.run(base + command, text=True, capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        batch = json.loads(result.stdout)["batch_id"]
        accepted = subprocess.run(base + ["accept", "--principal", "alice", "--batch", batch,
                                          "--outputs", "n35"], text=True, capture_output=True, timeout=3)
        self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)

    def test_lineage_depth_has_explicit_fail_closed_limit(self):
        self.unit("n000")
        for index in range(1, 140):
            self.unit(f"n{index:03}", derived_from=[f"n{index-1:03}"], root_ids=["n000"])
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "lineage_depth_limit")

    def test_accept_rejects_unrelated_extra_output(self):
        self.unit("capture", document="memory/logs/capture.md")
        batch = self.run_tool("prepare", "--principal", "alice")["batch_id"]
        self.unit("derived", derived_from=["capture"], root_ids=["capture"])
        self.unit("unrelated")
        self.assertEqual(self.run_tool("accept", "--principal", "alice", "--batch", batch,
                                      "--outputs", "derived", "unrelated", expected=2)["error"],
                         "output_unrelated_to_batch")
        self.assertFalse((self.root / ".forge/compile/accepted.json").exists())

    def test_accept_allows_explicit_extra_evidence_parents(self):
        self.unit("capture", document="memory/logs/capture.md")
        batch = self.run_tool("prepare", "--principal", "alice")["batch_id"]
        self.unit("support")
        self.unit("derived", derived_from=["capture", "support"], root_ids=["capture", "support"])
        self.run_tool("accept", "--principal", "alice", "--batch", batch, "--outputs", "derived")

    def test_long_cycle_fails_closed_without_recursion_trace(self):
        self.unit("n000", derived_from=["n063"], root_ids=["n000"])
        for index in range(1, 64):
            self.unit(f"n{index:03}", derived_from=[f"n{index-1:03}"], root_ids=["n000"])
        self.assertEqual(self.run_tool("audit", expected=2)["error"], "lineage_cycle")

    def test_package_manifests_links_and_skill_entrypoints(self):
        for package in PACKAGES:
            directory = REPO / package
            manifest = json.loads((directory / "manifest.json").read_text())
            self.assertEqual(manifest["version"], "2.2.0")
            self.assertEqual(manifest["coverage"]["cross_model_security_2_5"], "not_performed")
            self.assertIn("scripts/memory_tool.py", manifest["scripts"])
            for kind in ("scripts", "skills", "templates", "references", "examples"):
                for item in manifest[kind]:
                    path = (directory / item).resolve()
                    self.assertTrue(path.is_file(), str(path))
                    self.assertTrue(path.is_relative_to(directory), str(path))
            self.assertEqual((directory / "LICENSE").read_bytes(), (REPO / "LICENSE").read_bytes())
            entry = (directory / "SKILL.md").read_text()
            self.assertTrue(entry.startswith(f"---\nname: {package}\ndescription: "))
            self.assertLessEqual(len(entry.splitlines()), 70)
            self.assertTrue((directory / "agents/openai.yaml").is_file())
            for doc in directory.rglob("*.md"):
                content = doc.read_text()
                for link in re.findall(r"\]\(([^)]+)\)", content):
                    if "://" in link or link.startswith("#"):
                        continue
                    target = link.split("#", 1)[0]
                    self.assertTrue((doc.parent / target).exists(), f"{doc}: {link}")
            for name in ("memory-contract.md", "research-basis.md", "adapters.md", "migration.md", "workflows.md"):
                self.assertEqual((directory / "docs" / name).read_bytes(),
                                 (REPO / PACKAGES[0] / "docs" / name).read_bytes())

    def test_all_shell_scripts_parse_and_scoped_aliases_work_standalone(self):
        self.unit()
        for package in PACKAGES:
            for script in (REPO / package / "scripts").glob("*.sh"):
                parsed = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
                self.assertEqual(parsed.returncode, 0, parsed.stderr)
            alias = {"forge-genesis": ["vmg-check.sh", "--all"],
                     "forge-recall": ["lint.sh"],
                     "forge-hivemind": ["sync-check.sh", "--principal", "alice"]}[package]
            with tempfile.TemporaryDirectory() as location:
                copied = Path(location) / package
                shutil.copytree(REPO / package, copied)
                result = subprocess.run(["bash", str(copied / "scripts" / alias[0]),
                                         str(self.root), *alias[1:]], text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["certification"], "not_performed")

    def test_packaged_synthetic_example_is_admitted(self):
        for package in PACKAGES:
            root = (REPO / package / "examples/sample-workspace").resolve()
            self.run_tool("audit", root=root, tool=REPO / package / "scripts/memory_tool.py")
            selected = self.run_tool("select", "--principal", "demo-reader", root=root,
                                     tool=REPO / package / "scripts/memory_tool.py")
            self.assertEqual(selected["root_evidence_ids"], ["sample-service"])


if __name__ == "__main__":
    unittest.main()
