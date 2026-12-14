from glob import glob

from setuptools import setup

package_name = 'amir_description'

setup(
    name=package_name,
    version='0.1.0',
    packages=[],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/urdf', glob('urdf/*.xacro')),
        ('share/' + package_name + '/rviz', glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Noah Milberger',
    maintainer_email='58397985+nozma-knows@users.noreply.github.com',
    description='Robot model and RViz configuration for AMIR.',
    license='Apache-2.0',
)
