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

## 光线精灵：发光本体、移动轨迹与方向箭头。
##
## 对应原 Python 工程中 mods/mysprite.py 的 Light 类。镜面反射规则也
## 放在这里，供 game.gd 直接调用。
class_name LightSprite
extends Node2D

const MAX_TRAIL := 50
const TRAIL_COLOR := Color(1.0, 1.0, 0.784, 0.4)
const ARROW_COLOR := Color(1.0, 0.392, 0.392, 0.784)

const DIRECTIONS := {
    "stop": Vector2i(0, 0),
    "left": Vector2i(-1, 0),
    "right": Vector2i(1, 0),
    "up": Vector2i(0, -1),
    "down": Vector2i(0, 1)
}

## 镜面类型 -> 入射方向 -> 出射方向。
const REFLECTIONS := {
    "/": {
        "right": "up",
        "left": "down",
        "up": "right",
        "down": "left"
    },
    "\\": {
        "right": "down",
        "left": "up",
        "up": "left",
        "down": "right"
    },
    "X": {
        "right": "down",
        "left": "up",
        "up": "right",
        "down": "left"
    },
    "x": {
        "right": "down",
        "left": "up",
        "up": "right",
        "down": "left"
    }
}

var grid_cell := Vector2i.ZERO
var tile_size := 50
var direction := "stop"
var moving := false

var _trail: Line2D
var _trail_points: Array[Vector2] = []

func _ready() -> void:
    _trail = Line2D.new()
    _trail.name = "Trail"
    _trail.top_level = true
    _trail.width = 3.0
    _trail.default_color = TRAIL_COLOR
    _trail.antialiased = true
    add_child(_trail)
    _refresh_position()

## 设置初始网格坐标。
func setup(cell: Vector2i, size: int) -> void:
    grid_cell = cell
    tile_size = size
    _refresh_position()
    queue_redraw()

## 设置移动方向，同时开始记录轨迹。
func set_direction(new_direction: String) -> void:
    if not DIRECTIONS.has(new_direction):
        return
    direction = new_direction
    moving = direction != "stop"
    if moving:
        _append_trail_point()
    queue_redraw()

## 移动到新的网格坐标。
func set_cell(cell: Vector2i) -> void:
    grid_cell = cell
    _refresh_position()
    if moving:
        _append_trail_point()

## 停止移动。
func stop() -> void:
    direction = "stop"
    moving = false
    queue_redraw()

## 是否正在移动。
func is_moving() -> bool:
    return moving

## 当前方向名称。
func get_direction() -> String:
    return direction

## 当前网格坐标。
func get_cell() -> Vector2i:
    return grid_cell

## 清空轨迹。
func clear_trail() -> void:
    _trail_points.clear()
    if _trail != null:
        _trail.points = PackedVector2Array()

## 根据镜面类型计算反射后的方向；非镜面时原样返回。
static func reflect_direction(mirror_type: String, incoming: String) -> String:
    if not REFLECTIONS.has(mirror_type):
        return incoming
    var table: Dictionary = REFLECTIONS[mirror_type]
    return str(table.get(incoming, incoming))

func _refresh_position() -> void:
    var center := Vector2(grid_cell) + Vector2(0.5, 0.5)
    position = center * float(tile_size)

func _append_trail_point() -> void:
    var point := (Vector2(grid_cell) + Vector2(0.5, 0.5)) * float(tile_size)
    _trail_points.append(point)
    while _trail_points.size() > MAX_TRAIL:
        _trail_points.pop_front()
    if _trail != null:
        _trail.points = PackedVector2Array(_trail_points)

func _draw() -> void:
    var size := float(tile_size)
    draw_circle(Vector2.ZERO, size * 0.25, Color(1.0, 1.0, 0.588, 0.392))
    draw_circle(Vector2.ZERO, size * 0.1667, Color(1.0, 1.0, 0.392, 0.588))
    draw_circle(Vector2.ZERO, size * 0.125, Color(1.0, 1.0, 0.0))
    if moving and direction != "stop":
        _draw_arrow()

func _draw_arrow() -> void:
    var offset := Vector2(0.0, -float(tile_size) * 0.6)
    var points := PackedVector2Array()
    match direction:
        "right":
            points = PackedVector2Array([
                offset + Vector2(-5.0, -5.0),
                offset + Vector2(5.0, 0.0),
                offset + Vector2(-5.0, 5.0)
            ])
        "left":
            points = PackedVector2Array([
                offset + Vector2(5.0, -5.0),
                offset + Vector2(-5.0, 0.0),
                offset + Vector2(5.0, 5.0)
            ])
        "up":
            points = PackedVector2Array([
                offset + Vector2(-5.0, 5.0),
                offset + Vector2(0.0, -5.0),
                offset + Vector2(5.0, 5.0)
            ])
        "down":
            points = PackedVector2Array([
                offset + Vector2(-5.0, -5.0),
                offset + Vector2(0.0, 5.0),
                offset + Vector2(5.0, -5.0)
            ])
    if not points.is_empty():
        draw_colored_polygon(points, ARROW_COLOR)
