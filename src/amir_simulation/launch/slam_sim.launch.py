"""Launch simulated AMIR with online mapping and an optional RViz display."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('amir_simulation'))
    slam = Path(get_package_share_directory('slam_toolbox')) / 'launch' / 'online_async_launch.py'
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_rviz', default_value='true', choices=['true', 'false'],
            description='Show the occupancy grid, robot frame and live laser returns.',
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(share / 'launch' / 'simulation.launch.py')),
        ),
        # Use the Jazzy launcher's lifecycle transitions to configure and activate SLAM.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(slam)),
            launch_arguments={
                'slam_params_file': str(share / 'config' / 'slam_sim.yaml'),
                'use_sim_time': 'true',
                'autostart': 'true',
                'use_lifecycle_manager': 'false',
            }.items(),
        ),
        Node(
            package='rviz2', executable='rviz2', output='screen',
            condition=IfCondition(LaunchConfiguration('use_rviz')),
            arguments=['-d', str(share / 'rviz' / 'slam_sim.rviz')],
            parameters=[{'use_sim_time': True}],
        ),
    ])
