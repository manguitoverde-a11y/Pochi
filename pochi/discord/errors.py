"""🎮 Discord errors that the Telegram side needs to know about (without importing discord.py)."""


class BadToken(Exception):
    """Discord refused the bot token."""
