---
name: app-updates
description: >-
  Ship fixes and small changes to an Expo app already on people's phones without a new store review, using EAS
  Update (over-the-air updates): setup, channels, runtime version, publish, roll back, and when a new store build
  is required instead. Use when someone says "fix it without a new review", "push an update", "OTA", "hotfix",
  "the update didn't arrive", "roll back", or after the first store release.
---

# Over-the-air updates (EAS Update)

An update replaces the app's JavaScript and images on phones that already have the app. It **cannot** change
native code (new native packages, permissions, app icon, `app.json` native fields, Expo SDK upgrades). Those need
a new store build.

## 1. Set up once (before the first store build)

```bash
npx expo install expo-updates
eas update:configure
```

`app.json` gets `updates.url` and a `runtimeVersion`. Use the fingerprint policy so an update is only offered to
builds whose native code matches:

```json
{ "expo": { "runtimeVersion": { "policy": "fingerprint" } } }
```

`eas.json` build profiles need a `channel` (`expo-setup` already sets `preview` and `production`). The store build
must be made **after** this step, otherwise it never checks for updates.

## 2. Publish an update

```bash
npx tsc --noEmit                              # no type errors
eas update --channel production --message "Fix the history chart on small phones"
```

Test on `preview` first when the change is risky: `eas update --channel preview …`, open the preview build, check,
then publish the same to production (or `eas update:republish`).

Phones download the update on the next launch and apply it on the launch after (default). To apply sooner for an
important fix, check in the app on resume:

```ts
import * as Updates from 'expo-updates';
export async function applyUpdateIfAny() {
  if (__DEV__) return;
  const r = await Updates.checkForUpdateAsync();
  if (r.isAvailable) { await Updates.fetchUpdateAsync(); await Updates.reloadAsync(); }
}
```

Don't reload in the middle of something the user is doing; do it on app start or when a screen is idle.

## 3. Did it arrive?

- `eas update:list --branch production` shows what's published.
- In the app, show `Updates.updateId` (short) next to the version in Settings, so the person can read it from any
  phone.
- Not arriving? Usually the build's runtime version differs from the update's (native change since the build) or
  the build was made before `expo-updates` was set up → new store build needed.

## 4. Roll back

`eas update:rollback` (pick the channel/branch), or republish the last good update group:
`eas update:republish --group <id>`.

## 5. Update or new build?

| Change | Update | New build |
|---|---|---|
| Text, colours, layout, bug in a screen, new screen with existing packages | ✓ | |
| New package with native code, new permission, icon/splash, app name, SDK upgrade | | ✓ (`store-ready`) |
| Store listing / screenshots | neither (`store-listings`, `store-screenshots`) | |

Stores allow updates that fix and improve the reviewed app. Don't use them to swap in a different app or to unlock
features that review didn't see.

Done: one update published and seen on a phone (screenshot of Settings showing the new update id). Tick step 13.
