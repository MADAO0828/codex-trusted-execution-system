"""Minimal build backend placeholder for offline source-tree use."""

def build_wheel(*args, **kwargs):  # pragma: no cover - packaging is out of scope
    raise RuntimeError("trusted-codex is intended to run from its source tree")

def build_sdist(*args, **kwargs):  # pragma: no cover
    raise RuntimeError("trusted-codex is intended to run from its source tree")
