#!/usr/bin/env python3
import sys
from pathlib import Path

COMMAND = "/usr/local/bin/predatorsense-keyboard-brightness"
KEYS = {"XF86KbdBrightnessDown": "down", "XF86KbdBrightnessUp": "up"}


def configure(home, action):
    directory = home / ".config/hypr"
    lua = directory / "bindings.lua"
    conf = directory / "hyprland.conf"
    path = lua if lua.is_file() else conf
    if not path.is_file():
        print("No supported Hyprland config found; configure desktop shortcuts manually.")
        return
    text = path.read_text()
    lines = text.splitlines()
    for key, direction in KEYS.items():
        command = f"{COMMAND} {direction}"
        binding = (f'o.bind("{key}", "Keyboard brightness {direction}", "{command}")'
                   if path == lua else f"bind = , {key}, exec, {command}")
        if action == "remove":
            lines = [line for line in lines if line.strip() != binding]
        elif not any(key in line and not line.lstrip().startswith(("#", "--"))
                     for line in lines):
            lines.append(binding)
        elif binding not in lines:
            print(f"Existing binding for {key}; leaving it unchanged.")
    updated = "\n".join(lines) + "\n"
    if updated != text:
        path.write_text(updated)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("install", "remove"):
        sys.exit("Usage: configure-keyboard-hotkeys.py install|remove")
    configure(Path.home(), sys.argv[1])
