from __future__ import annotations

import io
import json
import textwrap
from typing import Any, Dict

import allure
from allure_commons.types import AttachmentType
from PIL import Image, ImageDraw, ImageFont


def attach_text(name: str, text: str) -> None:
	allure.attach(text, name=name, attachment_type=AttachmentType.TEXT)


def attach_json(name: str, payload: Dict[str, Any]) -> None:
	formatted = json.dumps(payload, indent=2, ensure_ascii=False)
	allure.attach(formatted, name=name, attachment_type=AttachmentType.JSON)


def _render_text_to_png_bytes(text: str, *, width: int = 1000, padding: int = 12) -> bytes:
	wrapped_lines = []
	for line in text.splitlines() or [""]:
		wrapped_lines.extend(textwrap.wrap(line, width=110) or [""])
	font = ImageFont.load_default()
	line_height = font.getbbox("Hg")[3] + 4
	height = padding * 2 + max(1, len(wrapped_lines)) * line_height
	image = Image.new("RGB", (width, height), color=(255, 255, 255))
	draw = ImageDraw.Draw(image)
	y = padding
	for line in wrapped_lines:
		draw.text((padding, y), line, font=font, fill=(0, 0, 0))
		y += line_height
	buf = io.BytesIO()
	image.save(buf, format="PNG")
	return buf.getvalue()


def attach_screenshot_from_text(name: str, text: str) -> None:
	png_bytes = _render_text_to_png_bytes(text)
	allure.attach(png_bytes, name=name, attachment_type=AttachmentType.PNG)