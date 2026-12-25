"""
smoke_test.py — quick self-test for the whole project.

Run it any time to confirm everything still works:

    py smoke_test.py

It tests:
  1. All 5 health checks on synthetic frames
  2. The camera registry + demo seed
  3. The monitor end-to-end (scene -> status)
  4. SQLite history recording
  5. The JSON API over real HTTP (temporary port + temp database)
"""

import json
import os
import sys
import tempfile
import threading
import urllib.request

# Make sure imports work no matter where the test is launched from.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database
import routes
import simulator
from cameras import Camera, CameraRegistry, seed_demo_cameras
from checks import blur, brightness, covered, frozen, offline
from monitor import Monitor

PASSED = 0
FAILED = 0


def check(name, condition, detail=""):
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print("PASS  %s" % name)
    else:
        FAILED += 1
        print("FAIL  %s  %s" % (name, detail))


def test_health_checks():
    healthy_a = simulator.generate_frame("healthy", tick=1, seed=1)
    healthy_b = simulator.generate_frame("healthy", tick=2, seed=1)
    frozen_a = simulator.generate_frame("frozen", tick=1, seed=1)
    frozen_b = simulator.generate_frame("frozen", tick=99, seed=1)
    covered_frame = simulator.generate_frame("covered", tick=1, seed=1)
    blurry_frame = simulator.generate_frame("blurry", tick=1, seed=1)
    dark_frame = simulator.generate_frame("dark", tick=1, seed=1)
    bright_frame = simulator.generate_frame("bright", tick=1, seed=1)
    offline_frame = simulator.generate_frame("offline", tick=1, seed=1)

    # Offline
    check("offline: None frame detected", offline.check_offline(offline_frame)["problem"])
    check("offline: healthy frame passes", not offline.check_offline(healthy_a)["problem"])

    # Brightness
    dark = brightness.check_brightness(dark_frame)
    check("brightness: dark detected", dark["problem"] and dark["kind"] == "dark", str(dark))
    bright = brightness.check_brightness(bright_frame)
    check("brightness: bright detected", bright["problem"] and bright["kind"] == "bright", str(bright))
    check("brightness: healthy passes", not brightness.check_brightness(healthy_a)["problem"])

    # Covered
    check("covered: flat frame detected", covered.check_covered(covered_frame)["problem"])
    check("covered: healthy passes", not covered.check_covered(healthy_a)["problem"])
    check("covered: blurry is not 'covered'", not covered.check_covered(blurry_frame)["problem"])

    # Frozen
    check("frozen: identical frames detected",
          frozen.check_frozen(frozen_b, frozen_a)["problem"])
    check("frozen: moving scene passes",
          not frozen.check_frozen(healthy_b, healthy_a)["problem"])
    check("frozen: first frame passes (no comparison)",
          not frozen.check_frozen(healthy_a, None)["problem"])

    # Blur
    check("blur: blurry frame detected", blur.check_blur(blurry_frame)["problem"],
          "sharpness=%s" % blur.sharpness_score(blurry_frame))
    check("blur: healthy passes", not blur.check_blur(healthy_a)["problem"],
          "sharpness=%s" % blur.sharpness_score(healthy_a))


def test_registry_and_monitor(db_path):
    registry = seed_demo_cameras(CameraRegistry())
    cameras = registry.all()
    check("registry: 6 demo cameras seeded", len(cameras) == 6, "got %d" % len(cameras))
    check("registry: get by id works", registry.get("cam-1").name == "Entrance")
    check("registry: unknown id returns None", registry.get("nope") is None)

    database.init_db(db_path)
    monitor = Monitor(registry, db_path=db_path)
    monitor.demo_enabled = False

    # Two rounds so the frozen comparison has a previous frame.
    monitor.check_all_once()
    monitor.check_all_once()

    by_id = {camera.id: camera for camera in registry.all()}
    check("monitor: Entrance healthy", by_id["cam-1"].status == "healthy",
          by_id["cam-1"].message)
    check("monitor: Warehouse covered (red)",
          by_id["cam-3"].status == "problem" and by_id["cam-3"].problem == "covered",
          by_id["cam-3"].message)
    check("monitor: Parking blurry (yellow)",
          by_id["cam-4"].status == "warning" and by_id["cam-4"].problem == "blurry",
          by_id["cam-4"].message)
    check("monitor: Back Door dark (yellow)",
          by_id["cam-6"].status == "warning" and by_id["cam-6"].problem == "dark",
          by_id["cam-6"].message)

    # Simulate changes through the same path the dashboard buttons use.
    check("simulate: set frozen accepted", monitor.set_scene("cam-1", "frozen"))
    monitor.check_all_once()  # second identical frame -> frozen detected
    check("monitor: Entrance now frozen (red)",
          by_id["cam-1"].status == "problem" and by_id["cam-1"].problem == "frozen",
          by_id["cam-1"].message)

    check("simulate: set offline accepted", monitor.set_scene("cam-2", "offline"))
    check("monitor: Cash Counter offline (red)",
          by_id["cam-2"].status == "problem" and by_id["cam-2"].problem == "offline",
          by_id["cam-2"].message)
    check("simulate: bad scene rejected", not monitor.set_scene("cam-2", "banana"))
    check("simulate: bad camera rejected", not monitor.set_scene("cam-99", "healthy"))

    monitor.set_scene("cam-1", "healthy")
    monitor.check_all_once()
    check("monitor: Entrance healthy again", by_id["cam-1"].status == "healthy",
          by_id["cam-1"].message)

    # History was recorded.
    history = database.get_history(limit=50, db_path=db_path)
    check("database: history rows recorded", len(history) >= 4,
          "got %d rows" % len(history))
    problems_seen = {row["problem"] for row in history}
    check("database: covered + frozen + offline in history",
          {"covered", "frozen", "offline"}.issubset(problems_seen),
          str(problems_seen))

    # Thumbnail exists for online cameras, None for offline.
    check("thumbnail: healthy camera has thumbnail",
          by_id["cam-1"].thumbnail is not None)
    check("thumbnail: offline camera has no thumbnail",
          by_id["cam-2"].thumbnail is None)

    return registry, monitor


def http_json(url, payload=None):
    if payload is None:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def test_api(registry, monitor, db_path):
    server = routes.make_server(registry, monitor, port=0, db_path=db_path)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:%d" % port
    try:
        status, data = http_json(base + "/api/health")
        check("api: /api/health ok", status == 200 and data["ok"] is True)

        status, data = http_json(base + "/api/cameras")
        check("api: /api/cameras returns 6 cameras",
              status == 200 and len(data["cameras"]) == 6)
        check("api: summary adds up",
              data["summary"]["total"] == 6 and
              data["summary"]["healthy"] + data["summary"]["warning"] +
              data["summary"]["problem"] == 6)

        status, data = http_json(base + "/api/history?limit=5")
        check("api: /api/history returns rows",
              status == 200 and len(data["history"]) >= 1)

        status, data = http_json(
            base + "/api/simulate", {"camera_id": "cam-5", "scene": "covered"}
        )
        check("api: POST /api/simulate works",
              status == 200 and data["ok"] and data["camera"]["problem"] == "covered",
              str(data)[:200])

        status, data = http_json(base + "/api/demo", {"enabled": False})
        check("api: POST /api/demo works",
              status == 200 and data["demo_enabled"] is False)

        with urllib.request.urlopen(base + "/", timeout=5) as response:
            html = response.read().decode("utf-8")
        check("api: dashboard page served",
              response.status == 200 and "Checkit" in html)
    finally:
        server.shutdown()
        server.server_close()


def main():
    print("Checkit — smoke test\n")
    test_health_checks()

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test_history.db")
        registry, monitor = test_registry_and_monitor(db_path)
        test_api(registry, monitor, db_path)

    print("\n%d passed, %d failed" % (PASSED, FAILED))
    if FAILED:
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
