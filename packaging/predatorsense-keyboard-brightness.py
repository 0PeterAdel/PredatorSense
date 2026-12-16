#!/usr/bin/env python3
import argparse
import json
import socket
import sys


def main():
    parser = argparse.ArgumentParser(description="Adjust PredatorSense keyboard brightness")
    parser.add_argument("direction", choices=("up", "down"))
    args = parser.parse_args()
    delta = 25 if args.direction == "up" else -25
    try:
        with socket.socket(socket.AF_UNIX) as conn:
            conn.settimeout(3)
            conn.connect("/run/predatorsense.sock")
            conn.sendall(json.dumps({"command": "adjust_keyboard_brightness",
                                     "params": {"delta": delta}}).encode())
            response = json.loads(conn.recv(4096))
        if not response.get("success"):
            raise RuntimeError(response.get("error", "Brightness adjustment failed"))
        print(response["data"]["brightness"])
        return 0
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"PredatorSense: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
