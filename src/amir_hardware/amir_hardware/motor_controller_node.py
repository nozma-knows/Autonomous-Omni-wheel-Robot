
import rclpy, math
from rclpy.node import Node
from geometry_msgs.msg import Twist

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
        self.declare_parameter('pins', [12,16,20,21,5,6,13,19])
        self.radius = self.get_parameter('wheel_radius').value
        self.lx = self.get_parameter('lx').value
        self.ly = self.get_parameter('ly').value
        self.pins = self.get_parameter('pins').value
        self.pi = pigpio.pi() if pigpio else None
        if self.pi:
            for p in self.pins: self.pi.set_mode(p, pigpio.OUTPUT)
        self.create_subscription(Twist, '/cmd_vel', self.cb, 10)

    def cb(self, msg: Twist):
        vx, vy, wz = msg.linear.x, msg.linear.y, msg.angular.z
        a = self.lx + self.ly
        ws = [
            (vx - vy - a*wz)/self.radius,
            (vx + vy + a*wz)/self.radius,
            (vx + vy - a*wz)/self.radius,
            (vx - vy + a*wz)/self.radius,
        ]
        norm = max(abs(v) for v in ws)
        if norm > 1: ws = [v/norm for v in ws]
        if self.pi:
            for i,w in enumerate(ws):
                fwd, rev = self.pins[i*2], self.pins[i*2+1]
                duty = int(abs(w)*255)
                if w >= 0:
                    self.pi.set_PWM_dutycycle(fwd, duty)
                    self.pi.set_PWM_dutycycle(rev, 0)
                else:
                    self.pi.set_PWM_dutycycle(fwd, 0)
                    self.pi.set_PWM_dutycycle(rev, duty)
        else:
            self.get_logger().info(f'Sim speeds {ws}')

def main():
    rclpy.init()
    rclpy.spin(MotorController())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
