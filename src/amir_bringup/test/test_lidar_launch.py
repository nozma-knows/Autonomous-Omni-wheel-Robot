"""Inspect the A1 launch plan without ROS, a display, or a serial device."""

from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SRC = Path(__file__).resolve().parents[2]
LAUNCH = SRC / 'amir_bringup' / 'launch' / 'rplidar_a1.launch.py'


def launch_plan(**overrides):
    """Capture node arguments with small stand-ins for the ROS launch constructors."""
    config = overrides.copy()

    def declare(name, default_value, **kwargs):
        config.setdefault(name, default_value)

    modules = {
        'launch': SimpleNamespace(LaunchDescription=list),
        'launch.actions': SimpleNamespace(DeclareLaunchArgument=declare),
        'launch.conditions': SimpleNamespace(IfCondition=lambda value: value == 'true'),
        'launch.substitutions': SimpleNamespace(
            LaunchConfiguration=config.__getitem__,
            PathJoinSubstitution=lambda parts: Path(*parts),
        ),
        'launch_ros.actions': SimpleNamespace(Node=dict),
        'launch_ros.parameter_descriptions': SimpleNamespace(
            ParameterValue=lambda value, value_type: value_type(value),
        ),
        'launch_ros.substitutions': SimpleNamespace(FindPackageShare=lambda name: SRC / name),
    }
    with patch.dict(sys.modules, modules):
        actions = runpy.run_path(str(LAUNCH))['generate_launch_description']()
    return [action for action in actions if action is not None and action.get('condition', True)]


class LidarLaunchTest(unittest.TestCase):
    def test_driver_only_by_default(self):
        driver, = launch_plan()
        self.assertEqual((driver['package'], driver['executable']),
                         ('rplidar_ros', 'rplidar_composition'))
        params, = driver['parameters']
        self.assertEqual(params['serial_port'], '/dev/ttyUSB0')
        self.assertEqual(params['serial_baudrate'], 115200)
        self.assertEqual(params['frame_id'], 'laser_frame')
        self.assertEqual(params['topic_name'], '/scan')

    def test_serial_overrides(self):
        driver, = launch_plan(serial_port='/dev/ttyUSB2', serial_baudrate='57600')
        params, = driver['parameters']
        self.assertEqual(params['serial_port'], '/dev/ttyUSB2')
        self.assertEqual(params['serial_baudrate'], 57600)
        self.assertIsInstance(params['serial_baudrate'], int)

    def test_rviz_adds_only_the_existing_view(self):
        driver, viewer = launch_plan(use_rviz='true')
        self.assertEqual([driver], launch_plan())
        self.assertEqual((viewer['package'], viewer['executable']), ('rviz2', 'rviz2'))
        view = SRC / 'amir_description' / 'rviz' / 'view_config.rviz'
        self.assertEqual(viewer['arguments'], ['-d', view])
        self.assertIn('Fixed Frame: laser_frame', view.read_text())
        self.assertIn('Value: /scan', view.read_text())
