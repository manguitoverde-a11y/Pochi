# Discord: moderation round (logs, scam guard, actions, warnings, purge, edit log, raid guard, welcome, live alerts)

## Intent
Moderators act through Pochi so actions are anonymous in public, recorded in private, and consistent. Pochi
catches compromised accounts posting scam links before people click them.

## Decided with the owner
- Public log never names the moderator ("@mango was kicked. Reason: too much drama"). The private log does.
- The corner's case note shows why / when / what now, not who sent them.
- Scam links: deleted on sight (plus the same message in other channels from the last minutes); the account is
  sent to the corner automatically ("looks like your account was compromised"). No timeout (they couldn't
  write in their thread) and no self-service role restore (the hacker holds the account).
- All 7 extras: /kick /ban /timeout, warnings (3 → corner), /purge, private edit/delete log, raid guard,
  welcome message, live alerts (TikTok, Twitch, Kick).

## My calls
- Logs: `/modlog private #ch`, `/modlog public #ch`, `/modlog off`. Public: corner, release, kick, ban,
  timeout, warn, scam. Private: all of that + moderator, edit/delete log, raid alerts, auto-mod details
  (scam sites written defanged: `dlscord-gift[.]com`).
- Moderators and admins are never acted on by the scam guard. Actions refuse admins, bots, Pochi, people
  above her role, and the moderator themself.
- Kick/ban: Pochi DMs the person the reason first (best effort). Ban can delete 0–7 days of messages.
  Timeout: 1 minute to 28 days (Discord's limit).
- Warnings: kept per person; every 3rd warning sends them to the corner. `/warnings @user` lists them
  (moderators only, private).
- Purge: the user's last N (1–100) messages within the channel's last 500.
- Edit/delete log: from Discord's own message cache (what Pochi saw since she started); bots and Pochi's own
  deletions are skipped.
- Raid guard: 10 joins within 60 s → invites paused (needs Manage Server; if missing, only the alert) and a
  private-log alert; `/raid off` turns invites back on.
- Welcome: `/welcome #ch [rules #ch]`, `/welcome off`; a short line in Pochi's voice.
- Server Members Intent: used when switched on; without it Pochi runs without welcome/raid guard and tells the
  boss once. Someone who leaves the corner by leaving the server goes straight back in when they rejoin.
- Live alerts: `/livealerts add <channel link> [#ch] [@role]`, remove, list. Checked every 3 minutes with
  streamlink (no keys). One alert per stream; 10 minutes offline before the next one counts as new.

## Privacy
Only Discord IDs, warning reasons and live channel links (public streamer pages) are saved. Logs on the Pi say
what kind of action happened, never names, IDs or message text. Message text only ever goes to the server's
own private log channel.
