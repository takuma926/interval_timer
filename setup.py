# SPDX-FileCopyrightText: 2026 Takuma Suzuki
# SPDX-License-Identifier: BSD-3-Clause

from setuptools import find_packages, setup

package_name = 'interval_timer'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Takuma Suzuki',
    maintainer_email='s23c1076vc@chibatech.ac.jp',
    description='A ROS 2 interval timer package for Pomodoro and workout sessions.',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'timer_node = interval_timer.timer_node:main',
        ],
    },
)
