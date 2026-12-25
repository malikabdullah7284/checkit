"""
simulator.py — simulated cameras for the demo.

Real cameras will later connect through RTSP links. For Version 1
(and for a reliable LinkedIn demo anywhere) each camera is simulated:
this file generates synthetic grayscale frames for each scene.

Scenes:
    healthy  a normal moving scene (shelves + a person walking)
    frozen   the exact same frame again and again (stuck video)
    covered  an almost flat image (something over the lens)
    blurry   a smooth, smeared image (dirty lens / bad focus)
    dark     a normal scene with the lights almost off
    bright   a washed-out scene (direct sun / exposure problem)
    offline  no frame at all (None)

A frame is a list of rows of ints 0-255, FRAME_WIDTH x FRAME_HEIGHT.
"""

import math

import config

SCENES = ["healthy", "frozen", "covered", "blurry", "dark", "bright", "offline"]


def _clamp(value):
    """Keep a pixel value inside 0-255."""
    return max(0, min(255, int(value)))


def _healthy_frame(tick, seed=0):
    """
    A normal scene: wall gradient, shelf blocks, floor line,
    fine texture, and a dark 'person' rectangle walking across.
    `tick` increases every check, so the scene moves.
    `seed` makes each camera's scene look a little different.
    """
    width, height = config.FRAME_WIDTH, config.FRAME_HEIGHT
    frame = []

    # Walking person position (moves right, wraps around).
    person_x = 8 + ((tick * 3 + seed * 17) % (width - 26))
    person_top = height - 34
    person_bottom = height - 6

    for y in range(height):
        row = []
        for x in range(width):
            # Wall: gentle vertical gradient.
            value = 96 + (y * 44 // height)

            # Shelf blocks on the left and right (fixed rectangles).
            if 6 <= x < 30 and 12 <= y < 40:
                value = 62 if (y // 7) % 2 == 0 else 150
            if width - 30 <= x < width - 6 and 12 <= y < 40:
                value = 150 if (y // 7) % 2 == 0 else 66

            # Floor line near the bottom.
            if y >= height - 8:
                value = 74

            # Walking person: body + head.
            if person_x <= x < person_x + 12 and person_top + 8 <= y < person_bottom:
                value = 38
            head_cx, head_cy = person_x + 6, person_top + 4
            if (x - head_cx) ** 2 + (y - head_cy) ** 2 <= 16:
                value = 52

            # Fine texture so the image has real detail (like sensor noise
            # and surface texture). Deterministic: same pixel, same value.
            value += ((x * 7 + y * 13 + seed * 5) % 17) - 8

            row.append(_clamp(value))
        frame.append(row)
    return frame


def _covered_frame(seed=0):
    """Almost flat image: a box/cloth over the lens."""
    width, height = config.FRAME_WIDTH, config.FRAME_HEIGHT
    base = 102 + (seed % 5) * 4
    frame = []
    for y in range(height):
        row = []
        for x in range(width):
            # Very gentle shading only — no real detail.
            row.append(_clamp(base + x // 24 + y // 32))
        frame.append(row)
    return frame


def _blurry_frame(tick, seed=0):
    """
    Smooth, smeared image: only slow waves of brightness,
    no sharp edges anywhere. A soft blob drifts slowly.
    """
    width, height = config.FRAME_WIDTH, config.FRAME_HEIGHT
    blob_x = width // 2 + int(22 * math.sin(tick / 3.0 + seed))
    blob_y = height // 2
    frame = []
    for y in range(height):
        row = []
        for x in range(width):
            value = 118 + 34 * math.sin(x / 13.0 + seed) + 26 * math.cos(y / 11.0)
            distance2 = (x - blob_x) ** 2 + (y - blob_y) ** 2
            value -= 46 * math.exp(-distance2 / 420.0)
            row.append(_clamp(value))
        frame.append(row)
    return frame


def _scale_frame(frame, factor, offset=0):
    """Multiply every pixel by factor (darken / brighten a scene)."""
    return [[_clamp(pixel * factor + offset) for pixel in row] for row in frame]


def generate_frame(scene, tick, seed=0):
    """
    Generate one frame for a scene.

    scene: one of SCENES
    tick:  increases on every check (drives movement)
    seed:  per-camera variation
    Returns a frame, or None for the offline scene.
    """
    if scene == "offline":
        return None
    if scene == "covered":
        return _covered_frame(seed)
    if scene == "blurry":
        return _blurry_frame(tick, seed)
    if scene == "frozen":
        # Always the identical frame: the video is stuck.
        return _healthy_frame(10, seed)
    if scene == "dark":
        return _scale_frame(_healthy_frame(tick, seed), 0.16)
    if scene == "bright":
        return _scale_frame(_healthy_frame(tick, seed), 0.22, offset=214)
    # Default: healthy moving scene.
    return _healthy_frame(tick, seed)


def downscale(frame, thumb_width=None, thumb_height=None):
    """
    Shrink a frame for the dashboard thumbnail by averaging blocks.
    Returns a smaller frame, or None if the camera is offline.
    """
    if frame is None:
        return None
    thumb_width = thumb_width or config.THUMB_WIDTH
    thumb_height = thumb_height or config.THUMB_HEIGHT
    height = len(frame)
    width = len(frame[0])
    block_w = max(1, width // thumb_width)
    block_h = max(1, height // thumb_height)

    thumb = []
    for ty in range(thumb_height):
        row = []
        for tx in range(thumb_width):
            total = 0
            count = 0
            for y in range(ty * block_h, min((ty + 1) * block_h, height)):
                for x in range(tx * block_w, min((tx + 1) * block_w, width)):
                    total += frame[y][x]
                    count += 1
            row.append(total // count if count else 0)
        thumb.append(row)
    return thumb
