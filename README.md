# trusted-codex

`trusted_codex` is a Python 3.12 standard-library package for static trust
checks around Codex project surfaces. It validates rules, configuration,
agents, skills, plugins, MCP manifests, hooks, handoff notes, supplied runtime
evidence, and Git/security metadata without executing discovered components.

## Commands

```text
python -m trusted_codex validate --root .
python -m trusted_codex validate --root . --static-only  # static gate; does not prove runtime capability
python -m trusted_codex inventory --root .
python -m trusted_codex deploy --root .                 # dry-run
python -m trusted_codex deploy --root . --artifacts artifacts.json --apply
python -m trusted_codex deploy --profile .local/targets.toml --manifest .local/candidate.json --validation-report .local/validation-report.json --apply
python -m trusted_codex runtime-probe --evidence evidence.json --ack-side-effects
```

Exit code `0` means the requested check passed, `1` means drift/failure or an
unknown runtime surface, and `2` means unreadable, malformed, or untrusted
input. `runtime-probe` never creates agents; it accepts only explicit formal
evidence and otherwise reports `unknown` or `unsupported`.

Deployment targets are confined to the project `.local` profile by default.
Deployment is dry-run by default and requires `--apply`, a current passing
validation report, and a bound stale-free candidate manifest for writes.
A profile may explicitly authorize an absolute target; it is accepted only
when that profile is supplied and `--apply` is present. Applied writes use
atomic replacement and restore prior bytes when an operation fails.

The package has no third-party dependencies. Run tests with:

```text
C:\Python312\python.exe -m unittest discover -s tests -q
```

The tracked `.local/targets.example.toml` is the only local-profile example;
machine-specific targets, validation reports, runtime evidence, backups, and
inventory output remain ignored. The `inventory/` directory documents the
redacted manifest shape without storing absolute paths or secrets.
