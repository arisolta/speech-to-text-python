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

# Configuration
HOTKEY = {Key.cmd, Key.shift}  # The hotkey to toggle recording (Command+Shift)
MODEL_SIZE = "base"         # Options: "tiny", "base", "small", "medium", "large"
SAMPLE_RATE = 16000         # Whisper expects 16kHz audio


class VoiceTyper:
    def __init__(self):
        print(
            f"Loading Whisper model ('{MODEL_SIZE}')... this may take a moment.")
        # Load the model on CPU (or MPS for Apple Silicon if available/supported by torch version)
        self.model = whisper.load_model(MODEL_SIZE)
        print("Model loaded. App is ready.")

        self.recording = False
        self.audio_queue = queue.Queue()
        self.keyboard_controller = Controller()
        self.current_keys = set()

    def callback(self, indata, frames, time, status):
        """This is called (from a separate thread) for each audio block."""
        if status:
            print(status, file=sys.stderr)
        if self.recording:
            self.audio_queue.put(indata.copy())

    def transcribe_and_type(self, audio_data):
        """Saves audio to temp file, transcribes it, and types the result."""
        print("Transcribing...")

        # Save to temporary WAV file (Whisper requires file path or specific numpy shape)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav:
            wav.write(temp_wav.name, SAMPLE_RATE, audio_data)
            temp_filename = temp_wav.name

        try:
            # Transcribe
            result = self.model.transcribe(temp_filename, fp16=False)
            text = result['text'].strip()

            if text:
                print(f"Typing: {text}")
                # Type the text at the cursor position
                self.keyboard_controller.type(text + " ")
            else:
                print("No speech detected.")
        except Exception as e:
            print(f"Error during transcription: {e}")
        finally:
            # Clean up temp file
            os.remove(temp_filename)

    def start_recording(self):
        self.recording = True
        self.audio_queue = queue.Queue()  # Reset queue
        print("\n🔴 Recording... (Press F8 to stop)")

        # Start recording in a non-blocking way
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=self.callback):
            while self.recording:
                sd.sleep(100)

        # Processing audio after loop breaks
        print("Processing audio...")
        audio_blocks = []
        while not self.audio_queue.empty():
            audio_blocks.append(self.audio_queue.get())

        if audio_blocks:
            # Concatenate all audio blocks
            full_audio = np.concatenate(audio_blocks, axis=0)
            self.transcribe_and_type(full_audio)

    def on_press(self, key):
        if key in HOTKEY:
            self.current_keys.add(key)

            # Check if hotkey combination is pressed
            if all(k in self.current_keys for k in HOTKEY):
                if not self.recording:
                    # Start recording in a separate thread so we don't block the listener
                    threading.Thread(target=self.start_recording).start()
                else:
                    self.recording = False  # This breaks the loop in start_recording

    def on_release(self, key):
        try:
            self.current_keys.remove(key)
        except KeyError:
            pass


if __name__ == "__main__":
    print("------------------------------------------")
    print("   Cursor Dictation (Powered by Whisper)  ")
    print("------------------------------------------")
    print(f"Press {HOTKEY} to toggle recording on/off.")
    print("Ensure you have granted 'Accessibility' permissions to your terminal.")

    app = VoiceTyper()

    # Start the keyboard listener
    with keyboard.Listener(on_press=app.on_press, on_release=app.on_release) as listener:
        listener.join()
