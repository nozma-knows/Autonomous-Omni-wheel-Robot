"""Map from scratch in Gazebo with Nav2 and optional autonomous goal selection."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetParameter
from launch_ros.parameter_descriptions import ParameterValue

from amir_exploration.navigation import navigation_nodes


def generate_launch_description():
    share = Path(get_package_share_directory('amir_exploration'))
    sim = Path(get_package_share_directory('amir_simulation'))
    return LaunchDescription([
        DeclareLaunchArgument('explore', default_value='true', choices=['true', 'false'],
                              description='Choose goals autonomously. Disable for RViz goals.'),
        DeclareLaunchArgument('finish_mission', default_value='true', choices=['true', 'false'],
                              description='Return home and save the map after exploration.'),
        DeclareLaunchArgument('map_directory', default_value=str(Path.cwd() / 'maps'),
                              description='Parent directory for unique map snapshots.'),
        DeclareLaunchArgument('use_rviz', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('headless', default_value='false', choices=['true', 'false'],
                              description='Hide the Gazebo GUI. Laser rendering is still required.'),
        SetParameter(name='use_sim_time', value=True),
        GroupAction(actions=[
            # Karto requires more passes than this threshold. A single scan
            # must reveal free space before the robot can plan its first move.
            SetParameter(name='min_pass_through', value=0),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(str(sim / 'launch' / 'slam_sim.launch.py')),
                launch_arguments={'use_rviz': 'false'}.items(),
            ),
        ]),
        *navigation_nodes(share),
        Node(package='amir_exploration', executable='frontier_explorer',
             condition=IfCondition(LaunchConfiguration('explore')), output='screen',
             parameters=[str(share / 'config' / 'exploration.yaml'), {
                 'finish_mission': ParameterValue(LaunchConfiguration('finish_mission'), value_type=bool),
                 'map_directory': ParameterValue(LaunchConfiguration('map_directory'), value_type=str),
             }]),
        Node(package='rviz2', executable='rviz2', output='screen',
             condition=IfCondition(LaunchConfiguration('use_rviz')),
             arguments=['-d', str(share / 'rviz' / 'exploration.rviz')]),
    ])
