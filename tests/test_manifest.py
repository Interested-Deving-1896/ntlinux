import json
import tempfile
import unittest
from pathlib import Path

from ntlinux import ManifestError, load_manifest, validate_manifest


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


if __name__ == "__main__":
    unittest.main()
