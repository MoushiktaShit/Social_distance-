import math
from typing import List, Tuple, Dict
from models import TrackedPerson

class DistanceCalculator:
    def __init__(self, grid_size: float = 2.0):
        # grid_size in meters for spatial hashing
        self.grid_size = grid_size
        
    def _get_cell(self, x: float, y: float) -> Tuple[int, int]:
        return (int(x // self.grid_size), int(y // self.grid_size))
        
    def _get_neighbors(self, cell: Tuple[int, int]) -> List[Tuple[int, int]]:
        cx, cy = cell
        neighbors = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                neighbors.append((cx + dx, cy + dy))
        return neighbors

    def calculate_distances(self, persons: List[TrackedPerson], max_distance: float) -> Dict[Tuple[int, int], float]:
        """
        Uses a spatial grid to efficiently calculate pairwise distances 
        only for persons within a reasonable distance.
        Returns a dict mapping (id1, id2) -> distance_m, where id1 < id2
        """
        distances = {}
        grid = {}
        
        # Build grid
        for p in persons:
            if p.ground_point is None:
                continue
            cell = self._get_cell(*p.ground_point)
            if cell not in grid:
                grid[cell] = []
            grid[cell].append(p)
            
        # Check distances
        for p1 in persons:
            if p1.ground_point is None:
                continue
                
            cell = self._get_cell(*p1.ground_point)
            neighbors = self._get_neighbors(cell)
            
            for neighbor_cell in neighbors:
                if neighbor_cell not in grid:
                    continue
                    
                for p2 in grid[neighbor_cell]:
                    if p1.track_id >= p2.track_id:
                        continue # only compute once, id1 < id2
                    if p2.ground_point is None:
                        continue
                        
                    dist = math.sqrt(
                        (p1.ground_point[0] - p2.ground_point[0])**2 + 
                        (p1.ground_point[1] - p2.ground_point[1])**2
                    )
                    
                    if dist <= max_distance:
                        distances[(p1.track_id, p2.track_id)] = dist
                        
        return distances
