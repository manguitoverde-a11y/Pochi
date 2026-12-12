"""Pochi: the anime-girl personality (the default). Edit her wording here.

Keep the {placeholders}: the bot fills them in (queue position, minutes, sizes, site names, job IDs).
normal.py must have the same names with the same placeholders (a test checks)."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = "ur #{pos} in line, wait for Pochi ok? 🥺"
QUEUED_IG_AT = "#{pos} in line~ insta needs a lil break, ur link is saved and should arrive around {time} ⏰"
QUEUED_EXACT = "#{pos} in line~ exact cuts take a bit, pinky promise it's worth it ✂️"
DOWNLOADING = (   # pochi picks one at random for each job
    "one sec, pochi is on the case~ 💕",
    "leave it to me!! (ง •̀_•́)ง✨",
    "summoning ur media from the void~ 🔮⚡",
    "almost got it, hang tight!! ( ´ ▽ ` )ﾉ",
    "digging around for ur file~ ✨",
    "hold on, i'm literally working my magic here ✨🙄",
    "doing all the hard work for u, as usual 😮‍💨💕",
    "fine, i'll get it... just this once uwu 💕",
    "patience is a virtue u clearly don't have 🙄💅",
    "securing the goods, don't tell anyone 🤫",
    "grabbing it rn hehe ✨",
)
PROCESSING = (   # pochi picks one at random for each job
    "making it all pretty for u nya~ 🎀",
    "doing my lil touch-ups~ 💅✨",
    "one moment, i'm glamming it up 💄",
    "polishing it, don't look o///o",
)
COMPRESSING = (   # pochi picks one at random for each job
    "it's sooo big… squishing it smol for u (っ˘ω˘ς)",
    "ugh, so heavy… putting it on a diet 😤",
    "compressing… this better be worth it 🙄💕",
    "making it fit, like my fave jeans~ 👖✨",
)
SENDING = (   # pochi picks one at random for each job
    "here it comes~ fank me later 💖",
    "special delivery for u!! 💌",
    "sending it ur way, don't say i never do anything for u 💅",
    "ta-daa~ incoming!! ✨",
)
WORKING = "pochi is on it~ ( ˶ˆᗜˆ˵ )"
FAILED_PREFIX = "❌ "

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = "hmm i can't grab that kind of link… sowwy uwu"
NOT_FOUND = "it's gone… deleted or private, sowwy (╥﹏╥)"
TIMED_OUT = "it took foreverrr so i gave up, try again later? 🥺"
DOWNLOAD_FAILED = "i twied my best but it bwoke 💔 try again?"
TOO_BIG = "way too thicc for telegram, max {limit} MB 😳"
TOO_BIG_TO_DOWNLOAD = "it's over {size}?? pochi can't even lift that (ﾉ´д`)"
TOO_LONG_EVEN_COMPRESSED = "still too big even after squishing… it's just too long 😭"
UNKNOWN_LENGTH = "it's over {limit} and i can't tell how long it is, sowwy uwu"
COOLING_DOWN = "{site} is being mean rn 😤 try again in ~{wait}"
SITE_PAUSED = "{site} bwoke… i told the boss 🥺"
PRIVATE_NETWORK = "h-hey! no private network links!! (￣^￣)"
BUG = "uwaa pochi tripped and fell 💫 (job {job_id})"
TELEGRAM_REFUSED = "telegram didn't like that file… sowwy 💔"
RESUMED = "pochi had a lil nap 😴 picking ur link back up~"
INTERRUPTED = "that one got interrupted twice owo send it again pwease?"

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = "use /trim start-end, like /trim 0:10-0:45 ✂️"
TRIM_ORDER = "silly~ the end has to come after the start :3"
TRIM_PAST_END = "the video is only {length} long, baka~"
NO_VIDEO_TO_EDIT = "reply to a video (or send one) with /trim or /convert pwease 🎀"
RECORDING = "🔴 recording the live for u~ back in a few minutes ⏳"
TRY_LIVE = "that's a live channel~ send /live + the link and i'll record it for u 🔴"
NOT_LIVE = "they're not live rn… nothing to record (｡•́︿•̀｡)"
LIVE_USAGE = "send /live and a stream link pwease~ add a time like 1:00 if u want less (max 3:30) 🔴"
NO_AUDIO = "that one has no sound… nothing to grab (・・;)"
AUDIO_TOO_LONG = "it's sooo long, even squished the audio won't fit in 50 MB 😭"
AUDIO_USAGE = "send /audio and a link pwease~ or put /audio on a video 🎧"
NOT_A_VIDEO = "that file has no video in it?? (・・;)"
EDIT_TOO_BIG = "too big for me to edit~ /trim and /convert work up to {limit} MB 🥺"

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = "sowwy, pochi only talks to her besties 🎀"
UNKNOWN_COMMAND = "hmm i don't know {cmd} 🥺 tap /help to see what i can do~"
NO_LINK = "send me a link pwease :3 (or a video with /trim or /convert) /help for more~"
WELCOME = ("kyaa~ hi bestie!! i'm pochi and u can use me now 💖\n\n"
           "send me a link to a video or post and i'll bring it right back~\n"
           "send /help to see everything i can do ✨")
START = ("konnichiwa senpai~ i'm pochi! 💕\n"
         "send me a link and i'll bring it right back ✨\n"
         "tap /help to see everything i can do~")
HELP = (
    "🔗 links\n"
    "send me a link and i'll grab the video or photos~ tiktok, instagram (posts, reels, stories), x, reddit, "
    "youtube, facebook, twitch clips, 4chan and lots more ✨\n"
    "/audio + a link — just the sound, as an mp3 🎧\n"
    "/live + a stream link — i'll record up to 3:30 of it 🔴\n\n"
    "✂️ editing videos (up to 20 MB)\n"
    "put the command in the video's caption, or reply to the video with it:\n"
    "• /trim 0:10-0:45 — cut a part (fast)\n"
    "• /trim exact 0:10-0:45 — perfect cut (slower)\n"
    "• /convert — make it a normal mp4\n"
    "• /audio — just its sound\n\n"
    "📏 big videos\n"
    "telegram only lets me send 50 MB, so i pick a smaller quality or squish it for u (can take a few minutes)\n\n"
    "🎀 ur stuff\n"
    "/settings — my personality, spoiler blur, tiktok music, deleting ur links, milestone parties\n"
    "/info — ur stats · /status — the line rn"
)
HELP_ADMIN = (
    "👑 boss only\n"
    "/users · /adduser · /removeuser — who can use me\n"
    "/info name — someone's stats (send me their old stats.json to add their v1 numbers)\n"
    "/channel — where the share button posts\n"
    "/cookies — site logins · /update — get the newest me\n"
    "/perf — how each site is doing · /report — my week in numbers\n"
    "/label — give a site its own caption\n"
    "/backup — a copy of my data (send it back to restore it)"
)

# --- /settings --------------------------------------------------------------------------------
SETTINGS_TITLE = "⚙️ ur settings~ 🎀"
SETTINGS_HINT = "tap a switch to turn it on 🟢 or off ⚪"
SETTINGS_GUIDE = ("🎵 the song on tiktok photo posts\n"
                  "🧹 i delete ur link once i deliver\n"
                  "🙈 pics & vids stay blurred until tapped\n"
                  "🎉 lil parties at ur 10th, 50th, 100th… download\n"
                  "🎭 how i talk to u")
PREF_TIKTOK_MUSIC = "🎵 TikTok music"
PREF_SPOILER = "🙈 Spoiler blur"
PREF_MILESTONES = "🎉 Milestone parties"
MILESTONE = "🎉 kyaa~ that was ur {n}th download with pochi!! thank u for hanging out with me 💕"
PREF_DELETE_LINK = "🧹 Delete my link"
SETTING_SAVED = "saved~ ✨"
PROGRESS_ON, PROGRESS_OFF = "💗", "🤍"   # the progress bar
PERSONA_BUTTON = "🎭 Talks like: {name}"

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = "📢 Share to {channel}"
SHARE_PROMPT = "wanna show it off in {channel}? 👉👈"
SHARED = "shared to {channel}~ everyone's gonna love it 💖"
SHARED_BUTTON = "✅ Shared to {channel}"
SHARE_ALREADY = "already shared, silly~"
SHARE_EXPIRED = "that one's too old to share now, sowwy 🥺"
SHARE_NOT_ALLOWED = "only the boss can share to the channel~"
SHARE_FAILED = "i couldn't post there 💔 the boss should check my admin rights in the channel"
SHARE_NO_CHANNEL = "no channel is linked rn~"

# Short site names for the persona lines ("Insta's a huge baka!")
SHORT_SITE = {"instagram": "Insta"}
