# Discord embed fixer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pochi watches Discord servers and silently replies to links from X, TikTok, Instagram, Reddit and
others with a tested, working preview, keeping the original link visible.

**Architecture:** Pure logic in `pochi/discord/` (link finding, fixer table, tester, fixer health, token
store) tested locally; one thin discord.py glue file (`client.py`) tested on GitHub; a `/discord` Telegram
command to connect it; started from `app.amain` when a token exists.

**Tech Stack:** Python 3.11+, discord.py 2.x, the existing `HttpClient`, `netguard.ensure_public`.

**Spec:** `docs/superpowers/specs/2026-12-20-discord-embed-fixer-design.md`

## Global Constraints
- No downloading/uploading on Discord. Silent replies: no text beyond the masked links.
- No links, user/server/channel names or IDs in logs; site names only. Log lines plain ASCII.
- Token: `secrets_dir/discord.json`, chmod 600, redacted in logs, never in backups.
- Discord failures never stop or slow the Telegram side.
- Every outgoing address passes `ensure_public`.

## Review Focus
1. A message with the same link twice → one line, one reply.
2. A fixer answering 200 with an empty/login page (no og tags) → rejected, next fixer tried.
3. Links in `< >` or `|| ||` → untouched.
4. Pochi's own replies (bot author) → ignored (no loops).
5. Bad or revoked token → one Telegram note to the boss, Telegram side keeps working.

---

### Task 1: Fixer table and link finding (`pochi/discord/fixers.py`)
**Files:** Create `pochi/discord/__init__.py`, `pochi/discord/fixers.py`; Test `tests/discord/test_fixers.py`
**Produces:** `find_links(text: str, limit=5) -> list[str]`; `site_of(url) -> str | None`;
`candidates(url) -> list[str]` (fixed URLs in order); `label(url) -> str` (shown text, no scheme, ≤ 80 chars);
`needs_opening(url) -> bool` (short links); `FIXERS: dict[str, tuple[str, ...]]`.
- [ ] Tests: links in `< >` and `|| ||` skipped; duplicates collapsed; limit 5; x.com/twitter.com/mobile →
  `https://fixupx.com/<path>` first; tiktok `www.` and video path kept; reddit `old.`/`www.` → rxddit;
  YouTube and unknown sites → `[]`; query strings dropped except none needed; `label` strips `https://www.`.
- [ ] Implement; run; commit `🔗 Discord: which links to fix`.

### Task 2: The tester and fixer health (`pochi/discord/probe.py`)
**Produces:** `async works(http, url, *, check) -> bool`; `class Health(fail_limit=3, rest_s=1800, clock)`
with `skip(host) -> bool`, `ok(host)`, `failed(host)`; `async first_working(http, url, health, check) -> str | None`.
- [ ] Tests (fake http): og:video / twitter:player / og:image pass; 200 without tags fails; exception fails;
  Discordbot UA sent; timeout ≤ 3 s, max_bytes 64 KB; private address (check raises) fails without fetching;
  3 failures → skipped, back after 30 min; first_working tries the next fixer and returns None if none.
- [ ] Implement; run; commit `🧪 Discord: test a fix before posting it`.

### Task 3: The watcher (`pochi/discord/watcher.py`)
**Produces:** `class Watcher(http, health, check)` with `async fixes(text) -> list[tuple[str, str]]`
(label, fixed URL) and `reply_text(fixes) -> str` (`[label](fixed)` lines); short links opened via
`http.final_url` (checked) before `candidates`; `class Replies(max=1000)` remembering original → reply id.
- [ ] Tests: two links, one fixable → one pair; short TikTok link opened then fixed; nothing fixable → [];
  reply_text format; Replies forgets the oldest past 1,000.
- [ ] Implement; run; commit `👀 Discord: the silent watcher`.

### Task 4: Token store and `/discord` (`pochi/discord/token.py`, `routes_admin.py`)
**Produces:** `class DiscordToken(path)` with `get() -> str | None`, `save(token)`, `forget()`;
`parse_token(text) -> str | None`.
- [ ] Tests: saved file is chmod 600 JSON; forget deletes it; parse_token from `/discord token X`.
- [ ] `/discord` handler (boss only), mirroring `/seedr`: delete the message first, redact, save, start;
  status + 🔌 Disconnect; add to boss commands list and help; README/ROADMAP/guide lines.
- [ ] Commit `🎮 Discord: connect with /discord`.

### Task 5: Glue (`pochi/discord/client.py`, `app.py`, requirements)
**Produces:** `class DiscordFront(token_store, watcher, notify)` with `async start()`, `async stop()`.
- [ ] `requirements.txt`: `discord.py>=2.4`. on_message: ignore bots/DMs → `watcher.fixes` → reply
  (allowed mentions none) → `message.edit(suppress=True)` (ignore Forbidden) → remember; on_raw_message_delete
  → delete our reply. Log `Discord: fixed N <site> link(s)`. Login failure → notify boss once.
- [ ] `app.amain`: create and start when a token exists; `/discord` starts/stops it via AppState.
- [ ] Glue import test (skipped where discord.py isn't installed); full suite; push; CI green.
