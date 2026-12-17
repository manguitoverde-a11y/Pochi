# Pochi 💕

> *kyaa~ i'm pochi! send me a link and i'll grab the video or photos for u ✨*

**Pochi is a private Telegram bot for you and your friends.** Send her a link from TikTok, Instagram, X, Reddit, YouTube and hundreds of other sites, and she sends back the video, photos or sound, ready to watch, save or forward. She runs on a Raspberry Pi at home, not in anyone's cloud, and she only talks to people you let in.

---

## ✨ At a glance

| You do this | Pochi does this |
|---|---|
| Send a link | Sends back the video, photos or album, with a short caption |
| Send `/audio` + a link | Sends back just the sound, as an MP3 |
| Send `/live` + a stream link | Records up to 3:30 of the live stream and sends it as a video |
| Send a video with `/trim 0:10-0:45` | Cuts out that part |
| Type `@` + her name and a link in **any** chat | Posts the video right there, even in a group she isn't in |
| Open `/settings` | Lets you choose blur (never, always or per video), music, tidy-up and how she talks |

## 🚀 How to use her (for friends)

1. **Ask the boss to let you in.** Pochi is private: she ignores people who aren't on her list.
2. **Open her chat and send a link.** That's all. A little progress bar shows how she's doing:
   ```
   grabbing it rn hehe ✨
   💗💗💗💗🤍🤍🤍🤍🤍🤍 42%
   ```
3. **Get your video.** It arrives in the chat. Her messages and your link tidy themselves away after a minute, so the chat stays a clean wall of your downloads.

Stuck? Send `/help`, or just ask her ("how do I blur?", "¿cómo recorto un video?"). She answers questions about herself from written answers, so they're always right, and says so honestly when she doesn't know.

## 🔗 What she can grab

| Site | What comes back |
|---|---|
| **TikTok** | Videos and photo slideshows (with the song, if you want it) |
| **Instagram** | Posts, reels, carousels and stories |
| **X** | Videos, GIFs and photos |
| **Reddit** | Videos, images and galleries |
| **YouTube** | Videos and Shorts |
| **Facebook** | Videos and reels |
| **Twitch** | Clips, and live streams with `/live` |
| **4chan** | Thread media |
| **…and more** | Hundreds of other sites |

Albums arrive as albums. Every file gets a tidy two-line caption: who posted it, then what they said.

```
🎵 @someone
pov: your cat hears the fridge open
```

## 🧾 Commands

| Command | What it does | Example |
|---|---|---|
| *(just a link)* | Download it | `https://vm.tiktok.com/…` |
| `/audio` | Only the sound, as an MP3 (a link, or put it on a video) | `/audio https://youtu.be/…` |
| `/live` | Record a live stream, up to 3:30 (add a time for less) | `/live https://twitch.tv/… 1:00` |
| `/livestop` | Stop a recording early and send what's there (or tap ⏹) | `/livestop` |
| `/trim` | Cut a video you send or reply to (fast) | `/trim 0:10-0:45` |
| `/trim exact` | Frame-perfect cut (slower) | `/trim exact 0:10-0:45` |
| 🎧 button | Under every downloaded video for a minute: **Just the audio** sends the MP3 of that video, with its caption | tap it |
| `/convert` | Turn a video into a normal MP4 that plays everywhere | `/convert` |
| `/subs` | Burn subtitles into a video so they show everywhere (Telegram's player ignores subtitle tracks). Send the `.srt` file as a reply to the video with `/subs` as its caption. Slow: about as long as the video | `/subs`, `/subs +2` (later), `/subs -1` (earlier) |
| `/settings` | Your switches (see below) | |
| `/info` | Your stats: downloads, sizes, favorite sites | |
| `/status` | What's in the queue | |
| `/help` | A small menu by topic: 🔗 Links · ✂️ Edit videos · 💬 Subtitles · 🏴‍☠️ Torrents · 🎀 Your stuff (and 👑 Boss for you). Tap one, read just that, ‹ Back | |

The "/" menu in Telegram only lists the everyday ones. Everything else (like `/livestop`, or the boss's `/perf`, `/label`, `/pfp`, `/channel`) still works when typed, and is in `/help`.

**Editing tip:** `/trim`, `/convert` and `/audio` work three ways. Put the command in the video's caption, reply to the video with it, or forward the video with the command as your comment.

## 📲 Use her in any chat

In **any** Telegram chat, including a group chat she isn't in, type `@` + Pochi's username, a space, and a link. Two choices pop up:

- **🎬 Send this video**: posts a message that shows her progress, then turns into the video. If she already has it, it posts instantly.
- **🎧 Just the sound**: the same, but only the MP3.

You also get a copy in your own Pochi chat. Only Pochi's friends can do this; anyone else sees "🔒 Pochi is private" and nothing gets posted.

## ⚙️ Your settings

Open `/settings` and pick a topic: **📥 Downloads** (TikTok music, delete my link, spoiler blur), **💬 Subtitles** (language, file or burned in), **🎀 Pochi** (Concierge, milestones), and **👑 Boss** for you. Each page shows only its own switches, 🟢 on or ⚪ off, with ‹ Back. Every tap shows a small pop-up saying what changed and what it means:

| Switch | What it does | Starts |
|---|---|---|
| 🎩 **Concierge** | Calm, formal messages instead of Pochi's cute ones | ⚪ off |
| 🌫️ **Spoiler blur** | Three choices: ⚪ never, 🟢 always (blurred until tapped), or 🕵️‍♀️ **per video**: each download comes with a 🕵️‍♀️ Blur button for a minute, so you decide one by one | ⚪ never |
| 🎵 **TikTok music** | Adds the song to TikTok photo slideshows | ⚪ off |
| 🧹 **Delete my link** | Removes your link once the video arrives | 🟢 on |
| 🎉 **Milestones** | A little party at your 10th, 50th, 100th… download | 🟢 on |

## 🎀 Two voices

Pochi talks like a sweet anime girl. If that's not your style, switch on 🎩 **Concierge** and she speaks like the calm night manager of a very good hotel.

| Moment | Pochi 🌸 | Concierge 🎩 |
|---|---|---|
| Downloading | one sec, pochi is on the case~ 💕 | ⬇️ One moment. I'm retrieving it now. |
| A big video | it's sooo big… squishing it smol for u (っ˘ω˘ς) | 📦 A generous piece. I'm tailoring it to fit 50 MB. |
| Post deleted | it's gone… deleted or private, sowwy (╥﹏╥) | I'm afraid there's nothing at that address. |
| No link | send me a link pwease :3 | 🔗 Whenever you're ready, send me a link. |

## 📏 Big videos

Telegram lets bots send up to **50 MB**. Pochi first picks a quality that fits, and only squeezes (compresses) a video when she has to. Squeezing can take a few minutes; the progress bar shows how far along she is. Every video is also re-packed so it plays smoothly on any phone and in WhatsApp.

Want bigger files? That's 🚀 **Big files**, one of the optional features below.

## 🧩 Optional features

Pochi works fine without any of these. The boss can turn them on when wanted:

| Feature | What it adds | Default | How to turn it on | Worth knowing |
|---|---|---|---|---|
| 🚀 **Big files** | Sends and receives up to **1.8 GB** instead of 50 MB. Short videos are still squeezed so they play in WhatsApp; long ones go as they are, with a 📱 *WhatsApp?* button that explains how to share them | Off | 👑 Boss settings → 🚀 Big files. Needs two numbers from my.telegram.org (she shows the steps) | First setup takes 30–60 min. Turning it off can mean a 10-minute pause (Telegram's rule). Both switches ask first |
| 🧠 **AI (experimental)** | A small AI on the Pi (no cloud) writes a fresh batch of lines for Pochi once a day, the first time she's idle (it stops the moment a link arrives), and she mixes them in all day | Off | 👑 Boss settings → 🧠 AI | Uses about 1 GB of RAM and some CPU only while writing the daily batch, then the model sleeps Switching it off frees it at once |
| 📲 **Use her in any chat** | The `@` + name + link trick above | Off | In @BotFather: `/setinline`, then `/setinlinefeedback` → 100% | One-time setup |
| 📢 **Share to a channel** | A 📢 Share button under each download that posts it to your Telegram channel (it hides itself after 30 seconds) | Off | Add Pochi to your channel as an admin, then `/channel` | The boss decides if only they can share, or everyone |
| 💬 **Find subtitles** | A button under torrent movies and episodes: finds subtitles on OpenSubtitles in each person's language (/settings → 💬 Subtitles: EN, ES or PT), burned in or as a file (/settings → 💬 Style). Subtitles already inside a torrent in your language come ticked in the picker, each with its episode | Off | `/opensubs` shows how: a free API key (5 a day), plus your free account for 20 a day | Matches the exact video by its fingerprint first, then by name |
| 🏴‍☠️ **Torrents** (boss only, or everyone: 👑 Boss settings → 🏴‍☠️ Torrents). When the torrent's file list can be found (public caches, read by the torrent's ID: no contact with the swarm), you pick the files **before** Seedr downloads, and only those are asked for. Torrents wait in a line and go to Seedr strictly one by one (the next only once the last one's files are down and deleted from Seedr); the boss goes first, friends can have up to 3 in line. Zips (and rar/7z with 7-Zip) are unpacked and the videos inside sent | Send a magnet link; the torrent runs on [Seedr](https://www.seedr.cc)'s servers, then Pochi shows its files (videos ticked) so you pick what to send, brings them here in their own line (friends' links never wait) and deletes it from Seedr. Your home connection is never in the torrent | Off | `/seedr` shows how: make a token on Seedr's site, then send `/seedr token …` once (Pochi deletes that message; no password needed) | Seedr's free plan: 2 GB, one torrent at a time. Every step shows in `pochi-logs` |
| 🍪 **Logged-in sites** | Downloads that need an account (Instagram stories, private-ish posts, some X and Reddit media) | Off | Send Pochi the site's cookies file with `/cookies`, then tap which browser it came from (she then looks like that browser, always the current version) | Instagram is paced and limited per day to keep the account safe |

## 🔒 Private by design

- **Friends only.** Pochi only answers people the boss lets in.
- **No history.** Links are never stored. Finished jobs are deleted and links are scrubbed from the logs.
- **Clean file names.** Files arrive as `POCHI6V0HNZ.mp4`, so nothing points back to the post.
- **Safe links only.** Links to private or home networks are refused.
- **Runs at home.** Everything happens on the Pi, including the optional AI.

## 👑 For the boss

- **Invite friends** by sharing their contact with Pochi (`/users`, `/adduser`, `/removeuser`).
- **`/update`** gets her newest version. If someone's video is downloading, she finishes it first, tells anyone waiting in line, then updates and carries on.
- **Backups** every Sunday (or `/backup` any time). Send the file back to restore everything with one tap.
- **Reports:** `/report` for the week in numbers (plus heads-ups about cookies, storage and the Pi's temperature), and `/perf` for how each site is doing.
- **Early warnings** when a site keeps failing, and when a cookie is about to expire.
- **🖼️ `/pfp`** changes her profile picture: send a video and she turns its first 5 seconds into a seamless 10-second loop (forward, then backward), cropped to a square. A photo works too.
- **Her download tools update themselves** every night, without a restart.
- **A readable console:** `pochi-logs` on the Pi.

```
21:54:05  INFO   6V0HNZ  ==> New job: TikTok link from Ana
21:54:17  INFO   6V0HNZ  Uploading 1 file (3.2 MB) to Telegram...
21:54:19  INFO   6V0HNZ  <== Done in 14 s
```

## 🛠️ Set up your own Pochi

You need a Raspberry Pi (a Pi 5 is ideal) and a bot token from @BotFather. On the Pi, run one command:

```
curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi/main/install.sh | bash
```

It asks for your bot token and your Telegram ID, offers the optional extras, and does everything else, showing each step as it goes. Run it again any time to repair or update her. All the details are in [deploy/README.md](deploy/README.md).

## 🧰 Under the hood

- **Language:** Python 3.11+ with aiogram 3
- **Downloads:** yt-dlp and gallery-dl, plus streamlink for live streams. For unknown sites, if both give up, Pochi reads the page herself and grabs any video link in it (m3u8 streams, mp4…), like V1 did
- **Video and audio:** ffmpeg
- **Storage:** SQLite
- **Speed:** works in a RAM disk to spare the SD card; repeat links are re-sent instantly from Telegram's own copy
- **Buttons:** one rule for every button under a download, in `pochi/bot/buttons.py`: it either **stays** (📱 WhatsApp?, 💬 Find subtitles) or **goes after a while** (📢 Share 30 s, 🎧 and 🕵️‍♀️ a minute). The timers are saved, so a restart or /update never leaves one behind. New features add their buttons there; a test fails if anything sets buttons on its own
- **Tests:** 1,000+ automated tests, run on GitHub for every change (Python 3.11 and 3.13)

## 💕 Made by

**Mango** ([manguitoverde-a11y](https://github.com/manguitoverde-a11y)) came up with Pochi: her look, her personality and every feature. Mango tests everything on the real Pi with real friends.

Code written together with Claude.
