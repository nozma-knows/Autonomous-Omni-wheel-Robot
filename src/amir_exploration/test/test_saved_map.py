"""Phase 6 saved-map preflight and course checks without a running ROS graph."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from amir_exploration.frontiers import Grid
from amir_exploration.mission import save_map
from amir_exploration.saved_map import DESTINATIONS, goal_is_clear, localization_map, read_pgm
from measure_course import connected_free, score


COURSE = Path(__file__).resolve().parents[1] / 'maps' / 'course' / 'map.yaml'


class DestinationTest(unittest.TestCase):
    def test_reject_unknown_obstacles_and_edge(self):
        grid = Grid(20, 20, 0.10, -1, -1, 0, [0] * 400)
        self.assertTrue(goal_is_clear(grid, DESTINATIONS['home']))
        self.assertFalse(goal_is_clear(grid, (-1, 0, 0)))
        self.assertFalse(goal_is_clear(grid, (2, 0, 0)))
        for value in (-1, 100):
            grid.cells[12*20 + 10] = value
            self.assertFalse(goal_is_clear(grid, DESTINATIONS['home']))

    def test_saved_course_is_connected_to_presets(self):
        # Phase 5 writes JSON-compatible origin arrays, also readable without PyYAML.
        import json
        meta = dict(line.split(': ', 1) for line in COURSE.read_text().splitlines())
        grid = read_pgm(COURSE.parent / meta['image'], json.loads(meta['origin']),
                        float(meta['resolution']))
        connected = connected_free(grid)
        for name, goal in DESTINATIONS.items():
            x, y = grid.cell(*goal[:2])
            self.assertTrue(goal_is_clear(grid, goal), name)
            self.assertIn(y * grid.width + x, connected, name)
        result = score(grid)
        self.assertGreaterEqual(result['connected_free_percent'], 95)
        self.assertGreaterEqual(result['boundary_match_percent'], 95)
        self.assertEqual(result['connected_exterior_pixels'], 0)


@unittest.skipUnless(find_spec('yaml'), 'Requires PyYAML from ROS 2 Jazzy')
class LoadTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.grid = Grid(2, 2, 0.05, -1.5, 2.0, 0.0, [-1, 0, 100, 0])
        self.path = save_map(self.grid, self.root)

    def test_phase5_round_trip(self):
        self.assertEqual(localization_map(self.path), self.grid)

    def test_missing_image_and_invalid_metadata(self):
        source = self.path.read_text()
        for value in (source.replace('map.pgm', 'absent.pgm'), 'not: [yaml',
                      source.replace('0.05', '-1'), source.replace('0.196', '0.25'),
                      source.replace('0.0]', '0.4]'), 'origin: []'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.path.write_text(value)
                localization_map(self.path)

    def test_no_landmarks(self):
        self.grid.cells[:] = [0] * 4
        with self.assertRaisesRegex(ValueError, 'landmarks'):
            localization_map(save_map(self.grid, self.root))

    def test_localization_configuration(self):
        import yaml
        root = COURSE.parents[2]
        config = yaml.safe_load((root / 'config' / 'amcl.yaml').read_text())['amcl']['ros__parameters']
        self.assertEqual(config['robot_model_type'], 'nav2_amcl::OmniMotionModel')
        self.assertEqual(config['scan_topic'], '/scan')
        self.assertEqual(config['base_frame_id'], 'base_link')
        self.assertTrue(config['tf_broadcast'])
        # Node-specific YAML would take precedence over launch overrides.
        self.assertNotIn('set_initial_pose', config)
        self.assertNotIn('initial_pose', config)
        view = yaml.safe_load((root / 'rviz' / 'navigation.rviz').read_text())['Visualization Manager']
        self.assertEqual(view['Global Options']['Fixed Frame'], 'map')
        tools = {item['Class']: item.get('Topic') for item in view['Tools']}
        self.assertEqual(tools['rviz_default_plugins/SetGoal']['Value'], '/goal_pose')
        self.assertEqual(tools['rviz_default_plugins/SetInitialPose']['Value'], '/initialpose')
