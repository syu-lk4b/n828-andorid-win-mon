#!/usr/bin/env python3
"""Check a running phone camera: authentication, JPEG and MJPEG frame progress."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Complete viewing address shown on the phone")
    parser.add_argument("--frames", type=int, default=20)
    args = parser.parse_args()
    address = args.url or json.loads((Path(__file__).resolve().parents[1] / ".runtime/camera-connection.json").read_text())["url"]
    parts = urlsplit(address)
    base = parts.scheme + "://" + parts.netloc
    def get(path):
        return urlopen(base + path + "?" + parts.query, timeout=8)
    with get("/") as response:
        assert b"CAM // DECK" in response.read(), "Viewer unavailable"
    try:
        urlopen(base + "/snapshot.jpg?key=invalid", timeout=5)
        raise AssertionError("Unauthenticated frame was accessible")
    except HTTPError as error:
        assert error.code == 403
    with get("/status") as response:
        first = json.load(response)
    with get("/snapshot.jpg") as response:
        image = response.read()
        assert image.startswith(b"\xff\xd8") and image.endswith(b"\xff\xd9"), "Invalid JPEG"
    hashes = set()
    started = time.monotonic()
    with get("/stream.mjpg") as response:
        assert "multipart/x-mixed-replace" in response.headers["Content-Type"]
        for _ in range(args.frames):
            assert response.readline().strip() == b"--frame"
            headers = {}
            while True:
                line = response.readline().strip()
                if not line:
                    break
                k, v = line.decode("ascii").split(":", 1)
                headers[k.lower()] = v.strip()
            n = int(headers["content-length"])
            assert 0 < n < 2_000_000
            frame = response.read(n)
            assert len(frame) == n and frame.startswith(b"\xff\xd8") and frame.endswith(b"\xff\xd9")
            assert response.read(2) == b"\r\n"
            hashes.add(hashlib.sha256(frame).digest())
    elapsed = time.monotonic() - started
    with get("/status") as response:
        last = json.load(response)
    assert last["frames"] > first["frames"], "Camera stopped producing frames"
    assert len(hashes) > 1, "All stream frames were identical"
    print(json.dumps({"result": "PASS", "camera": last["camera"], "resolution": [last["width"], last["height"]], "frames_received": args.frames, "unique_frames": len(hashes), "seconds": round(elapsed, 2), "average_capture_fps": last["fps"], "frame_age_ms": last["age_ms"], "invalid_key": 403}, ensure_ascii=False))


if __name__ == "__main__":
    main()
