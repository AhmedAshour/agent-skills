---
name: app-idea
description: >-
  Turn a plain-language app idea into a one-page plan (APP_PLAN.md) with a screen list, by asking a non-developer
  a few simple questions. Use at the start of a new app, when someone says "I have an idea for an app", "help me
  plan my app", "what screens do I need", or when an app's scope keeps growing and needs a written first version.
---

# App idea → one-page plan

Goal: a plan the person can read in two minutes and say "yes, that's my app". It is also the build list for
`app-screens` and the source of truth for every later step.

## 1. Listen first

Ask them to describe the idea in their own words ("Tell me about it like you'd tell a friend"). Don't interrupt
with questions until they're done. Then repeat it back in **one sentence**: "*<App> helps <who> <do what> so
they <get what>.*" Fix it until they agree.

## 2. Ask the few questions that matter

One at a time, each with your suggested answer so they can just say "yes". Skip any the idea already answers.

1. **Who is it for?** One kind of person, not "everyone".
2. **What's the one thing they do most?** This becomes the home screen.
3. **What else, in the first version?** Max 3 more things. Everything else goes to "Later".
4. **Does it need accounts?** Only if data must move between phones or be shared with other people. Saving on the
   phone needs no account. (Accounts add a sign-in screen, delete-account screen, privacy work and a server.)
5. **Does it cost money?** Free / one-time unlock / subscription. If paid: what's free and what's paid, and the
   price in their currency.
6. **Name and feel.** Suggest 3 names and a feel in 3 words (e.g. "calm, warm, simple") + one main colour.
7. **Languages.** Which languages at launch? (Each one = more store text + checks; Arabic/Hebrew = right-to-left.)
8. **Reminders?** Does it need notifications? (Local reminders need no server.)

Don't ask about technology. Don't ask about things you can decide (navigation style, database, icons set).

## 3. Write APP_PLAN.md

In the app's folder (create the folder `~/apps/<app-slug>/` if there's no project yet, or wherever the person
keeps it). Keep it to one page:

```markdown
# <Name>

**One line:** <App> helps <who> <do what> so they <get what>.
**Feel:** <3 words> · main colour <#hex> · <light/dark/both>
**Languages:** <en, …>
**Money:** <free | one-time <price> unlocks <what> | subscription <price>/<period> unlocks <what>>
**Accounts:** <none — data stays on the phone | email sign-in because <reason>>
**Reminders:** <none | daily at a time the user picks>

## Screens (first version)
| # | Screen | What you see | What you can do | Goes to |
|---|---|---|---|---|
| 1 | Home | today's glasses as a ring, "+1" button | add a glass, undo | History, Settings |
| 2 | History | last 7 days as bars | tap a day for details | Day |
| … | Settings | goal, reminder time, about, delete my data | change goal | — |

Tabs at the bottom: <Home · History · Settings> (or: no tabs, one main screen)

## What we store
<plain list: "a glass: time it was drunk"; "settings: daily goal, reminder time">

## First time someone opens it
<what they see before the home screen, e.g. "one screen: pick your daily goal, then Home". Keep it ≤ 2 screens.>

## Later (not in version 1)
- <everything else that came up>

## Store
Category: <…> · Age: <4+> · Price: <free>
```

Rules for the screen list:
- Every screen has a way in and a way out.
- Include the boring ones the stores require: **Settings** with *About/Support link* and *Privacy policy link*;
  **Delete account** if there are accounts; **Restore purchases** if there's payment; an empty state for every
  list ("No glasses yet — tap +1").
- 3–7 screens for a first version. More than 8 → move things to *Later*.

## 4. Get a yes

Show the plan (render it, don't paste raw markdown if you can show it nicely). Ask: "Is this your app? Anything
wrong or missing?" Change it until they say yes. Then tick step 1 in `PROGRESS.md` (see `start-here`) and
continue with `expo-setup`.

When the person later asks for a new feature: add it to *Later* unless it replaces something in version 1. Ship
first, grow after.
