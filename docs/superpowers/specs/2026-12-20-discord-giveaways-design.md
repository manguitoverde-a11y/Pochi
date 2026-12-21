# Discord: giveaways 🎉

## Intent
Let trusted members of a server run giveaways that Pochi draws fairly, so hosts can't fudge winners and
winners are pinged next to the host who owes the prize.

## Goals
- `/giveaway start prize time winners [role] [min_days]`: Pochi posts it with a 🎉 reaction; people join by
  reacting. At the end she picks winners at random among valid entries and announces them.
- Only roles the server allows can start one (Discord's own per-command permissions: hidden from everyone
  but admins until a role is added in Server Settings → Integrations → Pochi).
- `/giveaway end`, `/giveaway reroll`, `/giveaway cancel` for the host (or anyone with Manage Server).
- Survives restarts and `/update`: giveaways are saved and finished on time when Pochi comes back.

## Non-goals
Paying prizes, entry by button or message, bonus entries, giveaways in DMs.

## Anti-goals
- A winner who breaks the rules (missing role, too new), a bot, or the host.
- @everyone/@here or role pings from a prize name. Only the winners and the host are pinged, once.
- A giveaway lost or drawn twice after a restart.

## Approaches
- **Discord's command permissions (picked):** no Pochi setting to keep in sync; server admins manage it.
- A Pochi `/giveaway-roles` setting: more to build and store, and duplicates what Discord already offers.

## Decided
- Commands are a group (`/giveaway start|end|reroll|cancel`): Discord can't have `/giveaway` and
  `/giveaway end` side by side. end/reroll/cancel act on the newest matching giveaway in that channel.
- Time: like `30m`, `2h`, `1d`, `1h30m`; 1 minute to 30 days. Winners 1–20. Prize up to 200 characters.
- Rules are checked at the draw (role, days since joining). Members are looked up one by one (no extra
  "Server Members" switch needed).
- Saved in Pochi's database (kv `discord_giveaways`); ended ones kept 7 days for rerolls, then dropped.
- A loop checks every 15 s for giveaways past their end time.

## Privacy
Only Discord IDs (server, channel, message, host, winners) are saved, never names or entries. Logs say
"Discord: giveaway drawn, 1 winner(s) from 12 entries", nothing else.
