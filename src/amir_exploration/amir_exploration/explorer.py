"""Select one live-map frontier at a time and let Nav2 execute the goal."""

from math import atan2, hypot
from pathlib import Path

from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from lifecycle_msgs.msg import State
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid, Odometry
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time
from std_msgs.msg import String
from std_srvs.srv import SetBool, Trigger
from tf2_ros import Buffer, TransformException, TransformListener

from .frontiers import Grid, viewpoints
from .mission import StopCheck, at_home, save_map


def planar_pose(pose):
    return (pose.translation.x, pose.translation.y,
            2 * atan2(pose.rotation.z, pose.rotation.w))


class Explorer(Node):
    def __init__(self):
        super().__init__('frontier_explorer')
        self.clearance = self.declare_parameter('clearance', 0.30).value
        self.min_size = self.declare_parameter('min_frontier_size', 0.30).value
        self.timeout = self.declare_parameter('goal_timeout', 75.0).value
        self.max_failures = self.declare_parameter('max_failures', 5).value
        self.finish_mission = self.declare_parameter('finish_mission', True).value
        self.map_directory = self.declare_parameter('map_directory', str(Path.cwd() / 'maps')).value
        self.home = None
        self.phase = 'explore'
        self.stop_check = None
        if min(self.clearance, self.min_size, self.timeout, self.max_failures) <= 0:
            raise ValueError('Exploration parameters must be positive')

        transient = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.status_pub = self.create_publisher(String, '/exploration/status', transient)
        self.target_pub = self.create_publisher(PoseStamped, '/exploration/goal', transient)
        self.home_pub = self.create_publisher(PoseStamped, '/exploration/home', transient)
        self.map_pub = self.create_publisher(String, '/exploration/saved_map', transient)
        self.create_subscription(Odometry, '/odom', self.on_odom, 5)
        self.create_service(Trigger, '/exploration/return_home', self.request_home)
        self.create_subscription(OccupancyGrid, '/map', self.on_map, transient)
        self.create_service(SetBool, '/exploration/set_enabled', self.set_enabled)
        self.tf = Buffer()
        self.listener = TransformListener(self.tf, self)
        self.nav = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.lifecycle = self.create_client(GetState, '/bt_navigator/get_state')

        self.enabled = True
        self.active = False
        self.checking = False
        self.grid = None
        self.revision = 0
        self.processed = 0
        self.empty_maps = 0
        self.unsafe_maps = 0
        self.failures = 0
        self.visited = []
        self.failed = []
        self.target = None  # Includes requests still awaiting acceptance.
        self.goal_handle = None
        self.cancel_reason = None
        self.last_status = None
        self.report('waiting for live map')
        self.create_timer(0.5, self.tick)

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def report(self, text):
        if text != self.last_status:
            self.get_logger().info(text)
            self.status_pub.publish(String(data=text))
            self.last_status = text

    def on_map(self, msg):
        if msg.header.frame_id != 'map':
            self.get_logger().error('Ignoring occupancy grid outside the map frame', once=True)
            return
        info = msg.info
        origin = info.origin
        yaw = 2 * atan2(origin.orientation.z, origin.orientation.w)
        self.grid = Grid(info.width, info.height, info.resolution, origin.position.x,
                         origin.position.y, yaw, msg.data)
        self.revision += 1
        self.last_map = self.now()

    def on_odom(self, msg):
        if self.stop_check is not None:
            t = msg.twist.twist
            self.stop_check.update(Time.from_msg(msg.header.stamp).nanoseconds / 1e9,
                                   t.linear.x, t.linear.y, t.angular.z)

    def request_home(self, request, response):
        if self.home is None or self.phase != 'explore' or self.cancel_reason:
            response.message = 'Home unavailable, already returning, or a cancellation is pending'
            return response
        self.enabled = True
        self.phase = 'return'
        if self.target:
            self.cancel('return requested')
        else:
            self.report('return requested')
        response.success = True
        response.message = self.last_status
        return response

    def set_enabled(self, request, response):
        if request.data and self.cancel_reason:
            response.message = 'Wait for Nav2 to finish canceling the previous goal'
            return response
        if self.phase == 'done':
            response.message = 'Mission complete. Relaunch for a new map.'
            return response
        if request.data and not self.enabled:
            if self.phase == 'settle':
                self.begin_stop_check()
            self.visited.clear()
            self.failed.clear()
            self.empty_maps = self.unsafe_maps = self.failures = 0
            self.active = False
            self.report('resuming')
        self.enabled = request.data
        if not self.enabled:
            if self.target:
                self.cancel('paused')
            else:
                self.report('paused')
        response.success = True
        response.message = self.last_status
        return response

    def check_active(self, future):
        self.checking = False
        self.active = (not future.exception() and
                       future.result().current_state.id == State.PRIMARY_STATE_ACTIVE)

    def current_pose(self, now):
        try:
            pose = self.tf.lookup_transform('map', 'base_link', Time())
        except TransformException:
            return None
        if now - Time.from_msg(pose.header.stamp).nanoseconds / 1e9 > 2.0:
            return None
        return pose.transform

    def tick(self):
        if not self.enabled and not self.target:
            return
        now = self.now()
        if self.target:
            if self.cancel_reason:
                if now - self.cancel_at > 10.0:
                    self.enabled = False
                    self.report('blocked: cancellation unconfirmed, check Nav2 before restarting')
            elif now - self.sent_at > self.timeout:
                self.cancel('timeout')
            elif now - self.last_map > 6.0:
                self.cancel('map stale')
            elif self.current_pose(now) is None:
                self.cancel('transform unavailable')
            return
        if self.phase == 'settle':
            self.check_arrival(now)
            return
        if not self.grid or now - self.last_map > 6.0:
            self.report('waiting for live map')
            return
        if not self.active or not self.nav.server_is_ready():
            self.report('waiting for Nav2')
            if not self.checking and self.lifecycle.service_is_ready():
                self.checking = True
                self.lifecycle.call_async(GetState.Request()).add_done_callback(self.check_active)
            return
        if self.phase == 'explore' and self.processed == self.revision:
            return
        pose = self.current_pose(now)
        if pose is None:
            self.report('waiting for fresh map to base_link transform')
            return

        self.processed = self.revision
        robot = pose.translation
        if self.home is None:
            self.home = pose
            self.home_pub.publish(self.make_goal(robot, pose.rotation).pose)
        if self.phase == 'return':
            self.go_home()
            return
        options = viewpoints(self.grid, (robot.x, robot.y), self.clearance, self.min_size)
        if options is None:
            self.empty_maps = 0
            self.unsafe_maps += 1
            if self.unsafe_maps >= 5:
                self.enabled = False
                self.report('blocked: insufficient known clearance around robot')
            else:
                self.report('waiting for clear space around robot')
            return
        self.unsafe_maps = 0
        unvisited = [g for g in options if not nearby(g, self.visited, 0.45)]
        target = next((g for g in unvisited if not nearby(g, self.failed, 0.65)), None)
        if target is None:
            self.empty_maps += 1
            if self.empty_maps >= 3:
                if unvisited:
                    self.enabled = False
                    self.report('blocked: remaining targets failed')
                elif self.finish_mission:
                    self.phase = 'return'
                    self.go_home()
                else:
                    self.enabled = False
                    self.report('complete: no new reachable frontiers')
            else:
                self.report('checking for remaining frontiers')
            return

        self.empty_maps = 0
        # A 360-degree scanner and omni drive can retain heading while strafing.
        self.send(target, pose.rotation,
                  f'navigating to ({target.x:.2f}, {target.y:.2f}), '
                  f'path estimate {target.distance:.1f} m, unknown area {target.gain:.2f} m²')

    def go_home(self):
        p = self.home.translation
        self.send(p, self.home.rotation, f'returning home to ({p.x:.2f}, {p.y:.2f})')

    def make_goal(self, target, rotation):
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x = target.x
        goal.pose.pose.position.y = target.y
        goal.pose.pose.orientation = rotation
        return goal

    def send(self, target, rotation, status):
        self.target = target
        self.sent_at = self.now()
        goal = self.make_goal(target, rotation)
        self.report(status)
        self.target_pub.publish(goal.pose)
        self.nav.send_goal_async(goal).add_done_callback(self.accepted)

    def begin_stop_check(self):
        self.phase = 'settle'
        self.stop_check = StopCheck(self.now())
        self.processed = self.revision
        self.report('checking home pose, stationary odometry and updated map')

    def check_arrival(self, now):
        if now - self.stop_check.start > 15.0:
            self.enabled = False
            self.phase = 'return'
            self.stop_check = None
            self.report('blocked: could not confirm home pose, stop and fresh map')
            return
        if not self.stop_check.stopped(now) or self.processed == self.revision:
            return
        if now - self.last_map > 6.0 or self.last_map < self.stop_check.since:
            return
        pose = self.current_pose(now)
        if pose is None or not at_home(planar_pose(self.home), planar_pose(pose)):
            return
        self.enabled = False
        self.stop_check = None
        self.report('home and stopped, saving map')
        try:
            path = save_map(self.grid, self.map_directory)
        except (OSError, ValueError, RuntimeError) as exc:
            self.report(f'blocked: map save failed: {exc}')
            return
        self.phase = 'done'
        self.map_pub.publish(String(data=str(path)))
        self.report(f'complete: home and stopped, map saved to {path}')

    def accepted(self, future):
        if future.exception() or not future.result().accepted:
            self.active = False
            self.finish(False, 'goal rejected')
            return
        self.goal_handle = future.result()
        self.goal_handle.get_result_async().add_done_callback(self.result)
        if self.cancel_reason:  # Pause requested during the acceptance handshake.
            self.goal_handle.cancel_goal_async()

    def cancel(self, reason):
        if self.cancel_reason is None:
            self.cancel_at = self.now()
            self.cancel_reason = reason
            self.report(f'canceling: {reason}')
            if self.goal_handle:
                self.goal_handle.cancel_goal_async()

    def result(self, future):
        succeeded = not future.exception() and future.result().status == GoalStatus.STATUS_SUCCEEDED
        self.finish(succeeded, self.cancel_reason or 'navigation failed')

    def finish(self, succeeded, reason):
        if not self.enabled:
            self.report('paused')
        elif self.cancel_reason == 'return requested':
            # The frontier action is terminal. Only now may we issue a home goal.
            self.report('return requested')
        elif self.phase == 'return':
            if succeeded and not self.cancel_reason:
                self.begin_stop_check()
            else:
                self.enabled = False
                self.report(f'blocked: return home failed: {reason}')
        elif succeeded:
            self.visited.append(self.target)
            self.failures = 0
            self.report('goal reached')
        else:
            self.failed.append(self.target)
            self.failures += 1
            if self.failures >= self.max_failures:
                self.enabled = False
                self.report('blocked: consecutive navigation failures')
            else:
                self.report(reason)
        self.goal_handle = self.target = self.cancel_reason = None
        # Always replan from a map published after the previous action ended.
        self.processed = self.revision


def nearby(goal, others, radius):
    return any(hypot(goal.x - other.x, goal.y - other.y) < radius for other in others)


def main():
    rclpy.init()
    node = Explorer()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
