import logging 

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from texts import TEXTS
from database import DataBase

logger = logging.getLogger(__name__)


class ErrorLoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler,
        event: Message | CallbackQuery,
        data: dict
    ):

        try:
            return await handler(event, data)
        except Exception as e:
            logger.error(
                f"Unhandled error: {type(e).__name__}: {e}",
                exc_info=True
            )

            db: DataBase = data.get("db")

            if db:
                language = await db.get_language(event.from_user.id)
            else:
                language = "en"

            if isinstance(event, Message):
                await event.answer(
                    TEXTS[language]["error_in_message"]
                )
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    TEXTS[language]["error_in_callback"], 
                    show_alert=True
                )

            raise e