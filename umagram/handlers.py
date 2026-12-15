"""Chat commands and buttons."""

import asyncio
import logging
import random
from datetime import date, datetime

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    User,
)

from . import config as c
from . import texts as t
from .db import Database
from .game import care_roll, clamp_mood, friendly_match
from .images import ImageGen

router = Router()
GROUP = F.chat.type.in_({"group", "supergroup"})
rng = random.Random()
log = logging.getLogger(__name__)
background: set[asyncio.Task] = set()  # picture jobs still running


async def send_care_picture(
    images: ImageGen, result: Message, text: str, horse: dict, activity: str, good: bool, line: int
) -> None:
    """Generate the picture for a care outcome, then swap the text result for picture + text."""
    try:
        picture = await images.care(result.bot, horse, activity, good, line)
        if not picture:
            return
        await result.answer_photo(BufferedInputFile(picture, "care.png"), caption=text)
        try:
            await result.delete()
        except TelegramBadRequest:
            pass
    except Exception:
        log.exception("could not send a care picture")


def today() -> date:
    return datetime.now(c.TZ).date()


def kb(*buttons: tuple[str, str]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=data)] for text, data in buttons]
    )


async def send_card(message: Message, horse: dict, own: bool) -> None:
    text = t.card(horse, horse["last_care"] == today().isoformat())
    markup = None
    if own:
        uid = horse["user_id"]
        markup = kb((t.BTN_NAME, f"ename:{uid}"), (t.BTN_PHOTO, f"ephoto:{uid}"))
    if horse["photo_id"]:
        await message.answer_photo(horse["photo_id"], caption=text, reply_markup=markup)
    else:
        await message.answer(text, reply_markup=markup)


async def own_horse(db: Database, chat_id: int, user: User) -> dict | None:
    horse = await db.horse(chat_id, user.id)
    if horse and (horse["username"], horse["owner_name"]) != (user.username, user.full_name):
        await db.touch_owner(chat_id, user.id, user.username, user.full_name)
        horse.update(username=user.username, owner_name=user.full_name)
    return horse


async def ask(message: Message, db: Database, user: User, action: str, text: str) -> None:
    """Send a prompt the owner has to reply to."""
    sent = await message.answer(text)
    await db.add_prompt(message.chat.id, sent.message_id, user.id, action)


async def find_target(
    message: Message, command: CommandObject, db: Database
) -> tuple[bool, dict | None]:
    """Whose horse a command points at: by @username or by reply.

    Returns (someone was named, their horse if they have one).
    """
    chat_id = message.chat.id
    if command.args and command.args.split()[0].startswith("@"):
        return True, await db.horse_by_username(chat_id, command.args.split()[0][1:])
    # In forum topics every message "replies" to the topic's service message.
    reply = message.reply_to_message
    replied = reply.from_user if reply and not reply.forum_topic_created else None
    if replied and not replied.is_bot and replied.id != message.from_user.id:
        return True, await db.horse(chat_id, replied.id)
    return False, None


# --- private chat ---


@router.message(F.chat.type == "private")
async def private(message: Message) -> None:
    me = await message.bot.me()
    add = InlineKeyboardButton(text=t.BTN_ADD_TO_CHAT, url=f"https://t.me/{me.username}?startgroup=true")
    await message.answer(t.PRIVATE, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[add]]))


# --- commands ---


@router.message(GROUP, Command("start", "help"))
async def cmd_help(message: Message) -> None:
    await message.answer(t.HELP)


@router.message(GROUP, Command("horse"))
async def cmd_horse(message: Message, command: CommandObject, db: Database) -> None:
    user, chat_id = message.from_user, message.chat.id
    named, target = await find_target(message, command, db)
    if not named:
        horse = await own_horse(db, chat_id, user)
        if horse:
            await send_card(message, horse, own=True)
        else:
            await message.answer(t.NO_HORSE, reply_markup=kb((t.BTN_CREATE, f"new:{user.id}")))
        return
    if target:
        await send_card(message, target, own=target["user_id"] == user.id)
    else:
        await message.answer(t.NO_HORSE_OTHER)


@router.message(GROUP, Command("care"))
async def cmd_care(message: Message, db: Database) -> None:
    user = message.from_user
    horse = await own_horse(db, message.chat.id, user)
    if not horse:
        await message.answer(t.NO_HORSE, reply_markup=kb((t.BTN_CREATE, f"new:{user.id}")))
    elif horse["last_care"] == today().isoformat():
        await message.answer(t.CARE_DONE)
    else:
        buttons = [(a[1], f"care:{user.id}:{i}") for i, a in enumerate(t.ACTIVITIES)]
        await message.answer(t.care_menu(horse["name"]), reply_markup=kb(*buttons))


@router.message(GROUP, Command("top"))
async def cmd_top(message: Message, db: Database) -> None:
    horses = await db.horses(message.chat.id)
    await message.answer(t.top(horses) if horses else t.TOP_EMPTY)


@router.message(GROUP, Command("friendly_match"))
async def cmd_friendly(message: Message, db: Database) -> None:
    """Post an open challenge; whoever taps the button first runs against the challenger."""
    user, chat_id = message.from_user, message.chat.id
    mine = await own_horse(db, chat_id, user)
    if not mine:
        await message.answer(t.NO_HORSE, reply_markup=kb((t.BTN_CREATE, f"new:{user.id}")))
    else:
        sent = await message.answer(
            t.friendly_challenge(mine, rng), reply_markup=kb((t.BTN_ACCEPT, f"fm:{user.id}"))
        )
        await db.add_prompt(chat_id, sent.message_id, user.id, "friendly")


# --- buttons ---


@router.callback_query(F.data.regexp(r"^(new|ename|ephoto|care):(\d+)(?::(\d+))?$").as_("m"))
async def on_button(
    call: CallbackQuery, m, db: Database, images: ImageGen | None = None
) -> None:
    action, owner_id, arg = m.group(1), int(m.group(2)), m.group(3)
    user, message = call.from_user, call.message
    if not isinstance(message, Message):  # the message is too old for Telegram to hand over
        await call.answer()
        return
    if user.id != owner_id:
        await call.answer(t.NOT_YOUR_BUTTON if action == "new" else t.NOT_YOURS, show_alert=True)
        return
    chat_id = message.chat.id
    horse = await own_horse(db, chat_id, user)
    owner = t.mention(user.id, user.full_name)

    if action == "new":
        if horse:
            await call.answer(t.ALREADY_HAVE, show_alert=True)
            return
        await ask(message, db, user, "name", t.ASK_NAME.format(owner=owner))
    elif not horse:
        await call.answer(t.NO_HORSE, show_alert=True)
        return
    elif action == "ename":
        await ask(message, db, user, "name", t.ASK_NAME.format(owner=owner))
    elif action == "ephoto":
        await ask(message, db, user, "photo", t.ASK_PHOTO.format(owner=owner))
    elif action == "care":
        activity = int(arg or 0) % len(t.ACTIVITIES)
        delta = care_roll(t.ACTIVITIES[activity][0], rng)
        mood = clamp_mood(horse["mood"] + delta)
        if not await db.apply_care(chat_id, user.id, mood, today()):
            await call.answer(t.CARE_DONE, show_alert=True)
            await message.edit_text(t.CARE_DONE)
            return
        # Post the result as a new message so it lands at the bottom of the chat, in order
        # with whatever was sent since the menu appeared; the used menu goes away.
        line = t.care_line(activity, delta, rng)
        result = t.care_result(horse["name"], activity, line, delta, mood)
        try:
            await message.delete()
        except TelegramBadRequest:  # too old to delete: reuse it for the result instead
            await message.edit_text(result)
            sent = message
        else:
            sent = await message.answer(result)
        if images and images.enabled_for(user.username) and horse["photo_id"]:
            task = asyncio.create_task(send_care_picture(
                images, sent, result, horse, t.ACTIVITIES[activity][0], delta > 0, line
            ))
            background.add(task)
            task.add_done_callback(background.discard)
    await call.answer()


@router.callback_query(F.data.regexp(r"^fm:(\d+)$").as_("m"))
async def on_accept(call: CallbackQuery, m, db: Database) -> None:
    challenger_id = int(m.group(1))
    user, message = call.from_user, call.message
    if not isinstance(message, Message):
        await call.answer()
        return
    chat_id = message.chat.id
    if user.id == challenger_id:
        await call.answer(t.FRIENDLY_OWN, show_alert=True)
        return
    theirs = await own_horse(db, chat_id, user)
    if not theirs:
        await call.answer(t.FRIENDLY_NEED_HORSE, show_alert=True)
        return
    # The button works once: only the first tap gets to claim the challenge.
    if not await db.claim_prompt(chat_id, message.message_id, "friendly"):
        await call.answer(t.FRIENDLY_TAKEN, show_alert=True)
        return
    mine = await db.horse(chat_id, challenger_id)
    if not mine:
        await call.answer()
        return
    winner, loser, w_delta, l_delta = friendly_match(mine, theirs, rng)
    w_mood = clamp_mood(winner["mood"] + w_delta)
    l_mood = clamp_mood(loser["mood"] + l_delta)
    await db.set_moods(chat_id, [(winner["user_id"], w_mood), (loser["user_id"], l_mood)])
    await message.edit_text(
        t.friendly_report(mine, winner, loser, w_delta, l_delta, w_mood, l_mood, rng)
    )
    await call.answer()


# --- replies to the bot's prompts ---


@router.message(GROUP, F.reply_to_message)
async def on_reply(message: Message, db: Database) -> None:
    chat_id, user = message.chat.id, message.from_user
    prompt_id = message.reply_to_message.message_id
    prompt = await db.prompt(chat_id, prompt_id)
    if not prompt or not user or prompt["user_id"] != user.id:
        return
    owner = t.mention(user.id, user.full_name)

    if prompt["action"] == "name":
        name = " ".join((message.text or "").split())
        if not name or len(name) > c.NAME_MAX_LEN or name.startswith("/"):
            await db.drop_prompt(chat_id, prompt_id)
            await ask(message, db, user, "name", t.BAD_NAME.format(max=c.NAME_MAX_LEN))
            return
        await db.drop_prompt(chat_id, prompt_id)
        if await db.horse(chat_id, user.id):
            await db.set_name(chat_id, user.id, name)
            await message.answer(t.NAME_CHANGED.format(name=t.escape(name)))
        else:
            await db.create_horse(chat_id, user.id, user.username, user.full_name, name, today())
            await ask(message, db, user, "photo",
                      t.ASK_PHOTO_NEW.format(name=t.escape(name), owner=owner))
    elif prompt["action"] == "photo":
        if not message.photo:
            await db.drop_prompt(chat_id, prompt_id)
            await ask(message, db, user, "photo", t.NEED_PHOTO)
            return
        await db.drop_prompt(chat_id, prompt_id)
        await db.set_photo(chat_id, user.id, message.photo[-1].file_id)
        horse = await db.horse(chat_id, user.id)
        if horse:
            await message.answer(t.PHOTO_CHANGED)
            await send_card(message, horse, own=True)


# --- service ---


@router.message(F.migrate_to_chat_id)
async def on_migrate(message: Message, db: Database) -> None:
    await db.migrate_chat(message.chat.id, message.migrate_to_chat_id)
