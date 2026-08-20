import csv
import os
from datetime import datetime
from models import ViolationEvent

class EventLogger:
    def __init__(self, output_path="outputs/events.csv"):
        self.output_path = output_path
        self._init_file()
        
    def _init_file(self):
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        write_header = not os.path.exists(self.output_path)
        
        with open(self.output_path, 'a', newline='') as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow([
                    "timestamp", "camera_id", "id1", "id2", 
                    "distance_m", "duration_sec", "state", "evidence_path"
                ])
                
    def log_event(self, event: ViolationEvent):
        with open(self.output_path, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                event.timestamp,
                event.camera_id,
                event.id1,
                event.id2,
                f"{event.distance_m:.2f}",
                f"{event.duration_sec:.2f}",
                event.state.value,
                event.evidence_path
            ])
