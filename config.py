"""
Configuration for Social Distance Detection System

PERSPECTIVE CALIBRATION GUIDE:
--------------------------------
Your camera is a top-down angled wide-angle CCTV.
To measure px_per_m_min and px_per_m_max correctly:

1. Take a screenshot of the video frame.
2. Find two objects at the BACK of the room whose real distance you know.
   Measure the pixel distance between them in the screenshot.
   px_per_m_min = pixel_distance / real_distance_meters

3. Repeat for two objects at the FRONT of the room.
   px_per_m_max = pixel_distance / real_distance_meters

Current values are estimated from the CCTV frame screenshot.
"""

# ============================================================
# SOCIAL DISTANCE THRESHOLD (in meters)
# ============================================================

# A pair enters CANDIDATE state when they come within this distance
violation_enter_m: float = 2.0

# A pair returns to SAFE only after they exceed this distance
# (hysteresis buffer of 0.2m prevents rapid flickering)
violation_exit_m: float = 2.2

# ============================================================
# PERSPECTIVE SCALING (camera angle compensation)
# ============================================================
# Camera is mounted high and angled down.
# People near the TOP of the frame appear smaller (far away).
# People near the BOTTOM of the frame appear larger (close to camera).
# We linearly interpolate px_per_m based on average foot-point Y.

# Y pixel row of the FAR side of the room (background)
y_min: float = 250.0

# How many pixels equal 1 meter AT the background row
# Estimated: back wall spans ~850px for a ~5.5m wide room → 850/5.5 ≈ 155
px_per_m_min: float = 155.0

# Y pixel row of the NEAR side of the room (foreground)
y_max: float = 540.0

# How many pixels equal 1 meter AT the foreground row
# Estimated: front area spans ~1000px for a ~5.5m wide room → 1000/5.5 ≈ 180
# But the perspective makes foreground larger, so we estimate ~250
px_per_m_max: float = 250.0

# ============================================================
# TEMPORAL THRESHOLDS (how long before state changes)
# ============================================================

# Seconds a pair must stay close before CANDIDATE → VIOLATION
# Increase if you're getting too many false positives from people
# briefly walking past each other.
violation_confirm_sec: float = 2.5


# Seconds a pair must stay separated before returning to SAFE
clear_confirm_sec: float = 1.5

# ============================================================
# DETECTION AND TRACKING
# ============================================================

# YOLO minimum confidence score (0.0 to 1.0)
# Raise this to reduce false person detections (chairs, bags, etc.)
confidence: float = 0.40

# Non-Maximum Suppression IoU threshold.
# LOWER this value to keep MORE person boxes when people crowd together.
# 0.45 = merge boxes if they overlap 45%+ (default, too aggressive for crowds)
# 0.30 = only merge boxes if they overlap 70%+ (better for grouped people)
iou: float = 0.30

# Track must be seen for this many frames before being included.
# Raise to avoid reacting to flickering ghost tracks from NMS noise.
# At 25fps: 10 frames = 0.4 seconds of stable track before drawing box.
min_track_age_frames: int = 10

# ============================================================
# ALERT AND LOGGING
# ============================================================

alert_cooldown_sec: float = 30.0

# ============================================================
# DRAWING
# ============================================================

font_scale: float = 0.6
font_thickness: int = 2

# ============================================================
# EXCLUSION ZONES
# ============================================================
# Define rectangular zones where social distance violations
# should NOT be flagged. Useful for desk areas separated
# by glass partitions, different rooms, or fixed furniture.
#
# Format: list of (x1, y1, x2, y2) rectangles in PIXEL coordinates.
# A pair is skipped if BOTH their foot points fall within
# ANY of these rectangles.
#
# HOW TO MEASURE:
#   1. Take a screenshot of the video.
#   2. Open it in Paint or any image editor.
#   3. Note the pixel coordinates of the top-left and
#      bottom-right corners of the desk/partition area.
#   4. Add those values as a tuple below.
#
# The right-side desk area in your CCTV (estimated from screenshot):
exclusion_zones = [
    (680, 150, 1020, 480),   # Right-side desk area (ID 4, ID 8 false positive)
]
