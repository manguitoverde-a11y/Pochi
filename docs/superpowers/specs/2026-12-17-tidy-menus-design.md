# Tidy /settings, /help and the command menu (+ 1.8 GB big files)

## Why
The boss finds /settings "out of hand" and /help "a wall of text that loses its purpose". Everything must be
dummy proof: one or two taps to what you need, and you only read about the thing you tapped.

## Goals
- /settings: one message, category buttons, edits in place, ‹ Back on every page.
  - 📥 Downloads: 🎵 TikTok music · 🧹 Delete my link · 🌫️ Spoiler blur
  - 💬 Subtitles: language · style
  - 🎀 Pochi: 🎩 Concierge · 🎉 Milestones
  - 👑 Boss (boss only): 📸 Instagram limit · 🚀 Big files · 🧠 AI · 🏴‍☠️ Torrents
  - Each page: its switches + one short hint line. Switch taps keep their pop-ups.
- /help: one message, topic buttons, edits in place, ‹ Back. Pages of 3-6 short lines:
  🔗 Links · ✂️ Edit videos · 💬 Subtitles · 🏴‍☠️ Torrents · 🎀 Your stuff · 👑 Boss (boss only;
  split into 👥 People / 🔧 Upkeep / 🎨 Looks). Both voices (Pochi / 🎩 Concierge) keep their own wording.
- "/" menu: friends 10 (start help settings info status audio live trim convert subs);
  boss adds 6 (users update cookies seedr opensubs backup). Every command still works when typed.
- Big files limit 1.5 GB -> 1.8 GB (Telegram's own server allows 2000 MB), all wording updated.

## Non-goals / anti-goals
- No feature changes beyond layout (switch meanings, defaults and pop-ups stay).
- Anti-goal: any page needing scrolling, or a friend seeing a boss button.

## Approach (picked)
Inline-button hubs that edit one message (chosen) vs. shorter single messages (loses the 1-tap topic pick)
vs. separate commands per topic (more to remember).

## Left to the builder
Exact page wording (short, plain, dummy proof), callback names, page tidy-up timing (same as other commands).
