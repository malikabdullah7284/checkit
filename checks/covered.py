"""
checks/covered.py — is something covering the lens?

Idea: a covered lens (box, cloth, hand, dirt, spray paint) sees an
almost flat image: neighbouring pixels barely differ and all pixel
values sit in a narrow range.

We measure two things:
  detail = average difference between neighbouring pixels (edges)
  spread = standard deviation of all pixel values

A real scene has lots of detail and spread. A covered lens has
almost none of either.
"""

import math

import config


def detail_score(frame):
    """Average absolute difference between neighbouring pixels."""
    total = 0
    count = 0
    for y in range(len(frame)):
        row = frame[y]
        for x in range(len(row) - 1):
            total += abs(row[x + 1] - row[x])
            count += 1
    for y in range(len(frame) - 1):
        row = frame[y]
        below = frame[y + 1]
        for x in range(len(row)):
            total += abs(below[x] - row[x])
            count += 1
    return total / count if count else 0.0


def spread_score(frame):
    """Standard deviation of pixel values."""
    values = [pixel for row in frame for pixel in row]
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(variance)


def check_covered(frame):
    """Detect a covered / blocked lens."""
    detail = detail_score(frame)
    spread = spread_score(frame)

    if detail < config.COVERED_DETAIL_MAX and spread < config.COVERED_SPREAD_MAX:
        return {
            "problem": True,
            "score": round(detail, 2),
            "message": "Lens appears covered or blocked (detail %.2f)" % detail,
        }
    return {
        "problem": False,
        "score": round(detail, 2),
        "message": "Scene detail normal (%.2f)" % detail,
    }
