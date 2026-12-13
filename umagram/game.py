"""Pure game rules: no Telegram, no database."""

import random
from dataclasses import dataclass

from . import config as c


def clamp_mood(mood: int) -> int:
    return max(c.MOOD_MIN, min(c.MOOD_MAX, mood))


def win_weight(mood: int) -> float:
    """Chance to win is proportional to this: 1 at mood 0, MOOD_WIN_RATIO at mood 100.

    Every extra point of mood multiplies the weight by the same factor.
    """
    return c.MOOD_WIN_RATIO ** (clamp_mood(mood) / c.MOOD_MAX)


def care_roll(activity: str, rng: random.Random) -> int:
    """Mood change from the daily activity: usually up, sometimes down."""
    good, bad, bad_chance = c.CARE[activity]
    if rng.random() < bad_chance:
        return -rng.randint(*bad)
    return rng.randint(*good)


def prizes_for(n: int) -> tuple[int, ...]:
    """Fans by place. The last place never gets a prize."""
    return c.PRIZES[: max(1, min(len(c.PRIZES), n - 1))]


def race_mood_delta(place: int, n: int, rng: random.Random) -> int:
    """Top half usually cheers up, bottom half usually gets sad; sometimes reversed."""
    half = n // 2
    if place < half:
        usual = c.RACE_MOOD_STEP
    elif place >= n - half:
        usual = -c.RACE_MOOD_STEP
    else:
        return 0
    return -usual if rng.random() < c.RACE_MOOD_FLIP_CHANCE else usual


@dataclass
class Result:
    user_id: int
    name: str
    place: int  # 0-based
    fans_gain: int
    mood_before: int
    mood_delta: int  # as rolled; the stored mood is clamped

    @property
    def mood_after(self) -> int:
        return clamp_mood(self.mood_before + self.mood_delta)


def run_race(horses: list[dict], rng: random.Random) -> list[Result]:
    """horses: dicts with user_id, name, mood. Returns results in finishing order."""
    pool = list(horses)
    order = []
    while pool:
        pick = rng.choices(pool, weights=[win_weight(h["mood"]) for h in pool])[0]
        pool.remove(pick)
        order.append(pick)
    n = len(order)
    prizes = prizes_for(n)
    return [
        Result(
            user_id=h["user_id"],
            name=h["name"],
            place=i,
            fans_gain=prizes[i] if i < len(prizes) else 0,
            mood_before=h["mood"],
            mood_delta=race_mood_delta(i, n, rng),
        )
        for i, h in enumerate(order)
    ]


def trim_fans(fans: int) -> int:
    """Fans left after the weekly trim of a neglected horse."""
    loss = max(c.TRIM_FANS_MIN, round(fans * c.TRIM_FANS_RATIO))
    return max(0, fans - loss)


def friendly_match(a: dict, b: dict, rng: random.Random) -> tuple[dict, dict, int, int]:
    """One-on-one on the training field. Returns (winner, loser, winner_mood_delta, loser_mood_delta)."""
    a_wins = rng.random() < win_weight(a["mood"]) / (win_weight(a["mood"]) + win_weight(b["mood"]))
    winner, loser = (a, b) if a_wins else (b, a)
    step = c.FRIENDLY_MOOD_STEP
    w_delta = -step if rng.random() < c.RACE_MOOD_FLIP_CHANCE else step
    l_delta = step if rng.random() < c.RACE_MOOD_FLIP_CHANCE else -step
    return winner, loser, w_delta, l_delta
