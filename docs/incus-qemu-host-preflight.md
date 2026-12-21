# Incus/QEMU host preflight and guest-validation boundary

## Read-only host preflight

Run:

```sh
python3 cli/ntlinux_host_preflight.py
python3 cli/ntlinux_host_preflight.py --json
python3 -m unittest discover -s tests -v
```

The preflight checks whether the Incus client, QEMU x86_64 and AArch64 system emulators, and `qemu-img` are present and whether their version commands return successfully. It records only the host architecture, command availability, and a bounded first version line. It does not collect hostnames, users, environment variables, network details, or credentials.

This is a discovery aid only. An available Incus client does not prove the daemon is reachable or that the caller has permission to create instances. A QEMU executable does not prove machine type, firmware, acceleration, storage, device, or guest compatibility. Missing tools are reported, not installed.

## Disposable test stages

Only after an operator explicitly prepares a disposable host and supplies legally obtained, digest-verified guest media should target tests proceed:

1. **Host capability:** confirm Incus daemon readiness, QEMU machine types, firmware packages, acceleration, storage, and network isolation using host-specific checks.
2. **Artifact provenance:** record immutable source revision or official media origin, license/redistribution review, and SHA-256 digest.
3. **Structural validation:** inspect image format and boot metadata without changing the source artifact.
4. **Disposable guest creation:** create a named, isolated test instance with disposable storage and restricted networking. Never run untrusted guest installers with host credentials or shared sensitive directories.
5. **Boot/install evidence:** capture console output, guest architecture, firmware, QEMU/Incus versions, test results, and limitations.
6. **Cleanup:** destroy only the explicitly named disposable instance and verify its storage cleanup.
7. **Promotion:** keep results target- and revision-specific. One target's success never promotes another target or architecture.

## Initial matrix

| Target | First candidate | Required isolation |
|---|---|---|
| ReactOS | amd64, BIOS first; UEFI only as a separate test | Independent image, firmware, and evidence |
| LiberNT | amd64 only after source/license review | Independent image, firmware, and evidence |
| Windows | Exact edition/media and licensing determine test case | Never redistribute source or media without authorization |

This document does not assert that these tests have been run or that any target boots. No automated workflow dispatch, guest creation, image acquisition, build, publication, or deployment is part of the preflight.
