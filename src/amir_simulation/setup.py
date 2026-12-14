from glob import glob

from setuptools import setup

package_name = 'amir_simulation'

setup(
    name=package_name,
    version='0.1.0',
    packages=[],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/worlds', glob('worlds/*.sdf')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Noah Milberger',
    maintainer_email='58397985+nozma-knows@users.noreply.github.com',
    description='Gazebo planar motion demo for AMIR.',
    license='Apache-2.0',
)
