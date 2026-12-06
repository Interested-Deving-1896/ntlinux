#!/usr/bin/env python3
"""Inspect ntlinux target metadata and validate evidence without host side effects."""
from __future__ import annotations

import argparse
import json
import re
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
EVIDENCE_RESULTS = {"passed", "failed", "unsupported", "unknown", "not_run"}
EVIDENCE_TEST_RESULTS = {"passed", "failed", "skipped", "not_run"}


class ManifestError(ValueError):
    pass


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(str(exc)) from exc


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    data = read_json(path)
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
        if not isinstance(target_id, str) or target_id not in ALLOWED_IDS:
            raise ManifestError(f"{prefix}.id is not a supported stable target ID")
        if target_id in seen:
            raise ManifestError(f"duplicate target ID: {target_id}")
        seen.add(target_id)
        if not isinstance(target["name"], str) or not target["name"].strip():
            raise ManifestError(f"{prefix}.name must be a non-empty string")
        if not isinstance(target["status"], str) or target["status"] not in ALLOWED_STATUSES:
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


def validate_evidence(data: Any) -> None:
    required = {
        "schema_version", "target_id", "result", "source", "guest",
        "host", "tests", "captured_at", "limitations",
    }
    if not isinstance(data, dict):
        raise ManifestError("evidence root must be an object")
    missing = required - data.keys()
    if missing:
        raise ManifestError(f"evidence missing fields: {', '.join(sorted(missing))}")
    if data["schema_version"] != 1:
        raise ManifestError("evidence schema_version must be 1")
    if not isinstance(data["target_id"], str) or data["target_id"] not in ALLOWED_IDS:
        raise ManifestError("evidence target_id is not a supported stable ID")
    result = data["result"]
    if not isinstance(result, str) or result not in EVIDENCE_RESULTS:
        raise ManifestError("evidence result is not recognized")

    source = data["source"]
    if not isinstance(source, dict) or not all(
        isinstance(source.get(key), str) and source[key].strip()
        for key in ("repository", "revision")
    ):
        raise ManifestError("evidence source must include repository and immutable revision")
    digest = source.get("artifact_sha256")
    if digest is not None and (
        not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None
    ):
        raise ManifestError("artifact_sha256 must be null or 64 lowercase hexadecimal characters")

    for section, fields in (
        ("guest", ("architecture", "image_format", "firmware")),
        ("host", ("architecture", "incus_version", "qemu_version")),
    ):
        value = data[section]
        if not isinstance(value, dict) or not all(
            isinstance(value.get(field), str) and value[field].strip() for field in fields
        ):
            raise ManifestError(f"evidence {section} must include {', '.join(fields)}")

    tests = data["tests"]
    if not isinstance(tests, list):
        raise ManifestError("evidence tests must be an array")
    for index, test in enumerate(tests):
        if not isinstance(test, dict) or not isinstance(test.get("name"), str) or not test["name"].strip():
            raise ManifestError(f"evidence tests[{index}] must have a name")
        if not isinstance(test.get("status"), str) or test["status"] not in EVIDENCE_TEST_RESULTS:
            raise ManifestError(f"evidence tests[{index}] has an invalid status")

    limitations = data["limitations"]
    if not isinstance(limitations, list) or not all(
        isinstance(item, str) and item.strip() for item in limitations
    ):
        raise ManifestError("evidence limitations must be an array of non-empty strings")
    if not isinstance(data["captured_at"], str) or not data["captured_at"].strip():
        raise ManifestError("evidence captured_at must be a non-empty timestamp string")

    if result == "passed":
        if digest is None:
            raise ManifestError("passed evidence requires an artifact SHA-256 digest")
        if not tests or any(test["status"] != "passed" for test in tests):
            raise ManifestError("passed evidence requires at least one passing test and no non-passing tests")
        if limitations:
            raise ManifestError("passed evidence cannot contain unresolved limitations")
    elif result in {"unsupported", "unknown", "not_run"} and not limitations:
        raise ManifestError(f"{result} evidence requires an explicit limitation or reason")
    elif result == "failed" and not any(test["status"] == "failed" for test in tests):
        raise ManifestError("failed evidence requires at least one failed test")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "list", "show", "validate-evidence"))
    parser.add_argument("argument", nargs="?")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()

    try:
        if args.command == "validate-evidence":
            if not args.argument:
                parser.error("validate-evidence requires an evidence JSON path")
            validate_evidence(read_json(Path(args.argument)))
            print("valid: evidence structure and result invariants")
            return 0

        manifest = load_manifest(args.manifest)
    except ManifestError as exc:
        print(f"ntlinux: validation error: {exc}", file=sys.stderr)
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
        if target["id"] == args.argument:
            print(json.dumps(target, indent=2, sort_keys=True))
            return 0
    print(f"ntlinux: unknown target: {args.argument}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
