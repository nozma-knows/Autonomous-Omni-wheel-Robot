"""Send one optional course destination to Nav2 after AMCL is ready."""

from math import cos, sin
from time import monotonic

from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseWithCovarianceStamped
from lifecycle_msgs.msg import State
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener

from .saved_map import DESTINATIONS


def navigate(node):
    name = node.declare_parameter('destination', '').value
    if name not in DESTINATIONS:
        raise RuntimeError(f'Choose a destination from {list(DESTINATIONS)}')
    x, y, yaw = DESTINATIONS[name]
    client = ActionClient(node, NavigateToPose, '/navigate_to_pose')
    lifecycle = node.create_client(GetState, '/bt_navigator/get_state')
    buffer = Buffer()
    listener = TransformListener(buffer, node)
    localized = False

    def on_pose(msg):
        nonlocal localized
        localized = msg.header.frame_id == 'map'

    node.create_subscription(
        PoseWithCovarianceStamped, '/amcl_pose', on_pose,
        QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.get_logger().info(f'Waiting for AMCL and Nav2 before driving to {name}')
    deadline = monotonic() + 120
    next_check = 0.0
    while rclpy.ok() and monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.2)
        if not localized or monotonic() < next_check:
            continue
        if not (client.server_is_ready() and lifecycle.service_is_ready()
                and buffer.can_transform('map', 'base_link', Time())):
            continue
        next_check = monotonic() + 0.5
        transform = buffer.lookup_transform('map', 'base_link', Time())
        age = node.get_clock().now().nanoseconds - Time.from_msg(transform.header.stamp).nanoseconds
        if abs(age) > 2_000_000_000:
            continue
        state = lifecycle.call_async(GetState.Request())
        rclpy.spin_until_future_complete(node, state, timeout_sec=2.0)
        if state.done() and state.result().current_state.id == State.PRIMARY_STATE_ACTIVE:
            break
    else:
        raise RuntimeError('No goal sent. Check /amcl_pose, map → base_link and /bt_navigator.')

    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = 'map'
    goal.pose.header.stamp = node.get_clock().now().to_msg()
    goal.pose.pose.position.x, goal.pose.pose.position.y = x, y
    goal.pose.pose.orientation.z = sin(yaw / 2)
    goal.pose.pose.orientation.w = cos(yaw / 2)
    node.get_logger().info(f'Sending {name} to Nav2 at ({x}, {y})')
    future = client.send_goal_async(goal)
    rclpy.spin_until_future_complete(node, future)
    handle = future.result()
    if not handle.accepted:
        raise RuntimeError(f'Nav2 rejected {name}')
    result = handle.get_result_async()
    rclpy.spin_until_future_complete(node, result)
    status = result.result().status
    if status == GoalStatus.STATUS_CANCELED:
        node.get_logger().info(f'Goal {name} canceled')
        return
    if status != GoalStatus.STATUS_SUCCEEDED:
        raise RuntimeError(f'Nav2 did not reach {name}, action status {status}')
    node.get_logger().info(f'Nav2 reached {name}')


def main():
    rclpy.init()
    node = rclpy.create_node('course_destination')
    try:
        navigate(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    except RuntimeError as error:
        node.get_logger().error(str(error))
        raise SystemExit(1)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
