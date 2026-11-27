from glob import glob
from setuptools import find_packages, setup

package_name = 'flashbot_limit_switch'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='flashbot-1',
    maintainer_email='flashbot-1@todo.todo',
    description='Left and right limit switch inputs using lgpio.',
    license='Apache-2.0',
    entry_points={'console_scripts': [
        'limit_switch_node = flashbot_limit_switch.limit_switch_node:main',
    ]},
)
