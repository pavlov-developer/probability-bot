import sys
import os
import random
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aiogram import Router
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from database import DataBase
from texts import TEXTS
from states import SetStates
from handlers.keyboards import (
    keyboard_for_reset, 
    keyboard_for_non_text_messages,
    keyboard_for_again,
    keyboard_for_probability
)

router = Router()
logger = logging.getLogger(__name__)


@router.message(SetStates.waiting_for_max_num)
async def receive_max(msg: Message, state: FSMContext, db: DataBase):
    await db.ensure_user(msg.from_user.id)

    language = await db.get_language(msg.from_user.id)

    if not msg.text or not msg.text.isdigit():
        logger.warning(f"User {msg.from_user.id} sent non-digit in /set mode: {msg.text}")
        await msg.answer(
            TEXTS[language]["not_number"]
        )
        return

    max_value = int(msg.text)
    if not (2 <= max_value <= 100):
        logger.warning(f"User {msg.from_user.id} sent out-of-range number: {max_value}")
        await msg.answer(
            TEXTS[language]["invalid_range"]
        )
        return

    await db.set_max_value(msg.from_user.id, max_value)
    await state.set_state(None)

    logger.info(f"User {msg.from_user.id} set max_value to {max_value}")
    await msg.answer(
        TEXTS[language]["max_changed"].format(max_value=max_value)
    )


@router.message(SetStates.waiting_for_echo)
async def echo(msg: Message, state: FSMContext, db: DataBase):
    await db.ensure_user(msg.from_user.id)

    language = await db.get_language(msg.from_user.id)

    if msg.text:
        await db.increment_count(msg.from_user.id)
        await msg.answer(
            msg.text,
            reply_markup=keyboard_for_reset(language)
        )
    else:
        logger.warning(f"User {msg.from_user.id} sent non-text in Echo mode")
        await msg.answer(
            TEXTS[language]["text_only"],
            reply_markup=keyboard_for_non_text_messages(language)
        )


@router.message(SetStates.waiting_for_yes_or_no)
async def yes_or_no(msg: Message, state: FSMContext, db: DataBase):
    await db.ensure_user(msg.from_user.id)

    language = await db.get_language(msg.from_user.id)

    if msg.text:
        await db.increment_count(msg.from_user.id)
        choice = random.choice(["positive", "negative"])
        if choice == "positive":
            await msg.answer(
                TEXTS[language]["yes"],
                reply_markup=keyboard_for_reset(language)
            )
        elif choice == "negative":
            await msg.answer(
                TEXTS[language]["no"],
                reply_markup=keyboard_for_reset(language)
            )
    else:
        logger.warning(f"User {msg.from_user.id} sent non-text in Yes/No mode")
        await msg.answer(
            TEXTS[language]["text_only"],
            reply_markup=keyboard_for_non_text_messages(language)
        )


@router.message(SetStates.waiting_for_probability)
async def probability(msg: Message, state: FSMContext, db: DataBase):
    await db.ensure_user(msg.from_user.id)

    language = await db.get_language(msg.from_user.id)

    if msg.text:
        await db.increment_count(msg.from_user.id)
        _, max_value = await db.get_users_stats(msg.from_user.id)
        num = random.randint(0, max_value)
        await msg.answer(
            TEXTS[language]["probability"].format(num=num),
            reply_markup=keyboard_for_probability(language)
        )
    else:
        await msg.answer(
            TEXTS[language]["text_only"],
            reply_markup=keyboard_for_non_text_messages(language)
        )