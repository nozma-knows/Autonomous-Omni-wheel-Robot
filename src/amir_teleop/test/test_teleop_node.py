"""Check the installed ROS message types and default node parameters."""

from unittest.mock import Mock

import pytest


def test_joystick_callback():
    rclpy = pytest.importorskip('rclpy')
    from geometry_msgs.msg import Twist
    from sensor_msgs.msg import Joy

    from amir_teleop.teleop_joystick_node import TeleopJoystickNode

    rclpy.init(args=[])
    node = TeleopJoystickNode()
    try:
        node.pub = Mock()
        node.cb(Joy(axes=[0.25, 1.0]))
        expected = Twist()
        expected.linear.x = 0.5
        expected.angular.z = 0.25
        node.pub.publish.assert_called_once_with(expected)
    finally:
        node.destroy_node()
        rclpy.shutdown()
