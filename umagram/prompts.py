"""Prompts for generated pictures (English, sent to the image model)."""

import random

CARE_HEAD = (
    "The attached picture is the reference for a character. The character is whatever the "
    "picture shows. Take only the character from the picture: keep the character clearly "
    "recognisable and keep the picture's art style, but do not reuse the picture's background, "
    "location, pose or expression. Leave out anything the character is holding or carrying in "
    "the picture, and any text."
)
CARE_SETTING = (
    "Draw a completely new place around the character, as the scene describes; if the scene "
    "names no place, choose one that fits it. Nothing of the reference picture's surroundings "
    "appears in the image. The character's pose and expression follow the scene."
)
RACE_HEAD = (
    "The {n} attached pictures are references for {n} different contestants in a race, one "
    "contestant per picture. A contestant is whatever its picture shows. Take only the "
    "contestant itself from each picture, not its background or pose. Keep each contestant "
    "clearly recognisable from its picture. Leave out anything a contestant is holding or "
    "carrying in its picture, and any text. Every contestant appears in the image exactly once."
)
# What makes it a picture of a race rather than figures placed on a landscape.
RACE_COMPOSITION = (
    "The contestants are the subject of the image: they are large, fill most of the frame and "
    "are close together, with only small gaps between them. Each one is caught in mid-motion at "
    "full effort, with a strained, determined or gleeful expression. They and "
    "the setting share the same light, shadows, dust and weather, so the image reads as one "
    "moment and not as a collage. The setting stays behind them as a backdrop."
)
# Picked at random, independently of the scene.
RACE_CAMERAS = [
    "Low camera close in front of the contestants as they charge towards the viewer.",
    "Close side view at ground level, moving with the contestants, the background streaked with motion blur.",
    "Three-quarter view from just ahead of the leader, looking back along the pack.",
    "Close on the leader, with the others right behind and clearly in frame.",
    "Low three-quarter view from the side, the contestants towering over the camera.",
]
TAIL = "No text, logos or watermarks in the image."

# One scene per care outcome line, in the same order as texts.ACTIVITIES:
# {activity key: (scenes for good outcomes, scenes for bad outcomes)}.
CARE_SCENES: dict[str, tuple[list[str], list[str]]] = {
    "rest": (
        [
            "the character has just woken up after a great night's sleep, stretching happily by a sunny bedroom window, full of energy.",
            "the character is lazing on a sofa on a slow afternoon, completely relaxed and content.",
            "the character is curled up under a blanket reading a comic book all day, perfectly happy.",
            "the character is relaxing in a hot bubble bath, steam rising, looking refreshed.",
            "the character is waking from a nap in a patch of warm sunlight, smiling.",
            "the character is at a table covered with board games, cheering after winning, an evening lamp glowing.",
            "the character is lying on a rooftop at night, gazing up at a sky full of stars.",
            "the character has fallen asleep leaning on someone's shoulder on a sofa in front of a glowing TV; only the shoulder of the other person is visible.",
            "the character is wrapped in a blanket by a window, sipping tea while rain runs down the glass.",
            "the character is in cosy pyjamas, brushing their hair before going to bed early, a warm bedside lamp on.",
        ],
        [
            "the character has badly overslept and shuffles around dishevelled and groggy, hair a mess.",
            "the character is covering their ears on a sofa, exhausted and annoyed by loud drilling coming through the wall.",
            "the character has just woken up in an awkward position and is rubbing a stiff neck, grimacing.",
            "the character is sitting up in bed in the dim early morning, sad after a bad dream.",
            "the character is lying wide awake in bed at night, tossing and turning, tired eyes open.",
            "the character is slumped by a window, bored, with nothing to do on a grey day.",
            "the character is sitting glumly on a sofa without a blanket, looking at a washing machine where a favourite blanket is spinning.",
        ],
    ),
    "walk": (
        [
            "the character is coming back from a long walk in a park, happy and glowing.",
            "the character is on a seaside promenade watching a beautiful sunset over the water.",
            "the character is crouching in the grass, delighted, holding up a four-leaf clover.",
            "the character is in an autumn park, offering a small bouquet of red and yellow leaves towards the viewer.",
            "the character is standing at a hidden hilltop spot, proudly showing off a wide view over a city.",
            "the character is strolling down a quiet street, humming a tune with eyes half closed.",
            "the character is feeding ducks at a park pond, laughing as the ducks nibble at their fingers.",
            "the character is walking along a quiet tree-lined alley in a warm breeze, eyes closed in contentment.",
            "the character is sitting in a meadow full of dandelions, weaving a dandelion wreath.",
            "the character is lying on a grassy hill, looking up at fluffy clouds and pointing at one.",
        ],
        [
            "the character is caught in a sudden downpour in a park, soaked to the skin and unhappy.",
            "the character has just stepped into a deep puddle and stands there sulking, one foot soaked.",
            "the character is shivering in a cold wind on an empty street, hugging themselves.",
            "the character is searching through tall grass for a lost hair clip, worried.",
            "the character is sitting exhausted on a kerb halfway to the park, too tired to go on.",
            "the character is sighing quietly in a park, looking at a favourite bench that is already taken by other people.",
            "the character is flinching in fright under a dark sky as lightning flashes over a park.",
        ],
    ),
    "snack": (
        [
            "the character is joyfully devouring a mountain of fresh carrots at a table.",
            "the character is beaming at a café table in front of an enormous parfait.",
            "the character is happily crunching a big red apple outdoors.",
            "the character is at a kitchen table with a tall stack of pancakes, holding out the plate to ask for more.",
            "the character is tasting strawberry ice cream for the first time, eyes sparkling.",
            "the character is at a table with a slice of carrot cake, moved to happy tears.",
            "the character has just found a forgotten sweet in a pocket and holds it up with a little smile.",
            "the character is offering the last piece of cake on a fork towards the viewer, smiling.",
            "the character is warming their hands on a mug of hot cocoa with marshmallows, smiling softly.",
            "the character is proudly holding a tray of home-baked cookies fresh from the oven.",
        ],
        [
            "the character is slumped at a table of empty plates, holding an aching stomach after eating too much.",
            "the character is standing disappointed in front of a bakery display with an empty tray where the favourite pastries were.",
            "the character is staring down, close to tears, at an ice cream that has just fallen on the pavement.",
            "the character has burnt their tongue on hot tea and is wincing, tongue out, over a steaming cup.",
            "the character is looking sadly at a tray of burnt cookies in a slightly smoky kitchen.",
            "the character is standing outside a café whose lights have just gone out, a closed sign on the door.",
            "the character is grimacing after biting into a very sour strawberry.",
        ],
    ),
    "training": (
        [
            "the character is on a running track, jumping for joy next to a stopwatch after setting a personal record.",
            "the character has just finished a great run on a track, full of energy and smiling.",
            "the character is crossing a lap line on a running track, clearly faster than before, looking pleased.",
            "the character is bursting off a starting line on a running track with perfect form.",
            "the character is flying down a running track like the wind after a warm-up.",
            "the character is glowing with pride on a training field after being praised; a coach's hand gives a thumbs up at the edge of the frame.",
            "the character is racing up a steep hill road with ease, not even out of breath.",
            "the character is resting on the grass beside a track after giving their all, tired but satisfied.",
            "the character is on a morning run through dewy grass at sunrise, rosy-cheeked and happy.",
            "the character is on a running track at dusk, eagerly setting off on one more lap just for the love of it.",
        ],
        [
            "the character is lying flat on a running track, completely worn out after overdoing it.",
            "the character is stumbling over their own feet on a running track, frustrated.",
            "the character is sitting on a running track, wincing at a scraped knee.",
            "the character is standing on a running track looking discouraged, unable to find their rhythm.",
            "the character is in sportswear, looking sadly out of a window at a rain-soaked training field.",
            "the character is sitting on a bench by a track with one new sneaker off, rubbing a sore foot.",
            "the character is sitting alone on empty bleachers after a bad practice, silent and frowning.",
        ],
    ),
}

# Daily race variations: (what is happening, light and surroundings).
# The finishing order is inserted between the two.
RACE_SCENES: list[tuple[str, str]] = [
    ("the contestants are racing each other flat out down the final stretch of a turf racecourse towards the finish line, turf flying up behind them.",
     "Bright sunny afternoon, a packed, cheering grandstand."),
    ("the contestants are taking the last bend of a dirt racecourse, racing each other flat out and kicking up dust.",
     "Golden evening light, long shadows, the grandstand glowing in the sunset."),
    ("the contestants are crossing the finish line of a turf racecourse; the leader breaks the finish tape while the others strain to catch up.",
     "Bright afternoon, a cheering grandstand, confetti in the air."),
    ("the race on a turf racecourse has just ended: the winner celebrates just past the finish line while the others arrive behind.",
     "Night race under floodlights, a starry sky, glowing stadium lights and a cheering crowd."),
    ("the contestants are racing each other flat out down the final stretch of a turf racecourse towards the finish line, mud splashing up behind them.",
     "Heavy rain, a muddy track, floodlights on, spectators under umbrellas in the grandstand."),
    ("the contestants are bursting out of the starting gates of a racecourse at the very start of a race.",
     "Early morning mist over the track, soft light."),
    ("the contestants are racing each other across a snow-covered racecourse, snow spraying up behind them.",
     "Falling snow, pale winter light, breath steaming, spectators in scarves."),
    ("the contestants are racing each other along a beach at the water's edge, spray and wet sand flying.",
     "Sunrise over the sea, long reflections on the wet sand."),
    ("the contestants are racing each other along a forest trail, fallen leaves whirling up behind them.",
     "Autumn forest, shafts of light between the trees."),
    ("the contestants are racing each other down a city street closed off for the race, crowds cheering behind barriers.",
     "Night, neon signs and wet asphalt reflecting the lights."),
    ("the contestants are racing each other up a winding mountain road with hairpin bends.",
     "Clear alpine morning, peaks and valleys all around."),
    ("the contestants are racing each other down an avenue lined with cherry trees in full bloom, petals swirling around them.",
     "Soft spring light."),
    ("the contestants are racing each other across desert dunes, sand flying up behind them.",
     "Blazing noon sun, heat haze, a finish arch on the horizon."),
    ("the contestants are racing each other down a country dirt road between fields of sunflowers.",
     "High summer, blue sky, a few villagers cheering by a fence."),
    ("the contestants are racing each other down the home straight of an athletics stadium track.",
     "Night, stadium floodlights, camera flashes sparkling in the stands."),
    ("the contestants are racing each other across a frozen lake, slipping and sliding on the ice.",
     "Polar night with an aurora overhead, the ice glowing green and blue."),
    # --- the weird ones ---
    ("the contestants are racing each other across the surface of the Moon in low gravity, bounding in huge leaps and kicking up moon dust, towards a chequered finish arch.",
     "Black sky, the Earth hanging above the horizon, sharp shadows."),
    ("the contestants are racing each other along the sea floor, trailing bubbles, towards a finish gate made of coral.",
     "Underwater light rays from above, schools of fish watching like spectators."),
    ("the contestants, shrunk to the size of mice, are racing each other across a kitchen table between giant cups, plates and a towering teapot, crumbs flying.",
     "Warm morning light from a kitchen window."),
    ("the contestants are racing each other down a long office corridor on rolling office chairs, papers flying everywhere.",
     "Fluorescent office light, startled office workers cheering from their desks."),
    ("the contestants are racing each other through a supermarket aisle in shopping trolleys, tins and boxes tumbling off the shelves.",
     "Bright shop lighting, astonished shoppers."),
    ("the contestants are racing each other across the tops of the clouds towards a finish line under a rainbow.",
     "Sunset above the clouds, pink and gold light."),
    ("the contestants are racing each other through a medieval market square, scattering chickens and apples.",
     "Banners and timber-framed houses, knights and townsfolk cheering."),
    ("the contestants, shrunk tiny, are racing each other around the top of a giant birthday cake, ploughing through whipped cream between lit candles.",
     "Warm candlelight, a party table blurred in the background."),
    ("the contestants are racing each other down a gigantic water slide in a water park, sending up huge splashes.",
     "Hot summer day, blue sky, onlookers cheering from the pool below."),
    ("the contestants are racing each other across the rooftops of an old town, leaping over the gaps between houses.",
     "Dusk, chimneys and tiled roofs, lit windows below."),
    ("the contestants are racing each other through a prehistoric jungle with a huge tyrannosaurus chasing right behind the pack.",
     "Giant ferns, a smoking volcano in the distance."),
    ("the contestants, shrunk tiny, are racing each other along a sushi restaurant conveyor belt, dodging plates of sushi.",
     "Cosy restaurant light, giant diners watching in surprise."),
    ("the contestants are racing each other through the corridor of a space station in zero gravity, floating and pushing off the walls.",
     "Blinking control panels, a window with a planet outside."),
    ("the contestants are racing each other up a long shopping-mall escalator that is moving the wrong way.",
     "Bright mall lighting, shoppers staring from the neighbouring escalator."),
    ("the contestants are racing each other down the corridor of a haunted mansion.",
     "Midnight, candlelight and moonbeams, friendly ghosts cheering from the portraits and doorways."),
    ("the contestants are racing each other along a racetrack inside a retro video game.",
     "The whole image is drawn as 16-bit pixel art, with a pixel crowd in the stands."),
]

_PLACES = ["is in the lead", "is second", "is third", "is fourth", "is fifth", "is sixth"]


def care_prompt(activity: str, good: bool, index: int) -> str:
    scenes = CARE_SCENES[activity][0 if good else 1]
    return f"{CARE_HEAD}\n\nScene: {scenes[index % len(scenes)]} {CARE_SETTING}\n\n{TAIL}"


def finishing_order(shown: int, total: int) -> str:
    """Sentence placing picture N in place N. `total` is how many raced, `shown` how many are drawn."""
    parts = []
    for i in range(shown):
        place = "is last" if i == shown - 1 and shown == total and shown > 1 else _PLACES[i]
        parts.append(f"the contestant from picture {i + 1} {place}")
    text = ", ".join(parts[:-1]) + (", and " if len(parts) > 2 else " and ") + parts[-1] if len(parts) > 1 else parts[0]
    return text[0].upper() + text[1:] + "."


def race_prompt(shown: int, total: int, rng: random.Random) -> str:
    scene, look = rng.choice(RACE_SCENES)
    return (
        f"{RACE_HEAD.format(n=shown)}\n\n"
        f"Scene: {scene} {finishing_order(shown, total)} {look}\n\n"
        f"{RACE_COMPOSITION} {rng.choice(RACE_CAMERAS)}\n\n{TAIL}"
    )
