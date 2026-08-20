class PairHistory:
    def __init__(self):
        # Maps (id1, id2) -> {
        #   'distances': [(timestamp, distance_m), ...],
        #   'current_state': ViolationState,
        #   'state_start_time': float,
        #   'last_seen': float
        # }
        self.history = {}
        
    def update_distance(self, p1_id: int, p2_id: int, distance: float, timestamp: float):
        key = (min(p1_id, p2_id), max(p1_id, p2_id))
        
        if key not in self.history:
            from models import ViolationState
            self.history[key] = {
                'distances': [],
                'current_state': ViolationState.SAFE,
                'state_start_time': timestamp,
                'last_seen': timestamp
            }
            
        self.history[key]['distances'].append((timestamp, distance))
        self.history[key]['last_seen'] = timestamp
        
        # Keep history reasonable
        if len(self.history[key]['distances']) > 150: # ~5 seconds at 30 fps
            self.history[key]['distances'].pop(0)
            
    def get_record(self, p1_id: int, p2_id: int):
        key = (min(p1_id, p2_id), max(p1_id, p2_id))
        return self.history.get(key, None)
        
    def cleanup_old_records(self, current_time: float, max_age: float = 5.0):
        keys_to_delete = []
        for k, v in self.history.items():
            if current_time - v['last_seen'] > max_age:
                keys_to_delete.append(k)
                
        for k in keys_to_delete:
            del self.history[k]
