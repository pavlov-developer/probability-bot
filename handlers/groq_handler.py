import os
import logging
from dotenv import load_dotenv

from groq import AsyncGroq
from aiogram import Router
from aiogram.types import Message

from database import DataBase
from texts import TEXTS
from handlers.keyboards import (
    keyboard_for_non_text_messages
)

load_dotenv()

router = Router()
logger = logging.getLogger(__name__)
client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))


@router.message()
async def ai(msg: Message, db: DataBase):
    logger.info(f"User {msg.from_user.id} sent a message")

    await db.ensure_user(msg.from_user.id)

    language = await db.get_language(msg.from_user.id)

    if msg.text:
        await db.increment_count(msg.from_user.id)

        thinking_text = TEXTS[language]["ai_thinking"]
        sent_message = await msg.answer(thinking_text)

        messages = [
            {
                "role": "system",
                "content": "You are a friendly assistant. Answer in the same language in which the question is written."
            },
            {
                "role": "user",
                "content": msg.text
            },
        ]

        try:
            response = await client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                temperature=0.6,
                max_tokens=1000
            )

            ai_text = response.choices[0].message.content

            await sent_message.edit_text(ai_text)

        except Exception as e:
            logger.error(
                f"Groq API error: {type(e).__name__}: {e}",
                exc_info=True
            )
            await sent_message.edit_text(
                TEXTS[language]["ai_error"]
            )
    else:
        await msg.answer(
            TEXTS[language]["text_only"],
            reply_markup=keyboard_for_non_text_messages(language)
        )