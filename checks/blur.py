"""
checks/blur.py — is the image blurry?

Idea: measure sharpness with the Laplacian, a classic formula that
reacts strongly at edges. For each pixel we compute

    lap = 4*centre - up - down - left - right

In a sharp image edges are sudden, so lap values swing wildly and
their variance is high. In a blurry image edges are smeared out,
lap values stay small, and the variance is low.

This is the same sharpness test used in real CCTV and photo tools.
No AI model and no training data are needed.
"""

import config


def sharpness_score(frame):
    """Variance of the Laplacian of the frame. Higher = sharper."""
    height = len(frame)
    width = len(frame[0]) if height else 0
    if height < 3 or width < 3:
        return 0.0

    values = []
    for y in range(1, height - 1):
        row = frame[y]
        above = frame[y - 1]
        below = frame[y + 1]
        for x in range(1, width - 1):
            lap = 4 * row[x] - above[x] - below[x] - row[x - 1] - row[x + 1]
            values.append(lap)

    if not values:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return variance


def check_blur(frame):
    """Detect a blurry image (dirty lens, focus problem)."""
    score = sharpness_score(frame)

    if score < config.BLUR_SHARPNESS_MIN:
        return {
            "problem": True,
            "score": round(score, 1),
            "message": "Image is blurry (sharpness %.0f)" % score,
        }
    return {
        "problem": False,
        "score": round(score, 1),
        "message": "Image is sharp (sharpness %.0f)" % score,
    }
