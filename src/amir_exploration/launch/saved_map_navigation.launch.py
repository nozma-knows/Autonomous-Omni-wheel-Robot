"""Drive in the simulated course using an existing map and AMCL, without SLAM."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetParameter, SetUseSimTime
from launch_ros.parameter_descriptions import ParameterValue

from amir_exploration.navigation import navigation_nodes
from amir_exploration.saved_map import DESTINATIONS, goal_is_clear, localization_map


def start(context, share):
    # Catch missing images and incompatible maps before starting any processes.
    path = Path(LaunchConfiguration('map').perform(context)).expanduser().resolve()
    grid = localization_map(path)
    destination = LaunchConfiguration('destination').perform(context)
    if destination != 'manual' and not goal_is_clear(grid, DESTINATIONS[destination]):
        raise ValueError(f'No known free clearance at {destination} on {path}')
    sim = Path(get_package_share_directory('amir_simulation'))
    nodes = [
        SetUseSimTime(True),
        SetParameter(name='use_sim_time', value=True),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(sim / 'launch' / 'simulation.launch.py'))),
        Node(package='nav2_map_server', executable='map_server', name='map_server',
             output='screen', parameters=[{'yaml_filename': str(path)}]),
        Node(package='nav2_amcl', executable='amcl', name='amcl', output='screen',
             parameters=[str(share / 'config' / 'amcl.yaml'), {
                 'set_initial_pose': ParameterValue(LaunchConfiguration('set_initial_pose'),
                                                    value_type=bool),
                 **{f'initial_pose.{axis}': ParameterValue(
                     LaunchConfiguration(f'initial_{axis}'), value_type=float)
                     for axis in ('x', 'y', 'yaw')},
             }]),
        *navigation_nodes(share, localize=True),
        Node(package='rviz2', executable='rviz2', output='screen',
             condition=IfCondition(LaunchConfiguration('use_rviz')),
             arguments=['-d', str(share / 'rviz' / 'navigation.rviz')]),
    ]
    if destination != 'manual':
        nodes.append(Node(package='amir_exploration', executable='course_destination',
                          output='screen', parameters=[{'destination': destination}]))
    return nodes


def generate_launch_description():
    share = Path(get_package_share_directory('amir_exploration'))
    return LaunchDescription([
        DeclareLaunchArgument('map', default_value=str(share / 'maps' / 'course' / 'map.yaml'),
                              description='Phase 5 trinary map YAML with its companion PGM.'),
        DeclareLaunchArgument('destination', default_value='manual', choices=['manual', *DESTINATIONS],
                              description='Wait for RViz goals or send a named course goal once.'),
        DeclareLaunchArgument('headless', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('use_rviz', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('set_initial_pose', default_value='true', choices=['true', 'false'],
                              description='Disable to initialize AMCL with 2D Pose Estimate in RViz.'),
        *[DeclareLaunchArgument(f'initial_{axis}', default_value='0.0',
                                description='AMCL spawn estimate in map coordinates (m, m, rad).')
          for axis in ('x', 'y', 'yaw')],
        OpaqueFunction(function=start, args=[share]),
    ])
