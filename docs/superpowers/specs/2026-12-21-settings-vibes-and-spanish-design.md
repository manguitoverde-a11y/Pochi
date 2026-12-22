# Settings vibes + Spanish Pochi — design

Two projects, built in this order: (1) a simpler /settings, (2) Pochi in Spanish.
Menus come first so the Spanish work covers the new menus once.

## Why

Friends struggle with /settings: switches with 🟢/⚪ marks only make sense to the boss.
Every friend speaks Spanish, so Pochi should speak it too, in a voice as careful as her English one.

## Part 1 — /settings: "pick a vibe" (mockup C)

Mockups: https://claude.ai/artifact/KfhQnP4zuFbLyuyUySsgVZ (C, with B behind "one by one").

### Home

The message lists three ready-made setups in plain words; one button each, ✅ on the current one:

| Vibe | Link | Blur | TikTok song |
|---|---|---|---|
| 🧼 Clean (the default) | deleted | never | off |
| 🔗 Collector | tucked in the caption | never | on |
| 🕵️ Private | deleted | always | off |

Below them: **🛠️ Choose things one by one**, and 👑 Boss for the boss.
If someone's settings match no vibe, home shows **🛠️ Custom** as current (no ✅ on a vibe).
Tapping a vibe sets those three settings at once and the message confirms in a sentence.
Vibes never touch subtitles, the Concierge, name or milestones.

### One by one (mockup B)

A short list, each button showing its answer in words ("🧹 Your link · Deleted").
Tapping one opens a screen with a plain question and full-sentence answers, ✅ on the current one, and ‹ Back:

- 🧹 Your link: delete it · delete it but put it in the caption · leave it in the chat
- 🌫️ Blur: never · always · let me choose per video
- 🎵 TikTok song: yes · no
- 💬 Subtitles: language (en/es/pt) and style (file / burned in)
- 💅 Pochi's style: cute (Pochi) · formal (Concierge)
- 🏷️ Use my name: yes · no
- 🎉 Milestones: yes · no

Pop-ups after a tap go away: the screen itself now says what changed.
Stored values don't change (old prefs keep working); only the menu does.

Settings keep today's rule: plain, friendly words, the same for both voices (my call; the mockup's
"How do u want me? 💕" becomes plain "How should I send your stuff?"). In Spanish they follow the
boss's language.

### Non-goals

No new settings. The boss page (👑 Boss) keeps its layout, plus Part 2's language switch.

## Part 2 — Pochi in Spanish

### Decisions (the boss's)

- **One language for everyone**, chosen by the boss in 👑 Boss: 🌐 English · Español. Default English
  (nothing changes until the boss switches). Not per person, not from the phone's language.
- **Spanish Pochi**: neutral Latin American, **tú** always, lowercase with accents, opening ¿ ¡ mostly
  skipped. Sweet and over-affectionate ("empalagosa"), flirty but never sexual, never jealous.
  Same emoji rules as English (at most 3), one diminutive and one slang word per line at most.
  - The boss is **el patrón** (with the accent).
  - Vocabulary: holi, amix, bestie, tqm, porfi/porfis, oki/okis, sipi/nop, dale, ay no, uy, omg, literal,
    q, x, xfa, tb, pq, jeje/jsjs, uwu, perdoncito, sowwy; diminutives (videito, segundito, ratito, cosita).
    A little English the way young Latin Americans text: q cute, bestie, literal, random, crush.
  - No regional slang: neta, chido, güey, mae, pura vida, diay, pana, chamo, boludo, pa'.
  - **No gender toward the user**: she uses nicknames (their grammar is fixed, so they fit anyone) and no
    adjectives about the user (no lindo/linda, listo/lista; no x or @). About herself: any adjective.
  - Nicknames: cielito, cielo, corazoncito, corazón, solecito, estrellita, caramelo, dulzura, tesorito,
    joyita, pastelito, cupcake, cachetitos, mi persona favorita, mi vida (dramatic moments only), amix, bestie.
    Not: osito/osita, chiquito/chiquita, animal names.
- **The Concierge in Spanish** uses **usted**, calm and formal ("Con gusto. Su video está listo."),
  no exclamation marks, calls the boss el patrón.

### What gets translated

Everything a friend can see: every message pool, /help, /start, /status, /info, the new /settings,
pop-ups, button labels under downloads (blur, audio, share, find subtitles, WhatsApp), the FAQ answers,
milestones, the failed-link note and the 🔗 source line. Telegram's command menu and bot description
follow the boss's language too.

Boss-only screens stay English: setup commands (/seedr, /discord, /opensubs, /cookies, /update…),
logs, the weekly report, /perf. Discord stays English.

### Approaches

1. **A Spanish copy of each voice (chosen).** `text/pochi_es.py` and `text/normal_es.py` beside the English
   files; messages are looked up by (voice, language). Pools keep their own lengths. Same machinery as the
   voice switch. Trade-off: four files to keep in step, so a test guards it.
2. Standard translation catalogs (gettext). One string per message; fights Pochi's pools of 10+. Rejected.
3. The local AI translating live. A 3B model's Spanish would undo the voice. Rejected.

### Rules the tests enforce

- All four files have every message, with the same {placeholders} and must-keep tokens (commands, "50 MB").
- Spanish Pochi pools have ≥10 lines; Spanish Concierge 2–3, no "!" or "~".
- No banned regional words, no x/@ endings, no gendered adjective aimed at the user from a short list
  (lindo/linda, listo/lista, bonito/bonita aimed with "estás", etc.).
- Friend-facing strings outside `text/` (the ~35 button labels and pop-ups) move into the voice files.

### Her AI

While the language is Spanish, the AI writes no lines and everyone gets the hand-written ones.
Spanish AI lines need a Spanish word list for the spelling check; that comes later, as its own change.

### Non-goals

Portuguese; a per-person language; asking anyone's gender; translating boss tools; cute name variants
(Andrés → Andresito), which can come later.

## Left to the builder

File layout inside `text/`, how lookups pick the language, the exact copy of every line (written by hand,
following the voice rules above), and how the vibes detect "Custom".
