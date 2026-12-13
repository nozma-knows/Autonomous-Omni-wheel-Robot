
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    cfg=os.path.join(get_package_share_directory('amir_navigation'),'config','nav2_params.yaml')
    return LaunchDescription([
        Node(package='nav2_bt_navigator', executable='bt_navigator',
             name='nav2_navigation_node', parameters=[cfg])
    ])
