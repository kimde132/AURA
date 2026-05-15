"""plotter_motor 런치 파일.

기본:
  ros2 launch plotter_motor plotter_motor.launch.py
    -> motor.yaml의 값 사용 (기본 dry_run=true)

dry-run 끄고 실 모터 모드:
  ros2 launch plotter_motor plotter_motor.launch.py dry_run:=false

속도/디바이스 같이 override:
  ros2 launch plotter_motor plotter_motor.launch.py \\
    dry_run:=false speed:=100 device:=/dev/ttyUSB0
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    cfg = os.path.join(
        get_package_share_directory('plotter_motor'),
        'config', 'motor.yaml')

    return LaunchDescription([
        DeclareLaunchArgument(
            'dry_run', default_value='true',
            description='true면 시리얼 미연결(로그만), false면 ESP32 실통신'),
        DeclareLaunchArgument(
            'device', default_value='/dev/ttyUSB0',
            description='ESP32 시리얼 디바이스'),
        DeclareLaunchArgument(
            'speed', default_value='300',
            description='기본 회전 속도 RPM. 하드웨어 보호 위해 10 고정 — 임의 상향 금지'),
        DeclareLaunchArgument(
            'sections_config_path',
            default_value='/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/plotter_section/config/sections.yaml',
            description='shelf.width/height를 읽어올 sections.yaml 경로'),

        Node(
            package='plotter_motor',
            executable='plotter_motor_node',
            name='plotter_motor_node',
            parameters=[
                cfg,  # 먼저 yaml 적용
                {    # 그 다음 launch 인자로 override
                    'dry_run': ParameterValue(
                        LaunchConfiguration('dry_run'), value_type=bool),
                    'esp_serial.device': LaunchConfiguration('device'),
                    'motion.default_speed': ParameterValue(
                        LaunchConfiguration('speed'), value_type=int),
                    'sections_config_path': LaunchConfiguration(
                        'sections_config_path'),
                },
            ],
            output='screen',
        ),
    ])
