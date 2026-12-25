"""Effective printer settings: setup data overridden by the options flow."""

from __future__ import annotations

from typing import Any

from .const import (
    CONF_A4_PROTOCOL,
    CONF_A4_WIDTH,
    CONF_CHANNEL,
    CONF_CHUNK_DELAY,
    CONF_WRITE_MODE,
    CONF_A4_BANDS,
    CONF_A4_FEED,
    CONF_DENSITY,
    CONF_FEED,
    CONF_FONT_SIZE,
    CONF_IDLE_OFF,
    CONF_MARGIN,
    CONF_MODEL,
    DEFAULT_CHUNK_DELAY,
    DEFAULT_FEED,
    DEFAULT_FONT_SIZE,
    DEFAULT_IDLE_OFF,
    DEFAULT_MARGIN,
    MODEL_D11S,
    MODEL_NAME_HINTS,
    MODELS,
    CONF_LABEL_LENGTH,
    CONF_OFFSET,
    CONF_POWER_OFF_ON_DISCONNECT,
    CONF_STARTUP_DELAY,
    CONF_SWITCHBOT_ENTITY,
    DEFAULT_DENSITY,
    DEFAULT_LABEL_LENGTH,
    DEFAULT_OFFSET,
    DEFAULT_STARTUP_DELAY,
)

DEFAULTS: dict[str, Any] = {
    CONF_SWITCHBOT_ENTITY: "",
    CONF_STARTUP_DELAY: DEFAULT_STARTUP_DELAY,
    CONF_LABEL_LENGTH: DEFAULT_LABEL_LENGTH,
    CONF_DENSITY: DEFAULT_DENSITY,
    CONF_POWER_OFF_ON_DISCONNECT: False,
    CONF_OFFSET: DEFAULT_OFFSET,
    # Entries made before the A4 printer was supported are all D11s.
    CONF_MODEL: MODEL_D11S,
    CONF_MARGIN: DEFAULT_MARGIN,
    CONF_FONT_SIZE: DEFAULT_FONT_SIZE,
    CONF_CHANNEL: "auto",
    CONF_CHUNK_DELAY: DEFAULT_CHUNK_DELAY,
    CONF_A4_PROTOCOL: "app",
    CONF_A4_WIDTH: 1648,
    CONF_WRITE_MODE: "fast",
    CONF_A4_BANDS: "single",
    CONF_A4_FEED: "command",
    CONF_FEED: DEFAULT_FEED,
    CONF_IDLE_OFF: DEFAULT_IDLE_OFF,
}


def entry_settings(entry) -> dict[str, Any]:
    """Return the settings in effect for a config entry.

    Options win over the original setup data, including an empty SwitchBot
    entity: clearing it in the options must not fall back to the entity that
    was chosen during setup.
    """
    options = getattr(entry, "options", None) or {}
    return {**DEFAULTS, **(entry.data or {}), **options}


def switchbot_entity(settings: dict[str, Any]) -> str | None:
    """The configured power-button entity, or None when the printer is switched on by hand."""
    return (settings.get(CONF_SWITCHBOT_ENTITY) or "").strip() or None


def printer_model(settings: dict[str, Any]) -> str:
    """The configured printer model, ``d11s`` or ``a4``."""
    model = settings.get(CONF_MODEL)
    return model if model in MODELS else MODEL_D11S


def model_from_name(name: str | None) -> str | None:
    """Recognise the model from a Bluetooth name, or None."""
    lowered = (name or "").lower()
    for model, hints in MODEL_NAME_HINTS.items():
        if any(hint in lowered for hint in hints):
            return model
    return None
