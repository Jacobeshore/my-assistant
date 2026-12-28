"""THE EARS: microphone in, text out. Runs entirely on your Mac."""
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000     # the rate Whisper expects


class Ears:
    def __init__(self, model, language):
        import mlx_whisper      # slow to load, so only when first needed
        self.whisper = mlx_whisper
        self.model = model
        self.language = language

    def record(self):
        """Record until Enter is pressed."""
        chunks = []

        def on_audio(data, frames, time, status):
            chunks.append(data.copy())

        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                            dtype="float32", callback=on_audio):
            input("  Listening... press Enter when you're done. ")
        return np.concatenate(chunks).flatten() if chunks else np.zeros(0, "float32")

    def transcribe(self, audio):
        # Whisper invents words when given silence, so skip quiet or tiny clips.
        if len(audio) < SAMPLE_RATE * 0.3 or np.abs(audio).max() < 0.01:
            return ""
        result = self.whisper.transcribe(
            audio, path_or_hf_repo=self.model, language=self.language)
        return result["text"].strip()
