import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    plotter_camera_share = get_package_share_directory('plotter_camera')
    depthai_share = get_package_share_directory('depthai_ros_driver')

    params_file = os.path.join(plotter_camera_share, 'config', 'camera.yaml')
    upstream_launch = os.path.join(depthai_share, 'launch', 'camera.launch.py')

    # mqtt_api_v4.md §8 — DEVICE_CONTROL_URL 환경변수 기본값 (없으면 localhost:8001)
    default_dcu = os.environ.get('DEVICE_CONTROL_URL', 'http://localhost:8001')

    return LaunchDescription([
        DeclareLaunchArgument(
            'rgb_topic', default_value='/oak/rgb/image_raw/compressed',
            description='Compressed RGB topic the snap node subscribes to'),
        DeclareLaunchArgument(
            'snap_service', default_value='/plotter/snap',
            description='Trigger service name exposed to the MQTT router'),
        DeclareLaunchArgument(
            'snapshot_dir',
            default_value=(
                '/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/'
                'plotter_camera/snapshot'),
            description='Directory to save <ts>.jpeg'),
        DeclareLaunchArgument(
            'device_control_url', default_value=default_dcu,
            description='Device Control API base URL (POST /internal/snap)'),
        DeclareLaunchArgument(
            'upload_timeout_s', default_value='5.0',
            description='HTTP upload timeout (seconds)'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(upstream_launch),
            launch_arguments={
                'name': 'oak',
                'camera_model': 'OAK-D',
                'params_file': params_file,
                'rectify_rgb': 'false',
                'pointcloud.enable': 'false',
            }.items(),
        ),

        Node(
            package='plotter_camera',
            executable='snap_node.py',
            name='plotter_camera_snap_node',
            output='screen',
            parameters=[{
                'rgb_topic': LaunchConfiguration('rgb_topic'),
                'snap_service': LaunchConfiguration('snap_service'),
                'snapshot_dir': LaunchConfiguration('snapshot_dir'),
                'device_control_url': LaunchConfiguration('device_control_url'),
                'upload_timeout_s': LaunchConfiguration('upload_timeout_s'),
            }],
        ),
    ])
