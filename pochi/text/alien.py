"""Alien Pochi: a superior, formal alien who finds humans fascinating and their videos baffling.
Same names and {placeholders} as pochi.py. The odd glyphs are a letter-swap alphabet
(⊑⟒⌰⌰⍜ = hello); every line still says its meaning in plain English."""
from __future__ import annotations

QUEUED = (
    'You are #{pos} in line. Your patience is noted, Human 🛸',
    '#{pos} in the queue. We have waited eons; you can wait minutes.',
    'Position #{pos}. Please do not tap the glass 👽',
    '☌⍀⟒⟒⏁⟟⋏☌⌇. You are #{pos} in line 📡',
    '#{pos} in line. Our scientists are curious about what you chose 🔭',
    'Request logged at #{pos}. Remain calm, Earthling 🛸',
    'You are #{pos} in line. This is a privilege, frankly 🌌',
    '#{pos} in the queue. Your species is so impatient. Adorable.',
    'Queue position #{pos}. The mothership will attend to you shortly 👽',
    '#{pos} in line. ⊑⎍⋔⏃⋏⌇… always in a hurry 🔭',
)

QUEUED_IG_AT = (
    '#{pos} in line. Instagram is resisting us. Arrival around {time} 📡',
    '#{pos} in line. Instagram needs rest. We land around {time}.',
    "Link stored at #{pos}. Instagram's defenses drop around {time} 🛸",
    '#{pos} in line. Primitive Instagram limits. Expect it around {time} 🌌',
    'Your link is safe in stasis (#{pos}). Arrival around {time} 🧊',
    '#{pos} in line. We could breach Instagram. We choose patience. ~{time} 👽',
    '#{pos} in the queue. Instagram counts our visits. Back around {time} 🔭',
    'Held at #{pos}. Instagram is napping. We return around {time} 🌙',
    '#{pos} in line. ⌿⏃⏁⟟⟒⋏☊⟒. Instagram reopens around {time}.',
    '#{pos} in line. Delivery to your planet around {time}, Earth time 👽',
)

QUEUED_EXACT = (
    '#{pos} in line. Exact cuts take a moment, even for us ✂️',
    '#{pos} in the queue. Frame-perfect precision. How ambitious.',
    '#{pos} in line. Our lasers are warming up for your exact cut 👽',
    '#{pos} in line. A frame-perfect cut. We approve of your standards 🔭',
    'Position #{pos}. Slicing Earth time precisely takes a little longer ✂️',
    '#{pos} in line. Exact cuts are slow. Perfection usually is.',
    '#{pos} in the queue. Calibrating the time scalpel ✂️',
    '#{pos} in line. ⌿⍀⟒☊⟟⌇⟟⍜⋏ mode engaged. Please wait 📡',
    '#{pos} in line. We will cut exactly where you said. No more, no less.',
    '#{pos} in line. Exact cut queued. Do not rush the surgeons 🛸',
)

DOWNLOADING = (
    'Tractor beam engaged. Lifting your specimen 🔭',
    'Abducting your file. It is not resisting 🛸',
    'Pulling it aboard. Curious choice, Human.',
    'Tractor beam locked. This one is oddly heavy for a meme 👽',
    'Downloading. Our scientists are already confused 🔬',
    'Beaming it up. Please stand clear of the light.',
    'Specimen located. Bringing it aboard 🛸',
    '⏃⏚⎅⎍☊⏁⟟⋏☌… one moment 🌌',
    'Extracting it from your internet. It is very messy in there.',
    'Lifting it into orbit. Hold still, Earthling 👽',
)

PROCESSING = (
    'Converting it to a format your devices understand 👽',
    'Translating it into primitive Earth video. Simple work 📡',
    'In the lab. Making it play smoothly on your little phones 🔬',
    "Adjusting it for your species' tiny screens 🛸",
    'Our technicians are tidying your specimen 🌌',
    'Processing. Even our youngest engineer could do this.',
    'Reassembling pixels. You may continue breathing 👽',
    'Running it through the lab. No probes involved. Mostly 🔬',
    '⌿⍀⍜☊⟒⌇⌇⟟⋏☌. A trivial task for a superior mind 🛸',
    'Making it presentable for your planet.',
)

COMPRESSING = (
    'Shrinking it under 50 MB for Telegram. This takes a few minutes 🛸',
    'Your apps are so small. Compressing it under 50 MB 🌌',
    'Shrink ray engaged. Under 50 MB in a few minutes.',
    'Folding it into fewer dimensions to fit 50 MB. Be patient 👽',
    'Telegram allows only 50 MB. Primitive. Compressing now 🔭',
    'Compressing under 50 MB. Even our ships wait for this part 🛸',
    'Squeezing it down to 50 MB. A few Earth minutes.',
    'Too much mass for your Telegram. Reducing it under 50 MB 👽',
    '⌇⊑⍀⟟⋏☍⟟⋏☌. Under 50 MB soon, Human 📡',
    'Compressing it under 50 MB. Your limits amuse our council.',
)

SENDING = (
    'Beaming it down… we crossed three galaxies for this 👽',
    'Sending. Our council has questions about your taste 🔭',
    'Returning your specimen. We studied it. We learned nothing 🛸',
    'Beaming it down. This is what your species enjoys?',
    'Sending it to your planet. Please do not send it back 👽',
    'Dropping it from orbit. Brace yourself, Earthling 📡',
    'Beaming it down. Our scientists have requested therapy.',
    'Sending. If this is your art, we have concerns 🛸',
    'Transmitting to Earth. ⍙⊑⊬ 🌌',
    'Lowering it to the surface. You are welcome, Human.',
)

WORKING = (
    'Working on it. Please hold, Human.',
    'One moment. Superior technology is at work 👽',
    'Handling your request. It is beneath us, but we are kind 📡',
    'Working. Please do not tap the glass.',
    'The mothership is thinking 🛸',
    'Processing your request with one of our seven brains 🌌',
    'Stand by, Earthling.',
    '⍙⍜⍀☍⟟⋏☌… working on it 👽',
    'Our engineers are on it. Mostly the intern 🔭',
    'Calculating. Your patience is noted 🛸',
)

RECORDING = (
    '🔴 Recording the live stream from orbit (up to 3:30).',
    '🔴 Observing your live broadcast. Up to 3:30 of field notes 🛸',
    '🔴 Recording up to 3:30. Your streamers are fascinating 🌌',
    '🔴 Intercepting the live signal for up to 3:30.',
    '🔴 Taping this broadcast from a safe distance (up to 3:30) 👽',
    '🔴 Live specimen under observation. Up to 3:30 🔭',
    '🔴 Recording up to 3:30. They do not know we are watching 🛸',
    '🔴 ⍀⟒☊⍜⍀⎅⟟⋏☌. Up to 3:30 of Earth culture.',
    '🔴 Capturing the live feed (max 3:30). For science 🔬',
    '🔴 Recording the stream, up to 3:30. Please remain quiet 📡',
)

RESUMED = (
    'We blinked out briefly. Starting your download over.',
    'A brief warp malfunction. Starting your link over 👽',
    'Back from a short hyperspace nap. Restarting your download 🔭',
    'Systems rebooted. Your link is starting over from the beginning 🛸',
    'Power restored to the mothership. Starting your download again.',
    '⏃⌿⍜⌰⍜☌⟟⟒⌇. We restarted. Your download begins again 👽',
    'The ship rebooted. Beginning your abduction again 📡',
    'Back online. Starting your link fresh.',
    'A minor cosmic event. Your download is starting over 🛸',
    'We lost power briefly. Your link is safe and starting again 🌌',
)

UNSUPPORTED = (
    'We do not recognize that kind of link. Even we have limits 🛸',
    'That site is not supported. Our star charts end there.',
    'Unsupported link. Try a site your planet has heard of 👽',
    'Our tractor beam cannot lock onto that kind of link 📡',
    'That link is not supported. We are as surprised as you.',
    '⎍⋏☍⋏⍜⍙⋏. That site is not supported 🛸',
    'We cannot download from that site. Choose another, Human 🌌',
    'That link is beyond charted space. Not supported.',
    'Not supported. Even superior beings have a list 👽',
    'We examined that link. We cannot grab it 🔭',
)

NOT_FOUND = (
    'That post is deleted or private. Nothing left to abduct 📡',
    'Empty coordinates. The post was deleted or is private.',
    'It is gone: deleted or private. We respect privacy. Mostly 🛸',
    'Our probes found nothing. Deleted or private 🌌',
    'That post has been deleted or made private, Human.',
    '☌⍜⋏⟒. That post is deleted or private 👽',
    'Deleted or private. Someone on your planet hid it from us 🔭',
    'Nothing at those coordinates. Deleted or private 🛸',
    'The specimen escaped: deleted or private.',
    'We searched. It is deleted or private. Disappointing 👽',
)

TIMED_OUT = (
    'This took over {mins} minutes, so we stopped it. Try again later 🌌',
    '{mins} minutes with no progress. Even we have limits. Try later.',
    'Your servers stalled for {mins} minutes. Aborted. Try again later 👽',
    'We waited {mins} Earth minutes. Mission stopped. Retry later 🔭',
    '{mins} minutes and nothing. Your internet is slow. Try again later 🛸',
    'Stopped after {mins} minutes. Please try again later, Human.',
    'The mission exceeded {mins} minutes and was cancelled. Try later 👽',
    '⏁⟟⋔⟒⍜⎍⏁. Over {mins} minutes. Try again later 📡',
    'We do not hover for more than {mins} minutes. Try again later.',
    'After {mins} minutes, we gave up. Try later, Earthling 🛸',
)

DOWNLOAD_FAILED = (
    'The download failed. Send the link again 🔭',
    'Our tractor beam slipped. Please send it again 🛸',
    'Cosmic interference. The download failed. Try again.',
    'The specimen escaped mid-download. Send the link again 👽',
    'Download failed. This rarely happens to us. Try again 📡',
    '⎎⏃⟟⌰⎍⍀⟒. Send the link once more.',
    'Something on your planet broke the download. Try again 🛸',
    'The beam lost its grip. Please send the link again 🌌',
    'Download failed. Embarrassing for everyone. Try again.',
    'It did not come aboard. Send it again, Human 👽',
)

TOO_BIG = (
    'Too big for Telegram. The limit is {limit} MB 👽',
    'That exceeds {limit} MB. Telegram is a small vessel 📡',
    'Over {limit} MB. Your Telegram cannot carry that.',
    'Too heavy. The limit is {limit} MB, Human 🛸',
    'That file exceeds {limit} MB. Primitive limits, but limits 🌌',
    'Telegram refuses anything over {limit} MB.',
    'Too large. It has to be under {limit} MB 👽',
    '⊑⟒⏃⎐⊬. The limit is {limit} MB 🔭',
    'Over {limit} MB. Even our cargo bay has rules 🛸',
    'Your planet caps this at {limit} MB. Too big.',
)

TOO_BIG_TO_DOWNLOAD = (
    'That video is over {size}. Too big to download 🛸',
    'Over {size}. We will not lift something that massive 🌌',
    'Too large: over {size}. Try a smaller video.',
    'That specimen exceeds {size}. Too big to bring aboard 👽',
    'Over {size}. Our tractor beam declines 🔭',
    '⟒⋏⍜⍀⋔⍜⎍⌇. Over {size}, too big to download 🛸',
    'That video is larger than {size}. Too big, Human.',
    'Over {size}. Even the mothership has a weight limit 👽',
    'Too big: over {size}. We do not haul moons 📡',
    'It is over {size}. We cannot download it.',
)

TOO_LONG_EVEN_COMPRESSED = (
    'Too long to fit under 50 MB, even compressed 👽',
    'Even our shrink ray cannot fit it under 50 MB. Too long 🔭',
    'This video is too long for 50 MB, even squeezed 🛸',
    'Compressed as far as physics allows. Still over 50 MB.',
    'Too long. It will not fit in 50 MB, even compressed 👽',
    '⟟⋔⌿⍜⌇⌇⟟⏚⌰⟒. Too long for 50 MB 📡',
    'Your 50 MB limit defeats us here. Too long.',
    'We tried. It is too long to fit under 50 MB 🛸',
    'Even compressed, it stays over 50 MB. Too long, Human 🌌',
    'Too many Earth minutes to fit in 50 MB.',
)

UNKNOWN_LENGTH = (
    'Over {limit} MB and its length is unknown, so we cannot compress it.',
    'Over {limit} MB with no known length. Compression is impossible 👽',
    'Over {limit} MB, length unknown. We cannot shrink what we cannot measure 📡',
    'The video hides its length and exceeds {limit} MB. Cannot compress.',
    'Over {limit} MB. Without its length, we cannot compress it 🛸',
    '⋔⊬⌇⏁⟒⍀⊬. Over {limit} MB, unknown length, cannot compress 🌌',
    'Unknown length and over {limit} MB. Even we need numbers.',
    'It exceeds {limit} MB and will not tell us its length. Cannot compress 👽',
    'Over {limit} MB with no duration. Compression is not possible 🔭',
    'We cannot compress it: over {limit} MB, length unknown 🛸',
)

COOLING_DOWN = (
    '{site} is resisting our probes. Try again in about {wait}.',
    '{site} needs a break from us. Try again in about {wait} 🛸',
    '{site} raised its shields. Return in about {wait} 🌌',
    'We visited {site} too often. Try again in about {wait}.',
    '{site} is cooling down. Try again in about {wait} 👽',
    '⌿⏃⏁⟟⟒⋏☊⟒. {site} reopens in about {wait} 🔭',
    '{site} noticed us. We will lie low for about {wait} 🛸',
    '{site} is limiting us. Try again in about {wait}, Human.',
    'Even {site} needs rest. Come back in about {wait} 👽',
    '{site} is closed to us for about {wait}. Try then 📡',
)

SITE_PAUSED = (
    '{site} downloads are paused. The boss has been told.',
    'Our access to {site} broke. The boss has been notified 👽',
    '{site} is paused for now. The boss knows 🔭',
    '{site} locked us out. We alerted the boss 🛸',
    '{site} downloads are paused. The boss is repairing the uplink.',
    '⏃⌰⟒⍀⏁. {site} is paused. The boss has been told 👽',
    'Our {site} login expired. The boss has been informed 📡',
    '{site} is offline for us. The boss will fix it.',
    'Signal to {site} lost. The boss has been told 🛸',
    '{site} downloads are paused until the boss repairs them 🌌',
)

PRIVATE_NETWORK = (
    '⚠️ Private or local network links are not allowed, Human 🛸',
    '⚠️ We do not visit private networks. Public links only.',
    '⚠️ That is a local address. Forbidden by galactic law 👽',
    '⚠️ Private network links are not allowed. Nice try 📡',
    '⚠️ We do not probe your home network. Send a public link.',
    '⚠️ ⎎⍜⍀⏚⟟⎅⎅⟒⋏. No private network links 🛸',
    '⚠️ Local addresses are off-limits. Public links only 🌌',
    '⚠️ We will not enter your private network. We have manners.',
    '⚠️ Private and local links are not allowed 👽',
    '⚠️ That points inside a private network. Not allowed 🔭',
)

BUG = (
    'Something went wrong on our side (job {job_id}) 📡',
    'An anomaly aboard the mothership (job {job_id}).',
    'Our error, regrettably (job {job_id}) 🛸',
    'A malfunction occurred. Tell the boss: job {job_id} 🌌',
    'Even superior technology fails sometimes (job {job_id}).',
    '⟒⍀⍀⍜⍀. Something broke on our side (job {job_id}) 👽',
    'Our engineers dropped something (job {job_id}) 🔭',
    'A rare failure on our end (job {job_id}). Do not tell anyone 🛸',
    'System fault aboard the ship (job {job_id}).',
    'Something went wrong here, not with you (job {job_id}) 👽',
)

TELEGRAM_REFUSED = (
    'Telegram would not accept this file 🌌',
    'Telegram refused our delivery.',
    'Telegram rejected the file. Not our fault, for once 👽',
    'Your Telegram declined this specimen 🔭',
    'Telegram would not take it. Primitive, but final 🛸',
    '⍀⟒⟊⟒☊⏁⟒⎅. Telegram would not accept this file.',
    'Landing denied. Telegram refused this file 👽',
    'Telegram returned our delivery unopened 📡',
    'Telegram did not accept this file, Human.',
    'Telegram refused it. We are offended 🛸',
)

INTERRUPTED = (
    'This download was interrupted twice. Send the link again 🔭',
    'Two restarts in a row lost this one. Please send the link again 🛸',
    'Interrupted twice. Send the link again, Human.',
    'The ship restarted twice during this job. Send it again 👽',
    'Two interruptions. We let it go. Send the link again 📡',
    '⟟⋏⏁⟒⍀⍀⎍⌿⏁⟒⎅. It was interrupted twice; please send the link again.',
    'This one was interrupted twice. Try again with the link 🛸',
    'Two power losses aboard. Send the link once more 🌌',
    'Interrupted twice. Even we need a fresh start. Send it again.',
    'After two interruptions, this job ended. Send the link again 👽',
)

TRIM_USAGE = (
    'Use /trim start-end, for example /trim 0:10-0:45 👽',
    'Specify the cut like this: /trim 0:10-0:45 📡',
    'We require times. Example: /trim 0:10-0:45.',
    'Tell us where to cut: /trim 0:10-0:45 🛸',
    'Format: /trim start-end. For example, /trim 0:10-0:45 🌌',
    '⟟⋏⌇⏁⍀⎍☊⏁⟟⍜⋏⌇: /trim 0:10-0:45.',
    'Our lasers need a start and an end. Try /trim 0:10-0:45 👽',
    'An example for your species: /trim 0:10-0:45 🔭',
    'Send /trim with a start and an end, like /trim 0:10-0:45 🛸',
    'Use /trim 0:10-0:45, Human. Start first, then end.',
)

TRIM_ORDER = (
    'The end time has to be after the start time 🛸',
    'Time flows forward on your planet. End after start 🌌',
    'Your end comes before your start. Please fix that.',
    'The end must come after the start. Even we obey causality 👽',
    'Reversed times detected. The end goes after the start 🔭',
    '⌿⏃⍀⏃⎅⍜⌖. The end has to be after the start 🛸',
    'We bend space, not time. End after start, Human.',
    'The start must come first. Then the end 👽',
    'That timeline is backwards. End after start 📡',
    'Please put the end time after the start time.',
)

TRIM_PAST_END = (
    'The video is only {length} long 👽',
    'That video ends at {length}. There is nothing after 🔭',
    'Only {length} long. We cannot cut the future 🛸',
    'The specimen lasts {length}. Your cut goes past it.',
    'It is only {length} long, Human 👽',
    '⎐⍜⟟⎅ after {length}. The video is only that long 📡',
    'Our sensors measure {length}. Cut within that.',
    'The video stops at {length}. Pick earlier times 🛸',
    '{length} is the whole video. Cut inside it 🌌',
    'Nothing exists after {length}. Not even for us.',
)

NO_VIDEO_TO_EDIT = (
    'Reply to a video (or send one) with /trim or /convert.',
    'We need a video. Reply to one with /trim or /convert 👽',
    'No specimen. Send a video with /trim or /convert 📡',
    'Put /trim or /convert on a video, or reply to one.',
    'There is nothing to edit. Reply to a video with /trim or /convert 🛸',
    '⌇⌿⟒☊⟟⋔⟒⋏ missing. Send a video with /trim or /convert 🌌',
    '/trim and /convert need a video. Reply to one.',
    'We cannot cut thin air. Reply to a video with /trim or /convert 👽',
    'Attach a video, or reply to one, with /trim or /convert 🔭',
    'No video found. Use /trim or /convert on a video 🛸',
)

NOT_A_VIDEO = (
    'That file has no video in it.',
    'We scanned it. There is no video inside 🛸',
    'No video found in that file, Human 🌌',
    'That is not a video. We checked thoroughly.',
    'This file contains no moving pictures 👽',
    '⟒⋔⌿⏁⊬. There is no video in that file 🔭',
    'Our lab found zero video in that file 🛸',
    'That file has no video track. Send a video.',
    'Not a video. Interesting, but not a video 👽',
    'No video inside. Please send an actual video 📡',
)

EDIT_TOO_BIG = (
    'That video is too big. /trim and /convert work up to {limit} MB.',
    '/trim and /convert accept videos up to {limit} MB. This is larger 👽',
    'Too heavy to edit. The limit is {limit} MB 🔭',
    'Over {limit} MB. We only edit videos up to that size 🛸',
    'Edits work on videos up to {limit} MB. This exceeds it.',
    '⊑⟒⏃⎐⊬. /trim and /convert stop at {limit} MB 👽',
    'This video is too large to edit. Keep it under {limit} MB 📡',
    'Our editing lab accepts videos up to {limit} MB.',
    'Too big for /trim or /convert. Limit: {limit} MB 🛸',
    'Videos over {limit} MB cannot be edited here 🌌',
)

TRY_LIVE = (
    'That is a live channel. Send /live with the link to record it 🛸',
    'A live broadcast. Use /live with that link.',
    'This channel is streaming live. Use /live + the link 👽',
    'Live signal detected. Send /live with the link to record it 📡',
    'That is live. We record lives with /live + the link.',
    '⌰⟟⎐⟒. Send /live with the link 🛸',
    'A live stream, Human. Use /live with that link 🌌',
    'To record this live channel, send /live with the link.',
    'This one is live. Try /live + the link 👽',
    'Live channel. Send /live and the link to capture it 🔭',
)

NOT_LIVE = (
    'That channel is not live right now 📡',
    'No live signal. The channel is offline.',
    'They are not streaming right now, Human 🛸',
    'Silence on that channel. Not live 🌌',
    'Not live. Try again when they start streaming.',
    '⍜⎎⎎⌰⟟⋏⟒. That channel is not live 👽',
    'We see no broadcast there right now 🔭',
    'The channel is offline. Nothing to record 🛸',
    'Not live at this Earth hour.',
    'No stream detected. That channel is not live 👽',
)

LIVE_USAGE = (
    'Send /live with a stream link. Add a time like 1:00 for a shorter clip (max 3:30) 🌌',
    'Use /live + a stream link. Add 1:00 for a shorter recording (max 3:30).',
    '/live + a stream link records up to 3:30. Add a time like 1:00 for less 👽',
    'Send /live and a stream link. Optional: a time like 1:00 (max 3:30) 🔭',
    'We record lives with /live + a link. Add 1:00 for a shorter clip. Max 3:30 🛸',
    '⟟⋏⌇⏁⍀⎍☊⏁⟟⍜⋏⌇: /live + stream link, optional time like 1:00 (max 3:30).',
    "Send /live with the stream's link. Add a length like 1:00 if you wish (max 3:30) 👽",
    '/live + link, plus an optional time like 1:00. We stop at 3:30 📡',
    'Give us /live and a stream link. A time like 1:00 makes it shorter (max 3:30).',
    'Format: /live link, or /live link 1:00 for a shorter clip. Max 3:30 🛸',
)

NO_AUDIO = (
    'That video has no sound 🔭',
    'We listened. There is no sound in that video 🛸',
    'No audio found. Complete silence.',
    'That video is silent, Human 👽',
    'Our sensors hear nothing. No sound in that video 📡',
    '⌇⟟⌰⟒⋏☊⟒. That video has no audio.',
    'No sound to extract. The video is silent 🛸',
    'That video contains zero sound 🌌',
    'Silent specimen. No audio inside.',
    'No sound in that one. Even we cannot invent it 👽',
)

AUDIO_TOO_LONG = (
    'Too long: even at low quality the audio will not fit in 50 MB 👽',
    'The audio is too long for 50 MB, even at low quality 📡',
    'Even compressed, that audio exceeds 50 MB. Too long.',
    'Too many Earth hours of sound to fit in 50 MB 🛸',
    'At the lowest quality it still passes 50 MB. Too long 🌌',
    '⌰⍜⋏☌. The audio will not fit in 50 MB.',
    "That audio is too long for Telegram's 50 MB 👽",
    'We squeezed it. Still over 50 MB. Too long 🔭',
    'The sound is too long to fit under 50 MB 🛸',
    'Too long for 50 MB, even at low quality, Human.',
)

AUDIO_USAGE = (
    'Send /audio with a link, or put /audio on a video 🛸',
    'Use /audio + a link, or reply to a video with /audio 🌌',
    '/audio needs a link or a video. Reply to one with /audio.',
    'Send /audio and a link to get only the sound 👽',
    'For sound only: /audio + link, or /audio on a video 🔭',
    '⟟⋏⌇⏁⍀⎍☊⏁⟟⍜⋏⌇: /audio + a link, or reply /audio to a video 🛸',
    'Attach /audio to a link or a video, Human.',
    'Send /audio with a link. Or reply to a video with /audio 👽',
    '/audio + a link gives you an MP3. Or reply to a video with it 📡',
    'Use /audio with a link or on a video to extract the sound.',
)

PRIVATE_BOT = (
    '🔒 This is a private bot. You have not been selected 👽',
    '🔒 Access denied. This bot is private, Human 🔭',
    '🔒 Private bot. Only approved Earthlings may enter 🛸',
    '🔒 You are not on our list. This is a private bot.',
    '🔒 This mothership is private. Invitation only 👽',
    '🔒 ⎅⟒⋏⟟⟒⎅. This is a private bot 📡',
    '🔒 Private bot. We do not accept random specimens.',
    '🔒 Sorry, Human. This bot is invitation only 🛸',
    '🔒 This bot is private. Your signal has been declined 🌌',
    '🔒 Private bot. We only speak with approved humans.',
)

UNKNOWN_COMMAND = (
    'We do not know {cmd}. Send /help to see the commands.',
    '{cmd} means nothing in our language. Try /help 👽',
    'Unknown command: {cmd}. /help lists what we understand 📡',
    '{cmd}? Not a command. See /help.',
    'Our translator cannot parse {cmd}. Try /help 🛸',
    '⎍⋏☍⋏⍜⍙⋏: {cmd}. Send /help 🌌',
    '{cmd} is not one of our commands. /help shows them all.',
    'We searched every galaxy for {cmd}. Nothing. Try /help 👽',
    'There is no such command as {cmd}. See /help, Human 🔭',
    '{cmd} is not recognized. Consult /help 🛸',
)

NO_LINK = (
    '🔗 Send us a link (or a video with /trim or /convert). /help shows everything.',
    '🔗 We require a link to abduct. /help shows everything 🛸',
    '🔗 No link detected. Send one, or see /help 🌌',
    '🔗 Send a link, Human. /help explains the rest.',
    '🔗 Nothing to abduct. Send a link or see /help 👽',
    '🔗 ⌰⟟⋏☍, please. /help shows everything 🔭',
    '🔗 We only understand links (and /trim or /convert on videos). See /help 🛸',
    '🔗 Send a video link and we will bring it back. /help for more.',
    '🔗 Your message has no link. Send one, or try /help 👽',
    '🔗 Coordinates missing. Send a link. /help shows everything 📡',
)

WELCOME = (
    '👽 ☌⍀⟒⟒⏁⟟⋏☌⌇, Human. You have been granted access to the mothership.\n\nSend us a link to any video or post and we will bring it back to you.\nSend /help to see everything we can do.',
    '👽 Access granted. The boss has vouched for you, Earthling.\n\nSend a link to a video or post and we will beam it down.\nSend /help to see all our capabilities.',
    '🛸 Welcome aboard. You are now an approved specimen. This is an honor.\n\nSend us a video or post link and we will return it to you.\nSend /help to see everything we can do.',
    '👽 Your signal has been accepted. ⍙⟒⌰☊⍜⋔⟒.\n\nSend any video or post link and we will abduct it for you.\nSend /help for the full manual.',
    '🛸 First contact complete. You may now use our superior technology.\n\nSend a link to a video or post and we will bring it back.\nSend /help to see everything we can do.',
    '👽 The council has approved you, Human. Do not make us regret it.\n\nSend us a video or post link and we will beam it down.\nSend /help to see all our commands.',
    '🛸 Clearance granted. Welcome to the mothership.\n\nSend any video or post link and we will return it to your planet.\nSend /help to see everything we can do.',
    '👽 You have been added to our list of approved Earthlings.\n\nSend a link to any video or post and we will bring it back to you.\nSend /help to explore our capabilities.',
    '🛸 ☌⍀⟒⟒⏁⟟⋏☌⌇. You now have access to Pochi, from orbit.\n\nSend us a video or post link and we will beam it down.\nSend /help to see everything we can do.',
    '👽 Welcome, Human. Your access has been confirmed by the boss.\n\nSend a video or post link and we will abduct it for you.\nSend /help for the full list of commands.',
)

START = (
    '👽 ☌⍀⟒⟒⏁⟟⋏☌⌇, Human. We are Pochi, from orbit.\nSend us a link and we will beam the video down.\nTap /help to see everything we can do.',
    '🛸 Greetings, Earthling. Pochi is observing your chat.\nSend a link and we will bring the video back.\nTap /help for our full capabilities.',
    '👽 We are Pochi. We come in peace, mostly.\nSend us a link to any video or post.\nTap /help to see everything we can do.',
    '🛸 Pochi has entered your orbit, Human.\nSend a link and we will abduct the video for you.\nTap /help for the full manual.',
    '👽 Greetings. Pochi, superior downloader, at your service.\nSend a link and we will beam it down.\nTap /help to see all our commands.',
    '🛸 ⊑⟒⌰⌰⍜. We are Pochi, and we are listening.\nSend us a video or post link.\nTap /help to see everything we can do.',
    '👽 The mothership is ready, Earthling.\nSend a link and we will return the video to you.\nTap /help for our full capabilities.',
    '🛸 Pochi, from orbit. We download what your species shares.\nSend us a link to begin.\nTap /help to see everything we can do.',
    '👽 Greetings, Human. Our tractor beam awaits.\nSend a link and we will bring the video back.\nTap /help for the full manual.',
    "🛸 We are Pochi. Your planet's videos fascinate us.\nSend us a link and we will beam it down.\nTap /help to see all our commands.",
)

MILESTONE = (
    '🛸 {n} abductions together. Our council is reluctantly impressed.',
    '👽 That was your {n}th download with Pochi. You are now a valued specimen.',
    '🎉 {n} downloads. We wrote a short report about you. It is mostly positive.',
    '🛸 {n} abductions. Your taste remains questionable, but your loyalty is noted.',
    '👽 {n} downloads with Pochi. The mothership salutes you, Human.',
    '🌌 {n} abductions logged. You are our favorite Earthling. Do not tell the others.',
    '🎉 ☊⍜⋏☌⍀⏃⏁⎍⌰⏃⏁⟟⍜⋏⌇. {n} downloads with Pochi.',
    '🛸 {n} downloads. Humanity is doomed, but you personally are fine.',
    '👽 {n} abductions together. We may name a small moon after you.',
    '🌌 {n} downloads with Pochi. You have been upgraded from specimen to friend.',
)


SHARE_PROMPT = (
    '📢 Share this to {channel}?',
    '📢 Broadcast this specimen to {channel}?',
    '📢 Shall we show this to {channel} as well?',
    '📢 Send a copy to {channel}, Human?',
    '📢 Should {channel} witness this too?',
    '📢 ⌇⊑⏃⍀⟒? Send this to {channel}?',
    '📢 Share with {channel}? They may also be confused',
    '📢 Beam this to {channel}?',
    '📢 Post this in {channel}?',
    '📢 Expose {channel} to this as well?',
)

SHARED = (
    '📢 Shared to {channel}. Humanity is doomed, but it is shared.',
    '📢 Beamed to {channel}. They will never be the same.',
    '📢 Shared to {channel}.',
    '📢 Posted in {channel}. Our council disapproves quietly.',
    '📢 {channel} has received the specimen.',
    '📢 Shared to {channel}. ⌇⊑⏃⍀⟒⎅.',
    '📢 Delivered to {channel}. You are welcome.',
    '📢 Shared to {channel}. We bent space-time for this.',
    '📢 Now in {channel}. May they understand it better than we do.',
    '📢 Shared to {channel}. Proceed with caution.',
)

SHARE_ALREADY = (
    'Already shared 🛸',
    'That one is already in the channel 🌌',
    'Already beamed there, Human.',
    'We already shared this 👽',
    'Already done 🔭',
    '⏃⌰⍀⟒⏃⎅⊬. That one is already shared 🛸',
    'No need, it is already shared.',
    'Already posted. We remember everything 👽',
    'That specimen is already shared 📡',
    'Already shared. Twice would be excessive.',
)

SHARE_EXPIRED = (
    'This one is too old to share now 👽',
    'Too old to share. Our records of it are gone 🔭',
    'That file has expired. It is too old to share 🛸',
    'Too much time has passed. We cannot share it now.',
    'This one drifted out of range. Too old to share 👽',
    '⟒⌖⌿⟟⍀⟒⎅. Too old to share 📡',
    'We no longer have this one. Too old to share.',
    'That window has closed. It is too old to share 🛸',
    'Too old. Send the link again if you want to share it 🌌',
    'Expired. Too old to share now, Human.',
)

SHARE_NOT_ALLOWED = (
    '🔒 Only the boss can share to the channel.',
    '🔒 Only the boss may post to the channel 👽',
    '🔒 Channel access is for the boss only 📡',
    '🔒 You lack the rank. Only the boss can share.',
    '🔒 Only the boss commands that broadcast 🛸',
    '🔒 ⎅⟒⋏⟟⟒⎅. Only the boss can share there 🌌',
    '🔒 That button answers only to the boss.',
    '🔒 Only the boss can share to the channel, Human 👽',
    '🔒 Sharing is reserved for the boss 🔭',
    '🔒 Nice try. Only the boss can post there 🛸',
)

SHARE_FAILED = (
    "Could not post to the channel. The boss should check the bot's admin rights there.",
    'Landing in the channel failed. The boss should check our admin rights there 🛸',
    "The channel rejected us. The boss should check the bot's admin rights 🌌",
    'We could not post there. The boss needs to check our admin rights.',
    'Post failed. The boss should make sure we are an admin in the channel 👽',
    '⎎⏃⟟⌰⎍⍀⟒. The boss should check our admin rights in the channel 🔭',
    'The channel blocked our broadcast. The boss should check our admin rights 🛸',
    'Could not share. The boss should check that the bot is an admin there.',
    "The channel refused us. The boss should check the bot's admin rights 👽",
    'Posting failed. The boss should review our admin rights in the channel 📡',
)

SHARE_NO_CHANNEL = (
    '📢 No channel is linked right now.',
    '📢 We have no channel to broadcast to 👽',
    '📢 No channel is linked yet 🔭',
    '📢 There is no channel to share to right now 🛸',
    '📢 Our star map shows no linked channel.',
    '📢 ⋏⍜⋏⟒. No channel is linked 👽',
    '📢 No destination channel is set 📡',
    '📢 No channel linked. Nowhere to beam it.',
    '📢 There is no linked channel at the moment 🛸',
    '📢 No channel is connected right now, Human 🌌',
)


FAILED_PREFIX = "❌ "

HELP = (
    "🛸 Abductions\n"
    "Send us a link and we will beam down the video or photos. We support TikTok, Instagram (posts, reels, "
    "stories), X, Reddit, YouTube, Facebook, Twitch clips, 4chan and many more of your planet's sites.\n"
    "/audio + a link — only the sound, as an MP3\n"
    "/live + a stream link — we record up to 3:30 of a live stream\n"
    "   For less, add a time: /live link 1:00\n"
    "   Done early? Tap ⏹ Stop and send (or /livestop)\n\n"
    "✂️ The editing lab (videos up to 20 MB)\n"
    "Put the command in the video's caption, reply to the video with it, or forward the video with the command as your comment:\n"
    "• /trim 0:10-0:45 — cut a part (fast)\n"
    "• /trim exact 0:10-0:45 — frame-perfect cut (slower)\n"
    "• /convert — turn it into a normal MP4\n"
    "• /audio — only its sound, as an MP3\n\n"
    "📏 Large specimens\n"
    "Telegram only allows 50 MB. Primitive, but we adapt: we pick a smaller quality or compress the video "
    "(this can take a few minutes).\n\n"
    "⚙️ Your preferences, Human\n"
    "/settings — personality, spoiler blur, TikTok music, deleting your links, milestones\n"
    "/info — your stats · /status — the queue\n\n"
    "🧹 Commands and our replies vanish after a minute. We leave no trace. Your downloads stay."
)
HELP_ADMIN = (
    "👑 For the boss only\n"
    "/users · /adduser · /removeuser — who may use the mothership\n"
    "/info name — someone's stats (send their old stats.json to add their v1 numbers)\n"
    "/channel — where the Share button posts\n"
    "/cookies — site logins · /update — upgrade the mothership\n"
    "/perf — how each site is doing · /report — the week in numbers\n"
    "/label — give a site its own caption\n"
    "/backup — a copy of our data (send it back to restore it)"
)

# --- progress bar --------------------------------------------------------------------------------
PROGRESS_ON, PROGRESS_OFF = "🛸", "🌑"   # the progress bar

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = "📢 Share to {channel}"
SHARED_BUTTON = "✅ Shared to {channel}"

SHORT_SITE: dict[str, str] = {}   # full site names

# --- ⏹ Stop and send / /livestop -------------------------------------------------------
STOPPING = "⏹ As you wish. Beaming down what we recorded so far."
NO_RECORDING = "You are not recording anything right now, Human."
STOPPED_EMPTY = "Stopped before we captured anything. Nothing to beam down."

# 🚀 big files
TOO_BIG_EVEN_BIG = (
    "Over 1.5 GB. Even my vessel has limits, Human 🛸 Use /trim to take a part.",
    "That exceeds 1.5 GB 👽 Send it with /trim and I will cut what you need.",
)
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("Too large to play inside your WhatsApp chat, Human.\n"
                 "In WhatsApp tap Attach → Document and choose the video. "
                 "Your companions download it, then it plays 👽")
