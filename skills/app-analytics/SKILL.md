---
name: app-analytics
description: >-
  Add product analytics and crash reporting to an Expo app behind one small track() wrapper, choose the few events
  that answer "do people use it and where do they stop", and keep it honest for the stores' privacy forms. Use
  when someone says "add analytics", "how many people use my app", "where do users drop off", "track events",
  "crash reports", or before filling App Privacy / Data safety.
---

# Analytics: a few events that answer real questions

## 1. One wrapper, any provider

Screens only ever call `track()`. The provider sits behind it, so it can change without touching screens.

```ts
// src/lib/analytics.ts
type Props = Record<string, string | number | boolean | null>;
type Provider = { init(): void; track(event: string, props?: Props): void; identify?(id: string): void; reset?(): void };

let provider: Provider | null = null;
export function setAnalyticsProvider(p: Provider) { provider = p; p.init(); }
export function track(event: string, props?: Props) {
  if (__DEV__) console.log('[track]', event, props ?? '');
  try { provider?.track(event, props); } catch {}
}
export const identify = (id: string) => provider?.identify?.(id);
export const resetAnalytics = () => provider?.reset?.();
```

Default provider if the person has no preference: **PostHog** (free tier, works with Expo, EU hosting available).
Any other (Mixpanel, Amplitude, Firebase, Aptabase, an in-house SDK) plugs in the same way.

```bash
npx expo install posthog-react-native expo-file-system expo-application expo-device expo-localization
```

```ts
// src/lib/analytics-posthog.ts
import PostHog from 'posthog-react-native';
let ph: PostHog;
export const posthogProvider = {
  init() { ph = new PostHog(process.env.EXPO_PUBLIC_POSTHOG_KEY!, { host: process.env.EXPO_PUBLIC_POSTHOG_HOST ?? 'https://eu.i.posthog.com' }); },
  track: (e: string, p?: Record<string, any>) => ph.capture(e, p),
  identify: (id: string) => ph.identify(id),
  reset: () => ph.reset(),
};
```

In the root layout: `setAnalyticsProvider(posthogProvider)` once. The project key is a public key (`EXPO_PUBLIC_`
is fine). No key yet → don't set a provider; `track()` still logs in development.

## 2. Which events

Start with 5–10, named `object_action` in lowercase:

| Event | When | Answers |
|---|---|---|
| `app_open` | app comes to foreground | is it used, how often |
| `onboarding_done` | finished first run | do new people get through |
| `<core>_done` (e.g. `glass_added`) | the plan's "one thing they do most" | is the main thing used |
| `screen_view` `{ screen }` | in the root layout via `usePathname()` | where people go |
| `paywall_view` / `purchase_done` `{ product }` | payments | does the paywall convert |
| `reminder_on` | turned on a reminder | do reminders matter |
| `error_shown` `{ where }` | any friendly error shown | what breaks |

Never send names, emails, free text the user typed, health details, or exact location as event properties.

## 3. Crashes

Errors you catch → `track('error_shown', { where })`. For real crash stacks add Sentry
(`npx expo install @sentry/react-native` + its Expo config plugin and `npx @sentry/wizard -i reactNative`), free
tier. Android native crashes also show in Play Console › Android vitals; iOS in Xcode Organizer / App Store
Connect.

## 4. Stores' privacy answers

Whatever you add here must match App Privacy (Apple) and Data safety (Google) — `store-ready` has the forms. With
the setup above: *Usage data / Product interaction*, *Diagnostics / Crash data*, collected, **not linked** to
identity unless `identify()` is used with an account id, **not used for tracking**. Don't add advertising ids;
then no App Tracking Transparency prompt is needed.

## Done

Events appear in the provider's live view from the simulator (screenshot it), the privacy answers are written
down in `APP_PLAN.md` › Store, commit, tick step 7.
