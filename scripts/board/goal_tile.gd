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

## 终点格子：普通终点 $ 与幽灵终点 ¥。
##
## 对应原 Python 工程中 mods/mysprite.py 的 Goal 类。
class_name GoalTile
extends BoardTile

const GOAL_COLOR := Color(0.392, 1.0, 0.392)
const GHOST_COLOR := Color(0.784, 0.392, 1.0)
const GOAL_TYPE := "$"
const GHOST_TYPE := "¥"

var goal_type := GOAL_TYPE

## 配置终点类型与位置。
func configure(cell: Vector2i, size: int, type: String) -> void:
    setup(cell, size)
    goal_type = type
    queue_redraw()

func _draw() -> void:
    var center := Vector2(tile_size, tile_size) * 0.5
    var radius := float(tile_size) * 0.5 - 5.0
    var color := GOAL_COLOR
    if goal_type == GHOST_TYPE:
        color = GHOST_COLOR
    draw_circle(center, radius, color)
    draw_circle(center, float(tile_size) / 3.0, Color(1.0, 1.0, 1.0))
    if goal_type == GOAL_TYPE:
        _draw_centered_text("$", 24, Color(0.196, 0.588, 0.196))

## 返回终点类型字符。
func get_type() -> String:
    return goal_type
