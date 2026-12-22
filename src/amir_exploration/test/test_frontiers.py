"""Offline planning tests using map coordinates in meters."""

import math
import unittest

from amir_exploration.frontiers import Grid, viewpoints


def room(width=60, height=40):
    # Free on the left, unknown on the right.
    return Grid(width, height, 0.1, -1.0, -2.0, 0.0,
                [0 if x < width//2 else -1 for y in range(height) for x in range(width)])


class FrontierTest(unittest.TestCase):
    def test_goal_is_known_and_has_clearance(self):
        grid = room()
        goals = viewpoints(grid, (0, 0))
        self.assertTrue(goals)
        best = goals[0]
        self.assertAlmostEqual(best.x, 1.65)
        self.assertLess(abs(best.y), 0.2)
        self.assertGreater(best.gain, 0.5)
        for goal in goals:
            x, y = grid.cell(goal.x, goal.y)
            self.assertTrue(all(grid.cells[j*grid.width+i] == 0
                                for j in range(y-3, y+4) for i in range(x-3, x+4)))

    def test_wall_and_narrow_gap_block_the_frontier(self):
        grid = room()
        for y in range(grid.height):
            grid.cells[y*grid.width+19] = 100
        self.assertEqual(viewpoints(grid, (0, 0)), [])
        for y in range(18, 22):
            grid.cells[y*grid.width+19] = 0
        self.assertEqual(viewpoints(grid, (0, 0)), [])
        for y in range(14, 26):
            grid.cells[y*grid.width+19] = 0
        self.assertTrue(viewpoints(grid, (0, 0)))

    def test_single_unknown_cell_and_complete_map(self):
        grid = room()
        grid.cells[:] = [0] * len(grid.cells)
        self.assertEqual(viewpoints(grid, (0, 0)), [])
        grid.cells[20*grid.width+30] = -1
        self.assertEqual(viewpoints(grid, (0, 0)), [])

    def test_invalid_pose_is_not_completion(self):
        grid = room()
        self.assertIsNone(viewpoints(grid, (-1.01, 0)))
        self.assertIsNone(viewpoints(grid, (3, 0)))
        grid.cells[20*grid.width+10] = 100
        self.assertIsNone(viewpoints(grid, (0, 0)))

    def test_rotated_map_and_offset(self):
        base = room()
        grid = Grid(60, 40, 0.1, 10, -4, math.pi/2, base.cells)
        self.assertEqual(grid.cell(*grid.world(25, 13)), (25, 13))
        goal = viewpoints(grid, grid.world(10, 20))[0]
        self.assertAlmostEqual(goal.y, -1.35)
        self.assertLess(abs(goal.x - 8), 0.2)
