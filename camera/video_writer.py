import cv2

class VideoWriter:
    def __init__(self, output_path, fps, width, height):
        self.output_path = output_path
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
    def write(self, frame):
        self.writer.write(frame)
        
    def release(self):
        self.writer.release()
