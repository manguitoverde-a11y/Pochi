# Pochi 💕: notes for coding sessions

Pochi is a **private Telegram bot** that downloads videos, photos and audio from links friends send her
(TikTok, Instagram, X, Reddit, YouTube, Pinterest, Twitch, torrents and more). She runs on the boss's
**Raspberry Pi 5** at home. The boss is the bot's owner (`ADMIN_ID`); everyone else is a *friend* he invited.
The boss is not a programmer: he tests on his phone and reports back with screenshots and pastes.

Her Discord side moved out: **[Pochi-Discord](https://github.com/manguitoverde-a11y/Pochi-Discord)** is its
own repo, its own service, its own CLAUDE.md. Nothing Discord belongs here.

---

## 🔒 Hard rules (never break these)

**This repository is public.**

- **No real user data, ever.** No real Telegram IDs, names, usernames, chats, links, cookies or tokens in code,
  tests, docs, commits or fixtures. Tests use made-up people and links.
- **The bot's real Telegram username never appears** in the repo or the guides: write `@pochibot`.
- **Secrets stay secret.** Config and secret files are `chmod 600`; the secrets folder is `700`. Cookies and
  secrets are never put in backups. A token the boss sends Pochi in chat: delete that message first, redact
  it, never log it.
- **No links or user IDs in logs or stats.** `/perf` and the weekly report show plain site names
  ("Pinterest", not `es.pinterest.com`, and no hyperlinks). Torrent names never reach a log.
  (`tests/test_privacy.py`)
- **Log lines are plain ASCII**: no emoji or accents in `log.*` calls (`tests/test_ascii_logs.py`).
- **Friends never see internal trouble.** Rate limits, pauses and blocks are shown only to the boss (⚠️ DM,
  `/status`, `/perf`). Friends get an arrival time or a plain "couldn't download" with the link note.
- **No force-push or history rewrite** without the boss's explicit OK.
- **Ask before** anything irreversible on his Pi or accounts.

---

## 🧪 How work is done here

1. **Test first.** Write the failing test, watch it fail, implement, watch it pass. A bug fix starts with a
   test that reproduces it.
2. **Run the whole suite** before every commit, and commit only when it's green:
   ```bash
   python3 -m pytest -q >/tmp/t.log 2>&1; rc=$?; tail -1 /tmp/t.log; echo rc=$rc
   ```
3. **Commit to `main`** (that's how the boss works here), short emoji titles, e.g.
   `🧪 Model bake-off: keep several models, /aitest side by side`. End the message with
   `Co-Authored-By: Claude <noreply@anthropic.com>` (or the model's exact name).
4. **Push** (`git push -q origin main`) and **check CI** on GitHub Actions: Python 3.11 and 3.13 (3.13 is what
   the Pi runs). Both must pass. Watch with
   `gh run list -R manguitoverde-a11y/Pochi -b main -L 1`.
   - Known flake: a job can hang on the `ffmpeg` apt step. Cancel the run, then
     `gh run rerun <id> -R manguitoverde-a11y/Pochi --failed`.
5. **Tell the boss to send `/update`** in Telegram: Pochi pulls `main` (fast-forward only), installs changed
   requirements and restarts. Anything needing `sudo` (apt packages, Ollama settings) goes in `install.sh`
   *and* is given to him as a one-time command to paste.

**Local quirks**
- `aiogram` is usually not installed locally, so the Telegram glue (`pochi/bot/routes_*.py`,
  `pochi/delivery/aiogram_api.py`) only really runs in CI. `tests/test_glue_imports.py` imports it there;
  `tests/test_import_names.py` catches imports of names that no longer exist, locally. Keep logic out of the
  glue: put it in plain modules with plain tests, and keep routes thin.
- Shared fakes live in `tests/fakes.py` and `tests/helpers.py`.

**Talking to the boss**
- Dummy proof and short. Say what changed for him, not how. No jargon.
- Before building something non-trivial, lay out the design and get his OK. He likes being asked "A or B?"
  with a recommendation.
- He's very visual: mockups and sample pictures help.

---

## 🗺️ Where things are

| Folder | What's in it |
|---|---|
| `pochi/app.py` | Startup: wires everything, the background loops (queue worker, weekly report, 🎁 Wrapped, AI writer…) |
| `pochi/config.py` | Settings from `~/.config/pochi/pochi.env` (`POCHI_*` keys; old `VID_DOWN_*` still read) |
| `pochi/bot/` | Telegram side: routes (`routes_*.py`), access, prefs, settings screens, buttons, `/status`, users |
| `pochi/core/` | The pipeline and job queue (SQLite), metrics (`/perf`), weekly report, updater, backup, 🎁 `wrapped.py` |
| `pochi/sources/` | One file per site (how to fetch a link). `router.py` in core picks the source |
| `pochi/engines/` | yt-dlp, gallery-dl, streamlink, HTTP, the subprocess runner |
| `pochi/processors/` | ffmpeg work: compress, split, convert, trim, subtitles, audio |
| `pochi/delivery/` | Sending to Telegram (`aiogram_api.py`), file naming, error wording |
| `pochi/guards/` | Rate-limit protection: Instagram pacing, the 🟧 Reddit line, site rests (`session.py`), cookies |
| `pochi/storage/db.py` | SQLite: kv, users, prefs, stats, jobs, job_metrics |
| `pochi/text/` | Every word she says (see below) |
| `pochi/ai/` | 🧠 the optional local AI that writes fresh lines (see below) |
| `pochi/assets/fonts/` | Poppins (OFL) for the Wrapped card |
| `deploy/` | `pochi.service` (systemd user unit), `pochi-logs`, `pochi.env.example` |
| `install.sh` | One-command installer for the Pi; safe to re-run |
| `ROADMAP.md` | What's built and what's next: update it when a feature ships |
| `docs/superpowers/` | Design specs and plans |
| `vid_down/` | Shim for the old name; leave it |

---

## 💬 Her words: voices and languages

Every user-facing line lives in **four files with the same keys and the same `{placeholders}`**:

| | English | Spanish |
|---|---|---|
| **Pochi** (default voice) | `text/pochi.py` | `text/pochi_es.py` |
| **Concierge** (the plain voice) | `text/normal.py` | `text/normal_es.py` |

- Read them through `pochi.text.messages` (`M.SOME_KEY`, `M.pool("KEY")`, `with M.speaking(persona):`).
  Lookup falls back Spanish → same voice in English → Pochi in English.
- **The language is the boss's choice**, for the whole bot (kv `language`): all the friends speak Spanish.
  Each friend picks the voice (Pochi or Concierge).
- `text/menus.py` holds menu/button words (`TABLE["en"/"es"]`, `t()`).
- Messages must fit a phone: about 34 characters per line for status screens (`tests/test_phone_width.py`).
- Button rows are packed side by side by `bot/buttons.pack`.

**Pochi's voice**
- Flirty Gen-Z friend, sweet, never bratty, never sexual, never jealous. Lowercase.
- Pools of **at least 10 lines** per message (`tests/text/test_personas.py`); a job keeps the same line.
  Picks are a shuffled deck (`messages.from_bag`): no line repeats until all were used.
- 💬 `/phrases` (`bot/phrases.py`): the boss switches lines off per voice, language and message (kv `phrases_off`,
  by text; `messages.off`). At least 3 stay on.
- Pet names: cutie, pookie, bae, bby, bestie, sweetie, cutiepie, hun, cupcake. **"babe" is retired.**
- Emoji and kaomoji welcome, max 3 emoji. **Never 😳 or 💋.** No pet/dog talk.

**The Concierge**
- A refined hotel concierge: calm, polite, short. **No "!" and no "~"**, no cute talk.
- 2–3 lines per pooled message.

**Spanish (the boss's rules; `text/spanish_rules.py` enforces them, and `tests/text/test_spanish.py`)**
- Neutral Latin American Spanish. Pochi uses **tú**; the Concierge uses **usted** (very Costa Rican).
- The boss is **"patrón"** (with the accent).
- **No regional slang** (neta, chido, güey, mae, pura vida, diay, pana, chamo, boludo, pa', tantito…).
- **No gender aimed at the user**: no lista/listo, querida/guapo, "no te quedes callada"… Talk about the
  things, not the person. No x or @ endings either. (Pochi may describe *herself* as feminine.)
- No English pet names in Spanish (hun, bae, sweetie, cutiepie, babe). "bestie" is fine.
  Spanish pet names: lindura, corazón, tesorito, cielito.
- Opening ¡ or ¿ must be closed.

---

## 🧠 The AI (optional, `pochi/ai/`)

- A small local model through **Ollama** on the Pi writes a fresh batch of lines each day while Pochi is idle
  (`writer.py`, `AiLines`), in the boss's language. Saved lines stay the backbone; AI lines are mixed in.
- **Spanish is off** (`writer.WRITES_IN = ("en",)`): no model that fits the Pi wrote Spanish well enough in the
  boss's `/aitest` rounds, so in Spanish she uses her saved lines only. The Spanish checks stay for `/aitest`.
- **Every AI line must pass `check_line()`** before use: same placeholders, no leftover placeholder names,
  real words (not just emoji), length, banned words and emoji, slang limits, spelling (English word list in
  `words.txt.gz`; Spanish through `hunspell` + `hunspell-es` if installed), and the Spanish rules.
  Fix what's safe to fix instead of throwing lines away (e.g. `lowercase()`, invisible characters, curly
  apostrophes in `clean()`). Her apostrophe style (comin', 'cause, y'all) is not a typo.
- The checks can't judge **meaning**. The ⚖️ **judge** (`judge.py`, three yes/no questions, three yeses keep a line)
  is **off by default**: small models on the Pi rejected good lines and wasted time. The boss can turn it on with
  `/aijudge` (one model judges every `/aitest` line; daily lines are judged only if the judge is the model in use).
- The writer starts after 5 quiet minutes (`IDLE_S`); the last busy time is saved (kv `ai_last_busy`) so a
  restart or `/update` doesn't start the wait over. `/aitest` has its own language pick (kv `aitest_lang`).
- `/aimodel <name>` **only downloads** a model to try: downloads wait in line and run one at a time (AI on or
  off), each ending with a ready/failed message; the model in use changes only with ✅ Use in `/aimodel`,
  which also deletes (🗑) and checks disk space first. `/aitest` (`bakeoff.py`) has the ticked models write the same 8 messages **in the boss's language
  only** (her lines are never written in another one) and remembers every model's score even after it's
  deleted (🏆 one scoreboard per language). ⭐ keeps a line for good
  (kv `ai_keepers`, merged into her pools by `messages._with_keepers`).
- **RAM is the Pi's tightest resource** (`ram.py`): a model may use at most half the Pi's RAM, and 1.5 GB
  always stays free for Pochi. Anything new that loads a model must go through `ram.why_not()`.
  Ollama gets `num_ctx=1024`, one model loaded at a time, and is stopped first if memory runs out
  (systemd drop-in written by `install.sh`). Any new heavy feature (AI, big ffmpeg jobs) needs the same care.
- Leader so far: Qwen3-4B-Instruct-2507. The boss tests models himself and pastes the reports.

---

## 🛰️ Sites and rate limits

- A site that answers "too many requests" (`detect_rate_limit`) is **rested** (`guards/session.py`,
  `SiteCoolingDown`). Instagram and Reddit links **wait in line** during a rest instead of failing, with an
  arrival time that updates. Reddit links then go one at a time, 2 minutes apart, up to 3 tries, max 3 waiting
  per friend (the boss has no cap), and the same link resent is not queued twice (`guards/reddit.py`).
- Instagram (`guards/instagram.py`): 🌙 night rest 2–6 am Costa Rica time, 1–3 min between links, a ☕ 10–20 min break after every 8–12 links, a daily
  budget, and gallery-dl `--retries 0` (a refusal is read by `inspect()` and rested on, never re-asked).
- Every Instagram link is tried **without cookies first** (doesn't count for the day): yt-dlp first for posts and reels
  (it gets public ones logged out far more often; v1 did this), then gallery-dl; her account is used only
  if that fails (`guard.use_account()`). ⏸️ **Pause** (kv `ig_paused`: "boss" from /settings, or "auto": the first
  session warning on an account run pauses it on the spot and tells the boss): public posts still work, posts that
  need a login give friends the sweet `IG_RESTING` line (`InstagramResting`). Resuming is the boss's ▶️ button.
- Instagram tells cookie-less visitors to wait a lot: that is **not** a rest for Instagram (it once grew to 12 h and
  blocked every link). It only turns cookie-less tries off for 6 h (kv `ig_stranger_rest_until`); links go straight
  to the account meanwhile.
- Share links (`instagram.com/share/…`, what the app copies) are opened without the account first too
  (`guard.resolve_share(..., cookies=)`); when the account can't be used, cookie-less tries always happen. Log lines
  say which way she tried ("trying without/with the account").
- 🕵️ Any site that turns yt-dlp away for not being a browser (403, Cloudflare: `ytdlp.looks_blocked`) gets one more
  try as Chrome (`--impersonate chrome`, curl_cffi from `yt-dlp[curl-cffi]`).
- Reddit blocks logged-out access and rate-limits the boss's account and home IP. Don't promise fixes that
  depend on Reddit's API: new API access is closed.

---

## 🃏 Zafarrancho (the boss's card game)

- `/zafarrancho` (boss only, `core/zafarrancho.py`): Pochi asks the game on the same Pi for an empty table
  (`POST http://127.0.0.1:<port>/api/mesa`, key from `~/zafarrancho/datos/clave.txt`, port from its systemd unit)
  and sends the `ts.net` link (from `tailscale status --json`, or saved with `/zafarrancho https://…`, kv
  `zafarrancho_address`). The game is its own private repo: none of its code lives here, and its key is never
  logged or shown.
- `/zafarrancho update` (boss only) runs the game's own `~/zafarrancho/actualizar.sh --bot`: no sudo, no questions,
  last line is JSON (`listo`, `igual`, `partida`, `mano`, `falla`; see `core/zafarrancho.py`). `partida` means a game
  would be lost: she asks with buttons, and only a fresh yes (10 min) adds `--si`. The game repo owns that script.
- `/zafarrancho partidas` (boss only, private chat only) sends him the saved games as one `.json.gz` file
  (`POST /api/estudio`, same key; 204 = none yet, 404 = the game is too old). No names or chat inside, and nothing is
  ever sent without him asking.

## 🎁 Seasonal

- **Pochi Wrapped** (`core/wrapped.py`): Dec 25 from 10 am (Costa Rica time) until Dec 31, a picture card per
  friend, sent once each (kv `wrapped_sent_<year>`), 🙈 opt-out button, `/wrapped` preview for the boss.
  Only totals exist (no dates, on purpose), so the card can't show months.
