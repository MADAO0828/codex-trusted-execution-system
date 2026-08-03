from __future__ import annotations

import json
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from trusted_codex.correction import FailureClass, validate_correction_packet
from trusted_codex.adapters import ConfigAdapter
from trusted_codex.cli import main as cli_main
from trusted_codex.deploy import deploy, plan_deploy
from trusted_codex.dispatch import calculate_dispatch, filter_ready_tasks, validate_package_fields
from trusted_codex.inventory import build_inventory
from trusted_codex.manifest import build_candidate_manifest, stale_impact
from trusted_codex.profiles import load_profile
from trusted_codex.runtime import probe_runtime
from trusted_codex.validation import validate_project


class ProjectFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / ".local").mkdir()
        (self.root / ".codex").mkdir()
        (self.root / ".git").mkdir()
        (self.root / "AGENTS.md").write_text("# rules\n", encoding="utf-8", newline="\n")
        (self.root / "trusted-codex.toml").write_text("version = 1\nprofile = '.local'\n", encoding="utf-8", newline="\n")

    def tearDown(self):
        self.temp.cleanup()

    def evidence(self):
        return {"formal": True, "runtime": "test", "identity": {"role": "host"}, "capabilities": {"probe": True}}

    def deploy_gates(self, paths=None):
        return build_candidate_manifest(self.root, paths=paths or ["AGENTS.md"]), {"status": "pass", "exit_code": 0, "root": str(self.root)}


class ValidationTests(ProjectFixture):
    def test_valid_project(self):
        report = validate_project(self.root, runtime_evidence=self.evidence())
        self.assertEqual(report.exit_code, 0)
        self.assertEqual(report.status, "pass")

    def test_missing_root_is_untrusted(self):
        report = validate_project(self.root / "missing")
        self.assertEqual(report.exit_code, 2)

    def test_bom_crlf_is_drift(self):
        (self.root / "AGENTS.md").write_bytes(b"\xef\xbb\xbf# rules\r\n")
        report = validate_project(self.root, runtime_evidence=self.evidence())
        self.assertEqual(report.exit_code, 1)
        rules = next(item for item in report.checks if item.category == "rules")
        self.assertEqual(rules.status, "drift")

    def test_malformed_config(self):
        (self.root / "trusted-codex.toml").write_text("= malformed", encoding="utf-8", newline="\n")
        report = validate_project(self.root, runtime_evidence=self.evidence())
        self.assertEqual(report.exit_code, 2)

    def test_secret_config_is_untrusted(self):
        secret_value = "api_" + "key = abcdefghijkl"
        (self.root / "trusted-codex.toml").write_text(f"token = '{secret_value}'\n", encoding="utf-8", newline="\n")
        report = validate_project(self.root, runtime_evidence=self.evidence())
        self.assertEqual(report.exit_code, 2)

    def test_config_dual_surface(self):
        (self.root / ".codex" / "config.toml").write_text("other = true\n", encoding="utf-8", newline="\n")
        report = validate_project(self.root, runtime_evidence=self.evidence())
        self.assertEqual(report.exit_code, 2)
        config = next(item for item in report.checks if item.category == "config")
        self.assertTrue(any(issue["code"] == "config-dual-surface" for issue in config.issues))

    def test_multi_agent_v2_contract_normal_and_drift(self):
        adapter = ConfigAdapter(Path(__file__).resolve().parents[1])
        normal = adapter._validate_trusted_surface({
            "schema": 1,
            "dispatch": {"capacity_formula": "min(runtime_headroom, policy_ceiling - active_packages, eligible_ready_count)", "integration_package_required": True},
            "runtime": {"multi_agent_v2": {"surface": "features.multi_agent_v2", "enabled": True, "total_session_limit": 9, "root_included": True, "max_children": 8}},
            "contracts": {},
            "candidate": {"manifest_field": "manifest_hash", "candidate_kinds": ["simple", "complex", "build"]},
            "correction": {"failure_classes": ["implementation_defect", "verification_defect", "scope_gap", "environment_blocker", "transport_unknown"]},
            "deploy": {"default_mode": "dry-run", "target_profile": ".local", "apply_requires_validator_pass": True, "candidate_binding_required": True, "atomic_write": True, "rollback_on_failure": True, "forbid_unauthorized_external_targets": True, "forbid_external_candidate_sources": True},
            "validator": {"exit_codes": {"pass": 0, "drift": 1, "untrusted": 2}},
            "canonical": {},
        })
        self.assertFalse(any(issue.code == "config-multi-agent-v2" for issue in normal))
        drift = {
            "schema": 1,
            "dispatch": {"capacity_formula": "min(runtime_headroom, policy_ceiling - active_packages, eligible_ready_count)", "integration_package_required": True},
            "runtime": {"multi_agent_v2": {"surface": "features.multi_agent_v2", "enabled": True, "total_session_limit": 8, "root_included": True, "max_children": 8}},
            "contracts": {},
            "candidate": {"manifest_field": "manifest_hash", "candidate_kinds": ["simple", "complex", "build"]},
            "correction": {"failure_classes": ["implementation_defect", "verification_defect", "scope_gap", "environment_blocker", "transport_unknown"]},
            "deploy": {"default_mode": "dry-run", "target_profile": ".local", "apply_requires_validator_pass": True, "candidate_binding_required": True, "atomic_write": True, "rollback_on_failure": True, "forbid_unauthorized_external_targets": True, "forbid_external_candidate_sources": True},
            "validator": {"exit_codes": {"pass": 0, "drift": 1, "untrusted": 2}},
            "canonical": {},
        }
        self.assertTrue(any(issue.code == "config-multi-agent-v2" for issue in adapter._validate_trusted_surface(drift)))


class ManifestDispatchCorrectionTests(ProjectFixture):
    def test_candidate_hash_and_stale_impact(self):
        candidate = build_candidate_manifest(self.root, paths=["AGENTS.md"])
        self.assertEqual(len(candidate.entries), 1)
        self.assertEqual(len(candidate.digest()), 64)
        self.assertIn(candidate.candidate_kind, {"simple", "complex", "build"})
        self.assertTrue(candidate.candidate_id)
        self.assertTrue(candidate.integration_package_id)
        self.assertEqual(candidate.validate_binding(), [])
        (self.root / "AGENTS.md").write_text("changed\n", encoding="utf-8", newline="\n")
        impact = stale_impact(candidate, self.root)
        self.assertTrue(impact["stale"])

    def test_candidate_kinds_and_binding_tamper(self):
        for kind in ("simple", "complex", "build"):
            candidate = build_candidate_manifest(self.root, paths=["AGENTS.md"], candidate_kind=kind)
            loaded = type(candidate).from_dict(candidate.as_dict())
            self.assertEqual(loaded.candidate_kind, kind)
        payload = build_candidate_manifest(self.root, paths=["AGENTS.md"]).as_dict()
        payload["candidate_id"] = "tampered"
        with self.assertRaises(ValueError):
            type(build_candidate_manifest(self.root)).from_dict(payload)

    def test_candidate_rejects_external_and_metadata_paths(self):
        external = self.root.parent / (self.root.name + "-external.txt")
        external.write_text("external", encoding="utf-8")
        with self.assertRaises(ValueError):
            build_candidate_manifest(self.root, paths=[external])
        with self.assertRaises(ValueError):
            build_candidate_manifest(self.root, paths=[".local/targets.toml"])
        external.unlink(missing_ok=True)

    def test_legacy_manifest_compatibility(self):
        old = build_candidate_manifest(self.root, paths=["AGENTS.md"]).canonical_payload()
        # Simulate the old schema by removing the identity fields and keeping
        # its old hash shape.
        old.pop("candidate_id")
        old.pop("candidate_kind")
        old.pop("integration_package_id")
        import hashlib
        old["manifest_hash"] = hashlib.sha256(json.dumps(old, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")).hexdigest()
        loaded = type(build_candidate_manifest(self.root)).from_dict(old)
        self.assertTrue(loaded.legacy_identity)
        self.assertEqual(loaded.validate_binding(), [])

    def test_capacity_and_lock_dependency_filter(self):
        self.assertEqual(calculate_dispatch(5, 8, 2, 9), 5)
        self.assertEqual(calculate_dispatch(5, 3, 4, 9), 0)
        tasks = [
            {"id": "a", "status": "ready"},
            {"id": "b", "status": "pending", "dependencies": ["a"]},
            {"id": "c", "status": "ready", "locks": ["config"]},
        ]
        ready = filter_ready_tasks(tasks, active_locks={"config"}, completed_ids={"a"})
        self.assertEqual([task.id for task in ready], ["a", "b"])
        self.assertEqual(calculate_dispatch(None, 8, 0, 3), 0)
        self.assertEqual(calculate_dispatch({"status": "unknown"}, 8, 0, 3), 0)

    def test_package_orthogonal_fields(self):
        package = {
            "work_type": "validate",
            "risk_level": "R1",
            "state": "PENDING",
            "complexity": "complex",
            "requested_outcome": "implementation",
            "route": "delegated",
            "integration_package_id": "pkg-001",
        }
        self.assertEqual(validate_package_fields(package), [])
        invalid = dict(package)
        invalid["risk_level"] = "R9"
        self.assertTrue(validate_package_fields(invalid))

    def test_correction_packet_classes(self):
        packet = {
            "packet_version": 1,
            "packet_id": "fix-001",
            "goal": "repair drift",
            "failure_class": FailureClass.DRIFT.value,
            "observed": "BOM",
            "expected": "UTF-8 LF",
            "evidence": [{"path": "AGENTS.md", "sha256": "a" * 64}],
            "correction": "rewrite bytes",
            "authorization": "package scope",
            "write_scope": ["AGENTS.md"],
            "forbidden": ["global config"],
            "verification": ["validate"],
            "rollback": "restore backup",
        }
        self.assertTrue(validate_correction_packet(packet).ok)
        malformed = dict(packet)
        malformed.pop("goal")
        self.assertFalse(validate_correction_packet(malformed).ok)
        secret_packet = dict(packet)
        secret_packet["correction"] = "api_" + "key = abcdefghijkl"
        self.assertEqual(validate_correction_packet(secret_packet).failure_class, FailureClass.UNTRUSTED.value)


class RuntimeDeployInventoryTests(ProjectFixture):
    def test_runtime_cli_requires_ack(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = cli_main(["runtime-probe"])
        self.assertEqual(code, 1)
        self.assertIn("ack-side-effects", output.getvalue())

    def test_runtime_unknown_without_evidence(self):
        result = probe_runtime()
        self.assertEqual(result.status, "unknown")
        self.assertFalse(result.as_dict()["agent_creation_attempted"])

    def test_runtime_formal_and_unsupported(self):
        result = probe_runtime(self.evidence())
        self.assertEqual(result.status, "pass")
        unsupported = probe_runtime({"runtime": "test", "identity": {}, "capabilities": {}})
        self.assertEqual(unsupported.status, "unsupported")

    def test_inventory_is_secret_free_and_has_candidate(self):
        (self.root / ".local" / "payload.txt").write_text("payload", encoding="utf-8", newline="\n")
        report = build_inventory(self.root)
        payload = json.dumps(report.as_dict(), ensure_ascii=False)
        self.assertNotIn("api_key", payload)
        self.assertIsNotNone(report.candidate_manifest)
        self.assertEqual([item["path"] for item in report.candidate_manifest["entries"]], ["AGENTS.md", "trusted-codex.toml"])

    def test_static_only_validation_keeps_runtime_unknown_but_passes(self):
        report = validate_project(self.root, static_only=True)
        self.assertEqual(report.exit_code, 0)
        self.assertTrue(report.static_only)
        runtime = next(item for item in report.checks if item.category == "runtime-evidence")
        self.assertEqual(runtime.status, "unknown")

    def test_deploy_dry_run_and_apply(self):
        dry = deploy(self.root, {".local/result.txt": "ok"})
        self.assertEqual(dry.status, "dry-run")
        self.assertFalse((self.root / ".local" / "result.txt").exists())
        expected = self.root / ".local" / "result.txt"
        expected.write_text("ok", encoding="utf-8", newline="\n")
        manifest, report = self.deploy_gates([".local/result.txt"])
        applied = deploy(self.root, {".local/result.txt": "ok"}, apply=True, candidate_manifest=manifest, validation_report=report)
        self.assertEqual(applied.status, "applied")
        self.assertEqual(applied.candidate_binding["candidate_id"], manifest.candidate_id)
        self.assertEqual((self.root / ".local" / "result.txt").read_text(encoding="utf-8"), "ok")
        backup_dir = self.root / ".local" / ".trusted-codex-backup"
        self.assertTrue((backup_dir / "manifest.json").exists())

    def test_deploy_rejects_out_of_scope(self):
        result = deploy(self.root, {"outside.txt": "no"})
        self.assertEqual(result.status, "untrusted")

    def test_apply_missing_or_stale_gates_rejected(self):
        missing = deploy(self.root, {".local/rejected.txt": "no"}, apply=True)
        self.assertEqual(missing.status, "untrusted")
        manifest, report = self.deploy_gates()
        (self.root / "AGENTS.md").write_text("changed\n", encoding="utf-8", newline="\n")
        stale = deploy(self.root, {".local/rejected.txt": "no"}, apply=True, candidate_manifest=manifest, validation_report=report)
        self.assertEqual(stale.status, "untrusted")
        self.assertFalse((self.root / ".local" / "rejected.txt").exists())

    def test_apply_rejects_unbound_artifact(self):
        manifest, report = self.deploy_gates(["AGENTS.md"])
        result = deploy(self.root, {".local/unbound.txt": "no"}, apply=True, candidate_manifest=manifest, validation_report=report)
        self.assertEqual(result.status, "untrusted")
        self.assertTrue(any(issue["code"] == "candidate-artifact-missing" for issue in result.issues))
        self.assertFalse((self.root / ".local" / "unbound.txt").exists())

    def test_apply_rejects_external_artifact_without_source_binding(self):
        external = (self.root.parent / (self.root.name + "-unbound.txt")).resolve()
        manifest, report = self.deploy_gates(["AGENTS.md"])
        result = deploy(
            self.root,
            {str(external): "no"},
            apply=True,
            allow_authorized_absolute_targets=True,
            authorized_absolute_targets={external},
            candidate_manifest=manifest,
            validation_report=report,
        )
        self.assertEqual(result.status, "untrusted")
        self.assertTrue(any(issue["code"] == "candidate-artifact-unbound" for issue in result.issues))
        external.unlink(missing_ok=True)

    def test_profile_authorized_absolute_target_requires_profile(self):
        external = (self.root.parent / (self.root.name + "-authorized.txt")).resolve()
        profile_path = self.root / ".local" / "targets.toml"
        profile_path.write_text(
            "version = 1\n"
            "allow_authorized_absolute_targets = true\n"
            f"authorized_absolute_targets = ['{str(external).replace(chr(92), '/') }']\n"
            "[sources]\n"
            f"'{str(external).replace(chr(92), '/')}' = 'AGENTS.md'\n",
            encoding="utf-8",
            newline="\n",
        )
        profile = load_profile(profile_path)
        dry = deploy(
            self.root,
            profile.artifacts,
            allow_authorized_absolute_targets=profile.allow_authorized_absolute_targets,
            authorized_absolute_targets=set(profile.authorized_absolute_targets),
        )
        self.assertEqual(dry.status, "dry-run")
        self.assertTrue(dry.actions[0].target.endswith("-authorized.txt"))
        manifest, report = self.deploy_gates()
        applied = deploy(
            self.root,
            profile.artifacts,
            apply=True,
            allow_authorized_absolute_targets=profile.allow_authorized_absolute_targets,
            authorized_absolute_targets=set(profile.authorized_absolute_targets),
            source_paths=profile.source_paths,
            candidate_manifest=manifest,
            validation_report=report,
        )
        self.assertEqual(applied.status, "applied")
        self.assertEqual(external.read_text(encoding="utf-8"), "# rules\n")
        external.unlink(missing_ok=True)

    def test_profile_external_source_rejected(self):
        profile_path = self.root / ".local" / "targets.toml"
        outside = self.root.parent / "outside-source.txt"
        outside.write_text("secret source", encoding="utf-8")
        profile_path.write_text(
            f"[sources]\n'answer.txt' = '{str(outside).replace(chr(92), '/')}'\n",
            encoding="utf-8",
            newline="\n",
        )
        with self.assertRaises(ValueError):
            load_profile(profile_path)
        outside.unlink(missing_ok=True)

    def test_deploy_rollback(self):
        first = self.root / ".local" / "first.txt"
        first.write_text("old", encoding="utf-8")
        second = self.root / ".local" / "second.txt"
        second.write_text("new", encoding="utf-8")
        source_dir = self.root / "sources"
        source_dir.mkdir()
        (source_dir / "first.txt").write_text("new", encoding="utf-8")
        (source_dir / "second.txt").write_text("new", encoding="utf-8")
        manifest, report = self.deploy_gates(["sources/first.txt", "sources/second.txt"])
        real_replace = __import__("trusted_codex.deploy", fromlist=["os"]).os.replace
        calls = {"count": 0}

        def fail_second(source, target):
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("simulated")
            return real_replace(source, target)

        with mock.patch("trusted_codex.deploy.os.replace", side_effect=fail_second):
            result = deploy(
                self.root,
                {".local/first.txt": "new", ".local/second.txt": "new"},
                apply=True,
                candidate_manifest=manifest,
                validation_report=report,
                source_paths={".local/first.txt": source_dir / "first.txt", ".local/second.txt": source_dir / "second.txt"},
            )
        self.assertEqual(result.status, "failed")
        self.assertTrue(result.rollback_performed)
        self.assertEqual(first.read_text(encoding="utf-8"), "old")
        self.assertTrue((self.root / ".local" / ".trusted-codex-backup" / "manifest.json").exists())

    def test_profile_load(self):
        profile_path = self.root / ".local" / "targets.toml"
        profile_path.write_text("version = 1\ntarget_root = '.local'\n[targets]\n'answer.txt' = '42'\n", encoding="utf-8", newline="\n")
        profile = load_profile(profile_path)
        self.assertEqual(profile.root, self.root)
        self.assertEqual(profile.artifacts["answer.txt"], "42")


if __name__ == "__main__":
    unittest.main()
