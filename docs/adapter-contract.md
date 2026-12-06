# Guest adapter and evidence contract

## Adapter boundary

Each target adapter is responsible for target-specific behavior behind a shared
interface. An adapter must not infer support from a filename, source architecture
list, or successful image download.

Required operations, to be implemented incrementally:

1. `discover` — report whether the host has the required Incus/QEMU capabilities.
2. `resolve-source` — resolve an immutable source revision or official release.
3. `acquire-image` — obtain/build an image and verify its digest.
4. `describe-guest` — return guest architecture, image format, firmware and device needs.
5. `validate-image` — perform non-boot structural checks.
6. `create` / `start` / `stop` / `delete` — operate only on explicitly named disposable test instances.
7. `collect-evidence` — record results and logs using the common evidence schema.

Operations that change the host or create VMs must be explicit, opt-in actions.
The initial ntlinux CLI is read-only and does not implement these operations.

## Evidence schema

The normative JSON Schema is
[`schemas/guest-evidence.schema.json`](../schemas/guest-evidence.schema.json).
Validate an evidence file with:

```sh
python3 cli/ntlinux.py validate-evidence evidence.json
```

Allowed overall results are `passed`, `failed`, `unsupported`, `unknown`,
and `not_run`. Unsupported/unknown/not-run results require a reason. A passing
result requires a pinned artifact SHA-256, at least one passing test, and no
unresolved limitations. Missing host capability is `unsupported`, not a pass.

Evidence must identify the immutable source revision and artifact digest, guest
and host architecture, image format, firmware, Incus/QEMU versions, test results,
capture time, and limitations. Avoid credentials, personal data, and host secrets
in VM configuration or logs.

## Target isolation

- `windows`, `reactos`, and `libernt` remain separate target IDs and adapters.
- Windows-specific TPM/Secure Boot, Hyper-V, VirtIO, guest-agent and driver
  assumptions must not be inherited by the other targets without evidence.
- Test VMs use disposable storage and isolated networking by default.
- Do not publish, sign, or promote images from untrusted pull-request workflows.
- Do not claim a target/architecture/firmware combination supported until
  reproducible disposable-VM evidence exists.
