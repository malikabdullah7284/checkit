"""
config.py — all settings in one place.

Change a value here and the whole project uses the new value.
No other file hard-codes ports, intervals, or thresholds.
"""

import os

# --- Server -------------------------------------------------------------
# Port can be overridden, e.g.  PORT=8001 py app.py
PORT = int(os.environ.get("PORT", "8000"))
HOST = "127.0.0.1"

# --- Monitoring ---------------------------------------------------------
# How often (seconds) every camera is checked.
CHECK_INTERVAL_SECONDS = 2

# Demo mode: every N seconds one camera automatically changes scene,
# so the dashboard visibly updates during a demo. Set to 0 to disable.
DEMO_AUTO_CHANGE_SECONDS = 25

# --- Frame size ---------------------------------------------------------
# Simulated cameras produce grayscale frames of this size.
# A frame is a list of rows; each row is a list of ints 0 (black) to 255 (white).
FRAME_WIDTH = 96
FRAME_HEIGHT = 64

# Thumbnail sent to the dashboard (downscaled frame).
THUMB_WIDTH = 48
THUMB_HEIGHT = 32

# --- Health-check thresholds --------------------------------------------
# Brightness: average pixel value of the whole frame.
DARK_BRIGHTNESS_MAX = 45        # below this  -> too dark
BRIGHT_BRIGHTNESS_MIN = 218     # above this  -> too bright / washed out

# Covered: a covered lens sees an almost flat image.
# We measure detail = average difference between neighbouring pixels,
# and spread = standard deviation of pixel values.
COVERED_DETAIL_MAX = 2.5        # detail below this ...
COVERED_SPREAD_MAX = 9.0        # ... and spread below this -> covered

# Frozen: average per-pixel difference between this frame and the last.
FROZEN_DIFF_MAX = 0.25          # below this -> video is stuck

# Blurry: sharpness score (Laplacian variance). Sharp images score high,
# blurry images score low.
BLUR_SHARPNESS_MIN = 60.0       # below this -> blurry

# --- Database -----------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.environ.get(
    "CAMERA_HEALTH_DB", os.path.join(BASE_DIR, "camera_health.db")
)
