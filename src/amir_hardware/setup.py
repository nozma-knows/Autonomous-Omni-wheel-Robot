from glob import glob

from setuptools import setup

package_name = 'amir_hardware'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    tests_require=['pytest'],
    zip_safe=True,
    maintainer='Noah Milberger',
    maintainer_email='58397985+nozma-knows@users.noreply.github.com',
    description='Wheel control and encoder odometry nodes for AMIR.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'motor_controller_node = amir_hardware.motor_controller_node:main',
            'encoder_publisher_node = amir_hardware.encoder_publisher_node:main',
        ],
    },
)
