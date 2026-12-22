"""Exercise frontier selection with ideal scans and instantaneous goal placement.

Only the scan generator and assertions see the world geometry. This test does
not exercise SLAM, pose estimation, motion control or collision avoidance.
"""

import math
import unittest

from amir_exploration.frontiers import viewpoints
from measure_course import reference_course


def observe(grid, solid, position):
    for beam in range(720):
        angle = beam * math.tau / 720
        dx, dy = 0.02 * math.cos(angle), 0.02 * math.sin(angle)
        x, y = position
        for _ in range(600):
            col, row = grid.cell(x, y)
            if not (0 <= col < grid.width and 0 <= row < grid.height):
                break
            index = row * grid.width + col
            if index in solid:
                grid.cells[index] = 100
                break
            grid.cells[index] = 0
            x += dx
            y += dy


class CourseTest(unittest.TestCase):
    def test_reveal_both_rooms_starting_from_an_unknown_grid(self):
        grid, solid, floor = reference_course()
        position = (0, 0)
        observe(grid, solid, position)
        self.assertLess(grid.cells.count(0), 0.5 * len(floor))
        visited = []
        for _ in range(30):
            goals = viewpoints(grid, position)
            self.assertIsNotNone(goals)
            target = next((g for g in goals if all(
                math.hypot(g.x-x, g.y-y) >= 0.45 for x, y in visited)), None)
            if target is None:
                break
            position = (target.x, target.y)
            visited.append(position)
            observe(grid, solid, position)
        else:
            self.fail('Goal selection did not terminate')
        self.assertTrue(any(x < -1.7 for x, y in visited))
        self.assertTrue(any(x > 1.7 for x, y in visited))
        self.assertGreater(sum(grid.cells[i] == 0 for i in floor) / len(floor), 0.95)
