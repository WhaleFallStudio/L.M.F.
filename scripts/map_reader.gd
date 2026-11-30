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

## 地图文件解析器。
##
## 对应原 Python 工程中的 mods/read_map.py。地图文本以空行分隔关卡，
## 以分号开头的行为注释行，每行字符代表一个格子：
## @ 起点、$ 终点、¥ 幽灵终点、# 不透光墙、* 透光墙、
## / 与 \ 单面镜、X 与 x 双面镜、+ 占位符、空格为空地。
class_name MapReader
extends RefCounted

const COMMENT_PREFIX := ";"
const TILE_START := "@"
const TILE_GOAL := "$"
const TILE_GHOST_GOAL := "¥"
const TILE_WALL := "#"
const TILE_GLASS_WALL := "*"
const TILE_PLACEHOLDER := "+"

const MIRROR_TYPES := ["/", "\\", "X", "x"]

## 读取地图文件并返回关卡字典数组；文件缺失时返回空数组。
static func read_map_file(file_path: String) -> Array[Dictionary]:
    var levels: Array[Dictionary] = []
    if not FileAccess.file_exists(file_path):
        push_warning("地图文件不存在：%s" % file_path)
        return levels
    var file := FileAccess.open(file_path, FileAccess.READ)
    if file == null:
        push_warning("无法读取地图文件：%s" % file_path)
        return levels
    var content := file.get_as_text()
    file.close()

    var current_lines: Array[String] = []
    var level_number := 1
    for raw_line in content.split("\n"):
        var line := raw_line.trim_suffix("\r")
        var stripped := line.strip_edges()
        if stripped.is_empty():
            if not current_lines.is_empty():
                var parsed := parse_level_lines(current_lines, level_number)
                if not parsed.is_empty():
                    levels.append(parsed)
                    level_number += 1
                current_lines.clear()
            continue
        if stripped.begins_with(COMMENT_PREFIX):
            continue
        current_lines.append(line)

    if not current_lines.is_empty():
        var parsed_last := parse_level_lines(current_lines, level_number)
        if not parsed_last.is_empty():
            levels.append(parsed_last)
    return levels

## 解析单关卡的若干行地图文本，返回关卡字典或空字典。
##
## 返回字典包含 level_number、map_data、start_cell、goals、mirrors、
## walls、height 与 width；坐标统一使用 Vector2i（x 为列，y 为行）。
static func parse_level_lines(
        lines: Array[String],
        level_number: int
) -> Dictionary:
    if lines.is_empty():
        return {}

    var max_length := 0
    for line in lines:
        max_length = maxi(max_length, line.length())

    var map_data: Array[Array] = []
    var start_cell := Vector2i(-1, -1)
    var goals: Array[Dictionary] = []
    var mirrors: Array[Dictionary] = []
    var walls: Array[Dictionary] = []

    for row in lines.size():
        var padded := lines[row].rpad(max_length, " ")
        var row_data: Array = []
        for col in max_length:
            var symbol := padded.substr(col, 1)
            row_data.append(symbol)
            var cell := Vector2i(col, row)
            if symbol == TILE_START:
                start_cell = cell
            elif symbol == TILE_GOAL or symbol == TILE_GHOST_GOAL:
                goals.append({"cell": cell, "type": symbol})
            elif MIRROR_TYPES.has(symbol):
                mirrors.append({"cell": cell, "type": symbol})
            elif symbol == TILE_WALL or symbol == TILE_GLASS_WALL:
                walls.append({"cell": cell, "type": symbol})
        map_data.append(row_data)

    if start_cell.x < 0:
        push_warning("关卡 %d 缺少起点 @" % level_number)
        return {}

    return {
        "level_number": level_number,
        "map_data": map_data,
        "start_cell": start_cell,
        "goals": goals,
        "mirrors": mirrors,
        "walls": walls,
        "height": map_data.size(),
        "width": max_length
    }

## 读取指定格子的字符；越界时返回空字符串。
static func get_tile(map_data: Array[Array], cell: Vector2i) -> String:
    if cell.y < 0 or cell.y >= map_data.size():
        return ""
    var row: Array = map_data[cell.y]
    if cell.x < 0 or cell.x >= row.size():
        return ""
    return str(row[cell.x])

## 写入指定格子的字符；越界时返回 false。
static func set_tile(
        map_data: Array[Array],
        cell: Vector2i,
        symbol: String
) -> bool:
    if cell.y < 0 or cell.y >= map_data.size():
        return false
    var row: Array = map_data[cell.y]
    if cell.x < 0 or cell.x >= row.size():
        return false
    row[cell.x] = symbol
    return true

## 返回地图中所有指定字符的坐标。
static func find_all_positions(
        map_data: Array[Array],
        symbol: String
) -> Array[Vector2i]:
    var positions: Array[Vector2i] = []
    for row in map_data.size():
        var cells: Array = map_data[row]
        for col in cells.size():
            if str(cells[col]) == symbol:
                positions.append(Vector2i(col, row))
    return positions
