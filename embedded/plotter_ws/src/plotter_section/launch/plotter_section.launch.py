from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='plotter_section',
            executable='plotter_section_node',
            name='plotter_section_node',
            output='screen',
        ),
    ])
