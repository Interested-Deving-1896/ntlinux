#!/usr/bin/env python3
"""Validate the NTLinux bidirectional Base–Overlay sync policy offline."""
import argparse
import json
from pathlib import Path

OVERLAYS = {"windows", "reactos", "libernt"}
CLASSIFICATIONS = {
    "base_shared", "overlay_specific", "candidate_shared",
    "security_sensitive", "documentation_only",
}
REQUIRED_GATES = {
    "immutable_provenance", "explicit_capability_compatibility",
    "exclusions_enforced", "license_review_when_applicable",
    "conflict_stops_propagation", "target_validation_required",
    "unknown_capabilities_fail_closed", "no_auto_merge", "no_force_push",
    "artifact_isolation", "idempotent_change_lineage",
}


def validate(data):
    errors = []
    if not isinstance(data, dict):
        return ["policy must be a JSON object"]
    if data.get("contract_version") != 1:
        errors.append("contract_version must be 1")
    if data.get("engine") != "bidirectional-base-overlay-sync":
        errors.append("engine must be bidirectional-base-overlay-sync")
    if data.get("family") != "ntlinux":
        errors.append("family must be ntlinux")
    if data.get("mode") != "proposal_only":
        errors.append("mode must be proposal_only")
    if data.get("promotion") != "pull_request_review_required":
        errors.append("promotion must require pull request review")
    if data.get("change_id") != "required_stable_origin_id":
        errors.append("change_id must require a stable origin ID")
    if data.get("lineage") != "preserve_across_derived_proposals":
        errors.append("lineage must be preserved")
    directions = data.get("directions")
    expected_directions = {
        "base_to_overlay": "candidate_pr_per_eligible_overlay",
        "overlay_to_base": "candidate_pr_if_generalizable",
        "overlay_to_overlay": "prohibited_directly_route_via_base",
    }
    if directions != expected_directions:
        errors.append("directions must use the proposal-only Base/Overlay routing contract")
    classes = data.get("classifications")
    if (not isinstance(classes, list)
            or any(not isinstance(item, str) for item in classes)
            or set(classes) != CLASSIFICATIONS
            or len(classes) != len(CLASSIFICATIONS)):
        errors.append("classifications must contain each supported classification exactly once")
    gates = data.get("gates")
    if not isinstance(gates, dict):
        errors.append("gates must be an object")
    else:
        for key in sorted(REQUIRED_GATES):
            if gates.get(key) is not True:
                errors.append("gate must be true: " + key)
    canonical = data.get("canonical_engine_reference")
    if not isinstance(canonical, dict):
        errors.append("canonical_engine_reference is required")
    else:
        if canonical.get("repository") != "Interested-Deving-1896/fork-sync-all":
            errors.append("canonical engine repository is invalid")
        if canonical.get("pull_request") != 1487:
            errors.append("canonical engine PR reference is invalid")
        head = canonical.get("candidate_head")
        if not isinstance(head, str) or len(head) != 40 or any(c not in "0123456789abcdef" for c in head):
            errors.append("candidate_head must be a full lowercase 40-character commit SHA")
        if canonical.get("status") != "draft_unmerged":
            errors.append("canonical engine must remain marked draft_unmerged")
        if canonical.get("release_pin") is not None:
            errors.append("release_pin must remain null until a reviewed release exists")
        if canonical.get("production_enabled") is not False:
            errors.append("production_enabled must remain false")
    overlays = data.get("overlays")
    if not isinstance(overlays, list) or len(overlays) != len(OVERLAYS):
        errors.append("overlays must contain exactly the three NTLinux targets")
        return errors
    seen = set()
    for index, item in enumerate(overlays):
        prefix = "overlays[%d]" % index
        if not isinstance(item, dict):
            errors.append(prefix + " must be an object")
            continue
        oid = item.get("id")
        if not isinstance(oid, str) or oid not in OVERLAYS:
            errors.append(prefix + ".id is not a supported NTLinux target")
        elif oid in seen:
            errors.append("duplicate overlay id: " + oid)
        else:
            seen.add(oid)
        if item.get("enabled_for_fanout") is not True:
            errors.append(prefix + ".enabled_for_fanout must be true (subject to gates)")
        if item.get("direct_sibling_sync") is not False:
            errors.append(prefix + ".direct_sibling_sync must be false")
        if item.get("validation") != "not_run":
            errors.append(prefix + ".validation must remain not_run until evidence exists")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", nargs="?", default="overlays/sync-policy.json")
    args = parser.parse_args()
    try:
        data = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    errors = validate(data)
    if errors:
        for error in errors:
            print("ERROR: " + error)
        return 1
    print("OK: ntlinux bidirectional sync policy (%d isolated overlays)" % len(data["overlays"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
