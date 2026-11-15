---
name: app-drive
description: >-
  Let the agent see and drive the app on the iOS Simulator or an Android emulator: install Mobile MCP and
  mobilecli, boot a device, install the app, take screenshots, read the screen's elements, tap, swipe, type,
  open deep links, switch language, dark mode and text size, sign in without typing, and test push
  notifications. Lists the traps that waste hours (the "Open in?" dialog, stale element lists, Metro on the
  wrong address, mirrored RTL layouts). Use when someone says "look at the app", "click through the app",
  "test it on the simulator", "take screenshots of the app", "capture the store screens", or when the agent
  needs to check a change on a device itself.
---

# Drive the app on a simulator or emulator

Use this when the agent has to **see and use** the real app: checking a change, walking a flow, finding a bug,
capturing raw screens for the store. The rule: **look before you claim.** Take a screenshot after every step that
matters and read it.

## 1. Install once per computer

**Mobile MCP** ([mobile-next/mobile-mcp](https://github.com/mobile-next/mobile-mcp)) gives the agent tools like
`mobile_take_screenshot` and `mobile_click_on_screen_at_coordinates`. Install it globally (more reliable than `npx`):

```bash
npm install -g @mobilenext/mobile-mcp@latest      # binary: mcp-server-mobile
claude mcp add mobile-mcp -- mcp-server-mobile
```

Restart the agent; the tools appear in a new session once the server shows as connected.

**mobilecli**: same engine as a plain command. Always install it too: it works from the shell even when the MCP tools
aren't loaded in this session.

```bash
npm install -g @mobilenext/mobilecli@latest
mobilecli devices
```

**If the MCP tools are missing, don't wait for a restart: use `mobilecli` right away.**

Also needed: Xcode with an iOS Simulator runtime (Mac only) and/or Android Studio with one emulator.

| Tool | Pick it when |
|---|---|
| Mobile MCP / mobilecli | The agent explores and checks the app (taps, element list, screenshots) |
| Maestro | You want repeatable test flows in YAML that run again later (see `app-test`) |
| Mac mouse tools (`cliclick`, AppleScript) | **Avoid** for the simulator: they need Mac Accessibility rights the agent's terminal usually lacks |

## 2. Boot a device and install the app

```bash
xcrun simctl list devices available | grep iPhone       # pick one
xcrun simctl boot "iPhone 17 Pro Max" && open -a Simulator
emulator -list-avds && emulator -avd <name> &             # Android
mobilecli devices                                          # note the id
DEVICE=<id from mobilecli devices>
```

- For store captures use the **largest** phone (6.9" iPhone, 1320×2868). Shrinking later is fine; enlarging looks soft.
- Getting the app on it (Expo, see `expo-setup`): `npx expo run:ios` / `npx expo run:android` builds a development
  build and starts Metro. Or an EAS build with `"ios": { "simulator": true }` in the profile, then `eas build:run -p ios`.
- Expo Go is fine for a quick look, but not for anything with native modules, purchases or push.
- **Debug builds need Metro running.** A red screen with `http://192.168.x.x:8081` means Metro died or the address
  changed: restart it with `REACT_NATIVE_PACKAGER_HOSTNAME=127.0.0.1 npx expo start`. When Metro keeps acting up, use a
  Release build (`npx expo run:ios --configuration Release`), which carries its own JavaScript.
- Hide developer tools (the Expo dev menu button) before screenshots that anyone else will see.

## 3. Core commands

```bash
mobilecli device info --device "$DEVICE"
mobilecli apps launch --device "$DEVICE" com.example.steady       # also: terminate, foreground
mobilecli screenshot --device "$DEVICE" -o shot.png
mobilecli dump ui --device "$DEVICE"          # elements on screen with labels + rects (in points)
mobilecli io tap --device "$DEVICE" 200,640   # points, not pixels (a 1320 px wide screen is 440 points)
mobilecli io swipe --device "$DEVICE" 200,700,200,200
mobilecli io text --device "$DEVICE" "hello"
mobilecli url --device "$DEVICE" "steady://habit/new"
```

Tap an element by its label (centre of its rect):

```bash
mobilecli dump ui --device "$DEVICE" | node -e '
let d="";process.stdin.on("data",c=>d+=c);process.stdin.on("end",()=>{
  const o=JSON.parse(d).data.elements.find(e=>e.label===process.argv[1]);
  if(!o) process.exit(1);
  console.log(Math.round(o.rect.x+o.rect.width/2)+","+Math.round(o.rect.y+o.rect.height/2));
});' "Add habit" | xargs -I{} mobilecli io tap --device "$DEVICE" {}
```

Plain platform commands that help:

| Need | iOS Simulator | Android emulator |
|---|---|---|
| Screenshot | `xcrun simctl io booted screenshot a.png` | `adb exec-out screencap -p > a.png` |
| Deep link | `xcrun simctl openurl booted steady://today` | `adb shell am start -a android.intent.action.VIEW -d steady://today` |
| Dark mode | `xcrun simctl ui booted appearance dark` | `adb shell cmd uimode night yes` |
| Clean status bar | `xcrun simctl status_bar booted override --time 9:41 --batteryState charged --batteryLevel 100` | `adb shell settings put global sysui_demo_allowed 1` + demo-mode broadcasts |
| Big text | `xcrun simctl ui booted content_size accessibility-extra-extra-extra-large` | `adb shell settings put system font_scale 2.0` |
| App logs | Xcode console, or `xcrun simctl spawn booted log stream --predicate 'process == "Steady"'` | `adb logcat -v time -s ReactNativeJS:V` (your `console.log`s, with timestamps) |

## 4. Language and right-to-left

- iOS, one app: `xcrun simctl launch booted com.example.steady -AppleLanguages "(de)" -AppleLocale de_DE`.
- Android 13+, one app: `adb shell cmd locale set-app-locales com.example.steady --locales de-DE`, then relaunch.
- If the app keeps its own language setting (stored on the phone or on the server), set that too and relaunch.
- **Capture every language separately.** An English screen in the German or Arabic listing looks careless, and
  right-to-left apps mirror their whole layout.
- **After switching to Arabic/Hebrew, read positions again** (`dump ui`): the tab bar is mirrored, old tap points hit
  the wrong tab. Wait for the app's RTL reload before shooting.

## 5. Text size and display zoom

Test the biggest sizes; layouts break there first.

- iOS: `content_size` values go up to `accessibility-extra-extra-extra-large`. Relaunch the app after changing.
- Android: `font_scale` 1.0 is normal; accessibility steps are 1.5, 1.75, 2.0 (the Settings maximum on many phones)
  and higher on some. Android 14+ grows big text less, so a bug can show at 3.2 and not at 2.0: try both.
- Android display zoom: `adb shell wm density 540` on a 1080 px wide device ≈ the largest Settings step;
  `adb shell wm density reset` when done.
- **Fast Refresh can leave stale layout** (rows keep old heights). Relaunch the app before judging a layout fix.

## 6. Network conditions (Android emulator)

- Airplane mode: `adb shell cmd connectivity airplane-mode enable|disable`. After turning it off, Wi-Fi takes 30–40 s
  to come back; requests before that fail as offline. Wait for `adb shell dumpsys connectivity | grep "WIFI CONNECTED"`.
- Slow network: `adb emu network speed 4:4` (kbps) and `adb emu network delay 2000`. These only slow the mobile link,
  so turn Wi-Fi off first (`adb shell svc wifi disable`). Undo: `network speed full`, `network delay none`,
  `svc wifi enable`.

## 7. Sign in without typing

Typing passwords through taps is slow and flaky. Two better ways:

1. **Use the app's demo/review mode** if it has one (see `store-ready`: reviewers need it anyway).
2. **Write the session into the app's storage while the app is closed.** For apps on AsyncStorage (common with
   Supabase), get a session with the backend's password login, then write it into
   `<app data container>/Library/Application Support/<bundle id>/RCTAsyncLocalStorage_V1/manifest.json`
   (find the container with `xcrun simctl get_app_container booted com.example.steady data`). Keys look like
   `sb-<project-ref>-auth-token` (the full session as a JSON string), plus whatever language/onboarding flags the app
   reads. Then launch. Refresh the session when `expires_at` has passed. Test accounts only; never a real user's.

## 8. Push notifications on the simulator

- No banner at all until the app has asked for permission and you tapped Allow.
- Send one without a server: `xcrun simctl push booted com.example.steady push.apns` with
  `{"Simulator Target Bundle": "com.example.steady", "aps": {"alert": {"title": "Time to stretch"}}, "body": {"url": "/habit/3"}}`.
  expo-notifications reads custom data from `body`, so put deep-link data there.
- The banner hides after ~5 s: push, wait about 1.5 s, tap it, in one command. Taps inside Notification Center don't
  open the app; test with banners.
- Cold start: close the app, push, tap the banner.
- **Expo Router apps whose first screen redirects** (`<Redirect>` in `index`): a notification tap handled on mount gets
  replaced by that redirect and the user lands on Home. Handle the tap once `usePathname() !== '/'`.
- Android emulator with Google Play images receives real FCM pushes; there is no local push command.

## 9. Traps (read before you lose an hour)

**The "Open in 'Steady'?" dialog.** `simctl openurl` and `mobilecli url` often show a system confirm dialog. Closing the
app does **not** dismiss it, and it ends up in every later screenshot. After each deep link: `dump ui`, and if there's
an element labelled "Open", tap it. If one sticks, reboot the simulator and navigate by tapping tabs instead.

**Few elements in the list.** React Native apps often expose only headers and the tab bar, not every button. Fallbacks
in order: tab bar labels → deep link (+ tap Open) → tap an estimated point from the screenshot, then screenshot again to
check → dump again after every navigation. Better long term: give buttons an `accessibilityLabel` (it helps blind users
too).

**Stale element list after a reload (iOS).** After a Metro reload or a big remount, `dump ui` can return the old screen
(or nothing) while the screenshot shows the new one. Fix: `xcrun simctl terminate booted com.facebook.WebDriverAgentRunner.xctrunner`
(and `com.mobilenext.devicekit-iosUITests.xctrunner`), relaunch the app, dump again. Deep links beat long tap chains here.

**Mac Accessibility errors** ("not allowed assistive access"): you used a Mac mouse tool. Use `mobilecli io tap`
instead; it taps inside the device and needs no Mac permission.

**Wrong device.** With a simulator and an emulator both running, always pass `--device`.

## 10. Raw store captures

1. Largest phone, clean status bar, Release or dev build without dev tools.
2. Sign in with the demo account and add believable data. Empty screens sell nothing; trim lists so the key content
   fits without scrolling.
3. For each screen × each language: navigate → screenshot to `app_store/raw/<locale>/<screen>.png`, names exactly as
   the screen ids in `captions.json`.
4. Never crop, resize or caption raw files: `store-screenshots` does that.

## When stuck, in this order

1. `mobilecli devices`, `dump ui`, `screenshot`: what's really on screen
2. Tap tabs using rects from the dump
3. Deep link, then tap Open
4. Close the app → change its stored settings → launch
5. Reboot the simulator/emulator

## Don't

- Assume the MCP tools are loaded: check, or use `mobilecli`
- Reuse tap points after switching to a right-to-left language
- Leave "Open in?" dialogs on screen
- Delete or change real users' data to get nicer screenshots: use the demo account and add data

## Related skills

| Need | Skill |
|---|---|
| Set up the Expo project and dev build | `expo-setup` |
| Repeatable tests, crash checks before release | `app-test` |
| Turn captures into store screenshots | `store-screenshots` |
| Demo account for reviewers | `store-ready` |
