"""Run a separate Gazebo model without bringing up the hardware nodes."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    gazebo = Path(get_package_share_directory('ros_gz_sim')) / 'launch' / 'gz_sim.launch.py'
    world = Path(get_package_share_directory('amir_simulation')) / 'worlds' / 'planar.sdf'
    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(gazebo)),
            launch_arguments={'gz_args': f'-r "{world}"'}.items(),
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=['/sim/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist'],
            output='screen',
        ),
    ])
