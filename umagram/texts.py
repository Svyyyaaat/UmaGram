"""All user-facing text (Russian)."""

import random
from html import escape

from . import config as c
from .game import Result

HELP = (
    "🐴 <b>UmaGram</b> — вырасти свою лошадку и побеждай в забегах!\n\n"
    "/horse — твоя лошадка (или создать её)\n"
    "/horse @ник — посмотреть чужую лошадку\n"
    "/care — раз в день провести время с лошадкой и поднять ей настроение\n"
    "/top — рейтинг чата\n\n"
    "🏁 Каждый день в 16:00 (МСК) все лошадки чата бегут забег. "
    "Первые три места получают фанатов: 500, 300 и 100.\n"
    "😊 Чем лучше настроение, тем выше шанс на победу — но победить может любая.\n"
    "✂️ Раз в неделю лошадки, о которых не заботились 7 дней, теряют часть фанатов и настроения."
)
PRIVATE = "Добавь меня в групповой чат — лошадки живут там!\n\n" + HELP

NO_HORSE = "У тебя пока нет лошадки в этом чате."
NO_HORSE_OTHER = "У этого игрока нет лошадки в этом чате."
BTN_CREATE = "🐴 Создать лошадку"
BTN_NAME = "✏️ Сменить имя"
BTN_PHOTO = "🖼 Сменить фото"
NOT_YOURS = "Это не твоя лошадка!"
NOT_YOUR_BUTTON = "Эта кнопка не для тебя. Напиши /horse, чтобы создать свою лошадку."
ALREADY_HAVE = "У тебя уже есть лошадка в этом чате."
ASK_NAME = "{owner}, как зовут твою лошадку? Ответь на это сообщение её именем."
ASK_PHOTO = "{owner}, ответь на это сообщение фотографией лошадки."
ASK_PHOTO_NEW = (
    "🎉 Лошадка <b>{name}</b> появилась в чате!\n\n"
    "{owner}, ответь на это сообщение фотографией, чтобы добавить ей картинку "
    "(можно сделать и позже через /horse)."
)
BAD_NAME = "Имя должно быть текстом от 1 до {max} символов. Попробуй ещё раз — ответь на это сообщение."
NEED_PHOTO = "Нужна фотография. Ответь на это сообщение картинкой."
NAME_CHANGED = "Теперь её зовут <b>{name}</b>!"
PHOTO_CHANGED = "Новое фото сохранено!"

CARE_MENU = "Чем займёшься с <b>{name}</b> сегодня?"
CARE_DONE = "Сегодня вы уже провели время вместе. Возвращайся завтра!"
CARE_RESULT = "{line}\n\n{emoji} Настроение: {mood}/100 ({delta:+d})"

# (button, good outcomes, bad outcomes)
ACTIVITIES = [
    (
        "🚶 Прогулка",
        ["{name} нагулялась по парку и вернулась счастливой.",
         "Вы с {name} встретили закат на набережной. Красота!"],
        ["Пошёл ливень, и {name} промокла до нитки.",
         "{name} наступила в лужу и теперь дуется."],
    ),
    (
        "🥕 Вкусняшка",
        ["{name} с восторгом умяла гору морковки.",
         "Парфе оказалось огромным. {name} сияет!"],
        ["{name} объелась, и теперь у неё болит живот.",
         "Любимые пирожные закончились прямо перед вами. {name} расстроена."],
    ),
    (
        "🏃 Тренировка",
        ["{name} побила личный рекорд на тренировке!",
         "Отличная пробежка — {name} полна сил."],
        ["{name} перестаралась и теперь без сил.",
         "Тренировка не задалась: {name} всё время спотыкалась."],
    ),
    (
        "😴 Отдых",
        ["{name} отлично выспалась и готова свернуть горы.",
         "Ленивый день на диване — то, что было нужно {name}."],
        ["{name} проспала всё на свете и ходит помятая.",
         "Соседи сверлили весь день. {name} не отдохнула."],
    ),
]

RACE_START = [
    "🚦 Старт! {a} срывается с места первой.",
    "🚦 Ворота открыты! {a} сразу задаёт темп.",
    "🚦 Поехали! {a} выигрывает старт.",
]
RACE_MID = [
    "🌪 На повороте {b} обходит соперниц по внешней дорожке.",
    "🌪 Середина дистанции: {b} рвётся вперёд!",
    "🌪 {b} прибавляет, трибуны ревут!",
]
RACE_FINISH = [
    "🏁 Финишная прямая! {w} вырывается вперёд и первой пересекает черту!",
    "🏁 Последние метры… {w} побеждает!",
    "🏁 Невероятный рывок — {w} забирает победу!",
]
RACE_TITLE = "🏇 <b>Ежедневный забег</b>"
RACE_WINNER_CAPTION = "🏆 Победительница дня — <b>{name}</b>!"
RACE_MORE = "…и ещё {n}"
MOOD_PRESSURE = "давят ожидания"
MOOD_FIRED_UP = "жаждет реванша"
MEDALS = ["🥇", "🥈", "🥉"]

TOP_EMPTY = "В этом чате пока нет лошадок. Создай первую — /horse"
TOP_FANS = "⭐ <b>Топ по фанатам</b>"
TOP_MOOD = "😊 <b>Топ по настроению</b>"

TRIM_TITLE = "✂️ <b>Фанаты начинают забывать тех, о ком не заботятся…</b>"
TRIM_LINE = "{name}: −{fans} {fans_word}, настроение −{mood}"


def num(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def fans_word(n: int) -> str:
    return plural(n, "фанат", "фаната", "фанатов")


def mood_emoji(mood: int) -> str:
    if mood >= 80:
        return "🤩"
    if mood >= 60:
        return "😊"
    if mood >= 40:
        return "😐"
    if mood >= 20:
        return "😕"
    return "😭"


def mention(user_id: int, name: str) -> str:
    return f'<a href="tg://user?id={user_id}">{escape(name)}</a>'


def card(horse: dict, cared_today: bool) -> str:
    care = "✅ Сегодня вы уже провели время вместе" if cared_today else "💤 Сегодня ещё не занимались — /care"
    return (
        f"🐴 <b>{escape(horse['name'])}</b>\n"
        f"Хозяин: {escape(horse['owner_name'])}\n\n"
        f"⭐ Фанаты: {num(horse['fans'])}\n"
        f"{mood_emoji(horse['mood'])} Настроение: {horse['mood']}/100\n\n"
        f"{care}"
    )


def care_result(name: str, activity: int, delta: int, mood: int, rng: random.Random) -> str:
    _, good, bad = ACTIVITIES[activity]
    line = rng.choice(good if delta > 0 else bad).format(name=f"<b>{escape(name)}</b>")
    return CARE_RESULT.format(line=line, emoji=mood_emoji(mood), mood=mood, delta=delta)


def race_report(results: list[Result], rng: random.Random) -> str:
    def bold(r: Result) -> str:
        return f"<b>{escape(r.name)}</b>"

    winner = results[0]
    story = [
        rng.choice(RACE_START).format(a=bold(rng.choice(results))),
        rng.choice(RACE_MID).format(b=bold(rng.choice(results))),
        rng.choice(RACE_FINISH).format(w=bold(winner)),
    ]
    half = len(results) // 2
    lines = []
    for r in results[: c.RACE_RESULT_LINES]:
        place = MEDALS[r.place] if r.place < len(MEDALS) else f"{r.place + 1}."
        line = f"{place} {escape(r.name)}"
        if r.fans_gain:
            line += f" — +{num(r.fans_gain)} {fans_word(r.fans_gain)}"
        if r.mood_delta:
            note = ""
            if r.place < half and r.mood_delta < 0:
                note = f", {MOOD_PRESSURE}"
            elif r.place >= half and r.mood_delta > 0:
                note = f", {MOOD_FIRED_UP}"
            line += f" · {mood_emoji(r.mood_after)} {r.mood_delta:+d}{note}"
        lines.append(line)
    if len(results) > c.RACE_RESULT_LINES:
        lines.append(RACE_MORE.format(n=len(results) - c.RACE_RESULT_LINES))
    return "\n".join([RACE_TITLE, "", *story, "", *lines])


def top(horses: list[dict]) -> str:
    def block(title: str, key: str, fmt) -> list[str]:
        ranked = sorted(horses, key=lambda h: (-h[key], h["name"]))[: c.TOP_SIZE]
        return [title] + [
            f"{i}. {escape(h['name'])} ({escape(h['owner_name'])}) — {fmt(h)}"
            for i, h in enumerate(ranked, 1)
        ]

    return "\n".join(
        block(TOP_FANS, "fans", lambda h: num(h["fans"]))
        + [""]
        + block(TOP_MOOD, "mood", lambda h: f"{mood_emoji(h['mood'])} {h['mood']}")
    )


def trim_report(rows: list[tuple[str, int, int]]) -> str:
    """rows: (name, fans_lost, mood_lost)."""
    lines = [
        TRIM_LINE.format(name=escape(n), fans=num(f), fans_word=fans_word(f), mood=m)
        for n, f, m in rows
    ]
    return "\n".join([TRIM_TITLE, "", *lines])
