# Cursor Dictation (Whisper)

Voice dictation helper that listens for a global hotkey and types transcribed speech wherever your cursor is focused. Uses OpenAI Whisper for transcription and pynput for keyboard control.

## Features

- Toggle recording with `Command+Shift`.
- Records audio from the default input and transcribes with the Whisper `small` model.
- Types the recognized text at the current cursor position after you stop recording.

## Requirements

- Python 3.10+ (macOS recommended; `pyobjc` dependencies target macOS and Accessibility permissions are required).
- Microphone access and “Accessibility” permission for your terminal/app so simulated typing works.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python app.py
```

- Wait for “Model loaded. App is ready.”
- Press `Command+Shift` to start recording; press again to stop. After stopping, the app transcribes and types the text where your cursor is active.

## Configuration

- Hotkey: change `HOTKEY` in `app.py` if you want a different combination.
- Model: adjust `MODEL_SIZE` (`tiny`, `base`, `small`, `medium`, `large`) to trade speed for accuracy.
- Sample rate: `SAMPLE_RATE` defaults to `16000` Hz for Whisper.

## Notes

- Grant microphone and Accessibility permissions when prompted (System Settings → Privacy & Security).
- If the hotkey conflicts with another app, update `HOTKEY` accordingly.
