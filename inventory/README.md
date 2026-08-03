# Inventory artifacts

Inventory output is intentionally generated into an ignored path (for example
`inventory/project.generated.json`) or supplied to an external CI artifact
store. It contains relative paths, hashes, statuses, and candidate identity
bindings only; it must not contain machine absolute paths, source contents,
tokens, passwords, or runtime session text.

Generate a report with:

```text
python -m trusted_codex inventory --root . --output inventory/project.generated.json
```

The schema sketch in `manifest.schema.json` is descriptive and has no machine-
specific values.
