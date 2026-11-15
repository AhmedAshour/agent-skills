# Subscriptions on both stores, by API

Create the products, set every country's price in one call, and connect RevenueCat. The paywall and purchase code
live in the `app-payments` skill; submitting the first subscription with a version is in [ios-submit.md](ios-submit.md).
Plan first (product ids, groups, periods, prices), write, then read everything back.

## App Store Connect

Order: group → group name per language → subscriptions → names per language → availability → prices → review screenshot.

- `POST /v1/subscriptionGroups` (`referenceName`, relationship `app`).
- Group display name: `POST /v2/subscriptionGroupLocalizations` with relationship `version` → the
  `subscriptionGroupVersions` id from `GET /v1/subscriptionGroups/<id>/versions`.
- `POST /v1/subscriptions`: `productId`, `name`, `subscriptionPeriod` (`ONE_MONTH`, `ONE_YEAR`…), `groupLevel`
  (1 = highest tier; create the highest first), `familySharable: false`, `reviewNote`.
- Name (≤30) + description (≤45) per language: `POST /v2/subscriptionLocalizations`, relationship `version` → id from
  `GET /v1/subscriptions/<id>/versions`. One-time purchases: `POST /v1/inAppPurchaseVersions` +
  `/v2/inAppPurchaseLocalizations`.
- The v1 localization/image/submission endpoints (`/v1/subscriptionLocalizations`, `/v1/subscriptionImages`,
  `*Submissions`…) are deprecated. A version in APPROVED is locked: create a new version, edit it, submit it as a
  `reviewSubmissionItems` entry.
- `POST /v1/subscriptionAvailabilities` with all territory ids (`GET /v1/territories?limit=200`) and
  `availableInNewTerritories: true`.
- Stays `MISSING_METADATA` until it has a review screenshot (an exact iPhone size, e.g. 1320×2868, of the paywall).

**All prices in one call:** `PATCH /v1/subscriptions/<id>` with `relationships.prices.data` = `[{type:
"subscriptionPrices", id: "${p0}"}, …]` and the same ids in `included` as inline `subscriptionPrices`
(`startDate: null`, `preserveCurrentPrice: false`, relationships `subscriptionPricePoint` + `territory`). Read back with
`GET /v1/subscriptions/<id>/prices?include=subscriptionPricePoint,territory`.

- Price point ids are base64url JSON `{"s":<subscription>,"t":<territory>,"p":<tier>}`; the tier code is the same for
  every subscription.
- "Set the base country, Apple fills the rest" = `GET /v1/subscriptionPricePoints/<base point>/equalizations?include=territory&limit=200`.
- Some countries have no App Store; several Middle East / North Africa storefronts bill in USD; around 25 storefronts
  bill in EUR, including some outside the eurozone.
- Cheaper prices for low-income countries: pick the price point nearest your target (e.g. half the equalized price).

## Google Play

- `POST applications/<pkg>/subscriptions?productId=<id>&regionsVersion.version=2026/01` (newest regions version
  when written; check the API docs): `listings` (title, benefits ≤40 chars each), `basePlans` with
  `autoRenewingBasePlanType` (`billingPeriodDuration` `P1M`/`P1Y`, `gracePeriodDuration` `P7D`/`P14D`,
  `accountHoldDuration` `P30D`, `resubscribeState: RESUBSCRIBE_STATE_ACTIVE`), `regionalConfigs` for every region +
  `otherRegionsConfig`. Then `POST …/basePlans/<id>:activate`.
- Get local prices with `POST applications/<pkg>/pricing:convertRegionPrices`. **It takes the price before VAT**: send
  €1.99 and Germany comes back €2.39. For €1.99 shown in Germany, send 1.99 ÷ 1.19.
- Some non-eurozone countries are billed in EUR on Play; use what `convertRegionPrices` returns rather than guessing.
- Needs an uploaded build with the billing permission before Play lets you create subscriptions.

## RevenueCat

- A new project and its first secret API key (v2) are made in the dashboard. Everything after that is REST v2:
  apps (App Store: the in-app purchase key + the App Store Connect API key; Play: the service-account JSON), products
  (Play product id = `productId:basePlanId`), entitlement, `actions/attach_products`, an offering with
  `is_current: true`, packages, webhooks.
- Package `position` updates collide when set 1→n (two end up at 1): set them from the last position down to 1.
- Apple server notifications: copy the URL from RevenueCat's app settings (it asks for your RevenueCat password) into
  App Store Connect › App Information › App Store Server Notifications, or use its "Apply in App Store Connect" button.
- **Google real-time notifications:** enable the Pub/Sub API in the Google Cloud project; give the Play service account
  **Pub/Sub Admin** (Editor isn't enough: "Connect to Google" then fails after creating a topic Google can't publish
  to). Add `roles/pubsub.publisher` for `google-play-developer-notifications@system.gserviceaccount.com` on the topic.
  Then Play Console › Monetize › Monetization setup: enable, paste the topic, choose "Subscriptions, voided purchases,
  and all one-time products", Save, **Send test notification**. RevenueCat should show "Last received".
- A webhook receiver on a serverless function (e.g. a Supabase Edge Function) must not require a platform JWT
  (`verify_jwt = false`): RevenueCat's Authorization header is your own shared secret. Check that secret in your code.

## Check before review

- Every product: name + description in every listing language, price in every country, a review screenshot.
- The group has a name in every language.
- Sandbox purchase works on a real device (iOS) and with a license tester (Play), restore works, and the entitlement
  appears in RevenueCat.
- The App Store description of every language links the Terms of Use (EULA) and the privacy policy (see SKILL.md).
