"""Run an isolated Jazzy/Gazebo mapping check. Requires a display or xvfb-run."""

from math import isfinite
import os
import signal
import subprocess
import time

from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid, Odometry
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener


def check_mapping(node, launch):
    received = {}
    transforms = Buffer()
    listener = TransformListener(transforms, node)
    commands = node.create_publisher(Twist, '/sim/cmd_vel', 1)
    map_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    for topic, msg_type, qos in [
        ('/scan', LaserScan, qos_profile_sensor_data),
        ('/clock', Clock, qos_profile_sensor_data),
        ('/odom', Odometry, 5),
        ('/map', OccupancyGrid, map_qos),
    ]:
        node.create_subscription(msg_type, topic,
                                 lambda msg, key=topic: received.update({key: msg}), qos)

    def wait_for(description, condition, timeout=45, command=None):
        deadline = time.monotonic() + timeout
        next_publish = 0.0
        while not condition():
            if launch.poll() is not None:
                raise RuntimeError('Simulation launch exited early')
            if time.monotonic() > deadline:
                raise TimeoutError(f'Waiting for {description}. Received {sorted(received)}')
            if command is not None and time.monotonic() >= next_publish:
                commands.publish(command)
                next_publish = time.monotonic() + 0.1
            rclpy.spin_once(node, timeout_sec=0.05)
        print(f'Passed: {description}', flush=True)

    wait_for('clock, odometry and scan', lambda: {'/clock', '/odom', '/scan'} <= received.keys())
    scan = received['/scan']
    assert scan.header.frame_id == 'laser_frame' and len(scan.ranges) == 720
    assert sum(isfinite(r) and 0.15 <= r <= 12 for r in scan.ranges) > 600
    assert received['/odom'].header.frame_id == 'odom'
    assert received['/odom'].child_frame_id == 'base_link'
    wait_for('map to laser transform',
             lambda: transforms.can_transform('map', 'laser_frame', Time()))
    first_stamp = scan.header.stamp
    try:
        forward = Twist()
        forward.linear.x = 0.3
        wait_for('forward travel', lambda: received['/odom'].pose.pose.position.x >= 0.8,
                 command=forward)
        left = Twist()
        left.linear.y = 0.25
        wait_for('sideways travel', lambda: received['/odom'].pose.pose.position.y >= 0.5,
                 command=left)
    finally:
        commands.publish(Twist())
    wait_for('new scans and mapped free and occupied cells', lambda: (
        received['/scan'].header.stamp != first_stamp and '/map' in received
        and received['/map'].header.frame_id == 'map'
        and 0 in received['/map'].data and 100 in received['/map'].data))
    listener.unregister()


def main():
    # Keep both middleware networks separate from an interactive run.
    os.environ.update(ROS_DOMAIN_ID='84', ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',
                      GZ_PARTITION=f'amir_test_{os.getpid()}')
    rclpy.init()
    node = rclpy.create_node('amir_simulation_check')
    launch = subprocess.Popen([
        'ros2', 'launch', 'amir_simulation', 'slam_sim.launch.py',
        'headless:=true', 'use_rviz:=false',
    ], start_new_session=True)
    try:
        check_mapping(node, launch)
    finally:
        if launch.poll() is None:
            launch.send_signal(signal.SIGINT)
            try:
                launch.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(launch.pid, signal.SIGKILL)
                launch.wait()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
