# 🎯 Social Distance Detection System

A **production-style, real-time social distance detection system** built with Python, YOLOv8, and BoT-SORT tracking. Designed for overhead/top-down CCTV cameras, it monitors people in a scene, measures their physical distances using perspective-compensated calculation, and raises alerts when social distancing rules are violated.

---

## 📸 Sample Output

The system annotates each video frame with:
- **Green boxes** → Person is safely distanced (`SAFE`)
- **Yellow boxes** → Person is close to someone but within time tolerance (`CANDIDATE`)
- **Red boxes** → Confirmed social distance violation (`VIOLATION`)

---

## 🗂️ Project Structure

```
social_distance/
│
├── main.py                   # Entry point — orchestrates the full pipeline
├── config.py                 # All tunable settings (thresholds, scaling, zones)
├── models.py                 # Data classes: TrackedPerson, PairState, PairDistance, PairStatus
├── botsort_social.yaml       # Custom BoT-SORT tracker configuration with ReID
├── requirements.txt          # Python dependencies
├── .gitignore                # Excludes videos, model weights, and outputs from git
│
├── camera/
│   ├── video_reader.py       # Wraps OpenCV VideoCapture
│   └── video_writer.py       # Wraps OpenCV VideoWriter
│
├── tracking/
│   └── person_tracker.py     # YOLOv8 + BoT-SORT + Application-level ID stabilizer
│
├── geometry/
│   ├── ground_point.py       # Extracts foot point (bottom-center of bounding box)
│   └── distance_calculator.py # Spatial grid for efficient pairwise distance calculation
│
├── analysis/
│   └── violation_engine.py   # Hysteresis state machine (SAFE → CANDIDATE → VIOLATION)
│
├── outputs/                  # Annotated output videos (ignored by git)
└── venv/                     # Python virtual environment (ignored by git)
```

---

## ⚙️ How It Works

### Full Pipeline

```
CCTV Video Frame
      ↓
YOLOv8s Person Detection
  conf=0.25 | imgsz=768
      ↓
BoT-SORT Tracker + ReID
  track_buffer=75 frames (~3 sec)
      ↓
Application-Level ID Stabilizer
  (re-links lost IDs using spatial proximity)
      ↓
Foot Point Extraction
  (bottom-center of each bounding box)
      ↓
Exclusion Zone Filtering
  (skip pairs inside desk/partition zones)
      ↓
Perspective-Compensated Distance
  (pixel distance → real-world meters)
      ↓
ViolationEngine (Hysteresis State Machine)
  SAFE → CANDIDATE → VIOLATION
      ↓
Annotated Output Video
```

---

### 1. Person Detection (`tracking/person_tracker.py`)

Uses **YOLOv8s** (small model) for detection. The `s` variant is used instead of `n` (nano) because it is significantly better at detecting partially occluded people in crowded scenes.

- **`conf=0.25`** — Lower confidence threshold keeps partially occluded people detectable.
- **`iou=0.60`** — Prevents YOLO from merging two overlapping person boxes into one.
- **`imgsz=768`** — Higher resolution improves detection accuracy in high-resolution CCTV footage.

---

### 2. BoT-SORT Tracking (`botsort_social.yaml`)

Unlike **ByteTrack** (IoU-only), **BoT-SORT** additionally uses **appearance-based Re-Identification (ReID)** to re-link a person's track after they become occluded.

| Parameter | Value | Reason |
|---|---|---|
| `track_buffer` | 75 | Keeps a lost track alive for ~3 seconds at 25 FPS |
| `with_reid` | True | Enables appearance embedding for re-linking |
| `match_thresh` | 0.85 | High matching confidence before accepting an association |
| `gmc_method` | none | Disabled since the camera is fixed (no camera motion) |
| `new_track_thresh` | 0.45 | Prevents new IDs from being created too easily |

---

### 3. Application-Level ID Stabilizer (`tracking/person_tracker.py`)

Even with BoT-SORT, ID fluctuations can happen in severely occluded crowded scenes. The ID Stabilizer adds an extra layer of protection:

- Maintains a **stable ID** for each person, separate from the raw tracker ID.
- When a brand-new tracker ID appears, the stabilizer checks if its **bounding box center** is within `200px` of any recently lost stable ID.
- If yes → it **re-links** the new ID back to the old stable ID silently.
- The old stable ID is kept alive for **90 frames (~3.5 seconds)** waiting for re-linkage.

This means even if BoT-SORT completely fails to re-link a person, the application layer will catch and correct it.

---

### 4. Foot Point Extraction (`geometry/ground_point.py`)

For each detected person, the **foot point** is extracted — the bottom-center of their bounding box:

```
Bounding box: (x1, y1, x2, y2)
Foot point:   ( (x1 + x2) / 2 ,  y2 )
```

This is used instead of the body center because:
- All people stand on the **same floor plane**.
- Foot points are more consistent regardless of a person's height.
- The floor plane can be perspective-compensated more accurately.

---

### 5. Perspective-Compensated Distance (`main.py`)

Because the camera is mounted overhead at an angle, a **fixed pixel threshold** is inaccurate:

```
Background (top of frame):   1 meter ≈ 155 pixels
Foreground (bottom of frame): 1 meter ≈ 250 pixels
```

The system linearly interpolates `px_per_m` based on the **average Y-coordinate** of the two people's foot points:

```python
avg_y = (y1 + y2) / 2.0
scale = (avg_y - y_min) / (y_max - y_min)     # 0.0 = background, 1.0 = foreground
px_per_m = px_per_m_min + scale * (px_per_m_max - px_per_m_min)
distance_m = pixel_distance / px_per_m          # real-world meters
```

---

### 6. Exclusion Zones (`config.py`)

Some areas of the scene should never trigger violations — for example, people separated by a glass partition at a desk. Exclusion zones are rectangular pixel regions defined in `config.py`:

```python
exclusion_zones = [
    (680, 150, 1020, 480),   # Right-side desk area
]
```

A pair is completely skipped if **both** their foot points fall inside any exclusion zone.

---

### 7. ViolationEngine — Hysteresis State Machine (`analysis/violation_engine.py`)

Simple threshold-based detection leads to rapid flickering between "safe" and "violating". The `ViolationEngine` uses a **hysteresis state machine with temporal filtering**:

```
SAFE
  ↓ (distance < violation_enter_m for > violation_confirm_sec)
CANDIDATE → waits to see if they stay close
  ↓ (stayed close for violation_confirm_sec)
VIOLATION ← confirmed alert!
  ↓ (moved apart > violation_exit_m for > clear_confirm_sec)
SAFE
```

| State | Color | Meaning |
|---|---|---|
| `SAFE` | 🟢 Green | Distance is acceptable |
| `CANDIDATE` | 🟡 Yellow | Getting close, but brief pass-bys are filtered |
| `VIOLATION` | 🔴 Red | Confirmed, sustained social distance violation |

---

## 🚀 Setup and Installation

### Prerequisites
- Python 3.9 or 3.10
- A CCTV video file or live camera stream

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd social_distance
```

### 2. Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `ultralytics` will automatically download `yolov8s.pt` (~22 MB) on the first run.

---

## ▶️ Running the System

### Step 1 — Set your video paths in `main.py`

Open `main.py` and update the two paths at the top:

```python
VIDEO_SOURCE = r"C:\path\to\your\cctv_video.mp4"
OUTPUT_VIDEO = r"C:\path\to\output\result.mp4"
```

### Step 2 — Run

```bash
python main.py
```

### Step 3 — Watch progress in the terminal

```
Loading YOLO person detector...
Tracker: BoT-SORT + ReID

Processing started...
Press Q to stop.

[VIOLATION] Frame=750 | ID 3 <-> ID 5 | Distance=1.2m | Duration=2.6s
```

### Step 4 — View output

The annotated video is saved to the path you set for `OUTPUT_VIDEO`.

---

## 🔧 Configuration Reference (`config.py`)

All system behavior is controlled through `config.py`. You never need to edit `main.py`.

### Social Distance Thresholds

```python
violation_enter_m = 2.0   # Distance (m) that triggers CANDIDATE state
violation_exit_m  = 2.2   # Distance (m) that resets back to SAFE (hysteresis buffer)
```

### Temporal Thresholds

```python
violation_confirm_sec = 2.5  # Seconds a pair must stay close before → VIOLATION
clear_confirm_sec     = 1.5  # Seconds a pair must stay apart before → SAFE
```

### Perspective Scaling

```python
y_min         = 250.0   # Y pixel row of the background (far side of room)
px_per_m_min  = 155.0   # Pixels per meter in the background
y_max         = 540.0   # Y pixel row of the foreground (near side of room)
px_per_m_max  = 250.0   # Pixels per meter in the foreground
```

### Exclusion Zones

```python
exclusion_zones = [
    (x1, y1, x2, y2),   # Rectangle in pixel coordinates
]
```

### Detection Settings

```python
confidence        = 0.40  # YOLO confidence (lower = more detections, more noise)
iou               = 0.30  # NMS IoU (lower = keep more overlapping boxes)
min_track_age_frames = 10 # Frames a track must exist before being used
```

---

## 📐 Calibration Guide

### How to Calibrate Perspective Scaling

1. Pause your video at a clear frame.
2. Take a screenshot.
3. Open it in **Microsoft Paint** (or any image editor that shows pixel coordinates).
4. Find two objects at the **back of the room** whose real-world distance you know (e.g., two chairs 2 metres apart).
5. Hover your mouse over each object and note the pixel X,Y shown at the bottom of Paint.
6. Calculate: `px_per_m_min = pixel_distance_between_them / real_distance_meters`
7. Repeat for two objects at the **front of the room**.
8. Update `y_min`, `px_per_m_min`, `y_max`, `px_per_m_max` in `config.py`.

### How to Define Exclusion Zones

1. Take a screenshot of the video frame.
2. In Paint, identify the desk/partition area.
3. Note the pixel coordinates of the **top-left corner** (x1, y1) and **bottom-right corner** (x2, y2).
4. Add a tuple to `exclusion_zones` in `config.py`:
   ```python
   exclusion_zones = [
       (680, 150, 1020, 480),
   ]
   ```

---

## 🧩 Key Design Decisions

| Decision | Reason |
|---|---|
| **Foot points instead of center** | Everyone stands on the same floor; foot points are more accurate for top-down cameras |
| **Perspective compensation** | A fixed pixel threshold fails because 1 meter ≈ different number of pixels at different depths |
| **Hysteresis (enter/exit thresholds)** | Prevents rapid flickering when two people hover exactly at the threshold distance |
| **Temporal confirmation (2.5s)** | Filters out brief pass-bys; only sustained closeness triggers a violation |
| **BoT-SORT over ByteTrack** | Crowded indoor scenes require ReID (appearance matching) to survive occlusions |
| **Application-level ID stabilizer** | Second layer of protection when the tracker itself creates a new ID after occlusion |
| **Exclusion zones** | Glass partitions and desks are invisible to the camera; these zones prevent false positives |

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `ultralytics` | YOLOv8 person detection + BoT-SORT tracking |
| `opencv-python` | Video reading, writing, and frame annotation |
| `numpy` | Array operations for bounding box coordinates |

---

## 📄 License

This project is for research and educational purposes.
