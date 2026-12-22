"""🧳 Everything a friend reads lives in the voice files, so a language can translate all of it."""
import re
from pathlib import Path

from pochi.text import messages as M, normal, pochi

ROOT = Path(__file__).resolve().parents[2] / "pochi"
LOOSE = {   # friend-facing words that used to be written right in the code
    "bot/blur.py": ["🕵️‍♀️ Blur"],
    "bot/audio_button.py": ["🎧 Just the audio", "🎧 Already on it.", "🎧 Getting the audio"],
    "findsubs.py": ["💬 Find subtitles", "That button is too old", "That video is not yours", "💬 Already on it",
                    "OpenSubtitles isn't connected", "💬 Looking for", "💬 No ", "💬 Found", "Found ", "Couldn't get"],
    "bot/status.py": ["⏹ Stop and send"],
    "text/messages.py": ["🔗 Links", "✂️ Edit videos", "‹ Back"],
}
NAMES = ["BLUR_BUTTON", "AUDIO_BUTTON", "AUDIO_ALREADY", "AUDIO_GETTING", "NOT_YOURS", "SUBS_BUTTON", "SUBS_PICK",
         "SUBS_OLD_BUTTON", "SUBS_ALREADY", "SUBS_NOT_CONNECTED", "SUBS_LOOKING", "SUBS_NONE", "SUBS_NONE_SHORT",
         "SUBS_FAILED_SHORT", "SUBS_FOUND", "SUBS_FOUND_SHORT", "SUBS_EXACT", "SUBS_LEFT", "STOP_BUTTON",
         "HELP_TOPICS", "BACK"]


def test_the_code_no_longer_holds_friend_facing_words():
    for path, words in LOOSE.items():
        src = (ROOT / path).read_text(encoding="utf-8")
        for w in words:
            assert not re.search(r'(?<!"")"' + re.escape(w), src), (path, w)   # a string, not a docstring


def test_both_voices_have_them():
    for mod in (pochi, normal):
        for name in NAMES:
            assert hasattr(mod, name), (mod.__name__, name)


def test_faq_answers_live_in_both_voices():
    from pochi.bot import faq
    for topic in faq.TOPICS:
        for mod in (pochi, normal):
            assert hasattr(mod, f"FAQ_{topic.name.upper()}"), (mod.__name__, topic.name)
    src = (ROOT / "bot/faq.py").read_text(encoding="utf-8")
    assert not re.search(r"Topic\([^)]*,\s*\"[^\"]*\",\s*\"[^\"]*\"\s*,", src)   # no answers left in faq.py


def test_her_profile_and_menu_words_live_in_her_voice_file():
    from pochi.bot import identity
    src = (ROOT / "bot/identity.py").read_text(encoding="utf-8")
    assert "kyaa~ i'm pochi" not in src and "say hi to pochi" not in src
    assert identity.DESCRIPTION == pochi.BOT_DESCRIPTION and identity.SHORT_DESCRIPTION == pochi.BOT_SHORT_DESCRIPTION
    assert identity.USER_COMMANDS == list(pochi.MENU_COMMANDS)
    assert identity.ADMIN_COMMANDS[:len(pochi.MENU_COMMANDS)] == list(pochi.MENU_COMMANDS)
