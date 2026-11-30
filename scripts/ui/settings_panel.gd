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

## 半透明设置面板：音乐音量滑条与关闭按钮。
##
## 对应原 Python 工程中 mods/ui_components.py 的 SettingsPanel、Slider
## 与 Button 类。这里改用 Godot 的 HSlider / Button 控件实现。
class_name SettingsPanel
extends Control

signal volume_changed(value: float)

const PANEL_COLOR := Color(0.157, 0.157, 0.235, 0.9)
const PANEL_BORDER := Color(0.392, 0.392, 0.549)
const TEXT_COLOR := Color(0.902, 0.902, 0.902)

var settings: GameSettings

var _slider: HSlider
var _percent_label: Label
var _close_button: Button

func _ready() -> void:
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter = Control.MOUSE_FILTER_STOP
    _build()
    visible = false

## 打开面板并同步当前音量。
func open_panel(current_volume: float) -> void:
    _slider.set_value_no_signal(current_volume)
    _update_percent(current_volume)
    visible = true

## 关闭面板。
func close_panel() -> void:
    visible = false

## 切换面板开关状态。
func toggle_panel(current_volume: float) -> void:
    if visible:
        close_panel()
    else:
        open_panel(current_volume)

## 面板是否处于打开状态。
func is_open() -> bool:
    return visible

func _build() -> void:
    var dim := ColorRect.new()
    dim.name = "Dim"
    dim.color = Color(0.0, 0.0, 0.0, 0.7)
    dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    dim.mouse_filter = Control.MOUSE_FILTER_STOP
    add_child(dim)

    var center := CenterContainer.new()
    center.name = "Center"
    center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    center.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(center)

    var panel := PanelContainer.new()
    panel.name = "Panel"
    panel.custom_minimum_size = Vector2(340.0, 210.0)
    panel.add_theme_stylebox_override("panel", _make_panel_style())
    center.add_child(panel)

    var margin := MarginContainer.new()
    margin.name = "Margin"
    margin.add_theme_constant_override("margin_left", 24)
    margin.add_theme_constant_override("margin_right", 24)
    margin.add_theme_constant_override("margin_top", 20)
    margin.add_theme_constant_override("margin_bottom", 20)
    panel.add_child(margin)

    var box := VBoxContainer.new()
    box.name = "Content"
    box.add_theme_constant_override("separation", 12)
    margin.add_child(box)

    box.add_child(_make_title_label())
    box.add_child(_make_text_label("Music Volume"))
    box.add_child(_make_slider())

    _percent_label = _make_text_label("70%")
    _percent_label.add_theme_color_override(
        "font_color",
        Color(0.588, 0.784, 1.0)
    )
    _percent_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    box.add_child(_percent_label)

    _close_button = Button.new()
    _close_button.text = "Close"
    _close_button.custom_minimum_size = Vector2(120.0, 40.0)
    _close_button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    _close_button.pressed.connect(_on_close_pressed)
    box.add_child(_close_button)

func _make_panel_style() -> StyleBoxFlat:
    var style := StyleBoxFlat.new()
    style.bg_color = PANEL_COLOR
    style.border_color = PANEL_BORDER
    style.set_border_width_all(3)
    style.set_corner_radius_all(10)
    return style

func _make_title_label() -> Label:
    var label := Label.new()
    label.text = "Settings"
    label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    label.add_theme_font_size_override(
        "font_size",
        settings.title_text_size
    )
    label.add_theme_color_override("font_color", Color.WHITE)
    return label

func _make_text_label(text: String) -> Label:
    var label := Label.new()
    label.text = text
    label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    label.add_theme_font_size_override(
        "font_size",
        settings.button_text_size
    )
    label.add_theme_color_override("font_color", TEXT_COLOR)
    return label

func _make_slider() -> HSlider:
    _slider = HSlider.new()
    _slider.name = "VolumeSlider"
    _slider.min_value = 0.0
    _slider.max_value = 1.0
    _slider.step = 0.01
    _slider.value = 0.7
    _slider.custom_minimum_size = Vector2(260.0, 24.0)
    _slider.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    _slider.value_changed.connect(_on_slider_changed)
    return _slider

func _on_slider_changed(value: float) -> void:
    _update_percent(value)
    volume_changed.emit(value)

func _on_close_pressed() -> void:
    close_panel()

func _update_percent(value: float) -> void:
    if _percent_label == null:
        return
    var percent := int(round(value * 100.0))
    _percent_label.text = "%d%%" % percent
