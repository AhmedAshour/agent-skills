#!/usr/bin/env bash
# Screenshot every screen on a running Android emulator: light + dark, font scale 1.0 / 1.5 / 2.0.
# Usage: walk-android.sh <base-url> <out-dir> <route> [route...]   (base-url e.g. "myapp://", Expo Go "exp://10.0.2.2:8081/--/")
# Env: SCALES="1.0 1.5 2.0"  MODES="light dark"  WAIT=2
set -euo pipefail
base="${1:?base url}"; out="${2:?out dir}"; shift 2
[ "$#" -gt 0 ] || { echo "give at least one route (\"\" = home)"; exit 1; }
SCALES="${SCALES:-1.0 1.5 2.0}"; MODES="${MODES:-light dark}"; WAIT="${WAIT:-2}"
mkdir -p "$out"
adb get-state >/dev/null 2>&1 || { echo "no emulator/device"; exit 1; }
for mode in $MODES; do
  [ "$mode" = dark ] && adb shell cmd uimode night yes >/dev/null || adb shell cmd uimode night no >/dev/null
  for s in $SCALES; do
    adb shell settings put system font_scale "$s"
    for route in "$@"; do
      adb shell am start -W -a android.intent.action.VIEW -d "${base}${route}" >/dev/null 2>&1 || true
      sleep "$WAIT"
      name="$(printf '%s' "${route:-home}" | tr '/?=&' '____')"
      f="$out/${name}-${mode}-x${s}.png"
      adb exec-out screencap -p > "$f"
      echo "$f"
    done
  done
done
adb shell settings put system font_scale 1.0; adb shell cmd uimode night no >/dev/null
