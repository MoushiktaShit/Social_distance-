from enum import Enum
from dataclasses import dataclass
from typing import Optional, Tuple

class PairState(Enum):
    SAFE = "SAFE"
    CANDIDATE = "CANDIDATE"
    VIOLATION = "VIOLATION"

@dataclass
class PairDistance:
    id1: int
    id2: int
    distance_m: float  # Being used for pixels in the current main.py

@dataclass
class PairStatus:
    id1: int
    id2: int
    state: PairState
    distance_m: float
    close_duration_sec: float
    just_confirmed: bool

@dataclass
class TrackedPerson:
    track_id: int
    bbox: Tuple[float, float, float, float]
    age_frames: int
    foot_px: Optional[Tuple[float, float]] = None
