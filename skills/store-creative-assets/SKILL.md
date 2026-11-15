---
name: store-creative-assets
description: >-
  Design, render and publish the iOS 27 App Store product page header and search results card ("creative
  assets", the Header and Search Results tab, the App Asset Library): sizes and safe areas, design rules,
  exact-size PNGs from HTML in every language (RTL included), then upload → submit for review → place on the
  live page through the App Store Connect API. No new app version needed. Use when someone mentions the App
  Store header, top banner, product page header, search banner, search results card, creative assets, Asset
  Library or "the new App Store images". Store text → store-listings. Screenshots → store-screenshots.
---

# App Store creative assets: header + search card

Shown on iOS/iPadOS 27 and later, on the **Header and Search Results** tab in App Store Connect. They sit next to the
screenshots (they don't replace them) and go through review **on their own, without a new app version**.

`<skill>` below = the folder this SKILL.md is in. A working sample for the fake app "Steady" (English, German, Arabic)
is in `examples/demo-app` of the repo this skill came from.

## 0. Check what's already live, before designing anything

```bash
python3 <skill>/scripts/creative.py inventory --bundle-id com.example.steady --download ./live-assets
```

Lists every header/search placement per language on the live version, with its review state, and saves the images.
**Only make what's missing, in the style of what's already there.** A second header designed for an app that already
had one approved had to be withdrawn after submission. Also look in the repo for earlier source files
(`app_store/screenshot-tool/header.html`, `creative.json`).

## 1. Sizes

| Placement | Size | Notes |
| --- | --- | --- |
| Product page header | **3840 × 1646** (21:9) | or 5244 × 2950 (16:9). Video allowed: 5–30 s, 30/60 fps, loops, muted |
| Search results card | **3:2**, 1920 × 1280 up to 3840 × 2560 | or 5244 × 2950 |

PNG or JPEG, **no alpha channel**. Apple's page: "Creative assets specifications" in the App Store Connect help.
Check it when it's been a while; specs change.

**Safe area decides the design.** Only a centred **1646 × 661 block (x 1097–2743, y 493–1154)** of the header is safe
everywhere, and an iPhone shows only about the **middle 2,500 px** of the 3,840. Text and the focal point go inside the
block; outside is mood only. Text placed off to one side gets cut on iPhone.

## 2. Design rules

- **Header:** one clear idea, mood not features (the icon, name and Get button sit below it). A short phrase that adds
  to the picture, in each language. Composed around the centre.
- **Search card:** say the obvious. The real app screen in a phone plus one short line on what the app does. Don't
  repeat the header's phrase; the card should explain the app.
- **Never:** prices, discounts, URLs, ©, awards you can't prove, Apple badges, other platforms, anything objectionable.
- Use the app's own logo and colours. **Check small marks at real size**: a logo detail can read as something else.
- Echo the screenshot style (`store-screenshots`: caption + phone or lifted cards) so the page looks like one set.
- One file per language; mirror the layout for right-to-left languages (Arabic, Hebrew, Persian, Urdu).
- For the search card reuse the store captures (`app_store/raw/<locale>/`): clean demo data, no test names.
- **Show the renders to the owner before submitting.** Swapping after submission means cancel and resubmit.

## 3. Render exact-size PNGs

Uses the `store-screenshots` kit (Playwright + Chromium, one-time `cd <store-screenshots>/kit && npm ci && npx
playwright install chromium`). HTML is used instead of an image library because it shapes Arabic and other scripts
correctly and loads the app's real fonts.

1. Copy `<skill>/templates/header.html` and `search.html` into the app's `app_store/screenshot-tool/` (next to
   `captions.json`, fonts in `fonts/`). Edit only the BRAND blocks: colours, `@font-face`, font per language,
   background shapes, the brand mark.
2. Write `app_store/screenshot-tool/creative.json`:
   ```json
   { "searchScreen": "today",
     "header": { "en-US": { "l1": "Small habits.", "l2": "Every day." } },
     "search": { "en-US": { "l1": "Build habits", "l2": "that stick", "sub": "Check off today's habits and watch your streaks grow." } } }
   ```
   Locale keys match `captions.json` (its `_dir: "rtl"` mirrors the layout). `searchScreen` = which raw capture goes in
   the phone.
3. Render:
   ```bash
   node <store-screenshots>/kit/render.mjs --root=<app repo> --target=creative
   ```
   → `app_store/screenshots/ios-header/<locale>/header.png` (3840×1646) and `ios-search/<locale>/search.png`
   (3840×2560), alpha removed. The run fails if a font doesn't load.
4. Look at every file. While designing, open `header.html?debug=1&l1=…&l2=…` in a browser: green = safe block,
   blue = roughly what an iPhone shows.

Render traps:
- **Fit loops must measure the text, not its box.** A block-level span is as wide as its parent, so long German or
  French lines never trip the check. The templates give each line `width: max-content`.
- **Don't zoom the capture inside the phone**: it clips the app's own edges. Empty space under a short screen is fine.

## 4. Publish through the API

`scripts/creative.py` uses only Python 3 and `openssl` (Pillow optional, for size checks). Key: the App Store Connect
API key from `store-ready` (`ASC_ISSUER_ID`, `ASC_KEY_ID`, `ASC_PRIVATE_KEY_PATH` in env or `~/.config/asc/config.env`).

Submitting sends work to Apple review: do it only when the owner asked to put the images on the store.

```bash
C=<skill>/scripts/creative.py
S=app_store/creative-run-<date>.json        # state file: keep it, every later step reads it
O=app_store/screenshots
python3 $C submit --bundle-id com.example.steady --state $S \
  header:en-US=$O/ios-header/en-US/header.png header:ar-SA=$O/ios-header/ar-SA/header.png \
  search:en-US=$O/ios-search/en-US/search.png search:ar-SA=$O/ios-search/ar-SA/search.png
python3 $C status --state $S     # WAITING_FOR_REVIEW → APPROVED (usually within a day or two)
python3 $C place  --state $S     # after approval; safe to re-run (--replace swaps an existing placement)
python3 $C sync   --state $S     # for a scheduled job: once all APPROVED, place on live + newer versions
python3 $C cancel --state $S     # withdraw (waits for CANCELING → COMPLETE)
```

Swapping a submitted image: `cancel`, then `submit` again. Images from a cancelled submission stay in the Asset
Library and can go straight into a new one without uploading: `search:en-US=@<imageId>` (ids are in the old state file).

What it does, and why three steps:

1. **Upload** each file to the app's Asset Library: `POST /v1/appAssetLibraryImages` (`category: CREATIVE_ASSETS`,
   `assetLibrary` id = the app id) → PUT the bytes to the presigned `uploadOperations` (no bearer token) → `PATCH
   uploaded: true` → poll `state`.
2. **Submit for review:** a `reviewSubmissions` (platform IOS) with one `reviewSubmissionItems` per image through the
   `appAssetLibraryImage` relationship, then `PATCH submitted: true`.
3. **Place** once approved: `POST /v1/appAssetLibraryPlacements` with `placementType` `PRODUCT_PAGE_HEADER_ASSET` /
   `APP_STORE_SEARCH_RESULTS_ASSET`, `placementGroup: DEFAULT_PROFILE`, on the live version's
   `appStoreVersionLocalization` per language. Placements can't be edited: replacing = delete, then create.

Gotchas:
- Placing an unapproved image on a live version fails with **409 "The asset must be in the APPROVED state because the
  parent is already approved"**. That's why submit comes before place.
- An app version waiting for review does **not** block a separate creative-assets submission. A submission still
  `CANCELING` does: wait for `COMPLETE` (~30–60 s; `cancel` waits).
- **Apple can keep an image in `UPLOAD_COMPLETE` (still processing) for 20+ minutes**, or get stuck there. Adding it to
  a review then fails with 409 `ASSET_IN_POST_PROCESSING`. `submit` writes the state file first, waits up to 40 min per
  image and reuses an open draft submission. Still stuck → upload that file again and pass the others as `@id`.
- **A new App Store version starts with no placements.** Place the approved images on it too (`place --version <new
  id>`, or let `sync` do it), or the banners vanish at release. A language that only exists on the new version can only
  be placed there.
- "No live IOS version" for an app that is live: pass `--version <id>` from
  `GET /v1/apps/<id>/appStoreVersions?filter[platform]=IOS`.
- The API sometimes times out for minutes. A `place --replace` that dies halfway can leave a language with no
  placement: rerun it and check with `inventory`.
- Placement reads need `?include=image` to return the image. Valid types/groups: `GET /v1/appAssetLibraryRefData`.

## 5. Header video (optional)

5–30 s, loops, muted, same safe area. Keep text in the safe block, test it as a still first, and check the first frame
isn't black (heavy blur/gradient stacks and `dir="rtl"` on the root element can render black frames in some HTML-to-video
tools; scope `direction: rtl` to the text element).

## 6. After publishing

Keep the state file in the repo, note what's in review, and once placed check the live page on an iOS 27 device in
each language.

## Related skills

| Step | Skill |
|---|---|
| Screenshot style, raw captures, the render kit | `store-screenshots` |
| Capturing screens from the simulator | `app-drive` |
| Store text in every language | `store-listings` |
| The API key, first submission, review rules | `store-ready` |
