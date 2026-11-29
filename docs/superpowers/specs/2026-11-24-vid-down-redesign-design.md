# vid-down v2 — Redesign

*Design doc · 2026-11-24 · status: draft for approval*

> **Amendment 2026-11-28 (owner decision):** no local Bot API server. The bot uses Telegram's regular
> cloud Bot API: files up to **50 MB** are sent, anything larger is refused with a clear message (no
> compress-to-fit), and `/trim` / `/convert` accept videos up to **20 MB**. yt-dlp skips downloads whose
> size is known to exceed 50 MB. The tmpfs is 1 GB. `api_id`/`api_hash`, the `telegram-bot-api` service
> and the `logOut` cutover step are gone. Where §3, §5, §6, §10, §11 and §15 say "local Bot API server"
> or "2 GB", read this amendment instead.
>
> **Amendment 2026-11-28 (later, owner decision):** over-50 MB videos are no longer refused outright.
> yt-dlp first selects the best format whose (approximate) size fits 50 MB. If none fits, or the source
> only has one file, the video is compressed with libx264 to a bitrate computed from its duration
> (scaled down to 1080/720/480/360p as needed, one retry if it overshoots). Below 150 kbps of video it
> is refused as too long. Downloads are capped at 1 GB. The tmpfs grows to 2 GB to hold a 1 GB download
> plus its output.
>
> **Amendment 2026-11-29 (owner decision):** v1's remux rules are restored for WhatsApp compatibility.
> Audio is re-encoded to AAC 128k stereo when it isn't AAC, isn't 2 channels, is over 128 kbps, or has
> an unknown bitrate. Mono is copied to both sides. Stereo with sound on only one side (one channel
> under -60 dB while the other is 30 dB louder, measured over the first 5 minutes) has the loud side
> copied to both. Real stereo is kept (unlike v1, which mixed all stereo down). H.264 that isn't 8-bit
> 4:2:0 is re-encoded. This applies to downloads, /trim, /convert and compression.
>
> **Amendment 2026-11-29 (owner decision): no links are kept.** Finished jobs are deleted from `jobs`
> (a link lives only while its job is queued or running). The cache key is the SHA-256 of the
> normalized link. Links in error records and in every log line are cut to the site
> (`https://host/…`). Older databases are cleaned the same way on open.

## 1. Intent

vid-down is a personal Telegram bot that downloads videos and images from social-media links and sends them back into the chat so they're easy to keep and share. The current version works but is clunky, hangs or times out with no explanation, and keeps getting the owner's Instagram account flagged.

v2 is a rebuild, not a patch. It will run unattended on a **Raspberry Pi 5 (8 GB)** and serve **the owner plus up to 3 friends**. Success means:

- every link either arrives or fails with a clear, human reason — no silent hangs;
- the bot keeps answering messages while a download runs;
- Instagram stops flagging the account;
- adding or fixing a site touches **one file**.

## 2. Goals, non-goals, anti-goals

**Goals**
- Download from: YouTube, Instagram (posts, reels, stories), X/Twitter, TikTok, Reddit, Facebook, Erome, 4chan (`i.4cdn.org` media), Twitch **clips**, plus a generic yt-dlp fallback for unknown sites.
- `/trim` and `/convert` working on videos the users send, including files over 20 MB.
- One job at a time through a persistent queue; users see their position.
- Instagram usage that looks like one quiet, consistent user.
- Self-maintaining Instagram/X cookies, with a phone-friendly way to replace them when they expire.

**Non-goals (removed from v2)**
- Live-stream recording: Chaturbate, MFC, SOOP, Twitch live/VOD. *(Owner decision.)*
- `/catbox` uploads. *(Owner decision.)*
- Instaloader (already replaced by gallery-dl; the OLD file and `tools/instaloader.py` go).
- Scaling beyond a handful of users, web dashboard, multi-machine setup.

**Anti-goals — v2 has failed if any of these happen, even if downloads "work"**
- The Instagram account gets flagged or checkpointed because of the bot's behaviour.
- The bot stops responding to messages because a download is running.
- A failure reaches the user as nothing, or as a raw Python error.
- The bot token, cookies or `.env` appear in logs, error records or the project folder that gets zipped/shared.

## 3. Constraints

- **Hardware:** Pi 5, 8 GB RAM, ARM64, Raspberry Pi OS 64-bit (Bookworm, Python 3.11). Boots from SD card. No SSD is assumed; overflow goes to the SD card and should be rare (§10).
- **No hardware H.264 encoder on the Pi 5.** All re-encoding is software and slow, so the design avoids re-encoding wherever possible.
- **Network:** home connection (residential IP — good for Instagram).
- **Telegram:** cloud Bot API limits are 50 MB upload / 20 MB download for bots; a **local Bot API server** lifts both to 2 GB. Requires an `api_id`/`api_hash` from my.telegram.org (owner gets these once).
- **Stack to keep:** Python, aiogram 3, yt-dlp, gallery-dl, ffmpeg (from apt, not the bundled Windows build).

## 4. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| A | Fix the current code in place (bugs, IG changes, delete live services) | ~1 day; structure stays clunky, fixes still touch 3–4 folders |
| **B** | **Rebuild around one pipeline in one process; sites as small plugins; every external tool run with a hard, killable timeout; state in SQLite; local Bot API server** | Bigger effort, reuses the good parts (gallery-dl settings, captions), removes root causes |
| C | B, split into a Telegram front-end process and a separate worker process | Bot survives worker crashes, but two services to run/debug on the Pi; B already gets most of the benefit because every heavy step is an isolated subprocess |

**Chosen: B** (owner picked it).

Cookie handling, also chosen by the owner from three options:
1. **Self-refreshing cookie file + expiry alert + `/cookies` upload — chosen.**
2. Firefox on the Pi as cookie source — needs a desktop session; refreshes only when Firefox is opened.
3. Automated username/password re-login — rejected: scripted logins are a top checkpoint trigger and 2FA/challenges can't be solved unattended.

## 5. Why v1 fails (what v2 must not repeat)

Found in the v1 code; each maps to a rule in the design.

| v1 problem | v2 rule |
|---|---|
| `the_librarian` and YouTube metadata run yt-dlp/gallery-dl/streamlink **synchronously on the event loop**, with no timeouts, up to 4 tools per link → whole bot freezes | All external work is an async subprocess with a timeout; metadata comes from the **same** tool run as the download |
| Every video >49 MB is re-encoded to fit the cloud upload limit; slow on a Pi → 900/1800 s timeouts | Local Bot API server (2 GB); prefer formats that need no re-encode |
| `@handle_errors()` on almost every function turns exceptions into `None` → confusing later crashes, silent failures | Typed errors propagate to one place in the pipeline that logs them and tells the user |
| `YTDLP.py`: URL only appended when **no** cookies → every cookie-using yt-dlp call fails | Engines build commands in one tested function |
| `MAX_CONCURRENT_TASKS` defaults to 5 | Exactly one worker |
| "Wizard" tries 4 tools in a row | Each source declares its engine and at most one fallback; Instagram has none |
| IG: random user agent per run, cookie-less `aiohttp` "warmups", in-memory cooldown, silent `[]` on block | See §8 |
| Sources return inconsistent shapes (paths vs `(path, caption)`) → `classify_files`/`the_messenger` crashes in error log | One `FetchResult` type for every source |
| `download_media` caps at 20 MB and logs the file URL **containing the bot token** | Local Bot API server; token redaction in logging |
| Stray `None`/`str` files, user data and binaries inside the source tree | Code, config, secrets and data live in separate places (§10) |

## 6. Architecture

```
Telegram ⇄ local Bot API server ⇄ bot layer (aiogram)
                                       │ enqueue
                                       ▼
                               SQLite job queue ──► single worker
                                                       │
            ┌──────────────── pipeline ────────────────┘
            ▼
   route(url) → Source ──► Engine (yt-dlp | gallery-dl | http) ──► scratch dir (RAM)
                                                                       │
                                     Processors (probe → remux/trim/convert)
                                                                       │
                                          Delivery (albums, captions) ─┘
                                                                       │
                                                  cleanup scratch dir (always)
```

### Package layout

```
vid_down/
  app.py               wiring + startup only; no logic
  config.py            typed settings loaded from env; no import-time side effects
  bot/
    access.py          allowlist of user IDs; admin = owner
    routes_links.py    any message containing a URL → enqueue
    routes_media.py    video/document with /trim or /convert (caption or reply) → enqueue
    routes_admin.py    /cookies, /status
    routes_basic.py    /start, /help
  core/
    models.py          Job, MediaItem, Metadata, FetchResult
    errors.py          user-facing error types (below)
    queue.py           SQLite-backed queue, one worker loop
    pipeline.py        runs one job end-to-end; the ONLY place errors become messages
    router.py          URL → Source (first match wins, generic last)
  sources/             one file per site (see §7)
  engines/
    runner.py          async subprocess with timeout; kills the whole process group
    ytdlp.py           build command, run, read info JSON
    gallerydl.py       build command, run, read metadata JSON
    http.py            plain file download (4chan media, direct links)
  processors/
    probe.py           ffprobe → codecs, duration, size
    telegram_ready.py  remux to MP4 + faststart; re-encode only if codecs unplayable
    trim.py            /trim
    convert.py         /convert
  delivery/
    telegram.py        group into albums of ≤10, captions, MarkdownV2 escaping, retries
  guards/
    instagram.py       pacing, daily budget, cooldown, session state (§8)
    cookies.py         cookie file validation, backup, swap
  storage/
    db.py              SQLite (WAL); tables below
  logging.py           journald-friendly logging with secret redaction
tests/
deploy/                systemd units, fstab line, update timer, README
```

### Core types (shape, not final code)

```python
@dataclass
class MediaItem:
    path: Path
    kind: Literal["video", "photo", "animation", "audio"]

@dataclass
class FetchResult:
    items: list[MediaItem]
    caption: str            # already formatted by the source
    source: str             # "instagram", "youtube", ...

class Source(Protocol):
    name: str
    def matches(self, url: str) -> bool: ...
    async def fetch(self, url: str, workdir: Path, ctx: JobContext) -> FetchResult: ...
```

### User-facing errors

`core/errors.py` defines a small hierarchy; each carries a message for the user:

- `Unsupported` — "I can't download from this link."
- `NotFound` — post deleted, private, or region-locked.
- `TooLarge` — over 2 GB after best effort.
- `TimedOut(stage)` — "The site took too long."
- `SiteCoolingDown(site, until)` — "Instagram is cooling down, try again in ~25 min."
- `SessionExpired(site)` — user sees "Instagram is paused"; admin gets the cookie prompt.
- `ToolFailed(tool, stderr_tail)` — anything else; the user gets a short message, the full stderr goes to the log.

Anything that is not one of these is a bug: it is logged with a traceback and the user gets "Something broke on my side (job ABC123)".

## 7. Sources

Each source file is ~20–60 lines: URL patterns, URL cleanup, engine choice + options, caption builder.

| Source | Engine | Fallback | Cookies | Notes |
|---|---|---|---|---|
| instagram | gallery-dl | **none** | IG file | Posts, reels, stories; `/share/` links resolved inside the IG guard |
| twitter (x.com, twitter.com) | gallery-dl | yt-dlp | X file | |
| youtube | yt-dlp | — | — | Clean URL to `v`/`t`; Shorts included |
| tiktok | yt-dlp | gallery-dl | — | |
| reddit | yt-dlp | gallery-dl | — | Galleries via gallery-dl |
| facebook | yt-dlp | — | — | Resolve `fb.watch`/share redirects |
| erome | gallery-dl | — | — | |
| chan | http | — | — | `i.4cdn.org` direct media |
| twitch_clips | yt-dlp | — | — | `clips.twitch.tv/...` and `twitch.tv/*/clip/...`; other Twitch URLs → `Unsupported` |
| generic | yt-dlp | — | — | Last in router; anything unknown |

**Metadata comes from the download run itself** (yt-dlp `--write-info-json`, gallery-dl `--write-metadata`). No separate metadata requests.

**yt-dlp format preference:** prefer H.264/AAC up to 1080p, so the file plays in Telegram without re-encoding (format sort along the lines of `-S vcodec:h264,res:1080,acodec:m4a`). Exact string is the builder's call.

## 8. Instagram safety

Instagram goes through `guards/instagram.py`, and nothing else in the code talks to instagram.com.

- **One identity.** A single user-agent string in config, set to match the browser the cookies were exported from. Never randomised.
- **No warmups**, no logged-out side requests. The only non-gallery-dl request allowed is the `/share/` link resolution (§9), and it goes through this guard.
- **Pacing.** At least a random 60–180 s between Instagram jobs, plus gallery-dl's own `--sleep-request` between API calls inside a job. The queue keeps other sites moving while Instagram waits: an Instagram job that isn't allowed to run yet is skipped over until it is, and the user is told the estimated wait.
- **Daily budget.** A configurable cap on Instagram jobs per rolling 24 h (default 40). Once it's hit: `SiteCoolingDown` until the window frees up.
- **Cache first.** Every delivered item is stored as normalized URL → Telegram `file_id`(s) + caption. A repeat link is re-sent from Telegram's servers without touching Instagram. Applies to all sites; matters most for Instagram.
- **Block detection → cooldown.** gallery-dl output containing 429 / "please wait a few minutes" / rate-limit signals → cooldown of 30–60 min, doubling on each repeat within 24 h (cap 12 h). The cooldown is stored in SQLite and survives restarts.
- **Session death.** `login_required` / `challenge_required` / checkpoint signals → state `needs_cookies`. Instagram pauses, the admin gets a Telegram message asking for a new cookie file, and users get `SessionExpired`. **No automatic retries and no login attempts, ever.**
- **No auto-retry** of failed Instagram jobs. The user can resend the link once the bot says Instagram is available again.
- **Recommendation to owner (not enforced):** use a secondary Instagram account for the cookie session.

## 9. Cookies

- Cookie files live outside the project: `~/.local/share/vid-down/secrets/{instagram,x}.cookies.txt`, mode 600.
- gallery-dl runs with `cookies-update: true`, so refreshed session cookies are written back to the file after each run and the session stays alive.
- `/cookies` (admin only): the admin sends a Netscape `cookies.txt` as a document, with or without a caption. The bot:
  1. checks the format and works out the site from the cookie domains;
  2. requires the key session cookie (`sessionid` for Instagram, `auth_token` for X);
  3. backs up the old file (`.bak`, keeps the last 3), swaps in the new one, and clears `needs_cookies`;
  4. replies with a confirmation and deletes the message that carried the file.

  No test request is made; the next real job confirms the session.
- If a cookie file is missing at startup, that site runs without cookies and the admin is told once.
- **X gets the same session handling as Instagram, but not the Instagram pacing:**
  - Auth failures from gallery-dl/yt-dlp (401/403 with auth wording, "login required") → `needs_cookies` for X. X jobs pause, the admin is prompted, and users get `SessionExpired`.
  - No fallback to cookie-less downloads while paused.
- **Expiry alerts:**
  - *After the fact:* the `needs_cookies` prompt above.
  - *In advance:* once a day, the bot reads the expiry dates of the session cookies in each file (no network request) and tells the admin if any expire within 7 days.
- **Instagram `/share/` links** are resolved by one GET to instagram.com, sent through the Instagram guard:
  - It uses the same pinned user agent and the cookie file.
  - It counts toward pacing (it is an Instagram request) but not toward the daily job budget.
  - The resolved URL goes into the cache key, so a repeat share link costs nothing.

## 10. Files, scratch space and size limits

**Where things live:**

| What | Where |
|---|---|
| Code | `~/vid-down/` (git repo; `.gitignore` covers secrets, data, caches) |
| Config | `~/.config/vid-down/vid-down.env` (token, api_id/hash, allowlist, admin ID, IG UA, limits) |
| Data | `~/.local/share/vid-down/` (SQLite DB, secrets) |
| Scratch | `/mnt/vid-down-ram` (tmpfs, 3 GB) → overflow dir from config: defaults to `~/.local/share/vid-down/overflow` on the SD card, or point it at an SSD if one is added |

**Job flow on disk:**
- Each job gets its own folder, deleted in a `finally` whether the job succeeds or fails. On startup, leftover job folders are wiped.
- Scratch choice: if the tool reports an expected size (yt-dlp `filesize`/`filesize_approx`) above the free RAM scratch minus a margin, use the overflow dir. If a RAM download fails because the disk is full, retry the job once on overflow. Non-Instagram only.
- A tmpfs is used because the queue runs one job at a time: 3 GB of the 8 GB is never more than one job's worth.
- **Sending files:** with the local Bot API server in `--local` mode, files are sent by local path, so there's no second upload copy.
- **Size limit:** anything over 2 GB after processing → `TooLarge`. The v1 "compress everything to fit 50 MB" logic is removed.

## 11. Processing

- **`telegram_ready`:** probe first. If the file is already H.264/AAC in MP4, only add `+faststart` (stream copy). If the codecs aren't H.264/AAC (VP9, AV1, HEVC, Opus), remux where Telegram can play them, otherwise re-encode with `libx264 -preset veryfast`. Re-encode is the rare path; its timeout scales with duration.
- **`/trim`:** the user sends a video with caption `/trim 0:10-0:45` (or replies `/trim 10-45` to a video). Accepts `ss`, `mm:ss`, `hh:mm:ss`, with or without spaces around the dash.
  - Default is a fast keyframe cut (`-ss` before `-i`, stream copy); it may start up to ~2 s early.
  - `/trim exact 0:10-0:45` re-encodes for a frame-accurate cut, with a warning that it's slower.
- **`/convert`:** the same two ways in (caption or reply). Any video → MP4 (H.264/AAC), sent as a playable video.
- `/trim` and `/convert` go through the same queue and pipeline as links: the input file is downloaded via the local Bot API (no 20 MB cap) and goes through the same errors, scratch space and delivery.

## 12. Queue and user experience

- SQLite `jobs` table: id, user, chat, message, kind (`link` / `trim` / `convert`), payload, status (`queued` → `running` → `done` / `failed`), timestamps, error.
- **One worker.** On restart, `running` jobs go back to `queued` once; a second interruption marks them `failed`.
- **Status messages.** On enqueue the bot replies "⏳ Queued — #2". That one message is edited as the job moves through queued → downloading → processing → sending, then deleted on success or replaced with the error message on failure. A visible chat action while working is fine.
- `/status`: queue length, the user's own jobs, Instagram state (ok / cooling down until hh:mm / needs cookies / budget used today). Admins also see uptime and versions.
- `/start` and `/help`: short usage text.
- **Private chats only.** The bot ignores group chats entirely (leaves if added). Each user talks to it one-on-one, and shares results onward themselves.
- **Access:** only allowlisted Telegram user IDs. Everyone else gets a single "This is a private bot" reply.
- A message with several URLs becomes one job per URL.
- **Albums:** multi-item posts are sent as albums of ≤10; the caption goes on the first item. Captions are escaped properly for MarkdownV2.

## 13. Storage

SQLite in WAL mode, one file. Tables:
- `jobs`
- `cache` (normalized URL → file_ids, caption, created)
- `site_state` (cooldown_until, strike count, needs_cookies, last request)
- `site_budget` (timestamps of Instagram jobs)
- `stats` (per user: requests, successes, failures, by site)
- `errors` (job id, stage, type, message, stderr tail, created; pruned after 14 days)

Old v1 JSON data (stats, error logs, feedback) is **not migrated**.

## 14. Reliability rules (apply everywhere)

1. Nothing blocking on the event loop: subprocesses go through `engines/runner.py`, any unavoidable sync library call goes through `asyncio.to_thread`, and both have timeouts.
2. Every subprocess has a timeout and is started in its own process group. On timeout, the whole group is killed, so ffmpeg children spawned by yt-dlp die too.
3. Default timeouts (configurable):
   - engine run: 10 min
   - probe: 30 s
   - remux: 5 min
   - re-encode: max(10 min, 3 × duration)
   - send: 10 min
   - whole job: 30 min
4. Transient Telegram send errors (timeouts, 5xx, flood-wait) are retried with backoff, up to 3 times; flood-wait honours `retry_after`.
5. Non-Instagram engine failures: one automatic retry after 10 s only if the error looks network-related. Otherwise use the declared fallback, if any, then fail.
6. Logging goes to stdout (journald via systemd) with a redaction filter for the bot token, api_hash and cookie values. Each job's ID appears on every log line for that job.

## 15. Deployment on the Pi

- **systemd units:** `telegram-bot-api.service` (local Bot API server, `--local`) and `vid-down.service` (`Restart=on-failure`, depends on the API server).
- **tmpfs:** one line in `/etc/fstab` for `/mnt/vid-down-ram` (`size=3G`).
- **Weekly update timer:** `pip install -U yt-dlp gallery-dl` in the venv, then restart. Sites break often and these tools fix them fast.
- **Install:** a short `deploy/README.md` with the steps: apt packages (ffmpeg, build deps), the Bot API server (an ARM64 build or Docker image — builder's call), venv, config file, enabling the services.
- **Development:** develop on Windows/any machine; nothing in the code is Windows-specific. Paths come from config.
- **Cutover:**
  - v2 is built and run on the **test bot's** token (the bot v1 currently runs as). The official bot keeps running separately and is untouched until the owner decides to switch.
  - The test bot is logged out of the cloud API once, when the local Bot API server is first set up (documented step).
  - Switching the official bot later means the same one-time logout, then swapping the token in the config.

## 16. Testing

- **Unit:** URL routing (a table of real URLs → expected source), URL cleanup, trim time parsing, cookie file validation, the Instagram guard as a state machine (pacing, budget, cooldown escalation, needs_cookies), queue recovery after restart, caption escaping.
- **Engine tests** with a fake runner: check that command building is right (the v1 cookies bug would be caught here), plus parsing of output files and metadata JSON.
- **Pipeline test** with a fake source and fake delivery: cleanup always happens, and errors map to the right user messages.
- **Manual smoke checklist** in `deploy/README.md`: one link per site, `/trim`, `/convert`, `/cookies`, a forced Instagram cooldown.

## 17. Left to the builder

Library picks (e.g. aiosqlite vs sync sqlite in a thread), exact yt-dlp/gallery-dl options, caption wording and emoji, exact table schemas, how the Bot API server is installed, test framework details, and tuning numbers within the ranges above.

## 18. Calls made in this design (owner should check)

- `/ping`, `/info`, `/about` folded into `/status` and `/help`. `/feedback` and `/support` dropped, since there are only 4 users.
- Fast keyframe trim by default, `/trim exact` for frame-accurate.
- The Instagram numbers: 60–180 s gap, 40 jobs per day, 30–60 min first cooldown, doubling.
- Repeated links are served from cache for everyone.
- No `/cookies` test request; the next real job checks the session.
- v1 data not migrated.
- The bot replies only to allowlisted users.
- X session death is handled like Instagram's (pause + prompt), without Instagram's pacing.
- A daily cookie-expiry check warns 7 days ahead.
- Instagram `/share/` links: one guarded GET, counted toward pacing but not the daily budget.
- No SSD assumed: overflow defaults to the SD card, set in config.
