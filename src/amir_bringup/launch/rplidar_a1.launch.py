"""Bench-test the RPLIDAR A1 without starting the robot base."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    view = PathJoinSubstitution([
        FindPackageShare('amir_description'), 'rviz', 'view_config.rviz',
    ])
    return LaunchDescription([
        DeclareLaunchArgument(
            'serial_port', default_value='/dev/ttyUSB0',
            description='USB serial device on the Ubuntu host or guest.',
        ),
        DeclareLaunchArgument(
            'serial_baudrate', default_value='115200',
            description='Serial baud rate for the A1.',
        ),
        DeclareLaunchArgument(
            'use_rviz', default_value='false', choices=['true', 'false'],
            description='Open the AMIR scan view on a graphical desktop.',
        ),
        Node(
            package='rplidar_ros', executable='rplidar_composition', output='screen',
            parameters=[{
                'serial_port': ParameterValue(LaunchConfiguration('serial_port'), value_type=str),
                'serial_baudrate': ParameterValue(
                    LaunchConfiguration('serial_baudrate'), value_type=int,
                ),
                'frame_id': 'laser_frame',
                'topic_name': '/scan',
                'angle_compensate': True,
            }],
        ),
        Node(
            package='rviz2', executable='rviz2', output='screen',
            condition=IfCondition(LaunchConfiguration('use_rviz')),
            arguments=['-d', view],
        ),
    ])
