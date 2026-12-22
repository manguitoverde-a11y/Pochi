"""TelegramApi implemented with aiogram: Telegram's regular cloud Bot API (50 MB up / 20 MB down), or
🚀 Pochi's own local server (big files: 2 GB both ways; files go to it straight from the disk)."""
from __future__ import annotations

import logging
import re
import shutil
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import (TelegramAPIError, TelegramBadRequest, TelegramNetworkError, TelegramRetryAfter,
                                TelegramServerError)
from aiogram.types import (FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaAnimation, InputMediaAudio,
                           InputMediaDocument, InputMediaPhoto, InputMediaVideo, LinkPreviewOptions, Message,
                           ReplyParameters)

from ..core.models import MediaItem
from .download_errors import map_download_error
from .telegram import SLOW_UPLOAD_BPS, PermanentSendError, SentFile, TransientSendError, spoiler_kwargs

log = logging.getLogger(__name__)
CAPTION_MODE = "HTML"   # captions are built as Telegram HTML (text/captions.py)


def upload(path: Path) -> FSInputFile:
    return FSInputFile(Path(path), filename=Path(path).name)


from .video_meta import video_kwargs   # noqa: E402
from ..text.captions import plain   # noqa: E402  (HTML caption -> the same words without tags)


def translate(e: Exception) -> Exception:
    if isinstance(e, TelegramRetryAfter):
        return TransientSendError(float(e.retry_after), str(e))
    if isinstance(e, (TelegramNetworkError, TelegramServerError)):
        return TransientSendError(None, str(e))
    return PermanentSendError(str(e))


def keyboard(rows) -> InlineKeyboardMarkup | None:
    """[[(label, callback_data), ...], ...] -> inline keyboard (None removes it)."""
    if not rows:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=d) for t, d in row]
                                                 for row in rows])


def sent_from(msg: Message, as_document: bool = False) -> SentFile:
    mid = msg.message_id
    if msg.video:
        return SentFile("video", msg.video.file_id, mid, size=msg.video.file_size)
    if msg.photo:
        return SentFile("photo", msg.photo[-1].file_id, mid)
    if msg.animation:
        return SentFile("animation", msg.animation.file_id, mid, size=msg.animation.file_size)
    if msg.audio:
        return SentFile("audio", msg.audio.file_id, mid, size=msg.audio.file_size)
    if msg.document:
        return SentFile("document", msg.document.file_id, mid, size=msg.document.file_size)
    raise PermanentSendError("sent message carries no file")


def _details(item) -> dict:
    """🎬 length, shape and preview of a video (see processors/details.py); the preview is always uploaded."""
    if item is None:
        return {}
    kw = video_kwargs(item)
    if "thumbnail" in kw:
        kw["thumbnail"] = upload(kw["thumbnail"])
    return kw


def _media(kind: str, ref, caption: str | None, parse_mode: str | None, spoiler: bool | None = None, item=None):
    """spoiler: None = the person's setting; True/False = this exact blur (🕵️‍♀️ button). Set here, at creation:
    aiogram's media objects can't be changed afterwards."""
    cls = {"photo": InputMediaPhoto, "video": InputMediaVideo, "audio": InputMediaAudio,
           "animation": InputMediaAnimation}.get(kind, InputMediaDocument)
    kwargs = {"media": ref, "caption": caption, "parse_mode": parse_mode if caption else None, **spoiler_kwargs(kind)}
    if spoiler is not None and kind in ("photo", "video", "animation"):
        kwargs["has_spoiler"] = spoiler
    if cls is InputMediaVideo:
        kwargs["supports_streaming"] = True
        kwargs.update(_details(item))
    return cls(**kwargs)


class AiogramApi:
    def __init__(self, bot: Bot, local: bool = False):
        self.bot, self.local = bot, local   # local: 🚀 Pochi's own server (big files)

    async def edit_media(self, chat_id: int, message_id: int, kind: str, file_id: str, caption: str | None,
                         spoiler: bool, buttons=None) -> None:
        """🕵️‍♀️ The same file again, blurred or not (Telegram can't blur a message after it's sent otherwise)."""
        def media(cap, pm):
            return _media(kind, file_id, cap, pm, spoiler=spoiler)
        try:
            await self.bot.edit_message_media(chat_id=chat_id, message_id=message_id, media=media(caption, CAPTION_MODE),
                                              reply_markup=keyboard(buttons) if buttons else None)
        except TelegramBadRequest as e:
            if caption and "parse entities" in str(e).lower():
                await self.bot.edit_message_media(chat_id=chat_id, message_id=message_id,
                                                  media=media(plain(caption), None),
                                                  reply_markup=keyboard(buttons) if buttons else None)
            elif "not modified" not in str(e).lower():
                raise translate(e) from None

    async def set_profile_photo(self, path: Path, animated: bool) -> None:
        """🖼️ Pochi's own profile picture: a looping video (its first frame is the still) or a photo."""
        from aiogram.types import InputProfilePhotoAnimated, InputProfilePhotoStatic
        photo = (InputProfilePhotoAnimated(animation=upload(path), main_frame_timestamp=0) if animated
                 else InputProfilePhotoStatic(photo=upload(path)))
        try:
            await self.bot.set_my_profile_photo(photo=photo)
        except TelegramAPIError as e:
            raise translate(e) from None

    async def edit_inline_text(self, inline_id: str, text: str) -> None:
        """📲 The placeholder Pochi posted in another chat (inline mode)."""
        try:
            await self.bot.edit_message_text(text=text, inline_message_id=inline_id)
        except TelegramBadRequest as e:
            if "not modified" not in str(e).lower():
                raise translate(e) from None

    async def edit_inline_media(self, inline_id: str, kind: str, file_id: str, caption: str | None) -> None:
        """📲 The placeholder becomes the file (already on Telegram, so by its file id)."""
        async def go(cap, pm):
            await self.bot.edit_message_media(media=_media(kind, file_id, cap, pm), inline_message_id=inline_id)
        try:
            await go(caption, CAPTION_MODE)
        except TelegramBadRequest as e:
            if caption and "parse entities" in str(e).lower():
                await go(plain(caption), None)
            elif "not modified" not in str(e).lower():
                raise translate(e) from None

    def _file(self, path: Path):
        """What to hand Telegram: the local server reads the file straight from the disk."""
        return Path(path).resolve().as_uri() if self.local else upload(path)

    def _time(self, *paths: Path) -> dict:
        """Big uploads get more time than the usual request (the call waits until Telegram has the file)."""
        if not self.local:
            return {}
        total = sum(Path(p).stat().st_size for p in paths if Path(p).exists())
        return {"request_timeout": int(max(600, 60 + total / SLOW_UPLOAD_BPS))}

    async def _with_caption(self, fn, caption: str | None):
        """Call fn(caption, parse_mode); if Telegram can't parse the caption, resend it as plain text."""
        try:
            return await fn(caption, CAPTION_MODE if caption else None)
        except TelegramBadRequest as e:
            if caption and "parse entities" in str(e).lower():
                log.warning("caption rejected by Telegram, resending as plain text")
                try:
                    return await fn(plain(caption), None)
                except TelegramAPIError as e2:
                    raise translate(e2) from None
            raise translate(e) from None
        except TelegramAPIError as e:
            raise translate(e) from None

    async def _send_single(self, chat_id: int, kind: str, ref, caption: str | None, extra: dict | None = None,
                           item=None) -> Message:
        b = self.bot

        blur = {**spoiler_kwargs(kind), **(extra or {})}

        async def fn(cap, pm):
            if kind == "video":
                details = {"supports_streaming": True, **_details(item)}
                return await b.send_video(chat_id, video=ref, caption=cap, parse_mode=pm, **details, **blur)
            if kind == "photo":
                return await b.send_photo(chat_id, photo=ref, caption=cap, parse_mode=pm, **blur)
            if kind == "animation":
                return await b.send_animation(chat_id, animation=ref, caption=cap, parse_mode=pm, **blur)
            if kind == "audio":
                return await b.send_audio(chat_id, audio=ref, caption=cap, parse_mode=pm, **(extra or {}))
            return await b.send_document(chat_id, document=ref, caption=cap, parse_mode=pm, **(extra or {}))
        return await self._with_caption(fn, caption)

    async def send_card(self, chat_id: int, png: bytes, caption: str, buttons=None) -> None:
        """🎁 A picture made by Pochi (Wrapped), with buttons under it."""
        from aiogram.types import BufferedInputFile
        try:
            await self.bot.send_photo(chat_id, photo=BufferedInputFile(png, "pochi-wrapped.png"), caption=caption,
                                      reply_markup=keyboard(buttons))
        except TelegramAPIError as e:
            raise translate(e) from None

    async def send_one(self, chat_id: int, item: MediaItem, caption: str | None,
                       as_document: bool = False) -> SentFile:
        kind = "document" if as_document else item.kind
        msg = await self._send_single(chat_id, kind, self._file(item.path), caption, self._time(item.path),
                                      item=item)
        return sent_from(msg)

    async def send_group(self, chat_id: int, items: list[MediaItem], caption: str | None) -> list[SentFile]:
        async def fn(cap, pm):
            media = [_media(it.kind, self._file(it.path), cap if i == 0 else None, pm, item=it)
                     for i, it in enumerate(items)]
            return await self.bot.send_media_group(chat_id, media=media, **self._time(*(i.path for i in items)))
        msgs = await self._with_caption(fn, caption)
        return [sent_from(m) for m in msgs]

    async def send_cached_one(self, chat_id: int, file: SentFile, caption: str | None) -> list[int]:
        msg = await self._send_single(chat_id, file.kind, file.file_id, caption)
        return [msg.message_id]

    async def send_cached_group(self, chat_id: int, files: list[SentFile], caption: str | None) -> list[int]:
        async def fn(cap, pm):
            media = [_media(f.kind, f.file_id, cap if i == 0 else None, pm) for i, f in enumerate(files)]
            return await self.bot.send_media_group(chat_id, media=media)
        msgs = await self._with_caption(fn, caption)
        return [m.message_id for m in msgs]

    async def add_buttons(self, chat_id: int, message_id: int, rows) -> None:
        try:
            await self.bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id,
                                                     reply_markup=keyboard(rows))
        except TelegramAPIError as e:
            log.debug("could not set buttons: %s", e)

    async def send_text(self, chat_id: int, text: str, reply_to: int | None = None, buttons=None,
                        html: bool = False) -> int:
        """html=True: the text is Telegram HTML (a failed link tucked into its note), without a link preview."""
        rp = ReplyParameters(message_id=reply_to, allow_sending_without_reply=True) if reply_to else None
        extra = {"parse_mode": "HTML", "link_preview_options": LinkPreviewOptions(is_disabled=True)} if html else {}
        try:
            msg = await self.bot.send_message(chat_id, text, reply_parameters=rp, reply_markup=keyboard(buttons),
                                              **extra)
        except TelegramAPIError as e:
            raise translate(e) from None
        return msg.message_id

    async def edit_text(self, chat_id: int, message_id: int, text: str, buttons=None) -> None:
        try:
            await self.bot.edit_message_text(text=text, chat_id=chat_id, message_id=message_id,
                                             reply_markup=keyboard(buttons))
        except TelegramBadRequest as e:
            if "not modified" in str(e).lower():
                return
            raise translate(e) from None
        except TelegramAPIError as e:
            raise translate(e) from None

    async def send_chat_action(self, chat_id: int, action: str) -> None:
        try:
            await self.bot.send_chat_action(chat_id, action=action)
        except TelegramAPIError:
            log.debug("chat action %s failed", action)

    async def delete(self, chat_id: int, message_id: int) -> None:
        try:
            await self.bot.delete_message(chat_id, message_id)
        except TelegramAPIError:
            log.debug("could not delete message %s", message_id)

    async def download_file(self, file_id: str, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            f = await self.bot.get_file(file_id)
            here = Path(f.file_path or "")
            if self.local and here.is_absolute() and here.exists():
                shutil.move(str(here), str(dest))   # 🚀 the local server already has it on disk: take it
                return dest
            await self.bot.download_file(f.file_path, destination=dest)
        except TelegramAPIError as e:
            mapped = map_download_error(str(e))
            if mapped is not None:
                raise mapped from None
            raise translate(e) from None
        return dest
