import importlib
import logging
import pathlib
import sys
import unittest
from unittest.mock import Mock, patch

DAEMON = pathlib.Path(__file__).resolve().parents[1] / "daemon"
sys.path.insert(0, str(DAEMON))
try:
    with patch("os.geteuid", return_value=0), patch(
        "logging.handlers.RotatingFileHandler", return_value=logging.NullHandler()
    ):
        DynamicEffectRunner = importlib.import_module(
            "predatorsense_daemon"
        ).DynamicEffectRunner
finally:
    sys.path.remove(str(DAEMON))


class DynamicBrightnessTests(unittest.TestCase):
    def setUp(self):
        self.manager = Mock()
        self.manager.enek5130_hid_device = None
        self.manager.available_features = {"four_zone_mode", "per_zone_mode"}
        self.manager._raw_set_per_zone_mode.return_value = True
        self.runner = DynamicEffectRunner(self.manager)
        self.runner.running = True
        self.runner.effect = "sw_rainbow_flow"
        self.runner.brightness = 80

    def run_frames(self, count):
        with patch.object(self.runner._stop_event, "wait",
                          side_effect=[False] * (count - 1) + [True]):
            self.runner._run_loop()
        return [call.args[-1] for call in
                self.manager._raw_set_per_zone_mode.call_args_list]

    def test_initial_request_then_external_brightness(self):
        self.manager.get_four_zone_mode.side_effect = [
            "0,0,50,0,0,0,0", "0,0,0,0,0,0,0", "0,0,25,0,0,0,0"
        ]
        self.assertEqual(self.run_frames(4), [80, 50, 0, 25])
        self.assertEqual(self.runner.get_status()["brightness"], 25)

    def test_first_write_failure_preserves_requested_brightness(self):
        self.manager._raw_set_per_zone_mode.side_effect = [False, True, True]
        self.manager.get_four_zone_mode.return_value = "0,0,60,0,0,0,0"
        self.assertEqual(self.run_frames(3), [80, 80, 60])
        self.manager.get_four_zone_mode.assert_called_once()

    def test_invalid_readback_preserves_brightness(self):
        self.manager.get_four_zone_mode.side_effect = [
            "", "0,0,abc,0,0,0,0", "0,0,101,0,0,0,0",
            "0,0,-1,0,0,0,0", "3,0,40,1,0,0,0"
        ]
        self.assertEqual(self.run_frames(6), [80] * 6)

    def test_hid_backend_ignores_wmi_readback(self):
        self.manager.enek5130_hid_device = "/dev/hidraw0"
        self.assertEqual(self.run_frames(3), [80] * 3)
        self.manager.get_four_zone_mode.assert_not_called()

    def test_no_wmi_feature(self):
        self.manager.available_features = {"per_zone_mode"}
        self.assertEqual(self.run_frames(3), [80] * 3)
        self.manager.get_four_zone_mode.assert_not_called()
