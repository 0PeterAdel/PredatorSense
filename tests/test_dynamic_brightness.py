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
        )
        PredatorSenseManager = DynamicEffectRunner.PredatorSenseManager
        DaemonServer = DynamicEffectRunner.DaemonServer
        DynamicEffectRunner = DynamicEffectRunner.DynamicEffectRunner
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


    def test_hotkey_adjusts_last_frame_without_restarting(self):
        self.run_frames(1)
        colors = self.manager._raw_set_per_zone_mode.call_args.args[:4]
        self.assertEqual(self.runner.adjust_brightness(-25), 55)
        self.manager._raw_set_per_zone_mode.assert_called_with(*colors, 55)
        self.assertTrue(self.runner.running)
        self.assertEqual(self.runner.effect, "sw_rainbow_flow")
        self.manager.get_four_zone_mode.return_value = "0,0,55,0,0,0,0"
        self.assertEqual(self.run_frames(2)[-2:], [55, 55])

    def test_hotkey_clamps_and_preserves_state_on_failure(self):
        self.run_frames(1)
        self.manager._raw_set_per_zone_mode.return_value = False
        with self.assertRaises(RuntimeError):
            self.runner.adjust_brightness(-25)
        self.assertEqual(self.runner.brightness, 80)
        self.manager._raw_set_per_zone_mode.return_value = True
        self.assertEqual(self.runner.adjust_brightness(25), 100)
        self.assertEqual(self.runner.adjust_brightness(25), 100)


class BrightnessCommandTests(unittest.TestCase):
    def setUp(self):
        self.manager = Mock()
        self.manager.enek5130_hid_device = None
        self.manager.available_features = {"four_zone_mode", "per_zone_mode"}
        self.manager.dynamic_effect_runner.adjust_brightness.return_value = None
        self.manager.get_four_zone_mode.return_value = "0,0,75,0,0,0,0"
        self.manager.get_per_zone_mode.return_value = "FF0000,00FF00,0000FF,FFFFFF,75"

    def adjust(self, delta):
        return PredatorSenseManager.adjust_keyboard_brightness(self.manager, delta)

    def test_static_preserves_zones(self):
        self.assertEqual(self.adjust(-25), 50)
        self.manager.set_per_zone_mode.assert_called_once_with(
            "FF0000", "00FF00", "0000FF", "FFFFFF", 50)

    def test_hardware_effect_preserves_parameters(self):
        self.manager.get_four_zone_mode.return_value = "3,5,75,2,0,0,0"
        self.assertEqual(self.adjust(25), 100)
        self.manager.set_four_zone_mode.assert_called_once_with(3, 5, 100, 2, 0, 0, 0)

    def test_dynamic_delegation(self):
        self.manager.dynamic_effect_runner.adjust_brightness.return_value = 50
        self.assertEqual(self.adjust(-25), 50)
        self.manager.get_four_zone_mode.assert_not_called()

    def test_invalid_delta_and_unsupported_hardware(self):
        for delta in (0, True, 100, "25"):
            with self.assertRaises(ValueError):
                self.adjust(delta)
        self.manager.enek5130_hid_device = "/dev/hidraw0"
        with self.assertRaises(RuntimeError):
            self.adjust(25)

    def test_inconsistent_readback_rejected(self):
        self.manager.get_per_zone_mode.return_value = "FF0000,00FF00,0000FF,FFFFFF,50"
        with self.assertRaises(RuntimeError):
            self.adjust(-25)
        self.manager.set_per_zone_mode.assert_not_called()

    def test_dispatch(self):
        self.manager.adjust_keyboard_brightness.return_value = 50
        result = DaemonServer(self.manager).process_command("adjust_keyboard_brightness", {"delta": -25})
        self.assertEqual(result, {"success": True, "data": {"brightness": 50}})
