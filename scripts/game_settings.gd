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

## 全局设置：窗口尺寸、字体大小与配色。
##
## 对应原 Python 工程中的 mods/settings.py。
class_name GameSettings
extends RefCounted

const VERSION := "v2.1"
const REFERENCE_WIDTH := 1600
const REFERENCE_HEIGHT := 1000

var main_screen_width := 800
var main_screen_height := 500
var screen_width := 800
var screen_height := 500
var help_screen_width := 600
var help_screen_height := 375

var default_text_size := 20
var title_text_size := 36
var button_text_size := 24
var ui_text_size := 16

var ui_scale_x := 1.0
var ui_scale_y := 1.0

var can_use_sounds := true
var show_parameter := false
var cnt_user := ""
var cnt_version := VERSION

var background_color := Color(0.902, 0.902, 0.902)
var shadow_color := Color(0.784, 0.784, 0.784)

var colors := {
    "green": Color(0.0, 1.0, 0.0),
    "red": Color(1.0, 0.0, 0.0),
    "blue": Color(0.0, 0.0, 1.0),
    "black": Color(0.0, 0.0, 0.0),
    "white": Color(1.0, 1.0, 1.0),
    "light_blue": Color(0.0, 0.667, 0.980),
    "lemon_yellow": Color(0.902, 0.941, 0.0),
    "purple": Color(0.510, 0.0, 1.0),
    "deep_blue": Color(0.235, 0.0, 1.0),
    "transparent_dark": Color(0.157, 0.157, 0.235, 0.784)
}

## 按实际窗口尺寸刷新派生尺寸与缩放系数。
func apply_view_size(width: int, height: int) -> void:
    main_screen_width = width
    main_screen_height = height
    update_derived_sizes()

## 重新计算屏幕、帮助窗口与字体尺寸。
##
## 修改 main_screen_width / main_screen_height 之后需要调用一次。
func update_derived_sizes() -> void:
    screen_width = main_screen_width
    screen_height = main_screen_height
    help_screen_width = int(float(main_screen_width) * 0.75)
    help_screen_height = int(float(main_screen_height) * 0.75)
    _update_font_sizes()
    ui_scale_x = float(main_screen_width) / float(REFERENCE_WIDTH)
    ui_scale_y = float(main_screen_height) / float(REFERENCE_HEIGHT)

## 根据屏幕高度推导各级字号。
func _update_font_sizes() -> void:
    default_text_size = maxi(20, int(float(screen_height) / 40.0))
    title_text_size = maxi(36, int(float(screen_height) / 25.0))
    button_text_size = maxi(24, int(float(screen_height) / 35.0))
    ui_text_size = maxi(16, int(float(screen_height) / 50.0))
