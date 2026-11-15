---
name: app-payments
description: >-
  Add in-app purchases or subscriptions to an Expo app with RevenueCat (one SDK for App Store and Google Play):
  products in both stores, entitlement, offering, paywall screen, restore purchases, sandbox testing, and the
  review rules that reject paywalls. Use when the plan has a price, "add a subscription", "make it paid", "unlock
  premium", "paywall", "restore purchases", or "test a purchase".
---

# Payments with RevenueCat

The person decides **what is paid and the price**. You set it up. Never create paid plans or enter payment
details for them; the stores only charge real money after release, and test purchases are free.

## 0. What you need from the person

- Apple: Paid Apps agreement signed + bank/tax filled in App Store Connect › Business (without it, products never
  load). Google: a payments profile in Play Console. Both are theirs to do; tell them early, it takes days.
- A RevenueCat account (free until real revenue). They create the project; you need its **public SDK keys**
  (one for iOS `appl_…`, one for Android `goog_…`). Public keys are fine in the app; the **secret key** (`sk_…`)
  never goes in the app or git.
- The app must already be created in App Store Connect and Play Console (`store-ready` section on app creation);
  Play only allows products after an AAB has been uploaded to any track once.

## 1. Products, same ids everywhere

Pick ids that say what they are, the same on both stores: `premium_monthly`, `premium_yearly`, `premium_lifetime`.

- **App Store Connect** › app › Subscriptions: a subscription group "Premium", the products, price, a display name
  and description per language, a review screenshot of the paywall. One-time unlock → In-App Purchases,
  non-consumable.
- **Play Console** › Monetize › Subscriptions: product id + base plan (`monthly`, `yearly`), price, then Activate.
  One-time → In-app products.
- **RevenueCat**: add both apps (iOS: bundle id + App Store Connect API key / in-app purchase key; Android:
  package + Play service account JSON), import the products, create **one entitlement** `premium`, attach every
  product to it, make an **offering** `default` with packages (`$rc_monthly`, `$rc_annual`, `$rc_lifetime`).

(If a RevenueCat MCP server or CLI is available to you, use it for the RevenueCat part instead of clicking.)

## 2. SDK

Purchases need native code, so Expo Go is not enough: use a development build (`expo-setup` §5).

```bash
npx expo install react-native-purchases react-native-purchases-ui
```

```
# .env
EXPO_PUBLIC_RC_IOS=appl_xxx
EXPO_PUBLIC_RC_ANDROID=goog_xxx
```

```ts
// src/lib/purchases.ts
import { Platform } from 'react-native';
import Purchases, { LOG_LEVEL, CustomerInfo } from 'react-native-purchases';

export const ENTITLEMENT = 'premium';

export function initPurchases(userId?: string) {
  if (__DEV__) Purchases.setLogLevel(LOG_LEVEL.WARN);
  Purchases.configure({
    apiKey: Platform.OS === 'ios' ? process.env.EXPO_PUBLIC_RC_IOS! : process.env.EXPO_PUBLIC_RC_ANDROID!,
    appUserID: userId,             // pass the Supabase user id if the app has accounts, else leave undefined
  });
}
export const isPremium = (info: CustomerInfo) => !!info.entitlements.active[ENTITLEMENT];
```

Call `initPurchases()` once in the root layout. A `usePremium()` hook: read `Purchases.getCustomerInfo()` on start
and subscribe with `Purchases.addCustomerInfoUpdateListener`. Gate features on the **entitlement**, never on a
product id.

## 3. Paywall

Easiest: RevenueCat Paywalls (designed in their dashboard, shown with `RevenueCatUI.presentPaywallIfNeeded({ requiredEntitlementIdentifier: 'premium' })`).
Or a custom screen: `Purchases.getOfferings()` → list `offerings.current.availablePackages` → `Purchases.purchasePackage(pkg)`.

A paywall passes review only if it shows, for every option:
- the **price as the store returns it** (`pkg.product.priceString`), never hard-coded,
- the **period** and what renews ("Renews every month until cancelled"), the trial length if any and what it
  costs after,
- a **Restore purchases** button (`Purchases.restorePurchases()`),
- links to **Terms of Use (EULA)** and **Privacy policy**,
- a visible way to close it (unless the whole app is paid).

Catch `userCancelled` silently; show other errors in a friendly sentence. After a purchase, close the paywall and
show the unlocked thing right away.

## 4. Test

- **iOS simulator:** StoreKit testing works in a development build; or test on a real iPhone with a Sandbox
  account (App Store Connect › Users and Access › Sandbox). Sandbox renewals are fast (monthly ≈ 5 minutes).
- **Android:** add the tester's Google account in Play Console › License testing; install the build from an
  internal test track (purchases don't work from a sideloaded build signed with a different key).
- RevenueCat › Customers shows the test purchase. Check: buy → premium unlocks → kill app → still premium →
  reinstall → Restore → premium again.

Screenshot the paywall (light, dark, largest text) and the unlocked state.

## 5. Review traps

- Apple: products must be submitted **with the app version** the first time (`store-ready` covers adding them to
  the version). A paywall with "Loading…" forever in review = products weren't approved/attached → rejection 2.1.
- Don't mention prices or "buy on our website" anywhere that bypasses the store (3.1.1), unless the person
  explicitly decides on an external payment link where the law allows it.
- Subscriptions need Terms (EULA) linked in the App Store description or the app's custom EULA field.

Done: test purchase and restore proven on at least one platform, entitlement gates the paid part, paywall has
all items above. Commit, tick step 6.
