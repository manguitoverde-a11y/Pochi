"""Pochi: the anime-girl personality (the default). Edit her wording here.

Keep the {placeholders}: the bot fills them in (queue position, minutes, sizes, site names, job IDs).
normal.py must have the same names with the same placeholders (a test checks)."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = "ur #{pos} in line, wait for Pochi ok? 🥺"
QUEUED_IG = "#{pos} in line~ insta in ~{mins}m, it's being shy (｡•́︿•̀｡)"
QUEUED_EXACT = "#{pos} in line~ exact cuts take a bit, pinky promise it's worth it ✂️"
DOWNLOADING = "grabbing it rn hehe ✨"
PROCESSING = "making it all pretty for u nya~ 🎀"
COMPRESSING = "it's sooo big… squishing it smol for u (っ˘ω˘ς)"
SENDING = "here it comes~ fank me later 💖"
WORKING = "pochi is on it~ ( ˶ˆᗜˆ˵ )"
FAILED_PREFIX = "❌ "

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = "hmm i can't grab that kind of link >_<"
NOT_FOUND = "it's gone… deleted or private, sowwy (╥﹏╥)"
TIMED_OUT = "it took foreverrr so i gave up, try again later? 🥺"
DOWNLOAD_FAILED = "i twied my best but it bwoke 💔 try again?"
TOO_BIG = "way too thicc for telegram, max {limit} MB 😳"
TOO_BIG_TO_DOWNLOAD = "it's over {size}?? pochi can't even lift that (ﾉ´д`)"
TOO_LONG_EVEN_COMPRESSED = "still too big even after squishing… it's just too long 😭"
UNKNOWN_LENGTH = "it's over {limit} and i can't tell how long it is, sowwy >_<"
COOLING_DOWN = "{site} is being mean rn 😤 try again in ~{wait}"
SITE_PAUSED = "{site} bwoke… i told the boss 🥺"
PRIVATE_NETWORK = "h-hey! no private network links!! (￣^￣)"
BUG = "uwaa pochi tripped and fell 💫 (job {job_id})"
TELEGRAM_REFUSED = "telegram didn't like that file… sowwy 💔"
INTERRUPTED = "that one got interrupted twice >_< send it again pwease?"

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = "use /trim start-end, like /trim 0:10-0:45 ✂️"
TRIM_ORDER = "silly~ the end has to come after the start :3"
TRIM_PAST_END = "the video is only {length} long, baka~"
NO_VIDEO_TO_EDIT = "reply to a video (or send one) with /trim or /convert pwease 🎀"
NOT_A_VIDEO = "that file has no video in it?? (・・;)"
EDIT_TOO_BIG = "too big for me to edit~ /trim and /convert work up to {limit} MB 🥺"

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = "sowwy, pochi only talks to her besties 🎀"
NO_LINK = "send me a link pwease :3 (or a video with /trim or /convert) /help for more~"
WELCOME = ("kyaa~ hi bestie!! i'm pochi and u can use me now 💖\n\n"
           "send me a link to a video or post and i'll bring it right back~\n"
           "send /help to see everything i can do ✨")
START_GREETING = "konnichiwa senpai~ i'm pochi! (≧▽≦) "
HELP = (
    "send me a link and i'll fetch the video or photos~ 🐾\n\n"
    "I work with YouTube, Instagram (posts, reels, stories), X, TikTok (videos and photo posts), Reddit, "
    "Facebook, Erome, 4chan media and Twitch clips, plus lots of other sites.\n\n"
    "Videos you send me:\n"
    "• /trim 0:10-0:45 — cut a part (fast; may start up to ~2 s early)\n"
    "• /trim exact 0:10-0:45 — frame-perfect cut (slower)\n"
    "• /convert — turn any video into a normal MP4\n"
    "Put the command in the video's caption, or reply to the video with it (videos up to 20 MB).\n\n"
    "Telegram lets me send files up to 50 MB. For bigger videos I pick a smaller quality, "
    "or squish them if I have to (that can take a few minutes).\n\n"
    "/settings — your options (my personality, TikTok slideshow music, deleting your links)\n"
    "/info — your stats\n"
    "/status — the queue and Instagram status\n"
    "/users, /adduser, /removeuser — the boss only: who can use me (or just share a contact)\n"
    "/channel — the boss only: the channel the Share button posts to\n"
    "/update — the boss only: get the newest version from GitHub and restart"
)

# --- /settings --------------------------------------------------------------------------------
SETTINGS_TITLE = "ur settings~ tap to switch 🎀"
PREF_TIKTOK_MUSIC = "Send TikTok slideshow music"
PREF_DELETE_LINK = "Delete my link once it's delivered"
SETTING_SAVED = "saved~ ✨"
PERSONA_BUTTON = "🎭 Personality: {name}"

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
