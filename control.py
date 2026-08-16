import serial, time, sys

PORT = "/dev/ttyACM0"
BAUD = 115200           # try 250000 if needed
READ_TIMEOUT = 2.0      # seconds per read
WRITE_DELAY = 0.05      # small pacing
OVERALL_TIMEOUT = 8.0   # max time to wait for an "ok" or any response

def open_printer(port, baud):
    # DTR/RTS tweaks reduce surprise resets on some boards
    ser = serial.Serial(
        port=port,
        baudrate=baud,
        timeout=READ_TIMEOUT,
        write_timeout=3,
        rtscts=False,
        dsrdtr=False,
        xonxoff=False
        # PySerial >=3.5 on Linux supports exclusive=True to prevent double-open:
        # exclusive=True,
    )
    # Give the MCU a moment after opening
    time.sleep(2.0)
    # Clear any junk
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    return ser

def drain_until_idle(ser, idle_ms=300):
    """Read lines until the printer is quiet for idle_ms."""
    last = time.time()
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if line:
            print("<<", line)
            last = time.time()
        if (time.time() - last) * 1000 > idle_ms:
            break

def write_line(ser, cmd):
    # Many firmwares accept \n, some prefer \r\n — send CRLF to be safe
    data = (cmd + "\r\n").encode("ascii", "ignore")
    ser.write(data)
    ser.flush()
    time.sleep(WRITE_DELAY)
    print(">>", cmd)

def send(ser, cmd, expect_ok=True, overall_timeout=OVERALL_TIMEOUT):
    write_line(ser, cmd)
    end = time.time() + overall_timeout
    got_any = False
    while time.time() < end:
        line = ser.readline().decode(errors="ignore").strip()
        if line:
            got_any = True
            print("<<", line)
            # Accept several forms of 'ok'
            if expect_ok and line.lower().startswith("ok"):
                return True
            # Some Malyan variants reply with nothing or with status lines only.
            # If the command is "status-like", don't insist on ok:
            if not expect_ok:
                return True
        else:
            # no line, brief nap
            time.sleep(0.02)
    # If we never saw an ok, treat "any response" as success for non-critical cmds
    return got_any or not expect_ok

def main():
    try:
        with open_printer(PORT, BAUD) as ser:
            # Wake & identify
            drain_until_idle(ser)
            #send(ser, "M105", expect_ok=False)   # temperature query wakes some firmwares
            send(ser, "M115", expect_ok=False)   # firmware info

            # Clear/enable state
            send(ser, "M18", expect_ok=False)    # motors off (clear locks)
            send(ser, "M17", expect_ok=False)    # motors on
            send(ser, "G91", expect_ok=False)    # relative
            moved = send(ser, "G1 X5 F900", expect_ok=False)
            moved |= send(ser, "G1 X-5 F900", expect_ok=False)
            send(ser, "M18", expect_ok=False)    # motors off (clear locks)

            """
            # Home first; many printers refuse moves until homed
            if not send(ser, "G28", expect_ok=False, overall_timeout=20.0):
                print("!! No response to G28; trying position report and continuing")

            # Try relative moves at modest feedrate
            send(ser, "G91", expect_ok=False)    # relative
            moved = send(ser, "G1 X5 F900", expect_ok=False)
            moved |= send(ser, "G1 X-5 F900", expect_ok=False)

            # If nothing seemed to happen, try a different parser-friendly pattern
            if not moved:
                print("!! No movement detected; trying slower moves and status checks")
                send(ser, "G1 X1 Y1 Z0.5 F600", expect_ok=False)
                send(ser, "M114", expect_ok=False)   # position report
                send(ser, "M119", expect_ok=False)   # endstops

            # Back to absolute (optional)
            send(ser, "G90", expect_ok=False)
            send(ser, "M18", expect_ok=False)    # motors off
            print("Done.")
            """

    except serial.serialutil.SerialException as e:
        print("\nSerialException:", e)
        print("""
Likely causes:
  • Another app has the port open (Cura/OctoPrint/Pronterface).
  • ModemManager grabbed the device (common on Ubuntu/Debian).
  • Permission issue (add user to 'dialout' and re-login).
  • Cable/USB hub hiccup or the board reset mid-session.
Remedies:
  1) Close other apps; run:  lsof | grep /dev/ttyACM0
  2) Stop ModemManager:     sudo systemctl stop ModemManager
  3) Add permissions:       sudo usermod -a -G dialout $USER  (then log out/in)
  4) Unplug/replug the printer; try another cable/port.
""")
        sys.exit(1)

if __name__ == "__main__":
    main()
