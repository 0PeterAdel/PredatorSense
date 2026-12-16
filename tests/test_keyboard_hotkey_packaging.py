import pathlib, runpy, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
configure = runpy.run_path(str(ROOT / "packaging/configure-keyboard-hotkeys.py"))["configure"]

class HotkeyPackagingTests(unittest.TestCase):
    def test_model_scope(self):
        data = (ROOT / "packaging/90-predatorsense-keyboard.hwdb").read_text()
        self.assertIn("svnAcer*:pnPredatorPHN16-72:*", data)
        self.assertIn("KEYBOARD_KEY_f0=!kbdillumdown", data)
        self.assertIn("KEYBOARD_KEY_ef=!kbdillumup", data)

    def test_idempotent_and_uninstall(self):
        for name in ("bindings.lua", "hyprland.conf"):
            with tempfile.TemporaryDirectory() as directory:
                home = pathlib.Path(directory)
                path = home / ".config/hypr" / name
                path.parent.mkdir(parents=True)
                original = "existing config\n"
                path.write_text(original)
                configure(home, "install")
                once = path.read_text()
                self.assertIn("predatorsense-keyboard-brightness down", once)
                configure(home, "install")
                self.assertEqual(path.read_text(), once)
                configure(home, "remove")
                self.assertEqual(path.read_text(), original)
