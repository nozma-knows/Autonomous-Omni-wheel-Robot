# Autonomous Omni-Wheel Robot (AMIR)

[![ROS 2 build and tests](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/actions/workflows/ros.yml/badge.svg)](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/actions/workflows/ros.yml)

AMIR is a four-wheel omnidirectional robot built around ROS 2. The goal is to navigate with a 2D LiDAR while moving forward, sideways, and diagonally without having to turn first.

[Architecture and wheel math](docs/architecture.md) · [GPIO diagram](docs/hardware.md) · [Component list](hardware/bom.csv) · [RPLIDAR A1 test](docs/hardware.md#lidar-check) · [Simulated SLAM](docs/simulation.md) · [Autonomous exploration](docs/exploration.md) · [Saved-map navigation](docs/saved-navigation.md) · [Gazebo demo](#try-planar-motion-in-gazebo)

The joystick commands forward motion and turning. Other publishers can also command lateral motion on `/cmd_vel`. The controller converts those commands into four wheel rates and drives paired PWM outputs through `pigpio`.

**Physical robot** — The encoder node publishes stationary odometry at 10 Hz. The robot description defines only `base_link`. Hardware navigation still needs measured odometry, a complete transform tree and a configured navigation stack.

**Phase 7 controller** — Start with the [P1.0 schematic and review](hardware/kicad/AMIR-P1/README.md), [simplified prototype architecture](hardware/controller-scope.md), [Phase 7 requirements](hardware/phase-7-requirements.md) and [verification checklist](hardware/phase-7-checks.csv). **Layout, fabrication and power-up remain on hold.** [Rev A.3](hardware/kicad/rev-a3.md) remains available as a separate reference. Keep the legacy GPIO motor node disconnected from this board.

## Explore an unknown course autonomously

The [exploration guide](docs/exploration.md) covers building and testing phases 3–5 on Ubuntu 24.04 with ROS 2 Jazzy. Gazebo supplies simulated LiDAR and ideal odometry. Nav2 uses the live SLAM map for omnidirectional motion. The explorer selects a reachable viewpoint near unknown space, sends it to Nav2 and repeats as the map grows. When exploration ends, AMIR drives back to its starting position and heading, verifies it has stopped and [saves a Nav2 map](docs/exploration.md#return-home-and-save). Each run starts with an unknown map.

From a built and sourced exploration workspace, run one of these modes at a time.

```bash
export ROS_DOMAIN_ID=44 GZ_PARTITION=amir_mission
# Explore, return home and save a map
ros2 launch amir_exploration autonomous_exploration.launch.py
# Alternatively, select goals yourself in RViz
ros2 launch amir_exploration autonomous_exploration.launch.py explore:=false
```

## Navigate the saved course

[Phase 6](docs/saved-navigation.md) loads a saved Phase 5 map, localizes AMIR with AMCL and lets you choose destinations in RViz. To watch a trip to the east room in the Ubuntu VM, run this command at the workspace root.

```bash
bash tools/explore.sh --saved-map destination:=east
```

Omit `destination:=east` to start stationary. Use **2D Goal Pose** to click a destination and drag to set the heading. The simulator uses only `/sim/cmd_vel` for driving.

## Map an obstacle course in Gazebo

![Gazebo obstacle course on the left and the occupancy grid with live LiDAR returns in RViz on the right](docs/images/amir-slam.png)

*AMIR mapping the 10 m × 10 m course in an Ubuntu 24.04 VM. Orange points show live laser returns. Black cells mark obstacles, white cells mark open space and gray-green areas are still unknown.*

Follow the [Ubuntu setup and driving guide](docs/simulation.md) to build **v0.2.0** with ROS 2 Jazzy and Gazebo Harmonic. It covers dependency installation, a simulation test, a driving loop and map export. No physical robot is required.

From the built workspace, run the following in two terminals. In both, first run `source /opt/ros/jazzy/setup.bash`, `source install/setup.bash` and `export ROS_DOMAIN_ID=42 GZ_PARTITION=amir_course`. Leave hardware bringup and other Gazebo worlds stopped.

**Terminal 1** starts Gazebo, the simulated A1, SLAM Toolbox and RViz.

```bash
ros2 launch amir_simulation slam_sim.launch.py
```

**Terminal 2** sends keyboard commands to the simulation. Press `i` to move forward, `Shift+J` or `Shift+L` to strafe and `k` to stop. Releasing a key leaves the previous command active.

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
  -r cmd_vel:=/sim/cmd_vel -p speed:=0.3 -p turn:=0.5
```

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
| [amir_simulation](src/amir_simulation/) | Gazebo obstacle course, simulated LiDAR, SLAM and planar demo |
| [amir_exploration](src/amir_exploration/) | Simulated Nav2 navigation, autonomous exploration and saved-map localization |

## Run the tests

From the repository root, run the offline exploration, simulation, LiDAR launch, wheel, and joystick tests with Python 3 and pytest 7 or later. ROS callback tests are skipped when `rclpy` is unavailable.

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

## Test the RPLIDAR A1 by itself

Use the [A1 bench test](docs/hardware.md#lidar-check) on Ubuntu 24.04 with ROS 2 Jazzy. It starts only the driver by default. Add `use_rviz:=true` for the existing scan view. Full robot bringup always starts the wheel controller, even with the joystick disabled.

## Robot setup

On the robot, start a fresh terminal with ROS 2 sourced. From the workspace root, install the ROS dependencies and build all packages.

```bash
rosdep install --from-paths src/amir_{bringup,description,hardware,navigation,teleop} --ignore-src -y
colcon build --packages-skip amir_simulation amir_exploration --symlink-install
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

Setting `use_nav2:=true` alone cannot drive the robot to a goal. The hardware launch files do not bring up the planner, controller, or lifecycle manager. The navigation parameter files currently set only the clock source. Mapping also needs a transform from `base_link` to `laser_frame` and a live transform from `odom` to `base_link`.

## License

[Apache License 2.0](LICENSE)
