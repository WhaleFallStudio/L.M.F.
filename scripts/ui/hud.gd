# Mulan Permissive Software License, Version 2
#
# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
#
# January 2020 http://license.coscl.org.cn/MulanPSL2
#
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the
# Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#          http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY
# KIND, EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
# NON-INFRINGEMENT, MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.

## 游戏 HUD：状态栏、操作提示、小地图、居中提示与设置入口。
##
## 对应原 Python 工程中 play.py 的 draw_ui()、draw_minimap()、
## draw_centered_text() 以及 mods/ui_components.py 的两个按钮类。
class_name Hud
extends CanvasLayer

signal music_volume_changed(value: float)

const NORMAL_HINTS := [
    "Arrow keys: set direction (aiming)",
    "WASD / Arrow keys: move camera",
    "Tab: toggle placement mode",
    "R: reset | P: pause | N/B: next/prev | ESC: quit"
]

const PLACEMENT_HINTS := [
    "Left click: place item | Delete: remove under light",
    "1:/ 2:\\ 3:X 4:+ | Q: cycle items | Tab: exit",
    "WASD: move camera",
    "R: reset | P: pause | N/B: next/prev | ESC: quit"
]

const TOP_BAR_COLOR := Color(0.157, 0.157, 0.235, 0.784)
const HINT_COLOR := Color(0.784, 0.784, 0.784)
const MODE_COLOR := Color(1.0, 1.0, 0.0)
const DEBUG_COLOR := Color(1.0, 1.0, 0.0)

const MINIMAP_SIZE := 150.0
const MINIMAP_MARGIN := 20.0
const BASE_WIDTH := 800.0
const BASE_HEIGHT := 500.0

var settings: GameSettings
var audio: AudioManager

var _root: Control
var _state_label: Label
var _level_label: Label
var _stats_label: Label
var _mode_label: Label
var _debug_label: Label
var _hint_labels: Array[Label] = []
var _overlay_title: Label
var _overlay_subtitle: Label
var _minimap_title: Label
var _minimap: MiniMap
var _gear: SettingsGear
var _panel: SettingsPanel
var _view_size := Vector2(BASE_WIDTH, BASE_HEIGHT)
var _hint_line_height := 18
var _last_placement_active := true
var _last_placement_item := ""

func _ready() -> void:
    _view_size = get_viewport().get_visible_rect().size
    if settings == null:
        settings = GameSettings.new()
        settings.apply_view_size(
            int(_view_size.x),
            int(_view_size.y)
        )
    _build_root()
    _build_top_bar()
    _build_status_labels()
    _build_hints()
    _build_minimap()
    _build_gear()
    _build_overlay()
    _build_settings_panel()
    set_placement(false, "/")
    clear_overlay()

## 更新左上角状态文本。
func set_state_text(text: String) -> void:
    if _state_label != null and _state_label.text != text:
        _state_label.text = text

## 更新关卡进度文本。
func set_level_text(text: String) -> void:
    if _level_label != null and _level_label.text != text:
        _level_label.text = text

## 更新右上角计时与步数文本，并保持右对齐。
func set_stats_text(text: String) -> void:
    if _stats_label == null or _stats_label.text == text:
        return
    _stats_label.text = text
    _stats_label.reset_size()
    _stats_label.position = Vector2(
        _stats_right_edge() - _stats_label.size.x,
        10.0
    )

## 更新放置模式提示条与底部操作提示。
func set_placement(active: bool, item: String) -> void:
    if _mode_label == null:
        return
    var unchanged := active == _last_placement_active
    if unchanged and (not active or item == _last_placement_item):
        return
    _last_placement_active = active
    _last_placement_item = item
    _mode_label.visible = active
    if active:
        var hint := "(1:/ 2:\\ 3:X 4:+ | Q:cycle | Tab:exit)"
        _mode_label.text = "PLACEMENT MODE - Selected: %s %s" % [
            item,
            hint
        ]
        _mode_label.reset_size()
        _mode_label.position = Vector2(
            (_view_size.x - _mode_label.size.x) * 0.5,
            _top_bar_height() + 4.0
        )
    _apply_hints(PLACEMENT_HINTS if active else NORMAL_HINTS)

## 更新左下角调试信息。
func set_debug_text(text: String) -> void:
    if _debug_label == null:
        return
    if _debug_label.text != text:
        _debug_label.text = text
        _debug_label.reset_size()
    _debug_label.position = Vector2(20.0, _debug_y_position())

## 显示屏幕中央的大标题与副标题；标题为空时自动隐藏。
func set_overlay(title: String, subtitle: String, color: Color) -> void:
    if title.is_empty():
        clear_overlay()
        return
    _overlay_title.visible = true
    _overlay_title.text = title
    _overlay_title.add_theme_color_override("font_color", color)
    _overlay_title.reset_size()
    var title_y := _view_size.y * 0.5 - 30.0
    title_y -= _overlay_title.size.y * 0.5
    _overlay_title.position = Vector2(
        (_view_size.x - _overlay_title.size.x) * 0.5,
        title_y
    )
    _overlay_subtitle.visible = not subtitle.is_empty()
    if _overlay_subtitle.visible:
        _overlay_subtitle.text = subtitle
        _overlay_subtitle.add_theme_color_override("font_color", color)
        _overlay_subtitle.reset_size()
        _overlay_subtitle.position = Vector2(
            (_view_size.x - _overlay_subtitle.size.x) * 0.5,
            _view_size.y * 0.5 + 20.0
        )

## 隐藏屏幕中央提示。
func clear_overlay() -> void:
    if _overlay_title != null:
        _overlay_title.visible = false
    if _overlay_subtitle != null:
        _overlay_subtitle.visible = false

## 刷新小地图内容。
func refresh_minimap(
        map_data: Array[Array],
        light_cell: Vector2i,
        camera_rect: Rect2
) -> void:
    if _minimap != null:
        _minimap.refresh(map_data, light_cell, camera_rect)

## 设置面板是否打开。
func is_settings_open() -> bool:
    return _panel != null and _panel.is_open()

## 切换设置面板。
func toggle_settings() -> void:
    if _panel == null:
        return
    var current_volume := 0.7
    if audio != null:
        current_volume = audio.volume
    _panel.toggle_panel(current_volume)

func _build_root() -> void:
    _root = Control.new()
    _root.name = "Root"
    _root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    _root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(_root)

func _build_top_bar() -> void:
    var top_bar := ColorRect.new()
    top_bar.name = "TopBar"
    top_bar.color = TOP_BAR_COLOR
    top_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
    top_bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
    top_bar.offset_bottom = _top_bar_height()
    _root.add_child(top_bar)

## 顶栏高度，用于放置模式提示条等元素避让。
func _top_bar_height() -> float:
    return float(settings.ui_text_size * 4)

## 设置齿轮的边长。
func _gear_size() -> float:
    return float(int(float(settings.button_text_size) * 1.2))

## 右上角计时文本的右边界，避让设置齿轮。
func _stats_right_edge() -> float:
    var margin := float(settings.ui_text_size) + 16.0
    return _view_size.x - _gear_size() - margin

func _build_status_labels() -> void:
    _state_label = _create_label(
        settings.default_text_size,
        Color(1.0, 1.0, 1.0)
    )
    _state_label.name = "StateLabel"
    _state_label.position = Vector2(20.0, 8.0)

    _level_label = _create_label(
        settings.default_text_size,
        Color(1.0, 1.0, 1.0)
    )
    _level_label.name = "LevelLabel"
    _level_label.position = Vector2(
        20.0,
        float(settings.ui_text_size) * 2.25
    )

    _stats_label = _create_label(
        settings.default_text_size,
        Color(1.0, 1.0, 1.0)
    )
    _stats_label.name = "StatsLabel"
    _stats_label.position = Vector2(_stats_right_edge(), 10.0)

    _mode_label = _create_label(
        int(round(float(settings.ui_text_size) * 0.9)),
        MODE_COLOR
    )
    _mode_label.name = "ModeLabel"
    _mode_label.visible = false

func _build_hints() -> void:
    _hint_line_height = int(round(float(settings.ui_text_size) * 1.15))
    var hint_size := int(round(float(settings.ui_text_size) * 0.7))
    for index in 4:
        var label := _create_label(hint_size, HINT_COLOR)
        label.name = "HintLabel%d" % index
        _hint_labels.append(label)
    _debug_label = _create_label(hint_size, DEBUG_COLOR)
    _debug_label.name = "DebugLabel"

func _build_minimap() -> void:
    var origin := Vector2(
        _view_size.x - MINIMAP_SIZE - MINIMAP_MARGIN,
        _view_size.y - MINIMAP_SIZE - MINIMAP_MARGIN
    )
    _minimap = MiniMap.new()
    _minimap.name = "MiniMap"
    _minimap.size = Vector2(MINIMAP_SIZE, MINIMAP_SIZE)
    _minimap.position = origin
    _root.add_child(_minimap)

    _minimap_title = _create_label(
        settings.ui_text_size,
        Color(1.0, 1.0, 1.0)
    )
    _minimap_title.name = "MiniMapTitle"
    _minimap_title.text = "Mini Map"
    _minimap_title.reset_size()
    _minimap_title.position = Vector2(
        origin.x + (MINIMAP_SIZE - _minimap_title.size.x) * 0.5,
        origin.y - float(settings.ui_text_size) - 6.0
    )

func _build_gear() -> void:
    var gear_size := _gear_size()
    _gear = SettingsGear.new()
    _gear.name = "SettingsGear"
    _gear.size = Vector2(gear_size, gear_size)
    _gear.position = Vector2(
        _view_size.x - gear_size - float(settings.ui_text_size),
        float(settings.ui_text_size)
    )
    _gear.pressed.connect(_on_gear_pressed)
    _root.add_child(_gear)

func _build_overlay() -> void:
    _overlay_title = _create_label(
        settings.title_text_size,
        Color(1.0, 1.0, 1.0)
    )
    _overlay_title.name = "OverlayTitle"
    _overlay_title.visible = false
    _overlay_subtitle = _create_label(
        settings.default_text_size,
        Color(1.0, 1.0, 1.0)
    )
    _overlay_subtitle.name = "OverlaySubtitle"
    _overlay_subtitle.visible = false

func _build_settings_panel() -> void:
    _panel = SettingsPanel.new()
    _panel.name = "SettingsPanel"
    _panel.settings = settings
    _panel.volume_changed.connect(_on_volume_changed)
    _root.add_child(_panel)

func _create_label(font_size: int, color: Color) -> Label:
    var label := Label.new()
    label.add_theme_font_size_override("font_size", font_size)
    label.add_theme_color_override("font_color", color)
    label.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _root.add_child(label)
    return label

func _apply_hints(hints: Array) -> void:
    var count := hints.size()
    for index in _hint_labels.size():
        var label := _hint_labels[index]
        if index >= count:
            label.visible = false
            continue
        label.visible = true
        if label.text != hints[index]:
            label.text = hints[index]
            label.reset_size()
        label.position = Vector2(
            20.0,
            _hint_y_position(index, count)
        )

func _hint_y_position(index: int, count: int) -> float:
    var bottom := _view_size.y - 20.0
    return bottom - float(count - index) * float(_hint_line_height)

func _debug_y_position() -> float:
    var first_hint_y := _hint_y_position(0, _hint_labels.size())
    return first_hint_y - float(_hint_line_height) - 4.0

func _on_gear_pressed() -> void:
    toggle_settings()

func _on_volume_changed(value: float) -> void:
    music_volume_changed.emit(value)
