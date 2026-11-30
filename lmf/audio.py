# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Parent side wrapper around the audio worker process.

The main process never imports :mod:`pygame.mixer`.  All music and
sound effects are played by :mod:`lmf.audio_process`, which is started
with the ``spawn`` multiprocessing context for Windows safety.
"""

import multiprocessing
import os
import time

from lmf.audio_process import run_audio_process

START_TIMEOUT = 3.0


def _append_log(path, message):
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(message.rstrip() + "\n")
    except OSError:
        pass


class AudioManager:
    """Process isolated music and sound effect player."""

    def __init__(self, bundle_dir, log_path="", enabled=True):
        self.bundle_dir = str(bundle_dir)
        self.log_path = str(log_path) if log_path else ""
        if os.environ.get("LMF_DISABLE_AUDIO") == "1":
            enabled = False
        self.enabled = bool(enabled)
        self.ready = False
        self.error = ""
        self.music_volume = 0.55
        self.sfx_volume = 0.8
        self._current_music = ""
        self._commands = None
        self._status = None
        self._process = None
        if self.enabled:
            self._start()

    def _start(self):
        try:
            context = multiprocessing.get_context("spawn")
            self._commands = context.Queue()
            self._status = context.Value("i", 0, lock=False)
            self._process = context.Process(
                target=run_audio_process,
                args=(
                    self._commands,
                    self._status,
                    self.bundle_dir,
                    self.log_path,
                ),
                name="lmf-audio",
                daemon=True,
            )
            self._process.start()
        except Exception as exc:
            self.enabled = False
            self.error = str(exc)
            _append_log(
                self.log_path,
                "audio process start failed: {}".format(exc),
            )
            self._cleanup_handles()
            return

        deadline = time.time() + START_TIMEOUT
        while time.time() < deadline:
            state = self._status.value if self._status else -1
            if state == 1:
                self.ready = True
                _append_log(self.log_path, "audio process ready")
                return
            if state < 0:
                break
            time.sleep(0.02)
        self.enabled = False
        self.error = "audio process did not start"
        _append_log(self.log_path, "audio process did not start in time")
        self._stop_process()

    def _stop_process(self):
        process = self._process
        commands = self._commands
        if commands is not None:
            try:
                commands.put(("quit",))
            except Exception:
                pass
        if process is not None:
            try:
                process.join(timeout=1.0)
            except Exception:
                pass
            if process.is_alive():
                try:
                    process.terminate()
                except Exception:
                    pass
                try:
                    process.join(timeout=0.5)
                except Exception:
                    pass
        self._cleanup_handles()

    def _cleanup_handles(self):
        if self._commands is not None:
            try:
                self._commands.close()
                self._commands.cancel_join_thread()
            except Exception:
                pass
        self._commands = None
        self._process = None
        self._status = None
        self.ready = False

    def _send(self, command):
        if not self.enabled or not self.ready:
            return False
        if self._commands is None:
            return False
        try:
            self._commands.put(command)
            return True
        except Exception as exc:
            self.error = str(exc)
            _append_log(
                self.log_path,
                "cannot queue audio command: {}".format(exc),
            )
            return False

    def play_music(self, relative, loop=True, fade_ms=300):
        """Start a background track (relative to the asset root)."""
        if not relative:
            return False
        if self._current_music == relative:
            return True
        sent = self._send(
            (
                "music",
                relative,
                bool(loop),
                int(fade_ms),
                self.music_volume,
            )
        )
        if sent:
            self._current_music = relative
        return sent

    def stop_music(self):
        """Stop the current track."""
        sent = self._send(("stop",))
        if sent:
            self._current_music = ""
        return sent

    def pause_music(self):
        """Pause the current track."""
        return self._send(("pause",))

    def resume_music(self):
        """Resume a paused track."""
        return self._send(("resume",))

    def set_music_volume(self, volume):
        """Set the music volume in the range 0.0 - 1.0."""
        self.music_volume = max(0.0, min(1.0, float(volume)))
        return self._send(("music_volume", self.music_volume))

    def set_sfx_volume(self, volume):
        """Set the sound effect volume in the range 0.0 - 1.0."""
        self.sfx_volume = max(0.0, min(1.0, float(volume)))
        return self._send(("sfx_volume", self.sfx_volume))

    def play_sfx(self, relative, volume=1.0):
        """Play a one shot sound effect."""
        return self._send(
            ("sfx", relative, max(0.0, min(1.0, float(volume))))
        )

    def shutdown(self):
        """Stop the worker process cleanly."""
        self._stop_process()
        self.enabled = False

    def __del__(self):
        try:
            self.shutdown()
        except Exception:
            pass


def audio_file(*parts):
    """Join an asset relative path using the platform separator."""
    return os.path.join(*parts)
