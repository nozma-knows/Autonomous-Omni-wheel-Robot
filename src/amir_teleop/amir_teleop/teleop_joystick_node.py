import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy
from geometry_msgs.msg import Twist

from amir_teleop.mapping import joystick_velocity


class TeleopJoystickNode(Node):
    def __init__(self):
        super().__init__('teleop_joystick_node')
        self.declare_parameter('axis_linear', 1)
        self.declare_parameter('axis_angular', 0)
        self.declare_parameter('scale_linear', 0.5)
        self.declare_parameter('scale_angular', 1.0)
        self.axis_linear = self.get_parameter('axis_linear').value
        self.axis_angular = self.get_parameter('axis_angular').value
        self.scale_linear = self.get_parameter('scale_linear').value
        self.scale_angular = self.get_parameter('scale_angular').value
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.sub = self.create_subscription(Joy, '/joy', self.cb, 10)

    def cb(self, msg: Joy):
        twist = Twist()
        twist.linear.x, twist.angular.z = joystick_velocity(
            msg.axes, self.axis_linear, self.axis_angular,
            self.scale_linear, self.scale_angular,
        )
        self.pub.publish(twist)

def main():
    rclpy.init()
    rclpy.spin(TeleopJoystickNode())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
