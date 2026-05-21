"""plotter_motor 런치 파일.

기본:
  ros2 launch plotter_motor plotter_motor.launch.py
    -> motor.yaml의 값 사용 (기본 dry_run=true)

dry-run 끄고 실 모터 모드:
  ros2 launch plotter_motor plotter_motor.launch.py dry_run:=false

device override:
  ros2 launch plotter_motor plotter_motor.launch.py \\
    dry_run:=false device:=/dev/ttyUSB0

속도(`speed:=...`)는 더 이상 받지 않는다. 2026-05-15부터 노드 내부에서
HARD_SPEED_RPM(=40)으로 고정되며 launch/yaml/백엔드 어디서 보내든 무시된다.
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
    # z_servo_node 전용 설정. plotter_motor_node 와 독립.
    z_cfg = os.path.join(
        get_package_share_directory('plotter_motor'),
        'config', 'z_servo.yaml')

    return LaunchDescription([
        DeclareLaunchArgument(
            'dry_run', default_value='true',
            description='true면 시리얼 미연결(로그만), false면 ESP32 실통신'),
        DeclareLaunchArgument(
            'device', default_value='/dev/ttyUSB0',
            description='ESP32 시리얼 디바이스'),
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
                    # motion.default_speed는 launch arg로 받지 않는다.
                    # 노드가 HARD_SPEED_RPM으로 강제 고정 (2026-05-15).
                    'sections_config_path': LaunchConfiguration(
                        'sections_config_path'),
                },
            ],
            output='screen',
        ),

        # ───────────────────────────────────────────────────────────
        #  z_servo_node — 명세 mqtt_z_api.md 의 ROS Z 제어 노드.
        #  시리얼은 plotter_motor_node 가 단독 점유, 본 노드는 /plotter/z_cmd_raw
        #  /plotter/z_resp_raw ROS topic 으로만 통신 + 자체 MQTT client.
        # ───────────────────────────────────────────────────────────
        Node(
            package='plotter_motor',
            executable='z_servo_node',
            name='z_servo_node',
            parameters=[z_cfg],
            output='screen',
        ),
    ])
