"""Optional generated pictures (OpenAI image API) for selected players."""

import base64
import io
import logging
import random

import aiohttp
from aiogram import Bot
from PIL import Image

from . import config as c
from . import prompts

log = logging.getLogger(__name__)
API_URL = "https://api.openai.com/v1/images/edits"


def parse_users(raw: str) -> set[str]:
    """'@Alice, bob' -> {'alice', 'bob'}"""
    return {u.strip().lstrip("@").lower() for u in raw.replace(",", " ").split() if u.strip("@ ")}


def shrink(data: bytes) -> bytes:
    """Downscale a reference picture: smaller references cost fewer input tokens."""
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((c.IMAGE_REFERENCE_MAX_SIDE, c.IMAGE_REFERENCE_MAX_SIDE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


class ImageGen:
    def __init__(self, api_key: str, users: set[str]):
        self.api_key = api_key
        self.users = users

    def enabled_for(self, username: str | None) -> bool:
        return bool(username) and username.lower() in self.users

    async def generate(self, prompt: str, references: list[bytes], size: str, quality: str) -> bytes | None:
        form = aiohttp.FormData()
        form.add_field("model", c.IMAGE_MODEL)
        form.add_field("prompt", prompt)
        form.add_field("size", size)
        form.add_field("quality", quality)
        field = "image" if len(references) == 1 else "image[]"
        for i, ref in enumerate(references, 1):
            form.add_field(field, ref, filename=f"{i}.jpg", content_type="image/jpeg")
        try:
            timeout = aiohttp.ClientTimeout(total=c.IMAGE_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout, trust_env=True) as session:
                async with session.post(
                    API_URL, data=form, headers={"Authorization": f"Bearer {self.api_key}"}
                ) as resp:
                    body = await resp.json(content_type=None)
            if resp.status != 200:
                log.warning("image generation failed: HTTP %s %s", resp.status,
                            (body.get("error") or {}).get("message"))
                return None
            return base64.b64decode(body["data"][0]["b64_json"])
        except Exception:
            log.exception("image generation failed")
            return None

    async def _reference(self, bot: Bot, photo_id: str) -> bytes | None:
        try:
            buf = await bot.download(photo_id)
            return shrink(buf.read())
        except Exception:
            log.exception("could not load a reference picture")
            return None

    async def care(self, bot: Bot, horse: dict, activity: str, good: bool, index: int) -> bytes | None:
        if not horse["photo_id"]:
            return None
        ref = await self._reference(bot, horse["photo_id"])
        if not ref:
            return None
        return await self.generate(
            prompts.care_prompt(activity, good, index), [ref], c.CARE_IMAGE_SIZE, c.CARE_IMAGE_QUALITY
        )

    async def race(self, bot: Bot, finishers: list[dict], rng: random.Random) -> bytes | None:
        """finishers: horses in finishing order. Draws the first few that have a picture."""
        refs = []
        for horse in finishers:
            if horse["photo_id"] and len(refs) < c.RACE_IMAGE_MAX_CONTESTANTS:
                ref = await self._reference(bot, horse["photo_id"])
                if ref:
                    refs.append(ref)
        if len(refs) < 2:
            return None
        return await self.generate(
            prompts.race_prompt(len(refs), len(finishers), rng), refs,
            c.RACE_IMAGE_SIZE, c.RACE_IMAGE_QUALITY,
        )
