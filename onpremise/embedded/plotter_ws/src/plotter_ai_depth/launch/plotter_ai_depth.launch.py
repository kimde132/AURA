"""Launch the persistent AI depth snap node.

ros2 launch plotter_ai_depth plotter_ai_depth.launch.py
ros2 service call /plotter/snap std_srvs/srv/Trigger
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'rgb_topic', default_value='/oak/rgb/image_raw/compressed',
            description='RGB compressed image topic to subscribe'),
        DeclareLaunchArgument(
            'snap_service', default_value='/plotter/snap',
            description='ROS service name to trigger snap'),
        DeclareLaunchArgument(
            'snapshot_dir',
            default_value=(
                '/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/'
                'plotter_ai_depth/snapshot'),
            description='Directory to save outputs'),
        DeclareLaunchArgument(
            'model_id',
            default_value='depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf',
            description='HuggingFace depth-estimation model'),
        DeclareLaunchArgument(
            'use_gpu', default_value='true',
            description='Use CUDA if available'),

        Node(
            package='plotter_ai_depth',
            executable='snap_depth_node.py',
            name='plotter_ai_depth_snap_node',
            output='screen',
            parameters=[{
                'rgb_topic': LaunchConfiguration('rgb_topic'),
                'snap_service': LaunchConfiguration('snap_service'),
                'snapshot_dir': LaunchConfiguration('snapshot_dir'),
                'model_id': LaunchConfiguration('model_id'),
                'use_gpu': LaunchConfiguration('use_gpu'),
            }],
        ),
    ])
