import os
import cv2
import time
from datetime import datetime

class EvidenceManager:
    def __init__(self, output_dir="outputs/evidence"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
    def save_evidence(self, frame, id1: int, id2: int) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"sd_{id1}_{id2}_{timestamp}.jpg"
        filepath = os.path.join(self.output_dir, filename)
        
        cv2.imwrite(filepath, frame)
        return filepath
