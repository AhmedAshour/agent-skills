#!/usr/bin/env bash
# Screenshot every screen of an app in the booted iOS Simulator: light + dark, normal + largest text.
# Usage: walk-ios.sh <base-url> <out-dir> <route> [route...]
#   base-url: the app's deep-link prefix, e.g. "myapp://"  (dev build / store build)
#             or Expo Go: "exp://127.0.0.1:8081/--/"
#   route:    path after the prefix, e.g. "" (home)  "history"  "settings"  "day/2026-01-01"
# Env: SIZES="large accessibility-extra-extra-extra-large"  MODES="light dark"  WAIT=2
#      APP_ID=<bundle id> (auto for Expo Go). A running app ignores text-size changes, so the app is
#      restarted after each size change; cold-start deep links land on home, so routes open afterwards.
set -euo pipefail
base="${1:?base url}"; out="${2:?out dir}"; shift 2
[ "$#" -gt 0 ] || { echo "give at least one route (\"\" = home)"; exit 1; }
SIZES="${SIZES:-large accessibility-extra-extra-extra-large}"
MODES="${MODES:-light dark}"
WAIT="${WAIT:-2}"
mkdir -p "$out"
case "$base" in exp://*) APP_ID="${APP_ID:-host.exp.Exponent}";; esac
APP_ID="${APP_ID:-}"
[ -n "$APP_ID" ] || echo "warning: APP_ID not set; text-size changes may not show until the app restarts" >&2
xcrun simctl list devices booted | grep -q Booted || { echo "no booted simulator"; exit 1; }
for mode in $MODES; do
  xcrun simctl ui booted appearance "$mode"
  for size in $SIZES; do
    xcrun simctl ui booted content_size "$size"
    if [ -n "$APP_ID" ]; then
      xcrun simctl terminate booted "$APP_ID" >/dev/null 2>&1 || true
      xcrun simctl openurl booted "$base" >/dev/null 2>&1 || true
      sleep $(( WAIT * 5 ))
    fi
    for route in "$@"; do
      xcrun simctl openurl booted "${base}${route}" >/dev/null 2>&1 || true
      sleep "$WAIT"
      name="$(printf '%s' "${route:-home}" | tr '/?=&' '____')"
      f="$out/${name}-${mode}-${size}.png"
      xcrun simctl io booted screenshot "$f" >/dev/null 2>&1
      echo "$f"
    done
  done
done
xcrun simctl ui booted content_size large
xcrun simctl ui booted appearance light
