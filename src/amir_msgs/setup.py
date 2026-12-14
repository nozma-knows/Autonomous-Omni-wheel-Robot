from setuptools import setup

package_name = 'amir_msgs'

setup(
    name=package_name,
    version='0.1.0',
    packages=[],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Noah Milberger',
    maintainer_email='58397985+nozma-knows@users.noreply.github.com',
    description='Reserved package for custom AMIR interfaces.',
    license='Apache-2.0',
)
