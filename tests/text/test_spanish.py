"""🇪🇸 Pochi en español: the same messages as in English, in her sweet neutral Latin American voice (tú),
and the Concierge de usted. The voice rules are the boss's (docs/superpowers/specs/2026-12-21-...)."""
import re
import string

import pytest

from pochi.ai.writer import NEVER, emoji_count, must_keep
from pochi.text import menus, normal, normal_es, pochi, pochi_es
from pochi.text.spanish_rules import (BROKEN, ENGLISH_PET_NAMES, GENDERED_AT_USER, MASCULINE_AT_USER, MORE_REGIONAL, OK_X,
                                      REGIONAL, problem)

BRANDS = r"TikTok|Instagram|YouTube|Reddit|Twitch|Kick|Seedr|Telegram|WhatsApp|OpenSubtitles|VLC|MX Player|Discord|X\b"


def fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def texts(mod):
    return {k: v for k, v in vars(mod).items() if k.isupper() and isinstance(v, (str, tuple, dict, list))}


def lines_of(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, dict):
        return [v for v in value.values() if isinstance(v, str)]
    return [d for _, d in value] if value and isinstance(value[0], tuple) and len(value[0]) == 2 \
        and isinstance(value[0][1], str) and not isinstance(value[0][0], tuple) else []


def all_lines(mod):
    return [line for v in texts(mod).values() for line in lines_of(v)]


@pytest.mark.parametrize("en, es", [(pochi, pochi_es), (normal, normal_es)])
def test_every_message_exists_in_spanish_with_the_same_blanks(en, es):
    e, s = texts(en), texts(es)
    assert set(e) - set(s) == set(), "missing in Spanish"
    assert set(s) - set(e) == set(), "only in Spanish"
    for k, v in e.items():
        if isinstance(v, (str, tuple)):
            want = fields(v if isinstance(v, str) else v[0])
            for line in lines_of(s[k]):
                assert fields(line) == want, (k, line)
            keep = must_keep(lines_of(v))
            for line in lines_of(s[k]):
                assert all(t in line for t in keep), (k, line, keep)
        elif isinstance(v, dict):
            assert set(s[k]) == set(v), k
            for key, text in v.items():
                if isinstance(text, str):
                    assert fields(s[k][key]) == fields(text), (k, key)


def test_spanish_pochi_pools_have_ten_unique_lines():
    for k, v in texts(pochi).items():
        if isinstance(v, tuple) and len(v) >= 10:
            es = getattr(pochi_es, k)
            assert isinstance(es, tuple) and len(es) >= 10 and len(set(es)) == len(es), k


def test_no_regional_slang_no_x_or_at_endings_and_no_gendered_adjectives_at_the_user():
    for mod in (pochi_es, normal_es):
        for line in all_lines(mod):
            low = line.lower()
            assert not re.search(REGIONAL, low), line
            words = re.findall(r"[a-záéíóúñ@]+", re.sub(r"\{\w+\}|/\w+", "", low))
            assert not [w for w in words if "@" in w.strip("@")], line            # lind@, list@
            assert not [w for w in words if w.endswith(("x", "xs")) and w not in OK_X], line   # lindx, todxs
            assert not re.search(GENDERED_AT_USER, low), line


def test_she_says_patron_uses_tu_and_never_usted():
    text = " ".join(all_lines(pochi_es)).lower()
    assert "patrón" in text and "usted" not in text and "jefe" not in text
    assert " boss" not in text.replace("👑 boss", "")


def test_the_concierge_says_usted_never_tu_and_stays_calm():
    for k, v in texts(normal_es).items():
        for line in lines_of(v):
            low = f" {line.lower()} "
            assert not re.search(r"\b(tú|tienes|quieres|puedes|mándame|dime)\b", low), (k, line)
            assert "!" not in line and "~" not in line, (k, line)
        if isinstance(v, tuple):
            assert 2 <= len(v) <= 3, k
    assert "patrón" in " ".join(all_lines(normal_es)).lower()


def test_spanish_pochi_is_lowercase_with_her_emoji_rules():
    for k, v in texts(pochi_es).items():
        if not isinstance(v, tuple):
            continue
        for line in v:
            assert emoji_count(line) <= 3 and not any(n in line for n in NEVER), (k, line)
            rest = re.sub(r"\{\w+\}|/\w+|[KMG]B\b|MP[34]|" + BRANDS, "", line)
            assert not re.search(r"[A-ZÁÉÍÓÚÑ]", rest), (k, line)


def test_the_settings_menus_have_spanish_too():
    assert set(menus.TABLE["es"]) == set(menus.TABLE["en"])
    for key, text in menus.TABLE["en"].items():
        assert fields(menus.TABLE["es"][key]) == fields(text), key
    home = menus.TABLE["es"]["home"].lower()
    assert "usted" not in home and "tu " in home or "tus " in home




def test_no_masculine_words_aimed_at_the_user_or_mixed_regions_or_english_pet_names():
    for mod in (pochi_es, normal_es):
        for line in all_lines(mod):
            low = line.lower()
            assert not re.search(MASCULINE_AT_USER, low), line
            assert not re.search(MORE_REGIONAL, low), line
            assert not re.search(ENGLISH_PET_NAMES, low), line
            assert not any(b in low for b in BROKEN), line
    for text in menus.TABLE["es"].values():
        assert "quemad" not in text.lower() and "uno por uno" not in text.lower(), text


def test_the_concierge_says_difuminar_not_blur():
    for name in ("BLURRED", "UNBLURRED", "BLUR_TOO_LATE", "BLUR_ALBUM"):
        assert "blur" not in getattr(normal_es, name).lower(), name


def test_every_saved_spanish_line_passes_the_rules_her_ai_must_follow():
    for mod in (pochi_es, normal_es):
        for line in all_lines(mod):
            assert problem(line) is None, line


def test_pet_names_with_a_gender_are_caught():
    """'querida' or 'guapo' at the user: the boss keeps gender out of it (her AI wrote 'de nada querida')."""
    assert problem("de nada querida 💖") == "gendered at the user"
    assert problem("hola guapo") == "gendered at the user"


def test_more_ways_of_gendering_the_user_are_caught():
    """'no te quedes callada' (her AI wrote it): adjectives after estar/quedarse/sentirse/ser."""
    for line in ("no te quedes callada", "¿estás preocupado?", "quédate tranquila", "no seas tímido",
                 "te sientes cansada"):
        assert problem(line) == "gendered at the user", line
    assert problem("el video quedó listo para ti") is None              # things, not the user


def test_an_opened_exclamation_or_question_must_be_closed():
    """'¡me abrumó, bestie, eres magia pura ✨' (her AI): ¡ without !"""
    assert problem("¡me abrumó, bestie, eres magia pura ✨") == "unclosed ¡ or ¿"
    assert problem("¿lo mando otra vez") == "unclosed ¡ or ¿"
    assert problem("¡listo! ¿otro?") is None and problem("me lo mandas otra vez?") is None


def test_vos_is_regional_pochi_uses_tu():
    """'siempre por vos' (her AI): voseo is regional; neutral Spanish uses tú."""
    for line in ("lindura, siempre por vos", "vos sos lo máximo", "¿qué querés?", "mirá esto"):
        assert problem(line) == "regional slang", line
    assert problem("¿qué quieres ver?") is None and problem("mira esto") is None


def test_a_slash_gender_ending_is_gendered_at_the_user():
    """'otro intento, lindurito/a?' (her AI)."""
    assert problem("otro intento, lindurito/a?") == "gendered at the user"
    assert problem("bienvenidos/as") == "gendered at the user"
    assert problem("usa /trim o /convert") is None
