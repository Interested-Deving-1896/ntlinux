import subprocess
import unittest
from unittest.mock import patch

from cli import ntlinux_host_preflight as preflight


class HostPreflightTests(unittest.TestCase):
    def test_missing_tools_are_reported_without_execution(self):
        with patch.object(preflight.shutil, "which", return_value=None), patch.object(
            preflight.subprocess, "run"
        ) as run:
            report = preflight.collect_preflight()
        self.assertTrue(all(item["status"] == "missing" for item in report["checks"].values()))
        run.assert_not_called()

    def test_available_tool_reports_only_first_version_line(self):
        def which(name):
            return f"/usr/bin/{name}"

        def run(argv, **kwargs):
            self.assertEqual(kwargs["timeout"], 5)
            self.assertFalse(kwargs["check"])
            return subprocess.CompletedProcess(argv, 0, stdout="QEMU emulator version 9.0\nextra detail\n", stderr="")

        result = preflight.inspect_command("qemu_x86_64", ["qemu-system-x86_64", "--version"], which, run)
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["version"], "QEMU emulator version 9.0")

    def test_command_failure_is_not_reported_as_available(self):
        def run(argv, **kwargs):
            return subprocess.CompletedProcess(argv, 1, stdout="", stderr="daemon unavailable")

        result = preflight.inspect_command("incus", ["incus", "version"], lambda _: "/usr/bin/incus", run)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["reason"], "exit_1")

    def test_timeout_is_bounded_and_reported(self):
        def run(argv, **kwargs):
            raise subprocess.TimeoutExpired(argv, 5)

        result = preflight.inspect_command("incus", ["incus", "version"], lambda _: "/usr/bin/incus", run)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["reason"], "TimeoutExpired")

    def test_report_explicitly_disclaims_guest_validation(self):
        with patch.object(preflight.shutil, "which", return_value=None):
            report = preflight.collect_preflight()
        self.assertEqual(report["schema_version"], 1)
        self.assertTrue(any("do not prove" in item for item in report["limitations"]))
        self.assertTrue(any("No VM/container" in item for item in report["limitations"]))


if __name__ == "__main__":
    unittest.main()
