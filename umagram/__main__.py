import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand

from . import jobs
from .db import Database
from .handlers import router
from .images import ImageGen, parse_users


def load_env(path: str = ".env") -> None:
    if not Path(path).exists():
        return
    for line in Path(path).read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    load_env()
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("Set BOT_TOKEN (in the environment or in a .env file).")

    db = await Database.open(os.environ.get("DB_PATH", "umagram.db"))
    bot = Bot(token, default=DefaultBotProperties(parse_mode="HTML"))
    images = None
    image_users = parse_users(os.environ.get("IMAGE_USERS", ""))
    if os.environ.get("OPENAI_API_KEY") and image_users:
        images = ImageGen(os.environ["OPENAI_API_KEY"], image_users)
        logging.info("pictures are on for: %s", ", ".join(sorted(image_users)))
    dp = Dispatcher(db=db, images=images)
    dp.include_router(router)

    await bot.set_my_commands([
        BotCommand(command="horse", description="Моя лошадка"),
        BotCommand(command="care", description="Провести время с лошадкой"),
        BotCommand(command="friendly_match", description="Позвать чат на товарищеский забег"),
        BotCommand(command="top", description="Рейтинг чата"),
        BotCommand(command="help", description="Правила"),
    ])
    scheduler = asyncio.create_task(jobs.run_forever(bot, db, images))
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.cancel()
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
