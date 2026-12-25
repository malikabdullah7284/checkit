"""
monitor.py — the background checker.

Every few seconds the monitor:
  1. gets a fresh frame from every camera (simulated for now),
  2. runs the 5 health checks in a fixed order,
  3. updates the camera's status,
  4. saves a history row when the status changes.

Check order matters. Example: a covered lens is also "frozen"
(nothing moves) and "blurry" (no sharpness) — but the correct
diagnosis is "covered", so covered is checked first.

Order: offline -> brightness -> covered -> frozen -> blurry
"""

import threading
import time

import config
import database
import simulator
from cameras import now_iso
from checks import blur, brightness, covered, frozen, offline

# Which problems are red (problem) and which are yellow (warning)?
RED_PROBLEMS = {"offline", "covered", "frozen"}
YELLOW_PROBLEMS = {"blurry", "dark", "bright"}

# Scenes the demo mode cycles through when it changes a camera.
DEMO_CYCLE = ["healthy", "covered", "healthy", "frozen", "dark",
              "healthy", "blurry", "offline", "healthy", "bright"]


class Monitor:
    """Checks all cameras on a background thread."""

    def __init__(self, registry, db_path=None):
        self.registry = registry
        self.db_path = db_path
        self.tick = 0
        self.demo_enabled = config.DEMO_AUTO_CHANGE_SECONDS > 0
        self._demo_index = 0
        self._last_demo_change = time.time()
        self._stop_event = threading.Event()
        self._thread = None

    # ------------------------------------------------------------------
    # One check of one camera
    # ------------------------------------------------------------------
    def evaluate_frame(self, camera, frame):
        """
        Run all checks on one frame.
        Returns (status, problem_kind, message, scores).
        """
        scores = {}

        result = offline.check_offline(frame)
        if result["problem"]:
            return "problem", "offline", result["message"], scores

        result = brightness.check_brightness(frame)
        scores["brightness"] = result["score"]
        if result["problem"]:
            kind = result["kind"]  # "dark" or "bright"
            return "warning", kind, result["message"], scores

        result = covered.check_covered(frame)
        scores["detail"] = result["score"]
        if result["problem"]:
            return "problem", "covered", result["message"], scores

        result = frozen.check_frozen(frame, camera.last_frame)
        if result["score"] is not None:
            scores["frame_change"] = result["score"]
        if result["problem"]:
            return "problem", "frozen", result["message"], scores

        result = blur.check_blur(frame)
        scores["sharpness"] = result["score"]
        if result["problem"]:
            return "warning", "blurry", result["message"], scores

        return "healthy", None, "Camera is healthy", scores

    def check_camera(self, camera):
        """Get a frame, evaluate it, update status + history."""
        frame = simulator.generate_frame(camera.scene, self.tick, camera.seed)
        status, problem, message, scores = self.evaluate_frame(camera, frame)

        old_status = camera.status
        old_problem = camera.problem

        camera.status = status
        camera.problem = problem
        camera.message = message
        camera.scores = scores
        camera.last_checked = now_iso()
        camera.thumbnail = simulator.downscale(frame)
        if frame is not None:
            camera.last_frame = frame

        if status != old_status or problem != old_problem:
            camera.since = now_iso()
            database.record_change(camera, old_status, db_path=self.db_path)

    def check_all_once(self):
        """Check every camera one time. Used by the thread and by tests."""
        self.tick += 1
        for camera in self.registry.all():
            self.check_camera(camera)
        self._maybe_demo_change()

    # ------------------------------------------------------------------
    # Demo mode: periodically change one camera's scene
    # ------------------------------------------------------------------
    def _maybe_demo_change(self):
        if not self.demo_enabled:
            return
        if time.time() - self._last_demo_change < config.DEMO_AUTO_CHANGE_SECONDS:
            return
        self._last_demo_change = time.time()

        cameras = self.registry.all()
        if not cameras:
            return
        camera = cameras[self._demo_index % len(cameras)]
        scene = DEMO_CYCLE[self._demo_index % len(DEMO_CYCLE)]
        self._demo_index += 1
        self.set_scene(camera.id, scene)

    def set_scene(self, camera_id, scene):
        """
        Change a camera's simulated scene (dashboard buttons + demo mode).
        Returns True if the camera and scene exist.
        """
        if scene not in simulator.SCENES:
            return False
        camera = self.registry.get(camera_id)
        if camera is None:
            return False
        camera.scene = scene
        # Check immediately so the dashboard reacts without waiting.
        self.check_camera(camera)
        return True

    # ------------------------------------------------------------------
    # Background thread
    # ------------------------------------------------------------------
    def start(self):
        database.init_db(self.db_path)
        # First check right away so the dashboard has real statuses.
        self.check_all_once()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop_event.is_set():
            time.sleep(config.CHECK_INTERVAL_SECONDS)
            try:
                self.check_all_once()
            except Exception as error:  # never let the monitor die
                print("Monitor check failed:", error)

    def stop(self):
        self._stop_event.set()
