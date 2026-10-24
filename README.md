# 3dprinter-microscope

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Python scripts for using a 3D printer as a motorised stage for a camera
(microscope): move the axes by keyboard with G-code over USB serial while
showing the camera image.

Status: experiment. Written for a Malyan/Monoprice printer (per the script
description); no homing, no position tracking, printer responses are not
evaluated.

## Files

| File | Purpose |
|------|---------|
| `cam_control.py` | Camera window with jog control of X/Y/Z (relative `G1` moves) |
| `videotest.py`   | Camera preview; `Space` saves a JPEG to `captures/`, `q` or `Esc` quits |
| `control.py`     | Serial connection test: sends `M115`, enables motors, moves X +5 mm and back, disables motors; prints troubleshooting hints if the port cannot be opened |

## Requirements

Python 3, `pyserial`, `opencv-python`.

```bash
pip install pyserial opencv-python
```

## Usage

```bash
python3 cam_control.py [--port /dev/ttyACM0] [--baud 115200] [--cam 0] \
    [--xy-steps-per-mm 80] [--z-steps-per-mm 400] [--feed 900]
```

Values shown are the defaults. The steps-per-mm values are only used to
convert the jog step count into millimetres; they are guesses and should be
set to the printer's values.

On start the script sends `M105`, `M17`, `G91` and `M302 S0`; on exit `M18`
(motors off).

| Key       | Action |
|-----------|--------|
| `j` / `l` | X - / X + |
| `i` / `k` | Y + / Y - |
| `a` / `y` | Z + / Z - |
| `1`-`8`   | step size: 6, 12, 24, 36, 48, 60, 90, 120 motor steps (start: 24) |
| `m`       | motors off |
| `q`       | quit |

Note: the on-screen help and the console message mention arrow keys, but the
code uses `j`/`l`/`i`/`k`.

`cam_control.py` does not save images; use `videotest.py` for that.
`control.py` and `videotest.py` have the port and camera index hard-coded
(`/dev/ttyACM0`, 115200 baud, camera 0).

## License

[MIT](LICENSE), (c) 2026 Valentin Heinitz
