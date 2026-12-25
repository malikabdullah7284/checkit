"""
cameras.py — the camera registry.

Each camera has:
  id         short unique id, e.g. "cam-1"
  name       display name, e.g. "Entrance"
  location   where it is installed
  source     "simulated" for now; later an RTSP link for real cameras
  scene      current simulated scene (see simulator.py)
  status     healthy / warning / problem (set by the monitor)
  problem    problem kind: offline, covered, frozen, blurry, dark, bright
  message    human-readable explanation of the last check
  since      when the current status started (ISO time string)
  last_frame previous frame, needed by the frozen check
  thumbnail  downscaled frame for the dashboard
"""

import threading
from datetime import datetime, timezone


def now_iso():
    """Current UTC time as an ISO string, e.g. 2026-12-25T10:15:30+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Camera:
    """One camera and its latest health status."""

    def __init__(self, camera_id, name, location, scene="healthy", seed=0):
        self.id = camera_id
        self.name = name
        self.location = location
        self.source = "simulated"
        self.scene = scene
        self.seed = seed

        self.status = "healthy"      # healthy | warning | problem
        self.problem = None          # None or a problem kind
        self.message = "Waiting for first check"
        self.since = now_iso()
        self.last_checked = None
        self.scores = {}             # latest check scores, for the dashboard
        self.last_frame = None
        self.thumbnail = None

    def to_dict(self):
        """Plain dict for the JSON API (no raw full frame)."""
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "source": self.source,
            "scene": self.scene,
            "status": self.status,
            "problem": self.problem,
            "message": self.message,
            "since": self.since,
            "last_checked": self.last_checked,
            "scores": self.scores,
            "thumbnail": self.thumbnail,
        }


class CameraRegistry:
    """Thread-safe collection of cameras."""

    def __init__(self):
        self._cameras = {}
        self._lock = threading.Lock()

    def add(self, camera):
        with self._lock:
            self._cameras[camera.id] = camera
        return camera

    def get(self, camera_id):
        with self._lock:
            return self._cameras.get(camera_id)

    def all(self):
        with self._lock:
            return list(self._cameras.values())


def seed_demo_cameras(registry):
    """
    Create the 6 demo cameras with mixed starting scenes,
    so the dashboard immediately shows green, yellow and red.
    """
    demo = [
        # id,       name,              location,          scene,     seed
        ("cam-1", "Entrance",        "Main gate",       "healthy", 1),
        ("cam-2", "Cash Counter",    "Billing desk",    "healthy", 2),
        ("cam-3", "Warehouse Aisle", "Storage hall",    "covered", 3),
        ("cam-4", "Parking",         "Front parking",   "blurry",  4),
        ("cam-5", "Office",          "Admin office",    "healthy", 5),
        ("cam-6", "Back Door",       "Rear exit",       "dark",    6),
    ]
    for camera_id, name, location, scene, seed in demo:
        registry.add(Camera(camera_id, name, location, scene=scene, seed=seed))
    return registry
