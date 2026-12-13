
import rclpy, math, time
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Quaternion
from tf_transformations import quaternion_from_euler

try:
    import pigpio
except ImportError:
    pigpio = None

class EncoderPublisher(Node):
    def __init__(self):
        super().__init__('encoder_publisher_node')
        self.declare_parameter('ticks_per_rev', 360)
        self.declare_parameter('wheel_radius', 0.033)
        self.ticks_rev = self.get_parameter('ticks_per_rev').value
        self.rad = self.get_parameter('wheel_radius').value
        self.last = self.get_clock().now()
        self.x=self.y=self.th=0.0
        self.pub = self.create_publisher(Odometry, '/wheel/odom', 10)
        self.create_timer(0.1, self.tick)

    def tick(self):
        now = self.get_clock().now()
        dt = (now - self.last).nanoseconds/1e9
        self.last = now
        # Fake odom for template
        vx=vy=wz=0.0
        self.x += vx*dt; self.y += vy*dt; self.th += wz*dt
        od=Odometry()
        od.header.stamp=now.to_msg(); od.header.frame_id='odom'; od.child_frame_id='base_link'
        od.pose.pose.position.x=self.x; od.pose.pose.position.y=self.y
        q=quaternion_from_euler(0,0,self.th)
        od.pose.pose.orientation=Quaternion(x=q[0],y=q[1],z=q[2],w=q[3])
        od.twist.twist.linear.x=vx; od.twist.twist.angular.z=wz
        self.pub.publish(od)

def main():
    rclpy.init()
    rclpy.spin(EncoderPublisher())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
