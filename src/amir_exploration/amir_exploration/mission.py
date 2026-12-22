"""Home arrival checks and portable Nav2 map snapshots, independent of ROS."""

from datetime import datetime, timezone
import json
from math import atan2, cos, hypot, isfinite, sin
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4


def at_home(home, pose):
    """Check position and wrapped yaw against the recorded map-frame pose."""
    x, y, yaw = home
    px, py, heading = pose
    delta = heading - yaw
    return (hypot(x - px, y - py) <= 0.20
            and abs(atan2(sin(delta), cos(delta))) <= 0.35)


class StopCheck:
    """Require half a second of recent, consecutive stationary odometry."""

    def __init__(self, start):
        self.start = start
        self.last = None
        self.since = None

    def update(self, stamp, vx, vy, wz):
        if stamp < self.start or (self.last is not None and stamp <= self.last):
            return
        if self.last is None or stamp - self.last > 0.25:
            self.since = None
        self.last = stamp
        if hypot(vx, vy) < 0.02 and abs(wz) < 0.03:
            if self.since is None:
                self.since = stamp
        else:
            self.since = None

    def stopped(self, now):
        return (self.since is not None and self.last - self.since >= 0.5
                and -0.1 <= now - self.last <= 0.5)


def save_map(grid, directory):
    """Publish a unique directory containing one consistent PGM/YAML snapshot."""
    w, h = grid.width, grid.height
    origin = [grid.x, grid.y, grid.yaw]
    if (w <= 0 or h <= 0 or len(grid.cells) != w*h or grid.resolution <= 0
            or not all(map(isfinite, [grid.resolution, *origin])) or 0 not in grid.cells):
        raise ValueError('Invalid or empty occupancy grid')
    # Nav2 trinary convention. OccupancyGrid rows start at the bottom.
    def pixel(value):
        if not -1 <= value <= 100:
            raise ValueError('Invalid occupancy value')
        if 0 <= value <= 25:
            return 254
        return 0 if value >= 65 else 205

    pixels = bytes(pixel(cell) for y in reversed(range(h))
                   for cell in grid.cells[y*w:(y+1)*w])
    root = Path(directory).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ')
    dest = root / f'amir_{stamp}_{uuid4().hex[:8]}'
    with TemporaryDirectory(prefix='.saving-', dir=root) as tmp:
        staging = Path(tmp)
        (staging / 'map.pgm').write_bytes(f'P5\n{w} {h}\n255\n'.encode() + pixels)
        # Nav2 interprets gray 205 as occupancy 50/255. The image's free
        # threshold must be below that, independent of the input grid cutoff.
        (staging / 'map.yaml').write_text(
            'image: map.pgm\nmode: trinary\n'
            f'resolution: {grid.resolution}\norigin: {json.dumps(origin)}\n'
            'negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n',
            encoding='utf-8')
        staging.rename(dest)
    return dest / 'map.yaml'
