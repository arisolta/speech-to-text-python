import sys
import threading
import queue
import sounddevice as sd
import numpy as np
import whisper
from pynput import keyboard
from pynput.keyboard import Controller, Key
import scipy.io.wavfile as wav
import os
import tempfile
import subprocess
import time

# Configuration
# -------------------------------------------------------------------------
# CURRENT: Cmd + Shift (Hold both to record)
HOTKEY = {keyboard.Key.cmd, keyboard.Key.shift}

# -------------------------------------------------------------------------

# Model Options: "tiny", "base", "small", "medium", "large"
# English-only options: "tiny.en", "base.en", "small.en", "medium.en"
# Note: Larger models are more accurate but slower.
# "small" is often the sweet spot for M1/M2 Macs.
MODEL_SIZE = "small"

SAMPLE_RATE = 16000


class VoiceTyper:
    def __init__(self):
        print(f"Loading Whisper model ('{MODEL_SIZE}')...")
        self.model = whisper.load_model(MODEL_SIZE)
        print(f"✅ App is ready. Hold {HOTKEY} to record.")

        self.recording = False
        self.audio_queue = queue.Queue()
        self.keyboard_controller = Controller()
        self.current_keys = set()

    def callback(self, indata, frames, time, status):
        if status:
            print(status, file=sys.stderr)
        if self.recording:
            self.audio_queue.put(indata.copy())

    def paste_text(self, text):
        """Copies text to clipboard and pastes it using Cmd+V."""
        try:
            # 1. Copy to macOS clipboard using pbcopy (no extra pip install needed)
            process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            process.communicate(input=text.encode('utf-8'))

            # 2. Add a tiny delay to ensure focus is back on the target app
            time.sleep(0.1)

            # 3. Simulate Cmd+V to paste
            # print(f"Pasting: {text}") # Commented out to clean up terminal output
            with self.keyboard_controller.pressed(Key.cmd):
                self.keyboard_controller.press('v')
                self.keyboard_controller.release('v')

        except Exception as e:
            print(f"Error pasting: {e}")

    def transcribe_worker(self, audio_data):
        """Runs in background to transcribe and paste."""
        print("Transcribing...")
        temp_filename = ""
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav:
                wav.write(temp_wav.name, SAMPLE_RATE, audio_data)
                temp_filename = temp_wav.name

            # Transcribe
            result = self.model.transcribe(temp_filename, fp16=False)
            text = result['text'].strip()

            if text:
                self.paste_text(text + " ")
            else:
                print("No speech detected.")
        except Exception as e:
            print(f"Error: {e}")
        finally:
            if os.path.exists(temp_filename):
                os.remove(temp_filename)

    def start_recording(self):
        self.recording = True
        self.audio_queue = queue.Queue()
        print("\n🔴 Recording... (Release keys to stop)")

        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=self.callback):
            while self.recording:
                sd.sleep(50)  # check every 50ms

        print("Processing...")
        audio_blocks = []
        while not self.audio_queue.empty():
            audio_blocks.append(self.audio_queue.get())

        if audio_blocks:
            full_audio = np.concatenate(audio_blocks, axis=0)
            # Run transcription in a thread so it doesn't block the UI/Keys
            threading.Thread(target=self.transcribe_worker,
                             args=(full_audio,)).start()

    def on_press(self, key):
        # Add key to current set
        if key in HOTKEY:
            self.current_keys.add(key)

            # Check if all required keys are currently pressed
            if self.current_keys.issuperset(HOTKEY):
                if not self.recording:
                    threading.Thread(target=self.start_recording).start()

    def on_release(self, key):
        try:
            self.current_keys.remove(key)
            # Stop recording if ANY key in the hotkey combo is released
            if self.recording and key in HOTKEY:
                self.recording = False
        except KeyError:
            pass


if __name__ == "__main__":
    print("------------------------------------------")
    print("   Cursor Dictation (Powered by Whisper)  ")
    print("------------------------------------------")
    print("Ensure 'Accessibility' permissions are enabled for Terminal.")

    app = VoiceTyper()
    with keyboard.Listener(on_press=app.on_press, on_release=app.on_release) as listener:
        listener.join()
