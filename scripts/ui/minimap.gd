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

## 小地图：缩放显示整张地图、光线位置与当前相机视野。
##
## 对应原 Python 工程中 play.py 的 update_minimap() 与
## draw_camera_view_on_minimap() 方法。
class_name MiniMap
extends Control

const TILE_SIZE := 50
const BACKGROUND_COLOR := Color(0.157, 0.157, 0.235, 0.784)
const GRID_COLOR := Color(0.392, 0.392, 0.392)

var _map_data: Array[Array] = []
var _light_cell := Vector2i(-1, -1)
var _camera_rect := Rect2()

func _ready() -> void:
    mouse_filter = Control.MOUSE_FILTER_IGNORE

## 刷新小地图数据并请求重绘。
func refresh(
        map_data: Array[Array],
        light_cell: Vector2i,
        camera_rect: Rect2
) -> void:
    _map_data = map_data
    _light_cell = light_cell
    _camera_rect = camera_rect
    queue_redraw()

func _draw() -> void:
    draw_rect(Rect2(Vector2.ZERO, size), BACKGROUND_COLOR, true)
    if _map_data.is_empty():
        return
    var row_count := _map_data.size()
    var col_count := _map_data[0].size()
    if row_count == 0 or col_count == 0:
        return
    var tile_scale := minf(
        (size.x - 8.0) / float(col_count * TILE_SIZE),
        (size.y - 8.0) / float(row_count * TILE_SIZE)
    ) * 0.95
    var tile := float(TILE_SIZE) * tile_scale
    var content_size := Vector2(col_count, row_count) * tile
    var origin := (size - content_size) * 0.5
    _draw_tiles(row_count, col_count, tile, origin)
    _draw_light(tile, origin)
    _draw_view_rect(tile, origin, content_size)

func _draw_tiles(
        row_count: int,
        col_count: int,
        tile: float,
        origin: Vector2
) -> void:
    for row in row_count:
        var cells: Array = _map_data[row]
        for col in col_count:
            var color := _tile_color(str(cells[col]), row, col)
            var rect := Rect2(
                origin + Vector2(col, row) * tile,
                Vector2(tile, tile)
            )
            draw_rect(rect, color, true)
            draw_rect(rect, GRID_COLOR, false, 1.0)

func _draw_light(tile: float, origin: Vector2) -> void:
    if _light_cell.x < 0:
        return
    var center := origin + (Vector2(_light_cell) + Vector2(0.5, 0.5)) * tile
    draw_circle(center, maxf(2.0, tile * 0.33), Color(1.0, 1.0, 0.0))

func _draw_view_rect(
        tile: float,
        origin: Vector2,
        content_size: Vector2
) -> void:
    if _camera_rect.size.x <= 0.0 or _camera_rect.size.y <= 0.0:
        return
    var top_left := origin + _camera_rect.position / float(TILE_SIZE) * tile
    var view_size := _camera_rect.size / float(TILE_SIZE) * tile
    var visible_rect := Rect2(top_left, view_size).intersection(
        Rect2(origin, content_size)
    )
    if visible_rect.size.x <= 0.0 or visible_rect.size.y <= 0.0:
        return
    draw_rect(visible_rect, Color(1.0, 1.0, 1.0, 0.12), true)
    draw_rect(visible_rect, Color(1.0, 1.0, 1.0, 0.8), false, 2.0)

func _tile_color(symbol: String, row: int, col: int) -> Color:
    match symbol:
        "#":
            return Color(0.314, 0.314, 0.314)
        "*":
            return Color(0.470, 0.470, 0.470)
        "@":
            return Color(0.196, 0.784, 0.196)
        "$":
            return Color(0.784, 0.196, 0.196)
        "¥":
            return Color(0.784, 0.196, 0.784)
        "/":
            return Color(1.0, 1.0, 0.784)
        "\\":
            return Color(1.0, 1.0, 0.588)
        "X", "x":
            return Color(0.706, 0.784, 0.863)
        "+":
            return Color(0.784, 0.784, 1.0)
        _:
            if (row + col) % 2 == 0:
                return Color(0.941, 0.941, 0.941)
            return Color(0.863, 0.863, 0.863)
