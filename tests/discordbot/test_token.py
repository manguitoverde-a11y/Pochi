"""🎮 Discord: the bot token is kept like every other secret: private file, never in chat."""
import json
import stat

from pochi.discord.token import DiscordToken, parse_token


def test_saved_privately_and_forgotten_completely(tmp_path):
    t = DiscordToken(tmp_path / "secrets" / "discord.json")
    assert t.get() is None
    t.save("abc.def.ghi")
    assert t.get() == "abc.def.ghi"
    assert json.loads(t.path.read_text()) == {"token": "abc.def.ghi"}
    assert stat.S_IMODE(t.path.stat().st_mode) == 0o600
    t.forget()
    assert t.get() is None and not t.path.exists()


def test_a_broken_file_means_no_token(tmp_path):
    t = DiscordToken(tmp_path / "discord.json")
    t.path.write_text("not json")
    assert t.get() is None


def test_token_from_the_command():
    assert parse_token("/discord token abc.def.ghi") == "abc.def.ghi"
    assert parse_token("/discord@SomeBot token  abc.def ") == "abc.def"
    assert parse_token("/discord token") is None and parse_token("/discord") is None
