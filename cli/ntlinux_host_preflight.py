#!/usr/bin/env python3
"""Read-only Incus/QEMU host capability preflight; never creates or starts guests."""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from typing import Any

COMMANDS = {
    "incus": ["incus", "version"],
    "qemu_x86_64": ["qemu-system-x86_64", "--version"],
    "qemu_aarch64": ["qemu-system-aarch64", "--version"],
    "qemu_img": ["qemu-img", "--version"],
}


def inspect_command(name: str, argv: list[str], which=None, run=None) -> dict[str, Any]:
    which = which or shutil.which
    run = run or subprocess.run
    executable = argv[0]
    resolved = which(executable)
    if not resolved:
        return {"status": "missing", "executable": executable, "version": None}
    try:
        result = run(
            [resolved, *argv[1:]],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "error", "executable": executable, "version": None, "reason": type(exc).__name__}
    output = (result.stdout or result.stderr or "").strip()
    first_line = output.splitlines()[0][:240] if output else None
    return {
        "status": "available" if result.returncode == 0 else "error",
        "executable": executable,
        "version": first_line,
        **({"reason": f"exit_{result.returncode}"} if result.returncode else {}),
    }


def collect_preflight(which=None, run=None) -> dict[str, Any]:
    which = which or shutil.which
    run = run or subprocess.run
    return {
        "schema_version": 1,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "host_architecture": platform.machine() or "unknown",
        "checks": {
            name: inspect_command(name, argv, which=which, run=run)
            for name, argv in COMMANDS.items()
        },
        "limitations": [
            "Presence/version checks do not prove Incus daemon readiness or usable permissions.",
            "Presence/version checks do not prove QEMU machine, firmware, acceleration, or guest compatibility.",
            "No VM/container is created, started, modified, or deleted.",
            "No image is downloaded, built, booted, or published.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    report = collect_preflight()
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"Host architecture: {report['host_architecture']}")
        for name, check in report["checks"].items():
            version = f" — {check['version']}" if check.get("version") else ""
            reason = f" ({check['reason']})" if check.get("reason") else ""
            print(f"{name}: {check['status']}{version}{reason}")
        print("Read-only preflight only; no guest lifecycle or compatibility test was performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
