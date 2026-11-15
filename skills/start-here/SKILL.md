---
name: start-here
description: >-
  Start here when someone who is not a developer wants to make their own phone app (iPhone and Android). They
  describe the idea in plain words; this skill walks them through every step in order (plan, build, test, ship to
  the App Store and Google Play) and calls the right skill for each step. Use when someone says "I have an app
  idea", "make me an app", "I want my own app", "build an app for…", "how do I make an app", "what's next with my
  app", "where are we", or opens a project folder that has an APP_PLAN.md / PROGRESS.md.
---

# Start here: from an idea to an app on the stores

The person you're helping is **not a developer**. They own the idea, the words, the look and the money. You own
every technical decision. Never ask them to choose a library, read code, or run a command they don't understand.

## How to talk

- Plain words. Short sentences. No jargon; if a word is unavoidable ("build", "simulator"), explain it once in
  half a sentence.
- **One question at a time**, with a suggested answer they can just accept ("I'd call it *Water Buddy*. OK?").
- Show, don't describe: after every step, show a screenshot of the app or the plan, not a list of files.
- Say what's next and how long it takes, every time you stop.
- Never pretend something works. If a step failed, say so and say what you'll try.

## The stack (decided, don't re-litigate)

Expo + React Native (one codebase → iPhone + Android), TypeScript, Expo Router for screens, EAS for cloud builds,
store submits and over-the-air updates. Local data first; Supabase only if the app needs accounts or shared
data; RevenueCat for payments; one small analytics wrapper. This is what the build skills assume.

## The steps

Keep a `PROGRESS.md` checklist in the app folder (create it from the template below at step 1) and tick items as
you go. On every new session: read `PROGRESS.md` and `APP_PLAN.md`, tell the person in two lines where they are,
then continue.

| # | Step | Skill | Done when |
|---|---|---|---|
| 1 | Turn the idea into a one-page plan + screen list | `app-idea` | `APP_PLAN.md` approved by the person |
| 2 | Check accounts and the computer | (below) | Every "Needed now" row is ✓ |
| 3 | Create the app and see it run | `expo-setup` | Home screen running in the simulator, screenshot shown |
| 4 | Build every screen from the plan | `app-screens` | Every screen in the list exists and is reachable |
| 5 | Save data (and accounts, if the plan needs them) | `app-data` | Data survives closing and reopening the app |
| 6 | Payments, only if the plan has them | `app-payments` | Test purchase unlocks the paid part |
| 7 | Know how people use it | `app-analytics` | Events show up in the dashboard |
| 8 | Test like a new user | `app-test` | Every screen walked, big text checked, bugs fixed |
| 9 | Polish motion (optional) | `app-animations` | Taps and screen changes feel smooth |
| 10 | Store listing text | `store-listings` | Title, subtitle, description, keywords written |
| 11 | Store screenshots | `store-screenshots` (+ `store-creative-assets` for iOS header art) | Images for every size |
| 12 | Submit to both stores | `store-ready` | Both submitted; waiting for review |
| 13 | Fix things after launch without a new review | `app-updates` | Update reaches a phone |

Skip a step only if the plan says so (no payments → skip 6). Don't jump ahead: a store submit with untested
screens costs a week of review round-trips.

## Step 2: accounts and computer

Check what you can yourself (`node -v`, `xcode-select -p`, `npx eas-cli whoami`), then show the person this table
with ✓/✗ and ask only for the ✗ rows, one at a time.

| Thing | Needed | Cost | Who does it |
|---|---|---|---|
| A computer with Node.js 20+ | now | free | you can install it (ask first) |
| Expo account (expo.dev) | now (step 3) | free | the person signs up; you run `npx eas-cli login` with them |
| Mac with Xcode + iOS Simulator | to test on iPhone locally | free | optional: without it, test on Android emulator or a real phone with a cloud build |
| Android Studio emulator | to test on Android locally | free | optional |
| Apple Developer Program | step 12 (iOS) | **99 USD / year** | the person enrolls; takes 1–2 days to approve |
| Google Play Console | step 12 (Android) | **25 USD once** | the person signs up; new personal accounts must run a closed test with testers before going public |
| Supabase | only if accounts/shared data | free tier | the person signs up |
| RevenueCat | only if payments | free until real revenue | the person signs up |

**Money rule:** never pay, start a paid plan, or enter a card for the person. Tell them what it costs and why,
and wait for them to do it.

**Secrets rule:** keys and passwords go in `.env` (git-ignored) or EAS secrets, never in chat, never in code, never
committed. If the person pastes a secret in chat, put it in `.env` and tell them to rotate it later.

## PROGRESS.md template

```markdown
# <App name> — progress

Plan: APP_PLAN.md

- [ ] 1 Plan approved
- [ ] 2 Accounts ready (Expo · Apple · Google · Supabase? · RevenueCat?)
- [ ] 3 App runs in the simulator
- [ ] 4 Screens built: <list from plan>
- [ ] 5 Data saves
- [ ] 6 Payments (or: not needed)
- [ ] 7 Analytics
- [ ] 8 Tested as a new user
- [ ] 9 Motion polish (optional)
- [ ] 10 Store text
- [ ] 11 Store screenshots
- [ ] 12 Submitted: iOS ☐ Android ☐
- [ ] 13 First over-the-air update works

## Log
- <date>: <one line of what happened>
```

## Rules for every step

- **Save the work.** The app folder is a git repo from step 3. Commit after each finished step with a plain
  message ("Add the history screen"). If the person has GitHub, push to a **private** repo.
- **Prove each step** with a screenshot from the simulator/emulator before ticking it (`app-test` explains how).
- **Small steps.** Build one screen, show it, then the next. Ask "does this look right?" with the screenshot.
- **The person decides what, you decide how.** Wording, colours, names, prices, what's free vs paid: theirs.
  Libraries, file layout, data shape: yours, don't ask.
- **When stuck** (build error, store rejection): fix it yourself first; only bring the person in for things only
  they can do (sign in, pay, accept an agreement, answer a review question).
