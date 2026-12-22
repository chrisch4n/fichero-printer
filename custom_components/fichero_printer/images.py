"""Load pictures and documents from the card, a URL, a file or an entity."""

from __future__ import annotations

import base64
import binascii
import io
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

# Labels are at most 96 dots high; anything bigger is only wasted transfer.
MAX_IMAGE_BYTES = 10 * 1024 * 1024
FETCH_TIMEOUT = 15


def decode_image(raw: bytes) -> Image.Image:
    """Open image bytes, honouring the EXIF orientation of photos."""
    if len(raw) > MAX_IMAGE_BYTES:
        raise HomeAssistantError("The image is larger than 10 MB")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as err:
        raise HomeAssistantError(f"Not a readable image: {err}") from err
    return ImageOps.exif_transpose(image)


def decode_data_url(data: str) -> Image.Image:
    """Decode a ``data:image/...;base64,...`` URL or plain base64."""
    if data.startswith("data:"):
        data = data.split(",", 1)[-1]
    try:
        raw = base64.b64decode(data, validate=False)
    except (binascii.Error, ValueError) as err:
        raise HomeAssistantError("The image data is not valid base64") from err
    return decode_image(raw)


async def async_load_image(
    hass: HomeAssistant,
    *,
    data: str | None = None,
    source: str | None = None,
    entity_id: str | None = None,
) -> Image.Image | None:
    """Return the picture from whichever source is given, or None."""
    if data:
        return await hass.async_add_executor_job(decode_data_url, data)
    if entity_id:
        domain = entity_id.split(".", 1)[0]
        if domain == "camera":
            from homeassistant.components.camera import async_get_image
        elif domain == "image":
            from homeassistant.components.image import async_get_image
        else:
            raise HomeAssistantError("Only camera and image entities provide pictures")
        snapshot = await async_get_image(hass, entity_id)
        return await hass.async_add_executor_job(decode_image, snapshot.content)
    if not source:
        return None
    raw = await async_load_bytes(hass, source, MAX_IMAGE_BYTES, "image")
    return await hass.async_add_executor_job(decode_image, raw)


def decode_base64(data: str, what: str = "file") -> bytes:
    """Decode a data URL or plain base64."""
    if data.startswith("data:"):
        data = data.split(",", 1)[-1]
    try:
        return base64.b64decode(data, validate=False)
    except (binascii.Error, ValueError) as err:
        raise HomeAssistantError(f"The {what} data is not valid base64") from err


async def async_load_bytes(hass: HomeAssistant, source: str, max_bytes: int, what: str = "file") -> bytes:
    """Read a URL, a /local/ path or a file in an allowed folder."""
    source = source.strip()
    limit = f"The {what} is larger than {max_bytes // (1024 * 1024)} MB"
    if source.startswith(("http://", "https://")):
        from homeassistant.helpers.aiohttp_client import async_get_clientsession

        session = async_get_clientsession(hass)
        chunks: list[bytes] = []
        size = 0
        try:
            async with session.get(source, timeout=FETCH_TIMEOUT) as response:
                response.raise_for_status()
                # read(n) returns what has arrived so far; collect until the end.
                async for chunk in response.content.iter_chunked(64 * 1024):
                    size += len(chunk)
                    if size > max_bytes:
                        raise HomeAssistantError(limit)
                    chunks.append(chunk)
        except HomeAssistantError:
            raise
        except Exception as err:
            raise HomeAssistantError(f"Could not download the {what}: {err}") from err
        return b"".join(chunks)
    if source.startswith("/local/"):
        # Same mapping as Home Assistant's web server: /local/ is config/www.
        path = Path(hass.config.path("www", source.removeprefix("/local/")))
    else:
        path = Path(source)
    if not path.is_absolute() or not hass.config.is_allowed_path(str(path)):
        raise HomeAssistantError(
            f"Not allowed to read {source}: use a /local/ path, a URL, or a folder "
            "listed under allowlist_external_dirs"
        )
    try:
        size = await hass.async_add_executor_job(lambda: path.stat().st_size)
        if size > max_bytes:
            raise HomeAssistantError(limit)
        return await hass.async_add_executor_job(path.read_bytes)
    except OSError as err:
        raise HomeAssistantError(f"Could not read the {what}: {err}") from err
