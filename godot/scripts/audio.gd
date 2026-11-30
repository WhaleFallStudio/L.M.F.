extends Node

## Music and sound effects.
##
## Godot mixes audio on the AudioServer thread, so the game loop never
## blocks while a track is playing. The pygame build reaches the same
## goal with a separate OS process (lmf/audio_process.py).

const MUSIC_BUS := "Music"
const SFX_BUS := "SFX"
const MUSIC_PATH := "res://assets/sounds/bg_sound.ogg"
const SFX_CHANNELS := 8

var _music: AudioStreamPlayer
var _sfx_players: Array[AudioStreamPlayer] = []
var _cache: Dictionary = {}
var _current_music: String = ""


func _ready() -> void:
    _ensure_bus(MUSIC_BUS)
    _ensure_bus(SFX_BUS)
    _music = AudioStreamPlayer.new()
    _music.bus = MUSIC_BUS
    add_child(_music)
    for _index in range(SFX_CHANNELS):
        var player := AudioStreamPlayer.new()
        player.bus = SFX_BUS
        add_child(player)
        _sfx_players.append(player)
    if Settings != null:
        Settings.changed.connect(apply_volumes)
    apply_volumes()


func _ensure_bus(bus_name: String) -> void:
    if AudioServer.get_bus_index(bus_name) != -1:
        return
    AudioServer.add_bus()
    var index := AudioServer.bus_count - 1
    AudioServer.set_bus_name(index, bus_name)
    AudioServer.set_bus_send(index, "Master")


func apply_volumes() -> void:
    _set_bus_volume(MUSIC_BUS, Settings.music_gain())
    _set_bus_volume(SFX_BUS, Settings.sfx_gain())


func _set_bus_volume(bus_name: String, value: float) -> void:
    var index := AudioServer.get_bus_index(bus_name)
    if index < 0:
        return
    AudioServer.set_bus_mute(index, value <= 0.001)
    AudioServer.set_bus_volume_db(
        index, linear_to_db(maxf(value, 0.001))
    )


func _load_stream(path: String) -> AudioStream:
    if _cache.has(path):
        return _cache[path]
    if not ResourceLoader.exists(path):
        return null
    var stream := load(path) as AudioStream
    if stream == null:
        return null
    _cache[path] = stream
    return stream


func play_music(path: String = MUSIC_PATH, loop: bool = true) -> void:
    if path == _current_music and _music != null and _music.playing:
        return
    var stream := _load_stream(path)
    if stream == null:
        return
    if loop:
        if stream is AudioStreamOggVorbis:
            (stream as AudioStreamOggVorbis).loop = true
        elif stream is AudioStreamWAV:
            (stream as AudioStreamWAV).loop_mode = (
                AudioStreamWAV.LOOP_FORWARD
            )
    _music.stream = stream
    _music.play()
    _current_music = path


func stop_music() -> void:
    if _music != null:
        _music.stop()
    _current_music = ""


func pause_music() -> void:
    if _music != null:
        _music.stream_paused = true


func resume_music() -> void:
    if _music != null:
        _music.stream_paused = false


func play_sfx(path: String, volume_scale: float = 1.0) -> void:
    var stream := _load_stream(path)
    if stream == null:
        return
    for player in _sfx_players:
        if player.playing:
            continue
        player.stream = stream
        player.volume_db = linear_to_db(clampf(volume_scale, 0.0, 1.0))
        player.play()
        return


func play_click() -> void:
    play_sfx("res://assets/sounds/hit_mirror.wav", 0.35)
