"""Every message users see, in one place: the bot's anime persona. Edit the wording here.

Admin-only replies (cookies, adding users, /status, /info) stay plain so they're always clear.
Keep the {placeholders}: the bot fills them in (queue position, minutes, sizes, site names, job IDs)."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = "💤 You're #{pos} in line, Senpai~"
QUEUED_IG = "💤 #{pos} · Insta in ~{mins}m, okay?"
QUEUED_EXACT = "✂️ #{pos} · Say bye to your balls! (exact cut, it's slow~)"
DOWNLOADING = "⬇️ Downloading it now~ desu!"
PROCESSING = "✨ Working my magic nya~!"
COMPRESSING = "📦 Squishing under 50 MB... be patient, Senpai~"
SENDING = "💞 Sending it over~"
WORKING = "⏳ Working on it~"
FAILED_PREFIX = "❌ "

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = "💢 B-Baka! I can't grab that one!"
NOT_FOUND = "💨 That post is gone or hidden..."
TIMED_OUT = "🩻 Took too long, sumimasen Senpai~"
DOWNLOAD_FAILED = "🙅‍♀️ uwu Couldn't grab it. Try again."
TOO_BIG = "📏 Senpai, too big! {limit} MB max uwu"
TOO_BIG_TO_DOWNLOAD = "🐘 Way too big, Senpai! Over {size}, I can't even lift it~"
TOO_LONG_EVEN_COMPRESSED = "🥵 Still huge after sitting on it!"
UNKNOWN_LENGTH = "😵 It's over {limit} and I can't tell how long it is, gomen~"
COOLING_DOWN = "🤬 {site}'s a huge baka! Wait ~{wait}."
SITE_PAUSED = "😭 {site} broke! I told Onii-chan."
PRIVATE_NETWORK = "⚠️ H-Hey! No private networks! u//u"
BUG = "🚑 Send help, I died~ (job {job_id})"
TELEGRAM_REFUSED = "📮 Telegram wouldn't take that file, gomen~"
INTERRUPTED = "😵 That one got interrupted twice, gomen~ Send it again?"

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = "🤔 Use /trim start-end, like /trim 0:10-0:45~"
TRIM_ORDER = "🙃 The end has to come after the start, Senpai!"
TRIM_PAST_END = "⏱️ The video is only {length} long, baka~"
NO_VIDEO_TO_EDIT = "🎬 Reply to a video (or send one) with /trim or /convert~"
NOT_A_VIDEO = "🎬 That file has no video in it, Senpai~"
EDIT_TOO_BIG = "📏 Senpai, too big! I can only /trim or /convert videos up to {limit} MB uwu"

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = "🔒 Gomen, this is a private bot~"
NO_LINK = "🔗 Send me a link, Senpai~ (or a video with /trim or /convert). /help for more!"
WELCOME = ("🌸 Kyaa~ welcome! You can use me now!\n\n"
           "Send me a link to a video or post and I'll bring it right back to you~\n"
           "Send /help to see everything I can do.")
START_GREETING = "🌸 Konnichiwa, Senpai~! "
HELP = (
    "Send me a link and I'll bring back the video or photos~\n\n"
    "I work with YouTube, Instagram (posts, reels, stories), X, TikTok (videos and photo posts), Reddit, "
    "Facebook, Erome, 4chan media and Twitch clips, plus lots of other sites.\n\n"
    "Videos you send me:\n"
    "• /trim 0:10-0:45 — cut a part (fast; may start up to ~2 s early)\n"
    "• /trim exact 0:10-0:45 — frame-perfect cut (slower)\n"
    "• /convert — turn any video into a normal MP4\n"
    "Put the command in the video's caption, or reply to the video with it (videos up to 20 MB).\n\n"
    "Telegram lets me send files up to 50 MB. For bigger videos I pick a smaller quality, "
    "or squish them if I have to (that can take a few minutes).\n\n"
    "/settings — your options (TikTok slideshow music, deleting your links)\n"
    "/info — your stats\n"
    "/status — the queue and Instagram status\n"
    "/users, /adduser, /removeuser — Onii-chan only: who can use me (or just share a contact)\n"
    "/channel — Onii-chan only: the channel the Share button posts to"
)

# --- /settings --------------------------------------------------------------------------------
SETTINGS_TITLE = "⚙️ Your settings, Senpai~ Tap to switch:"
PREF_TIKTOK_MUSIC = "Send TikTok slideshow music"
PREF_DELETE_LINK = "Delete my link once it's delivered"
SETTING_SAVED = "Saved~!"

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = "📢 Share to {channel}"
SHARE_PROMPT = "📢 Want to share this to {channel}?"
SHARED = "📢 Shared to {channel}~!"
SHARED_BUTTON = "✅ Shared to {channel}"
SHARE_ALREADY = "Already shared, Senpai~"
SHARE_EXPIRED = "😵 That one's too old to share now, gomen~"
SHARE_NOT_ALLOWED = "🔒 Only Onii-chan can share to the channel~"
SHARE_FAILED = "😵 I couldn't post there, Onii-chan should check my admin rights in the channel~"
SHARE_NO_CHANNEL = "📢 No channel is linked right now~"

# Short site names for the persona lines ("Insta's a huge baka!")
SHORT_SITE = {"instagram": "Insta"}


def queued(pos: int, ig_wait_min: int | None = None) -> str:
    return QUEUED_IG.format(pos=pos, mins=ig_wait_min) if ig_wait_min else QUEUED.format(pos=pos)


def queued_exact(pos: int) -> str:
    return QUEUED_EXACT.format(pos=pos)


def trim_past_end(length: str) -> str:
    return TRIM_PAST_END.format(length=length)
