# Settings vibes + Spanish Pochi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A dummy-proof /settings ("pick a vibe") and a boss switch that makes Pochi speak Spanish to everyone.

**Architecture:** Vibes are a pure module over the existing prefs (stored values unchanged). Menu copy lives in
`text/menus.py`, one table per language. Spanish adds `text/pochi_es.py` and `text/normal_es.py`; `messages.py`
looks up (voice, language), where the language is one bot-wide value the boss sets (kv `language`).

**Tech Stack:** Python 3.11+, aiogram 3, SQLite kv, pytest (anyio).

**Spec:** `docs/superpowers/specs/2026-12-21-settings-vibes-and-spanish-design.md`

## Global Constraints

- Stored prefs keep their values: `delete_link` "1"/None→delete, "0"→keep, "caption"; `spoiler` "0"/None→off, "1"→always, "ask"; `tiktok_music` "1"/"0".
- Vibes: 🧼 Clean = delete, off, music off (default) · 🔗 Collector = caption, off, music on · 🕵️ Private = delete, always, music off. Anything else = 🛠️ Custom.
- Vibes never touch subtitles, persona, use_name, milestones.
- Settings copy: plain words, same for both voices, in the boss's language. No pop-ups after a tap: the screen says what changed.
- Language: one bot-wide value, `"en"` (default) or `"es"`, set only by the boss in 👑 Boss → 🌐.
- Spanish Pochi: tú, lowercase with accents, ¿¡ mostly skipped, ≤3 emojis, ≤1 diminutive and ≤1 slang word per line, boss = "el patrón", flirty never sexual, never jealous.
- Banned in Spanish: neta, chido, güey, mae, pura vida, diay, pana, chamo, boludo, pa'. No `x`/`@` gender endings. No gendered adjective about the user.
- Spanish Concierge: usted, no "!" or "~", 2–3 lines per pool, boss = "el patrón".
- Boss-only screens, logs, weekly report and Discord stay English.
- While language is "es", the AI writes and serves no lines.
- Telegram callback data ≤ 64 bytes.
- Workflow: TDD, full suite rc==0 before each commit, commit trailer as in earlier commits, plain-ASCII log lines.

## Review Focus

1. Someone on spoiler "ask" (per video) opens /settings → home shows 🛠️ Custom, and tapping 🧼 Clean sets blur to never (pinned in Task 1).
2. An old user with `delete_link="0"` and nothing else set → Custom (keep ≠ any vibe), not Clean (Task 1).
3. AI lines (English) must never reach a Spanish chat, even if today's batch was written before the switch (Task 4).
4. A job queued in English that finishes after the switch speaks Spanish from then on and never crashes on a missing name (Task 4: lookups fall back to English for a name the Spanish file lacks).
5. A tap on an old menu button from before the update (`pref:spoiler`, `persona:next`) still works or answers quietly, never errors (Task 3).

---

### Task 1: Vibes (pure logic)

**Files:**
- Create: `pochi/bot/vibes.py`
- Modify: `pochi/bot/prefs.py` (setters)
- Test: `tests/bot/test_vibes.py`

**Interfaces:**
- Produces: `VIBES: dict[str, dict]` keys `"clean"|"collector"|"private"`, each `{"link": str, "spoiler": str, "music": bool}`;
  `vibe_of(link: str, spoiler: str, music: bool) -> str` (a vibe key or `"custom"`);
  `async apply_vibe(prefs, user_id: int, vibe: str) -> None`;
  `async current_vibe(prefs, user_id: int) -> str`.
- Produces on `Prefs`: `async set_link_mode(uid, mode: str)`, `async set_spoiler(uid, mode: str)`, `async set_flag(uid, key: str, on: bool)`.

- [ ] **Step 1: Write the failing tests**

```python
def test_each_vibe_is_recognised_and_anything_else_is_custom():
    assert vibe_of("delete", "off", False) == "clean"
    assert vibe_of("caption", "off", True) == "collector"
    assert vibe_of("delete", "always", False) == "private"
    assert vibe_of("delete", "ask", False) == "custom"
    assert vibe_of("keep", "off", False) == "custom"

async def test_new_people_are_clean_and_old_off_switch_is_custom(db):
    p = Prefs(db)
    assert await current_vibe(p, 5) == "clean"
    await db.pref_set(6, "delete_link", "0")
    assert await current_vibe(p, 6) == "custom"

async def test_applying_a_vibe_sets_only_its_three_settings(db):
    p = Prefs(db)
    await p.next_sub_style(5); await p.set_flag(5, "milestones", False)
    await apply_vibe(p, 5, "private")
    assert (await p.link_mode(5), await p.spoiler_mode(5), await p.get(5, "tiktok_music")) == ("delete", "always", False)
    assert await p.sub_style(5) == "burn" and await p.get(5, "milestones") is False
    await p.next_spoiler(5)   # always → ask
    await apply_vibe(p, 5, "clean")
    assert await p.spoiler_mode(5) == "off"
```

- [ ] **Step 2:** `python3 -m pytest tests/bot/test_vibes.py -q` → FAIL (no module `pochi.bot.vibes`).
- [ ] **Step 3:** Implement the module and the three `Prefs` setters, writing the stored values from Global Constraints.
- [ ] **Step 4:** Same command → PASS; full suite rc==0.
- [ ] **Step 5:** Commit `🧼 Vibes: Clean, Collector, Private (or Custom)`.

### Task 2: Menu copy and views

**Files:**
- Create: `pochi/text/menus.py`
- Modify: `pochi/bot/prefs.py` (replace `settings_view`, `PAGES`, `POPUPS`, `LABELS`, `popup`; keep `boss_view`)
- Test: `tests/bot/test_menus.py` (rewrite), drop the old switch/pop-up tests in `tests/bot/test_prefs_sharing.py` and `tests/text/test_personas.py` that pin the old screens

**Interfaces:**
- Produces: `menus.t(key: str, **fields) -> str` reading `messages.language` (Task 4 adds it; until then `"en"`); `menus.TABLE: dict[str, dict[str, str]]` with `"en"` filled.
- Produces in `prefs.py`:
  `home_view(vibe: str, is_boss: bool) -> tuple[str, rows]`;
  `list_view(state: dict) -> tuple[str, rows]` where `state` = `{"link","spoiler","music","sub_lang","sub_style","persona","use_name","milestones"}`;
  `question_view(key: str, state: dict) -> tuple[str, rows]` for keys `link|spoiler|music|subs|style|name|milestones`;
  `done_text(key: str, value: str) -> str` (the sentence shown after a pick);
  callback data: `vibe:<key>`, `set:list`, `set:home`, `q:<key>`, `a:<key>:<value>`.

- [ ] **Step 1: Write the failing tests**

```python
def test_home_lists_three_vibes_with_a_tick_on_the_current_one():
    text, rows = home_view("collector", is_boss=False)
    labels = [r[0][0] for r in rows]
    assert labels[:3] == ["🧼 Clean (the usual)", "✅ 🔗 Collector", "🕵️ Private"]
    assert labels[3] == "🛠️ Choose things one by one" and "👑" not in "".join(labels)
    assert "Clean:" in text and "Collector:" in text and "Private:" in text

def test_custom_shows_on_home_without_a_tick():
    text, rows = home_view("custom", is_boss=True)
    assert "🛠️ Custom" in text and not any(r[0][0].startswith("✅") for r in rows)
    assert rows[-1][-1] == ("👑 Boss", "boss:open")

def test_list_shows_each_answer_in_words():
    _, rows = list_view(STATE)          # STATE: delete/off/False/es/attach/pochi/True/True
    assert rows[0][0] == ("🧹 Your link · Deleted", "q:link")

def test_a_question_has_full_sentence_answers_and_a_tick():
    text, rows = question_view("link", STATE)
    assert "what should I do with the link" in text
    assert [r[0][0] for r in rows[:3]] == ["✅ Delete it, keep the chat clean",
                                           "🔗 Delete it, but put it in the caption", "📌 Leave it in the chat"]
    assert rows[-1][0] == ("‹ Back", "set:list")

def test_every_callback_fits_telegram():
    for view in (home_view("clean", True), list_view(STATE), *(question_view(k, STATE) for k in KEYS)):
        assert all(len(d.encode()) <= 64 for row in view[1] for _, d in row)
```

- [ ] **Step 2:** Run `tests/bot/test_menus.py` → FAIL.
- [ ] **Step 3:** Write `menus.TABLE["en"]` (copy from the spec and the mockups, plain words; home title "⚙️ How should I send your stuff?") and the four view functions. Delete `POPUPS`/`popup` and the old `settings_view` once Task 3 no longer calls them (same commit as Task 3 if simpler).
- [ ] **Step 4:** PASS; full suite rc==0.
- [ ] **Step 5:** Commit `🗂️ Settings screens: vibes home, list, one question each`.

### Task 3: Settings routes

**Files:**
- Modify: `pochi/bot/routes_settings.py`
- Test: `tests/bot/test_settings_routes.py` (aiogram glue: `pytest.importorskip("aiogram")`; runs on CI)

**Interfaces:**
- Consumes: Task 1 `apply_vibe`, `current_vibe`, setters; Task 2 views, `done_text`.
- Produces: handlers for `vibe:`, `set:list|home`, `q:`, `a:`; old `pref:`, `persona:next`, `sublang:next`, `substyle:next` answer with `cb.answer()` and redraw the new home (no error).

- [ ] **Step 1:** Failing tests: tapping `vibe:private` stores the three values and edits the message to the vibe's confirmation; `a:link:caption` stores "caption" and shows `done_text("link","caption")` above the question; `pref:spoiler` (old button) answers and shows the new home.
- [ ] **Step 2:** Run → FAIL (locally skipped: confirm on CI that they ran and failed, or run with aiogram installed).
- [ ] **Step 3:** Implement; `/settings` sends `home_view(await current_vibe(...), is_boss)`.
- [ ] **Step 4:** Full suite rc==0; push; CI shows the glue tests passed, 0 skipped.
- [ ] **Step 5:** Commit `🗂️ /settings: pick a vibe, or one by one`. Update guide (both tabs) and README settings line.

### Task 4: The bot-wide language

**Files:**
- Modify: `pochi/text/messages.py`, `pochi/text/menus.py`, `pochi/ai/writer.py` (`take`), `pochi/bot/prefs.py` (`boss_view`), `pochi/bot/routes_settings.py`, `pochi/app.py`
- Create: `pochi/text/pochi_es.py`, `pochi/text/normal_es.py` as stubs (module docstring only) so lookups fall back
- Test: `tests/text/test_language.py`

**Interfaces:**
- Produces in `messages.py`: `LANGUAGES = ("en", "es")`; module global `language: str = "en"`;
  `VOICES: dict[tuple[str, str], module]`; `_raw(name)` tries `(persona, language)`, then `(persona, "en")`, then Pochi English.
- Produces: `async load_language(db) -> None` and `async set_language(db, lang: str) -> None` (kv `language`), called at startup and by the boss button `lang:toggle`; `boss_view(..., language: str)` shows `🌐 Language · English|Español`.
- `AiLines.take` returns None when `messages.language != "en"`.

- [ ] **Step 1: Failing tests**

```python
async def test_language_is_english_until_the_boss_switches_and_it_survives_a_restart(db):
    await M.load_language(db); assert M.language == "en"
    await M.set_language(db, "es"); M.language = "en"
    await M.load_language(db); assert M.language == "es"

def test_a_name_missing_in_spanish_falls_back_to_english(monkeypatch):
    monkeypatch.setattr(M, "language", "es")
    assert M.FAILED_PREFIX == "❌ "            # stub file: English fallback, never an error

def test_ai_lines_never_reach_a_spanish_chat(monkeypatch):
    lines = AiLines(engine=None); lines.enabled = True
    lines.ready[("pochi", "THANKED")].append("anytime bestie 🫶")
    monkeypatch.setattr(M, "language", "es"); monkeypatch.setattr(writer, "random", FixedRandom(0.0))
    assert lines.take("pochi", "THANKED") is None
```

- [ ] **Step 2–4:** FAIL → implement → PASS, full suite.
- [ ] **Step 5:** Commit `🌐 Boss picks Pochi's language (English until switched)`.

### Task 5: Friend-facing strings move into the voice files

**Files:**
- Modify: `pochi/text/pochi.py`, `pochi/text/normal.py`, `pochi/bot/faq.py`, `pochi/bot/blur.py`, `pochi/bot/audio_button.py`, `pochi/bot/sharing.py`, `pochi/subs/findsubs.py` (or wherever 💬 Find subtitles lives), `pochi/bigfiles.py` (WhatsApp row), `pochi/bot/identity.py`
- Test: `tests/text/test_no_loose_strings.py`

**Interfaces:**
- Produces: every friend-facing label as an `M.NAME` constant in both voice files; FAQ answers as `M.FAQ_<TOPIC>`; Telegram command descriptions and bot description as `M.CMD_<NAME>`, `M.BOT_DESCRIPTION`, `M.BOT_SHORT_DESCRIPTION` (identity reads them).

- [ ] **Step 1:** Inventory: `grep -rn '"[^"]*[a-zA-Z]\{3,\}[^"]*"' pochi/bot/{blur,audio_button,sharing,faq,identity}.py pochi/bigfiles.py pochi/subs/` and list each friend-facing string in the commit message. Failing test: a list of those modules contains no button label literal (assert each known label, e.g. `"🕵️‍♀️ Blur"`, now comes from `M`), and FAQ answers come from `M.FAQ_*`.
- [ ] **Step 2–4:** FAIL → move strings (English wording unchanged) → PASS, full suite.
- [ ] **Step 5:** Commit `🧳 Friend-facing labels live with her voices`.

### Task 6: Spanish Pochi

**Files:**
- Modify: `pochi/text/pochi_es.py` (full), `pochi/text/menus.py` (`TABLE["es"]`)
- Test: `tests/text/test_spanish.py`

**Interfaces:**
- Consumes: Task 4 lookup, Task 5 names.
- Produces: `pochi_es` with every upper-case name `pochi` has (strings and pools).

- [ ] **Step 1: Failing guard tests**

```python
def test_spanish_pochi_has_every_message_with_the_same_blanks(): ...   # names, {fields}, must_keep tokens
def test_spanish_pochi_pools_have_ten_unique_lines(): ...
def test_no_regional_slang_no_x_or_at_endings():
    for line in all_lines(pochi_es):
        assert not re.search(r"\b(neta|chido|g[üu]ey|mae|pura vida|diay|pana|chamo|boludo|pa')\b", line.lower())
        assert not re.search(r"\w[x@]\b", re.sub(r"\{\w+\}|/\w+", "", line))
def test_no_gendered_adjective_about_the_user():
    for line in all_lines(pochi_es):
        assert not re.search(r"\b(est[áa]s|eres|qued[óo]|ya est[áa]s)\s+(list|lind|bonit|guap|cansad)[oa]s?\b", line.lower())
def test_she_says_patron_and_uses_tu():
    text = " ".join(all_lines(pochi_es)).lower()
    assert "patrón" in text and "usted" not in text and " jefe" not in text
def test_lowercase_and_three_emojis_at_most(): ...
```

- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Write every line by hand in the spec's voice (vocabulary and nicknames from the spec; samples from the brainstorm: queued "te guardé tu lugarcito detrás de los brillitos ✨ (#{pos})", thanked "ay nooo, me vas a poner rojita… de nada amix, tqm 💕", failed "ay perdoncito, ese link vino vacío… ¿me pasas otro porfis? (•́-•̀)"). Then `menus.TABLE["es"]` in plain neutral Spanish (tú).
- [ ] **Step 4:** PASS, full suite.
- [ ] **Step 5:** Commit `🇪🇸 Pochi en español`.

### Task 7: Spanish Concierge, Telegram menu, docs

**Files:**
- Modify: `pochi/text/normal_es.py` (full), `pochi/bot/identity.py` (publish in the bot's language), `pochi/app.py` (re-publish command menu on switch)
- Test: `tests/text/test_spanish.py` (Concierge cases), `tests/bot/test_identity.py`

**Interfaces:**
- Produces: `normal_es` complete; `identity.publish(bot, language)` sets commands, description and short description from `M.CMD_*`/`M.BOT_*` in that language, called at startup and after `lang:toggle`.

- [ ] **Step 1:** Failing tests: Concierge Spanish has every name with the same blanks, uses "usted"/"su" and never "tú"/"te ", no "!" or "~", pools of 2–3, says "patrón"; `publish` with `"es"` sends Spanish descriptions.
- [ ] **Step 2–4:** FAIL → write → PASS, full suite.
- [ ] **Step 5:** Commit `🎩 El Concierge, de usted; el menú de Telegram en español`. Update README (language line), ROADMAP (Spanish AI lines under Next), guide both tabs (🌐 switch in Boss commands). Push, CI green with 0 skipped.
