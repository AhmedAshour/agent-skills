---
name: app-test
description: >-
  Test an Expo app the way a real new user would, before every store submit and after every big change: fresh
  install, every screen in the plan walked in the iOS Simulator and Android emulator, light and dark, largest text
  size, other languages / right-to-left, offline, kill-and-reopen, payments and account deletion, with a
  screenshot of each as proof. Use when someone says "test the app", "check everything works", "is it ready",
  "does it work with big text", or before store-ready.
---

# Test like a new user

The person can't read code, so **screenshots are the proof**. Every check below ends in an image you look at
yourself (read it, don't just save it) and then show.

Driving the simulator/emulator (taps, typing, reading what's on screen) → `app-drive`. Below are the checks.

## 0. Static checks first (1 minute)

```bash
npx tsc --noEmit
npx expo-doctor
npx expo lint            # if configured
git grep -nE 'console\.log\(|TODO|lorem' src | head
```

## 1. Fresh install

Uninstall and reinstall so nothing from earlier runs helps:

```bash
xcrun simctl uninstall booted <bundle id>       # dev/store build; for Expo Go: long-press → remove the project, or erase the sim
npx expo run:ios                                # or: npx expo start --ios (Expo Go)
```

Walk the first-run flow exactly as a stranger: read every word. Does the first screen say what the app is? Is it
obvious what to tap? Are permission prompts asked only when they make sense?

## 2. Walk every screen (plan's screen list)

For each row in `APP_PLAN.md` › Screens: open it the way a user would (tapping, not deep links) at least once,
do the "What you can do" actions, check it "Goes to" the right place, and check the back way out. Then batch
screenshots with deep links:

```bash
# iOS: light+dark × normal+largest text for each route
scripts/walk-ios.sh "<scheme>://" ./test-shots "" history settings
# Expo Go instead of a dev build:
scripts/walk-ios.sh "exp://127.0.0.1:8081/--/" ./test-shots "" history settings
# Android: light+dark × font scale 1.0 / 1.5 / 2.0
scripts/walk-android.sh "<scheme>://" ./test-shots "" history settings
```

(Scripts are in this skill's `scripts/` folder. Put `""` (home) first. A running app ignores text-size changes, so
the iOS script restarts the app after each size change: set `APP_ID=<bundle id>` for a dev/store build (Expo Go is
detected). Expo Go may show an "Open in…?" dialog the first time per route; tap Open once, or use a dev build. The
round gear button in Expo Go screenshots is Expo's dev menu, not part of the app.)

To check a flow (not just a screen), tap by label with `app-drive` and read the result back from the element
dump, e.g. tap "+1 glass" twice → dump shows "2 of 8 glasses" → restart → still "2 of 8 glasses".

Look at **every** image. Fail if anything is: cut off, overlapping, unreadable (contrast), under the notch / home
indicator, a raw error, placeholder text, an empty list with no explanation, or a button you can't reach.

## 3. Big text (always)

- iOS largest: `xcrun simctl ui booted content_size accessibility-extra-extra-extra-large` (reset: `large`).
- Android: `adb shell settings put system font_scale 2.0` (also try 1.5; reset 1.0). Also Display size:
  `adb shell wm density` → `adb shell wm density <bigger>`; reset `adb shell wm density reset`.

Fix with: scroll views on every screen, no fixed heights around text, rows that wrap, `numberOfLines` only where
truncation is acceptable (never on buttons or prices). Re-shoot after fixing.

## 4. Other states

| Check | How | Pass |
|---|---|---|
| Kill and reopen | `xcrun simctl terminate booted <bundle id>` then open | data still there, lands on a sensible screen |
| Offline | turn off the Mac's Wi-Fi briefly (Simulator uses the Mac's network) / emulator: `adb shell svc wifi disable; adb shell svc data disable` | friendly message, no spinner forever, recovers when back |
| Dark mode | `xcrun simctl ui booted appearance dark` / `adb shell cmd uimode night yes` | readable, no white flashes |
| Languages | Simulator: Settings › General › Language, or launch with `xcrun simctl launch booted <id> -AppleLanguages "(ar)" -AppleLocale ar_SA` | all text translated, right-to-left mirrored, nothing cut |
| iPad (if `supportsTablet`) | boot an iPad simulator, run the same walk | layout usable, Apple reviews on iPad |
| Small phone | an iPhone SE-size simulator / small Android AVD | nothing cut off |
| Permissions denied | deny notifications/camera when asked | the app explains and offers settings, no dead toggle |
| Payments | `app-payments` §4 | buy, restore, still premium after restart |
| Account | sign up with a new email → use → sign out → sign in → delete account | each step works, deleted user can't sign in |

## 5. Report

Write `TEST_REPORT.md` in the project: date, build (Expo Go / dev / store), device(s), a table of
screen × check with ✓/✗, the bugs found and fixed, and the screenshot paths. Fix every ✗ that a reviewer or a
new user would hit, re-test those rows, then show the person a short summary with the key screenshots.

Tick step 8 in `PROGRESS.md` only when every row is ✓ or the person accepted the remaining ✗ knowingly.
