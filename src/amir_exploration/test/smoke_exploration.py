"""Jazzy integration test. Observe autonomous behavior without publishing any velocity."""

import math
import os
from pathlib import Path
import signal
import subprocess
from tempfile import TemporaryDirectory
import time

from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid, Odometry
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from std_srvs.srv import SetBool, Trigger

from amir_exploration.mission import at_home
from amir_exploration.saved_map import read_map


def planar(pose):
    q = pose.orientation
    return pose.position.x, pose.position.y, 2 * math.atan2(q.z, q.w)


def stationary(readings):
    return len(readings) >= 10 and all(
        math.hypot(o.twist.twist.linear.x, o.twist.twist.linear.y) < 0.02
        and abs(o.twist.twist.angular.z) < 0.03 for o in readings[-10:])


def check_exploration(node, launch, directory):
    transient = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    goals, statuses, readings, free_cells = [], [], [], []
    homes, saved = [], []
    node.create_subscription(PoseStamped, '/exploration/home', homes.append, transient)
    node.create_subscription(String, '/exploration/saved_map',
                             lambda msg: saved.append(Path(msg.data)), transient)
    home = node.create_client(Trigger, '/exploration/return_home')
    node.create_subscription(PoseStamped, '/exploration/goal', goals.append, transient)
    node.create_subscription(String, '/exploration/status',
                             lambda msg: statuses.append(msg.data), transient)
    node.create_subscription(OccupancyGrid, '/map',
                             lambda msg: free_cells.append(msg.data.count(0)), transient)
    node.create_subscription(Odometry, '/odom', readings.append, 5)
    switch = node.create_client(SetBool, '/exploration/set_enabled')

    def wait_for(label, condition, seconds):
        deadline = time.monotonic() + seconds
        while not condition():
            blocked = statuses and statuses[-1].startswith('blocked:')
            if blocked or launch.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError(f'{label} failed. Status {statuses[-4:]}, '
                                   f'{len(goals)} goals, free cells {free_cells[-4:]}')
            rclpy.spin_once(node, timeout_sec=0.1)
        print(f'Passed: {label}', flush=True)

    wait_for('live map and first autonomous goal',
             lambda: free_cells and goals and readings and homes, 90)
    assert goals[0].header.frame_id == 'map'
    assert not node.get_publishers_info_by_topic('/cmd_vel'), 'Unexpected drivetrain topic'
    assert homes[0].header.frame_id == 'map'
    initial = planar(readings[0].pose.pose)
    start = readings[0].pose.pose.position
    wait_for('successful navigation and a second target',
             lambda: 'goal reached' in statuses and len(goals) >= 2, 150)
    wait_for('new free cells', lambda: free_cells[-1] > free_cells[0] + 100, 15)
    assert any(math.hypot(o.pose.pose.position.x - start.x, o.pose.pose.position.y - start.y)
               > 0.25 for o in readings)
    wait_for('pause service', switch.service_is_ready, 10)
    paused = switch.call_async(SetBool.Request(data=False))
    wait_for('pause acknowledged', lambda: paused.done() and statuses[-1] == 'paused', 20)
    assert paused.result().success
    readings.clear()
    wait_for('simulated base stopped', lambda: stationary(readings), 15)
    assert not saved

    wait_for('return service', home.service_is_ready, 10)
    returning = home.call_async(Trigger.Request())
    wait_for('early return accepted', returning.done, 10)
    assert returning.result().success
    wait_for('returned home and saved a map',
             lambda: saved and statuses[-1].startswith('complete: home and stopped'), 150)
    assert len(homes) == 1 and goals[-1].pose == homes[0].pose
    readings.clear()
    wait_for('stationary after completion', lambda: stationary(readings), 15)
    # Gazebo supplies ideal odometry, independent of SLAM's map transform.
    assert at_home(initial, planar(readings[-1].pose.pose))
    assert len(saved) == 1 and saved == list(Path(directory).glob('*/map.yaml'))
    assert read_map(saved[0]).cells.count(0) > free_cells[0]
    print('Passed: home pose, stop and readable map', flush=True)


def stop_simulation(launch):
    # Gazebo runs behind a shell wrapper. Ask this test's private server to
    # exit so on_exit_shutdown stops ROS without orphaning the renderer.
    if launch.poll() is not None:
        return
    try:
        subprocess.run([
            'gz', 'service', '-s', '/server_control', '--reqtype', 'gz.msgs.ServerControl',
            '--reptype', 'gz.msgs.Boolean', '--timeout', '3000', '--req', 'stop: true',
        ], timeout=8, check=True)
        launch.wait(timeout=15)
    except (subprocess.SubprocessError, FileNotFoundError):
        if launch.poll() is None:
            os.killpg(launch.pid, signal.SIGINT)
            try:
                launch.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(launch.pid, signal.SIGKILL)
                launch.wait()


def main():
    os.environ.update(ROS_DOMAIN_ID='85', ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',
                      GZ_PARTITION=f'amir_exploration_test_{os.getpid()}')
    rclpy.init()
    node = rclpy.create_node('check_exploration')
    with TemporaryDirectory() as directory:
        run_simulation(node, directory)


def run_simulation(node, directory):
    launch = subprocess.Popen([
        'ros2', 'launch', 'amir_exploration', 'autonomous_exploration.launch.py',
        'headless:=true', 'use_rviz:=false', f'map_directory:={directory}',
    ], start_new_session=True)
    try:
        check_exploration(node, launch, directory)
    finally:
        stop_simulation(launch)
        node.destroy_node()
        rclpy.try_shutdown()
    if launch.returncode:
        raise RuntimeError(f'Simulation launch exited with status {launch.returncode}')


if __name__ == '__main__':
    main()
