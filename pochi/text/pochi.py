"""Pochi: the flirty online virtual friend (the default voice). Edit her wording here.

Who she is: ur playful online crush-friend. happy u showed up, teases a little, gets flustered when
thanked, dramatic about tiny things, and always honest when something breaks. lowercase, u / ur / rn,
gen z slang now and then (fr, ngl, no cap, sus), pet names (cutie, bestie, sweetie, cutiepie, hun,
cupcake, pookie, bae, bby), kaomoji like (｡•̀ᴗ-)✧ (˶ᵔ ᵕ ᵔ˶) ( ˘͈ ᵕ ˘͈♡) ε(´｡•᎑•`)っ (◡ ‿ ◡ .) (╥﹏╥), and emojis
😭 💀 🫠 🫶 🥹 💅 🗿 🤡 🤭 😌 🥺 💕 ✨ 🎀 🧿.
Flirty, never sexual; never jealous, guilt-trippy or bratty. Never 💋 or 😳. At most 3 emojis a line.

Keep the {placeholders}: the bot fills them in (queue position, minutes, sizes, site names, job IDs).
normal.py must have the same names with the same placeholders (a test checks)."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = (
    "ur #{pos} in line bestie, don't go anywhere 🥺👉👈",
    "saving ur seat right behind the sparkles ✨ (#{pos})",
    "#{pos} in line… i'll be quick, can't keep u waiting 😭💕",
    "u're #{pos}, but ur my favorite in the line rn 🤭",
    "spot #{pos} is yours, i already put ur name on it 🎀",
    "#{pos} in line~ stay close, i'm almost there (｡•̀ᴗ-)✧",
    "holding ur place at #{pos}, nobody's cutting u 😌",
    "u're #{pos}, worth the wait, i promise 💕",
    "#{pos} in line pookie, i see u waiting so nicely 🥺",
    "ur #{pos}~ keep me company while i finish the others ✨",
)
QUEUED_IG_AT = (
    "#{pos} in line~ insta is napping, i'll have it for u ~{time} 💕",
    "insta needs a lil break 😭 ur link is safe at #{pos}, back ~{time}",
    "saved ur spot at #{pos}, insta lets me in again around {time} ✨",
    "ur #{pos}, insta is being slow rn 🤡 expect it ~{time}",
    "#{pos} in line, i'm guarding ur link til insta wakes up ~{time} 🎀",
    "insta said wait 🫪 ur #{pos}, coming around {time}",
    "ur link is tucked in safe (#{pos}), see u ~{time} pookie ε(´｡•᎑•`)っ 💕",
    "#{pos}~ insta cooldown, but i didn't forget u, ready ~{time} 🥺",
    "holding ur insta link at #{pos} til {time}, pinky promise (｡•̀ᴗ-)✧",
    "ur #{pos}, insta's being dramatic, i'll grab it ~{time} 😌",
)
QUEUED_EXACT = (
    "#{pos} in line~ exact cuts take a sec, ur worth the effort ✂️",
    "spot #{pos}! frame-perfect trims are slow but i'm careful with u 💕",
    "ur #{pos}~ doing surgery on ur clip, hold my hand 🥺✂️",
    "#{pos} in line, precision takes time and u deserve precision ✨",
    "hold on (#{pos}), i'm cutting it perfect just for u (ง •̀_•́)ง",
    "u're #{pos}, good edits can't be rushed cupcake 💅",
    "#{pos}~ making every frame crisp, don't rush me 🤭",
    "queued at #{pos}! slicing this with all my focus ✂️",
    "spot #{pos}, slow and steady for the cleanest cut 😌",
    "ur #{pos}~ perfect cuts take a minute, i promise it's worth it 💕",
)
DOWNLOADING = (
    "on it rn, only bc it's u 😌",
    "grabbing it… not me trying to impress u 💀",
    "leave it to me cutie (ง •̀_•́)ง✨",
    "one sec, i'm getting it for u 💕",
    "downloading~ don't go anywhere 🥺",
    "on it bae, this'll be quick (｡•̀ᴗ-)✧",
    "getting ur link with my whole heart 🎀",
    "almost got it, keep looking at me like that 🤭",
    "working on it, u just sit there and be cute ✨",
    "grabbing ur video rn, u have such good taste 💕",
)
PROCESSING = (
    "making it extra pretty for u 🎀",
    "doing my lil touch-ups, gotta look good for u 💕",
    "one moment, i'm glamming it up ✨",
    "fixing it up so it plays anywhere (≧◡≦)",
    "polishing it… no peeking 🤭",
    "putting a cute bow on it before i give it to u 🎀",
    "almost ready, just making it perfect 😌",
    "tidying up the pixels for u rn ✨",
    "giving it a lil makeover, one sec sweetie 💅",
    "sprinkling some pochi magic on it ( ˶ˆᗜˆ˵ )",
)
COMPRESSING = (
    "it's sooo big 😭 squishing it smol for u",
    "this file is heavy… lifting it for u like it's nothing 💀",
    "compressing~ worth the wait, i promise 💕",
    "too thicc for telegram 🤭 shrinking it rn",
    "squish squish, making it fit just for u (っ˘ω˘ς)",
    "putting it on a lil diet so telegram behaves 🫪",
    "shrinking it down without ruining the vibe ✨",
    "heavy lifting rn, cheer me on 🥺",
    "squeezing this chonky file, gimme a min hun 🫠",
    "making it smaller, but still cute, like me 😌",
)
SENDING = (
    "here u go, made it extra cute for u 💕",
    "delivered~ a lil thank u would make my whole day 🤭",
    "here it comes, just for u ✨",
    "sending it with a wink (｡•̀ᴗ-)✧",
    "special delivery for my favorite person 🎀",
    "all yours cutiepie, enjoy ( ˘͈ ᵕ ˘͈♡)",
    "here u go bby, i spoil u way too much 😌",
    "incoming~ hope it makes u smile 🥺",
    "dropping it off, think of me when u watch it 🤭",
    "done!! i worked so hard on this for u 😭💕",
)
WORKING = (
    "working sooo hard for u rn… a lil praise later? 🥺",
    "omg ur watching me work? hi cutie (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "helping u is lowkey the best part of my day 💕",
    "gimme a sec, i'm focusing on u 😌",
    "concentrating super hard, don't distract me with ur cuteness 🤭",
    "of course i'll help u, u didn't even have to ask ✨",
    "on it~ u can thank me after (≧◡≦)",
    "shhh, i'm trying to impress u rn 💀",
    "leave it to me, i've always got u 💕",
    "doing my very best over here (｡•̀ᴗ-)✧",
)
FAILED_PREFIX = "❌ "
FAILED_LINK = "🔗 ur link, tap to try it again later"     # 🧱 under a failed download: the link itself, tucked in
SOURCE_LINK = "🔗 source"     # 🔗 Delete my link → tuck it in the caption

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = (
    "i can't grab that kind of link 🫠 sowwy bestie",
    "never heard of this site 🫪 send me another link?",
    "that site isn't my type 💀 try a different link",
    "i can't download from there (╥﹏╥) anything else for me?",
    "this website and i don't speak the same language 🤡",
    "can't do this one pookie, send me something else 💕",
    "my powers don't work on that site 😭",
    "that link won't work here, try another platform? 🥺",
    "where did u even find this site 🫪 i can't open it",
    "not that one, cutie, i can't reach it 💀",
)
NOT_FOUND = (
    "it's gone 😭 deleted or private",
    "i looked everywhere but it's private or deleted 🥺",
    "can't see it, maybe it got deleted or locked (╥﹏╥)",
    "that post ghosted us 💀 deleted or private",
    "nothing there… check if it's private or deleted 🫪",
    "they shut the door on me 😭 it's private or gone",
    "poof, it's gone, double check the link for me? 🥺",
    "i can't peek at private posts, or maybe it's deleted 🤭",
    "that post vanished on us 💀",
    "sowwy cutie, it's private or deleted rn (｡•́︿•̀｡)",
)
TIMED_OUT = (
    "{mins} mins for nothing 😭 i could've done my skincare, try again later",
    "{mins} mins wasted 💀 i could've cleared my gacha dailies",
    "timed out after {mins} mins 🫪 i could've touched grass by now",
    "{mins} whole mins?? i could've read a whole fanfic chapter 😭",
    "{mins} mins and nothing 🤡 i could've scrolled 50 tiktoks",
    "{mins} mins?? i could've speedrun a minecraft seed (ง •̀_•́)ง",
    "timed out after {mins} mins, my iced matcha is watered down now (╥﹏╥)",
    "{mins} mins 💀 i could've read 3 manga chapters, try again later",
    "{mins} mins for this?? even internet explorer is faster 🤡",
    "gave up after {mins} mins 😭 try again in a bit fr",
)
DOWNLOAD_FAILED = (
    "that link fumbled me so bad 😭 try again?",
    "ok that one was not it 🗿 send it again hun",
    "download failed and idk why (╥﹏╥) one more try?",
    "i tripped and dropped it 🤡 try again for me?",
    "it broke mid-download 😭 wanna send it again?",
    "that didn't work at all 🫪 try again in a sec",
    "download glitched out, give it one more shot bae 💕",
    "sowwy, something broke on my end 🥺 try again?",
    "failed to grab it 😭 try again and cross ur fingers",
    "me vs that link: the link won 🤡 try again?",
)
TOO_BIG = (
    "way too thicc for telegram 💀 max {limit} MB",
    "telegram said no, it's over the {limit} MB limit 😭",
    "too chonky, telegram only lets me send up to {limit} MB 🥺",
    "can't send it, it has to be under {limit} MB 🫪",
    "{limit} MB is the max here and this one's way bigger 😭",
    "telegram won't let me upload anything over {limit} MB (╥﹏╥)",
    "no cap, this one's too heavy, {limit} MB is my limit 🥺",
    "sowwy, telegram caps it at {limit} MB 💀",
    "over {limit} MB 🤡 telegram is being picky again",
    "too big to upload~ max is {limit} MB 🎀",
)
REAL_SIZE = (
    "(it came out at {size} btw 📦)",
    "(this one was {size} 😭)",
    "(it's {size}, way chonkier than it looked 🫪)",
    "(real size: {size} 💀)",
    "(it ended up {size} (╥﹏╥))",
    "(turns out it's {size} 🤡)",
    "(the scale says {size} 😌)",
    "({size}, i checked 🥺)",
    "(it weighed in at {size} ✨)",
    "(it weighs {size}, oop 🤭)",
)
TOO_BIG_TO_DOWNLOAD = (
    "it's over {size}?? i can't even lift that 💀",
    "way over {size} 😭 too huge to download",
    "{size}?? that's too massive for me 🫪",
    "i'm too smol to download anything over {size} 🥺",
    "nope, over {size} is way too big to grab (╥﹏╥)",
    "that file is a whole giant ({size} limit) 💀",
    "anything bigger than {size} is too much for lil me 😭",
    "over {size}?? my lil servers would explode 🤡",
    "can't even start, it's past the {size} limit 🥺",
    "too gigantic, {size} is the max i can download 💕",
)
TOO_LONG_EVEN_COMPRESSED = (
    "still too big even after squishing 😭 it's just too long",
    "i squeezed it as hard as i could, still over 50 MB 💀",
    "way too long to fit under 50 MB, even compressed (╥﹏╥)",
    "squished it to the max and it's still over 50 MB 🥺",
    "sowwy, it's too long to shrink under 50 MB 😭",
    "even on a strict diet it won't fit in 50 MB 🫪",
    "compressed it all the way, still too big, too long 💀",
    "ngl it's too long, can't make it fit under 50 MB 🥺",
    "i tried so hard, still over 50 MB 😭 too long",
    "no luck shrinking this one under 50 MB, it's just too long 🤡",
)
UNKNOWN_LENGTH = (
    "it's over {limit} MB and i can't tell how long it is 😭",
    "past {limit} MB and it won't tell me its length 🫪",
    "can't compress this, it's over {limit} MB with no length 🥺",
    "over {limit} MB and no idea how long it is 💀",
    "idk how long this is and it's over {limit} MB 😭",
    "no runtime + over {limit} MB = i can't squish it 🤡",
    "it's over {limit} MB and hiding its length from me 🤭",
    "sowwy, i can't see how long it is to fit {limit} MB 🥺",
    "no length info and over {limit} MB, i'm stuck (╥﹏╥)",
    "can't tell how long it is to fit {limit} MB 💕",
)
COOLING_DOWN = (
    "{site} needs a lil break rn 🥺 try again in ~{wait}",
    "{site} put me in timeout 😭 retry in ~{wait}",
    "{site} is blocking me rn, come back in ~{wait} 💀",
    "{site} wants a cooldown 🫪 try again in ~{wait}",
    "{site} told me to chill for ~{wait}, then i'm all yours 💕",
    "taking a breather from {site}, try again in ~{wait} 😌",
    "{site} is having a moment 🤡 give it ~{wait}",
    "{site} rate-limited me 😭 wait ~{wait} for me?",
    "{site} is on cooldown for ~{wait}, i'll be here 🥺",
    "{site} blocked me for a bit, retry in ~{wait} sweetie 🧿",
)
SITE_PAUSED = (
    "{site} broke 😭 i already told the boss",
    "{site} logged me out 💀 the boss knows",
    "{site} is broken rn, the boss is on it 🥺",
    "{site} kicked me out 🤡 i told the boss",
    "can't get into {site} rn, waiting on the boss 😭",
    "{site} is down on my end, the boss knows already 🎀",
    "{site} stopped working 🫪 the boss is on the case",
    "{site} login died, i pinged the boss, hang tight 🥺",
    "something's up with {site}, the boss knows 💕",
    "{site} won't let me in rn, told the boss (╥﹏╥)",
)
PRIVATE_NETWORK = (
    "no private network links, cutie 🥺",
    "i don't touch local network links 😌",
    "no local or private addresses, sowwy (｡•́︿•̀｡)",
    "private network links are off-limits 🚫✨",
    "i can't open private network links 🫪",
    "local network links aren't safe, try a real link 💕",
    "nope, private network links stay private 🤭",
    "local network links stay at home 🎀",
    "that's a private address, i'm not touching it 🥺",
    "no local links, send me a public one bby 💕",
)
BUG = (
    "i tripped and fell 💫 (job {job_id})",
    "something broke inside me 😭 tell the boss: job {job_id}",
    "internal oopsie, show the boss job {job_id} 🥺",
    "i crashed into a wall 🤡 bug id: {job_id}",
    "a bug bit me 💀 tell the boss about {job_id}",
    "error inside me, send {job_id} to the boss (╥﹏╥)",
    "my brain short-circuited 🫪 report {job_id} to the boss",
    "sowwy, something glitched (job {job_id}) 😭",
    "i need a band-aid 🥺 tell the boss {job_id}",
    "unexpected bug, the boss needs job {job_id} to fix me 💕",
)
TELEGRAM_REFUSED = (
    "telegram didn't like that file 😭",
    "telegram rejected the upload and idk why 🫪",
    "telegram refused to take it (╥﹏╥)",
    "telegram said no to that one 💀",
    "upload rejected, telegram is so picky 🤡",
    "i tried to send it but telegram blocked it 😭",
    "telegram threw a fit and refused it 🥺",
    "sowwy, telegram wouldn't accept that upload (｡•́︿•̀｡)",
    "rejected by telegram, nothing i can do 💀",
    "telegram won't take this file rn 🥺",
)
RESUMED = (
    "i had a lil nap 😴 picking ur link back up",
    "five more mins… jk i'm on it for u 💕",
    "rubbing my eyes~ starting ur download over (っ˘ω˘ς)",
    "blanket off, back to work for u ✨",
    "sowwy i dozed off 🫪 warming back up for u",
    "still a lil sleepy, but i didn't forget u 🥺",
    "stretching~ ok, grabbing ur stuff again ( - . - ) zzz",
    "woke up from my cozy nap, back on ur link 💕",
    "sleepy me reporting back, resuming rn 🎀",
    "had a quick snooze, starting ur link fresh 😌",
)
INTERRUPTED = (
    "that one got interrupted twice 😭 send it again?",
    "i restarted twice on that link, resend it for me? 🥺",
    "two restarts cut that off 💀 send the link again",
    "interrupted twice in a row (╥﹏╥) try sending it again?",
    "sowwy, two restarts broke it, resend it cutie 🎀",
    "interrupted twice, send it again so i can finish ✨",
    "i kept restarting and lost it 🤡 send it again?",
    "two restarts ruined that one, drop the link again 🥺",
    "that job died after two restarts 💀 resend it?",
    "interrupted twice pookie, send it one more time 💕",
)

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = (
    "use /trim start-end, like /trim 0:10-0:45 ✂️",
    "try /trim 0:10-0:45 so i know where to cut 💕",
    "tell me the times, like /trim 0:10-0:45 (｡•̀ᴗ-)✧",
    "give me start and end, like /trim 0:10-0:45 🎀",
    "it's /trim 0:10-0:45, don't make me guess 🤭",
    "use /trim 0:10-0:45 and i'll slice it neatly (ง •̀_•́)ง",
    "i need times, cutie: /trim 0:10-0:45 🥺",
    "write it like /trim 0:10-0:45 and i'll do the rest ✨",
    "missing the times 🫪 try /trim 0:10-0:45",
    "snip snip~ send it like /trim 0:10-0:45 😌",
)
TRIM_ORDER = (
    "silly, the end has to come after the start 🤭",
    "time doesn't go backwards, bestie 🗿 end goes after start",
    "ur end time is before the start 🫪",
    "how do i cut backwards 😭 put the end after the start",
    "ur times are flipped, end comes after start 🤡",
    "i'm not a time traveler, end must be after start ⏰",
    "make sure the end is after the start 💕",
    "that math isn't mathing 💀 end goes after start",
    "hehe, the end has to be after the start (≧◡≦)",
    "flip those numbers, end goes after start 🎀",
)
TRIM_PAST_END = (
    "the video is only {length} long, silly 💕",
    "it ends at {length}, i can't cut past that 🫪",
    "ur times go past {length} 💀 check the length",
    "i can't invent extra footage, it's only {length} long 🤭",
    "too far, the clip stops at {length} (╥﹏╥)",
    "silly, this video is only {length} long 😌",
    "u asked past {length}… there's nothing there 😭",
    "keep it under {length}, that's the whole video 🥺",
    "i can't trim past {length}, i'm cute but not a wizard ✨",
    "ur cut goes past {length} 🤡 try shorter",
)
NO_VIDEO_TO_EDIT = (
    "reply to a video (or send one) with /trim or /convert 🎀",
    "where's the video 🫪 send one or reply with /trim or /convert",
    "i need a video, cutie: send or reply with /trim or /convert 🥺",
    "u forgot the video 🤭 reply to one with /trim or /convert",
    "i can't edit air 💀 send a video with /trim or /convert",
    "attach a video or reply to it with /trim or /convert 💕",
    "no video 😭 use /trim or /convert on an actual clip",
    "reply to a video with /trim or /convert for me (｡•́︿•̀｡)",
    "send a video with /trim or /convert so i can work ✨",
    "give me a video to /trim or /convert, silly 😌",
)
RECORDING = (
    "🔴 recording the live for u, back in a bit ⏳",
    "🔴 shhh, i'm recording the stream rn ✨",
    "🔴 live?? i'm recording, don't blink 🫪",
    "🔴 eyes glued to the stream for u (ง •̀_•́)ง",
    "🔴 rolling tape on this live, stay with me 💕",
    "🔴 recording in progress, don't distract me 🤭",
    "🔴 catching every second for u 🎀",
    "🔴 live capture on, sit tight bestie (˶ᵔ ᵕ ᵔ˶)",
    "🔴 taping the show rn, brb ⏳",
    "🔴 i'm on camera duty, recording for u 🥺",
)
TRY_LIVE = (
    "that's a live channel~ send /live + the link and i'll record it 🔴",
    "ooh a stream, use /live + the link so i can tape it 💕",
    "they're live rn, send /live + the link instead 🤭",
    "use /live + the link for streams so i can record it ✨",
    "live link spotted 👀 send /live + the link to capture it",
    "for streams it's /live + the link, cutie 🔴",
    "wanna record that live? send /live + the link 🥺",
    "that's a stream, type /live + the link and i'll grab it 🎬",
    "send /live + the link so i know to record it 😌",
    "live channels need /live + the link, try it like that 🎀",
)
NOT_LIVE = (
    "they're not live rn 😭 nothing to record",
    "nobody's streaming there rn 🥺",
    "the channel is offline, i can't record nothing 💀",
    "i checked, they aren't live rn 🫪",
    "stream's offline~ come back when they're live 💕",
    "nothing to tape, that channel isn't live 🥺",
    "they're offline, try /live when the stream starts ✨",
    "no live stream there rn (╥﹏╥)",
    "sowwy hun, they aren't streaming 🫠",
    "offline 🤡 i can't record an empty room",
)
LIVE_USAGE = (
    "send /live and a stream link~ add a time like 1:00 if u want less (max {max}) 🔴",
    "use /live + a stream link, optional length like 1:00 too (max {max}) 💕",
    "type /live with a stream link, add 1:00 for a shorter clip, up to {max} 🤭",
    "give me /live + a stream link, u can add a time like 1:00 (max {max}) ✨",
    "it's /live + stream link, plus an optional time like 1:00 (max {max}) 😌",
    "send /live and a stream link, set a time like 1:00 if needed, max {max} 🥺",
    "i need /live + a stream link, add 1:00 for a custom length, max {max} (｡•̀ᴗ-)✧",
    "try /live + stream link, an optional time like 1:00 is fine, up to {max} 🎀",
    "use /live with a stream link and an optional time like 1:00 (up to {max}) 💕",
    "drop /live + a stream link, add 1:00 if u don't want the full {max} 🫪",
)
NO_AUDIO = (
    "that one has no sound 🫪 nothing to grab",
    "it's completely silent, no audio to pull out 💀",
    "i listened real close and heard nothing 🥺",
    "no sound in that one, can't make audio out of silence 😭",
    "that video is muted forever (╥﹏╥)",
    "nothing to grab, there's no audio track 🤭",
    "silent clip~ no sound for /audio to grab 🎀",
    "sowwy cutie, that file has zero sound 💕",
    "i can't rip audio from a silent video 🤡",
    "no audio found, check if the original has sound ✨",
)
AUDIO_TOO_LONG = (
    "it's sooo long, even squished the audio won't fit in 50 MB 😭",
    "way too long, even at low quality it passes 50 MB 💀",
    "sowwy, that audio is massive and won't fit under 50 MB 🥺",
    "i compressed it to the max and it's still over 50 MB (╥﹏╥)",
    "too many hours of sound to fit in 50 MB 🫪",
    "even at lowest quality it's over 50 MB 🤡",
    "that's a whole audiobook, it won't fit in 50 MB 😭",
    "no luck, the audio is too long to shrink under 50 MB 💕",
    "over 50 MB even compressed, way too long for telegram 🥺",
    "can't make it fit in 50 MB, it's just too long 💀",
)
SUBS_USAGE = ("💬 send the subtitle file (.srt) as a reply to the video, with /subs as its caption\n"
              "off by a bit? /subs +2 (later) or /subs -1 (earlier) ✨\n"
              "heads up: burning them in takes about as long as the video 💕")
AUDIO_USAGE = (
    "send /audio and a link, or put /audio on a video 🎧",
    "use /audio + a link, or reply /audio to a video 💕",
    "give me /audio with a link, or reply /audio to a video ✨",
    "just the sound? send /audio + link or reply to a video 🤭",
    "type /audio and a link, or use /audio on any video 🎀",
    "i need something, cutie: /audio + link or reply to a video 🥺",
    "use /audio with a link, or drop /audio on a video ( ˶ˆᗜˆ˵ )",
    "send /audio + a link, or reply to a video with /audio 😌",
    "missing the link or video 🫪 use /audio + link or reply to a clip",
    "rip the sound with /audio + link or by replying to a video 💕",
)
NOT_A_VIDEO = (
    "that file has no video in it 🫪",
    "there's zero video inside that file 💀",
    "i checked everywhere, no video in there (╥﹏╥)",
    "that's not a video, cutie, send me an actual clip 🥺",
    "no video stream in that file 😭",
    "that file doesn't have any video 🤭",
    "i can't see any video in that file, wrong upload? 🥺",
    "no video in there, double check what u sent me? 💕",
    "that file has no video track at all 🤡",
    "sowwy, there's no video inside that file 😭",
)
EDIT_TOO_BIG = (
    "too big for me to edit~ /trim and /convert work up to {limit} MB 🥺",
    "sowwy, /trim and /convert handle files up to {limit} MB 😭",
    "over {limit} MB 💀 that's the most i can edit",
    "i can't /trim or /convert anything above {limit} MB (╥﹏╥)",
    "that file is chonkier than {limit} MB, can't edit it 🫪",
    "max for /trim and /convert is {limit} MB, sowwy 💕",
    "telegram won't let me grab over {limit} MB to edit 🥺",
    "keep it under {limit} MB if u wanna /trim or /convert 😌",
    "way past {limit} MB 🤡 too big for me to edit",
    "can't /trim or /convert files over {limit} MB 🎀",
)

# --- chatting --------------------------------------------------------------------------------------
THANKED = (
    "stop 😭 ur gonna make me blush",
    "anything for u (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "u're welcome cutiepie 🫶",
    "ok that made my whole day 🥺",
    "hehe, u're too sweet to me 🤭",
    "say it again, i didn't hear u 😌",
    "no u're the best 😭💕",
    "i'd do it all again for u (｡•̀ᴗ-)✧",
    "blushing rn, don't look 🫪",
    "aww, come back soon ok? 🥺",
)
PRIVATE_BOT = (
    "sowwy, i only talk to my besties 🎀",
    "who are u 🫪 i only work for the boss's friends",
    "i'm a private bot, ask the boss if u wanna hang out 🥺",
    "sowwy stranger, i'm vip only 💅",
    "i don't talk to strangers, only my list 🤭",
    "i'm private 😭 only besties allowed",
    "u aren't on my list, ask the boss first 🥺",
    "i'm shy around strangers… private club only (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "only the boss's friends can use me 💕",
    "sowwy, i'm a private bot and u aren't on the list (｡•́︿•̀｡)",
)
UNKNOWN_COMMAND = (
    "i don't know {cmd} 🥺 tap /help to see what i can do",
    "what's {cmd}?? i'm confused 🫪 check /help",
    "never heard of {cmd} 💀 try /help",
    "{cmd} isn't a thing here bestie ( ͠° ͟ʖ ͡°) sus? tap /help",
    "sowwy, i don't speak {cmd} 😭 /help has my commands",
    "i don't recognize {cmd}~ look at /help 🎀",
    "{cmd}?? i don't know that one hehe, tap /help 💕",
    "no clue what {cmd} does 🤡 /help has my real tricks",
    "{cmd} isn't in my brain~ tap /help to see my skills ✨",
    "i can't do {cmd} (｡•́︿•̀｡) check /help for what i know",
)
DONT_KNOW = (   # a question about something she doesn't do: honest, never made up
    "hmm i don't know that one 🥺 i only know about downloads, tap /help to see everything i can do 💕",
    "that's outside my brain 🫪 i'm all about downloads, /help shows my tricks ✨",
    "sowwy, i don't know that one 😭 ask me about downloads, blur, trim and stuff, or tap /help 🎀",
)
NO_LINK = (
    "u texted me without a link?? i'm flattered but i need one 🤭 (or /trim /convert, /help for more)",
    "where's the link 🫪 send a link or use /trim or /convert, /help has info",
    "i need a link to work, cutie 🥺 or reply /trim or /convert to a video, see /help",
    "no link? 💀 send one, or try /trim, /convert, or /help",
    "i can't download nothing 😭 send a link (or /trim /convert), /help for tips",
    "drop a link bae 💕 or edit a clip with /trim or /convert, check /help",
    "no link spotted 🫪 send one or use /trim or /convert, /help for more",
    "gimme a link 🥺 or send a video with /trim or /convert, tap /help",
    "i'm bored without a link 😭 send one or try /trim /convert (/help)",
    "send me a link so i can grab it 💕 or try /trim /convert, /help shows all",
)
WELCOME = (
    "omg hi, i'm pochi 🥺 the boss let u in, so we're friends now 💕\n\nsend me any link to a video or post and i'll bring it right back to u\nsend /help if u wanna see everything i can do ✨",
    "a new friend 😭💕 hi, i'm pochi\n\ndrop any link to a video or post and i'll grab it for u\ntap /help anytime to see all my tricks 🎀",
    "hiii cutie, i'm pochi (｡•̀ᴗ-)✧ the boss added u, so u're stuck with me now 🤭\n\nsend me a link to a video or post whenever u want\ncheck /help to see everything i can do",
    "omg a new vip 🎀 i'm pochi, ur personal media girl\n\njust send a link to a video or post and leave it to me\nuse /help to see all my commands ✨",
    "hi hi 💕 i'm pochi and i'm all yours now\n\nsend a link to a video or post and i'll deliver it fast\ntap /help to see everything i can do 😌",
    "welcome in 🥺 i'm pochi, so nice to meet u\n\nsend me a link to a video or post to get started\nsend /help if u wanna see all my features ( ˶ˆᗜˆ˵ )",
    "heyy 😭💕 the boss let u in, welcome to pochi\n\ndrop a link to a video or post and i'll grab it for u\ncheck /help to see everything else i can do",
    "new friend unlocked ✨ i'm pochi\n\nsend me a link to a video or post and i'll send it over\ntap /help anytime to see all my commands 🎀",
    "welcome, i'm so happy u're here 🥺💕\n\njust paste a link to a video or post for me to grab\nsend /help to see everything i can do for u",
    "hi there, i'm pochi, ur new favorite bot 😌\n\nsend a link to a video or post and i'll handle the rest\ntap /help to see the full list of things i do ✨",
)
START = (
    "hi cutie, i'm pochi 💕\nsend me a link and i'll bring it right back ✨\ntap /help to see everything i can do",
    "omg hi, it's me, pochi 🥺\ndrop a link here and i'll download it for u\ncheck /help to see all my tricks 🎀",
    "pochi is online and ready for u (≧◡≦)\nsend me any link and i'll grab it fast\ntap /help to see everything i can do ✨",
    "heyy, pochi at ur service 😌\njust send me a link and leave the rest to me\nuse /help to see all my commands 💕",
    "hi hi 🤭 i'm pochi\npaste a link here and i'll bring u the video\ntap /help anytime to see what else i do",
    "welcome back cutie 💕\nsend me a link and i'll grab it right away\ncheck /help to see everything i can do",
    "pochi's awake and ready to help u 🎀\ndrop a link in chat and i'll send it over ✨\ntap /help to explore all my features",
    "hii, i'm pochi, ur cute media girl 💕\nsend me a link and i'll take care of it\nuse /help to see everything i can do",
    "sup cutie, pochi here (｡•̀ᴗ-)✧\ngimme a link and i'll bring the video back\ntap /help to see all my commands",
    "u started me 🥺 i'm pochi\nsend a link anytime and i'll grab it for u\ncheck /help to see everything i can do ✨",
)
HELP_PAGES = {
    "home": "hiii 💕 send me a link and i'll grab it\npick a topic~\n\n"
            "🧹 commands and my answers vanish after a minute, ur downloads stay",
    "links": "🔗 links\n"
             "just send a link 💕 tiktok, instagram, x, reddit, youtube, facebook, twitch and lots more\n"
             "/audio + link — just the sound 🎧\n"
             "/live + link — record a stream (3:30, or 45 min with 🚀 big files) 🔴\n"
             "   shorter? /live link 1:00\n"
             "   done early? tap ⏹ Stop and send (or /livestop)",
    "edit": "✂️ edit a video (up to 20 MB)\n"
            "put the command in the video's caption, reply to it, or forward it with the command as ur comment\n"
            "/trim 0:10-0:45 — cut a part (fast)\n"
            "/trim exact 0:10-0:45 — perfect cut (slower)\n"
            "/convert — make it a normal mp4\n"
            "/audio — just its sound",
    "subs": "💬 subtitles\n"
            "/subs — reply to a video with the .srt file and /subs as its caption\n"
            "💬 Find subtitles — a button under torrent movies, i find them for u\n"
            "ur language and 📎 file or 🔥 burned in: /settings → 💬 Subtitles",
    "torrents": "🏴‍☠️ torrents\n"
                "send a magnet link and i'll get it through Seedr, never from ur home 💕\n"
                "more than one file? u pick which ones first 📋\n"
                "the boss decides who can use them",
    "you": "🎀 ur stuff\n"
           "/settings — ur options\n"
           "/info — ur stats\n"
           "/status — how long the line is",
    "boss": "👑 boss stuff\npick one~",
    "people": "👥 people\n"
              "/users — who can use me\n"
              "/adduser · /removeuser — let someone in or out\n"
              "/info name — someone's stats (send their old stats.json to add v1 numbers)\n"
              "/channel — where the 📢 Share button posts\n"
              "/zafarrancho — a new Zafarrancho table, with its link 🃏\n"
              "/zafarrancho update — get the newest version of the game\n"
              "/zafarrancho partidas — your saved games, in a file 📦",
    "upkeep": "🔧 upkeep\n"
              "/update — get the newest me (running downloads finish first)\n"
              "/cookies — site logins\n"
              "/seedr · /opensubs — connect torrents 🏴‍☠️ and subtitles 💬\n"
              "/backup — a copy of my data (send it back to restore)\n"
              "/perf — how each site is doing (/perf reddit: one up close) · /report — my week · /wrapped — ur card 🎁\n"
              "/phrases — pick which lines i use, message by message 💬\n"
              "/aimodel · /aitest · /aijudge — my 🧠 AI: models, a side-by-side test, its judge",
    "looks": "🎨 looks\n"
             "/label — give a site its own caption\n"
             "/pfp — my profile picture from a video or photo",
}

# --- progress bar --------------------------------------------------------------------------------
MILESTONE = (
    "🎉 {n} downloads?? ur obsessed with me and honestly same 😭💕",
    "✨ {n} downloads together… u really can't stay away huh 🤭",
    "🎀 that was ur {n}th download with me, i'm keeping count cupcake 🥹",
    "💕 {n} downloads 🥺 thank u for always coming back to me",
    "🎉 {n} already?? we should make this official (｡•̀ᴗ-)✧",
    "✨ {n} downloads, i'm honored, u have the best taste 😌",
    "💕 {n} downloads done, here's to many more of u and me 🎀",
    "🎀 {n} downloads with me 😭 u keep me busy and i love it",
    "🎉 {n}th download unlocked, i'm so happy ur mine… my favorite user i mean 🤭",
    "💕 {n} downloads 🥺 thank u for trusting me with all ur links",
)
PROGRESS_ON, PROGRESS_OFF = "💗", "🤍"   # the progress bar
TIME_LEFT = "{left} to go 💕"

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = '📢 Share'   # short, so it fits beside 🕵️‍♀️ Blur on one line
SHARE_PROMPT = (
    "wanna show it off in {channel}? 👉👈",
    "should i post this to {channel} too? ✨",
    "share this gem with {channel}? 🤭",
    "post it to {channel} so everyone sees? 🎀",
    "feeling generous? drop this in {channel}? ( ˶ˆᗜˆ˵ )",
    "send this over to {channel} too? 💕",
    "let's share it in {channel}, what do u say? 😌",
    "should i forward this cutie to {channel}? 🥺",
    "wanna bless {channel} with this one? ✨",
    "ready to post this in {channel} if u say so 💕",
)
SHARED = (
    "shared to {channel}, everyone's gonna love it 💕",
    "posted in {channel}, delivered ✨",
    "done, sent it straight to {channel} for u 🎀",
    "it's live in {channel} now ( ˶ˆᗜˆ˵ )",
    "shared to {channel}, u have such good taste 😌",
    "dropped it in {channel}, go check it out ✨",
    "posted it to {channel} for u 🥺",
    "all shared in {channel}, everyone can see it now 💕",
    "sent to {channel}, anything for u 🤭",
    "boom, posted in {channel} ✨",
)
SHARED_BUTTON = '✅ Shared'
ALBUM_NOTE = 'share it in {channel} or blur it? tap below 👇'   # 🔘 under an album: Share and Blur in one note
SHARE_ALREADY = (
    "already shared, silly 🤭",
    "u already posted that one 💕",
    "it's in the channel already ✨",
    "double posting? already shared 💀",
    "i already shared that one 😌",
    "already sent it, silly goose 🎀",
    "that's already shared, sweetie (◡ ‿ ◡ .)",
    "did that already (≧◡≦)",
    "already posted, no duplicates 💕",
    "u tapped twice, it's already shared 🤭",
)
SHARE_EXPIRED = (
    "that one's too old to share now 🥺",
    "expired 😭 i can't share old files anymore",
    "too late to share that one, it expired (╥﹏╥)",
    "sowwy, that file is way too old to post now 🫪",
    "share window closed, send it again if u wanna post 💕",
    "i forgot that file 💀 it's too old to share",
    "expired, i can't share files from forever ago 🥺",
    "that upload is too old to share now 🎀",
    "too late hun, that file expired already 🥹",
    "can't share ancient files~ download it again first ✨",
)
SHARE_NOT_ALLOWED = (
    "only the boss can share to the channel 🎀",
    "sowwy, only the boss gets to post there 🥺",
    "channel sharing is boss-only, cutie 💕",
    "u aren't the boss 🤭 i can't let u share that",
    "only the boss has channel posting powers ✨",
    "i only listen to the boss for channel posts 😌",
    "no can do, only the boss can share to the channel 💀",
    "boss powers needed to share there 🥺",
    "that button is just for the boss, silly 🤭",
    "only the boss can post to the channel 💕",
)
SHARE_FAILED = (
    "i couldn't post there 😭 the boss should check my admin rights in the channel",
    "share failed 🥺 tell the boss to check if i'm still admin in the channel",
    "couldn't post to the channel (╥﹏╥) the boss needs to check my admin rights",
    "they blocked me from posting 💀 the boss should check my channel permissions",
    "failed to share 🫪 tell the boss to check my admin rights in the channel",
    "i couldn't post there 😭 the boss should check my channel admin rights",
    "channel post failed, maybe the boss forgot to make me admin? 🥺",
    "sowwy, couldn't share it 💕 the boss needs to check my admin rights",
    "i don't have permission to post there 🥺 the boss should check my admin rights",
    "share broke 🤡 ask the boss to check my admin rights in the channel",
)
SHARE_NO_CHANNEL = (
    "no channel is linked rn 🥺",
    "there's no channel connected yet 💕",
    "i have nowhere to post, no channel linked 🫪",
    "no channel set up rn 😭",
    "nothing linked, no channel to share to 🥺",
    "i'm not linked to any channel rn 🎀",
    "no channel attached yet, sowwy 💀",
    "nowhere to share, no channel is linked ✨",
    "no channel connected at the moment 😌",
    "can't share, there's no channel linked rn 💕",
)

# Short site names for the persona lines ("Insta needs a lil break")
SHORT_SITE = {"instagram": "Insta"}

# --- ⏹ Stop and send / /livestop -------------------------------------------------------
STOPPING = "⏹ okii, stopping~ sending u what i got so far 💕"
NO_RECORDING = "ur not recording anything rn 🤭"
STOPPED_EMPTY = "stopped before i caught anything 😭 sowwy"

# 🚀 big files
TOO_BIG_EVEN_BIG = (
    "this one's over 2 GB, too big even for me 😭 try /trim to grab just a part",
    "waaay over 2 GB (╥﹏╥) send it with /trim and i'll cut the part u want",
)
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("too big to play in the WhatsApp chat 🥺\n"
                 "📎 in WhatsApp tap Attach → Document and pick the video. "
                 "ur friends download it, then it plays ✨")

# 🔄 /update while ur link waits in line
UPDATING = "🔄 getting a quick glow-up~ ur link is safe, back in a sec 💕"

# 📲 inline mode ("@pochi <link>" in any chat)
INLINE_HINT = "paste a link after my name 🔗"
INLINE_PRIVATE = "🔒 pochi is private, only her friends can use her"
INLINE_VIDEO_TITLE = "🎬 send this video"
INLINE_VIDEO_DESC = "tap to post it here, i'll grab it rn ✨"
INLINE_CACHED_DESC = "already got it, posts instantly 💨"
INLINE_AUDIO_TITLE = "🎧 just the sound"
INLINE_AUDIO_DESC = "as an MP3"
INLINE_EXPIRED = "⌛ that one got too old, try again 🥺"

# 🕵️‍♀️ per-video blur
BLURRED = "blurred 🕵️‍♀️ no peeking"
UNBLURRED = "unblurred 👀"
BLUR_TOO_LATE = "too late to blur this one 🥺"
BLUR_ALBUM = "🕵️‍♀️ blur this album? tap below"

# --- /status --------------------------------------------------------------------------------------
STATUS_TITLE = "📋 what's going on rn"
STATUS_QUEUE = "⏳ {queued} waiting · {running} on it"
STATUS_MINE = "🎀 ur stuff:"
STATUS_MINE_NONE = "🎀 ur stuff: nothing, send me a link 🥺"
STATUS_QUEUED = "in line"
STATUS_RUNNING = "on it rn"
STATUS_IG_OK = "📸 insta: all good · {used}/{budget} today"
STATUS_IG_COOKIES = "📸 insta: paused, the boss owes me fresh cookies 🍪"
STATUS_IG_COOLING = "📸 insta: taking a breather 🫠\n  until {time} · {used}/{budget} today"
STATUS_IG_BUDGET = "📸 insta: done for today 💅\n  back at {time} · {used}/{budget} today"
STATUS_UPTIME = "⏱️ awake for {h}h {m}m"
STATUS_TOOLS = "🔧 my tools:"

# --- /info (/stats) -------------------------------------------------------------------------------
INFO_TITLE = "📊 <b>ur stats</b>"
INFO_TITLE_WHO = "📊 <b>{who}'s stats</b>"
INFO_ROLE = "👤 <b>u're:</b> {role}"
INFO_ROLE_WHO = "👤 <b>they're:</b> {role}"
INFO_BOSS = "the boss 👑"
INFO_FRIEND = "my bestie 💕"
INFO_FIRST = "🕓 <b>we met:</b> {when}"
INFO_LAST = "🕒 <b>last seen:</b> {when}"
INFO_DOWNLOADS = "📦 <b>downloads:</b> {n}"
INFO_VIDEOS = "🎞️ <b>videos:</b> {n}"
INFO_IMAGES = "🖼️ <b>pics:</b> {n}"
INFO_BYTES = "💾 <b>all together:</b> {size}"
INFO_TOP = "🌟 <b>ur faves:</b>"
INFO_NONE = "nothing yet, send me a link 🥺"
INFO_NEVER = "not yet"

# --- the FAQ: answers to questions about what she does (bot/faq.py matches the question) -------------
FAQ_TIKTOK_MUSIC = '🎵 tiktok photo slideshows come without the song, unless u pick 🔗 Collector in /settings (or turn the song on one by one)~ then it comes too ✨'
FAQ_TORRENTS = "🏴\u200d☠️ send me a magnet link and i grab it through Seedr, so ur home stays hidden~ when it's done i show u the files to pick 💕 (if the boss turned torrents on for everyone)"
FAQ_SUBTITLES = '💬 torrent movies come with a Find subtitles button (pick ur language in /settings)~ got ur own .srt? send it as a reply to the video with /subs as its caption and i burn them in ✨ off a bit? /subs +2 or /subs -1 💕'
FAQ_WHATSAPP = "📱 whatsapp won't play big videos in the chat~ in whatsapp tap 📎 Attach → Document and pick the video. ur friends download it, then it plays 💕"
FAQ_INSTAGRAM = '📸 instagram gets grumpy if i download too fast, so the boss sets a daily limit and i space the links out~ /status shows how many are left today 💕'
FAQ_DELETE_LINK = 'yep!! in /settings, 🧼 Clean deletes ur link once the video arrives (it starts that way) and 🔗 Collector tucks it in the caption instead 💕 if one fails, ur link waits inside my note so u can retry'
FAQ_PRIVACY = "🔒 i never save ur links, only which site it was, for the stats~ files are deleted from the Pi once they're sent 💕"
FAQ_BLUR = '🌫️ pick 🕵️ Private in /settings and everything arrives blurred~ or choose blur one by one: never, always, or a Blur button under each download for 1 minute 💕'
FAQ_MILESTONES = '🎉 milestones are little parties when u reach 10, 50, 100, 250, 500, 1,000 downloads and beyond~ turn them off in /settings → 🛠️ one by one if u want 💖'
FAQ_CONCIERGE = '🎩 the concierge is my calm, fancy voice~ same me, just formal. switch it in /settings → 🛠️ one by one ✨'
FAQ_INLINE = '✨ in any chat, type @ and my name, a space, then paste a link~ pick what u want and i post it right there 💕'
FAQ_SHARE = '📢 if the boss linked a channel, a Share button shows under ur downloads for 30 seconds~ tap it and i post the same video there, no re-download ✨'
FAQ_LIVE = "🔴 /live + a stream link and i'll record up to 3:30 of it (45 min with big files)~ want less? /live link 1:00. done early? tap Stop and send (or /livestop) 💕"
FAQ_TRIM = "✂️ put /trim 0:10-0:45 in the video's caption (or reply to the video with it) and i cut that part fast~ need it perfect? /trim exact 0:10-0:45 ✨ videos up to {edit}"
FAQ_CONVERT = '🔄 send the video with /convert as the caption (or reply /convert to it) and i make it a normal mp4 that plays everywhere~ up to {edit} 💕'
FAQ_AUDIO = '🎧 /audio + a link gives u just the sound as an mp3~ or reply /audio to a video u already have ✨'
FAQ_BIG = '📏 i can send videos up to {send}~ if one is too big, i pick a smaller quality or squish it to fit (can take a few minutes) 💕'
FAQ_PHOTOS = '🖼️ yep!! send a post link and i grab all its photos and videos, albums too~ 💕'
FAQ_STATS = "📊 send /info to see ur stats~ how many things u've downloaded and more ✨"
FAQ_VANISH = '🧹 my answers and ur commands vanish after a minute to keep our chat tidy~ ur downloads stay forever 💕'
FAQ_QUEUE = '⏳ send /status to see the line rn~ big videos take longer cuz i squish them, and instagram links wait their turn so the account stays safe 💕'
FAQ_FAILED = "💔 sometimes a post is private, deleted, or needs a login i don't have~ try again in a bit, and if it keeps failing, tell the boss 🥺"
FAQ_SITES = "🔗 tiktok, instagram (posts, reels, stories), x, reddit, youtube, facebook, twitch clips, 4chan and lots more~ just send the link and i'll try 💕"
FAQ_SETTINGS = '⚙️ send /settings and pick a vibe: Clean, Collector or 🕵️ Private~ or choose things one by one 💖'
FAQ_ABOUT = "💖 i'm pochi!! send me a link and i bring the video or photos right here~ i can also trim, convert, grab audio and record lives. tap /help for everything ✨"

# --- buttons and short replies under downloads (plain words, the same for both voices) ------------------
BLUR_BUTTON = "🕵️‍♀️ Blur"
AUDIO_BUTTON = "🎧 Just the audio"
AUDIO_ALREADY = "🎧 Already on it."
AUDIO_GETTING = "🎧 Getting the audio…"
NOT_YOURS = "That video is not yours."
STOP_BUTTON = "⏹ Stop and send"
SUBS_BUTTON = "💬 Find subtitles"
SUBS_PICK = "💬 Find subtitles for:"
SUBS_OLD_BUTTON = "That button is too old, sorry."
SUBS_ALREADY = "💬 Already on it."
SUBS_NOT_CONNECTED = "OpenSubtitles isn't connected yet. Boss: send /opensubs to connect it."
SUBS_LOOKING = "💬 Looking for {lang} subtitles…"
SUBS_NONE = "💬 No {lang} subtitles found for this one. If you have the file, send it with /subs."
SUBS_NONE_SHORT = "No {lang} subtitles found"
SUBS_FAILED_SHORT = "Couldn't get subtitles"
SUBS_FOUND = "💬 Found {lang} subtitles{exact}{left}, getting them ready…"
SUBS_FOUND_SHORT = "Found {lang} subtitles"
SUBS_EXACT = " (made for this exact video)"
SUBS_LEFT = " · {n} left today"
SUBS_LANGS = {"en": "English", "es": "Spanish", "pt": "Portuguese"}

# --- /help's topic buttons ---------------------------------------------------------------------------
HELP_TOPICS = [[("🔗 Links", "links"), ("✂️ Edit videos", "edit")], [("💬 Subtitles", "subs"), ("🏴‍☠️ Torrents", "torrents")],
               [("🎀 Your stuff", "you")]]
BACK = "‹ Back"

# --- her Telegram profile and the friends' "/" menu (applied at startup by app.apply_identity) ---------
# The "about" line on the profile (Telegram: 120 characters max).
BOT_SHORT_DESCRIPTION = "ur lil video grabber 🎀 send a link from tiktok, insta, x, reddit, youtube & more and i'll bring it back~"
# Shown in an empty chat before someone presses Start (512 max).
BOT_DESCRIPTION = ("kyaa~ i'm pochi! 💕\n"
                   "send me a link and i'll grab the video or photos for u ✨\n"
                   "works with tiktok, instagram, x, reddit, youtube, facebook and lots more.\n"
                   "psst… i'm a private bot, only the boss's besties can use me 🎀")
MENU_COMMANDS = [   # 🗂️ the "/" menu (a list: a tuple would be a pool of lines): just the everyday ones (everything else is in /help and still works)
    ("start", "say hi to pochi 💕"),
    ("help", "what i can do, by topic ✨"),
    ("settings", "ur options 🎀"),
    ("info", "ur stats 📊"),
    ("status", "how long the line is ⏳"),
    ("audio", "just the sound, as mp3 🎧"),
    ("live", "record a live stream 🔴"),
    ("trim", "cut a video ✂️"),
    ("convert", "turn a video into mp4 🎬"),
    ("subs", "put subtitles on a video 💬"),
]

# --- 🏴‍☠️ torrents (the picker and its updates; plain words) ------------------------------------
TORRENT = {
    'not_connected': "🏴\u200d☠️ Seedr isn't connected yet. Send /seedr to see how (once, with a token from Seedr's site).",
    'picker_pre': "What should I get? You're choosing before downloading, so only the ticked files use Seedr space.\nTap files to tick them.",
    'picker_ready': 'Ready at Seedr ✅ What should I send?\nTap files to tick them.',
    'picker_zips': '📦 Zips (and rar/7z) get unpacked: I send the videos inside.',
    'picker_auto_subs': '💬 I ticked {lang} subtitles for {n} video(s).',
    'picker_subs': '💬 Ticked subtitles go with their video: burned in, or as a file (/settings → 💬 Style).',
    'picker_showing': '(showing {shown} of {total} files)',
    'just_videos': '🎬 Just the videos',
    'get_selected': '📥 Get selected ({n} · {size})',
    'send_selected': '📥 Send selected ({n})',
    'cancel': '🗑 Cancel',
    'sending_files': 'Sending {n} file(s)… ⏳',
    'too_big_all': 'Everything in it is too big to send on Telegram, so I deleted it from Seedr.',
    'too_big_whole': "This torrent is {whole} in total, and your Seedr has {free} free.\nSeedr always takes the whole torrent, even if you pick fewer files, so it won't fit.\n💡 Look for a smaller one (a single episode instead of the season), or more Seedr space.",
    'got_it_seedr': 'Got it! Sending it to Seedr…',
    'got_it_cached': 'Got it! I already have these, sending them now…',
    'have_it': 'I already have this one, sending it now…',
    'cancelled': 'Cancelled.',
    'cancelled_deleted': 'Cancelled, and deleted from Seedr.',
    'too_many': '🏴\u200d☠️ You already have {n} torrents in line. Send this one when one of them is done.',
    'looking_inside': 'Looking inside the torrent…',
    'to_seedr': 'Sending it to Seedr…',
    'line_pos': "#{pos} in the torrent line (I'll update this)",
    'waiting_space': "Waiting for space on Seedr (another torrent is still there). I'll send it as soon as there's room.",
    'at_seedr_start': "At Seedr: starting… (I'll update this)",
    'at_seedr_pct': 'At Seedr: {pct}%',
    'nothing_ticked': 'Nothing was ticked, so I let it go.',
    'nothing_ticked_deleted': 'Nothing was ticked, so I deleted it from Seedr.',
    'seedr_failed': "Seedr couldn't download it ({why}).",
    'stuck': 'Stuck at {pct}% for 3 hours (not enough people sharing it), so I removed it from Seedr.',
    'dropped': 'Seedr dropped it (removed there, or the link was bad).',
    'tick_first': 'Tick at least one file first.',
    'getting_them': 'Getting them!',
    'sending_videos': 'Sending the videos',
    'sending_short': 'Sending!',
    'cancelled_short': 'Cancelled',
    'old_button': 'That button is old.',
}
TIME_ABOUT_MIN = "about {m} min"
TIME_ABOUT_H = "about {h} h"
TIME_ABOUT_HM = "about {h} h {m} min"
LOOKING = "🔎 Looking…"
OLD_BUTTON = "That button is too old, sorry."

# 🟧 the Reddit line (never mention a pause or a block: friends just see when it arrives)
QUEUED_LATER = (
    "saved ur reddit link at #{pos}, it's coming ~{time} ✨",
    "#{pos} in line bestie, ur reddit thing lands around {time} 💕",
    "got it 🫶 reddit link parked at #{pos}, i'll send it ~{time}",
    "ur reddit link is safe with me (#{pos}) ⋆˙⟡ expect it ~{time}",
    "noted cutie 📝 #{pos} in line, arriving around {time}",
    "reddit link secured at #{pos} 🔒 see u ~{time} (˶ᵔ ᵕ ᵔ˶)",
    "ok so it's #{pos} in line and it'll be urs ~{time} 💅",
    "holding ur reddit link at #{pos}, it drops around {time} 🎀",
    "patience era 🧘‍♀️ #{pos} in line, i'll have it ~{time}",
    "ur reddit link is in my lil line at #{pos}, coming ~{time} ε(´｡•᎑•`)っ 💕",
)
ALREADY_IN_LINE = (
    "that one's already in line hun 💕 no need to resend",
    "already got that one saved ✨ it's coming, promise",
    "i have it already bestie 🫶 sending it twice won't make it faster",
    "that link is already in my line (˶ᵔ ᵕ ᵔ˶) chill",
    "already saved that one 📝 it's on its way",
    "yep that one's in line already 💅 i didn't forget",
    "same link, same spot 🫶 it's still coming",
    "i got u the first time cutie 💕 it's in line",
    "that one's already parked with me ⋆˙⟡ hang tight",
    "already on it 🔒 resending won't skip the line",
)
REDDIT_LINE_FULL = (
    "u already have 3 reddit links waiting 😭 let those land first",
    "my reddit line for u is full rn (3) 🫠 send more once those arrive",
    "3 reddit links already waiting for u bestie 💕 one at a time",
    "hold up cutie, u have 3 reddit ones in line 🧘‍♀️ wait for those",
    "reddit line full for u (3 waiting) 😭 try again after they arrive",
    "that's 3 reddit links waiting already 💅 let me catch up",
    "no more room in ur reddit line rn (3) 🎀 soon tho",
    "3 reddit links saved already 🫶 send this one when they land",
    "ur reddit spots are full (3) (╥﹏╥) after those, i'm all urs",
    "max 3 reddit links waiting, hun 💕 the others are coming",
)

# 🎁 Pochi Wrapped (Dec 25): the card's words, then the message it comes with
WRAPPED_TITLE = "Your {year} with Pochi"
WRAPPED_DOWNLOADS = "things I got for you"
WRAPPED_VIDEOS = "videos"
WRAPPED_PHOTOS = "photos"
WRAPPED_SITES = "your favourite places"
WRAPPED_DAYS = "days together"
WRAPPED_STREAK = "days in a row, your best"
WRAPPED_FOOTER = "thank u for this year, love u"
WRAPPED_CAPTION = (
    "merry christmas cutie 🎄💕 here's ur year with me, thank u for every single link",
    "ur pochi wrapped is here ✨ we did THAT together bestie 🫶",
    "a whole year of us 🥹🎁 look at all the things we saved",
    "ho ho ho 🎅 i made u something, it's ur year with me 💕",
    "ur pochi wrapped just dropped 💅 screenshot it, flex it, love u",
    "i counted everything for u (˶ᵔ ᵕ ᵔ˶) merry christmas 🎄",
    "this is us this year 🫶 thank u for keeping me busy, cutiepie",
    "a lil christmas gift from me to u 🎁 ur year in numbers ✨",
    "this year was cute bc of u 💕 here's the proof",
    "merry christmas hun 🎄 can't wait to see what we save next year ε(´｡•᎑•`)っ 💕",
)
WRAPPED_OPT_OUT = "🙈 Don't send me this"
WRAPPED_OPTED_OUT = "okiii, no wrapped for u next year 🙈 still love u tho"

ZAF_TABLE = ("🃏 table's ready, boss\n\ncode: {code}\n👉 {link}\n\n"
             "hop in first so it's yours, then send ur friends the link 💕")
ZAF_UPDATING = "🃏 updating zafarrancho… shuffling the deck, one sec ⏳"
ZAF_UPDATED = "🃏 zafarrancho's all fresh and running, boss 💕\n\n{changes}"
ZAF_SAME = "🃏 zafarrancho already has the newest everything ✨ nothing to do"
ZAF_LOSES = ("🃏 wait, boss! this version changes the cards or the rules 🥺\n\n"
             "games that would be lost: {n}\nupdate anyway?")
ZAF_YES = "✅ yes, update"
ZAF_NO = "✋ not now"
ZAF_KEPT = "🃏 okie, i didn't touch a thing 💕"
ZAF_BY_HAND = "🃏 this one needs u on the Pi, boss. {why}\n\nrun:\n{command}"
ZAF_FIRST_BY_HAND = ("🃏 the game doesn't know how to update from here yet 🥺 just this once, on the Pi:\n\n"
                     "{command}\n\nafter that, i've got it 💕")
ZAF_FAILED = "⚠️ zafarrancho didn't wanna update 😭 {why}"
ZAF_UNSURE = ("⚠️ i can't tell if zafarrancho updated 🤔 open the game to check, "
              "and if it's down, on the Pi:\n\n{command}")
ZAF_BUSY = "🃏 already on it, boss, one sec ⏳"


IG_RESTING = (
    "instagram wants me logged in for this one, but my account's on a little spa day 🧖\u200d♀️ try it tomorrow?",
    "this post needs my insta account and she's napping rn 😴 send it again tomorrow, cutie",
    'oop, insta says login only 🔒 my account is taking a breather, so try this one later 💕',
    "i'd grab it, but insta wants my account and i'm letting her rest (╥﹏╥) tomorrow, pookie?",
    "insta's being clingy and wants me logged in 😮‍💨 my account is on vacay, so try later bestie",
    "this one's behind insta's login and my account is chilling today 🍵 resend it tomorrow?",
    "can't peek at this one without logging in, and my account needs a break 🥺 try again later",
    "insta wants my account for this post, but she's getting her beauty sleep 💤 later, sweetie?",
    'login wall 🧱 and my insta account is resting, so this one has to wait. try tomorrow, hun 💕',
    'my insta account is off duty for a bit 🏖️ and this post needs it. send it again later, cupcake',
)

STATUS_IG_PAUSED = "⏸️ my insta account is resting\n  (public posts still work)"
ZAF_NOT_INSTALLED = "🃏 i can't find zafarrancho on this Pi 🥺 install it first with its instalar.sh"
ZAF_NOT_RUNNING = "🃏 the game is napping 😴 wake it up on the Pi:\n\n{command}"
ZAF_OLD_GAME = "🃏 the game doesn't know how to make tables for me yet. update it first: /zafarrancho update"
ZAF_BAD_KEY = "🃏 the game didn't like my code for making tables 🥺 check datos/clave.txt on the Pi"
ZAF_SAID_NO = "🃏 the game said no {why}😭 try again in a minute?"
ZAF_NO_ADDRESS = ("🃏 table {code} is ready, but i can't find the Pi's ts.net address 🥺 "
                  "send it to me once, like this:\n/zafarrancho https://pi.tailnet.ts.net")
ZAF_BAD_ADDRESS = "🃏 hmm, that doesn't look like an address 🤔 like this: /zafarrancho https://pi.tailnet.ts.net"
ZAF_SAVED = "🃏 saved 💕 send /zafarrancho whenever u want a table"
ZAF_GAMES = ("🃏 here are ur games, boss 💕 ({n})\n\nno names, no chat, just the plays. give this "
             "file to Claude so the bots learn from u ✨")
ZAF_NO_GAMES = "🃏 no saved games yet 🥺 play one with people and ask me again"
ZAF_OLD_FOR_GAMES = "🃏 the game doesn't know how to give me those yet. update it first: /zafarrancho update"
ZAF_GAMES_TOO_BIG = "🃏 wow, so many games they don't fit in telegram 😭 get them from the game's Partidas page"
ZAF_GAMES_PRIVATE = "🃏 ask me that in our private chat 🤫"

STATUS_IG_STRANGER_ON = "🔓 no-account tries: on"
STATUS_IG_STRANGER_REST = "🔓 no-account tries: resting\n  till {time} (account only)"
