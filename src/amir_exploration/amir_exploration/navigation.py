"""Nav2 servers shared by live SLAM and saved-map Gazebo launches."""

from launch_ros.actions import Node, ROSTimer


def navigation_nodes(share, *, localize=False):
    # Both ordinary motion and recovery pass through the velocity smoother.
    velocity = [('cmd_vel', '/sim/nav_cmd_vel')]
    servers = [
        ('nav2_controller', 'controller_server', velocity),
        ('nav2_planner', 'planner_server', []),
        ('nav2_behaviors', 'behavior_server', velocity),
        ('nav2_velocity_smoother', 'velocity_smoother',
         velocity + [('cmd_vel_smoothed', '/sim/cmd_vel')]),
        ('nav2_bt_navigator', 'bt_navigator', []),
    ]
    names = [s[1] for s in servers]
    if localize:
        names = ['map_server', 'amcl', *names]
    manager = Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
                   name='lifecycle_manager_navigation', output='screen',
                   parameters=[{'autostart': True, 'node_names': names}])
    # Give Gazebo time to start publishing /clock and odometry before
    # configuring AMCL. Activate localization before the global costmap.
    if localize:
        manager = ROSTimer(period=1.0, actions=[manager])
    return [
        *[Node(package=package, executable=name, name=name, output='screen',
               parameters=[str(share / 'config' / 'nav2.yaml')], remappings=remaps)
          for package, name, remaps in servers],
        manager,
    ]
