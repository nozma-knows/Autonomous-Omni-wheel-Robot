import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist

from amir_hardware.kinematics import normalized_commands, wheel_rates

try:
    import pigpio
except ImportError:
    pigpio = None

class MotorController(Node):
    def __init__(self):
        super().__init__('motor_controller_node')
        self.declare_parameter('wheel_radius', 0.033)
        self.declare_parameter('lx', 0.18)
        self.declare_parameter('ly', 0.14)
        self.declare_parameter('pins', [12, 16, 20, 21, 5, 6, 13, 19])
        self.radius = self.get_parameter('wheel_radius').value
        self.lx = self.get_parameter('lx').value
        self.ly = self.get_parameter('ly').value
        self.pins = self.get_parameter('pins').value
        self.pi = pigpio.pi() if pigpio else None
        if self.pi:
            for p in self.pins:
                self.pi.set_mode(p, pigpio.OUTPUT)
        self.create_subscription(Twist, '/cmd_vel', self.cb, 10)

    def cb(self, msg: Twist):
        rates = wheel_rates(
            msg.linear.x, msg.linear.y, msg.angular.z, self.radius, self.lx, self.ly
        )
        commands = normalized_commands(rates)
        if self.pi:
            for i, command in enumerate(commands):
                fwd, rev = self.pins[2 * i:2 * i + 2]
                duty = int(abs(command) * 255)
                if command >= 0:
                    self.pi.set_PWM_dutycycle(fwd, duty)
                    self.pi.set_PWM_dutycycle(rev, 0)
                else:
                    self.pi.set_PWM_dutycycle(fwd, 0)
                    self.pi.set_PWM_dutycycle(rev, duty)
        else:
            self.get_logger().info(f'Normalized wheel commands: {commands}')


def main():
    rclpy.init()
    rclpy.spin(MotorController())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
