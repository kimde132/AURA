import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    plotter_camera_share = get_package_share_directory('plotter_camera')
    depthai_share = get_package_share_directory('depthai_ros_driver')

    params_file = os.path.join(plotter_camera_share, 'config', 'camera.yaml')
    upstream_launch = os.path.join(depthai_share, 'launch', 'camera.launch.py')

    return LaunchDescription([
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
    ])
