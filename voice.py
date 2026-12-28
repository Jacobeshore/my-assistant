"""THE VOICE: text in, sound out. Runs entirely on your Mac.

Two workers run at once: one turns sentences into sound, the other plays it.
Sentence 2 gets made while sentence 1 is playing, which hides the wait.
"""
import queue
import re
import threading

import numpy as np
import sounddevice as sd


def split_sentences(text):
    """Return (finished sentences, leftover text still being written)."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p for p in parts[:-1] if p.strip()], parts[-1]


def clean(text):
    """Remove symbols that sound silly read aloud."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)    # links -> their words
    return re.sub(r"[*_`#>|]", "", text).strip()


class Voice:
    def __init__(self, blend, accent, speed):
        from kokoro_onnx import Kokoro
        self.kokoro = Kokoro("models/kokoro-v1.0.onnx", "models/voices-v1.0.bin")
        self.accent = accent
        self.speed = speed
        # A Kokoro voice is just an array of numbers, so a weighted average
        # of two voices is a brand new voice. That's your linear algebra at work.
        total = sum(blend.values())
        self.style = sum(self.kokoro.get_voice_style(name) * (weight / total)
                         for name, weight in blend.items())
        self.sentences = queue.Queue()
        self.sounds = queue.Queue()
        self.turn = 0               # goes up on stop(), making old audio stale
        self.on_first_sound = None  # called once, when speech begins
        threading.Thread(target=self._make_sounds, daemon=True).start()
        threading.Thread(target=self._play_sounds, daemon=True).start()

    def say(self, sentence):
        sentence = clean(sentence)
        if re.search(r"\w", sentence):
            self.sentences.put((self.turn, sentence))

    def stop(self):
        self.turn += 1

    def wait(self):
        self.sentences.join()
        self.sounds.join()

    def _make_sounds(self):
        while True:
            turn, sentence = self.sentences.get()
            try:
                if turn == self.turn:
                    audio, rate = self.kokoro.create(
                        sentence, voice=self.style, speed=self.speed, lang=self.accent)
                    self.sounds.put((turn, audio, rate))
            except Exception as error:
                print(f"\n  [voice problem: {error}]")
            finally:
                self.sentences.task_done()

    def _play_sounds(self):
        while True:
            turn, audio, rate = self.sounds.get()
            try:
                if turn == self.turn:
                    self._play(turn, audio, rate)
            except Exception as error:
                print(f"\n  [speaker problem: {error}]")
            finally:
                self.sounds.task_done()

    def _play(self, turn, audio, rate):
        audio = np.asarray(audio, dtype="float32").reshape(-1, 1)
        with sd.OutputStream(samplerate=rate, channels=1, dtype="float32") as out:
            if self.on_first_sound:
                self.on_first_sound()
                self.on_first_sound = None
            step = rate // 10       # a tenth of a second, so stop() feels instant
            for start in range(0, len(audio), step):
                if turn != self.turn:
                    return
                out.write(audio[start:start + step])
