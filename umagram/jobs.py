"""Scheduled jobs: daily mood drift, daily race, weekly trim of neglected horses."""

import asyncio
import logging
import random
from datetime import date, datetime

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from . import config as c
from . import texts as t
from .db import Database
from .game import clamp_mood, run_race, trim_fans

log = logging.getLogger(__name__)


async def _send(bot: Bot, db: Database, chat_id: int, text: str, photo: str | None = None,
                caption: str | None = None) -> None:
    """Post to a chat; stop running jobs for chats the bot can no longer write to."""
    try:
        if photo:
            try:
                await bot.send_photo(chat_id, photo, caption=caption)
            except TelegramBadRequest:
                log.warning("could not send winner photo to %s", chat_id)
        await bot.send_message(chat_id, text)
    except TelegramForbiddenError:
        log.info("chat %s is gone, deactivating", chat_id)
        await db.set_chat_active(chat_id, False)
    except Exception:
        log.exception("failed to post to chat %s", chat_id)


async def race_chat(bot: Bot, db: Database, chat_id: int, rng: random.Random) -> None:
    horses = await db.horses(chat_id)
    if len(horses) < 2:
        return
    results = run_race(horses, rng)
    await db.apply_results(chat_id, [(r.user_id, r.fans_gain, r.mood_after) for r in results])
    winner = next(h for h in horses if h["user_id"] == results[0].user_id)
    await _send(
        bot, db, chat_id, t.race_report(results, rng),
        photo=winner["photo_id"],
        caption=t.RACE_WINNER_CAPTION.format(name=t.escape(winner["name"])),
    )


async def trim_chat(bot: Bot, db: Database, chat_id: int, today: date) -> None:
    updates, report = [], []
    for h in await db.horses(chat_id):
        last_active = date.fromisoformat(h["last_care"] or h["created"])
        if (today - last_active).days < c.TRIM_INACTIVE_DAYS:
            continue
        fans, mood = trim_fans(h["fans"]), clamp_mood(h["mood"] - c.TRIM_MOOD)
        if (fans, mood) == (h["fans"], h["mood"]):
            continue
        updates.append((h["user_id"], fans, mood))
        report.append((h["name"], h["fans"] - fans, h["mood"] - mood))
    if updates:
        await db.set_stats(chat_id, updates)
        await _send(bot, db, chat_id, t.trim_report(report))


async def tick(bot: Bot, db: Database, now: datetime, rng: random.Random) -> None:
    """Run whatever is due. Safe to call often: each job runs at most once a day."""
    today = now.date().isoformat()

    if await db.meta("drift") != today:
        await db.set_meta("drift", today)
        await db.drift_mood(c.DAILY_MOOD_DRIFT)

    if (now.weekday() == c.TRIM_WEEKDAY and now.time() >= c.TRIM_TIME
            and await db.meta("trim") != today):
        await db.set_meta("trim", today)
        for chat_id in await db.active_chats():
            await trim_chat(bot, db, chat_id, now.date())

    if now.time() >= c.RACE_TIME and await db.meta("race") != today:
        await db.set_meta("race", today)
        for chat_id in await db.active_chats():
            await race_chat(bot, db, chat_id, rng)


async def run_forever(bot: Bot, db: Database) -> None:
    rng = random.Random()
    while True:
        try:
            await tick(bot, db, datetime.now(c.TZ), rng)
        except Exception:
            log.exception("scheduler tick failed")
        await asyncio.sleep(30)
