"""Start the AMIR hardware and optional joystick and navigation nodes."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def generate_launch_description():
    description = Path(get_package_share_directory('amir_description'))
    navigation = Path(get_package_share_directory('amir_navigation')) / 'launch'
    hardware = Path(get_package_share_directory('amir_hardware')) / 'config' / 'hardware.yaml'
    joystick = Path(get_package_share_directory('amir_teleop')) / 'config' / 'joystick.yaml'
    model = xacro.process_file(str(description / 'urdf' / 'amir_robot.urdf.xacro'))
    use_joy = LaunchConfiguration('use_joy')

    return LaunchDescription([
        DeclareLaunchArgument('use_joy', default_value='true'),
        DeclareLaunchArgument('use_slam', default_value='true'),
        DeclareLaunchArgument('use_nav2', default_value='false'),
        Node(
            package='robot_state_publisher', executable='robot_state_publisher',
            parameters=[{'robot_description': model.toxml()}],
        ),
        Node(
            package='rplidar_ros', executable='rplidar_composition',
            parameters=[{'serial_port': '/dev/ttyUSB0', 'frame_id': 'laser_frame'}],
        ),
        Node(
            package='amir_hardware', executable='motor_controller_node',
            parameters=[str(hardware)],
        ),
        Node(
            package='amir_hardware', executable='encoder_publisher_node',
            parameters=[str(hardware)],
        ),
        Node(package='joy', executable='joy_node', condition=IfCondition(use_joy)),
        Node(
            package='amir_teleop', executable='teleop_joystick_node',
            parameters=[str(joystick)], condition=IfCondition(use_joy),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(navigation / 'slam.launch.py')),
            condition=IfCondition(LaunchConfiguration('use_slam')),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(navigation / 'nav2.launch.py')),
            condition=IfCondition(LaunchConfiguration('use_nav2')),
        ),
    ])
