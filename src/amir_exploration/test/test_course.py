"""Exercise frontier selection with ideal scans and instantaneous goal placement.

Only the scan generator and assertions see the world geometry. This test does
not exercise SLAM, pose estimation, motion control or collision avoidance.
"""

import math
from pathlib import Path
import unittest
from xml.etree import ElementTree

from amir_exploration.frontiers import Grid, viewpoints


COURSE = Path(__file__).resolve().parents[2] / 'amir_simulation/worlds/obstacle_course.sdf'


def obstacles(grid):
    world = ElementTree.parse(COURSE)
    solid = set()
    for link in world.findall(".//model[@name='course']/link"):
        if link.get('name') == 'floor':
            continue
        x, y, _, _, _, yaw = map(float, link.findtext('pose').split())
        if yaw:
            raise ValueError('The test expects axis-aligned obstacles')
        geometry = link.find('collision/geometry')
        box = geometry.findtext('box/size')
        if box:
            width, height, _ = map(float, box.split())
        else:
            radius = float(geometry.findtext('cylinder/radius'))
            width = height = 2 * radius
        left, bottom = grid.cell(x - width/2, y - height/2)
        right, top = grid.cell(x + width/2, y + height/2)
        for row in range(bottom, top + 1):
            for col in range(left, right + 1):
                px, py = grid.world(col, row)
                if box:
                    inside = abs(px-x) <= width/2 and abs(py-y) <= height/2
                else:
                    inside = math.hypot(px-x, py-y) <= radius
                if inside:
                    solid.add(row * grid.width + col)
    return solid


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
        # The outer walls bound a 10 m square. Include a margin for wall returns.
        grid = Grid(206, 206, 0.05, -5.15, -5.15, 0, [-1] * 206**2)
        solid = obstacles(grid)
        floor = {y * grid.width + x for y in range(3, 203) for x in range(3, 203)} - solid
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
