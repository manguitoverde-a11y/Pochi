# Pochi 💕

> *kyaa~ i'm pochi! send me a link and i'll grab the video or photos for u ✨*

Pochi is a private Telegram bot that grabs videos, photos and sounds from social media and sends them straight back into the chat, ready to watch, save or forward. She lives on a Raspberry Pi 5 and talks like a soft anime e-girl (unless you'd rather she didn't).

---

## 🔗 Send a link, get the media

| | What Pochi brings back |
|---|---|
| **TikTok** | Videos, photo slideshows (with the song if you want it) |
| **Instagram** | Posts, reels, carousels and stories |
| **X** | Videos, GIFs and photos |
| **Reddit** | Videos, images and galleries, with the subreddit in the caption |
| **YouTube** | Videos and Shorts |
| **Facebook** | Videos and reels |
| **4chan** | Thread media, with the thread title |
| **Twitch** | Clips |
| **…and more** | Hundreds of other sites through yt-dlp and gallery-dl |

Albums arrive as albums, and every file gets a tidy two-line caption: who posted it, then what they said.

```
🎵 @mangofan
pov: your cat hears the fridge open

🟪 somebody • LIVE
late night chill <3
```

Every platform has its own emoji and layout, kept in one easy-to-edit list. Sites without their own style get 🛸 and their domain, until the boss gives them one with `/label`.

## 🎧 More than downloads

- **`/audio`**: just the sound of any video, as an MP3, from a link or a video you already have
- **`/live`**: record up to 3:30 of a live stream (Twitch, YouTube, TikTok and more) and get it as a video. Lives record in their own lane, so other links don't have to wait.
- **`/trim 0:10-0:45`**: cut the part you want, fast or frame-perfect
- **`/convert`**: turn any video into a normal MP4 that plays everywhere
- **📲 In any chat**: type `@` + Pochi's username and a link in any chat, even a group she isn't in. Pick *Send this video*, and a placeholder shows her progress, then turns into the video (instantly if she already has it). Only her friends can use it.
- **📢 Share button**: post anything you got straight to your Telegram channel with one tap (it tidies itself away after 30 seconds)

## 📏 Smart about big videos

Telegram bots can only send 50 MB. Pochi first looks for a smaller quality that fits, and only compresses the video as a last resort. While she works, a little progress bar keeps you posted, with a different line from her each time:

```
grabbing it rn hehe ✨
💗💗💗💗🤍🤍🤍🤍🤍🤍 42%
```

Pochi's status at the top of the chat changes with what she's doing: *typing…* while she checks a link, *recording video…* while downloading, *recording a video message…* during lives, *recording voice…* for `/audio`, and *choosing a sticker…* while she squishes a big video.

Every video is quietly re-packed to play smoothly on phones and in WhatsApp. Mono or one-sided audio gets fixed so it comes out of both ears, while real stereo is kept as it is.

🚀 **Big files** (one switch for the boss): Pochi runs her own little Telegram server on the Pi and sends up to **1.5 GB**. Short videos are still squeezed to about 40 MB so they play inside WhatsApp chats; long ones go as they are, and a 📱 *WhatsApp?* button explains how to share them there. Switching it on or off always asks first.

## 🎀 Two voices

Pochi talks like a sweet anime girl by default. Anyone who'd rather be served quietly can switch on 🎩 **Concierge** in `/settings`: calm, courteous and understated, like the night manager of a very good hotel.

| Moment | Pochi (default) | Concierge 🎩 |
|---|---|---|
| Downloading | one sec, pochi is on the case~ 💕 | ⬇️ One moment. I'm retrieving it now. |
| Squeezing a big video | it's sooo big… squishing it smol for u (っ˘ω˘ς) | 📦 A generous piece. I'm tailoring it to fit 50 MB; this may take a few minutes. |
| Post deleted | it's gone… deleted or private, sowwy (╥﹏╥) | I'm afraid there's nothing at that address. It was deleted, or it's private. |
| No link | send me a link pwease :3 | 🔗 Whenever you're ready, send me a link. |

## ⚙️ Your settings, your way

Simple switches (🟢 on, ⚪ off), with a one-line note above saying what each one does:

- 🎩 **Concierge**: calm, formal messages instead of Pochi's cute ones
- 🙈 **Spoiler blur**: photos and videos stay blurred until tapped
- 🎵 **TikTok slideshow music**: on or off
- 🧹 **Delete my link once it's delivered**: on by default
- 🎉 **Milestone parties**: a little celebration at your 10th, 50th, 100th… download

## 🔒 Private by design

- **Friends only.** Pochi only talks to people the boss lets in.
- **No history.** Links are never stored. Finished jobs are deleted, and links are scrubbed from the logs.
- **Clean file names.** Everything arrives as `POCHI6V0HNZ.mp4`, so nothing in the name points back to the post.
- **Safe links only.** Links to private or local networks are refused.

## 📊 Stats

`/info` shows a personal card: downloads, videos, images, total size and favorite sites. The boss can open anyone's card, and can carry over their numbers from the old bot.

## 👑 For the boss

- **🧠 Experimental AI**: one switch in Boss settings lets a small local model (no cloud) write fresh Pochi lines and chat back when friends say hi, in English or Spanish, in Pochi's voice or the Concierge's. Every line is checked against the same rules as the hand-written ones, chats always come first, and `pochi-logs` shows its speed and CPU with running averages. Switching it off frees its memory at once
- **🚀 Big files**: up to 1.5 GB through Pochi's own Telegram server, switched on and off from Boss settings (details above)
- **Plug and play**: one command installs Pochi on a fresh Pi (packages, service, logs, everything) and asks just two questions, showing each step as it goes. Running it again repairs and updates her, and she keeps her own settings clean
- **Backups**: every Sunday Pochi sends the boss a copy of her data (`/backup` any time). Sending it back restores everything with one tap, and the replaced data is kept as a safety copy
- **Fresh tools every night**: yt-dlp, gallery-dl and streamlink update themselves at 4:30 am, without a restart
- **`/update`**: Pochi pulls her newest version from GitHub, refreshes her download tools, restarts herself and says when she's back. If a download is running she finishes it first, tells anyone waiting in line, and picks their links back up after the restart
- **Easy invites**: add friends by sharing their contact, and Pochi greets them
- **Cookies**: refresh site logins by sending the file
- **Instagram on a leash**: pacing, a daily budget (adjustable from `/settings`) and automatic cool-downs keep the account safe. When Instagram needs a rest, links wait in line with a clock time (*"should arrive around 19:42"*) that stays up to date, while every other link keeps flowing.
- **Self-managed profile**: Pochi sets her own name, bio and command menus. Friends see their commands, and the boss sees the extra ones.
- **`/perf`**: how each site is doing, with average and slowest times, success rate, cache hits and new sites spotted
- **Weekly report**: every Sunday at 8 pm, Pochi's week in numbers, plus heads-ups about cookies, storage and the Pi's temperature (`/report` shows it any time)
- **Early warnings**: a message right away when a site fails three times in a row, plus a little party for every download milestone 🎉
- **A console you can read**:

```
21:54:05  INFO   6V0HNZ  ==> New job: TikTok link from Ana
21:54:17  INFO   6V0HNZ  Uploading 1 file (3.2 MB) to Telegram...
21:54:19  INFO   6V0HNZ  <== Done in 14 s
```

## 🧰 Under the hood

- **Language:** Python 3.11+ with aiogram 3
- **Downloads:** yt-dlp and gallery-dl, plus streamlink for live streams
- **Video and audio:** ffmpeg
- **Storage:** SQLite
- **Speed:** works in a RAM disk, so the SD card is spared. Repeat links are re-sent instantly from Telegram's own copy.
- **Tests:** 802 automated tests, run on GitHub for every change (Python 3.11 and 3.13)

## 💕 Made by

**Mango** ([manguitoverde-a11y](https://github.com/manguitoverde-a11y)) came up with Pochi: her look, her personality and every feature. Mango tests everything on the real Pi with real friends.

Code written together with Claude.
