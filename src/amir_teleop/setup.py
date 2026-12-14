from glob import glob

from setuptools import setup

package_name = 'amir_teleop'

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
    description='Joystick velocity commands for AMIR.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'teleop_joystick_node = amir_teleop.teleop_joystick_node:main',
        ],
    },
)
