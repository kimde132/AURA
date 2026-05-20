"""plotter_mqtt 전체 launch.

브리지 + 라우터를 한 번에 띄움.

기본:
  ros2 launch plotter_mqtt plotter_mqtt.launch.py

브로커 설정 변경:
  ros2 launch plotter_mqtt plotter_mqtt.launch.py \\
    broker_host:=k14s302.p.ssafy.io broker_port:=1883
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'broker_host', default_value='k14s302.p.ssafy.io',
            description='MQTT broker host'),
        DeclareLaunchArgument(
            'broker_port', default_value='1883',
            description='MQTT broker port'),
        DeclareLaunchArgument(
            'sub_topic', default_value='plotter/cmd',
            description='MQTT topic to subscribe (commands from backend)'),
        DeclareLaunchArgument(
            'pub_topic', default_value='plotter/res',
            description='MQTT topic to publish (responses to backend)'),
        DeclareLaunchArgument(
            'username', default_value='s302',
            description='MQTT username (mqtt_api_v4.md §1)'),
        DeclareLaunchArgument(
            'password', default_value='1',
            description='MQTT password (mqtt_api_v4.md §1)'),

        # MQTT 브리지 (mosquitto <-> ROS topic)
        # username/password는 ParameterValue로 string 강제. 안 그러면 '1'이
        # int로 추론돼서 노드의 string 파라미터에 못 들어감.
        Node(
            package='plotter_mqtt',
            executable='plotter_mqtt_node',
            name='plotter_mqtt_node',
            output='screen',
            parameters=[{
                'broker_host': LaunchConfiguration('broker_host'),
                'broker_port': LaunchConfiguration('broker_port'),
                'sub_topic':   LaunchConfiguration('sub_topic'),
                'pub_topic':   LaunchConfiguration('pub_topic'),
                'username': ParameterValue(
                    LaunchConfiguration('username'), value_type=str),
                'password': ParameterValue(
                    LaunchConfiguration('password'), value_type=str),
            }],
        ),

        # JSON 액션 라우터 (mqtt_in -> ROS service/topic, 응답 -> mqtt_out)
        Node(
            package='plotter_mqtt',
            executable='plotter_mqtt_router_node',
            name='plotter_mqtt_router_node',
            output='screen',
        ),
    ])
