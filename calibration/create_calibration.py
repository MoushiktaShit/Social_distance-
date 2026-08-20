import cv2
import numpy as np
import argparse
import json
import os

points = []

def mouse_callback(event, x, y, flags, param):
    global points
    if event == cv2.EVENT_LBUTTONDOWN:
        if len(points) < 4:
            points.append([x, y])
            print(f"Point {len(points)}: ({x}, {y})")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=str, required=True, help="Path to sample image")
    parser.add_argument("--width", type=float, required=True, help="Physical width in meters")
    parser.add_argument("--length", type=float, required=True, help="Physical length in meters")
    parser.add_argument("--output", type=str, required=True, help="Output JSON path")
    args = parser.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        print("Error loading image")
        return

    clone = img.copy()
    cv2.namedWindow("Calibration")
    cv2.setMouseCallback("Calibration", mouse_callback)

    print("Click 4 points in order:")
    print("1 -> Top-left")
    print("2 -> Top-right")
    print("3 -> Bottom-right")
    print("4 -> Bottom-left")
    print("Press Enter when done.")

    while True:
        display = clone.copy()
        for i, p in enumerate(points):
            cv2.circle(display, tuple(p), 5, (0, 0, 255), -1)
            cv2.putText(display, str(i+1), (p[0]+10, p[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
        cv2.imshow("Calibration", display)
        key = cv2.waitKey(1) & 0xFF
        if key == 13: # Enter
            if len(points) == 4:
                break
            else:
                print("Need exactly 4 points!")
        elif key == 27: # Esc
            return

    cv2.destroyAllWindows()

    # Calculate homography
    # Define source points (pixels)
    src_pts = np.array(points, dtype=np.float32)
    
    # Define destination points (meters on ground)
    # 1: (0, length)
    # 2: (width, length)
    # 3: (width, 0)
    # 4: (0, 0)
    w, l = args.width, args.length
    dst_pts = np.array([
        [0, l],
        [w, l],
        [w, 0],
        [0, 0]
    ], dtype=np.float32)

    H, _ = cv2.findHomography(src_pts, dst_pts)
    
    data = {
        "homography_matrix": H.tolist(),
        "source_points": points,
        "width": w,
        "length": l
    }
    
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(data, f, indent=4)
        
    print(f"Calibration saved to {args.output}")

if __name__ == "__main__":
    main()
