
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    description_pkg = get_package_share_directory('amir_description')
    navigation_pkg  = get_package_share_directory('amir_navigation')

    slam_arg = DeclareLaunchArgument('use_slam', default_value='true', description='Run SLAM or use saved map')
    joy_arg  = DeclareLaunchArgument('use_joy', default_value='true', description='Launch joy node')

    robot_state_pub = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': open(os.path.join(description_pkg, 'urdf', 'amir_robot.urdf.xacro')).read()
        }]
    )

    rplidar_node = Node(
        package='rplidar_ros2',
        executable='rplidar_composition',
        parameters=[{'serial_port': '/dev/ttyUSB0', 'frame_id': 'laser_frame'}]
    )

    motor_controller = Node(
        package='amir_hardware',
        executable='motor_controller_node'
    )

    encoder_pub = Node(
        package='amir_hardware',
        executable='encoder_publisher_node'
    )

    teleop_node = Node(
        package='amir_teleop',
        executable='teleop_joystick_node'
    )

    joy_node = Node(
        package='joy',
        executable='joy_node'
    )

    slam_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(navigation_pkg, 'launch', 'slam.launch.py'))
    )
    nav_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(navigation_pkg, 'launch', 'nav2.launch.py'))
    )

    ld = LaunchDescription()
    ld.add_action(slam_arg)
    ld.add_action(joy_arg)
    ld.add_action(robot_state_pub)
    ld.add_action(rplidar_node)
    ld.add_action(motor_controller)
    ld.add_action(encoder_pub)
    ld.add_action(teleop_node)
    ld.add_action(joy_node)
    ld.add_action(slam_launch)
    ld.add_action(nav_launch)
    return ld
