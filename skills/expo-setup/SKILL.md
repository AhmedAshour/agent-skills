---
name: expo-setup
description: >-
  Create a new Expo + React Native app (iPhone + Android from one codebase), clean out the template, set the
  name, icon, colours and app ids, connect it to EAS, and see it running in the iOS Simulator or Android
  emulator. Use after the plan is approved (app-idea), or when someone says "create the app", "start the
  project", "set up Expo", "it won't run", or "make a dev build".
---

# Expo setup: an empty app that runs, with the right name and look

Input: `APP_PLAN.md` (name, feel, main colour). Output: a git repo that opens in the simulator showing a home
screen in the app's colours, plus a screenshot shown to the person.

## 1. Check the computer

```bash
node -v                 # 20 or newer
xcode-select -p         # Mac only: Xcode present → iOS Simulator works
xcrun simctl list devices available | grep -m3 iPhone
emulator -list-avds     # Android emulator, if Android Studio is installed
```

Missing Node → ask before installing (Mac: `brew install node`, or the installer from nodejs.org). No Xcode and
no Android Studio → you can still build for a real phone with EAS (step 6) or install one of them (big download:
ask first).

## 2. Create the project

```bash
mkdir -p ~/apps && cd ~/apps
npx create-expo-app@latest <app-slug> --template default --no-agents-md
cd <app-slug>
printf 'n\n' | npm run reset-project   # removes the demo screens ("n" = delete, don't keep a copy)
rm -f scripts/reset-project.js && npm pkg delete scripts.reset-project
git add -A && git commit -qm "New Expo app"   # create-expo-app already made the git repo
```

`--template default` gives Expo Router (file-based screens), TypeScript, React Compiler, Reanimated and dark mode
support. Screens live in `src/app/` (older templates: `app/`); everything else (components, data, theme) goes in
`src/`. Move `APP_PLAN.md` and `PROGRESS.md` into the project folder if they were written elsewhere.

## 3. Name, ids and colours

Edit `app.json`:

```jsonc
{
  "expo": {
    "name": "Water Buddy",                 // shown under the icon
    "slug": "water-buddy",
    "scheme": "waterbuddy",                // deep links: waterbuddy://
    "version": "1.0.0",
    "userInterfaceStyle": "automatic",     // follows the phone's light/dark
    "ios": { "bundleIdentifier": "com.<owner>.waterbuddy", "supportsTablet": true },
    "android": { "package": "com.<owner>.waterbuddy" }
  }
}
```

- Bundle id / package: reverse-domain, lowercase, no dashes, **can never change after the first store upload**.
  Use the person's domain if they have one (`app.waterbuddy.ios` style is fine too). Same id on both stores.
- `supportsTablet: true` means Apple will review it on iPad too; set `false` if the layout is phone-only.

Create `src/theme.ts` with the plan's colours, one place for all of them:

```ts
import { useColorScheme } from 'react-native';

const light = { bg: '#F7FAFC', card: '#FFFFFF', text: '#0F1B2D', muted: '#5B6B7F', accent: '#1E88E5', danger: '#C62828' };
const dark  = { bg: '#0B1220', card: '#141D2E', text: '#EEF2F7', muted: '#9AA8BA', accent: '#64B5F6', danger: '#EF9A9A' };
export type Colors = typeof light;

export function useColors(): Colors {
  return useColorScheme() === 'dark' ? dark : light;
}
export const space = (n: number) => n * 4;
export const radius = { s: 8, m: 14, l: 22 };
```

Text and accent must have enough contrast on their background in **both** themes (4.5:1 for normal text).

## 4. Icon and splash

Ask the person for an icon idea (or propose one: a simple shape in the main colour, no text). Make a 1024×1024
PNG with no transparency for iOS → `assets/images/icon.png`; Android adaptive icon foreground (transparent, logo
in the middle 66%) → `assets/images/android-icon-foreground.png`, background colour in `app.json`
`android.adaptiveIcon.backgroundColor`. Splash: `expo-splash-screen` plugin in `app.json` with the logo and
background colour. You can draw it as SVG/HTML and render to PNG with any headless browser, or use an image
model if you have one. Show the icon to the person before moving on.

## 5. Run it

```bash
npx expo start --ios        # opens the iOS Simulator (installs Expo Go on it the first time)
npx expo start --android    # Android emulator must be running or will be started
```

Expo Go is enough until the app needs native code that Expo Go doesn't include (payments, some SDKs). Then
switch to a **development build** (your own Expo Go):

```bash
npx expo install expo-dev-client
npx expo run:ios            # builds locally with Xcode, installs on the simulator
npx expo run:android
```

Take a screenshot (`xcrun simctl io booted screenshot /tmp/home.png`, or `adb exec-out screencap -p > /tmp/home.png`)
and show it. See `app-test` / `app-drive` for driving the simulator.

## 6. Connect EAS (cloud builds, store submits, updates)

```bash
npm i -g eas-cli            # or prefix every command with npx
eas login                   # the person types their Expo password themselves
eas init                    # creates the project on expo.dev, writes extra.eas.projectId into app.json
eas build:configure         # writes eas.json with development / preview / production profiles
```

Recommended `eas.json`:

```json
{
  "cli": { "appVersionSource": "remote" },
  "build": {
    "development": { "developmentClient": true, "distribution": "internal" },
    "development-simulator": { "extends": "development", "ios": { "simulator": true } },
    "preview": { "distribution": "internal", "channel": "preview" },
    "production": { "autoIncrement": true, "channel": "production" }
  },
  "submit": { "production": {} }
}
```

No Mac? `eas build -p ios --profile development-simulator` and `eas build -p android --profile preview` build in
the cloud (free tier has a monthly limit and a queue; tell the person). A preview build installs on a real
Android phone from a link; real iPhones need the Apple Developer account and `eas device:create` first.

## 7. Done

- Commit: `git add -A && git commit -m "App name, colours, icon"`.
- `.gitignore` must contain `.env*`, `*.p8`, `*.p12`, `*.jks`, `*.keystore`, `google-services*.json` service keys.
- Tick step 3 in `PROGRESS.md`, show the screenshot, next: `app-screens`.

## When it breaks

| Symptom | Fix |
|---|---|
| "Unable to resolve module" after installing a package | stop Metro, `npx expo start -c` |
| Version mismatch warnings | `npx expo install --fix` (never `npm i` an Expo/RN package directly: use `npx expo install <pkg>`) |
| Simulator opens but app stays white | check the Metro terminal for the red error; fix the file it names |
| `expo run:ios` pod errors | `cd ios && pod install --repo-update`, or delete `ios/` and rerun (it's generated) |
| Health check | `npx expo-doctor` and fix what it lists |

`ios/` and `android/` folders are generated by `expo prebuild`/`run:*`. Don't hand-edit them; change `app.json`
or a config plugin instead, and keep them out of git (`/ios`, `/android` in `.gitignore`) unless a native edit
is truly needed.
