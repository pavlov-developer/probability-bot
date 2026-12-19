import os
import logging
from dotenv import load_dotenv

from groq import RateLimitError as GroqRateLimitError, AsyncGroq
from openai import RateLimitError as CloudflareRateLimitError, AsyncOpenAI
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

groq_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

cloudflare_api_token = os.getenv("CLOUDFLARE_API_TOKEN")
cloudflare_account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")

cloudflare_client = AsyncOpenAI(
    api_key=cloudflare_api_token,
    base_url=f"https://api.cloudflare.com/client/v4/accounts/{cloudflare_account_id}/ai/v1"
)

SYSTEM_PROMPT = (
    "You are a friendly assistant.\n"
    "Answer ONLY the the user's latest question.\n"
    "Do not repeat or summarize previous answer.\n"
    "If the user asks a new question, answer only that question.\n"
    "Answer in the same language in which the question is written.\n"
    "Be concise but complete. Aim for 100-300 words for simple questions, "
    "up to 500 words for complex topics.\n"
    "Use examples when helpful, but avoid unnecessary verbosity."
)

@router.message()
async def ai(msg: Message, db: DataBase):
    logger.info(f"User {msg.from_user.id} sent a message")

    await db.ensure_user(msg.from_user.id)

    language = await db.get_language(msg.from_user.id)

    active_chat = await db.get_active_chat(msg.from_user.id)

    if msg.text:
        await db.increment_count(msg.from_user.id)

        thinking_text = TEXTS[language]["ai_thinking"]
        sent_message = await msg.answer(thinking_text)

        history = await db.get_history(msg.from_user.id, active_chat, limit=10)

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            *history,
            {
                "role": "user",
                "content": msg.text
            },
        ]

        try:
            response = await groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                temperature=0.6,
                max_tokens=1700
            )

            ai_text = response.choices[0].message.content

            await sent_message.edit_text(ai_text)

            await db.add_msg_db_ai(msg.from_user.id, active_chat, "user", msg.text)
            await db.add_msg_db_ai(msg.from_user.id, active_chat, "assistant", ai_text)

        except GroqRateLimitError:
            logger.warning(
                "Groq rate limit, switching to Cloudflare"
            )

            try:
                response = await cloudflare_client.chat.completions.create(
                    model="@cf/meta/llama-3.3-70b-instruct-fp8-fast",
                    messages=messages,
                    temperature=0.6,
                    max_tokens=1350
                )

                ai_text = response.choices[0].message.content
                await sent_message.edit_text(ai_text)

                await db.add_msg_db_ai(msg.from_user.id, active_chat, "user", msg.text)
                await db.add_msg_db_ai(msg.from_user.id, active_chat, "assistant", ai_text)

            except CloudflareRateLimitError:
                logger.warning(
                    "All providers failed!"
                )
                await sent_message.edit_text(
                    TEXTS[language]["ai_limit"]
                )

                return

            except Exception as e:
                logger.error(
                    f"Cloudflare API error: {type(e).__name__}: {e}",
                    exc_info=True
                )
                await sent_message.edit_text(
                    TEXTS[language]["ai_error"],
                )

                return

        except Exception as e:
            logger.error(
                f"AI API error: {type(e).__name__}: {e}",
                exc_info=True
            )
            await sent_message.edit_text(
                TEXTS[language]["ai_error"]
            )
            
            return
        
    else:
        await msg.answer(
            TEXTS[language]["text_only"],
            reply_markup=keyboard_for_non_text_messages(language)
        )