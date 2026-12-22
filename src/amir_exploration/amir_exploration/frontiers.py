"""Choose viewpoints from an occupancy grid without Gazebo or ROS dependencies."""

from collections import deque
from dataclasses import dataclass
from math import ceil, cos, floor, hypot, sin


@dataclass(frozen=True)
class Grid:
    width: int
    height: int
    resolution: float
    x: float
    y: float
    yaw: float
    cells: object

    def world(self, col, row):
        x = (col + 0.5) * self.resolution
        y = (row + 0.5) * self.resolution
        return (self.x + x * cos(self.yaw) - y * sin(self.yaw),
                self.y + x * sin(self.yaw) + y * cos(self.yaw))

    def cell(self, x, y):
        x, y = x - self.x, y - self.y
        return (floor((x * cos(self.yaw) + y * sin(self.yaw)) / self.resolution),
                floor((y * cos(self.yaw) - x * sin(self.yaw)) / self.resolution))


@dataclass(frozen=True)
class Target:
    x: float
    y: float
    distance: float
    gain: float
    score: float


def _prefix(grid, matches):
    """Summed-area table for constant-time clearance and gain estimates."""
    stride = grid.width + 1
    table = [0] * (stride * (grid.height + 1))
    for y in range(grid.height):
        total = 0
        for x in range(grid.width):
            total += matches(grid.cells[y * grid.width + x])
            i = (y + 1) * stride + x + 1
            table[i] = total + table[i - stride]

    def count(x, y, radius):
        left, right = max(0, x - radius), min(grid.width, x + radius + 1)
        top = max(0, y - radius) * stride
        bottom = min(grid.height, y + radius + 1) * stride
        return table[bottom + right] - table[bottom + left] - table[top + right] + table[top + left]

    return count


def _clusters(frontier, width):
    # Frontier indices exclude the outermost grid cells, so offsets cannot wrap.
    neighbors = (-1, 1, -width, width, -width-1, -width+1, width-1, width+1)
    while frontier:
        group = [frontier.pop()]
        for cell in group:
            for offset in neighbors:
                other = cell + offset
                if other in frontier:
                    frontier.remove(other)
                    group.append(other)
        yield group


def viewpoints(grid, robot, clearance=0.30, min_frontier_size=0.30):
    """Return scored, separated goals. None means the robot is not on usable free space."""
    w, h, res, cells = grid.width, grid.height, grid.resolution, grid.cells
    if w < 3 or h < 3 or res <= 0 or len(cells) != w * h:
        return None
    sx, sy = grid.cell(*robot)
    if not (0 <= sx < w and 0 <= sy < h and cells[sy*w + sx] == 0):
        return None

    # Conservative square footprint including the robot's circumscribed circle.
    # Treat unknown space and the edge of the current map as blocked.
    pad = max(1, ceil(clearance / res - 0.5))
    # Nav2 can finish up to 14 cm off the requested pose. Give endpoints
    # extra clearance so the next search can start even after that offset.
    goal_pad = pad + ceil(0.14 / res)
    blocked = _prefix(grid, lambda v: v != 0)
    unknown = _prefix(grid, lambda v: v < 0)
    safe = bytearray(w * h)
    frontier = set()
    steps = (-1, 1, -w, w)
    for y in range(1, h-1):
        for x in range(1, w-1):
            i = y*w + x
            if cells[i] != 0:
                continue
            if pad <= x < w-pad and pad <= y < h-pad and not blocked(x, y, pad):
                safe[i] = 1
            elif any(cells[i+d] < 0 for d in steps):
                frontier.add(i)

    start = sy*w + sx
    if not safe[start]:
        return None
    # Shortest four-connected travel on known, footprint-clear cells. This
    # excludes disconnected rooms even when their frontiers are nearby.
    distance = [-1] * (w*h)
    distance[start] = 0
    queue = deque([start])
    while queue:
        i = queue.popleft()
        for d in steps:
            j = i + d
            if safe[j] and distance[j] < 0:
                distance[j] = distance[i] + 1
                queue.append(j)

    # Look back from the unknown boundary for a safe observation pose. Keep
    # multiple options on long frontiers instead of aiming at a centroid in a wall.
    limit = goal_pad + ceil(0.30 / res)
    offsets = sorted((dx*dx + dy*dy, dx, dy)
                     for dx in range(-limit, limit+1) for dy in range(-limit, limit+1)
                     if goal_pad*goal_pad <= dx*dx + dy*dy <= limit*limit)
    candidates = {}
    for group in _clusters(frontier, w):
        if len(group) * res < min_frontier_size:
            continue
        for i in group:
            x, y = i % w, i // w
            gain = unknown(x, y, ceil(0.80 / res)) * res * res
            if gain < 0.10:
                continue
            for _, dx, dy in offsets:
                col, row = x + dx, y + dy
                if not (0 <= col < w and 0 <= row < h):
                    continue
                j = row*w + col
                if (distance[j] < 0 or not (goal_pad <= col < w-goal_pad
                                            and goal_pad <= row < h-goal_pad)
                        or blocked(col, row, goal_pad)):
                    continue
                # Reject approaches through a thin wall or across unknown gaps.
                n = max(abs(dx), abs(dy))
                if any(cells[(y + round(dy*k/n))*w + x + round(dx*k/n)] != 0
                       for k in range(1, n)):
                    continue
                wx, wy = grid.world(col, row)
                if hypot(wx-robot[0], wy-robot[1]) >= 0.30:
                    travel = distance[j] * res
                    score = gain / (1.0 + 0.35 * travel)
                    if j not in candidates or score > candidates[j].score:
                        candidates[j] = Target(wx, wy, travel, gain, score)
                break

    goals = []
    for goal in sorted(candidates.values(), key=lambda t: (-t.score, t.x, t.y)):
        if all(hypot(goal.x - g.x, goal.y - g.y) >= 0.45 for g in goals):
            goals.append(goal)
    return goals
