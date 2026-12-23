"""Coverage scoring tests independent of ROS and Gazebo."""

from pathlib import Path
import tempfile
import unittest

from amir_exploration.frontiers import Grid
from amir_exploration.saved_map import read_pgm
from measure_course import connected_free, reference_course, score


class MapTest(unittest.TestCase):
    def test_trinary_image_has_top_row_first(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'test.pgm'
            image.write_bytes(b'P5\n# test\n2 2\n255\n' + bytes([205, 0, 254, 0]))
            grid = read_pgm(image, [-1, -1, 0], 0.05)
            self.assertEqual(grid.cells, [0, 100, -1, 100])
            image.write_bytes(image.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                read_pgm(image, [-1, -1, 0], 0.05)

    def test_no_row_wrap_or_diagonal_connections(self):
        grid = Grid(3, 2, 1, -2.5, -0.5, 0, [100, 100, 0, 0, 0, -1])
        self.assertEqual(connected_free(grid), {2})

    def test_cropped_map_missing_space_is_unknown(self):
        result = score(Grid(2, 2, 0.05, -0.05, -0.05, 0, [0] * 4))
        self.assertEqual(result['free'], 4)
        self.assertEqual(result['unknown'], result['floor_cells'] - 4)
        self.assertEqual(result['boundary_match_percent'], 0)

    def test_reference_map_and_exterior(self):
        grid, solid, floor = reference_course()
        for i in floor:
            grid.cells[i] = 0
        for i in solid:
            grid.cells[i] = 100
        grid.cells[0] = 0
        result = score(grid)
        self.assertEqual(result['connected_free_percent'], 100)
        self.assertEqual(result['boundary_match_percent'], 100)
        self.assertEqual(result['exterior_free_pixels'], 1)
        self.assertEqual(result['connected_exterior_pixels'], 0)
        grid.cells[:] = [0] * len(grid.cells)
        result = score(grid)
        self.assertGreater(result['connected_exterior_pixels'], 0)
        self.assertEqual(result['boundary_match_percent'], 0)
