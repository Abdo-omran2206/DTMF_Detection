# DTMF Tone Generator & Decoder

A simple Python project to generate DTMF tones to WAV and decode them from files or a live microphone.

![DTMF Logo](logo.svg)

## Features
- Generate DTMF tones and save to `output/` as WAV
- Decode digits from an existing WAV file
- Live microphone DTMF detection

## Requirements
- Python 3.8+
- System audio input device for live detection (optional)

## Installation
```bash
# Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows PowerShell
.\\.venv\\Scripts\\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

## Usage
```bash
# Run the interactive menu
python main.py
```

### Command-line (argparse)
```bash
# Generate tones to WAV
python main.py generate 123# tones.wav

# Decode from WAV
python main.py decode output/tones.wav

# Live microphone detection
python main.py live

# Show help
python main.py -h
```

### 1) Generate tones to WAV
- Choose option `1`
- Enter digits, e.g. `123#*0`
- Provide output name, e.g. `tones.wav`
- File will be saved in `output/`

### 2) Decode from WAV
- Choose option `2`
- Provide path to a WAV file
- Detected digits will be printed

### 3) Live microphone detection
- Choose option `3`
- Speak/play tones near the microphone
- Press `Ctrl+C` to stop and see the final sequence

## Notes
- Output sample rate defaults to 8 kHz; duration and silence are set in `lib/dtmf.py`.
- On some systems, microphone access may require permissions.

## Project Structure
```
lib/
  dtmf.py        # generation and detection logic
main.py          # CLI (menu + argparse)
output/          # generated WAV files
logo.svg         # project logo
requirements.txt # Python dependencies
```

## License
MIT
