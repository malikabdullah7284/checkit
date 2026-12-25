"""
checks/frozen.py — is the video stuck on one frame?

Idea: compare this frame with the previous frame, pixel by pixel.
In a live scene something always changes a little (people, light,
noise). If the average difference is almost zero, the picture is
frozen — the camera or recorder has hung.
"""

import config


def frame_difference(frame, previous_frame):
    """Average absolute per-pixel difference between two frames."""
    if previous_frame is None:
        return None
    if len(frame) != len(previous_frame) or len(frame[0]) != len(previous_frame[0]):
        return None

    total = 0
    count = 0
    for y in range(len(frame)):
        row = frame[y]
        prev_row = previous_frame[y]
        for x in range(len(row)):
            total += abs(row[x] - prev_row[x])
            count += 1
    return total / count if count else 0.0


def check_frozen(frame, previous_frame):
    """Detect a frozen (stuck) video frame."""
    diff = frame_difference(frame, previous_frame)

    if diff is None:
        # First frame we have seen: nothing to compare with yet.
        return {"problem": False, "score": None, "message": "First frame, no comparison yet"}

    if diff < config.FROZEN_DIFF_MAX:
        return {
            "problem": True,
            "score": round(diff, 3),
            "message": "Video is frozen (frame change %.3f)" % diff,
        }
    return {
        "problem": False,
        "score": round(diff, 3),
        "message": "Video is moving (frame change %.2f)" % diff,
    }
