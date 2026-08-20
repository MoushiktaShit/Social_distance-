from typing import Tuple, Union, List

def bbox_foot_point(bbox: Union[Tuple[float, float, float, float], List[float]]) -> Tuple[float, float]:
    """
    Given a bounding box [x1, y1, x2, y2], return the bottom-center foot point.
    """
    x1, y1, x2, y2 = bbox
    foot_x = (x1 + x2) / 2.0
    foot_y = float(y2)
    return (foot_x, foot_y)
