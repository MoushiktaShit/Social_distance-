import config
from models import ViolationState
from temporal.pair_history import PairHistory
import time

class StateMachine:
    def __init__(self, history_manager: PairHistory):
        self.history_manager = history_manager
        
    def evaluate(self, current_time: float):
        """
        Evaluates all current active pairs in history and updates their state based on hysteresis.
        Returns a list of active pairs and their new states.
        """
        updates = []
        for (id1, id2), record in self.history_manager.history.items():
            # If not seen recently, skip state eval
            if current_time - record['last_seen'] > 1.0:
                continue
                
            if not record['distances']:
                continue
                
            latest_dist = record['distances'][-1][1]
            current_state = record['current_state']
            state_duration = current_time - record['state_start_time']
            
            new_state = current_state
            
            if current_state == ViolationState.SAFE:
                if latest_dist < config.violation_enter_m:
                    new_state = ViolationState.CANDIDATE
                    
            elif current_state == ViolationState.CANDIDATE:
                if latest_dist > config.violation_exit_m:
                    new_state = ViolationState.SAFE
                elif state_duration >= config.violation_confirm_sec:
                    new_state = ViolationState.VIOLATION
                    
            elif current_state == ViolationState.VIOLATION:
                if latest_dist > config.violation_exit_m:
                    if state_duration >= config.clear_confirm_sec:
                        new_state = ViolationState.SAFE
                elif state_duration >= config.persistent_violation_sec:
                    new_state = ViolationState.PERSISTENT_VIOLATION
                    
            elif current_state == ViolationState.PERSISTENT_VIOLATION:
                if latest_dist > config.violation_exit_m:
                    # we could use a different clear time here, but stick to clear_confirm_sec for now
                    if state_duration >= config.clear_confirm_sec:
                        new_state = ViolationState.SAFE
                        
            if new_state != current_state:
                record['current_state'] = new_state
                record['state_start_time'] = current_time
                
            updates.append(((id1, id2), new_state, latest_dist, state_duration))
            
        return updates
