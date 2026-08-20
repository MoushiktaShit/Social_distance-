import time
import config
from models import ViolationState
from alerts.evidence_manager import EvidenceManager

class AlertManager:
    def __init__(self, evidence_manager: EvidenceManager):
        self.evidence_manager = evidence_manager
        # Maps (id1, id2) -> last alert timestamp
        self.last_alert_time = {}
        
    def check_and_alert(self, updates, frame, timestamp: float):
        alerts = []
        for (id1, id2), state, distance, duration in updates:
            if state in [ViolationState.VIOLATION, ViolationState.PERSISTENT_VIOLATION]:
                key = (min(id1, id2), max(id1, id2))
                last_time = self.last_alert_time.get(key, 0)
                
                if timestamp - last_time >= config.alert_cooldown_sec:
                    # Trigger alert
                    evidence_path = self.evidence_manager.save_evidence(frame, id1, id2)
                    self.last_alert_time[key] = timestamp
                    
                    alerts.append({
                        "id1": id1,
                        "id2": id2,
                        "distance_m": distance,
                        "duration_sec": duration,
                        "state": state,
                        "evidence_path": evidence_path
                    })
                    
        return alerts
