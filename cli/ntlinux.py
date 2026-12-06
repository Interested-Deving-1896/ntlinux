#!/usr/bin/env python3
"""Inspect and validate ntlinux guest-target metadata without changing the host."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "targets.json"
REQUIRED_TARGET_FIELDS = {
    "id", "name", "source", "license", "architectures",
    "image_formats", "firmware", "status", "validation",
}
ALLOWED_IDS = {"windows", "reactos", "libernt"}
ALLOWED_STATUSES = {"existing_external_target", "planned", "experimental", "validated"}


class ManifestError(ValueError):
    pass


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(str(exc)) from exc
    validate_manifest(data)
    return data


def validate_manifest(data: Any) -> None:
    if not isinstance(data, dict):
        raise ManifestError("manifest root must be an object")
    if data.get("contract_version") != 1:
        raise ManifestError("contract_version must be 1")
    targets = data.get("targets")
    if not isinstance(targets, list):
        raise ManifestError("targets must be an array")

    seen: set[str] = set()
    for index, target in enumerate(targets):
        prefix = f"targets[{index}]"
        if not isinstance(target, dict):
            raise ManifestError(f"{prefix} must be an object")
        missing = REQUIRED_TARGET_FIELDS - target.keys()
        if missing:
            raise ManifestError(f"{prefix} missing fields: {', '.join(sorted(missing))}")
        target_id = target["id"]
        if target_id not in ALLOWED_IDS:
            raise ManifestError(f"{prefix}.id is not a supported stable target ID")
        if target_id in seen:
            raise ManifestError(f"duplicate target ID: {target_id}")
        seen.add(target_id)
        if not isinstance(target["name"], str) or not target["name"].strip():
            raise ManifestError(f"{prefix}.name must be a non-empty string")
        if target["status"] not in ALLOWED_STATUSES:
            raise ManifestError(f"{prefix}.status is not recognized")
        if target["validation"] != "not_run" and target["status"] != "validated":
            raise ManifestError(f"{prefix}: validation evidence cannot be implied by status")
        source = target["source"]
        license_info = target["license"]
        if not isinstance(source, dict) or not {"repository", "revision"} <= source.keys():
            raise ManifestError(f"{prefix}.source must declare repository and revision")
        if not isinstance(license_info, dict) or not {"spdx", "redistribution"} <= license_info.keys():
            raise ManifestError(f"{prefix}.license must declare SPDX and redistribution policy")
        for field in ("architectures", "image_formats", "firmware"):
            values = target[field]
            if not isinstance(values, list) or not values or not all(
                isinstance(value, str) and value for value in values
            ):
                raise ManifestError(f"{prefix}.{field} must be a non-empty string array")
    if seen != ALLOWED_IDS:
        raise ManifestError(f"target matrix must contain exactly: {', '.join(sorted(ALLOWED_IDS))}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "list", "show"))
    parser.add_argument("target", nargs="?")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    try:
        manifest = load_manifest(args.manifest)
    except ManifestError as exc:
        print(f"ntlinux: invalid manifest: {exc}", file=sys.stderr)
        return 2

    targets = manifest["targets"]
    if args.command == "validate":
        print(f"valid: {len(targets)} independent targets; no guest boot validation implied")
        return 0
    if args.command == "list":
        for target in targets:
            print(f"{target['id']}\t{target['status']}\t{target['name']}")
        return 0
    for target in targets:
        if target["id"] == args.target:
            print(json.dumps(target, indent=2, sort_keys=True))
            return 0
    print(f"ntlinux: unknown target: {args.target}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
