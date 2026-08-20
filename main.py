import cv2
from math import hypot

from camera.video_reader import VideoReader
from camera.video_writer import VideoWriter
from tracking.person_tracker import PersonTracker
from geometry.ground_point import bbox_foot_point
from analysis.violation_engine import ViolationEngine
from models import PairDistance, PairState
import config


# ============================================================
# ONLY CHANGE THESE TWO PATHS
# ============================================================

VIDEO_SOURCE = r"C:\Users\cs202\Downloads\social_distance\social_distance.mp4"

OUTPUT_VIDEO = r"C:\Users\cs202\Downloads\social_distance\outputs\s5.mp4"


# ============================================================
# FIXED SETTINGS
# ============================================================

# YOLO model will download automatically if not present
MODEL_NAME = "yolov8s.pt"

# Detection
CONFIDENCE = 0.25
IOU = 0.60
IMAGE_SIZE = 768

# Ignore new tracks for a few frames
MIN_TRACK_AGE = 8

# ============================================================
# COLORS
# ============================================================

COLOR_SAFE = (0, 255, 0)          # Green
COLOR_CANDIDATE = (0, 255, 255)  # Yellow
COLOR_VIOLATION = (0, 0, 255)    # Red
COLOR_WHITE = (255, 255, 255)


def get_state_color(state):
    """
    Return visualization color for each state.
    """

    if state == PairState.CANDIDATE:
        return COLOR_CANDIDATE

    if state == PairState.VIOLATION:
        return COLOR_VIOLATION

    return COLOR_SAFE


def compute_iou(boxA, boxB):
    """
    Calculate Intersection over Union (IoU) of two bounding boxes.
    """
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interArea = max(0, xB - xA) * max(0, yB - yA)
    if interArea == 0:
        return 0.0

    boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

    return interArea / float(boxAArea + boxBArea - interArea)


def point_in_zone(px, py, zone):
    """Check if a point (px, py) falls inside the rectangle zone (x1,y1,x2,y2)."""
    x1, y1, x2, y2 = zone
    return x1 <= px <= x2 and y1 <= py <= y2


def both_in_exclusion_zone(fp1, fp2):
    """Return True if BOTH foot points are inside any configured exclusion zone."""
    for zone in config.exclusion_zones:
        if point_in_zone(fp1[0], fp1[1], zone) and point_in_zone(fp2[0], fp2[1], zone):
            return True
    return False


def calculate_pair_distances(tracks):
    """
    Calculate distance between every pair of people
    using their bottom-center foot points.

    IMPORTANT:
    Distance is in PIXELS because homography/calibration
    is not being used.
    """

    pairs = []

    total_people = len(tracks)

    for i in range(total_people):

        person1 = tracks[i]

        if person1.foot_px is None:
            continue

        x1, y1 = person1.foot_px

        for j in range(i + 1, total_people):

            person2 = tracks[j]

            if person2.foot_px is None:
                continue

            x2, y2 = person2.foot_px

            # Skip pairs where both people are inside an exclusion zone
            # (e.g. desk workers separated by a glass partition)
            if both_in_exclusion_zone(person1.foot_px, person2.foot_px):
                continue

            # Euclidean pixel distance
            distance_px = hypot(
                x2 - x1,
                y2 - y1
            )

            # Perspective Scaling
            avg_y = (y1 + y2) / 2.0
            scale = (avg_y - config.y_min) / (config.y_max - config.y_min)
            scale = max(0.0, min(1.0, scale))
            px_per_m = config.px_per_m_min + scale * (config.px_per_m_max - config.px_per_m_min)
            
            # Convert pixel distance to meters
            distance_m = distance_px / px_per_m

            # Ignore people that are very far apart
            if distance_m > 5.0:
                continue

            pair = PairDistance(
                id1=person1.track_id,
                id2=person2.track_id,
                distance_m=distance_m
            )

            pairs.append(pair)

    return pairs


def draw_results(frame, tracks, statuses, fps):
    """
    Draw:
        - Person bounding boxes
        - Track ID
        - Foot point
        - Violation lines
        - Pixel distance
        - Violation state
    """

    # Track ID -> highest risk state
    person_states = {}

    # Default everyone to SAFE
    for person in tracks:
        person_states[person.track_id] = PairState.SAFE

    priority = {
        PairState.SAFE: 0,
        PairState.CANDIDATE: 1,
        PairState.VIOLATION: 2
    }

    # Determine highest state for each person
    for status in statuses:

        for track_id in [status.id1, status.id2]:

            current_state = person_states.get(
                track_id,
                PairState.SAFE
            )

            if priority[status.state] > priority[current_state]:

                person_states[track_id] = status.state

    # Create track lookup
    track_map = {
        person.track_id: person
        for person in tracks
    }

    # ========================================================
    # Draw Persons
    # ========================================================

    for person in tracks:

        x1, y1, x2, y2 = person.bbox
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

        state = person_states.get(
            person.track_id,
            PairState.SAFE
        )

        color = get_state_color(state)

        # Bounding box
        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        # Label
        label = (
            f"ID {person.track_id} "
            f"{state.value}"
        )

        cv2.putText(
            frame,
            label,
            (x1, max(25, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2
        )




    # ========================================================
    # Information Panel
    # ========================================================

    total_people = len(tracks)

    violation_people = set()

    for status in statuses:

        if status.state == PairState.VIOLATION:
            violation_people.add(status.id1)
            violation_people.add(status.id2)

    cv2.putText(
        frame,
        f"People: {total_people}",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        COLOR_WHITE,
        2
    )

    cv2.putText(
        frame,
        f"Violating: {len(violation_people)}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        COLOR_WHITE,
        2
    )

    cv2.putText(
        frame,
        f"Threshold: {config.violation_enter_m:.1f}m",
        (20, 90),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        COLOR_WHITE,
        2
    )

    cv2.putText(
        frame,
        f"FPS: {fps:.1f}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        COLOR_WHITE,
        2
    )

    return frame


def main():

    print("=" * 70)
    print("SOCIAL DISTANCE DETECTION")
    print("=" * 70)

    print(f"Input Video : {VIDEO_SOURCE}")
    print(f"Output Video: {OUTPUT_VIDEO}")

    # ========================================================
    # 1. Open Video
    # ========================================================

    reader = VideoReader(VIDEO_SOURCE)

    fps = reader.fps

    print(f"Video FPS    : {fps:.2f}")
    print(f"Resolution   : {reader.width} x {reader.height}")

    # ========================================================
    # 2. Output Video
    # ========================================================

    writer = VideoWriter(
        OUTPUT_VIDEO,
        fps,
        reader.width,
        reader.height
    )

    # ========================================================
    # 3. YOLO + ByteTrack
    # ========================================================

    print("\nLoading YOLO model...")

    tracker = PersonTracker(
        model_path=MODEL_NAME,
        confidence=CONFIDENCE,
        iou=IOU,
        imgsz=IMAGE_SIZE,
        tracker="botsort_social.yaml",
        person_class_id=0
    )

    # ========================================================
    # 4. Temporal Violation Engine
    # ========================================================
    #
    # NOTE:
    # We now use the actual meters derived from the perspective
    # camera angle settings in config.py.
    # ========================================================

    violation_engine = ViolationEngine(
        enter_m=config.violation_enter_m,
        exit_m=config.violation_exit_m,
        confirm_sec=config.violation_confirm_sec,
        clear_sec=config.clear_confirm_sec,
        missing_ttl_sec=1.0
    )

    frame_count = 0

    print("\nProcessing started...")
    print("Press Q to stop.\n")

    try:

        while True:

            # =================================================
            # Read Frame
            # =================================================

            ret, frame = reader.read()

            if not ret or frame is None:

                print("\nEnd of video reached.")
                break

            frame_count += 1

            # =================================================
            # Important:
            # Use VIDEO TIME instead of computer processing time.
            # =================================================

            current_time = frame_count / fps

            # =================================================
            # 1. Detect + Track
            # =================================================

            tracks = tracker.update(frame)

            valid_tracks = []

            # =================================================
            # 2. Calculate Foot Points
            # =================================================

            for i in range(len(tracks)):
                person = tracks[i]

                # Avoid unstable newly-created tracks
                if person.age_frames < MIN_TRACK_AGE:
                    continue

                # -------------------------------------------------
                # Duplicate-box suppression
                # -------------------------------------------------
                is_duplicate = False
                for j in range(len(tracks)):
                    if i == j:
                        continue
                    
                    other_person = tracks[j]
                    
                    # If heavily overlapping with another track
                    if compute_iou(person.bbox, other_person.bbox) > 0.85:
                        # If this track is very new, and the other is established,
                        # assume this one is a noisy duplicate box.
                        if person.age_frames < 12 and other_person.age_frames > 20:
                            is_duplicate = True
                            break
                            
                if is_duplicate:
                    continue

                person.foot_px = bbox_foot_point(
                    person.bbox
                )

                valid_tracks.append(person)

            # =================================================
            # 3. Calculate Person-to-Person Pixel Distance
            # =================================================

            pair_distances = calculate_pair_distances(
                valid_tracks
            )

            # =================================================
            # 4. Temporal Violation Logic
            # =================================================

            statuses = violation_engine.update(
                pair_distances,
                current_time
            )

            # =================================================
            # 5. Print Newly Confirmed Violations
            # =================================================

            for status in statuses:

                if status.just_confirmed:

                    print(
                        f"[VIOLATION] "
                        f"Frame={frame_count} | "
                        f"ID {status.id1} <-> ID {status.id2} | "
                        f"Distance={status.distance_m:.1f}m | "
                        f"Duration={status.close_duration_sec:.1f}s"
                    )

            # =================================================
            # 6. Visualization
            # =================================================

            annotated_frame = draw_results(
                frame.copy(),
                valid_tracks,
                statuses,
                fps
            )

            # =================================================
            # 7. Save Output Video
            # =================================================

            writer.write(
                annotated_frame
            )

            # =================================================
            # 8. Show Video
            # =================================================

            cv2.imshow(
                "Social Distance Detection",
                annotated_frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                print("\nStopped by user.")
                break

            # =================================================
            # Progress
            # =================================================

            if frame_count % 100 == 0:

                print(
                    f"Processed {frame_count} frames..."
                )

    except KeyboardInterrupt:

        print("\nProcessing interrupted.")

    except Exception as e:

        print("\nERROR:", e)

        import traceback
        traceback.print_exc()

    finally:

        reader.release()
        writer.release()

        cv2.destroyAllWindows()

        print("\n" + "=" * 70)
        print("PROCESSING COMPLETE")
        print("=" * 70)

        print(f"Frames processed : {frame_count}")
        print(f"Output video     : {OUTPUT_VIDEO}")

        print("=" * 70)


if __name__ == "__main__":
    main()