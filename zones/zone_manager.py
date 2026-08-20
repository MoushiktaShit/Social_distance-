# This file is an empty placeholder or basic zone manager.
# Optionally used if we want to restrict detection to a polygon.

class ZoneManager:
    def __init__(self):
        self.zones = []
        
    def in_zone(self, x, y):
        return True # Default to always True unless zones are defined
