"""Semantic colors from the Figma library, with the locked AV focus/status roles."""

from dataclasses import dataclass, field
from importlib.resources import files
import json


@dataclass(frozen=True)
class Palette:
    bg: str
    surface: str
    subtle: str
    selected: str
    hover: str
    line: str
    strong: str
    ink: str
    muted: str
    accent: str
    focus: str
    action: str
    on_action: str
    signal: str
    ok: str = field(default_factory=lambda: _tokens["vallum"]["ok"])
    warn: str = field(default_factory=lambda: _tokens["vallum"]["warn"])
    error: str = field(default_factory=lambda: _tokens["vallum"]["error"])


_tokens = json.loads(files("gradio_ashlar").joinpath("_mina", "tokens.json").read_text(encoding="utf-8"))
VALLUM = Palette(**_tokens["vallum"])
ABYSSUS = Palette(**_tokens["abyssus"])
