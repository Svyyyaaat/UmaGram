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
MOOD_WIN_RATIO = 5  # mood 100 is this many times as likely to win as mood 0

# Daily activity (/care)
# Per activity: (mood gain range, mood loss range, chance of the loss).
# All four average about +9; they differ only in how much they swing.
CARE = {
    "rest": ((9, 10), (1, 3), 0.05),
    "walk": ((10, 12), (6, 10), 0.10),
    "snack": ((12, 16), (8, 14), 0.20),
    "training": ((16, 22), (10, 18), 0.30),
}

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

# Generated pictures (only with OPENAI_API_KEY set, only for players listed in IMAGE_USERS)
IMAGE_MODEL = "gpt-image-2.6-flare"
CARE_IMAGE_SIZE = "816x816"  # the smallest square the API accepts
CARE_IMAGE_QUALITY = "low"
RACE_IMAGE_SIZE = "1536x1024"
RACE_IMAGE_QUALITY = "medium"  # "low" loses or duplicates contestants in group pictures
RACE_IMAGE_MAX_CONTESTANTS = 5
IMAGE_REFERENCE_MAX_SIDE = 768  # reference pictures are shrunk to this before sending
IMAGE_TIMEOUT = 180  # seconds

NAME_MAX_LEN = 30
TOP_SIZE = 10
RACE_RESULT_LINES = 20
