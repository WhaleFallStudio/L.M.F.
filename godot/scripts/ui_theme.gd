extends RefCounted
class_name UITheme

## Shared colours and control factories for the Godot build.

const BG_TOP := Color("#0a0e1c")
const BG_BOTTOM := Color("#141e38")
const BG_DEEP := Color("#070a14")
const PANEL := Color("#1a2036")
const PANEL_LIGHT := Color("#222a44")
const PANEL_DARK := Color("#121828")
const BORDER := Color("#3a466c")
const BORDER_LIGHT := Color("#5c6e9e")
const TEXT := Color("#e8eef8")
const MUTED := Color("#94a0b8")
const DIM := Color("#626c84")
const ACCENT := Color("#60ceff")
const ACCENT_DARK := Color("#2e80b0")
const GOLD := Color("#ffd260")
const GREEN := Color("#6ce294")
const RED := Color("#ff6c76")
const FLOOR_A := Color("#1e263a")
const FLOOR_B := Color("#242d44")
const GRID := Color("#34405e")
const WALL := Color("#444e68")
const WALL_LIGHT := Color("#60708a")
const WALL_DARK := Color("#2e364a")
const GLASS := Color("#60c8e0")
const MIRROR := Color("#d6eaff")
const LIGHT := Color("#fff4a8")
const GOAL := Color("#ffd260")

const FONT_PATH := "res://assets/fonts/cjk_system_font.tres"


static func load_font() -> Font:
    var resource = load(FONT_PATH)
    if resource is Font:
        return resource
    return ThemeDB.fallback_font


static func make_style(
    bg: Color,
    border: Color,
    radius: int = 10,
    border_width: int = 1
) -> StyleBoxFlat:
    var style := StyleBoxFlat.new()
    style.bg_color = bg
    style.border_color = border
    style.corner_radius_top_left = radius
    style.corner_radius_top_right = radius
    style.corner_radius_bottom_left = radius
    style.corner_radius_bottom_right = radius
    style.border_width_left = border_width
    style.border_width_top = border_width
    style.border_width_right = border_width
    style.border_width_bottom = border_width
    style.content_margin_left = 16.0
    style.content_margin_right = 16.0
    style.content_margin_top = 8.0
    style.content_margin_bottom = 8.0
    return style


static func build() -> Theme:
    var result := Theme.new()
    result.default_font = load_font()
    result.default_font_size = 18

    result.set_stylebox(
        "normal", "Button",
        make_style(PANEL_LIGHT, BORDER, 10, 1)
    )
    result.set_stylebox(
        "hover", "Button",
        make_style(PANEL_LIGHT.lightened(0.08), BORDER_LIGHT, 10, 1)
    )
    result.set_stylebox(
        "pressed", "Button",
        make_style(PANEL, ACCENT, 10, 1)
    )
    result.set_stylebox(
        "disabled", "Button",
        make_style(PANEL_DARK, BORDER, 10, 1)
    )
    result.set_stylebox(
        "focus", "Button",
        make_style(Color(0, 0, 0, 0), ACCENT, 10, 2)
    )
    result.set_color("font_color", "Button", TEXT)
    result.set_color("font_hover_color", "Button", Color.WHITE)
    result.set_color("font_pressed_color", "Button", BG_DEEP)
    result.set_color("font_disabled_color", "Button", DIM)
    result.set_font_size("font_size", "Button", 20)

    result.set_stylebox(
        "panel", "PanelContainer",
        make_style(PANEL, BORDER, 14, 1)
    )
    result.set_color("font_color", "Label", TEXT)
    result.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.7))
    result.set_constant("shadow_offset_x", "Label", 1)
    result.set_constant("shadow_offset_y", "Label", 2)

    result.set_stylebox(
        "normal", "LineEdit",
        make_style(PANEL_DARK, BORDER, 8, 1)
    )
    result.set_stylebox(
        "focus", "LineEdit",
        make_style(PANEL_DARK, ACCENT, 8, 2)
    )
    result.set_color("font_color", "LineEdit", TEXT)
    result.set_color("caret_color", "LineEdit", ACCENT)
    result.set_color("placeholder_color", "LineEdit", DIM)
    result.set_font_size("font_size", "LineEdit", 18)

    result.set_color("default_color", "RichTextLabel", TEXT)
    result.set_font_size("normal_font_size", "RichTextLabel", 18)

    result.set_stylebox(
        "panel", "Panel",
        make_style(PANEL, BORDER, 14, 1)
    )
    result.set_stylebox(
        "panel", "PopupPanel",
        make_style(PANEL, BORDER, 10, 1)
    )
    return result


static func make_button(text: String, primary: bool = false) -> Button:
    var button := Button.new()
    button.text = text
    button.custom_minimum_size = Vector2(200, 44)
    button.focus_mode = Control.FOCUS_ALL
    if primary:
        button.add_theme_stylebox_override(
            "normal", make_style(ACCENT, ACCENT.lightened(0.2), 10, 1)
        )
        button.add_theme_stylebox_override(
            "hover",
            make_style(ACCENT.lightened(0.1), ACCENT, 10, 1)
        )
        button.add_theme_stylebox_override(
            "pressed", make_style(ACCENT_DARK, ACCENT, 10, 1)
        )
        button.add_theme_color_override("font_color", BG_DEEP)
        button.add_theme_color_override("font_hover_color", BG_DEEP)
        button.add_theme_color_override("font_pressed_color", TEXT)
    return button


static func make_label(
    text: String,
    font_size: int = 18,
    color: Color = TEXT
) -> Label:
    var label := Label.new()
    label.text = text
    label.add_theme_font_size_override("font_size", font_size)
    label.add_theme_color_override("font_color", color)
    return label


static func make_heading(text: String, font_size: int = 34) -> Label:
    var label := make_label(text, font_size, GOLD)
    label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
    return label


static func make_panel(bg: Color = PANEL) -> PanelContainer:
    var panel := PanelContainer.new()
    panel.add_theme_stylebox_override(
        "panel", make_style(bg, BORDER, 14, 1)
    )
    return panel


static func add_background(parent: Control) -> TextureRect:
    var gradient := Gradient.new()
    gradient.set_color(0, BG_TOP)
    gradient.set_color(1, BG_BOTTOM)
    var texture := GradientTexture2D.new()
    texture.gradient = gradient
    texture.width = 64
    texture.height = 360
    texture.fill_from = Vector2(0, 0)
    texture.fill_to = Vector2(0, 1)
    var rect := TextureRect.new()
    rect.texture = texture
    rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
    parent.add_child(rect)
    parent.move_child(rect, 0)
    return rect


static func full_rect(control: Control) -> Control:
    control.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    return control


static func center_in_parent(control: Control) -> Control:
    control.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
    return control


static func clear_children(node: Node) -> void:
    for child in node.get_children():
        child.queue_free()
