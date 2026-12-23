from glob import glob

from setuptools import setup

name = 'amir_exploration'

setup(
    name=name,
    version='0.1.0',
    url='https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot',
    packages=[name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/launch', glob('launch/*.launch.py')),
        ('share/' + name + '/config', glob('config/*.yaml')),
        ('share/' + name + '/maps/course', glob('maps/course/map.*')),
        ('share/' + name + '/rviz', glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    tests_require=['pytest'],
    zip_safe=True,
    maintainer='Noah Milberger',
    maintainer_email='58397985+nozma-knows@users.noreply.github.com',
    description='Live Nav2 navigation and frontier exploration for simulated AMIR.',
    license='Apache-2.0',
    entry_points={'console_scripts': [
        'course_destination = amir_exploration.destination:main',
        'frontier_explorer = amir_exploration.explorer:main',
    ]},
)
