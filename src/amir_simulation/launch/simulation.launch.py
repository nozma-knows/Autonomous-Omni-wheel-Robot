"""Run the AMIR obstacle course and expose only simulated inputs and outputs."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import IfElseSubstitution, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('amir_simulation'))
    gazebo = Path(get_package_share_directory('ros_gz_sim')) / 'launch' / 'gz_sim.launch.py'
    world = share / 'worlds' / 'obstacle_course.sdf'
    server = IfElseSubstitution(LaunchConfiguration('headless'), '-s ', '')
    return LaunchDescription([
        DeclareLaunchArgument(
            'headless', default_value='false', choices=['true', 'false'],
            description='Run the Gazebo server without its GUI. LiDAR still needs rendering.',
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(gazebo)),
            launch_arguments={
                'gz_args': [server, f'-r "{world}"'],
                'on_exit_shutdown': 'true',
            }.items(),
        ),
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', output='screen',
            parameters=[{'config_file': str(share / 'config' / 'bridge.yaml')}],
        ),
        Node(
            package='tf2_ros', executable='static_transform_publisher',
            arguments=['--z', '0.12', '--frame-id', 'base_link',
                       '--child-frame-id', 'laser_frame'],
            parameters=[{'use_sim_time': True}],
        ),
    ])
