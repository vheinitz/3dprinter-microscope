# 3D Printer Microscope — drive a 3D printer as a microscope stage 🔬

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3-blue.svg)](#)

Control a **3D printer (G-code over serial) as a motorised microscope stage**:
position a camera precisely and capture images — turning a commodity printer
into a low-cost focus/scanning rig.

## Components

| File | Purpose |
|------|---------|
| `control.py` | Low-level serial/G-code control (open printer, drain until idle, paced sends) |
| `cam_control.py` | Jog the axes with step presets (keys 1–8), camera feed via OpenCV |
| `videotest.py` | Live camera preview; press **SPACE** to save a photo, **Q** to quit |

## How it's used

1. Connect the printer (default `/dev/ttyACM0`, 115200 baud).
2. Jog X/Y/Z with the keyboard to frame the subject under the camera.
3. Capture time-stamped images for later stitching/measurement.

Default step scaling assumes a common belt/leadscrew setup
(`XY: 80 steps/mm`, `Z: 400 steps/mm`) — tune for your machine.

## Requirements

- Python 3, `pyserial`, `opencv-python`

## Run

```bash
pip install pyserial opencv-python
python cam_control.py        # jog + live feed
python videotest.py          # capture photos
```

## License

[MIT](LICENSE) © Valentin Heinitz
