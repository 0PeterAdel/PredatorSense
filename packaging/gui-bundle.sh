#!/usr/bin/env bash
gui_sdk_available() {
    "$1" --list-sdks 2>/dev/null | awk '$1 ~ /^[0-9]+\./ { split($1,v,"."); if (v[1]>=9) found=1 } END { exit !found }'
}
gui_bundle_valid() {
    local dir="$1" marker
    [[ -x "$dir/PredatorSense" && -f "$dir/libcoreclr.so" && -f "$dir/libhostfxr.so" && -f "$dir/libhostpolicy.so" && -f "$dir/PredatorSense.runtimeconfig.json" ]] || return 1
    python3 -c 'import json,sys; o=json.load(open(sys.argv[1]))["runtimeOptions"]; sys.exit(not (not o.get("framework") and not o.get("frameworks") and any(f.get("name")=="Microsoft.NETCore.App" for f in o.get("includedFrameworks",[]))))' "$dir/PredatorSense.runtimeconfig.json" || return 1
    marker="$(timeout 20s "$dir/PredatorSense" --check-runtime 2>/dev/null)" || return 1
    [[ "$marker" == "PredatorSense runtime OK" ]]
}
