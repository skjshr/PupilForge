"""Local 3D driving and wet windshield rendering for agents and people."""
__version__ = "0.8.0"
CITY_FRAMES = 144
CITY_MODES = ("clear", "wet", "boulevard", "boulevard-wet")
CLEAR_CITY_MODES = ("clear", "boulevard")

import os
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS","24000000")


def scene_mode(backend, plate, city):
    """Resolve inputs before selecting a backend so MCP can advertise the frame limit."""
    if plate is None and city is None:
        if backend in ("hip", "native"):
            return None, "clear"
        return "procedural", None
    if city is not None:
        if city not in CITY_MODES:
            raise ValueError("Unknown city mode")
        if plate is not None:
            raise ValueError("A 3D city cannot be combined with a plate")
        if backend == "cpu":
            raise ValueError("3D scenes require HIP or the optional native CPU build")
    if backend == "native" and city not in CLEAR_CITY_MODES:
        raise ValueError("Use --backend native with --city clear or --city boulevard")
    return plate, city
