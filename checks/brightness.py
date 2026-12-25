"""
checks/brightness.py — is the image too dark or too bright?

Idea: average every pixel value.
  - Average near 0    -> scene is too dark (lights off, night, lens issue)
  - Average near 255  -> scene is washed out (direct sun, exposure problem)
  - Average in middle -> normal
"""

import config


def mean_brightness(frame):
    """Average pixel value of the frame, 0-255."""
    total = 0
    count = 0
    for row in frame:
        total += sum(row)
        count += len(row)
    return total / count if count else 0.0


def check_brightness(frame):
    """Detect too-dark and too-bright frames."""
    mean = mean_brightness(frame)

    if mean < config.DARK_BRIGHTNESS_MAX:
        return {
            "problem": True,
            "kind": "dark",
            "score": round(mean, 1),
            "message": "Image is too dark (brightness %.0f)" % mean,
        }
    if mean > config.BRIGHT_BRIGHTNESS_MIN:
        return {
            "problem": True,
            "kind": "bright",
            "score": round(mean, 1),
            "message": "Image is too bright / washed out (brightness %.0f)" % mean,
        }
    return {
        "problem": False,
        "kind": None,
        "score": round(mean, 1),
        "message": "Brightness normal (%.0f)" % mean,
    }
