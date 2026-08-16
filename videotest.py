import cv2
from datetime import datetime
import os

def main(cam_index=0):
    cap = cv2.VideoCapture(cam_index)  # try 0, 1, 2 if you have multiple cameras
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640*2)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480*2)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {cam_index}")

    os.makedirs("captures", exist_ok=True)
    print("Press SPACE to save a photo, or Q to quit.")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Frame grab failed, exiting.")
            break

        cv2.imshow("Camera", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord(' '):  # SPACE
            fname = datetime.now().strftime("captures/%Y%m%d_%H%M%S.jpg")
            cv2.imwrite(fname, frame)
            print(f"Saved {fname}")
        elif key in (ord('q'), 27):  # q or ESC
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
