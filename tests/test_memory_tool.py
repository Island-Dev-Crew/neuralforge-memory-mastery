"""Synthetic contract tests; no models, network, credentials, or user memory."""
import hashlib
import json
import os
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
        result = self.run_tool("audit", expected=1)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["conflict_status"], "not_evaluated")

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
        self.assertEqual(preview["tool_version"], "2.3.0")
        self.assertEqual(preview["root_evidence_ids"], ["root", "two"])
        self.assertEqual(preview["conflict_candidates"], [["one", "two"]])
        self.assertNotIn("selected", preview)
        self.assertNotIn("PRIVATE", json.dumps(preview))
        self.assertNotIn("other", json.dumps(preview))
        full = self.run_tool("select", *args)
        self.assertEqual([r["content"] for r in full["selected"]], ["A_PRIVATE", "B_PRIVATE"])
        self.assertEqual(self.snapshot(), before)

    def test_single_grant_selection_skips_other_granted_bodies(self):
        for tenant, project in [("a", "other"), ("b", "demo")]:
            scope = {"tenant": tenant, "project": project}
            self.policy["principals"]["alice"].append(scope)
            other = self.unit(tenant + project, scope=scope)
            (self.root / other["document"]).write_text("stale")
        self.write_json(".forge/access.json", self.policy)
        self.unit("allowed")
        args = ["--principal", "alice", "--tenant", "a", "--project", "demo"]
        preview = self.run_tool("select", *args, "--preview")
        self.assertEqual(preview["selected_ids"], ["allowed"])
        self.assertEqual(self.run_tool("select", *args)["selected_count"], 1)
        self.assertEqual(self.run_tool("select", "--principal", "alice", expected=2)["error"],
                         "content_hash_mismatch")

    def test_partial_or_invalid_scope_never_falls_back_to_all_grants(self):
        self.unit()
        for scope in (["--tenant", "a"], ["--project", "demo"],
                      ["--tenant", "*", "--project", "demo"]):
            result = self.run_tool("select", "--principal", "alice", *scope, expected=2)
            self.assertEqual(result["error"], "invalid_scope_filter")
            self.assertNotIn("selected", result)

    def test_ungranted_scope_is_denied_before_parsing_catalog(self):
        self.write_json("memory/broken.md.memory.json", {})
        result = self.run_tool("select", "--principal", "alice", "--tenant", "a",
                               "--project", "Demo", "--preview", expected=1)
        self.assertEqual(result["status"], "denied")
        self.assertNotIn("selection_sha256", result)

    def test_lineage_maps_declared_sources_without_returning_notes_or_refs(self):
        self.unit("source", "PRIVATE", subject="original")
        self.unit("summary", "PRIVATE", source_refs=["PRIVATE"], derived_from=["source"],
                  root_ids=["source"])
        self.unit("echo", "PRIVATE", derived_from=["summary"], root_ids=["source"])
        args = ["--principal", "alice", "--subject", "project"]
        preview = self.run_tool("select", *args, "--preview", "--lineage")
        self.assertEqual(preview["lineage"], {
            "summary": {"derived_from": ["source"], "root_ids": ["source"]},
            "echo": {"derived_from": ["summary"], "root_ids": ["source"]}})
        self.assertNotIn("PRIVATE", json.dumps(preview))
        self.assertNotIn("lineage", self.run_tool("select", *args, "--preview"))
        self.assertEqual(self.run_tool("select", *args, "--lineage", expected=2)["error"],
                         "lineage_requires_preview")

    def test_byte_limit_counts_utf8_matches_only_never_truncates_a_conflict(self):
        self.unit("parent", "An ancestor outside the returned claim.", subject="original")
        self.unit("child", "🧭", derived_from=["parent"], root_ids=["parent"])
        self.unit("other", "é")
        args = ["--principal", "alice", "--subject", "project"]
        preview = self.run_tool("select", *args, "--preview")
        self.assertEqual((preview["selected_count"], preview["body_bytes"]), (2, 6))
        full = self.run_tool("select", *args, "--max-bytes", "6")
        self.assertEqual(full["body_bytes"], 6)
        self.assertEqual(full["conflict_candidates"], [["child", "other"]])
        for limit in ("5", "0", "-1", "foo", "67108865"):
            result = self.run_tool("select", *args, "--max-bytes", limit, expected=2)
            self.assertEqual(result["error"], "body_byte_limit" if limit == "5" else "invalid_byte_limit")
            self.assertNotIn("selected", result)
            self.assertNotIn("conflict_candidates", result)

    def test_selection_guard_tracks_claims_and_full_ancestry_even_for_same_ids(self):
        args = ["--principal", "alice", "--subject", "project"]
        self.unit("source", subject="original")
        self.unit("summary", "PRIVATE", derived_from=["source"], root_ids=["source"])
        self.unit("other", subject="different")
        preview = self.run_tool("select", *args, "--preview")
        guard = preview["selection_sha256"]
        self.assertRegex(guard, "^[0-9a-f]{64}$")
        self.unit("other", "Unrelated change", subject="different")
        selected = self.run_tool("select", *args, "--expect-selection", guard, "--max-bytes", "32")
        self.assertEqual(selected["selection_sha256"], guard)
        self.assertEqual(selected["selected"][0]["content"], "PRIVATE")
        self.unit("source", subject="original", source_refs=["fixture:updated"])
        changed = self.run_tool("select", *args, "--expect-selection", guard, expected=2)
        self.assertEqual(changed["error"], "selection_changed")
        self.assertNotIn("PRIVATE", json.dumps(changed))
        guard = self.run_tool("select", *args, "--preview")["selection_sha256"]
        self.unit("summary", "REPLACED", derived_from=["source"], root_ids=["source"])
        self.assertEqual(self.run_tool("select", *args, "--expect-selection", guard,
                                       expected=2)["error"], "selection_changed")

    def test_selection_guard_binds_query_and_principal_but_never_grants_access(self):
        self.unit()
        self.policy["principals"]["bob"] = self.policy["principals"]["alice"]
        self.write_json(".forge/access.json", self.policy)
        guard = self.run_tool("select", "--principal", "alice", "--preview")["selection_sha256"]
        for query in (["bob"], ["alice", "--subject", "project"], ["alice", "--as-of", NOW],
                      ["alice", "--tenant", "a", "--project", "demo"]):
            changed = self.run_tool("select", "--principal", *query, "--expect-selection", guard,
                                    expected=2)
            self.assertEqual(changed["error"], "selection_changed")
        self.write_json(".forge/access.json", {"schema_version": 1, "principals": {}})
        denied = self.run_tool("select", "--principal", "alice", "--expect-selection", guard, expected=1)
        self.assertEqual(denied["status"], "denied")
        self.assertNotIn("selected", denied)

    def test_guard_rechecks_hashes_and_detects_new_conflict_before_disclosure(self):
        record = self.unit("one")
        args = ["--principal", "alice"]
        guard = self.run_tool("select", *args, "--preview")["selection_sha256"]
        path = self.root / record["document"]
        path.write_bytes(b"changed")
        self.assertEqual(self.run_tool("select", *args, "--expect-selection", guard,
                                       expected=2)["error"], "content_hash_mismatch")
        self.unit("one")
        self.unit("two", "Competing note")
        result = self.run_tool("select", *args, "--expect-selection", guard, expected=2)
        self.assertEqual(result["error"], "selection_changed")
        self.assertNotIn("selected", result)
        self.assertEqual(self.run_tool("select", *args, "--expect-selection", "", expected=2)["error"],
                         "invalid_selection_hash")

    def test_json_stdout_is_utf8_even_with_ascii_locale(self):
        self.unit(text="記憶")
        result = subprocess.run([sys.executable, str(TOOL), "--root", str(self.root),
                                 "--now", NOW, "select", "--principal", "alice"],
                                capture_output=True, env={**os.environ, "PYTHONIOENCODING": "ascii"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["selected"][0]["content"], "記憶")

    def test_closed_stdout_does_not_report_success_or_python_shutdown_error(self):
        self.unit(text="PRIVATE")
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as closed_pipe:
            result = subprocess.run([sys.executable, str(TOOL), "--root", str(self.root),
                                     "--now", NOW, "select", "--principal", "alice"],
                                    stdout=closed_pipe, stderr=subprocess.PIPE)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"PRIVATE", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_guard_applies_current_retention_on_a_later_read(self):
        self.unit("one", retention_until="2026-09-10T00:00:00Z")
        args = ["--principal", "alice", "--as-of", "2026-08-15T00:00:00Z"]
        guard = self.run_tool("select", *args, "--preview")["selection_sha256"]
        for now, code in [("2026-09-09T13:00:00Z", 0), ("2026-09-10T00:00:00Z", 2)]:
            result = subprocess.run([sys.executable, str(TOOL), "--root", str(self.root),
                                     "--now", now, "select", *args, "--expect-selection", guard],
                                    capture_output=True)
            self.assertEqual(result.returncode, code)
            if code:
                self.assertEqual(json.loads(result.stdout)["error"], "selection_changed")

    def test_preview_budget_and_empty_results_are_explicit(self):
        self.unit("item", "test")
        args = ["--principal", "alice", "--preview", "--lineage", "--max-bytes", "3"]
        over = self.run_tool("select", *args, expected=2)
        self.assertEqual(over["error"], "body_byte_limit")
        self.assertNotIn("lineage", over)
        empty = self.run_tool("select", *args, "--subject", "absent")
        self.assertEqual(empty["status"], "insufficient_evidence")
        self.assertEqual((empty["selected_count"], empty["body_bytes"], empty["lineage"]), (0, 0, {}))

    def test_equivalent_timezones_use_same_selection_hash(self):
        self.unit()
        args = ["--principal", "alice", "--as-of"]
        preview = self.run_tool("select", *args, "2026-08-15T02:00:00+02:00", "--preview")
        full = self.run_tool("select", *args, "2026-08-15T00:00:00Z",
                             "--expect-selection", preview["selection_sha256"])
        self.assertEqual(full["selected_count"], 1)

    def test_malformed_unicode_in_sidecar_fails_without_showing_a_record(self):
        self.unit("item", "PRIVATE", extra="\ud800")
        result = self.run_tool("select", "--principal", "alice", expected=2)
        self.assertEqual(result["status"], "invalid")
        self.assertNotIn("PRIVATE", json.dumps(result))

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
        result = self.run_tool("select", "--principal", "alice", expected=2)
        self.assertEqual(result["error"], "conflict_pair_limit")
        self.assertNotIn("selected", result)
        audit = self.run_tool("audit", expected=1)
        self.assertEqual(audit["status"], "structural_checks_passed")
        self.assertEqual(audit["records_checked"], 142)
        self.assertEqual(audit["conflict_status"], "incomplete")
        self.assertEqual(audit["conflict_error"], "conflict_pair_limit")
        self.assertEqual(audit["conflict_pair_count"], 10011)
        self.assertNotIn("conflict_candidates", audit)
        self.assertNotIn("note-0", json.dumps(audit))
        (self.root / "memory/wiki/note-0.md").write_text("changed")
        invalid = self.run_tool("audit", expected=2)
        self.assertEqual(invalid["error"], "content_hash_mismatch")
        self.assertNotIn("conflict_status", invalid)

    def test_conflict_boundary_preserves_exact_count_without_order_bias(self):
        for i in range(200):
            self.unit(f"note-{i}", text="first" if i % 2 else "second")
        audit = self.run_tool("audit")
        self.assertEqual(audit["conflict_status"], "complete")
        self.assertEqual(audit["conflict_pair_count"], 10000)
        self.assertEqual(len(audit["conflict_candidates"]), 10000)
        self.assertNotIn("conflict_error", audit)
        self.unit("additional", text="third")
        self.unit("unrelated", attribute="different")
        self.unit("other-scope", scope={"tenant": "b", "project": "demo"})
        over = self.run_tool("audit", expected=1)
        self.assertEqual(over["conflict_pair_count"], 10200)
        self.assertNotIn("conflict_candidates", over)
        scoped = self.run_tool("select", "--preview", "--principal", "alice", "--attribute", "different")
        self.assertEqual(scoped["selected_ids"], ["unrelated"])

    def test_only_admin_receives_path_exclusion_counts(self):
        args = ["--principal", "alice", "--preview", "--subject", "specific"]
        before = self.run_tool("select", *args)
        self.unit("root", document="memory/Archive/root.md", subject="specific")
        self.unit("child", derived_from=["root"], root_ids=["root"], subject="specific")
        self.unit("grandchild", derived_from=["child"], root_ids=["root"], subject="specific")
        self.unit("inactive", document="memory/Archive/inactive.md", status="quarantined")
        self.unit("other", document="life/quarantine/other.md", scope={"tenant": "b", "project": "demo"})
        after = self.run_tool("select", *args)
        self.assertEqual(before, after)
        self.assertIn("archive", after["exclusion_policy"])
        self.assertIn("quarantine", after["exclusion_policy"])
        self.assertNotIn("directory_exclusions", after)
        audit = self.run_tool("audit")
        self.assertEqual(audit["directory_exclusions"], {"direct": 2, "derived": 2})
        self.assertNotIn("grandchild", json.dumps(audit))

    def test_compilation_explains_path_exclusions_without_disclosing_hidden_ids(self):
        self.unit("private-source", document="memory/Quarantine/private.md")
        self.unit("private-child", document="memory/logs/hidden.md",
                  derived_from=["private-source"], root_ids=["private-source"])
        empty = self.run_tool("prepare", "--principal", "alice", expected=2)
        self.assertEqual(empty["error"], "no_eligible_captures")
        self.unit("live", document="memory/logs/live.md")
        prepared = self.run_tool("prepare", "--principal", "alice")
        self.assertEqual(prepared["input_ids"], ["live"])
        args = ["--principal", "alice", "--batch", prepared["batch_id"], "--outputs"]
        invalid = self.run_tool("accept", *args, "private-child", expected=2)
        self.assertEqual(invalid["error"], "invalid_outputs")
        self.unit("derived", derived_from=["live"], root_ids=["live"])
        accepted = self.run_tool("accept", *args, "derived")
        for result in (empty, prepared, invalid, accepted):
            self.assertIn("quarantine", result["exclusion_policy"])
            self.assertNotIn("private-", json.dumps(result))
            self.assertNotIn("directory_exclusions", result)

    def test_audit_aliases_propagate_both_structural_and_conflict_results(self):
        for i in range(142):
            self.unit(f"note-{i}", text=str(i), valid_from="2000-01-01T00:00:00Z")
        for package, script in [("forge-genesis", "activate.sh"), ("forge-genesis", "vmg-check.sh"),
                                ("forge-hivemind", "conflict-report.sh"), ("forge-recall", "lint.sh"),
                                ("forge-recall", "hygiene-lint.sh")]:
            result = subprocess.run(["bash", str(REPO / package / "scripts" / script), str(self.root)],
                                    capture_output=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            receipt = json.loads(result.stdout)
            self.assertEqual(receipt["status"], "structural_checks_passed")
            self.assertEqual(receipt["conflict_status"], "incomplete")
            self.assertEqual(receipt["conflict_pair_count"], 10011)
            self.assertNotIn("conflict_candidates", receipt)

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

    def test_init_plan_is_read_only_and_matches_actual_paths(self):
        for existing in (False, True):
            with tempfile.TemporaryDirectory() as location:
                root = Path(location).resolve()
                if existing:
                    (root / ".forge").mkdir()
                (root / "AGENTS.md").write_text("Keep me")
                inventory = lambda: {p.relative_to(root).as_posix() for p in root.rglob("*")}
                before = inventory()
                plan = self.run_tool("init", "--plan", root=root)
                self.assertEqual(plan["status"], "planned")
                self.assertEqual(inventory(), before)
                self.assertEqual(plan["files"], [".forge/access.json", "MEMORY.md"])
                self.run_tool("init", root=root)
                self.assertEqual(set(plan["directories"] + plan["files"]), inventory() - before)
                self.assertEqual((root / "AGENTS.md").read_text(), "Keep me")

    def test_init_plan_rejects_existing_store_and_rechecks_before_writes(self):
        before = self.snapshot()
        result = self.run_tool("init", "--plan", expected=2)
        self.assertEqual(result["error"], "existing_memory_use_migration")
        self.assertEqual(before, self.snapshot())
        with tempfile.TemporaryDirectory() as location:
            root = Path(location).resolve()
            self.run_tool("init", "--plan", root=root)
            (root / ".forge").write_bytes(b"busy")
            self.run_tool("init", root=root, expected=2)
            self.assertFalse((root / "memory").exists())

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
            self.assertEqual(manifest["version"], "2.3.0")
            self.assertEqual(manifest["memory_model"]["schema_version"], "2.2")
            self.assertEqual((REPO / "VERSION").read_text().strip(), manifest["version"])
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
            for command in ("snapshot", "registry-init", "forget", "prepare", "accept", "audit", "select"):
                self.assertIn(command, entry)
            contract = (directory / "docs/memory-contract.md").read_text()
            self.assertIn("`evidence_selected`", contract)
            self.assertIn("`conflict_status`", contract)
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
        scaffold = REPO / "forge-genesis/scripts/scaffold.sh"
        sync = REPO / "forge-hivemind/scripts/sync-check.sh"
        for script, flag in ((scaffold, "--plan"), (sync, "--preview")):
            usage = subprocess.run(["bash", str(script)], capture_output=True, text=True)
            self.assertEqual(usage.returncode, 2)
            self.assertIn(flag, usage.stderr)
        with tempfile.TemporaryDirectory() as location:
            plan = subprocess.run(["bash", str(scaffold), location, "--plan"], capture_output=True)
            self.assertEqual(plan.returncode, 0, plan.stderr)
            self.assertEqual(json.loads(plan.stdout)["status"], "planned")
            self.assertEqual(list(Path(location).iterdir()), [])
        preview = subprocess.run(["bash", str(sync), str(self.root), "--principal", "alice",
                                  "--tenant", "a", "--project", "demo", "--preview", "--lineage"],
                                 capture_output=True)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("lineage", json.loads(preview.stdout))
        self.assertNotIn("selected", json.loads(preview.stdout))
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

    def test_standalone_packages_agree_on_guarded_sample_and_budget(self):
        guards = set()
        for package in PACKAGES:
            with tempfile.TemporaryDirectory() as location:
                copy = Path(location) / package
                shutil.copytree(REPO / package, copy)
                options = {"root": (copy / "examples/sample-workspace").resolve(),
                           "tool": copy / "scripts/memory_tool.py"}
                args = ["--principal", "demo-reader", "--tenant", "demo", "--project", "sample",
                        "--subject", "synthetic-service", "--attribute", "color"]
                preview = self.run_tool("select", *args, "--preview", "--lineage", **options)
                guards.add(preview["selection_sha256"])
                self.assertEqual(preview["body_bytes"], 31)
                self.assertEqual(preview["selected_count"], 1)
                self.assertEqual(preview["lineage"]["sample-service"]["root_ids"], ["sample-service"])
                guarded = [*args, "--expect-selection", preview["selection_sha256"], "--max-bytes"]
                read = self.run_tool("select", *guarded, "31", **options)
                self.assertEqual(read["selected"][0]["content"], "Synthetic service color: blue.\n")
                denied = self.run_tool("select", *guarded, "30", expected=2, **options)
                self.assertEqual(denied["error"], "body_byte_limit")
        self.assertEqual(len(guards), 1)

    def test_packaged_synthetic_example_is_admitted(self):
        for package in PACKAGES:
            root = (REPO / package / "examples/sample-workspace").resolve()
            self.run_tool("audit", root=root, tool=REPO / package / "scripts/memory_tool.py")
            selected = self.run_tool("select", "--principal", "demo-reader", root=root,
                                     tool=REPO / package / "scripts/memory_tool.py")
            self.assertEqual(selected["root_evidence_ids"], ["sample-service"])


if __name__ == "__main__":
    unittest.main()
