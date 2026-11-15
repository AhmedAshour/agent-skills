---
name: app-data
description: >-
  Save an Expo app's data so it survives restarts (on the phone with expo-sqlite), and only when the plan needs
  it, add accounts and shared data with Supabase (email code sign-in, Sign in with Apple, row-level security,
  delete account). Also local reminders with expo-notifications. Use when the app must remember things, "data
  disappears when I close the app", "add login", "sync between phones", "add accounts", "delete account",
  "daily reminder".
---

# Data: on the phone first, a server only when needed

Decide from `APP_PLAN.md` → *Accounts*:
- **None** → local only (section 1). No privacy forms about servers, no sign-in screen, no deletion server work.
- **Accounts / sharing / multi-device** → local + Supabase (section 2).

## 1. Local data (every app)

```bash
npx expo install expo-sqlite
```

**Small settings** (goal, onboarded flag, theme): the key-value store in expo-sqlite, same API as AsyncStorage.

```ts
// src/lib/settings.ts
import Storage from 'expo-sqlite/kv-store';

export type Settings = { goal: number; onboarded: boolean; reminder: string | null };
const DEFAULTS: Settings = { goal: 8, onboarded: false, reminder: null };

export function getSettings(): Settings {
  const raw = Storage.getItemSync('settings');
  return { ...DEFAULTS, ...(raw ? JSON.parse(raw) : {}) };
}
export function saveSettings(patch: Partial<Settings>) {
  Storage.setItemSync('settings', JSON.stringify({ ...getSettings(), ...patch }));
}
```

**Records** (entries, items, history): a SQLite table. One file owns the schema and all queries; screens never
write SQL.

```ts
// src/lib/db.ts
import * as SQLite from 'expo-sqlite';

const db = SQLite.openDatabaseSync('app.db');
db.execSync(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,              -- ISO time
    amount INTEGER NOT NULL DEFAULT 1
  );
`);

export type Entry = { id: number; at: string; amount: number };
export const addEntry = (amount = 1) =>
  db.runSync('INSERT INTO entries (at, amount) VALUES (?, ?)', new Date().toISOString(), amount);
export const entriesSince = (iso: string) =>
  db.getAllSync<Entry>('SELECT * FROM entries WHERE at >= ? ORDER BY at DESC', iso);
export const deleteAll = () => db.execSync('DELETE FROM entries');
```

Screens re-read after a change: keep a small `useEntries()` hook that loads in `useState` and exposes `refresh()`,
or use `useFocusEffect` from expo-router to reload when a tab is shown again. For bigger apps, wrap reads in a
tiny store (zustand) — don't add it until there's a reason.

Schema changes later: never edit the `CREATE TABLE`; add a `PRAGMA user_version` check and `ALTER TABLE` steps,
because real users already have the old table.

Dates: store ISO strings in UTC; group by the user's local day when displaying (`toLocaleDateString`).

**Prove it:** add data, kill the app (simulator: swipe up, or `xcrun simctl terminate booted <bundle id>`), open it,
data is still there. Screenshot before and after.

## 2. Accounts and shared data (only if the plan needs it)

The person creates a free project at supabase.com and gives you the **Project URL** and the **publishable (anon)
key**. These two are safe in the app. The **service role / secret key never goes in the app or in git.**

```bash
npx expo install @supabase/supabase-js expo-sqlite react-native-url-polyfill
```

```
# .env (git-ignored). EXPO_PUBLIC_ values end up inside the app: only public keys here.
EXPO_PUBLIC_SUPABASE_URL=https://xxxx.supabase.co
EXPO_PUBLIC_SUPABASE_KEY=<publishable key>
```

```ts
// src/lib/supabase.ts
import 'react-native-url-polyfill/auto';
import { createClient } from '@supabase/supabase-js';
import Storage from 'expo-sqlite/kv-store';

export const supabase = createClient(process.env.EXPO_PUBLIC_SUPABASE_URL!, process.env.EXPO_PUBLIC_SUPABASE_KEY!, {
  auth: { storage: Storage, autoRefreshToken: true, persistSession: true, detectSessionInUrl: false },
});
```

**Sign in:** email one-time code is the simplest for non-technical users (no passwords, no deep links):
`supabase.auth.signInWithOtp({ email })` → user types the 6-digit code → `supabase.auth.verifyOtp({ email, token, type: 'email' })`.
In Supabase › Authentication › Email templates, make the template show `{{ .Token }}`. The built-in mailer is
rate-limited; before launch the person sets up their own SMTP sender (Resend, Postmark…) — that may cost money,
so ask.

If the app offers Google/Facebook sign-in on iOS, Apple requires **Sign in with Apple** too
(`expo-apple-authentication` + `supabase.auth.signInWithIdToken({ provider: 'apple', token })`). Email-code only
needs nothing extra.

**Tables:** create them in Supabase › SQL editor (or via the Supabase CLI / MCP if available), always with
row-level security so each user sees only their rows:

```sql
create table entries (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  at timestamptz not null default now(),
  amount int not null default 1
);
alter table entries enable row level security;
create policy "own rows" on entries for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
```

Check RLS is on for every table (Supabase › Advisors shows tables without it). A table without RLS is readable
by anyone with the app.

**Offline:** keep the local SQLite copy as what the screens read; write locally first, then send to Supabase and
mark rows synced. Don't build full two-way sync unless the plan truly needs multi-device editing.

**Delete account (required by Apple and Google for any app with accounts):** an Edge Function that deletes the
calling user with the service key (kept as a Supabase secret, never in the app):

```ts
// supabase/functions/delete-account/index.ts
import { createClient } from 'npm:@supabase/supabase-js@2';
Deno.serve(async (req) => {
  const jwt = req.headers.get('Authorization')?.replace('Bearer ', '');
  const admin = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const { data: { user } } = await admin.auth.getUser(jwt);
  if (!user) return new Response('unauthorized', { status: 401 });
  await admin.auth.admin.deleteUser(user.id);   // rows go with it via "on delete cascade"
  return new Response('ok');
});
```

Deploy: `npx supabase functions deploy delete-account` (person logs in to the CLI). App: Settings › Delete account
→ confirm dialog → `supabase.functions.invoke('delete-account')` → sign out → back to start. Also give Google Play
a web page that explains how to request deletion (`store-ready`).

**Reviewer login:** stores need a working test account. Create one (e.g. `review@<domain>` with a fixed code
path or password login enabled only for that address), fill it with realistic data, and write it in the review
notes (`store-ready`).

## 3. Local reminders (no server)

```bash
npx expo install expo-notifications
```

Ask permission only when the user turns the reminder on, then schedule a repeating local notification:

```ts
import * as Notifications from 'expo-notifications';

Notifications.setNotificationHandler({
  handleNotification: async () => ({ shouldShowBanner: true, shouldShowList: true, shouldPlaySound: false, shouldSetBadge: false }),
});

export async function setDailyReminder(hour: number, minute: number) {
  const { granted } = await Notifications.requestPermissionsAsync();
  if (!granted) return false;
  await Notifications.cancelAllScheduledNotificationsAsync();
  await Notifications.scheduleNotificationAsync({
    content: { title: 'Time for a glass of water', body: 'Tap to log it.' },
    trigger: { type: Notifications.SchedulableTriggerInputTypes.DAILY, hour, minute },
  });
  return true;
}
```

Permission denied → show a sentence and a button to the phone's settings (`Linking.openSettings()`), never a dead
toggle. Push notifications sent from a server are a later step (they need EAS credentials and a server); only
add them if the plan asks.

## Done

Data survives restart (screenshots), accounts work end to end if planned (sign up → use → delete account), RLS
on every table, no secret keys in the app or git (`git grep -nE 'service_role|sk_live|BEGIN PRIVATE'` is empty).
Commit, tick step 5, next: `app-payments` or `app-analytics`.
