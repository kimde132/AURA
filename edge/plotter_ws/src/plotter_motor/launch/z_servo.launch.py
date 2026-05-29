"""z_servo_node 단독 launch — MQTT 송수신만 확인용.

본 노드는 시리얼을 직접 만지지 않고 /plotter/z_cmd_raw / /plotter/z_resp_raw
ROS topic 으로 plotter_motor_node 와 통신한다. 즉 motor_node 없이 본 launch
단독 실행 시:
  - MQTT plotter/cmd 수신 + plotter/res 응답 발송은 동작
  - 그러나 시리얼 forward 가 받는 쪽이 없어 ESP32 까지 도달 못함
  - 부팅 Z_HOME 응답도 못 받으므로 ready=false 고정 → move_z 는
    "z servo not ready" 로 거절
실제 모션 검증은 plotter_motor.launch.py 로 통합 실행할 것.

사용:
  ros2 launch plotter_motor z_servo.launch.py
  ros2 launch plotter_motor z_servo.launch.py broker_host:=localhost
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    z_cfg = os.path.join(
        get_package_share_directory('plotter_motor'),
        'config', 'z_servo.yaml')

    return LaunchDescription([
        DeclareLaunchArgument(
            'broker_host', default_value='your-domain.example.com',
            description='MQTT broker host (로컬 개발 시 localhost)'),
        DeclareLaunchArgument(
            'broker_port', default_value='1883',
            description='MQTT broker port'),
        DeclareLaunchArgument(
            'username', default_value='s302',
            description='MQTT username'),
        DeclareLaunchArgument(
            'password', default_value='1',
            description='MQTT password'),

        Node(
            package='plotter_motor',
            executable='z_servo_node',
            name='z_servo_node',
            parameters=[
                z_cfg,
                {
                    'mqtt_broker':   LaunchConfiguration('broker_host'),
                    # broker_port 는 LaunchConfiguration 가 string 으로 들어오므로
                    # int 로 선언된 mqtt_port 파라미터와 매칭되도록 캐스팅.
                    'mqtt_port':     ParameterValue(
                        LaunchConfiguration('broker_port'), value_type=int),
                    'mqtt_username': ParameterValue(
                        LaunchConfiguration('username'), value_type=str),
                    'mqtt_password': ParameterValue(
                        LaunchConfiguration('password'), value_type=str),
                },
            ],
            output='screen',
        ),
    ])
