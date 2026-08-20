from typing import List, Dict, Tuple
from models import PairDistance, PairStatus, PairState

class ViolationEngine:
    def __init__(
        self,
        enter_m: float,
        exit_m: float,
        confirm_sec: float,
        clear_sec: float,
        missing_ttl_sec: float
    ):
        self.enter_m = enter_m
        self.exit_m = exit_m
        self.confirm_sec = confirm_sec
        self.clear_sec = clear_sec
        self.missing_ttl_sec = missing_ttl_sec

        # Maps (id1, id2) -> state record dict
        self.history: Dict[Tuple[int, int], dict] = {}

    def update(self, pair_distances: List[PairDistance], current_time: float) -> List[PairStatus]:
        statuses = []

        # 1. Update/create history entries for current visible pairs
        current_pairs = set()
        for pd in pair_distances:
            key = (min(pd.id1, pd.id2), max(pd.id1, pd.id2))
            current_pairs.add(key)

            if key not in self.history:
                self.history[key] = {
                    'state': PairState.SAFE,
                    'state_start': current_time,
                    'last_seen': current_time,
                    'last_distance': pd.distance_m
                }
            else:
                self.history[key]['last_seen'] = current_time
                self.history[key]['last_distance'] = pd.distance_m

        # 2. Cleanup pairs that have not been seen for too long
        #    IMPORTANT: Use a longer TTL for pairs already in VIOLATION/PERSISTENT
        #    so a brief occlusion doesn't reset a confirmed violation.
        keys_to_delete = []
        for key, record in self.history.items():
            age = current_time - record['last_seen']

            if record['state'] == PairState.VIOLATION:
                # Keep confirmed violations in history for longer
                allowed_gap = self.missing_ttl_sec * 3.0
            else:
                allowed_gap = self.missing_ttl_sec

            if age > allowed_gap:
                keys_to_delete.append(key)

        for key in keys_to_delete:
            del self.history[key]

        # 3. Evaluate state transitions for all tracked pairs
        for key, record in self.history.items():
            id1, id2 = key
            dist = record['last_distance']
            state = record['state']
            state_duration = current_time - record['state_start']

            new_state = state
            just_confirmed = False

            if state == PairState.SAFE:
                if dist <= self.enter_m:
                    new_state = PairState.CANDIDATE

            elif state == PairState.CANDIDATE:
                if dist > self.exit_m:
                    # Moved away → reset to SAFE
                    new_state = PairState.SAFE
                elif state_duration >= self.confirm_sec:
                    # Stayed close long enough → confirmed VIOLATION
                    new_state = PairState.VIOLATION
                    just_confirmed = True

            elif state == PairState.VIOLATION:
                if dist > self.exit_m:
                    # Moved apart, wait for clear_sec to confirm separation
                    if state_duration >= self.clear_sec:
                        new_state = PairState.SAFE

            if new_state != state:
                record['state'] = new_state
                record['state_start'] = current_time

            statuses.append(PairStatus(
                id1=id1,
                id2=id2,
                state=record['state'],
                distance_m=dist,
                close_duration_sec=current_time - record['state_start'],
                just_confirmed=just_confirmed
            ))

        return statuses
