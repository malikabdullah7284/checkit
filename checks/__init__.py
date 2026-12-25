"""
checks package — one file per health check.

Each check receives a grayscale frame (list of lists of ints 0-255,
or None when the camera gives no frame) and returns a small dict:

    {"problem": True/False, "score": <number>, "message": "..."}

The monitor runs the checks in a fixed order and the first problem
found becomes the camera's status.
"""
