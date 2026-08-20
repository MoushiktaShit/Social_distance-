import cv2
import numpy as np
import json
from typing import Tuple, Optional

class Homography:
    def __init__(self, calibration_file: str):
        self.matrix = None
        self.load_calibration(calibration_file)
        
    def load_calibration(self, calibration_file: str):
        try:
            with open(calibration_file, 'r') as f:
                data = json.load(f)
                self.matrix = np.array(data['homography_matrix'], dtype=np.float32)
        except Exception as e:
            print(f"Error loading calibration: {e}")
            self.matrix = None
            
    def pixel_to_ground(self, x: float, y: float) -> Optional[Tuple[float, float]]:
        if self.matrix is None:
            return None
            
        point = np.array([[[x, y]]], dtype=np.float32)
        transformed_point = cv2.perspectiveTransform(point, self.matrix)
        
        gx, gy = transformed_point[0][0]
        return (float(gx), float(gy))
