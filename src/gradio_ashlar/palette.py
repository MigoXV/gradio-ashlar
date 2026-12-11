"""Semantic colors from the Figma library, with the locked AV focus/status roles."""

from dataclasses import dataclass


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
    ok: str = "#6F8F83"
    warn: str = "#B09464"
    error: str = "#A96F74"


VALLUM = Palette(
    bg="#F8F7F2", surface="#FCFBF8", subtle="#EEECE5", selected="#E3E9E5",
    hover="#EDF1EE", line="#D8DCD7", strong="#C7CDC8", ink="#252A2A",
    muted="#656C69", accent="#5D706C", focus="#78968F", action="#252A2A",
    on_action="#F8F7F2", signal="#637774",
)
ABYSSUS = Palette(
    bg="#080A0D", surface="#111820", subtle="#151E27", selected="#1D2B37",
    hover="#16212A", line="#273746", strong="#3A5268", ink="#E7EEF4",
    muted="#AAB7C3", accent="#9FC4E2", focus="#789FBE", action="#9FC4E2",
    on_action="#080A0D", signal="#9FC4E2",
)
