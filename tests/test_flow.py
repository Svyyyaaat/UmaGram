"""End-to-end flow through the real dispatcher with Telegram's API faked."""

import asyncio
import random
from datetime import datetime, timedelta

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.methods import (
    AnswerCallbackQuery, DeleteMessage, EditMessageText, GetMe, SendMessage, SendPhoto,
)
from aiogram.types import Update

from umagram import config as c
from umagram import handlers, jobs
from umagram.db import Database

CHAT = {"id": -100, "type": "supergroup", "title": "Stable"}
ALICE = {"id": 1, "is_bot": False, "first_name": "Alice", "username": "alice"}
BOB = {"id": 2, "is_bot": False, "first_name": "Bob", "username": "Bob_B"}


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.next_id = 1000

    async def close(self):
        pass

    async def stream_content(self, *a, **kw):
        yield b""

    async def make_request(self, bot, method, timeout=None):
        if isinstance(method, GetMe):
            return method.__returning__.model_construct(id=42, is_bot=True, first_name="bot", username="uma_test_bot")
        self.calls.append(method)
        if isinstance(method, (AnswerCallbackQuery, DeleteMessage)):
            return True
        self.next_id += 1
        data = {"message_id": self.next_id, "date": 0, "chat": CHAT}
        return method.__returning__.model_validate(data, context={"bot": bot}) \
            if not isinstance(method, EditMessageText) else True


class Sim:
    def __init__(self, bot, dp, session):
        self.bot, self.dp, self.session = bot, dp, session
        self.uid = 0

    async def _feed(self, **update):
        self.uid += 1
        self.session.calls.clear()
        await self.dp.feed_update(self.bot, Update.model_validate({"update_id": self.uid, **update}))
        return list(self.session.calls)

    async def say(self, user, text=None, reply_to=None, photo=False, chat=CHAT):
        msg = {"message_id": self.uid + 1, "date": 0, "chat": chat, "from": user}
        if text:
            msg["text"] = text
            if text.startswith("/"):
                msg["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
        if photo:
            msg["photo"] = [{"file_id": "PHOTO", "file_unique_id": "u", "width": 1, "height": 1}]
        if reply_to:
            msg["reply_to_message"] = {
                "message_id": reply_to, "date": 0, "chat": CHAT,
                "from": {"id": 42, "is_bot": True, "first_name": "bot"},
            }
        return await self._feed(message=msg)

    async def tap(self, user, data, message_id=500):
        return await self._feed(callback_query={
            "id": "1", "from": user, "chat_instance": "x", "data": data,
            "message": {"message_id": message_id, "date": 1700000000, "chat": CHAT, "text": "x",
                        "from": {"id": 42, "is_bot": True, "first_name": "bot"}},
        })


@pytest.fixture
async def env(tmp_path):
    db = await Database.open(str(tmp_path / "t.db"))
    session = FakeSession()
    bot = Bot("42:TEST", session=session, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher(db=db)
    if handlers.router.parent_router is not None:
        handlers.router._parent_router = None
    dp.include_router(handlers.router)
    yield Sim(bot, dp, session), db
    await db.close()


async def create(sim, user, name):
    await sim.tap(user, f"new:{user['id']}")
    prompt = sim.session.next_id
    await sim.say(user, name, reply_to=prompt)
    return sim.session.next_id  # the photo prompt


async def test_full_flow(env):
    sim, db = env

    # No horse yet: offered a create button bound to the caller.
    (reply,) = await sim.say(ALICE, "/horse")
    button = reply.reply_markup.inline_keyboard[0][0]
    assert button.callback_data == "new:1"

    # Someone else's tap is refused.
    (refused,) = await sim.tap(BOB, "new:1")
    assert isinstance(refused, AnswerCallbackQuery) and refused.show_alert
    assert await db.horse(-100, 2) is None

    # Create by replying with a name, then a photo.
    photo_prompt = await create(sim, ALICE, "  Морковка  ")
    horse = await db.horse(-100, 1)
    assert (horse["name"], horse["fans"], horse["mood"]) == ("Морковка", 0, 50)

    # A reply from the wrong person is ignored.
    assert await sim.say(BOB, photo=True, reply_to=photo_prompt) == []
    calls = await sim.say(ALICE, photo=True, reply_to=photo_prompt)
    assert (await db.horse(-100, 1))["photo_id"] == "PHOTO"
    card = calls[-1]
    assert isinstance(card, SendPhoto) and "Морковка" in card.caption
    assert [b[0].callback_data for b in card.reply_markup.inline_keyboard] == ["ename:1", "ephoto:1"]

    # Bob looks at Alice's horse by username: no edit buttons.
    (view,) = await sim.say(BOB, "/horse @ALICE")
    assert isinstance(view, SendPhoto) and view.reply_markup is None
    (missing,) = await sim.say(ALICE, "/horse @Bob_B")
    assert "нет лошадки" in missing.text

    # Rename through the button; only the owner may.
    (refused,) = await sim.tap(BOB, "ename:1")
    assert refused.show_alert
    await sim.tap(ALICE, "ename:1")
    await sim.say(ALICE, "Редиска", reply_to=sim.session.next_id)
    assert (await db.horse(-100, 1))["name"] == "Редиска"

    # Daily care: menu, one result, then locked until tomorrow.
    (menu,) = await sim.say(ALICE, "/care")
    assert len(menu.reply_markup.inline_keyboard) == 4
    calls = await sim.tap(ALICE, "care:1:2")
    # The used menu is removed and the result arrives as a new message.
    assert isinstance(calls[0], DeleteMessage) and calls[0].message_id == 500
    assert isinstance(calls[1], SendMessage) and "Настроение" in calls[1].text
    mood = (await db.horse(-100, 1))["mood"]
    assert mood != 50 and 36 <= mood <= 72  # the third button is the snack
    calls = await sim.tap(ALICE, "care:1:0")
    assert calls[0].show_alert
    assert (await db.horse(-100, 1))["mood"] == mood
    (done,) = await sim.say(ALICE, "/care")
    assert "уже" in done.text

    # Top shows both rankings.
    await create(sim, BOB, "Гроза")
    (top,) = await sim.say(BOB, "/top")
    assert top.text.index("Топ по фанатам") < top.text.index("Топ по настроению")
    assert "Редиска" in top.text and "Гроза" in top.text


async def test_bad_name_reprompts(env):
    sim, db = env
    await sim.tap(ALICE, "new:1")
    (again,) = await sim.say(ALICE, "x" * 31, reply_to=sim.session.next_id)
    assert "от 1 до 30" in again.text
    await sim.say(ALICE, "Ok", reply_to=sim.session.next_id)
    assert (await db.horse(-100, 1))["name"] == "Ok"


async def test_daily_jobs(env):
    sim, db = env
    await create(sim, ALICE, "A")
    await create(sim, BOB, "B")
    await db.set_photo(-100, 1, "PA")
    await db.set_photo(-100, 2, "PB")
    rng = random.Random(1)
    day = datetime(2026, 12, 15, tzinfo=c.TZ)  # a Tuesday

    # Before race time: only the mood drift happens.
    sim.session.calls.clear()
    await jobs.tick(sim.bot, db, day.replace(hour=15, minute=59), rng)
    assert sim.session.calls == []
    assert [h["mood"] for h in await db.horses(-100)] == [45, 45]

    # At race time: one race, one message (report with the winner's photo), exactly once.
    await jobs.tick(sim.bot, db, day.replace(hour=16), rng)
    await jobs.tick(sim.bot, db, day.replace(hour=16, minute=1), rng)
    (photo,) = sim.session.calls
    assert isinstance(photo, SendPhoto) and photo.show_caption_above_media
    assert "Ежедневный забег" in photo.caption
    by_fans = sorted(await db.horses(-100), key=lambda h: -h["fans"])
    assert [h["fans"] for h in by_fans] == [500, 0]
    assert photo.photo == by_fans[0]["photo_id"]
    assert all(h["mood"] in (35, 55) for h in by_fans)


async def test_weekly_trim(env):
    sim, db = env
    await create(sim, ALICE, "Lazy")
    await create(sim, BOB, "Active")
    await db.set_stats(-100, [(1, 3000, 60), (2, 3000, 60)])
    monday = datetime.now(c.TZ).replace(hour=12, minute=30)
    monday += timedelta(days=(7 - monday.weekday()) % 7 + 7)  # a Monday 7+ days ahead
    await db.apply_care(-100, 2, 60, (monday - timedelta(days=2)).date())
    await db.set_meta("drift", monday.date().isoformat())

    sim.session.calls.clear()
    await jobs.tick(sim.bot, db, monday, random.Random(1))
    (msg,) = sim.session.calls
    assert "Lazy" in msg.text and "Active" not in msg.text and "300 фанатов" in msg.text
    lazy, active = await db.horse(-100, 1), await db.horse(-100, 2)
    assert (lazy["fans"], lazy["mood"]) == (2700, 40)
    assert (active["fans"], active["mood"]) == (3000, 60)


async def test_friendly_match(env):
    sim, db = env
    await create(sim, ALICE, "A")
    await create(sim, BOB, "B")
    carol = {"id": 3, "is_bot": False, "first_name": "Carol"}

    async def challenge(user):
        (post,) = await sim.say(user, "/friendly_match")
        assert post.reply_markup.inline_keyboard[0][0].callback_data == f"fm:{user['id']}"
        return sim.session.next_id

    # Naming someone no longer starts a fight: it is still just an open challenge.
    (post,) = await sim.say(ALICE, "/friendly_match @bob_b")
    assert post.reply_markup is not None
    assert [h["mood"] for h in await db.horses(-100)] == [50, 50]

    msg = await challenge(ALICE)
    # The challenger and players without a horse cannot accept.
    for user in (ALICE, carol):
        (alert,) = await sim.tap(user, "fm:1", message_id=msg)
        assert isinstance(alert, AnswerCallbackQuery) and alert.show_alert
    assert [h["mood"] for h in await db.horses(-100)] == [50, 50]

    # Bob accepts: the challenge message turns into the report, fans stay put.
    edit, _ = await sim.tap(BOB, "fm:1", message_id=msg)
    assert isinstance(edit, EditMessageText) and edit.reply_markup is None
    assert "Товарищеский забег" in edit.text and "{" not in edit.text
    horses = await db.horses(-100)
    assert all(abs(h["mood"] - 50) == c.FRIENDLY_MOOD_STEP and h["fans"] == 0 for h in horses)

    # The button works once.
    moods = [h["mood"] for h in horses]
    (alert,) = await sim.tap(BOB, "fm:1", message_id=msg)
    assert alert.show_alert and "уже приняли" in alert.text
    assert [h["mood"] for h in await db.horses(-100)] == moods

    # No daily limit: challenge after challenge keeps working.
    for _ in range(10):
        edit, _ = await sim.tap(BOB, "fm:1", message_id=await challenge(ALICE))
        assert "Товарищеский забег" in edit.text


async def test_private_chat_offers_add_to_group(env):
    sim, _ = env
    (reply,) = await sim.say(ALICE, "/start", chat={"id": 1, "type": "private"})
    button = reply.reply_markup.inline_keyboard[0][0]
    assert button.url == "https://t.me/uma_test_bot?startgroup=true"
    assert "групповой чат" in reply.text


class StubImages:
    """Stands in for ImageGen: records what was asked, returns a fake picture."""

    def __init__(self, users):
        self.users = users
        self.care_calls, self.race_calls = [], []

    def enabled_for(self, username):
        return bool(username) and username.lower() in self.users

    async def care(self, bot, horse, activity, good, index):
        self.care_calls.append((horse["name"], activity, good, index))
        return b"PNG"

    async def race(self, bot, finishers, rng):
        self.race_calls.append([h["name"] for h in finishers])
        return b"PNG"


async def test_care_picture_only_for_listed_users(env):
    sim, db = env
    images = StubImages({"alice"})
    sim.dp["images"] = images
    for user, name in ((ALICE, "Комета"), (BOB, "Булочка")):
        prompt = await create(sim, user, name)
        await sim.say(user, photo=True, reply_to=prompt)

    await sim.tap(ALICE, "care:1:3")
    await asyncio.gather(*handlers.background)
    assert images.care_calls and images.care_calls[0][:2] == ("Комета", "training")
    photos = [m for m in sim.session.calls if isinstance(m, SendPhoto)]
    assert len(photos) == 1 and "Комета" in photos[0].caption
    assert isinstance(sim.session.calls[-1], DeleteMessage)  # the text-only result is removed

    await sim.tap(BOB, "care:2:0")  # Bob is not on the list
    await asyncio.gather(*handlers.background)
    assert len(images.care_calls) == 1
    assert not [m for m in sim.session.calls if isinstance(m, SendPhoto)]


async def test_race_picture(env):
    sim, db = env
    for user, name in ((ALICE, "Комета"), (BOB, "Булочка")):
        prompt = await create(sim, user, name)
        await sim.say(user, photo=True, reply_to=prompt)
    rng = random.Random(1)

    # Nobody on the list: the winner's own picture, no generation.
    images = StubImages(set())
    sim.session.calls.clear()
    await jobs.race_chat(sim.bot, db, CHAT["id"], rng, images)
    assert not images.race_calls
    (photo,) = [m for m in sim.session.calls if isinstance(m, SendPhoto)]
    assert photo.photo == "PHOTO"

    # One racer's owner is on the list: one generated picture, finishers in order.
    images = StubImages({"bob_b"})
    sim.session.calls.clear()
    await jobs.race_chat(sim.bot, db, CHAT["id"], rng, images)
    assert len(images.race_calls) == 1 and len(images.race_calls[0]) == 2
    (photo,) = [m for m in sim.session.calls if isinstance(m, SendPhoto)]
    assert not isinstance(photo.photo, str)
