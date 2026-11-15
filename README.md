# Agent skills: make your own phone app

Skills for Claude Code (and other coding agents that read `SKILL.md` files) that take you from **an idea in plain
words to an app on the App Store and Google Play**, without knowing how to code. You describe the app; the agent
plans it with you, builds it with Expo + React Native (one app for iPhone and Android), tests it, and walks you
through publishing it.

## For people who don't code: your first app

**What you need**
- A computer (a Mac is best: it can show the iPhone simulator; Windows/Linux can build Android and use cloud builds).
- [Claude Code](https://claude.com/claude-code) installed and signed in.
- About an hour for a first small app. Store accounts come later, only when you're ready to publish:
  Apple Developer Program 99 USD/year, Google Play 25 USD once. The agent never pays for anything; it tells you
  what costs money and waits for you.

**Install the skills** (once). Open the Terminal app and paste:

```bash
npx skills add AhmedAshour/agent-skills
```

Pick "all skills" and "Claude Code" when it asks. (No `npx`? Install Node.js from nodejs.org first. Or download
this repository and copy every folder inside `skills/` into `~/.claude/skills/`.)

**Start**

```bash
mkdir -p ~/apps && cd ~/apps
claude
```

Then just say what you want, for example:

> I want an app that reminds me to drink water and shows how many glasses I had this week.

The `start-here` skill takes over. It will:

1. Ask you a few simple questions, one at a time, and write a one-page plan with the list of screens. You say yes
   or change it.
2. Check what's installed and which free accounts you need (an Expo account first).
3. Create the app and show it to you running on a simulated iPhone or Android phone.
4. Build each screen, showing you a picture after each one, and change it until you like it.
5. Make it remember data, add sign-in or payments only if your plan needs them.
6. Test every screen like a new user would, including very large text and dark mode, and fix what's wrong.
7. Write the store text, make the store screenshots, and guide you through submitting to Apple and Google.
8. Later: send fixes straight to people's phones without waiting for a new review.

It keeps a checklist in `PROGRESS.md` inside your app's folder. Come back any day, open `claude` in that folder
and say **"where are we?"**: it picks up from the checklist.

**Things only you do:** sign up for accounts, type your own passwords, pay fees, accept Apple's and Google's
agreements, and decide the words, colours, name and prices. Everything technical is the agent's job: if it asks
you to pick a library or read code, tell it "you decide".

## All skills

| Step | Skill | What it does |
|---|---|---|
| Start | [`start-here`](skills/start-here/SKILL.md) | The guide: takes a plain idea and runs every step below in order, tracks progress |
| Plan | [`app-idea`](skills/app-idea/SKILL.md) | A few plain questions → one-page plan + screen list (`APP_PLAN.md`) |
| Build | [`expo-setup`](skills/expo-setup/SKILL.md) | New Expo app, name, icon, colours, app ids, EAS, running in the simulator |
| Build | [`app-screens`](skills/app-screens/SKILL.md) | Tabs and screens from the plan, dark mode, big text, settings, languages / right-to-left |
| Build | [`app-data`](skills/app-data/SKILL.md) | Data on the phone (SQLite); optional accounts + sync with Supabase; delete account; reminders |
| Build | [`app-payments`](skills/app-payments/SKILL.md) | Subscriptions / one-time unlock with RevenueCat, paywall that passes review, testing |
| Build | [`app-analytics`](skills/app-analytics/SKILL.md) | One `track()` wrapper, the few events that matter, crash reports, honest privacy answers |
| Build | [`app-animations`](skills/app-animations/SKILL.md) | Smooth taps, sheets, gestures and screen transitions (Reanimated, haptics) |
| Test | [`app-test`](skills/app-test/SKILL.md) | Fresh-install walk of every screen, light/dark, largest text, offline, payments, with screenshots |
| Test | [`app-drive`](skills/app-drive/SKILL.md) | How the agent taps, types and screenshots in the iOS Simulator / Android emulator |
| Ship | [`store-ready`](skills/store-ready/SKILL.md) | Both stores in order, every review trap and fix, builds, App Store Connect by API, Play forms, submit |
| Ship | [`store-listings`](skills/store-listings/SKILL.md) | Title, subtitle, keywords, descriptions, What's New per language, pushed to both stores |
| Ship | [`store-screenshots`](skills/store-screenshots/SKILL.md) | Capture per language, exact-size framed screenshots for every slot + Play feature graphic, upload |
| Ship | [`store-creative-assets`](skills/store-creative-assets/SKILL.md) | App Store product-page header and search-result art, rendered and placed by API |
| After | [`app-updates`](skills/app-updates/SKILL.md) | Over-the-air fixes with EAS Update, roll back, when a new store build is needed |

The stack the skills assume: Expo (SDK 58+) + React Native + TypeScript, Expo Router, EAS Build / Submit / Update,
expo-sqlite, Supabase (only if accounts), RevenueCat (only if payments).

![caption + phone](skills/store-screenshots/styles/previews/caption-phone.jpg)
![lifted cards](skills/store-screenshots/styles/previews/lifted-cards.jpg)

## For developers

Each folder in `skills/` is self-contained: instructions plus the scripts it runs. Install one:

```bash
npx skills add AhmedAshour/agent-skills --skill store-ready
```

The screenshot kit needs its dependencies once:

```bash
cd <skills dir>/store-screenshots/kit && npm ci && npx playwright install chromium
```

## Keys

Store keys stay on your machine. Nothing here sends them anywhere except Apple's and Google's APIs.

- **App Store Connect API key** (Users and Access › Integrations › Team Keys, role App Manager):
  ```bash
  mkdir -p ~/.config/asc && cat > ~/.config/asc/config.env <<'X'
  ASC_ISSUER_ID=...
  ASC_KEY_ID=...
  ASC_PRIVATE_KEY_PATH=/absolute/path/AuthKey_XXXX.p8
  X
  ```
  (or export the same three variables).
- **Google Play service account**: Google Cloud › IAM › service account › JSON key; enable the Google Play Android
  Developer API; invite the account's email in Play Console › Users and permissions.
  `export GOOGLE_PLAY_SERVICE_ACCOUNT_PATH=/path/key.json`

## Try it without an app

```bash
cd examples/demo-app
node mock/make-raws.mjs                                         # fake captures, en/de/ar
node ../../skills/store-screenshots/kit/render.mjs --root=.     # 63 images in app_store/screenshots/

cd ../lifted-cards-demo
python3 ../../skills/store-screenshots/styles/lifted-cards/prep-raw.py --root=. --src=../demo-app/mock/captures
node ../../skills/store-screenshots/kit/render.mjs --root=.
```

Needs Node 20+, and Python 3 with Pillow for the lifted-cards style. Real captures need the Xcode simulator or an
Android emulator.

## License

MIT, see [LICENSE](LICENSE). Bundled fonts are under the SIL Open Font License (`skills/store-screenshots/styles/fonts/`).
Not affiliated with Apple or Google; store rules change, so check their current guidelines when something disagrees.
