from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gpiochip', default_value='4'),
        Node(
            package='flashbot_limit_switch',
            executable='limit_switch_node',
            output='screen',
            parameters=[{'gpiochip': ParameterValue(
                LaunchConfiguration('gpiochip'), value_type=int)}],
        ),
    ])
