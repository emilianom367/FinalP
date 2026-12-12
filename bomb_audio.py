"""Three short effects, played immediately without a playback queue."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

EFFECTS = Path(__file__).resolve().parent / "effects"


class Sounds:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.mixer = None
        self.processes = {}
        if not enabled:
            return
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        try:
            import pygame
            pygame.mixer.init(frequency=48000, size=-16, channels=2, buffer=512)
            self.clips = {
                name: pygame.mixer.Sound(str(EFFECTS / (name + ".wav")))
                for name in ("tick", "beep", "explosion")
            }
            self.mixer = pygame.mixer
        except (ImportError, RuntimeError, OSError) as error:
            print("Using system audio player:", error, file=sys.stderr)
            self.player = next((name for name in ("pw-play", "paplay", "aplay", "afplay")
                                if shutil.which(name)), None)

    def play(self, name):
        if not self.enabled:
            return
        if self.mixer:
            if name == "explosion":
                self.mixer.stop()
            channel = {"tick": 0, "beep": 1, "explosion": 2}[name]
            self.mixer.Channel(channel).play(self.clips[name])
            return
        if self.player:
            for cue, process in list(self.processes.items()):
                if process.poll() is not None:
                    del self.processes[cue]
                elif name == "explosion" or name == cue:
                    process.terminate()
            try:
                self.processes[name] = subprocess.Popen(
                    [self.player, str(EFFECTS / (name + ".wav"))]
                )
            except OSError as error:
                print("Audio playback failed:", error, file=sys.stderr)

