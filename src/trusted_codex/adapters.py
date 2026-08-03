"""Read-only static adapters for the Codex project surface.

Adapters deliberately inspect metadata and hashes only; they never print file
contents and never execute a discovered agent, hook, plugin, or MCP server.
"""

from __future__ import annotations

from pathlib import Path
import re
import tomllib
from typing import Any, Iterable

from .errors import Issue, MalformedError, UnreadableError
from .correction import FIVE_FAILURE_CLASSES
from .manifest import VALID_CANDIDATE_KINDS
from .models import CheckResult
from .safeio import (
    detect_secret,
    issue_from_error,
    load_json,
    load_toml,
    read_text_checked,
    relative_path,
    sha256_file,
    walk_files,
)


def _status_from_facts(facts: dict[str, Any]) -> str:
    if facts.get("secret_detected"):
        return "untrusted"
    if facts.get("bom") or facts.get("crlf") or facts.get("cr"):
        return "drift"
    return "pass"


def _merge_status(statuses: Iterable[str], *, missing: bool = False) -> str:
    values = set(statuses)
    if "untrusted" in values:
        return "untrusted"
    if "malformed" in values or "unreadable" in values:
        return "malformed"
    if "drift" in values:
        return "drift"
    if missing or not values:
        return "missing"
    return "pass"


class StaticAdapter:
    category = "generic"

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

    def inspect(self) -> CheckResult:
        raise NotImplementedError

    def _result(self, status: str, *, issues: list[Issue] | None = None, paths: list[Path] | None = None, facts: dict[str, Any] | None = None) -> CheckResult:
        return CheckResult(
            category=self.category,
            status=status,
            issues=[item.as_dict() for item in (issues or [])],
            paths=[relative_path(self.root, path) for path in (paths or [])],
            facts=facts or {},
        )


class FileSurfaceAdapter(StaticAdapter):
    patterns: tuple[str, ...] = ()
    recursive = True
    parse: str | None = None
    optional = False

    def files(self) -> list[Path]:
        found: list[Path] = []
        if self.recursive:
            all_files = walk_files(self.root)
            for path in all_files:
                rel = relative_path(self.root, path)
                if any(Path(rel).match(pattern) or path.name == pattern for pattern in self.patterns):
                    found.append(path)
        else:
            for pattern in self.patterns:
                found.extend(self.root.glob(pattern))
        return sorted({path for path in found if path.is_file()})

    def inspect(self) -> CheckResult:
        files = self.files()
        if not files:
            return self._result("pass" if self.optional else "missing")
        statuses: list[str] = []
        issues: list[Issue] = []
        facts: dict[str, Any] = {"count": len(files)}
        for path in files:
            try:
                if self.parse == "toml":
                    _, file_facts = load_toml(path)
                elif self.parse == "json":
                    _, file_facts = load_json(path)
                else:
                    _, file_facts = read_text_checked(path)
                status = _status_from_facts(file_facts)
                statuses.append(status)
                if status == "untrusted":
                    issues.append(Issue("secret-detected", "secret-like value detected", relative_path(self.root, path)))
                elif status == "drift":
                    issues.append(Issue("encoding-drift", "BOM or non-LF line ending detected", relative_path(self.root, path), severity="warning"))
            except MalformedError as exc:
                statuses.append("malformed")
                issues.append(issue_from_error("malformed", exc, path))
            except UnreadableError as exc:
                statuses.append("unreadable")
                issues.append(issue_from_error("unreadable", exc, path))
        return self._result(_merge_status(statuses), issues=issues, paths=files, facts=facts)


class RulesAdapter(FileSurfaceAdapter):
    category = "rules"
    patterns = ("AGENTS.md", "AGENTS.override.md", "**/AGENTS.md", "**/AGENTS.override.md")
    parse = None


class ConfigAdapter(StaticAdapter):
    category = "config"

    def _validate_trusted_surface(self, value: dict[str, Any]) -> list[Issue]:
        issues: list[Issue] = []
        if value.get("schema") != 1:
            issues.append(Issue("config-schema", "trusted-codex schema must be 1"))
        dispatch = value.get("dispatch", {})
        if not isinstance(dispatch, dict):
            issues.append(Issue("config-dispatch", "dispatch section must be an object"))
        else:
            formula = str(dispatch.get("capacity_formula", "")).replace(" ", "")
            accepted = {
                "min(runtime_headroom,policy_ceiling-active,eligible_ready)",
                "min(runtime_headroom,policy_ceiling-active_packages,eligible_ready_count)",
            }
            if formula not in accepted:
                issues.append(Issue("config-capacity-formula", "dispatch capacity_formula is unsupported"))
            if not isinstance(dispatch.get("integration_package_required"), bool) or not dispatch.get("integration_package_required"):
                issues.append(Issue("config-integration-package", "integration package binding must be required"))
        runtime = value.get("runtime", {})
        runtime_contract = runtime.get("multi_agent_v2") if isinstance(runtime, dict) else None
        legacy_contracts = value.get("contracts", {})
        legacy_multi = legacy_contracts.get("multi_agent_v2") if isinstance(legacy_contracts, dict) else None
        if runtime_contract is None:
            runtime_contract = legacy_multi
        expected_multi_agent = {
            "surface": "features.multi_agent_v2",
            "enabled": True,
            "total_session_limit": 9,
            "root_included": True,
            "max_children": 8,
        }
        if not isinstance(runtime_contract, dict):
            issues.append(Issue("config-multi-agent-v2", "runtime.multi_agent_v2 contract is missing"))
        else:
            for key, expected in expected_multi_agent.items():
                if runtime_contract.get(key) != expected:
                    issues.append(Issue("config-multi-agent-v2", f"runtime.multi_agent_v2.{key} does not match the trusted contract"))
        if isinstance(runtime, dict) and isinstance(runtime.get("multi_agent_v2"), dict) and isinstance(legacy_multi, dict) and runtime.get("multi_agent_v2") != legacy_multi:
            issues.append(Issue("config-multi-agent-v2", "runtime and legacy multi_agent_v2 surfaces disagree"))
        candidate = value.get("candidate", {})
        if not isinstance(candidate, dict) or candidate.get("manifest_field") != "manifest_hash" or sorted(candidate.get("candidate_kinds", [])) != sorted(VALID_CANDIDATE_KINDS):
            issues.append(Issue("config-candidate-schema", "candidate manifest field/kinds are incomplete"))
        correction = value.get("correction", {})
        if not isinstance(correction, dict) or sorted(correction.get("failure_classes", [])) != sorted(FIVE_FAILURE_CLASSES):
            issues.append(Issue("config-correction-schema", "correction failure classes are incomplete"))
        deploy = value.get("deploy", {})
        if not isinstance(deploy, dict):
            issues.append(Issue("config-deploy-schema", "deploy section must be an object"))
        else:
            if deploy.get("default_mode") != "dry-run" or deploy.get("target_profile") != ".local":
                issues.append(Issue("config-deploy-default", "deploy must default to dry-run and .local"))
            for key in ("apply_requires_validator_pass", "candidate_binding_required", "atomic_write", "rollback_on_failure", "forbid_external_candidate_sources"):
                if deploy.get(key) is not True:
                    issues.append(Issue("config-deploy-gate", f"deploy gate {key} must be true"))
            unauthorized_flag = deploy.get("forbid_unauthorized_targets", deploy.get("forbid_unauthorized_external_targets"))
            if unauthorized_flag is not True:
                issues.append(Issue("config-deploy-gate", "deploy gate forbid_unauthorized_external_targets must be true"))
        canonical = value.get("canonical", {})
        if isinstance(canonical, dict):
            source_name = canonical.get("appendix_source")
            source = self.root / str(source_name) if isinstance(source_name, str) else None
            if source is None or not source.is_file():
                issues.append(Issue("config-appendix-source", "canonical appendix source is missing"))
            else:
                expected_hash = canonical.get("appendix_source_sha256")
                if expected_hash and str(expected_hash).lower() != sha256_file(source).lower():
                    issues.append(Issue("config-appendix-hash", "canonical appendix source hash is stale"))
                expected_bytes = canonical.get("appendix_source_bytes")
                if expected_bytes is not None and int(expected_bytes) != source.stat().st_size:
                    issues.append(Issue("config-appendix-bytes", "canonical appendix source byte count is stale"))
                if not canonical.get("appendix_version"):
                    issues.append(Issue("config-appendix-version", "canonical appendix version is missing"))
                guide_value = canonical.get("appendix")
                guide_path = self.root / str(guide_value).split("#", 1)[0] if isinstance(guide_value, str) else None
                if guide_path is None or not guide_path.is_file():
                    issues.append(Issue("appendix-missing", "Appendix A guide source is missing"))
                else:
                    try:
                        guide_text, guide_facts = read_text_checked(guide_path)
                        if guide_facts.get("bom") or guide_facts.get("crlf") or guide_facts.get("cr"):
                            issues.append(Issue("appendix-drift", "Appendix A guide encoding is not UTF-8 LF"))
                        begin = "<!-- APPENDIX_A_GENERATED:BEGIN -->"
                        end = "<!-- APPENDIX_A_GENERATED:END -->"
                        if begin not in guide_text or end not in guide_text:
                            issues.append(Issue("appendix-drift", "Appendix A generated markers are missing"))
                        else:
                            block = guide_text.split(begin, 1)[1].split(end, 1)[0]
                            appendix = tomllib.loads(block)
                            root_version_match = re.search(r"^规则版本：([^\r\n]+)", source.read_text(encoding="utf-8").splitlines()[0])
                            expected_version = str(canonical.get("appendix_version", root_version_match.group(1) if root_version_match else ""))
                            expected_values = {
                                "version": expected_version,
                                "source": str(canonical.get("appendix_source", "")),
                                "source_sha256": sha256_file(source).upper(),
                                "source_bytes": source.stat().st_size,
                                "stable_anchors": [f"G{index}" for index in range(1, 9)],
                                "work_types": dispatch.get("work_types", ["read", "write", "validate", "operate"]),
                                "risk_levels": dispatch.get("risk_levels", ["R0", "R1", "R2"]),
                                "complexities": dispatch.get("complexities", ["simple", "complex"]),
                                "requested_outcomes": dispatch.get("requested_outcomes", ["answer", "plan", "implementation"]),
                                "routes": dispatch.get("routes", ["direct", "delegated", "sol_takeover"]),
                                "work_states": dispatch.get("work_states", ["PENDING", "RUNNING", "SUCCEEDED", "FAILED", "NOT_EXECUTED", "UNKNOWN"]),
                                "candidate_kinds": candidate.get("candidate_kinds", list(VALID_CANDIDATE_KINDS)),
                                "failure_classes": correction.get("failure_classes", list(FIVE_FAILURE_CLASSES)),
                                "policy_ceiling": dispatch.get("policy_ceiling", 8),
                                "capacity_formula": dispatch.get("capacity_formula", ""),
                                "validator_exit_codes": value.get("validator", {}).get("exit_codes", {"pass": 0, "drift": 1, "untrusted": 2}),
                            }
                            for key, expected in expected_values.items():
                                if appendix.get(key) != expected:
                                    issues.append(Issue("appendix-drift", f"Appendix A field {key} does not match canonical inputs"))
                    except (OSError, UnicodeError, tomllib.TOMLDecodeError, ValueError) as exc:
                        issues.append(Issue("appendix-malformed", f"Appendix A could not be parsed: {exc.__class__.__name__}"))
        return issues

    def inspect(self) -> CheckResult:
        candidates = [self.root / "trusted-codex.toml", self.root / ".codex" / "config.toml", self.root / "config.toml"]
        files = [path for path in candidates if path.is_file()]
        if not files:
            return self._result("missing")
        issues: list[Issue] = []
        statuses: list[str] = []
        parsed: list[tuple[Path, dict[str, Any]]] = []
        for path in files:
            try:
                value, facts = load_toml(path)
                parsed.append((path, value))
                status = _status_from_facts(facts)
                statuses.append(status)
                if status == "untrusted":
                    issues.append(Issue("secret-detected", "secret-like value detected", relative_path(self.root, path)))
                elif status == "drift":
                    issues.append(Issue("encoding-drift", "BOM or non-LF line ending detected", relative_path(self.root, path), severity="warning"))
                if path.name == "trusted-codex.toml" and any(section in value for section in ("schema", "canonical", "dispatch", "candidate", "correction", "deploy")):
                    semantic_issues = self._validate_trusted_surface(value)
                    issues.extend(semantic_issues)
                    if semantic_issues:
                        statuses.append("drift" if all(issue.code.startswith("appendix-drift") for issue in semantic_issues) else "untrusted")
            except (MalformedError, UnreadableError) as exc:
                statuses.append("malformed")
                issues.append(issue_from_error("config-parse", exc, path))
        # A duplicate active surface is unsafe because callers cannot know which
        # config wins.  Exact duplicate content is accepted and recorded.
        if len(parsed) > 1:
            key_sets = [set(value) for _, value in parsed]
            if any(key_sets[index] != key_sets[0] for index in range(1, len(key_sets))):
                statuses.append("untrusted")
                issues.append(Issue("config-dual-surface", "multiple config surfaces expose different top-level keys", severity="error"))
            else:
                issues.append(Issue("config-dual-surface", "multiple config surfaces detected; keep one authoritative surface", severity="warning"))
                statuses.append("drift")
        return self._result(_merge_status(statuses), issues=issues, paths=files, facts={"surfaces": len(files)})


class AgentsAdapter(FileSurfaceAdapter):
    category = "agents"
    patterns = (".agents/**/*.toml", ".codex/agents/**/*.toml", "**/agent*.toml")
    parse = "toml"
    optional = True


class SkillsAdapter(FileSurfaceAdapter):
    category = "skills"
    patterns = (".agents/skills/**/SKILL.md", ".codex/skills/**/SKILL.md", "**/SKILL.md")
    optional = True


class PluginsAdapter(FileSurfaceAdapter):
    category = "plugins"
    patterns = (".codex/plugins/**/*.json", ".codex/plugins/**/*.toml", ".codex/plugins/**/*.md")
    parse = None
    optional = True


class McpAdapter(FileSurfaceAdapter):
    category = "mcp"
    patterns = (".mcp.json", "mcp.json", ".codex/mcp*.json", ".codex/mcp*.toml")
    optional = True

    def inspect(self) -> CheckResult:
        result = super().inspect()
        # MCP manifests are structured and should be parsed when present.
        if result.paths:
            statuses: list[str] = []
            issues = [Issue(item["code"], item["message"], item.get("path"), item.get("severity", "error")) for item in result.issues]
            for rel in result.paths:
                path = self.root / rel
                try:
                    _, facts = load_json(path) if path.suffix == ".json" else load_toml(path)
                    statuses.append(_status_from_facts(facts))
                except (MalformedError, UnreadableError) as exc:
                    statuses.append("malformed")
                    issues.append(issue_from_error("mcp-parse", exc, path))
            result.status = _merge_status(statuses)
            result.issues = [item.as_dict() for item in issues]
        return result


class HooksAdapter(FileSurfaceAdapter):
    category = "hooks"
    patterns = (".codex/hooks/**/*", ".githooks/**/*", "hooks/**/*")
    optional = True


class HandoffAdapter(FileSurfaceAdapter):
    category = "handoff"
    patterns = ("**/*handoff*.md", "**/*resume*.md", "**/handoff.json", "**/resume.json")
    optional = True


class RuntimeEvidenceAdapter(StaticAdapter):
    category = "runtime-evidence"

    def __init__(self, root: str | Path, evidence: dict[str, Any] | None = None):
        super().__init__(root)
        self.evidence = evidence

    def inspect(self) -> CheckResult:
        if self.evidence is None:
            return self._result("unknown", facts={"provided": False})
        if not isinstance(self.evidence, dict):
            return self._result("malformed", issues=[Issue("runtime-evidence-schema", "evidence must be an object")])
        required = {"runtime", "identity", "capabilities"}
        missing = sorted(required - set(self.evidence))
        if missing:
            return self._result("malformed", issues=[Issue("runtime-evidence-schema", "required runtime fields are missing", details={"missing": missing})])
        if detect_secret(str(self.evidence)):
            return self._result("untrusted", issues=[Issue("secret-detected", "secret-like value detected in runtime evidence")])
        if self.evidence.get("creates_agents"):
            return self._result("untrusted", issues=[Issue("runtime-probe-side-effect", "runtime-probe evidence claims agent creation")])
        return self._result("pass", facts={"provided": True, "runtime": self.evidence.get("runtime")})


class GitSecurityAdapter(StaticAdapter):
    category = "git-security"

    def inspect(self) -> CheckResult:
        git_dir = self.root / ".git"
        if not git_dir.exists():
            return self._result("missing", issues=[Issue("git-missing", "repository metadata is absent", severity="warning")])
        issues: list[Issue] = []
        files = [path for path in walk_files(self.root) if ".git" not in path.relative_to(self.root).parts]
        for path in files:
            try:
                text, _ = read_text_checked(path)
            except UnreadableError:
                continue
            if detect_secret(text):
                issues.append(Issue("secret-detected", "secret-like value detected in tracked candidate", relative_path(self.root, path)))
        return self._result("untrusted" if issues else "pass", issues=issues, facts={"git": True, "scanned": len(files)})


def all_adapters(root: str | Path, *, runtime_evidence: dict[str, Any] | None = None) -> list[StaticAdapter]:
    return [
        RulesAdapter(root),
        ConfigAdapter(root),
        AgentsAdapter(root),
        SkillsAdapter(root),
        PluginsAdapter(root),
        McpAdapter(root),
        HooksAdapter(root),
        HandoffAdapter(root),
        RuntimeEvidenceAdapter(root, runtime_evidence),
        GitSecurityAdapter(root),
    ]
