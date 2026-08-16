import argparse, time, sys
import serial
import cv2

# ---- Defaults (tune if needed) ----
DEFAULT_PORT = "/dev/ttyACM0"
DEFAULT_BAUD = 115200
DEFAULT_FEED = 900            # mm/min for jogs
DEFAULT_XY_STEPS_PER_MM = 80  # common belt setup guess
DEFAULT_Z_STEPS_PER_MM  = 400 # common leadscrew guess

JOG_STEPS_PRESETS = [6, 6*2, 6*4, 6*6, 6*8, 6*10, 6*15, 6*20]  # keys 1..8

def open_printer(port, baud, read_timeout=0.2):
    ser = serial.Serial(port, baudrate=baud, timeout=read_timeout, write_timeout=.2)
    # try to avoid resets on open
    try:
        ser.dtr = False
        ser.rts = False
    except Exception:
        pass
    time.sleep(0.2)
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    return ser

def send(ser, cmd, wait_ok=True, overall_timeout=.3, verbose=True):
    if verbose:
        print(">>", cmd)
    ser.write((cmd + "\r\n").encode("ascii", "ignore"))
    ser.flush()
    """
    end = time.time() + overall_timeout
    got_any = False
    while time.time() < end:
        line = ser.readline().decode(errors="ignore").strip()
        if line:
            got_any = True
            if verbose:
                print("<<", line)
            if wait_ok and line.lower().startswith("ok"):
                return True
            if not wait_ok:
                return True
        else:
            time.sleep(0.01)
    return got_any or not wait_ok
    """
    return True

def move_rel(ser, dx=None, dy=None, dz=None, feed=DEFAULT_FEED):
    parts = []
    if dx is not None: parts.append(f"X{dx:.5f}")
    if dy is not None: parts.append(f"Y{dy:.5f}")
    if dz is not None: parts.append(f"Z{dz:.5f}")
    if not parts:
        return
    g = "G1 " + " ".join(parts) + f" F{int(feed)}"
    print ("move_rel")
    send(ser, g, wait_ok=False, overall_timeout=2.5, verbose=False)
    print (" END move_rel")

def mm_from_steps(steps, steps_per_mm):
    return float(steps) / float(steps_per_mm)

def main():
    ap = argparse.ArgumentParser(description="Camera jogger for Malyan/Monoprice (no homing).")
    ap.add_argument("--port", default=DEFAULT_PORT)
    ap.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    ap.add_argument("--cam", type=int, default=0, help="OpenCV camera index")
    ap.add_argument("--xy-steps-per-mm", type=float, default=DEFAULT_XY_STEPS_PER_MM)
    ap.add_argument("--z-steps-per-mm",  type=float, default=DEFAULT_Z_STEPS_PER_MM)
    ap.add_argument("--feed", type=int, default=DEFAULT_FEED)
    args = ap.parse_args()

    try:
        ser = open_printer(args.port, args.baud)
    except serial.serialutil.SerialException as e:
        print("Serial open failed:", e)
        sys.exit(1)

    # Wake & set up: NO HOMING. Use relative positioning.
    send(ser, "M105", wait_ok=False)   # wake
    send(ser, "M17", wait_ok=False)    # enable steppers
    send(ser, "G91", wait_ok=False)    # relative moves
    # optional: allow cold extrusion (may unlock some safety states, harmless for axes)
    send(ser, "M302 S0", wait_ok=False)

    cap = cv2.VideoCapture(args.cam)
    if not cap.isOpened():
        print("Cannot open camera index", args.cam)
        try:
            send(ser, "M18", wait_ok=False)
        except Exception:
            pass
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640*2)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480*2)

    step_index = 2  # start at preset #3 -> 16 steps
    last_info = ""

    def overlay(frame, text, y0=24, dy=22):
        for i, line in enumerate(text.splitlines()):
            y = y0 + i*dy
            cv2.putText(frame, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2, cv2.LINE_AA)

    print("Controls: ← → X, ↑ ↓ Y, 'a' Z+, 'y' Z- | 1..8 = step preset | m=motors off | q=quit")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                frame = None

            # compute current jog in mm for XY/Z
            steps = JOG_STEPS_PRESETS[step_index]
            jog_xy_mm = mm_from_steps(steps, args.xy_steps_per_mm)
            jog_z_mm  = mm_from_steps(steps, args.z_steps_per_mm)

            # draw HUD
            if frame is not None:
                hud = (
                    f"Jog steps: {steps}  |  XY: {jog_xy_mm:.4f} mm  Z: {jog_z_mm:.4f} mm\n"
                    f"Feed: {args.feed} mm/min   Port: {args.port}\n"
                    "Arrows: X/Y   a: Z+   y: Z-   1..8: step   m: motors off   q: quit"
                )
                overlay(frame, hud)
                cv2.imshow("Camera Jog (no Z home!)", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 255:
                continue

            # digits 1..8 -> step preset
            if key in [ord(str(i)) for i in range(1,9)]:
                step_index = (key - ord('1'))
                continue

            if key in (ord('q'), ord('Q')):
                break

            if key in (ord('m'), ord('M')):
                send(ser, "M18", wait_ok=False)
                continue

            moved = False
            # Arrow keys: OpenCV/Linux returns 81..84 for arrows
            if key == ord('j'):  # left
                move_rel(ser, dx=-jog_xy_mm, feed=args.feed); moved = True
            elif key == ord('l'):  # right
                move_rel(ser, dx=+jog_xy_mm, feed=args.feed); moved = True
            elif key == ord('i'):  # up
                move_rel(ser, dy=+jog_xy_mm, feed=args.feed); moved = True
            elif key == ord('k'):  # down
                move_rel(ser, dy=-jog_xy_mm, feed=args.feed); moved = True
            elif key in (ord('a'), ord('A')):  # Z up
                move_rel(ser, dz=+jog_z_mm, feed=args.feed); moved = True
            elif key in (ord('y'), ord('Y')):  # Z down
                move_rel(ser, dz=-jog_z_mm, feed=args.feed); moved = True

            """
            if moved:
                # read/print any quick responses without blocking long
                t_end = time.time() + 0.2
                while time.time() < t_end:
                    line = ser.readline().decode(errors="ignore").strip()
                    if line:
                        print("<<", line)
                    else:
                        break
            """

    except KeyboardInterrupt:
        pass
    finally:
        try:
            send(ser, "M18", wait_ok=False)
        except Exception:
            pass
        cap.release()
        cv2.destroyAllWindows()
        ser.close()

if __name__ == "__main__":
    main()
