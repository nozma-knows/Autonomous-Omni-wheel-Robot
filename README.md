# Autonomous Omni-Wheel Robot (AMIR)

[![ROS 2 build and tests](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/actions/workflows/ros.yml/badge.svg)](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/actions/workflows/ros.yml)

AMIR is a four-wheel omnidirectional robot built around ROS 2. The goal is to navigate with a 2D LiDAR while moving forward, sideways, and diagonally without having to turn first.

[Architecture and wheel math](docs/architecture.md) · [GPIO diagram](docs/hardware.md) · [Component list](hardware/bom.csv) · [Gazebo demo](#try-planar-motion-in-gazebo)

The joystick commands forward motion and turning. Other publishers can also command lateral motion on `/cmd_vel`. The controller converts those commands into four wheel rates and drives paired PWM outputs through `pigpio`.

**Project status** — The encoder node currently publishes stationary odometry at 10 Hz. The robot description defines only `base_link`. The SLAM and Nav2 launch files start individual components. Autonomous navigation still needs measured odometry, a complete transform tree, and a configured navigation stack. The Gazebo demo illustrates ideal body motion without wheel dynamics or LiDAR.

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

Use a Linux environment with ROS 2, `colcon`, and an initialized `rosdep`. Source your ROS 2 installation in each terminal. Start in a new terminal and build only the joystick package.

```bash
git clone https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot.git
cd Autonomous-Omni-wheel-Robot
rosdep update
rosdep install --from-paths src/amir_teleop --ignore-src -r -y
colcon build --packages-select amir_teleop --symlink-install
source install/setup.bash
```

Run the following commands in three terminals on the same machine. Use an isolated ROS domain for the example and keep the motor controller stopped. In each terminal, run `export ROS_DOMAIN_ID=42` before starting the commands.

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

## Workspace layout

Each package lives under `src/`. The workspace root is where you run `colcon build`. Colcon generates `build/`, `install/`, and `log/` locally.

| Package | Purpose |
| --- | --- |
| [amir_bringup](src/amir_bringup/launch/) | Launch the robot and select joystick and mapping components |
| [amir_description](src/amir_description/) | Xacro robot description and RViz configuration |
| [amir_hardware](src/amir_hardware/) | Motor output, encoder publisher, and hardware parameters |
| [amir_teleop](src/amir_teleop/) | Joystick mapping and axis parameters |
| [amir_navigation](src/amir_navigation/) | SLAM Toolbox and Nav2 launch files and parameters |
| [amir_simulation](src/amir_simulation/) | Gazebo planar motion demo and ROS bridge |

## Run the tests

From the repository root, run the wheel and joystick tests with Python 3 and pytest 7 or later. The ROS callback test is skipped when `rclpy` is unavailable.

```bash
python3 -m pytest -q
```

## Try planar motion in Gazebo

On Ubuntu 24.04 with ROS 2 Jazzy and Gazebo Harmonic, source ROS and run these commands from the repository root.

```bash
rosdep install --from-paths src/amir_simulation --ignore-src -y
colcon build --packages-select amir_simulation --symlink-install
source install/setup.bash
ros2 launch amir_simulation demo.launch.py
```

In a second ROS terminal, send a diagonal command and then stop. The orange stripe marks the front of the model. It should move forward and left without changing its heading.

```bash
ros2 topic pub --once /sim/cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.2, y: 0.2}}'
ros2 topic pub --once /sim/cmd_vel geometry_msgs/msg/Twist '{}'
```

Gazebo holds the last command. The [demo world](src/amir_simulation/worlds/planar.sdf) uses a separate velocity topic and starts no hardware nodes. It applies velocity directly to a visual approximation of the chassis, bypassing the wheel controller. It cannot validate traction, motor output, mapping, or navigation.

## Robot setup

On the robot, start a fresh terminal with ROS 2 sourced. From the workspace root, install the ROS dependencies and build all packages.

```bash
rosdep install --from-paths src --ignore-src --skip-keys="ros_gz_sim ros_gz_bridge" -y
colcon build --packages-skip amir_simulation --symlink-install
source install/setup.bash
ros2 launch amir_bringup bringup.launch.py --show-args
```

Motor output requires the Python `pigpio` module and a running `pigpiod` daemon on a compatible Raspberry Pi. If the module is absent, the controller logs wheel commands. Verify the daemon connection separately when using GPIO.

Before powering the motors, check the pin pairs, wheel dimensions, and joystick mapping against your hardware. Read the [bench checklist](docs/hardware.md#before-a-bench-test) first. **The controller holds the last command and can reach full duty even at low requested speeds.** Keep the wheels clear of the ground and provide an independent power cutoff.

| Configuration | What to set |
| --- | --- |
| [hardware.yaml](src/amir_hardware/config/hardware.yaml) | Wheel radius, chassis offsets `lx` and `ly`, GPIO pairs, and encoder ticks per revolution |
| [joystick.yaml](src/amir_teleop/config/joystick.yaml) | Axis indices and velocity scaling |
| [bringup.launch.py](src/amir_bringup/launch/bringup.launch.py) | RPLIDAR serial port and sensor frame |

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

Setting `use_nav2:=true` alone cannot drive the robot to a goal. The launch files do not bring up the planner, controller, or lifecycle manager. The navigation parameter files currently set only the clock source. Mapping also needs a transform from `base_link` to `laser_frame` and a live transform from `odom` to `base_link`.

## License

[Apache License 2.0](LICENSE)
