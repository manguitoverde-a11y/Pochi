# Pochi's roadmap 🗺️

Two promises guide every decision:

1. **Privacy first.** Friends' links, names and habits, and every token, key and password, stay private: out of this repository, out of the logs, out of the backups.
2. **Reliable, always.** A download is never lost to a restart, an update or a power cut, and a long job never blocks a short one.

This page records what has been built, what has been fixed along the way, and what comes next.

---

## ✅ Built

### Downloading
- Links from TikTok, Instagram, X, Reddit, YouTube, Facebook, Twitch, Kick, 4chan and hundreds more, with her own page reader for unknown sites.
- Albums as albums, tidy two-line captions, neutral file names (`POCHI6V0HNZ.mp4`).
- Instant re-sends of anything already fetched, from Telegram's own copy.
- `/audio`, `/trim` (fast or frame-exact), `/convert`, and 🎧 *Just the audio* under each video.
- `/live` recordings: 3:30, or 45 minutes with Big files; copied rather than re-encoded, and split into parts past 2 GB.
- `/live` tries three recorders in turn: streamlink, then yt-dlp, then a scan of the page for the stream (V1's trick) *(experimental)*. Cam-site links point to `/live`.
- 🚀 Big files: files up to 2 GB through Telegram's own server, built on the Pi.
- 🧠🇪🇸 Her AI writes in Spanish too, with the same voice rules as her saved Spanish lines and a Spanish spelling check (hunspell).
- ⚖️ The judge: a line that passes the checks is read once more by the model (does it mean what it should, does it make sense, is it her voice); only three yeses keep it. In /aitest one judge reads every model's lines. Off by default since small models judged badly; /aijudge turns it on.
- 💬 /phrases: the boss picks which of her lines she uses, message by message (at least 3 stay on). Lines come from a shuffled deck, so none repeats until all were used.
- 🧪 /aitest picks its own language; the AI waits 5 quiet minutes, and a restart doesn't start the wait over. Her AI is off in Spanish (saved lines only).
- 💾 RAM guard for the AI: a model may use at most half the Pi's memory and 1.5 GB always stays free for Pochi; a model that doesn't fit is skipped with a reason (in /aitest, daily writing and when turning on), `/aimodel` flags models too big for the Pi, Ollama gets a small context window, keeps one model loaded and, if memory still runs out, is stopped before Pochi.
- 🧪 Model bake-off: several models stay on the Pi (`/aimodel` to use or delete each, with a space check), `/aitest` has each one write the same lines in English and Spanish, showing what passed, what was thrown away and why, and how fast. ⭐ keeps any usable line in her saved lines for good.
- 🎁 Pochi Wrapped: on Dec 25 every friend gets a picture card of their year with her (downloads, favourite sites, days together, best streak), with a 🙈 button to skip it next year. `/wrapped` shows the boss's card any day.
- 🎮 Discord: moved to her own home, [Pochi-Discord](https://github.com/manguitoverde-a11y/Pochi-Discord), with her giveaways, corner, moderation, guards and live alerts.
- 📲 Inline mode: Pochi in any chat with `@` and a link.

### Torrents and subtitles
- 🏴‍☠️ Torrents through Seedr, never through the home connection: a file picker, one torrent at a time, the boss first, up to three per friend, and automatic clean-up.
- Archives (zip, rar, 7z) unpacked automatically.
- HEVC and H.264 kept as they are: torrents arrive in seconds instead of an hour.
- 💬 Subtitles found inside the video, inside the torrent, or on OpenSubtitles by the video's fingerprint; sent as a file or burned in, in each person's language.

### Personality
- Two voices: Pochi, a playful and flirty online friend, and the 🎩 Concierge.
- 🌐 English or Spanish for everyone, chosen by the boss; Spanish Pochi *de tú*, the Concierge *de usted*.
- 🗂️ `/settings` as three vibes (Clean, Collector, Private), or one question at a time.
- Moments: Costa Rican holidays, coming back after a while, streaks, the site, the time of day, repeated links, rare lines, and a blush when thanked.
- Names: each person's own, or its *tico* cute version (saul → saulito), with a switch to turn it off.
- 🧠 Optional AI phrases, written on the Pi and checked line by line: her style, her emoji, English only, nothing crude.

### Looking after her
- `/update`, weekly backups and reports, site health (`/perf`), early warnings for failing sites and expiring cookies.
- `/settings` and `/help` as small menus by topic; a short `/` menu.
- Three lanes (main, live, slow), a RAM disk for everyday work and the SD card for long jobs.
- One rule for every button: it stays, or it leaves on a saved timer. Each button works once.
- More than 1,200 automated tests on every change, on two Python versions.

---

## 🔧 Fixed along the way

| What happened | What was done |
|---|---|
| Seedr's old sign-in stopped working | Moved to Seedr's current API with a personal token |
| Burning subtitles failed after 5 minutes | Slow jobs got a 4-hour limit; burns got their own floor |
| A torrent's video conversion held up everyone's links | Torrents moved to their own low-priority lane, and stopped converting HEVC at all |
| A movie and its burned copy filled the RAM disk | Torrents and burns now work on the SD card |
| `/update` paused everyone for 30 minutes while a burn ran | Everyday links now keep flowing; the update waits only for the long job |
| A burn's status message vanished mid-job | Status messages from buttons are kept, and a missing one no longer causes errors |
| Buttons stayed forever after a restart | Button timers are saved in the database |
| A double tap searched subtitles, posted or converted twice | Every button is claimed once |
| A restored backup tried to start a server the new Pi didn't have | Pochi notices, falls back to normal mode, and explains how to switch back |
| The AI once wrote in Chinese | A language check, a clearer instruction, and an English-first model |
| Seedr refused torrents even when only a few files were picked | Pochi checks the whole torrent's size first, because Seedr always takes all of it |
| Moment lines disappeared the second a download started | They stay on top of the status for the whole job |
| Live captions showed the display name instead of the channel | The channel name from the link comes first |
| Torrent names appeared in the logs | Replaced with a short code such as `#a1b2c3` |

---

## 🔜 Next

### Up first
- [ ] 💬 **/subs with buttons** (boss approved, Jan 2027; to build later). Reply `/subs` to a video and she asks
  **📜 sacar los que trae** (pull out the subtitles inside, in the person's language, as a .srt, via `inner_subs`)
  or **🔥 quemar un archivo** (she waits 10 min for their next .srt, then burns it). Replying with a .srt already
  attached asks **📎 como archivo** / **🔥 quemarlos** instead of reading the subtitle-style setting, and that
  setting goes away (option A).
  Third button: **🌐 traducir y quemar**: the English subtitles inside the movie (or the .srt they send) are
  translated to the person's language with the official DeepL API (it takes .srt files directly; free plan),
  then burned in. Needs the boss's free DeepL key, sent once like the other secrets (never logged). Not the
  subtitlestranslator.com website: no API, so automating it would break with any change to the page.
  The free key is a **one-time 1 million characters** (no monthly refill): send DeepL only the spoken words, never
  the timing lines, and show the boss how many characters are left before each translation (~10–15 movies).
- [ ] 🦝 **Code names in the logs.** An option to show a funny, fixed code name (adjective + animal: "Special Raccoon", "Sleepy Axolotl") instead of a friend's name in `pochi-logs`. Always the same name per friend; only the boss can see who's who (a boss-only list). Plain ASCII in the log.
- [ ] 🧹 **Retire `vid_down`.** Remove the old start-up shim now that every Pi runs the new service.
- [ ] 📝 **Releases with notes.** Tagged versions, and `/update` showing what's new before it restarts.
- [ ] 🔊 **Audio track choice.** Keep the dub in your language when a video carries several, and say which languages were inside when yours isn't.

### Privacy
- [ ] **`/forgetme`.** Anyone can erase their own statistics, streak, settings and name from Pochi, with one confirmation.
- [ ] **Encrypted backups.** Backups carry friends' names and numbers; protect them with a passphrase only the boss knows.
- [ ] **Retention limits.** Statistics older than a chosen period are summarised and the details discarded.
- [ ] **A privacy check in the tests.** A test that scans every log message for links, IDs and names, so nothing new can leak by accident.

### Reliability
- [ ] **A watchdog.** systemd restarts Pochi if she ever stops answering, not only if she crashes.
- [ ] **Storage guard.** A warning, and new torrents paused, when the SD card runs low.
- [ ] **Fair queue.** A per-friend limit for everyday links, as torrents already have.
- [ ] **A sample-video test matrix.** Real clips in every codec and container, checked on GitHub.

### Features
- [ ] **Debrid services.** Optional Real-Debrid or TorBox support: true file selection and instant cached torrents, as an alternative to Seedr.
- [ ] **Twitch clip names.** The channel name from the link, as live recordings already do.
- [ ] **Watch a streamer.** "Record when they go live", for a chosen channel and length.

---

## 💡 Ideas

Not planned yet, but worth considering:

- **Length reactions.** *"a two-hour video?? we're basically moving in together"*.
- **A friendly status page.** A small page on the home network showing the queue and the Pi's health, never the content.
- **More holidays.** Days that matter to each friend, added by the boss.

---

*Have an idea? Open an issue. Pochi grows one careful feature at a time.*
