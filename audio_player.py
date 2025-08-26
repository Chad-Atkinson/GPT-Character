# audio_player.py
import os
import time
import asyncio
import pygame
import soundfile as sf
from mutagen.mp3 import MP3

class AudioManager:
    def __init__(self, freq=48000, buffer=1024):
        self._freq = freq
        self._buffer = buffer
        self._ensure_mixer()

    def _ensure_mixer(self):
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init(frequency=self._freq, buffer=self._buffer)
            except Exception as e:
                raise RuntimeError(f"Failed to init audio mixer: {e}")

    def _length_seconds(self, path):
        _, ext = os.path.splitext(path)
        ext = ext.lower()
        if ext == ".wav":
            with sf.SoundFile(path) as f:
                return f.frames / f.samplerate
        if ext == ".mp3":
            return MP3(path).info.length
        # Fallback: ask pygame if available
        try:
            snd = pygame.mixer.Sound(path)
            return snd.get_length()
        except Exception:
            return None

    def play_audio(self, file_path, sleep_during_playback=True, delete_file=False, play_using_music=True):
        """
        file_path: str
        sleep_during_playback: block until playback finishes
        delete_file: delete file after playback finishes
        play_using_music: True uses pygame.mixer.music (single stream), False uses Sound (can overlap)
        """
        print(f"Playing file with pygame: {file_path}")
        self._ensure_mixer()

        if play_using_music:
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            channel = None
        else:
            snd = pygame.mixer.Sound(file_path)
            channel = snd.play()

        if sleep_during_playback:
            # Prefer active status instead of a fixed sleep
            if play_using_music:
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(50)
            else:
                while channel is not None and channel.get_busy():
                    pygame.time.Clock().tick(50)

            if delete_file:
                # Stop this stream (safeguard) and delete
                if play_using_music:
                    pygame.mixer.music.stop()
                else:
                    if channel is not None:
                        channel.stop()
                try:
                    os.remove(file_path)
                    print("Deleted the audio file.")
                except PermissionError:
                    print(f"Couldn't remove {file_path} (in use).")

    async def play_audio_async(self, file_path, play_using_music=False):
        """
        Non-blocking play that returns immediately; awaits roughly until done.
        Note: music mixer is global; for concurrent sounds prefer play_using_music=False.
        """
        print(f"Playing asynchronously with pygame: {file_path}")
        self._ensure_mixer()

        if play_using_music:
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            # Poll busy in async loop
            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.02)
        else:
            snd = pygame.mixer.Sound(file_path)
            ch = snd.play()
            while ch is not None and ch.get_busy():
                await asyncio.sleep(0.02)


# TESTS
if __name__ == '__main__':
    # Minimal self-test; ensure you have files
    MP3_FILEPATH = "TestAudio_MP3.mp3"
    WAV_FILEPATH = "TestAudio_WAV.wav"

    if not (os.path.exists(MP3_FILEPATH) and os.path.exists(WAV_FILEPATH)):
        raise SystemExit("Missing test audio files.")

    am = AudioManager()

    # Single file blocking test
    am.play_audio(MP3_FILEPATH)

    # Overlapping sounds test (Sound mode)
    for _ in range(5):
        am.play_audio(WAV_FILEPATH, sleep_during_playback=False, play_using_music=False)
        time.sleep(0.1)
    time.sleep(2)

    # Async test
    async def run_async():
        await am.play_audio_async(MP3_FILEPATH)
        await asyncio.sleep(0.5)
        await am.play_audio_async(WAV_FILEPATH)

    asyncio.run(run_async())
