# IES backend integration — NTLinux

## Decision
NTLinux consumes the Incus Engine Subsystem (IES) through a family-owned backend adapter. IES/AIE provides the common Incus-facing target, image/test and runtime contract; NTLinux retains ownership of Windows/ReactOS/LiberNT source identity, build recipes, toolchains, kernel/boot configuration, ABI, drivers, signing, artifact provenance and support claims.

The shared architecture is proposed in [IES PR #26](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/26). IES Runtime v1, its experimental read-only provider and AIE image/test contract remain draft/unmerged. This document does not claim a live backend.

## Separate family targets
- **Windows:** use the IES Windows toolkit only for an exact declared Windows release/architecture/VM image and boot path whose capability has been qualified.
- **ReactOS:** retain an independent adapter and image identity. A Windows VM capability is not evidence of ReactOS bootability, driver compatibility or binary compatibility.
- **LiberNT:** retain an independent adapter and image identity. Do not infer Windows or ReactOS bootability, ABI, driver or artifact compatibility.

The three targets must have independent source revisions, toolchains, image fingerprints, test evidence and support states. No sibling artifact sharing or status promotion is permitted.

## Required pipeline
1. NTLinux selects immutable family source and target revisions.
2. The family build backend builds each target in its declared BDFS environment/namespace where applicable.
3. The backend emits a target descriptor and immutable artifact with source/toolchain/configuration provenance and digest.
4. IES/AIE resolves capabilities without side effects; only exact qualified target/image combinations may enter disposable Incus VM testing.
5. Tests record boot mode, architecture, ABI, firmware/device requirements, image fingerprint, IES provider version, Incus resource/operation IDs, test results and cleanup.
6. Promotion is separate from build/boot. FSA owns Git source synchronization; production artifact/guest promotion requires a distinct IES production backend, target allowlist, scoped authorization, independent review, readback and rollback.

The read-only NTLinux host preflight only reports local Incus/QEMU tool presence and versions; it is not guest creation, boot or target qualification.

## Safety and status
Unknown capabilities fail closed. No production fallback, arbitrary host command forwarding, host reconfiguration, unbounded resource request, force-push, auto-merge or cross-target artifact reuse. Current status for Windows, ReactOS and LiberNT is contract-only; validation is not-run; production is disabled. Existing NTLinux overlay policy remains proposal-only and PR-review-required.