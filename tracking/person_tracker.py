from ultralytics import YOLO
from math import hypot
from typing import List, Dict, Optional, Tuple
from models import TrackedPerson


class PersonTracker:
    def __init__(
        self,
        model_path="yolov8s.pt",
        confidence=0.25,
        iou=0.60,
        imgsz=768,
        tracker="botsort_social.yaml",
        person_class_id=0
    ):
        self.model = YOLO(model_path)
        self.confidence = confidence
        self.iou = iou
        self.imgsz = imgsz
        self.tracker = tracker
        self.person_class_id = person_class_id

        # ============================================================
        # ID Age Tracking
        # ============================================================

        # raw tracker_id -> frames seen (grows only, never resets)
        self.track_ages: Dict[int, int] = {}

        # raw tracker_id -> frames NOT seen (soft-delete stale tracks)
        self.track_missing: Dict[int, int] = {}

        # How many frames of missing before forgetting a track's age.
        # 60 frames = ~2.5 sec at 25fps. Keep high to survive occlusions.
        self.max_missing_frames = 60

        # ============================================================
        # Application-Level ID Stabilizer
        # ============================================================
        # When BoT-SORT creates a new ID for a person that was
        # temporarily lost (occlusion), this remaps the new ID back
        # to the original stable ID.
        #
        # new_tracker_id -> stable_id
        self.id_remap: Dict[int, int] = {}

        # stable_id -> last known bounding box center (cx, cy)
        self.last_known_center: Dict[int, Tuple[float, float]] = {}

        # stable_id -> frames since last seen
        self.stable_missing: Dict[int, int] = {}

        # How long (frames) a stable ID is kept alive after disappearing,
        # waiting to be re-linked to a new raw tracker ID.
        self.stable_id_ttl = 90  # ~3.5 sec at 25fps

        # Maximum pixel distance from last known center to accept re-link.
        # At ~25fps and typical walking speed, 3.5 sec * 60 px/s = ~210 px.
        # Set conservatively to handle fast walkers.
        self.relink_max_dist_px = 200

        # The next stable ID to assign (only increments)
        self._next_stable_id = 1

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _center(self, bbox: Tuple[float, float, float, float]) -> Tuple[float, float]:
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

    def _get_or_create_stable_id(
        self,
        raw_id: int,
        bbox: Tuple[float, float, float, float]
    ) -> int:
        """
        Returns a STABLE ID for the given raw tracker ID.
        If this raw ID was already seen before, returns its mapped stable ID.
        If it is BRAND NEW, tries to re-link it to a recently lost stable ID
        by spatial proximity. Otherwise assigns a new stable ID.
        """

        # Already mapped
        if raw_id in self.id_remap:
            return self.id_remap[raw_id]

        cx, cy = self._center(bbox)

        # --- Try to re-link to a recently lost stable ID ---
        best_stable_id: Optional[int] = None
        best_dist = float("inf")

        for stable_id, (lcx, lcy) in self.last_known_center.items():
            # Only consider IDs that have recently gone missing
            if self.stable_missing.get(stable_id, 0) == 0:
                # This stable ID is currently active → not a lost track
                continue

            dist = hypot(cx - lcx, cy - lcy)
            if dist < self.relink_max_dist_px and dist < best_dist:
                best_dist = dist
                best_stable_id = stable_id

        if best_stable_id is not None:
            # Re-link: new raw ID -> existing stable ID
            self.id_remap[raw_id] = best_stable_id
            # Clear the "missing" counter since this ID is active again
            self.stable_missing[best_stable_id] = 0
            return best_stable_id

        # --- Assign a brand new stable ID ---
        new_stable = self._next_stable_id
        self._next_stable_id += 1
        self.id_remap[raw_id] = new_stable
        self.stable_missing[new_stable] = 0
        return new_stable

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, frame) -> List[TrackedPerson]:
        results = self.model.track(
            frame,
            persist=True,
            tracker=self.tracker,
            classes=[self.person_class_id],
            conf=self.confidence,
            iou=self.iou,
            imgsz=self.imgsz,
            verbose=False
        )

        tracked_persons = []
        current_raw_ids = set()
        active_stable_ids = set()

        if results and len(results) > 0:
            result = results[0]
            if result.boxes and result.boxes.id is not None:
                boxes = result.boxes.xyxy.cpu().numpy()
                raw_ids = result.boxes.id.int().cpu().numpy()

                for box, raw_id in zip(boxes, raw_ids):
                    raw_id = int(raw_id)
                    x1, y1, x2, y2 = (
                        float(box[0]), float(box[1]),
                        float(box[2]), float(box[3])
                    )
                    bbox = (x1, y1, x2, y2)

                    # Resolve raw tracker ID → stable ID
                    stable_id = self._get_or_create_stable_id(raw_id, bbox)

                    # Update frame age for the raw ID
                    self.track_ages[raw_id] = self.track_ages.get(raw_id, 0) + 1
                    self.track_missing[raw_id] = 0
                    current_raw_ids.add(raw_id)

                    # Update last-known center for the stable ID
                    self.last_known_center[stable_id] = self._center(bbox)
                    self.stable_missing[stable_id] = 0
                    active_stable_ids.add(stable_id)

                    tracked_persons.append(TrackedPerson(
                        track_id=stable_id,          # <-- expose stable ID
                        bbox=bbox,
                        age_frames=self.track_ages[raw_id]
                    ))

        # --- Update missing counters for raw IDs not seen this frame ---
        for tid in list(self.track_ages.keys()):
            if tid not in current_raw_ids:
                self.track_missing[tid] = self.track_missing.get(tid, 0) + 1
                if self.track_missing[tid] > self.max_missing_frames:
                    # Raw ID is gone → clean up its remap entry
                    stable = self.id_remap.pop(tid, None)
                    del self.track_ages[tid]
                    self.track_missing.pop(tid, None)

        # --- Update missing counters for stable IDs not seen this frame ---
        for sid in list(self.stable_missing.keys()):
            if sid not in active_stable_ids:
                self.stable_missing[sid] = self.stable_missing.get(sid, 0) + 1
                if self.stable_missing[sid] > self.stable_id_ttl:
                    # Stable ID has been gone too long → forget it
                    self.last_known_center.pop(sid, None)
                    self.stable_missing.pop(sid, None)

        return tracked_persons
