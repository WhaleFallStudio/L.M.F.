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

## 音频管理：背景音乐、音效与程序化提示音。
##
## 对应原 Python 工程中的 mods/audio_manager.py。原实现依赖
## multiprocessing 播放音乐，这里改用 Godot 的 AudioStreamPlayer；
## 提示音由正弦波实时生成，不依赖外部音频素材。
class_name AudioManager
extends Node

const SAMPLE_RATE := 22050
const SFX_PLAYER_COUNT := 8
const BEEP_VOLUME := 0.5
const MIN_VOLUME_DB := -60.0

## 全局音量，取值范围 0.0 ~ 1.0。
var volume := 0.7

var _music_player: AudioStreamPlayer
var _sfx_players: Array[AudioStreamPlayer] = []
var _sfx_cursor := 0
var _beep_cache := {}
var _music_path := ""
var _music_paused := false
var _loop_music := false

func _ready() -> void:
    _music_player = AudioStreamPlayer.new()
    _music_player.name = "MusicPlayer"
    _music_player.finished.connect(_on_music_finished)
    add_child(_music_player)

    for index in SFX_PLAYER_COUNT:
        var player := AudioStreamPlayer.new()
        player.name = "SfxPlayer%d" % index
        add_child(player)
        _sfx_players.append(player)

## 当前是否有可用的音频驱动（无头模式下为 false）。
func can_play_audio() -> bool:
    return AudioServer.get_driver_name() != "Dummy"

## 加载并循环播放背景音乐；文件不存在时返回 false。
func start_background_music(file_path: String, loop := true) -> bool:
    if not FileAccess.file_exists(file_path):
        push_warning("背景音乐不存在：%s" % file_path)
        return false
    var stream := load(file_path) as AudioStream
    if stream == null:
        push_warning("无法加载背景音乐：%s" % file_path)
        return false
    _loop_music = loop
    _music_player.stream = stream
    _music_player.volume_db = _volume_to_db(volume)
    _music_player.play()
    _music_path = file_path
    _music_paused = false
    return true

## 暂停背景音乐。
func pause_background_music() -> void:
    if _music_player == null:
        return
    _music_player.stream_paused = true
    _music_paused = true

## 继续播放背景音乐。
func resume_background_music() -> void:
    if _music_player == null:
        return
    _music_player.stream_paused = false
    _music_paused = false

## 停止背景音乐并释放当前曲目。
func stop_background_music() -> void:
    if _music_player == null:
        return
    _loop_music = false
    _music_player.stop()
    _music_player.stream = null
    _music_path = ""
    _music_paused = false

## 需要循环时在播放结束后自动重播。
func _on_music_finished() -> void:
    if _loop_music and _music_player.stream != null:
        _music_player.play()

## 设置音乐与音效音量，取值范围 0.0 ~ 1.0。
func set_music_volume(value: float) -> void:
    volume = clampf(value, 0.0, 1.0)
    if _music_player != null:
        _music_player.volume_db = _volume_to_db(volume)
    for player in _sfx_players:
        player.volume_db = _volume_to_db(volume)

## 播放音频文件形式的音效。
func play_sound_effect(file_path: String) -> void:
    if not FileAccess.file_exists(file_path):
        push_warning("音效不存在：%s" % file_path)
        return
    var stream := load(file_path) as AudioStream
    if stream != null:
        play_stream(stream)

## 播放已加载的音频流，多个音效复用播放器池。
func play_stream(stream: AudioStream) -> void:
    if stream == null or _sfx_players.is_empty():
        return
    var player := _sfx_players[_sfx_cursor]
    _sfx_cursor = (_sfx_cursor + 1) % _sfx_players.size()
    player.stream = stream
    player.volume_db = _volume_to_db(volume)
    player.play()

## 播放指定频率的提示音。
func play_beep(frequency: float, duration: float) -> void:
    play_stream(make_beep(frequency, duration))

## 立即停止所有音效播放器。
func stop_all_sfx() -> void:
    for player in _sfx_players:
        player.stop()
        player.stream = null

## 生成正弦波提示音并缓存，避免重复计算。
func make_beep(frequency: float, duration: float) -> AudioStreamWAV:
    var duration_ms := maxi(1, int(round(duration * 1000.0)))
    var key := "%d:%d" % [int(round(frequency)), duration_ms]
    if _beep_cache.has(key):
        return _beep_cache[key] as AudioStreamWAV

    var sample_count := maxi(1, int(round(float(SAMPLE_RATE) * duration)))
    var data := PackedByteArray()
    data.resize(sample_count * 2)
    var fade_samples := maxf(1.0, float(SAMPLE_RATE) * 0.005)
    var release_start := float(sample_count) - fade_samples
    for index in sample_count:
        var time := float(index) / float(SAMPLE_RATE)
        var envelope := 1.0
        var position := float(index)
        if position < fade_samples:
            envelope = position / fade_samples
        elif position > release_start:
            var remaining := float(sample_count) - position
            envelope = maxf(0.0, remaining / fade_samples)
        var sample := sin(TAU * frequency * time) * BEEP_VOLUME * envelope
        data.encode_s16(index * 2, int(round(sample * 32767.0)))

    var stream := AudioStreamWAV.new()
    stream.format = AudioStreamWAV.FORMAT_16_BITS
    stream.mix_rate = SAMPLE_RATE
    stream.stereo = false
    stream.data = data
    _beep_cache[key] = stream
    return stream

## 背景音乐是否处于暂停状态。
func is_music_paused() -> bool:
    return _music_paused

## 当前背景音乐路径，没有播放时返回空字符串。
func get_current_music() -> String:
    return _music_path

## 把线性音量转换为分贝，0 音量时返回最小分贝值。
func _volume_to_db(value: float) -> float:
    if value <= 0.001:
        return MIN_VOLUME_DB
    return linear_to_db(value)
