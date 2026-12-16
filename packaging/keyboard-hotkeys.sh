#!/usr/bin/env bash
# Sourced by install.sh. No changes to driver, fans or other input devices.
keyboard_hotkeys_supported() {
    [[ "$(cat /sys/class/dmi/id/sys_vendor 2>/dev/null)" == Acer &&
       "$(cat /sys/class/dmi/id/product_name 2>/dev/null)" == "Predator PHN16-72" ]]
}

install_keyboard_hotkeys() {
    keyboard_hotkeys_supported || return 0
    install -D -m 0644 "$ROOT_DIR/packaging/90-predatorsense-keyboard.hwdb" /etc/udev/hwdb.d/90-predatorsense-keyboard.hwdb
    install -D -m 0755 "$ROOT_DIR/packaging/predatorsense-keyboard-brightness.py" "$BIN_DIR/predatorsense-keyboard-brightness"
    if command -v systemd-hwdb >/dev/null; then
        systemd-hwdb update
    else
        udevadm hwdb --update
    fi
    if [[ -n "$TARGET_USER" && "$TARGET_USER" != root ]]; then
        runuser -u "$TARGET_USER" -- python3 "$ROOT_DIR/packaging/configure-keyboard-hotkeys.py" install
    fi
    log_info "Keyboard hotkeys installed. Reboot to refresh atkbd/keyd mappings."
}
