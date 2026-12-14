import io
import random

from PIL import Image

from umagram import config as c
from umagram import prompts, texts
from umagram.images import ImageGen, parse_users, shrink


def test_parse_users():
    assert parse_users("@Alice, bob  ,carol_1\n") == {"alice", "bob", "carol_1"}
    assert parse_users("") == set()
    gen = ImageGen("k", parse_users("@Alice"))
    assert gen.enabled_for("alice") and gen.enabled_for("ALICE")
    assert not gen.enabled_for("bob") and not gen.enabled_for(None)


def test_every_care_line_has_a_scene():
    for key, _button, _hint, good, bad in texts.ACTIVITIES:
        scenes_good, scenes_bad = prompts.CARE_SCENES[key]
        assert len(scenes_good) == len(good) and len(scenes_bad) == len(bad)
    assert "strawberry ice cream" in prompts.care_prompt("snack", True, 4)


def test_race_prompts():
    assert len(prompts.RACE_SCENES) >= 30
    assert prompts.finishing_order(2, 2) == (
        "The contestant from picture 1 is in the lead and the contestant from picture 2 is last."
    )
    # More racers than are drawn: nobody in the picture is called last.
    assert prompts.finishing_order(3, 8).endswith("picture 3 is third.")
    text = prompts.race_prompt(4, 4, random.Random(0))
    assert "The 4 attached pictures" in text and "picture 4 is last" in text


def test_shrink():
    buf = io.BytesIO()
    Image.new("RGBA", (3000, 1500), "red").save(buf, "PNG")
    out = Image.open(io.BytesIO(shrink(buf.getvalue())))
    assert max(out.size) == c.IMAGE_REFERENCE_MAX_SIDE and out.format == "JPEG"
