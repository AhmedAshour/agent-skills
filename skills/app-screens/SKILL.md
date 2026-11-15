---
name: app-screens
description: >-
  Build the screens of an Expo Router app from the screen list in APP_PLAN.md: tabs or stack navigation, one file
  per screen, shared components, light and dark mode, big-text support, empty/loading/error states, onboarding,
  settings with privacy and support links, and right-to-left languages. Use when building or changing screens,
  adding a tab, "make the home screen", "add a settings page", "the layout breaks with big text", or translating
  the app.
---

# Screens: from the plan's screen list to a working app

Work **one screen at a time**: build it, run it, screenshot it, show the person, adjust, commit, next.

## 1. Navigation shape

Pick from the plan, don't ask:
- 2–5 equal main areas → **tabs** at the bottom.
- One main screen + details → **stack** (screens slide in from the right).
- Usually both: tabs, and each tab can push detail screens.

Files under `src/app/` become screens (folders in parentheses don't appear in the URL):

```
src/app/
  _layout.tsx            root: theme, providers, Stack
  (tabs)/_layout.tsx     the tab bar
  (tabs)/index.tsx       Home tab
  (tabs)/history.tsx
  (tabs)/settings.tsx
  day/[date].tsx         detail screen, opened with router.push(`/day/${date}`)
  onboarding.tsx         first-run screen(s)
  +not-found.tsx
src/components/          Button, Card, Screen, EmptyState …
src/lib/                 data, analytics, helpers
src/theme.ts             colours, spacing (from expo-setup)
```

Root layout:

```tsx
// src/app/_layout.tsx
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useColors } from '@/theme';

export default function Root() {
  const c = useColors();
  return (
    <>
      <StatusBar style="auto" />
      <Stack screenOptions={{ headerStyle: { backgroundColor: c.bg }, headerTintColor: c.text, contentStyle: { backgroundColor: c.bg } }}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="day/[date]" options={{ title: 'Day' }} />
        <Stack.Screen name="onboarding" options={{ headerShown: false, presentation: 'fullScreenModal' }} />
      </Stack>
    </>
  );
}
```

Tabs (icons: `npx expo install @expo/vector-icons` — newer templates no longer include it; on iOS
`expo-symbols` gives SF Symbols):

```tsx
// src/app/(tabs)/_layout.tsx
import { Text } from 'react-native';
import { Tabs } from 'expo-router';
import Ionicons from '@expo/vector-icons/Ionicons';
import { useColors } from '@/theme';

type IconName = keyof typeof Ionicons.glyphMap;
const icon = (name: IconName) => ({ color, size }: { color: unknown; size: number }) =>
  <Ionicons name={name} color={color as string} size={size} />;

export default function TabsLayout() {
  const c = useColors();
  return (
    <Tabs screenOptions={{
      tabBarActiveTintColor: c.accent,
      tabBarInactiveTintColor: c.muted,          // default grey disappears on a dark tab bar
      tabBarStyle: { backgroundColor: c.card },
      headerStyle: { backgroundColor: c.bg },
      // bars cap text growth like the system does; uncapped, the title is clipped at the largest text sizes
      headerTitle: ({ children }) => <Text maxFontSizeMultiplier={1.4} style={{ color: c.text, fontSize: 17, fontWeight: '600' }}>{children}</Text>,
      tabBarLabel: ({ children, color }) => <Text maxFontSizeMultiplier={1.4} style={{ color: color as string, fontSize: 11 }}>{children}</Text>,
    }}>
      <Tabs.Screen name="index" options={{ title: 'Today', tabBarIcon: icon('water') }} />
      <Tabs.Screen name="history" options={{ title: 'History', tabBarIcon: icon('bar-chart') }} />
      <Tabs.Screen name="settings" options={{ title: 'Settings', tabBarIcon: icon('settings') }} />
    </Tabs>
  );
}
```

`@/` imports: check `tsconfig.json` has `"paths": { "@/*": ["./src/*"] }` (the default template does).
Newer Expo Router versions also offer native tabs (`expo-router/unstable-native-tabs`); use the plain `Tabs`
unless the person wants the exact system look and the docs for the installed version say it's stable.

## 2. Screen rules (every screen)

- Wrap content in a `Screen` component that applies background colour, safe-area padding
  (`react-native-safe-area-context`) and scrolls (`ScrollView` / `FlatList`), so nothing hides under the notch or
  gets cut off with big text.
- **Big text:** content text always scales (never `allowFontScaling={false}` on it); only bars (header title, tab
  labels) get `maxFontSizeMultiplier` ≈ 1.4. Use font sizes from one scale; never fixed heights on text containers; rows use
  `flexWrap`/`minHeight`, not `height`. Long lists: `FlatList`.
- **Touch targets** ≥ 44×44 pt; `accessibilityRole="button"` and `accessibilityLabel` on icon-only buttons.
- **States:** every list has an empty state with a sentence and the action that fills it; anything async has
  loading and error states with a retry.
- **Colours** only from `useColors()`; never hard-coded hex in screens. Check both light and dark.
- **Wording:** the person's words. Short, friendly, no tech terms ("Couldn't save. Try again." not "Error 500").
- **Keyboard:** forms use `KeyboardAvoidingView` (iOS `behavior="padding"`) and `keyboardShouldPersistTaps="handled"`.
- **Platform look:** don't fight the platform. Native headers, native switches (`Switch`), native date picker
  (`@react-native-community/datetimepicker` via `npx expo install`).

Minimal shared pieces worth making early: `Screen`, `Card`, `Button` (primary / secondary / danger), `EmptyState`,
`Row` (settings-style row with label, value, chevron).

## 3. The required screens

- **Onboarding** (only if the plan has one): ≤ 2 screens, one choice each, a clear "Start" button. Store a
  `onboarded` flag (see `app-data`) and redirect from the root layout with `<Redirect href="/onboarding" />`
  when it's missing. Never ask for notification permission on the very first screen; ask when the user turns on
  a reminder.
- **Settings:** the plan's options, then a section with *Rate the app*, *Contact support* (mailto or web page),
  *Privacy policy* (opens a web page; `expo-web-browser`), *Terms* (if subscriptions), app version
  (`expo-constants`), and *Delete my data* / *Delete account* with a confirm dialog.
- **Paywall** (if payments): see `app-payments`.

## 4. Languages

One language: keep strings in the screens, simple. Two or more: `npx expo install expo-localization` +
`i18next react-i18next`, strings in `src/i18n/<lang>.json`, `t('home.add')` everywhere. Right-to-left (Arabic,
Hebrew, Persian, Urdu): `I18nManager.forceRTL(true)` needs an app restart; use `start`/`end` instead of
`left`/`right` in styles, `marginStart`, `paddingEnd`, `textAlign: 'auto'`, and flip direction icons
(chevrons, arrows). Screenshot every screen in each language.

## 5. Check before showing

1. `npx tsc --noEmit` passes.
2. The screen opens from where the plan says and goes where it says.
3. Screenshot in light and dark (simulator: `xcrun simctl ui booted appearance dark`).
4. Screenshot with the largest text size (see `app-test`). Nothing cut off or overlapping.
5. Show the screenshot, ask "does this look right?", fix, commit (`git commit -m "Add History screen"`).

When all screens in the plan exist and are reachable, tick step 4 in `PROGRESS.md`. Next: `app-data`.
