import cv2
from models import ViolationState
import config

class Drawer:
    def __init__(self):
        self.colors = {
            ViolationState.SAFE: (0, 255, 0),         # Green
            ViolationState.CANDIDATE: (0, 255, 255),  # Yellow
            ViolationState.VIOLATION: (0, 0, 255),    # Red
            ViolationState.PERSISTENT_VIOLATION: (0, 0, 255) # Red
        }
        
    def draw(self, frame, persons, updates):
        # Create quick lookup for states and lines
        person_dict = {p.track_id: p for p in persons}
        
        # 1. Draw connecting lines for violations
        for (id1, id2), state, distance, duration in updates:
            if state != ViolationState.SAFE and id1 in person_dict and id2 in person_dict:
                p1 = person_dict[id1]
                p2 = person_dict[id2]
                
                # Draw line between foot points
                pt1 = (int(p1.bbox.foot_point[0]), int(p1.bbox.foot_point[1]))
                pt2 = (int(p2.bbox.foot_point[0]), int(p2.bbox.foot_point[1]))
                
                color = self.colors.get(state, (0, 255, 0))
                cv2.line(frame, pt1, pt2, color, 2)
                
                # Draw distance text in the middle
                mid_x = (pt1[0] + pt2[0]) // 2
                mid_y = (pt1[1] + pt2[1]) // 2
                text = f"{distance:.2f}m"
                cv2.putText(frame, text, (mid_x, mid_y - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, config.font_scale, color, config.font_thickness)

        # 2. Draw bounding boxes
        for p in persons:
            x1, y1, x2, y2 = int(p.bbox.x1), int(p.bbox.y1), int(p.bbox.x2), int(p.bbox.y2)
            # Default to green if no violation state known, or check updates
            color = (0, 255, 0)
            for (id1, id2), state, _, _ in updates:
                if (p.track_id == id1 or p.track_id == id2) and state != ViolationState.SAFE:
                    color = self.colors.get(state, color)
                    # Don't break so we can get highest priority color, 
                    # but simple logic is fine for now
                    if state in [ViolationState.VIOLATION, ViolationState.PERSISTENT_VIOLATION]:
                        break
                        
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"ID:{p.track_id}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, config.font_scale, color, config.font_thickness)
            
            # Draw foot point
            fx, fy = int(p.bbox.foot_point[0]), int(p.bbox.foot_point[1])
            cv2.circle(frame, (fx, fy), 4, color, -1)
            
        return frame
