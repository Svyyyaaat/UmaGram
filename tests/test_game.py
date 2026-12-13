import random
from collections import Counter

from umagram import config as c
from umagram import game


def horses(*moods):
    return [{"user_id": i, "name": f"h{i}", "mood": m} for i, m in enumerate(moods)]


def test_prizes_never_reach_last_place():
    assert game.prizes_for(2) == (500,)
    assert game.prizes_for(3) == (500, 300)
    assert game.prizes_for(4) == (500, 300, 100)
    assert game.prizes_for(30) == (500, 300, 100)


def test_race_places_everyone_once():
    results = game.run_race(horses(10, 50, 90, 30, 70), random.Random(1))
    assert sorted(r.user_id for r in results) == [0, 1, 2, 3, 4]
    assert [r.fans_gain for r in results] == [500, 300, 100, 0, 0]
    assert results[2].mood_delta == 0  # middle of an odd field


def test_mood_helps_but_modestly():
    rng = random.Random(7)
    wins = Counter(game.run_race(horses(100, 50, 50, 50, 50), rng)[0].user_id for _ in range(20000))
    assert 0.34 < wins[0] / 20000 < 0.38  # 36% expected vs 20% at equal mood


def test_race_mood_usually_follows_result():
    rng = random.Random(3)
    first = [game.race_mood_delta(0, 6, rng) for _ in range(5000)]
    last = [game.race_mood_delta(5, 6, rng) for _ in range(5000)]
    assert 0.75 < first.count(c.RACE_MOOD_STEP) / 5000 < 0.85
    assert 0.75 < last.count(-c.RACE_MOOD_STEP) / 5000 < 0.85
    assert set(first) == set(last) == {c.RACE_MOOD_STEP, -c.RACE_MOOD_STEP}


def test_care_roll_ranges():
    rng = random.Random(5)
    averages = {}
    for activity, (good, bad, bad_chance) in c.CARE.items():
        rolls = [game.care_roll(activity, rng) for _ in range(5000)]
        losses = [r for r in rolls if r < 0]
        assert abs(len(losses) / 5000 - bad_chance) < 0.03
        assert all(-bad[1] <= r <= -bad[0] for r in losses)
        assert all(good[0] <= r <= good[1] for r in rolls if r > 0)
        averages[activity] = sum(rolls) / 5000
    # Every activity averages about +9: they differ in swing, not in value.
    assert all(8.5 < avg < 9.5 for avg in averages.values()), averages
    # Risk grows from rest to training.
    chances = [c.CARE[k][2] for k in ("rest", "walk", "snack", "training")]
    assert chances == sorted(chances)


def test_activity_texts_match_config():
    from umagram import texts
    assert [a[0] for a in texts.ACTIVITIES] == list(c.CARE)


def test_mood_is_clamped():
    r = game.Result(1, "x", 0, 500, mood_before=95, mood_delta=10)
    assert r.mood_after == 100
    assert game.clamp_mood(-3) == 0


def test_trim_fans():
    assert game.trim_fans(5000) == 4500
    assert game.trim_fans(300) == 200  # minimum loss of 100
    assert game.trim_fans(40) == 0


def test_friendly_match_odds_and_mood():
    rng = random.Random(11)
    a, b = {"user_id": 1, "mood": 100}, {"user_id": 2, "mood": 0}
    runs = [game.friendly_match(a, b, rng) for _ in range(20000)]
    assert 0.81 < sum(w is a for w, *_ in runs) / 20000 < 0.855  # 5:1 odds
    assert 0.77 < sum(wd > 0 for _, _, wd, _ in runs) / 20000 < 0.83
    assert 0.77 < sum(ld < 0 for *_, ld in runs) / 20000 < 0.83
