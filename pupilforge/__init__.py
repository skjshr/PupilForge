"""Local 3D driving and wet windshield rendering for agents and people."""
__version__ = "0.4.0"
CITY_FRAMES = 144

import os
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS","24000000")


def scene_mode(backend, plate, city):
    """Resolve inputs before selecting a backend so MCP can advertise the frame limit."""
    if plate is None and city is None:
        if backend in ("hip", "native"):
            return None, "clear"
        return "procedural", None
    return plate, city
