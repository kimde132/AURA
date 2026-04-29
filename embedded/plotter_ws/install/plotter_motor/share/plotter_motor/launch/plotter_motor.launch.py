import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    cfg = os.path.join(
        get_package_share_directory('plotter_motor'),
        'config', 'motor.yaml')

    return LaunchDescription([
        Node(
            package='plotter_motor',
            executable='plotter_motor_node',
            name='plotter_motor_node',
            parameters=[cfg],
            output='screen',
        ),
    ])
