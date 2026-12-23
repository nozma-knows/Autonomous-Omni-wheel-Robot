"""Exercise saved-map localization, an east-room goal and an RViz-style goal home."""

import math
import os
from pathlib import Path
import subprocess
import time

from action_msgs.msg import GoalStatus, GoalStatusArray
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid, Odometry, Path as NavPath
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener

from amir_exploration.mission import at_home
from amir_exploration.saved_map import DESTINATIONS, localization_map
from smoke_exploration import planar, stationary, stop_simulation


def check(node, launch, expected):
    transient = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    maps, estimates, odom, plans = [], [], [], []
    successes = set()
    failures = []
    tf = Buffer()
    listener = TransformListener(tf, node)

    def on_status(msg):
        for state in msg.status_list:
            if state.status == GoalStatus.STATUS_SUCCEEDED:
                successes.add(bytes(state.goal_info.goal_id.uuid))
            if state.status in (GoalStatus.STATUS_ABORTED, GoalStatus.STATUS_CANCELED):
                failures.append(state.status)

    node.create_subscription(OccupancyGrid, '/map', maps.append, transient)
    node.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', estimates.append, transient)
    node.create_subscription(Odometry, '/odom', odom.append, 5)
    node.create_subscription(NavPath, '/plan', lambda msg: plans.append(len(msg.poses)), 5)
    node.create_subscription(GoalStatusArray, '/navigate_to_pose/_action/status', on_status, transient)
    goal_pub = node.create_publisher(PoseStamped, '/goal_pose', 10)

    def wait(label, ready, timeout=90):
        end = time.monotonic() + timeout
        while not ready():
            if failures or launch.poll() is not None or time.monotonic() > end:
                raise RuntimeError(f'{label} failed. Nav2 failures {failures}, '
                                   f'{len(estimates)} AMCL estimates, {len(plans)} plans')
            rclpy.spin_once(node, timeout_sec=0.1)
        print(f'Passed: {label}', flush=True)

    wait('saved map and AMCL transform',
         lambda: maps and estimates and odom and tf.can_transform('map', 'base_link', Time()))
    assert maps[0].header.frame_id == estimates[0].header.frame_id == 'map'
    assert list(maps[0].data) == expected.cells
    assert (maps[0].info.width, maps[0].info.height) == (expected.width, expected.height)
    assert math.isclose(maps[0].info.resolution, expected.resolution, rel_tol=1e-6)
    assert math.dist(planar(maps[0].info.origin), (expected.x, expected.y, expected.yaw)) < 1e-4
    assert not node.get_publishers_info_by_topic('/cmd_vel')
    assert {p.node_name for p in node.get_publishers_info_by_topic('/map')} == {'map_server'}
    assert not {'slam_toolbox', 'frontier_explorer'} & set(node.get_node_names())

    for count, name in enumerate(('east', 'home'), 1):
        target = DESTINATIONS[name]
        if name == 'home':
            wait('RViz goal subscriber', lambda: goal_pub.get_subscription_count() > 0, 10)
            goal = PoseStamped()
            goal.header.frame_id = 'map'
            goal.header.stamp = odom[-1].header.stamp
            goal.pose.orientation.w = 1.0
            goal_pub.publish(goal)
        wait(f'Nav2 success at {name}', lambda: len(successes) == count, 150)
        odom.clear()
        wait(f'stopped at {name}', lambda: stationary(odom), 15)
        # A cached transform from the start of the drive is insufficient.
        stamp = odom[-1].header.stamp
        wait(f'fresh localization at {name}',
             lambda: tf.can_transform('map', 'base_link', Time.from_msg(stamp)), 10)
        transform = tf.lookup_transform('map', 'base_link', Time.from_msg(stamp)).transform
        q = transform.rotation
        estimate = (transform.translation.x, transform.translation.y, 2*math.atan2(q.z, q.w))
        actual = planar(odom[-1].pose.pose)
        print(f'{name}: map pose {estimate}, Gazebo odometry {actual}', flush=True)
        assert at_home(target, estimate) and math.dist(target[:2], actual[:2]) < 0.30
        assert math.dist(estimate[:2], actual[:2]) < 0.20
        assert any(plans)
        plans.clear()
    assert len(estimates) > 1 and len(maps) == 1
    print('Passed: AMCL updated while the saved map stayed unchanged', flush=True)


def main():
    os.environ.update(ROS_DOMAIN_ID='89', ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',
                      GZ_PARTITION=f'amir_navigation_test_{os.getpid()}')
    share = Path(get_package_share_directory('amir_exploration'))
    path = share / 'maps' / 'course' / 'map.yaml'
    image = path.with_suffix('.pgm')
    before = path.read_bytes(), image.read_bytes()
    expected = localization_map(path)
    rclpy.init()
    node = rclpy.create_node('check_navigation')
    launch = subprocess.Popen([
        'ros2', 'launch', 'amir_exploration', 'saved_map_navigation.launch.py',
        'headless:=true', 'use_rviz:=false', 'destination:=east',
    ], start_new_session=True)
    try:
        check(node, launch, expected)
    finally:
        stop_simulation(launch)
        node.destroy_node()
        rclpy.try_shutdown()
    assert not launch.returncode, f'Launch exited with status {launch.returncode}'
    assert before == (path.read_bytes(), image.read_bytes())


if __name__ == '__main__':
    main()
