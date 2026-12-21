# Discord: Pochi the silent embed fixer

## Intent
Make Discord chats with friends nicer to scroll: videos and pictures from X, TikTok, Instagram, Reddit and
others play right in the chat, without anyone doing anything. Discord's own previews for these sites are
broken or missing; "fixer" sites (fxtwitter, tnktok, kkinstagram, rxddit...) give Discord a working preview.

## Goals
- Automatic: every link from a supported site in a server Pochi is in gets a working preview.
- Test before posting: Pochi only posts a fix she has checked shows a real video or picture.
- Silent: no words, no emoji, no personality. A watcher, not a chatter.
- The original link stays visible; the fix only supplies the preview.

## Non-goals
- No downloading or uploading of any kind on Discord.
- No Telegram features (queue, captions, moods, AI) on Discord.

## Anti-goals (failure even if previews work)
- A link, a user ID or the Discord token in a log, a stat, the repo or a backup.
- A broken or empty preview posted by Pochi (worse than no reply).
- Pochi pinging people, or posting more than once for the same message.
- Discord trouble (bad token, outage) affecting the Telegram side.

## Approaches considered
- **A. Reply under the message (picked by the owner).** Pochi replies with the original link as text, the
  fixed link behind it (masked link), and hides the original message's broken preview. Nothing of the
  person's is deleted; needs only Manage Messages for hiding the preview.
- B. Delete and repost as the person via a webhook. Cleanest look, but the message stops being theirs
  (no editing) and it needs more permissions.
- C. Hide the preview and add only a player. Not possible on its own: Discord only plays a preview from a
  link, so it collapses into A.

## Behaviour (decided)
- Reply content, one line per fixed link: `[x.com/user/status/123](https://fixupx.com/user/status/123)`.
  No mention ping (allowed mentions: none). The original message's embeds are suppressed.
- Sites Discord already previews well (YouTube...) are left alone. Links the person wrapped in `< >`
  (Discord's "no preview") or inside spoilers `|| ||` are left alone. At most 5 links per message.
- Short links (vm.tiktok.com, reddit `/s/`) are opened first (address checked: never the home network).
- Testing: open the fixed link as Discord's preview reader does (Discordbot user agent), ~3 s timeout, first
  64 KB; it passes if the page has an og:video / twitter:player / og:image tag. On failure, try the site's
  next fixer; if all fail, stay silent.
- A fixer that fails 3 times in a row is skipped for 30 minutes (in memory).
- Deleting the original message deletes Pochi's reply (remembered in memory, last 1,000).
- Bots' messages (Pochi's included) are ignored. Servers only (not DMs).

## Privacy and secrets
- Logs: "Discord: fixed 1 X link" style, site names only. No links, no user, server or channel names.
- The token is stored like Seedr's: `secrets/discord.json`, chmod 600, added to the log redactor, never in
  backups. It is sent to Pochi on Telegram (`/discord token ...`, boss only), and that message is deleted
  first.

## Builder's calls (mine, can be changed)
- Runs inside the Pochi process on the Pi as a second "front door" (discord.py), started only when a token
  is saved; errors stay on the Discord side and the boss gets one Telegram note.
- Turned on with `/discord` (like `/seedr`), with a 🔌 Disconnect button, listed in the boss's help and "/" menu.
- Fixer list (first that passes the test wins): X → fixupx, fxtwitter, vxtwitter; TikTok → tnktok, vxtiktok;
  Instagram → kkinstagram, instagramez; Reddit → rxddit, vxreddit; Bluesky → fxbsky, bskx; Threads →
  fixthreads; Twitch clips → fxtwitch; Pixiv → phixiv; Tumblr → tpmblr.
