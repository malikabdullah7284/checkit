"""
Checkit — Your cameras, checked. Always.

app.py — entry point. This is the only file you run:

    py app.py

Then open http://localhost:8000 in your browser.

What happens here, in order:
  1. Create the camera registry and seed the 6 demo cameras.
  2. Start the background monitor (checks every few seconds).
  3. Start the web server for the dashboard + JSON API.
  4. Wait until you press Ctrl+C.
"""

import config
import routes
from cameras import CameraRegistry, seed_demo_cameras
from monitor import Monitor


def main():
    registry = seed_demo_cameras(CameraRegistry())
    monitor = Monitor(registry)
    monitor.start()

    server = routes.make_server(registry, monitor)
    print("Checkit is running — your cameras, checked. Always.")
    print("Open http://localhost:%d in your browser." % config.PORT)
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        monitor.stop()
        server.server_close()


if __name__ == "__main__":
    main()
