import json
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class GuiBundleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bundle = pathlib.Path(tmp.name)
        self.app = self.bundle / "PredatorSense"
        self.app.write_text("#!/bin/sh\necho 'PredatorSense runtime OK'\n")
        self.app.chmod(0o755)
        for name in ("libcoreclr.so", "libhostfxr.so", "libhostpolicy.so"):
            (self.bundle / name).touch()
        self.config = self.bundle / "PredatorSense.runtimeconfig.json"
        self.config.write_text(json.dumps({"runtimeOptions": {"includedFrameworks": [{"name": "Microsoft.NETCore.App"}]}}))

    def validate(self):
        return subprocess.run(["bash", "-c", 'source "$1"; gui_bundle_valid "$2"', "bash", str(ROOT / "packaging/gui-bundle.sh"), str(self.bundle)], capture_output=True).returncode

    def test_valid_bundle(self):
        self.assertEqual(self.validate(), 0)

    def test_framework_dependent(self):
        self.config.write_text(json.dumps({"runtimeOptions": {"framework": {"name": "Microsoft.NETCore.App"}}}))
        self.assertNotEqual(self.validate(), 0)

    def test_missing_runtime(self):
        (self.bundle / "libcoreclr.so").unlink()
        self.assertNotEqual(self.validate(), 0)

    def test_failed_startup(self):
        self.app.write_text("#!/bin/sh\nexit 150\n")
        self.assertNotEqual(self.validate(), 0)

    def test_wrong_marker(self):
        self.app.write_text("#!/bin/sh\necho unexpected\n")
        self.assertNotEqual(self.validate(), 0)
