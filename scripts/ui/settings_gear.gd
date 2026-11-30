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

## 设置齿轮按钮：绘制齿轮图标并在点击时发出信号。
##
## 对应原 Python 工程中 mods/ui_components.py 的 SettingsButton 类。
class_name SettingsGear
extends Control

signal pressed

const HOVER_COLOR := Color(0.313, 0.313, 0.470)
const IDLE_COLOR := Color(0.235, 0.235, 0.353)
const RING_COLOR := Color(0.588, 0.588, 0.706)
const INNER_COLOR := Color(0.784, 0.784, 0.863)
const HOLE_COLOR := Color(0.313, 0.313, 0.431)
const TOOTH_COLOR := Color(0.706, 0.706, 0.784)

var _is_hovered := false

func _ready() -> void:
    mouse_filter = Control.MOUSE_FILTER_STOP
    mouse_entered.connect(_on_mouse_entered)
    mouse_exited.connect(_on_mouse_exited)

func _gui_input(event: InputEvent) -> void:
    if not (event is InputEventMouseButton):
        return
    var mouse_event := event as InputEventMouseButton
    if (mouse_event.pressed
            and mouse_event.button_index == MOUSE_BUTTON_LEFT):
        pressed.emit()
        accept_event()

func _on_mouse_entered() -> void:
    _is_hovered = true
    queue_redraw()

func _on_mouse_exited() -> void:
    _is_hovered = false
    queue_redraw()

func _draw() -> void:
    var center := size * 0.5
    var radius := minf(size.x, size.y) * 0.5
    var background := IDLE_COLOR
    if _is_hovered:
        background = HOVER_COLOR
    draw_circle(center, radius, background)
    draw_arc(center, radius - 1.0, 0.0, TAU, 32, RING_COLOR, 2.0, true)
    draw_circle(center, radius * 0.66, INNER_COLOR)
    draw_circle(center, radius * 0.52, HOLE_COLOR)
    for index in 8:
        var angle := float(index) * TAU / 8.0
        var offset := Vector2(cos(angle), sin(angle)) * radius * 0.86
        draw_circle(center + offset, 2.0, TOOTH_COLOR)
