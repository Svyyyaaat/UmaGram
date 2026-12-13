"""Game settings. Everything tunable lives here."""

from datetime import time, timedelta, timezone

# All "days" in the game are counted in this timezone (GMT+3).
TZ = timezone(timedelta(hours=3))

RACE_TIME = time(16, 0)  # daily race, local to TZ
TRIM_TIME = time(12, 0)  # weekly "forgotten horses" job, local to TZ
TRIM_WEEKDAY = 0  # Monday

START_FANS = 0
START_MOOD = 50
MOOD_MIN, MOOD_MAX = 0, 100
MOOD_WIN_BONUS = 2  # mood 100 is (1 + this) times as likely to win as mood 0

# Daily activity (/care)
CARE_GOOD = (10, 20)  # mood gain range
CARE_BAD = (5, 15)  # mood loss range
CARE_BAD_CHANCE = 0.15

# Daily race
PRIZES = (500, 300, 100)  # fans for 1st, 2nd, 3rd
RACE_MOOD_STEP = 10
RACE_MOOD_FLIP_CHANCE = 0.2  # winner gets sad / loser gets fired up
DAILY_MOOD_DRIFT = 5  # mood lost by every horse each day

# Friendly matches (/friendly_match): no fans, smaller mood swings
FRIENDLY_MOOD_STEP = 5

# Weekly trim of horses whose owners stopped caring
TRIM_INACTIVE_DAYS = 7
TRIM_FANS_RATIO = 0.1
TRIM_FANS_MIN = 100
TRIM_MOOD = 20

NAME_MAX_LEN = 30
TOP_SIZE = 10
RACE_RESULT_LINES = 20
