"""Offline checks for the return and save conditions."""

from math import pi
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from amir_exploration.frontiers import Grid
from amir_exploration.mission import StopCheck, at_home, save_map
from amir_exploration.saved_map import read_pgm


class ArrivalTest(unittest.TestCase):
    def test_home_requires_position_and_wrapped_heading(self):
        home = (2, -3, pi - 0.05)
        self.assertTrue(at_home(home, (2.12, -3.1, -pi + 0.05)))
        self.assertFalse(at_home(home, (2.21, -3, pi)))
        self.assertFalse(at_home(home, (2, -3, pi - 0.5)))

    def test_stop_requires_fresh_samples_after_arrival(self):
        check = StopCheck(10)
        for t in (8, 9, 9.75, 10, 10.25):
            check.update(t, 0, 0, 0)
        self.assertFalse(check.stopped(10.25))
        check.update(10.5, 0, 0, 0)
        self.assertTrue(check.stopped(10.5))
        self.assertFalse(check.stopped(11.25))
        check.update(11.25, 0, 0, 0)
        self.assertFalse(check.stopped(11.25))

    def test_rotation_or_strafing_resets_stop_timer(self):
        for motion in [(0, 0.10, 0), (0, 0, -0.15), (0.016, 0.016, 0)]:
            check = StopCheck(0)
            check.update(0, 0, 0, 0)
            check.update(0.25, *motion)
            check.update(0.5, 0, 0, 0)
            self.assertFalse(check.stopped(0.5))


class MapSaveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.grid = Grid(3, 2, 0.05, -2.2, 3.3, 0.1, [0, 25, 65, -1, 40, 100])

    def test_round_trip_and_preserve_previous_map(self):
        first = save_map(self.grid, self.root)
        second = save_map(self.grid, self.root)
        self.assertNotEqual(first, second)
        for yaml in (first, second):
            self.assertIn('image: map.pgm', yaml.read_text())
            self.assertIn('origin: [-2.2, 3.3, 0.1]', yaml.read_text())
            grid = read_pgm(yaml.with_suffix('.pgm'), [-2.2, 3.3, 0.1], 0.05)
            self.assertEqual(grid.cells, [0, 0, 100, -1, -1, 100])

    def test_nav2_thresholds_preserve_unknown_pixels(self):
        path = save_map(self.grid, self.root)
        meta = dict(line.split(': ', 1) for line in path.read_text().splitlines())
        free, occupied = float(meta['free_thresh']), float(meta['occupied_thresh'])
        pixels = path.with_suffix('.pgm').read_bytes().split(b'\n', 3)[-1]
        probabilities = [1 - px/255 for px in pixels]
        self.assertEqual([0 if p < free else 100 if p > occupied else -1
                          for p in probabilities], [-1, -1, 100, 0, 0, 100])

    def test_failed_write_does_not_publish_partial_pair(self):
        with patch.object(Path, 'write_text', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                save_map(self.grid, self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_empty_or_invalid_map_is_not_saved(self):
        for cells in ([-1, -1], [0], [0, 101]):
            with self.assertRaises(ValueError):
                save_map(Grid(2, 1, 0.05, 0, 0, 0, cells), self.root)
        self.assertEqual(list(self.root.iterdir()), [])
