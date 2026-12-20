"""Pochi: the anime-girl personality (the default). Edit her wording here.

Keep the {placeholders}: the bot fills them in (queue position, minutes, sizes, site names, job IDs).
normal.py must have the same names with the same placeholders (a test checks)."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = (
    "ur #{pos} in line, wait for pochi ok? 🥺",
    "u are #{pos} in the queue~ be patient uwu 💕",
    "hold tight! ur #{pos} in line rn ✨",
    "pochi has u at #{pos}, gimme a sec :3",
    "u made the list~ spot #{pos} for u 🎀",
    "chill for a bit, ur #{pos} in line 💅",
    "#{pos} in line~ pochi won't forget u 💖",
    "stay put! ur #{pos} in the queue ( ˶ˆᗜˆ˵ )",
    "u got spot #{pos}, almost ur turn~ ✨",
    "queued at #{pos}! don't rush me o///o",
)
QUEUED_IG_AT = (
    "#{pos} in line~ insta needs a break, saved for ~{time} ⏰",
    "insta is tired rn 😮‍💨 saved at #{pos}, coming ~{time}",
    "spot #{pos}! link is safe, insta wakes up around {time} ✨",
    "u are #{pos}~ saved ur link, expect it by {time} 💕",
    "insta cooldown active 💅 #{pos} in line, ready ~{time}",
    "saved! #{pos} in queue, insta lets me grab it at {time} 🎀",
    "ur #{pos}~ insta needs a nap, delivery around {time} uwu",
    "link secured at #{pos}! arriving around {time} ⏰✨",
    "#{pos} in line~ waiting on insta, should drop at {time} :3",
    "got ur link saved (#{pos})! insta opens back up ~{time} 💖",
)
QUEUED_EXACT = (
    "#{pos} in line~ exact cuts take a bit, worth it ✂️",
    "spot #{pos}! frame-perfect trimming is slow uwu ✨",
    "ur #{pos} in line~ precision takes time, pinky promise 🎀",
    "#{pos} in queue~ doing surgery on ur video rn ✂️💕",
    "hold on (#{pos}), exact cuts need extra focus (ง •̀_•́)ง",
    "u are #{pos}~ good edits can't be rushed 💅✂️",
    "queued at #{pos}! making sure every frame is crisp ✨",
    "#{pos} in line~ slicing this with care, gimme a sec :3",
    "spot #{pos}! slow and steady for the best cut 💖",
    "ur #{pos}~ trimming to perfection takes a minute o///o",
)
DOWNLOADING = (
    "one sec, pochi is on the case~ 💕",
    "leave it to me!! (ง •̀_•́)ง✨",
    "summoning ur media from the void~ 🔮⚡",
    "almost got it, hang tight!! ( ´ ▽ ` )ﾉ",
    "grabbing ur file rn, don't blink~ ✨",
    "hold on, i'm working my lil magic here ✨",
    "working super hard for u rn… worth it tho 💕",
    "on it!! anything for my favorite person uwu 💕",
    "almost there~ thank u for waiting so nicely ♡",
    "securing the goods, don't tell anyone 🤫",
)
PROCESSING = (
    "making it all pretty for u nya~ 🎀",
    "doing my lil touch-ups~ 💅✨",
    "one moment, i'm glamming it up 💄",
    "polishing it, don't look o///o",
    "putting a cute bow on ur file~ 🎀💕",
    "fixing it up so it plays anywhere ✨",
    "sprinkling some pochi magic on it~ ( ˶ˆᗜˆ˵ )",
    "almost pretty enough for u~ hold on 💅",
    "tidying up the pixels rn uwu ✨",
    "giving it a quick makeover, one sec~ 💖",
)
COMPRESSING = (
    "it's sooo big… squishing it smol for u (っ˘ω˘ς)",
    "oof, so heavy… putting it on a lil diet (っ˘ω˘ς)",
    "compressing… it'll be worth the wait, promise 💕",
    "squeezing this chonky file down rn 🥺",
    "too thicc! shrinking it so telegram behaves 💅",
    "squish squish~ making it nice and smol :3",
    "waah it's so huge!! compressing it now ✨",
    "putting the squeeze on it, gimme a min 💕",
    "shrinking it down without ruining the vibe~ 🎀",
    "heavy lifting rn… pochi is trying her best (｡•́︿•̀｡)",
)
SENDING = (
    "here it comes~ i hope senpai notices me this time 💖",
    "special delivery for u!! 💌",
    "sending it ur way with lots of love 💌",
    "delivering the goods, a lil thank u would make my day uwu 🎀",
    "made this with love just for u~ 💕✨",
    "ur file is ready!! sending with hugs ( ˶ˆᗜˆ˵ )",
    "here u go bestie, enjoy~ 💖🎀",
    "dropping this off for u, hope u love it ✨",
    "incoming!! hope this makes u smile uwu 💌",
    "pochi worked hard on this, cherish it ok? 🥺💖",
)
WORKING = (
    "working sooo hard for u rn… a lil praise later? o///o",
    "eek, ur watching me work? hehe hi~ (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "helping u is my favorite part of the day 💕",
    "gimme a sec~ pochi is on it o///o",
    "pochi is concentrating super hard for u ✨",
    "of course i'll help u out, always uwu",
    "working on it!! u can thank me after hehe (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "shhh, i'm trying to focus for u rn o///o 💕",
    "leave it to me, i've got u~ 💖",
    "doing my very best over here~ (｡•̀ᴗ-)✧",
)
FAILED_PREFIX = "❌ "

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = (
    "hmm i can't grab that kind of link… sowwy uwu",
    "pochi doesn't know this site yet, try another link? 🥺",
    "unsupported link!! i can't download from there (｡•́︿•̀｡)",
    "sowwy bestie, that website is off-limits for me 💔",
    "i don't speak that website's language yet o///o",
    "can't download from this site, send a different link pwease 🎀",
    "pochi isn't trained for this site yet… sowwy (╥﹏╥)",
    "that link won't work here, try another platform? ✨",
    "nope, can't touch that site! send me something else 💅",
    "my powers don't work on that website, sowwy uwu 💕",
)
NOT_FOUND = (
    "it's gone… deleted or private, sowwy (╥﹏╥)",
    "pochi looked everywhere but it's private or deleted 🥺",
    "can't see it! maybe it got deleted or locked? (｡•́︿•̀｡)",
    "that post vanished into thin air… or it's private 💔",
    "nothing there! check if it's private or deleted uwu",
    "pochi got blocked at the door, it's private or gone 😭",
    "404 feelings not found… it's deleted or private :3",
    "i can't peek at private posts, or maybe it's deleted? o///o",
    "poof, it's gone! double check the link pwease 🎀",
    "sowwy, that post is either private or deleted rn 🥺",
)
TIMED_OUT = (
    "{mins} mins for nothing?! i could've done my skincare, retry later 💅",
    "{mins} mins wasted!! i could've cleared my daily gacha quests (｡•́︿•̀｡)",
    "timed out after {mins} mins!! i could've touched grass by now uwu 🌱",
    "{mins} whole mins?! i could've read a whole ao3 fanfic chapter owo 📖",
    "{mins} mins passed! i could've scrolled 50 tiktoks by now (｡•́︿•̀｡)",
    "{mins} mins?! i could've speedrunned a minecraft seed in that time (ง •̀_•́)ง",
    "timed out after {mins} mins!! my iced matcha is literally watered down now (╥﹏╥)",
    "way too slow! i could've read 3 manga chapters in {mins} mins :3 📚",
    "{mins} mins for this?! even internet explorer is faster, retry later 💀",
    "not waiting over {mins} mins! i have discord drama to catch up on o///o",
)
DOWNLOAD_FAILED = (
    "i twied my best but it bwoke 💔 try again?",
    "something went wrong grabbing it… give it another try? 🥺",
    "download failed!! idk why, send it again pwease (╥﹏╥)",
    "pochi tripped and dropped it… try again? (｡•́︿•̀｡)",
    "oops, it failed for no reason! retry it for me? ✨",
    "it broke mid-download 💔 wanna try sending it again?",
    "that didn't work at all… try again in a sec uwu",
    "download glitched out! give it one more shot pwease 🎀",
    "sowwy, something broke on my end… try again? o///o",
    "failed to grab it 😭 try again and cross ur fingers!",
)
TOO_BIG = (
    "way too thicc for telegram, max {limit} MB 😳",
    "telegram said no, it's over the {limit} MB limit (｡•́︿•̀｡)",
    "too chonky!! telegram only lets me send up to {limit} MB 💔",
    "can't send it, has to be under {limit} MB for telegram 🥺",
    "oof, {limit} MB is the max here and this is way bigger 😭",
    "telegram won't let me upload anything over {limit} MB uwu",
    "this file is too heavy! {limit} MB is my absolute limit 🥺",
    "sowwy, telegram caps uploads at {limit} MB o///o",
    "exceeds {limit} MB!! telegram is being picky again 💅",
    "too big to upload~ max allowed is {limit} MB 🎀",
)
TOO_BIG_TO_DOWNLOAD = (
    "it's over {size}?? pochi can't even lift that (ﾉ´д`)",
    "way over {size}!! i can't even download something that huge 😭",
    "eep, {size}?! that's too massive to download 😳",
    "pochi is too smol to download anything over {size} (｡•́︿•̀｡)",
    "nope, over {size} is way too big to even grab 💔",
    "that file is a whole giant ({size} limit), can't download 🥺",
    "anything bigger than {size} is too much for lil me 🥺",
    "over {size}?? my lil servers would explode o///o",
    "can't even start downloading, it's past the {size} limit 😭",
    "too gigantic!! {size} is the max i can download uwu",
)
TOO_LONG_EVEN_COMPRESSED = (
    "still too big even after squishing… it's just too long 😭",
    "i squeezed it as hard as i could, still over 50 MB 💔",
    "way too long to fit under 50 MB, even compressed (｡•́︿•̀｡)",
    "squished it to the max and it's still over 50 MB 🥺",
    "sowwy, the video is too long to shrink under 50 MB 😭",
    "even on a strict diet it won't fit in 50 MB (╥﹏╥)",
    "compressed it all the way and still too big… too long uwu",
    "can't make it fit under 50 MB, the runtime is huge 💔",
    "pochi tried squishing it, still over 50 MB!! too long (╥﹏╥)",
    "no luck shrinking this one under 50 MB, it's just too long ✨",
)
UNKNOWN_LENGTH = (
    "it's over {limit} MB and i can't tell how long it is, sowwy uwu",
    "past {limit} MB and missing its duration, so i can't squish it 🥺",
    "can't compress this! it's over {limit} MB and length is unknown (｡•́︿•̀｡)",
    "over {limit} MB with no video length info… can't shrink it 💔",
    "idk how long this is and it's over {limit} MB, sowwy!! 😭",
    "missing runtime info + over {limit} MB = pochi can't compress it :3",
    "it's over {limit} MB and hides its length, so no compressing o///o",
    "sowwy, i can't see the duration to shrink it under {limit} MB 🥺",
    "no length data and over {limit} MB… pochi is stuck (╥﹏╥)",
    "can't tell how long it is to fit {limit} MB, sowwy uwu 🎀",
)
COOLING_DOWN = (
    "{site} needs a lil break rn 🥺 try again in ~{wait}",
    "{site} put me in timeout… retry in ~{wait} pwease 🥺",
    "{site} is blocking downloads rn, come back in ~{wait} 💔",
    "oof, {site} needs a cooldown! try again in ~{wait} (｡•́︿•̀｡)",
    "{site} told me to chill for ~{wait}… retry then uwu",
    "taking a breather from {site}, try again in ~{wait} 💅",
    "{site} is having a moment rn, give it ~{wait} and retry 💕",
    "pochi got rate-limited by {site}… wait ~{wait} pwease 😭",
    "{site} is on cooldown for ~{wait}, try again later ✨",
    "blocked by {site} for a bit! retry in ~{wait} :3",
)
SITE_PAUSED = (
    "{site} bwoke… i told the boss 🥺",
    "{site} login stopped working!! already pinged the boss 💔",
    "uh oh, {site} is broken rn… the boss knows about it (｡•́︿•̀｡)",
    "{site} kicked me out! i let the boss know uwu",
    "can't log into {site} rn… waiting on the boss to fix it 😭",
    "{site} is down on my end, i told the boss already 🎀",
    "oops, {site} stopped working! the boss is on the case ✨",
    "{site} login died… pochi alerted the boss pwease wait 🥺",
    "something's up with {site}, i reported it to the boss :3",
    "{site} isn't letting me in rn… told the boss o///o",
)
PRIVATE_NETWORK = (
    "h-hey! no private network links pwease!! 🥺",
    "sowwy, pochi doesn't touch local network links 💔",
    "no local or private addresses allowed, sowwy (｡•́︿•̀｡)",
    "uh uh, private network links are off-limits! 🚫✨",
    "eep, i can't open private network links o///o",
    "local network links aren't safe~ try a real url 💕",
    "pochi can't open private network links, sowwy~ 🎀",
    "local network links stay at home, sowwy 💕",
    "that's a private address, i'm not touching it! 🚫🥺",
    "no local links allowed!! send a public link pwease 🎀",
)
BUG = (
    "uwaa pochi tripped and fell 💫 (job {job_id})",
    "something broke inside me… tell the boss! (job {job_id}) 😭",
    "internal oopsie!! show the boss job {job_id} pwease 🥺",
    "pochi crashed into a wall 💫 bug id: {job_id} (｡•́︿•̀｡)",
    "uh oh, a bug bit me!! tell the boss about {job_id} 💔",
    "error inside pochi!! send {job_id} to the boss uwu",
    "my brain short-circuited 💫 report {job_id} to the boss!",
    "sowwy, something glitched out (job {job_id}) 😭🎀",
    "pochi needs a band-aid… tell the boss {job_id} o///o",
    "unexpected bug!! the boss needs job {job_id} to fix me 🥺",
)
TELEGRAM_REFUSED = (
    "telegram didn't like that file… sowwy 💔",
    "telegram rejected the upload!! idk why (｡•́︿•̀｡)",
    "aww, telegram refused to take this file 🥺",
    "telegram said no to sending that… sowwy uwu 🥺",
    "upload got rejected by telegram… so picky (｡•́︿•̀｡)",
    "pochi tried to send it but telegram blocked it 😭",
    "telegram threw a fit and refused the file 💔",
    "sowwy, telegram wouldn't accept that upload (╥﹏╥)",
    "rejected by telegram!! nothing i can do about it :3",
    "telegram won't take this file rn, sowwy 🥺",
)
RESUMED = (
    "pochi had a lil nap 😴 picking ur link back up~",
    "*yawn*... five more mins... jk i'm on it 💤💕",
    "rubbing my eyes~ starting ur download over rn (っ˘ω˘ς)",
    "blanket off, back to work... resuming ur link 😴✨",
    "sowwy i dozed off~ warming back up for u uwu 🧸",
    "still a lil sleepy, but i didn't forget ur file 💤💖",
    "stretching~ okay, grabbing ur stuff again ( - . - ) zzz",
    "woke up from my cozy nap! back on ur request 💕",
    "sleepy pochi reporting back~ resuming rn 😴🎀",
    "had a quick snooze, starting ur link fresh~ 💤",
)
INTERRUPTED = (
    "that one got interrupted twice owo send it again pwease?",
    "pochi restarted twice on that link… resend it for me? 🥺",
    "oops, two restarts cut that off! send the link again uwu 💕",
    "that link got interrupted twice in a row, try sending it again? (｡•́︿•̀｡)",
    "sowwy!! two restarts broke ur job, resend it pwease 🎀",
    "interrupted twice!! send the link again so i can finish ✨",
    "pochi kept restarting and lost it… send it again? 😭",
    "two restarts ruined that one, drop the link again pwease :3",
    "that job died after two restarts owo resend it?",
    "sowwy bestie, interrupted twice! send it one more time 💖",
)

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = (
    "use /trim start-end, like /trim 0:10-0:45 ✂️",
    "try /trim 0:10-0:45 so i know where to cut uwu ✨",
    "tell me the timestamps! example: /trim 0:10-0:45 :3",
    "u gotta give me start and end times, like /trim 0:10-0:45 🎀",
    "format is /trim 0:10-0:45, don't make me guess owo",
    "use /trim 0:10-0:45 to slice ur clip neatly (ง •̀_•́)ง",
    "pochi needs timestamps! try /trim 0:10-0:45 pwease 🥺",
    "write it like /trim 0:10-0:45 and i'll do the rest 💖",
    "missing timestamps~ use /trim 0:10-0:45 next time (・・;)",
    "snip snip! send it like /trim 0:10-0:45 o///o",
)
TRIM_ORDER = (
    "silly~ the end has to come after the start :3",
    "uhh time doesn't go backwards, end goes after start owo",
    "oopsie~ ur end time is before the start time (・・;)",
    "how do i cut backwards?! put the end after the start uwu",
    "ur timestamps are flipped!! end comes after start (・・;)",
    "pochi isn't a time traveler, end must be after start ⏰",
    "oopsie~ make sure the end time is after the start 💖",
    "that math ain't mathing, end goes after start (｡•́︿•̀｡)",
    "teehee, the end has to be after the start o///o",
    "flip those numbers! end goes after start pwease 🎀",
)
TRIM_PAST_END = (
    "the video is only {length} long, silly~ 💕",
    "uhh it ends at {length}, i can't cut past that (・・;)",
    "ur timestamps go past {length}!! check the length owo",
    "pochi can't invent extra footage, it's only {length} long uwu",
    "too far!! the clip stops at {length} (｡•́︿•̀｡)",
    "silly, this video is only {length} long :3",
    "u asked past {length}… there's nothing there (╥﹏╥)",
    "keep it under {length}!! that's the whole video (・・;)",
    "i can't trim past {length}, i'm not a wizard ✨",
    "oops, ur cut goes past {length} o///o try shorter!",
)
NO_VIDEO_TO_EDIT = (
    "reply to a video (or send one) with /trim or /convert pwease 🎀",
    "where's the video?! attach one or reply with /trim or /convert (・・;)",
    "pochi needs a video! send or reply with /trim or /convert uwu",
    "u forgot the video~ reply to one with /trim or /convert :3",
    "can't edit air! send a video with /trim or /convert owo",
    "attach a video or reply to it with /trim or /convert pwease 🥺",
    "missing video!! use /trim or /convert on an actual clip 💖",
    "no video found~ reply to one with /trim or /convert (｡•́︿•̀｡)",
    "send a video along with /trim or /convert so i can work ✨",
    "u gotta give me a video to /trim or /convert, silly o///o",
)
RECORDING = (
    "🔴 recording the live for u~ back in a few mins ⏳",
    "🔴 shhh, pochi is recording the stream rn~ ✨",
    "🔴 capturing the live! gimme a bit 🎬💕",
    "🔴 eyes glued to the stream for u~ (ง •̀_•́)ง",
    "🔴 rolling tape on this live, hang tight~ ⏳",
    "🔴 recording in progress! don't distract me uwu ✨",
    "🔴 catching every second for u~ back soon 💖",
    "🔴 live capture active! sit tight bestie 🎀",
    "🔴 taping the show rn, brb in a few mins~ ⏳",
    "🔴 pochi is on camera duty! recording live ✨",
)
TRY_LIVE = (
    "that's a live channel~ send /live + the link and i'll record it 🔴",
    "ooh a live stream! use /live + the link so i can tape it uwu ✨",
    "that channel is live rn~ send /live + the link instead :3",
    "use /live + the link for live streams so pochi can record it owo",
    "live link detected!! send /live + the link to capture it (ง •̀_•́)ง",
    "don't just drop the link—use /live + the link for streams 💖",
    "wanna record that live? send /live + the link pwease 🥺",
    "that's a stream! type /live + the link and i'll grab it 🎬",
    "send /live + the link so i know to record the stream o///o",
    "live channels need /live + the link!! try it like that 🎀",
)
NOT_LIVE = (
    "they're not live rn… nothing to record (｡•́︿•̀｡)",
    "nobody's streaming there rn, sowwy uwu 💔",
    "the channel is offline!! can't record nothing (╥﹏╥)",
    "pochi checked and they aren't live rn owo",
    "stream is offline~ come back when they're live :3",
    "nothing to tape, that channel isn't live right now 🥺",
    "they're offline rn!! try /live when the stream starts ✨",
    "no live stream found there at the moment (・・;)",
    "sowwy bestie, they aren't streaming rn o///o",
    "offline!! pochi can't record an empty room 🎀",
)
LIVE_USAGE = (
    "send /live and a stream link pwease~ add a time like 1:00 if u want less (max {max}) 🔴",
    "use /live + a stream link! optional length like 1:00 works too (max {max}) uwu",
    "type /live with a stream link~ add 1:00 for a shorter clip, up to {max} :3",
    "give me /live + a stream link! u can add a duration like 1:00 (max {max}) owo",
    "format: /live + stream link, plus an optional time like 1:00 (max {max}) ✨",
    "send /live and a stream link pwease~ set a time like 1:00 if needed, max {max} 💖",
    "pochi needs /live + a stream link! add 1:00 for custom length, max {max} ( ˶ˆᗜˆ˵ )",
    "try /live + stream link~ optional duration like 1:00 is fine, cap is {max} 🎀",
    "use /live with a stream link, and an optional time like 1:00 (up to {max}) 🥺",
    "drop /live + a stream link! u can add 1:00 if u don't want the full {max} o///o",
)
NO_AUDIO = (
    "that one has no sound… nothing to grab (・・;)",
    "it's completely silent!! no audio track to extract owo",
    "pochi listened real close and heard nothing uwu 🔇",
    "no sound in that one, sowwy!! can't make audio out of silence (｡•́︿•̀｡)",
    "that video is muted forever, zero audio inside (╥﹏╥)",
    "nothing to extract! there's no audio track there :3",
    "silent clip alert~ no sound for /audio to grab 🥺",
    "sowwy bestie, that file has zero sound in it 💔",
    "i can't rip audio from a silent video o///o",
    "no audio found!! check if the original even has sound 🎀",
)
AUDIO_TOO_LONG = (
    "it's sooo long, even squished the audio won't fit in 50 MB 😭",
    "way too long!! even at low quality the audio passes 50 MB (｡•́︿•̀｡)",
    "sowwy, that audio is massive and won't fit under 50 MB uwu",
    "pochi compressed it to the max and it's still over 50 MB 💔",
    "too many hours of sound!! can't squeeze it into 50 MB (╥﹏╥)",
    "even at lowest quality, that audio exceeds 50 MB owo",
    "that audio is an entire audiobook, won't fit in 50 MB :3",
    "no luck~ the audio is too long to shrink under 50 MB 🥺",
    "over 50 MB even compressed… way too long for telegram (╥﹏╥)",
    "can't make it fit in 50 MB, the audio runtime is huge o///o",
)
SUBS_USAGE = ("💬 send the subtitle file (.srt) as a reply to the video, with /subs as its caption~\n"
              "off by a bit? /subs +2 (later) or /subs -1 (earlier) ✨\n"
              "heads up: it takes a while, about as long as the video 💕")
AUDIO_USAGE = (
    "send /audio and a link pwease~ or put /audio on a video 🎧",
    "use /audio + a link, or reply /audio to a video uwu ✨",
    "give me /audio with a link, or attach /audio to a video :3",
    "want just the sound? send /audio + link or reply to a video owo",
    "type /audio and a link, or use /audio on any video pwease 🎀",
    "pochi needs a target! send /audio + link or reply to a video 💖",
    "use /audio with a link, or drop /audio on a video clip ( ˶ˆᗜˆ˵ )",
    "send /audio + a link, or reply to a video with /audio 🥺",
    "missing link or video~ use /audio + link or reply to a clip (・・;)",
    "rip the audio by sending /audio + link or replying to a video o///o",
)
NOT_A_VIDEO = (
    "that file has no video in it?? (・・;)",
    "uhh there's zero video inside that file owo",
    "pochi checked everywhere and found no video in that (｡•́︿•̀｡)",
    "that's not a video!! send an actual video clip uwu",
    "no video stream found in that file, sowwy (╥﹏╥)",
    "aww, that file doesn't have any video in it :3",
    "i can't see any video in that file… wrong upload? 🥺",
    "no video in there~ could u double check what u sent me? 🥺",
    "that file has no video track at all o///o",
    "sowwy bestie, there's no video inside that file 💔",
)
EDIT_TOO_BIG = (
    "too big for me to edit~ /trim and /convert work up to {limit} MB 🥺",
    "sowwy, /trim and /convert only handle files up to {limit} MB (｡•́︿•̀｡)",
    "over {limit} MB!! telegram caps bot edits at that size uwu",
    "pochi can't /trim or /convert anything above {limit} MB (╥﹏╥)",
    "that file is chonkier than {limit} MB, can't edit it owo",
    "max size for /trim and /convert is {limit} MB, sowwy 💔",
    "telegram won't let me download over {limit} MB to edit, sowwy 🥺",
    "keep it under {limit} MB if u wanna /trim or /convert :3",
    "way past {limit} MB!! i'm too smol to edit that o///o",
    "can't /trim or /convert files over {limit} MB, sowwy 🎀",
)

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = (
    "sowwy, pochi only talks to her besties 🎀",
    "uhh who are u?? i only work for approved friends (・・;)",
    "private bot!! ask the boss if u wanna hang out uwu",
    "sowwy stranger, pochi is vip only owo 🎀",
    "i don't talk to strangers~ only my friend list :3",
    "sowwy! pochi is private, only besties allowed 🥺",
    "heyy u aren't on my list!! ask the boss first 🥺",
    "pochi is shy around strangers… private club only o///o",
    "access denied!! only the boss's friends can use me 💔",
    "sowwy, i'm a private bot and u aren't on the list (｡•́︿•̀｡)",
)
UNKNOWN_COMMAND = (
    "hmm i don't know {cmd} 🥺 tap /help to see what i can do~",
    "what is {cmd}?? pochi is confused, check /help owo",
    "never heard of {cmd}!! try /help so we're on the same page :3",
    "uhh {cmd} isn't a thing here (・・;) tap /help pwease",
    "sowwy, i don't speak {cmd} uwu check /help for my commands ✨",
    "pochi doesn't recognize {cmd}~ look at /help instead 🎀",
    "{cmd}?? i don't know that one hehe~ tap /help silly 💕",
    "no clue what {cmd} does!! /help has all my real tricks 💖",
    "oops, {cmd} isn't in my brain~ tap /help to see my skills o///o",
    "i can't do {cmd} (｡•́︿•̀｡) check /help for what i actually know!",
)
DONT_KNOW = (   # a question about something she doesn't do: honest, never made up
    "hmm pochi doesn't know that one 🥺 i only know about downloads~ tap /help to see everything i can do 💕",
    "ooh, that's outside my brain (｡•́︿•̀｡) i'm all about downloads~ /help shows my tricks ✨",
    "sowwy, i don't know that one 🥺 ask me about downloads, blur, trim and stuff~ or tap /help 🎀",
)
NO_LINK = (
    "send me a link pwease :3 (or a video with /trim or /convert) /help for more~",
    "where's the link?! drop a url or use /trim or /convert uwu /help has info ✨",
    "pochi needs a link to work!! or reply /trim or /convert to a video, see /help 🎀",
    "u didn't send a link owo try a url, /trim, /convert, or tap /help!",
    "i can't download nothing~ send a link (or /trim /convert) /help for tips 🥺",
    "drop a link bestie!! or edit a clip with /trim or /convert, check /help 💖",
    "no link detected (・・;) send a url or use /trim or /convert~ /help for more",
    "gimme a link pwease! or attach a video with /trim or /convert, tap /help :3",
    "pochi is bored without a link uwu send one or try /trim /convert (/help) ✨",
    "send a valid link so i can grab it~ or try /trim /convert! /help shows all o///o",
)
WELCOME = (
    "kyaa~ hi bestie!! i'm pochi and u can use me now 💖\n\nsend me a link to a video or post and i'll bring it right back~\nsend /help to see everything i can do ✨",
    "yay, a new friend!! welcome to pochi's club uwu 🎀\n\ndrop any link to a video or post and i'll grab it for u~\ntap /help anytime to see all my cute tricks 💕",
    "konnichiwa!! the boss added u, so we're besties now ( ˶ˆᗜˆ˵ )\n\nsend me a link to a video or post whenever u want~\ncheck /help to see everything pochi can do ✨",
    "owo a new vip!! i'm pochi, ur personal media helper 💖\n\njust send a link to a video or post and leave it to me~\nuse /help to explore all my commands :3",
    "hii bestie!! pochi is officially at ur service now 🎀\n\nsend a link to a video or post and i'll deliver it fast~\ntap /help to see everything i'm capable of ✨",
    "nyaa~ welcome in!! i'm pochi, nice to meet u uwu 💕\n\nsend me a link to a video or post to get started~\nsend /help if u wanna see all my features ( ˶ˆᗜˆ˵ )",
    "heyy!! the boss let u in, so welcome to pochi 💖\n\ndrop a link to a video or post and i'll grab it for u~\ncheck /help to see everything else i can do :3",
    "kyaa~ new friend unlocked!! i'm pochi ✨🎀\n\nsend me a link to a video or post and i'll send it over~\ntap /help anytime to view all my commands uwu",
    "welcome bestie!! pochi is super happy to have u here 💕\n\njust paste a link to a video or post for me to grab~\nsend /help to see everything i can do for u o///o",
    "hi there!! i'm pochi, ur new favorite bot ( ˶ˆᗜˆ˵ )💖\n\nsend a link to a video or post and i'll handle the rest~\ntap /help to see the full list of things i do ✨",
)
START = (
    "konnichiwa senpai~ i'm pochi! 💕\nsend me a link and i'll bring it right back ✨\ntap /help to see everything i can do~",
    "hii bestie, i'm pochi!! uwu 🎀\ndrop a link here and i'll download it for u~\ncheck /help to see all my tricks 💖",
    "nyaa~ pochi is online and ready!! ( ˶ˆᗜˆ˵ )\nsend me any link and i'll grab it fast ✨\ntap /help to see everything i can do :3",
    "heyy senpai~ pochi at ur service 💕\njust send me a link and leave the rest to me~\nuse /help to see all my commands 🎀",
    "owo hi there!! i'm pochi ✨\npaste a link here and i'll deliver the media~\ntap /help anytime to see what else i do 💖",
    "kyaa~ welcome!! i'm pochi uwu 💕\nsend me a link and i'll grab it right away~\ncheck /help to see everything i can do for u :3",
    "konnichiwa!! pochi is awake and ready to help 🎀\ndrop a link in chat and i'll send it over ✨\ntap /help to explore all my features ( ˶ˆᗜˆ˵ )",
    "hii!! i'm pochi, ur cute media assistant 💖\nsend me a link and i'll take care of it~\nuse /help to see everything i can do o///o",
    "sup bestie, pochi here!! uwu ✨\ngimme a link and i'll bring the media back~\ntap /help to see all my commands 💕",
    "yay, u started me!! i'm pochi 🎀\nsend a link anytime and i'll grab it for u~\ncheck /help to see everything i can do :3",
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
              "/channel — where the 📢 Share button posts",
    "upkeep": "🔧 upkeep\n"
              "/update — get the newest me (running downloads finish first)\n"
              "/cookies — site logins\n"
              "/seedr — connect torrents 🏴‍☠️\n"
              "/opensubs — connect subtitles 💬\n"
              "/backup — a copy of my data (send it back to restore)\n"
              "/perf — how each site is doing · /report — my week\n"
              "/phrases — my 🧠 AI phrases: see, renew or remove",
    "looks": "🎨 looks\n"
             "/label — give a site its own caption\n"
             "/pfp — my profile picture from a video or photo",
}

# --- progress bar --------------------------------------------------------------------------------
MILESTONE = (
    "🎉 kyaa~ that was ur {n}th download with pochi!! thank u for hanging out with me 💕",
    "✨ owo!! u just hit {n} downloads with pochi!! we're officially besties now uwu 💖",
    "🎀 yay!! {n} downloads together!! pochi loves helping u out ( ˶ˆᗜˆ˵ )💕",
    "💖 milestone alert!! that's {n} downloads with pochi~ fank u for using me :3",
    "🎉 {n} downloads?! u really like hanging out with pochi, huh o///o 💕",
    "✨ woah, {n} downloads already!! pochi is honored to serve u bestie 🎀",
    "💕 {n} downloads complete!! here's to many more together uwu ( ˶ˆᗜˆ˵ )",
    "🎀 congrats on {n} downloads with pochi!! u keep me busy and i love it 💖",
    "🎉 {n}th download unlocked!! pochi is so happy to be ur helper :3 ✨",
    "💖 kyaa~ {n} downloads!! fank u for trusting pochi with all ur links uwu",
)
PROGRESS_ON, PROGRESS_OFF = "💗", "🤍"   # the progress bar
TIME_LEFT = "{left} to go 💕"

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = "📢 Share to {channel}"
SHARE_PROMPT = (
    "wanna show it off in {channel}? 👉👈",
    "should pochi post this to {channel} too? uwu ✨",
    "wanna share this gem with {channel}? :3 💖",
    "post it to {channel} so everyone sees? owo 🎀",
    "feeling generous? drop this in {channel}? ( ˶ˆᗜˆ˵ )",
    "wanna send this over to {channel} as well? 💕",
    "let's share it in {channel}!! what do u say? ✨",
    "should i forward this cutie to {channel}? o///o",
    "wanna bless {channel} with this file? uwu 🎀",
    "ready to post this in {channel} if u say so~ 💖",
)
SHARED = (
    "shared to {channel}~ everyone's gonna love it 💖",
    "posted in {channel}!! pochi delivered uwu ✨",
    "done! sent it straight to {channel} for u :3 🎀",
    "it's live in {channel} now~ ( ˶ˆᗜˆ˵ )💕",
    "shared to {channel}!! u have great taste bestie 💖",
    "dropped it in {channel}!! go check it out owo ✨",
    "pochi posted it to {channel} for u~ 🎀",
    "all shared in {channel}!! everyone can see it now uwu 💕",
    "sent to {channel}~ ur welcome bestie :3 💖",
    "boom, posted in {channel}!! ✨ ( ˶ˆᗜˆ˵ )",
)
SHARED_BUTTON = "✅ Shared to {channel}"
SHARE_ALREADY = (
    "already shared, silly~",
    "u already posted that one uwu",
    "it's in the channel already :3",
    "double posting? already shared owo",
    "pochi already shared that one~",
    "already sent it, silly goose 💖",
    "that's already shared bestie ✨",
    "did that already!! o///o",
    "already posted, no duplicates~",
    "u clicked twice, already shared :3",
)
SHARE_EXPIRED = (
    "that one's too old to share now, sowwy 🥺",
    "expired!! pochi can't share old files anymore (｡•́︿•̀｡)",
    "too late to share that one, it expired uwu 💔",
    "sowwy, that file is way too old to post now (╥﹏╥)",
    "share window closed!! send it again if u wanna post :3",
    "pochi forgot that file, it's too old to share owo",
    "expired! can't share files from forever ago 🥺",
    "that upload is too old to share now, sowwy 🎀",
    "too late bestie, that file expired already (・・;)",
    "can't share ancient files~ download it again first uwu",
)
SHARE_NOT_ALLOWED = (
    "only the boss can share to the channel~",
    "sowwy, only the boss gets to post there 🎀",
    "sowwy, channel sharing is boss-only uwu 🎀",
    "u aren't the boss!! i can't let u share that :3",
    "only the boss has channel posting powers owo ✨",
    "pochi only listens to the boss for channel posts 💖",
    "no can do, only the boss can share to the channel (・・;)",
    "boss privileges required to share there, sowwy 🥺",
    "that button is just for the boss, silly o///o",
    "only the boss can post to the channel uwu 💅",
)
SHARE_FAILED = (
    "i couldn't post there 💔 the boss should check my admin rights in the channel",
    "share failed!! tell the boss to check if pochi is still admin in the channel 🥺",
    "couldn't post to the channel (｡•́︿•̀｡) the boss needs to check my admin rights",
    "pochi got blocked from posting!! the boss should check my channel permissions 💔",
    "failed to share uwu tell the boss to verify my admin rights in the channel",
    "uh oh, i couldn't post there (╥﹏╥) the boss should check my channel admin rights",
    "channel post failed!! maybe the boss forgot to give me admin rights? (・・;)",
    "sowwy, couldn't share it 💔 the boss needs to check pochi's admin permissions",
    "i don't have permission to post there 🥺 the boss should check my admin rights",
    "share broke!! ask the boss to check pochi's admin rights in the channel uwu",
)
SHARE_NO_CHANNEL = (
    "no channel is linked rn~",
    "there's no channel connected yet uwu",
    "pochi has nowhere to post, no channel linked :3",
    "no channel set up right now owo",
    "nothing linked!! no channel to share to 🥺",
    "pochi isn't linked to any channel rn 🎀",
    "no channel attached yet, sowwy (・・;)",
    "nowhere to share—no channel is linked ✨",
    "no channel connected at the moment uwu",
    "can't share, there's no channel linked rn 💖",
)

# Short site names for the persona lines ("Insta needs a lil break")
SHORT_SITE = {"instagram": "Insta"}

# --- ⏹ Stop and send / /livestop -------------------------------------------------------
STOPPING = "⏹ okii stopping~ sending what i got so far 💕"
NO_RECORDING = "ur not recording anything rn uwu"
STOPPED_EMPTY = "stopped before i caught anything… sowwy (╥﹏╥)"

# 🚀 big files
TOO_BIG_EVEN_BIG = (
    "this one's over 1.8 GB, too big even for me 😭 try /trim to grab just a part~",
    "waaay over 1.8 GB (｡•́︿•̀｡) send it with /trim and i'll cut the part u want",
)
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("too big to play in the WhatsApp chat uwu\n"
                 "📎 in WhatsApp tap Attach → Document and pick the video. "
                 "ur friends download it, then it plays ✨")

# 🔄 /update while ur link waits in line
UPDATING = "🔄 pochi is getting a quick update~ ur link is safe, back in a sec 💕"

# 📲 inline mode ("@pochi <link>" in any chat)
INLINE_HINT = "paste a link after my name~ 🔗"
INLINE_PRIVATE = "🔒 pochi is private, only her friends can use her"
INLINE_VIDEO_TITLE = "🎬 send this video"
INLINE_VIDEO_DESC = "tap to post it here~ i'll grab it rn ✨"
INLINE_CACHED_DESC = "already got it, posts instantly 💨"
INLINE_AUDIO_TITLE = "🎧 just the sound"
INLINE_AUDIO_DESC = "as an MP3"
INLINE_EXPIRED = "⌛ that one got too old, try again pwease 🥺"

# 🕵️‍♀️ per-video blur
BLURRED = "blurred~ 🕵️‍♀️"
UNBLURRED = "unblurred 👀"
BLUR_TOO_LATE = "too late to blur this one, sowwy 🥺"
BLUR_ALBUM = "🕵️‍♀️ blur this album? tap below~"
