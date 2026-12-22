"""Offline checks for the simulated sensor, obstacle geometry and first driving loop."""

import math
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET


SHARE = Path(__file__).resolve().parents[1]
WORLD = ET.parse(SHARE / 'worlds' / 'obstacle_course.sdf').find('world')
ROBOT = WORLD.find("model[@name='amir']")
COURSE = WORLD.find("model[@name='course']")
LASER = ROBOT.find("link/sensor[@name='a1']")


def numbers(element, path):
    return [float(v) for v in element.findtext(path).split()]


class SimulationTest(unittest.TestCase):
    def test_laser(self):
        self.assertEqual(LASER.get('type'), 'gpu_lidar')
        self.assertEqual(LASER.findtext('gz_frame_id'), 'laser_frame')
        self.assertEqual(LASER.findtext('topic'), '/sim/scan')
        self.assertEqual(float(LASER.findtext('update_rate')), 5.5)
        horizontal = LASER.find('lidar/scan/horizontal')
        count = int(horizontal.findtext('samples'))
        self.assertEqual(count, 720)
        span = float(horizontal.findtext('max_angle')) - float(horizontal.findtext('min_angle'))
        self.assertAlmostEqual(span / (count - 1), math.tau / count)
        self.assertEqual(float(LASER.findtext('lidar/range/min')), 0.15)
        self.assertEqual(float(LASER.findtext('lidar/range/max')), 12.0)

    def test_motion_and_odometry(self):
        motion = ROBOT.find("plugin[@name='gz::sim::systems::VelocityControl']")
        self.assertEqual(motion.findtext('topic'), '/sim/cmd_vel')
        odom = ROBOT.find("plugin[@name='gz::sim::systems::OdometryPublisher']")
        self.assertEqual(odom.findtext('odom_frame'), 'odom')
        self.assertEqual(odom.findtext('robot_base_frame'), 'base_link')
        self.assertEqual(odom.findtext('odom_topic'), '/sim/odom')
        self.assertEqual(odom.findtext('tf_topic'), '/sim/tf')

    def test_lidar_sees_collision_geometry(self):
        height = numbers(ROBOT, 'pose')[2] + numbers(LASER, 'pose')[2]
        for obstacle in COURSE.findall('link'):
            if obstacle.get('name') == 'floor':
                continue
            with self.subTest(link=obstacle.get('name')):
                visual = obstacle.find('visual/geometry')
                solid = obstacle.find('collision/geometry')
                self.assertEqual(ET.tostring(visual).strip(), ET.tostring(solid).strip())
                h = (numbers(solid, 'box/size')[2] if solid.find('box') is not None
                     else float(solid.findtext('cylinder/length')))
                self.assertLess(abs(numbers(obstacle, 'pose')[2] - height), h / 2)

    def test_first_loop_clearance(self):
        # Sweep a bounding circle along the four axis-aligned legs in the guide.
        corners = [(0, 0), (2.6, 0), (2.6, 4), (0, 4), (0, 0)]
        width, depth, _ = numbers(ROBOT, 'link/collision/geometry/box/size')
        radius = math.hypot(width, depth) / 2
        for obstacle in COURSE.findall('link'):
            if obstacle.get('name') == 'floor':
                continue
            x, y, _, _, _, yaw = numbers(obstacle, 'pose')
            self.assertEqual(yaw, 0)
            solid = obstacle.find('collision/geometry')
            if solid.find('box') is not None:
                w, d, _ = numbers(solid, 'box/size')
                rx, ry = w / 2, d / 2
            else:
                rx = ry = float(solid.findtext('cylinder/radius'))
            for (x1, y1), (x2, y2) in zip(corners, corners[1:]):
                dx = max(min(x1, x2) - x - rx, x - rx - max(x1, x2), 0)
                dy = max(min(y1, y2) - y - ry, y - ry - max(y1, y2), 0)
                self.assertGreater(math.hypot(dx, dy), radius + 0.1, obstacle.get('name'))
