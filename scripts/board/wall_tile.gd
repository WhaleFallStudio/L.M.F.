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

## 墙体格子：不透明墙 # 与透光墙 *。
##
## 对应原 Python 工程中 mods/mysprite.py 的 Wall 类。
class_name WallTile
extends BoardTile

const OPAQUE_COLOR := Color(0.313, 0.313, 0.313)
const BRICK_COLOR := Color(0.235, 0.235, 0.235)
const GLASS_COLOR := Color(0.470, 0.470, 0.470, 0.588)
const GLASS_LINE_COLOR := Color(0.392, 0.392, 0.392)

const WALL_TYPE := "#"
const GLASS_WALL_TYPE := "*"

var wall_type := WALL_TYPE
var is_opaque := true

## 配置墙体类型与位置。
func configure(cell: Vector2i, size: int, type: String) -> void:
    setup(cell, size)
    wall_type = type
    is_opaque = wall_type == WALL_TYPE
    queue_redraw()

func _draw() -> void:
    if is_opaque:
        _draw_opaque_wall()
    else:
        _draw_glass_wall()

## 绘制带砖块纹理的不透明墙。
func _draw_opaque_wall() -> void:
    var rect := _tile_rect()
    draw_rect(rect, OPAQUE_COLOR, true)
    var brick_size := 8
    var step := 10
    for offset_x in range(0, tile_size, step):
        for offset_y in range(0, tile_size, step):
            var brick := Rect2(
                Vector2(offset_x, offset_y),
                Vector2(brick_size, brick_size)
            )
            draw_rect(brick, BRICK_COLOR, true)

## 绘制半透明网格状的透光墙。
func _draw_glass_wall() -> void:
    var rect := _tile_rect()
    draw_rect(rect, GLASS_COLOR, true)
    var step := 10
    for offset_x in range(0, tile_size + 1, step):
        var top := Vector2(offset_x, 0.0)
        var bottom := Vector2(offset_x, float(tile_size))
        draw_line(top, bottom, GLASS_LINE_COLOR, 1.0)
    for offset_y in range(0, tile_size + 1, step):
        var left := Vector2(0.0, offset_y)
        var right := Vector2(float(tile_size), offset_y)
        draw_line(left, right, GLASS_LINE_COLOR, 1.0)
