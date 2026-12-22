"""PDF documents and to-do lists as print content."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN, MODEL_A4
from .images import async_load_bytes, decode_base64
from .page import A4_WIDTH_PX, DOTS_PER_MM
from .pdf import MAX_PDF_BYTES, PDF_REQUIREMENT, render_pdf


async def async_pdf_pages(
    hass: HomeAssistant,
    *,
    data: str | None = None,
    source: str | None = None,
    pages: str | None = None,
    margin_mm: float = 6.0,
    width_px: int = A4_WIDTH_PX,
) -> list | None:
    """Render the PDF from the card or a path/URL as page images, or None."""
    if not data and not source:
        return None
    raw = decode_base64(data, "PDF") if data else await async_load_bytes(hass, source, MAX_PDF_BYTES, "PDF")
    if len(raw) > MAX_PDF_BYTES:
        raise HomeAssistantError("The PDF is larger than 20 MB")
    if b"%PDF" not in raw[:1024]:
        raise HomeAssistantError("The file is not a PDF")
    try:
        # Installed on first use: printing labels must not depend on it.
        from homeassistant.requirements import async_process_requirements

        await async_process_requirements(hass, DOMAIN, [PDF_REQUIREMENT], False)
    except Exception as err:
        raise HomeAssistantError(f"Could not install {PDF_REQUIREMENT} for PDF printing: {err}") from err
    width = width_px - 2 * round(margin_mm * DOTS_PER_MM)
    try:
        return await hass.async_add_executor_job(render_pdf, raw, width, pages)
    except ValueError as err:
        raise HomeAssistantError(str(err)) from err


def todo_lines(title: str, items: list[dict], model: str) -> str:
    """A to-do list as a checklist: Markdown for A4 pages, plain boxes on labels."""
    if not items:
        raise HomeAssistantError(f"The list {title} has no entries to print")
    if model == MODEL_A4:
        lines = [f"# {title}"]
        for item in items:
            box = "x" if item.get("status") == "completed" else " "
            lines.append(f"- [{box}] {item.get('summary', '').strip()}")
            if description := (item.get("description") or "").strip():
                lines.extend(f"  - {line}" for line in description.splitlines() if line.strip())
        return "\n".join(lines)
    return "\n".join(
        f"{'☑' if item.get('status') == 'completed' else '☐'} {item.get('summary', '').strip()}"
        for item in items
    )


async def async_todo_text(hass: HomeAssistant, entity_id: str, include_completed: bool, model: str) -> str:
    """Fetch a to-do list and format it for printing."""
    status = ["needs_action", "completed"] if include_completed else ["needs_action"]
    try:
        response = await hass.services.async_call(
            "todo", "get_items", {"entity_id": entity_id, "status": status},
            blocking=True, return_response=True,
        )
    except Exception as err:
        raise HomeAssistantError(f"Could not read the list {entity_id}: {err}") from err
    items = (response or {}).get(entity_id, {}).get("items", [])
    state = hass.states.get(entity_id)
    title = state.name if state is not None else entity_id
    return todo_lines(title, items, model)
