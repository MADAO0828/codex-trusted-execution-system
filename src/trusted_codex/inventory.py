"""Secret-free static inventory generation."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .adapters import all_adapters
from .manifest import build_candidate_manifest
from .models import InventoryReport


def build_inventory(
    root: str | Path,
    *,
    runtime_evidence: dict[str, Any] | None = None,
    profile: str = ".local",
) -> InventoryReport:
    root_path = Path(root).resolve()
    categories: dict[str, list[dict[str, Any]]] = {}
    for adapter in all_adapters(root_path, runtime_evidence=runtime_evidence):
        result = adapter.inspect()
        categories[result.category] = [
            {
                "status": result.status,
                "paths": result.paths,
                "issues": result.issues,
                "facts": result.facts,
            }
        ]
    candidate = build_candidate_manifest(root_path, profile=profile)
    return InventoryReport(
        root=str(root_path),
        generated_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        categories=categories,
        candidate_manifest=candidate.as_dict(),
    )
