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

## 棋盘背景：绘制棋盘格地板与网格线。
##
## 对应原 Python 工程中 play.py 的 draw_map_background() 方法。
class_name BoardBackground
extends Node2D

const LIGHT_CELL_COLOR := Color(0.941, 0.941, 0.941)
const DARK_CELL_COLOR := Color(0.902, 0.902, 0.902)
const GRID_COLOR := Color(0.784, 0.784, 0.784)

var map_width := 0
var map_height := 0
var tile_size := 50

## 重新配置地图尺寸并触发重绘。
func configure(width: int, height: int, size: int) -> void:
    map_width = width
    map_height = height
    tile_size = size
    queue_redraw()

func _draw() -> void:
    var cell_size := Vector2(tile_size, tile_size)
    for row in map_height:
        for col in map_width:
            var color := LIGHT_CELL_COLOR
            if (row + col) % 2 != 0:
                color = DARK_CELL_COLOR
            var origin := Vector2(col, row) * float(tile_size)
            draw_rect(Rect2(origin, cell_size), color, true)
            draw_rect(
                Rect2(origin, cell_size).grow(-0.5),
                GRID_COLOR,
                false,
                1.0
            )
