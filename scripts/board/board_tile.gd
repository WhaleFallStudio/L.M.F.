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

## 棋盘格子基类：按网格坐标定位并绘制格子底板。
##
## 对应原 Python 工程中 mods/mysprite.py 的 MySprite 基类。
class_name BoardTile
extends Node2D

const DEFAULT_TILE_SIZE := 50

var grid_cell := Vector2i.ZERO
var tile_size := DEFAULT_TILE_SIZE

## 设置网格坐标与格子边长，同时刷新节点位置。
func setup(cell: Vector2i, size: int) -> void:
    grid_cell = cell
    tile_size = size
    position = Vector2(cell) * float(size)
    queue_redraw()

func _draw() -> void:
    draw_rect(_tile_rect(), Color(0.9, 0.9, 0.9), true)
    draw_rect(_tile_rect().grow(-1.0), Color(0.8, 0.8, 0.8), false, 2.0)

## 返回以节点原点为左上角的格子矩形。
func _tile_rect() -> Rect2:
    return Rect2(Vector2.ZERO, Vector2(tile_size, tile_size))

## 绘制填充色与边框。
func _draw_background(fill: Color, border: Color, width: float) -> void:
    var rect := _tile_rect()
    draw_rect(rect, fill, true)
    draw_rect(rect.grow(-1.0), border, false, width)

## 在格子中央绘制一行文本。
func _draw_centered_text(text: String, font_size: int, color: Color) -> void:
    var font := ThemeDB.fallback_font
    var text_size := font.get_string_size(
        text,
        HORIZONTAL_ALIGNMENT_LEFT,
        -1.0,
        font_size
    )
    var origin := Vector2(
        (float(tile_size) - text_size.x) * 0.5,
        (float(tile_size) + text_size.y) * 0.5 - text_size.y * 0.2
    )
    draw_string(
        font,
        origin,
        text,
        HORIZONTAL_ALIGNMENT_LEFT,
        -1.0,
        font_size,
        color
    )
