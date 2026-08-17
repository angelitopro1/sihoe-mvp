"""Non-blocking local sound feedback with a macOS-native fallback."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


class SoundFeedback:
    SOUNDS = {
        "face": Path("/System/Library/Sounds/Tink.aiff"),
        "authorized": Path("/System/Library/Sounds/Glass.aiff"),
    }

    def __init__(self):
        self._player = shutil.which("afplay") if sys.platform == "darwin" else None
        self._face_announced = False
        self._authorized: dict[str, bool] = {}

    def _play(self, event: str) -> None:
        sound = self.SOUNDS[event]
        if self._player and sound.exists():
            subprocess.Popen(
                [self._player, str(sound)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            print("\a", end="", flush=True)

    def observe_face(self, visible: bool) -> bool:
        appeared = visible and not self._face_announced
        if appeared:
            self._face_announced = True
            self._play("face")
        return appeared

    def observe_authorized(self, protocol: str, authorized: bool) -> bool:
        entered = authorized and not self._authorized.get(protocol, False)
        self._authorized[protocol] = authorized
        if entered:
            self._play("authorized")
        return entered
