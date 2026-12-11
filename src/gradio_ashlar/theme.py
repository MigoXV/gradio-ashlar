"""Gradio-native light/dark theme and its scoped component styles."""

from dataclasses import asdict
from importlib.resources import files
from typing import TypedDict
from urllib.parse import quote

from gradio import themes

from .palette import ABYSSUS, VALLUM, Palette


# Gradio also consumes these hue scales directly in its Svelte controls.
_NEUTRAL = themes.colors.Color(
    VALLUM.surface, VALLUM.bg, VALLUM.subtle, VALLUM.line, VALLUM.strong,
    VALLUM.muted, VALLUM.accent, ABYSSUS.strong, ABYSSUS.line,
    ABYSSUS.surface, ABYSSUS.bg,
)
_ACCENT = themes.colors.Color(
    VALLUM.hover, VALLUM.selected, VALLUM.line, ABYSSUS.action, ABYSSUS.focus,
    VALLUM.focus, VALLUM.accent, VALLUM.ink, ABYSSUS.strong, ABYSSUS.line, ABYSSUS.bg,
)

# Each entry is a native Base.set() pair (light and _dark).
_NATIVE_ROLES = {
    "bg": "body_background_fill block_background_fill panel_background_fill",
    "surface": "background_fill_primary input_background_fill input_background_fill_focus "
               "checkbox_background_color checkbox_background_color_focus checkbox_label_background_fill "
               "button_secondary_background_fill table_odd_background_fill",
    "subtle": "background_fill_secondary code_background_fill table_even_background_fill "
              "error_background_fill stat_background_fill button_cancel_background_fill",
    "ink": "body_text_color block_label_text_color block_title_text_color accordion_text_color "
           "checkbox_label_text_color checkbox_label_text_color_selected table_text_color "
           "button_secondary_text_color button_secondary_text_color_hover button_cancel_text_color "
           "button_cancel_text_color_hover error_text_color",
    "muted": "body_text_color_subdued input_placeholder_color block_info_text_color",
    "line": "border_color_primary block_border_color panel_border_color input_border_color "
            "checkbox_border_color checkbox_label_border_color button_secondary_border_color table_border_color",
    "strong": "border_color_accent_subdued input_border_color_hover checkbox_border_color_hover "
              "checkbox_label_border_color_hover checkbox_label_border_color_selected button_secondary_border_color_hover",
    "selected": "color_accent_soft checkbox_label_background_fill_selected table_row_focus",
    "hover": "input_background_fill_hover checkbox_background_color_hover checkbox_label_background_fill_hover "
             "button_secondary_background_fill_hover button_cancel_background_fill_hover",
    "accent": "link_text_color link_text_color_hover link_text_color_active link_text_color_visited "
              "loader_color slider_color checkbox_background_color_selected checkbox_border_color_selected",
    "focus": "border_color_accent input_border_color_focus checkbox_border_color_focus",
    "action": "button_primary_background_fill button_primary_border_color button_primary_border_color_hover",
    "on_action": "button_primary_text_color button_primary_text_color_hover",
    "error": "error_border_color error_icon_color button_cancel_border_color button_cancel_border_color_hover",
}


class Ashlar(themes.Base):
    """Vallum in Gradio light mode and Abyssus in dark mode."""

    def __init__(self) -> None:
        super().__init__(
            primary_hue=_ACCENT, secondary_hue=_ACCENT, neutral_hue=_NEUTRAL,
            radius_size="md", font=["Inter", "Noto Sans SC", "Noto Sans CJK SC", "system-ui", "sans-serif"],
            font_mono=["ui-monospace", "monospace"],
        )
        self.name = "ashlar"
        values = {}
        for role, names in _NATIVE_ROLES.items():
            for name in names.split():
                values[name] = getattr(VALLUM, role)
                values[f"{name}_dark"] = getattr(ABYSSUS, role)
        self.set(
            **values,
            color_accent="*link_text_color",
            button_primary_background_fill_hover=VALLUM.accent,
            button_primary_background_fill_hover_dark=ABYSSUS.ink,
            body_text_size="14px", prose_text_size="14px", chatbot_text_size="14px",
            block_radius="6px", input_radius="6px", table_radius="6px", container_radius="6px",
            block_padding="8px", block_border_width="0px", block_shadow="none",
            block_label_background_fill="transparent", block_label_background_fill_dark="transparent",
            block_title_background_fill="transparent", block_title_background_fill_dark="transparent",
            block_label_padding="0", block_label_text_size="13px", block_title_text_size="17px",
            section_header_text_size="17px", layout_gap="14px", form_gap_width="8px",
            input_padding="7px 12px", input_text_size="14px", input_shadow="none", input_shadow_focus="none",
            button_border_width="1px", button_medium_radius="6px", button_medium_padding="7px 14px",
            button_medium_text_size="13px", button_medium_text_weight="500", button_small_radius="6px",
            button_large_radius="6px", shadow_drop="none", shadow_drop_lg="none",
        )

    def _get_theme_css(self) -> str:
        """Serve the component styles through Gradio's theme stylesheet."""
        scope = ".gradio-container"
        assets = files("gradio_ashlar")
        return "\n".join((
            super()._get_theme_css(),
            _variables(scope, VALLUM),
            _variables(f".dark {scope}, {scope}.dark", ABYSSUS),
            assets.joinpath("components.css").read_text(encoding="utf-8"),
            assets.joinpath("_mina", "native.css").read_text(encoding="utf-8"),
        ))


class LaunchOptions(TypedDict):
    theme: Ashlar
    css: str


def _variables(selector: str, palette: Palette) -> str:
    rules = [f"  --ashlar-{key.replace('_', '-')}: {value};" for key, value in asdict(palette).items()]
    # The native checkbox and radio images contain their own fill color.
    fill = palette.on_action
    for key, shape in (("checkbox-check", "<path d='M3 8l3 3 7-7' fill='none' stroke-width='2'/>"),
                       ("radio-circle", "<circle cx='8' cy='8' r='3'/>")):
        svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='{fill}' stroke='{fill}'>{shape}</svg>"
        rules.append(f'''  --{key}: url("data:image/svg+xml,{quote(svg)}");''')
    return selector + " {\n" + "\n".join(rules) + "\n}"


def ashlar_launch_options() -> LaunchOptions:
    """Compatibility helper for callers that append their own launch CSS."""
    return {"theme": Ashlar(), "css": ""}
