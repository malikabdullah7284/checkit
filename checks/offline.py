"""
checks/offline.py — is the camera giving us a frame at all?

The simplest check: if there is no frame (None) or the frame is
empty, the camera is offline (power cut, cable removed, network down).
"""


def check_offline(frame):
    """Return a problem dict if the camera produced no frame."""
    if frame is None or len(frame) == 0 or len(frame[0]) == 0:
        return {"problem": True, "score": 0, "message": "No frame received"}
    return {"problem": False, "score": 1, "message": "Frame received"}
