import tempfile
import unittest
from pathlib import Path

from cli.ntlinux import (
    ManifestError,
    load_manifest,
    validate_evidence,
    validate_manifest,
)


class ManifestTests(unittest.TestCase):
    def test_repository_manifest_is_valid(self):
        manifest = load_manifest()
        self.assertEqual(
            {target["id"] for target in manifest["targets"]},
            {"windows", "reactos", "libernt"},
        )

    def test_duplicate_target_is_rejected(self):
        manifest = load_manifest()
        manifest["targets"].append(dict(manifest["targets"][0]))
        with self.assertRaisesRegex(ManifestError, "duplicate"):
            validate_manifest(manifest)

    def test_missing_target_is_rejected(self):
        manifest = load_manifest()
        manifest["targets"] = manifest["targets"][:2]
        with self.assertRaisesRegex(ManifestError, "exactly"):
            validate_manifest(manifest)

    def test_claimed_validation_requires_validated_status(self):
        manifest = load_manifest()
        manifest["targets"][2]["validation"] = "booted"
        with self.assertRaisesRegex(ManifestError, "cannot be implied"):
            validate_manifest(manifest)

    def test_invalid_json_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(ManifestError):
                load_manifest(path)


class EvidenceTests(unittest.TestCase):
    def evidence(self):
        return {
            "schema_version": 1,
            "target_id": "libernt",
            "result": "not_run",
            "source": {
                "repository": "https://github.com/Interested-Deving-1896/LiberNT",
                "revision": "46f8b852481bba886f302cb98bf74de98379e6",
                "artifact_sha256": None,
            },
            "guest": {
                "architecture": "amd64",
                "image_format": "iso",
                "firmware": "unknown",
            },
            "host": {
                "architecture": "unknown",
                "incus_version": "not-probed",
                "qemu_version": "not-probed",
            },
            "tests": [],
            "captured_at": "2026-12-06T00:00:00Z",
            "limitations": ["No disposable Incus/QEMU guest boot test has been run."],
        }

    def test_not_run_evidence_is_valid(self):
        validate_evidence(self.evidence())

    def test_pass_requires_artifact_digest_and_passing_test(self):
        evidence = self.evidence()
        evidence["result"] = "passed"
        evidence["source"]["artifact_sha256"] = "a" * 64
        evidence["tests"] = [{"name": "boot", "status": "passed"}]
        evidence["limitations"] = []
        validate_evidence(evidence)

    def test_pass_without_digest_is_rejected(self):
        evidence = self.evidence()
        evidence["result"] = "passed"
        evidence["tests"] = [{"name": "boot", "status": "passed"}]
        evidence["limitations"] = []
        with self.assertRaisesRegex(ManifestError, "requires an artifact"):
            validate_evidence(evidence)

    def test_unknown_requires_limitation(self):
        evidence = self.evidence()
        evidence["result"] = "unknown"
        evidence["limitations"] = []
        with self.assertRaisesRegex(ManifestError, "requires an explicit"):
            validate_evidence(evidence)


if __name__ == "__main__":
    unittest.main()
