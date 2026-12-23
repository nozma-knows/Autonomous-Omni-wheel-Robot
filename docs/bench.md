# Joystick and legacy GPIO bench tests

[Project home](../README.md) · [Wiring and bench checklist](hardware.md#before-a-bench-test) · [Wheel equations](architecture.md#wheel-kinematics)

**Bench prototype only.** Keep motor power disconnected for the synthetic joystick test. The GPIO node can hold a nonzero command indefinitely. Never use it with the Rev A controller attached. BCM 5, 12 and 13 have different functions on that board. The encoder publisher reports stationary odometry at 10 Hz even when the wheels move.

## How commands reach the wheels

```text
Joystick ──► joy_node ── /joy ──► teleop_joystick_node
                                         │
                                     /cmd_vel
                                         ▼
                                 motor_controller_node ──► four PWM pairs
```

| Topic | ROS 2 message | Contents |
| --- | --- | --- |
| `/joy` | `sensor_msgs/msg/Joy` | Joystick axes and buttons |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Linear x and y in m/s, angular z in rad/s |
| `/wheel/odom` | `nav_msgs/msg/Odometry` | Placeholder pose and velocity in `odom` and `base_link` frames |

The controller combines translation and rotation using the wheel radius and chassis geometry. When the largest absolute wheel command exceeds one, it scales all four commands by the same factor to preserve their ratios.

## Try the joystick mapping without hardware

Use a Linux environment with ROS 2, `colcon`, and an initialized `rosdep`. Source your ROS 2 installation in each terminal. From the repository root, build only the joystick package in a fresh terminal.

```bash
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths src/amir_teleop --ignore-src -r -y
colcon build --packages-select amir_teleop --symlink-install
source install/setup.bash
```

Run the following commands in three terminals on the same machine. Use an isolated ROS domain for the example and keep the motor controller stopped. In each terminal, run the following from the workspace root. Keep other ROS processes off domain 43.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=43
```

**Terminal 1** — Start the joystick mapper from the workspace root.

```bash
ros2 run amir_teleop teleop_joystick_node
```

**Terminal 2** — Listen for the resulting velocity command.

```bash
ros2 topic echo /cmd_vel geometry_msgs/msg/Twist
```

**Terminal 3** — Publish a synthetic joystick reading.

```bash
ros2 topic pub --once /joy sensor_msgs/msg/Joy '{axes: [0.25, 1.0]}'
```

With the default mapping, look for `linear.x` of `0.5` and `angular.z` of `0.25`. All other components should be zero. Press Ctrl+C to stop the listener and mapper.

## Legacy Raspberry Pi setup

Full bringup always starts the motor controller, even with the joystick disabled. Use the [standalone A1 test](hardware.md#lidar-check) to check only the laser. On the prototype, start a fresh terminal with ROS 2 sourced. From the workspace root, install the ROS dependencies and build all packages.

```bash
rosdep install --from-paths src/amir_{bringup,description,hardware,navigation,teleop} --ignore-src -y
colcon build --packages-skip amir_simulation amir_exploration --symlink-install
source install/setup.bash
ros2 launch amir_bringup bringup.launch.py --show-args
```

Motor output requires the Python `pigpio` module and a running `pigpiod` daemon on a compatible Raspberry Pi. If the module is absent, the controller logs wheel commands. Verify the daemon connection separately when using GPIO.

Before powering the motors, check the pin pairs, wheel dimensions, and joystick mapping against your hardware. Read the [bench checklist](hardware.md#before-a-bench-test) first. **The controller holds the last command and can reach full duty even at low requested speeds.** Keep the wheels clear of the ground and provide an independent power cutoff.

| Configuration | What to set |
| --- | --- |
| [hardware.yaml](../src/amir_hardware/config/hardware.yaml) | Wheel radius, chassis offsets `lx` and `ly`, GPIO pairs, and encoder ticks per revolution |
| [joystick.yaml](../src/amir_teleop/config/joystick.yaml) | Axis indices and velocity scaling |
| [bringup.launch.py](../src/amir_bringup/launch/bringup.launch.py) | RPLIDAR serial port and sensor frame |

Rebuild the affected package and source `install/setup.bash` after changing installed files. Bringup loads both parameter files. Running a node directly uses its built-in defaults unless you pass a parameter file.

```bash
# Start the base, LiDAR, and joystick without the mapping component
ros2 launch amir_bringup bringup.launch.py use_slam:=false

# Run the base and LiDAR with an external velocity publisher
ros2 launch amir_bringup bringup.launch.py use_slam:=false use_joy:=false
```

On a machine with RViz and the workspace installed, open the LiDAR view while the driver publishes `/scan`. The fixed frame is `laser_frame`, so the scan can be inspected before the base transforms are available.

```bash
rviz2 -d "$(ros2 pkg prefix --share amir_description)/rviz/view_config.rviz"
```

### Launch options

| Argument | Default | Effect when enabled |
| --- | --- | --- |
| `use_joy` | `true` | Start the joystick driver and velocity mapper. |
| `use_slam` | `true` | Start the synchronous SLAM Toolbox node. |
| `use_nav2` | `false` | Start only the Nav2 behavior tree navigator. |

Setting `use_nav2:=true` alone cannot drive the robot to a goal. The hardware launch files do not bring up the planner, controller, or lifecycle manager. The navigation parameter files currently set only the clock source. Mapping also needs a transform from `base_link` to `laser_frame` and a live transform from `odom` to `base_link`.
