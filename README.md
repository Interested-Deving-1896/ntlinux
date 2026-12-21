# ntlinux

**ntlinux** is the provider-neutral integration and orchestration layer for three
independent NT-family guest operating systems:

- **Windows** — existing external target; Windows behavior and licensing remain
  edition/media-specific.
- **ReactOS** — separate open-source guest target.
- **LiberNT** — separate experimental guest target, sourced from
  [LiberNT/LiberNT](https://github.com/LiberNT/LiberNT).

These are separate kernels and operating-system distributions. ntlinux does not
combine their kernels, imply driver or binary compatibility, or treat one target
as another.

## Current implementation

The first implementation provides a machine-readable target contract and a
read-only CLI:

```sh
python3 cli/ntlinux.py validate
python3 cli/ntlinux.py list
python3 cli/ntlinux.py show libernt
python3 cli/ntlinux.py validate-evidence examples/evidence-not-run.json
python3 -m unittest discover -s tests -v
```

The contract records source provenance, immutable revisions, licensing and
redistribution policy, candidate architectures, image formats, firmware choices,
and validation state. ReactOS and the current Interested-Deving-1896/LiberNT
fork source are pinned to exact commits; the LiberNT fork is eight commits ahead
of upstream at the time of this snapshot. A source pin is not a built or tested
guest image. A null revision means no immutable source revision has yet been
pinned. Candidate architectures and firmware are inventory data, not claims of
Incus/QEMU support.

## Validation boundary

All targets currently have **no ntlinux guest boot validation**. ReactOS and
LiberNT must remain opt-in until pinned artifacts boot reproducibly in disposable
Incus/QEMU guests. Start with amd64 after checking the host's actual QEMU/Incus
capabilities. Keep unsupported and unknown states explicit.

Never use a moving branch as a release pin. Record the exact upstream commit or
official artifact digest before building or testing. LiberNT is GPL-3.0-only at
the repository level; preserve inherited notices and separately review trademark
and branding restrictions before redistribution. Do not publish modified builds
under the upstream LiberNT name.

## Kernel-module statement

The original one-line description ("nt kernel as linux kernel module") is not a
validated implementation specification. The current project scope is guest
discovery, metadata, image orchestration, Incus/QEMU definitions, lifecycle
coordination, compatibility probes, and evidence export. Any kernel-module
approach requires a separate feasibility, architecture, security, and licensing
design before implementation.

## Planned stages

1. Maintain and validate the target contract.
2. Add per-target source pinning and artifact provenance.
3. Define Incus/QEMU adapter interfaces and evidence schema.
4. Add isolated ReactOS and LiberNT boot/install tests.
5. Publish support claims only from reproducible test evidence.

No credentials, privileged host operations, image publishing, or automatic guest
downloads are performed by this initial CLI.


## Incus/QEMU host preflight

A read-only preflight reports the presence and version of Incus and QEMU tools without creating guests or changing the host:

```sh
python3 cli/ntlinux_host_preflight.py
python3 cli/ntlinux_host_preflight.py --json
```

See [the Incus/QEMU preflight and guest-validation boundary](docs/incus-qemu-host-preflight.md). Tool presence is not guest boot evidence; all target validation remains `not_run`.

## Shared overlay model

NTLinux uses a common base contract with isolated Windows, ReactOS, and LiberNT overlays. The shared layer owns provenance, patch ordering, validation, and evidence conventions; it does not combine kernels or imply binary/driver compatibility. See [the Shared Overlay Engine contract](docs/shared-overlay-engine.md), [the bidirectional Base–Overlay synchronization contract](docs/bidirectional-base-overlay-contract.md), [the synchronization policy](overlays/sync-policy.json), and [the overlay manifest](overlays/manifest.json).
