# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Child process that owns every pygame mixer resource.

Running the mixer in a separate process keeps the game loop free of
audio stalls and avoids the v2.1 problem where two mixers (parent and
music child) fought over the same device.  The parent only sends small
tuples through a queue.
"""

import os
import queue
import traceback

VALID_COMMANDS = {
    "music",
    "music_volume",
    "sfx_volume",
    "sfx",
    "pause",
    "resume",
    "stop",
    "quit",
}


def _log(path, message):
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(message.rstrip() + "\n")
    except OSError:
        pass


def run_audio_process(commands, status, base_dir, log_path):
    """Entry point for the audio worker process."""
    try:
        import pygame
    except Exception as exc:  # pragma: no cover - depends on runtime
        status.value = -1
        _log(log_path, "cannot import pygame: {}".format(exc))
        return

    try:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.mixer.set_num_channels(16)
    except Exception as exc:  # pragma: no cover - audio device missing
        status.value = -1
        _log(log_path, "mixer init failed: {}".format(exc))
        return

    status.value = 1
    sounds = {}
    current_music = ""
    music_volume = 0.55
    sfx_volume = 0.8
    running = True

    def load_sound(relative):
        key = relative or ""
        if key not in sounds:
            path = os.path.join(base_dir, key)
            sounds[key] = pygame.mixer.Sound(path)
        return sounds[key]

    while running:
        try:
            command = commands.get(timeout=0.1)
        except queue.Empty:
            continue
        except (EOFError, OSError):
            break
        try:
            operation = command[0]
            if operation not in VALID_COMMANDS:
                continue
            if operation == "quit":
                running = False
            elif operation == "music":
                _, relative, loop, fade_ms, volume = command
                music_volume = float(volume)
                if relative != current_music:
                    path = os.path.join(base_dir, relative)
                    pygame.mixer.music.load(path)
                    current_music = relative
                pygame.mixer.music.set_volume(music_volume)
                loops = -1 if loop else 0
                pygame.mixer.music.play(loops, 0.0, int(fade_ms))
            elif operation == "music_volume":
                music_volume = float(command[1])
                pygame.mixer.music.set_volume(music_volume)
            elif operation == "sfx_volume":
                sfx_volume = float(command[1])
            elif operation == "sfx":
                _, relative, scale = command
                volume = max(0.0, min(1.0, sfx_volume * float(scale)))
                if volume <= 0.0:
                    continue
                sound = load_sound(relative)
                sound.set_volume(volume)
                sound.play()
            elif operation == "pause":
                pygame.mixer.music.pause()
            elif operation == "resume":
                pygame.mixer.music.unpause()
            elif operation == "stop":
                pygame.mixer.music.stop()
                current_music = ""
        except Exception as exc:  # pragma: no cover - device specific
            _log(log_path, "command {!r} failed: {}".format(command, exc))
            _log(log_path, traceback.format_exc())

    try:
        pygame.mixer.music.stop()
        pygame.mixer.quit()
    except Exception:
        pass
    status.value = 2
