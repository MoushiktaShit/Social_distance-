from ultralytics import YOLO

class PersonDetector:
    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)
        
    def detect(self, frame, conf=0.35, iou=0.45):
        # Perform detection for class 0 (person)
        results = self.model(frame, classes=[0], conf=conf, iou=iou, imgsz=640)
        return results
