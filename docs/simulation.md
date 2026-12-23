# Map the AMIR obstacle course

Use Ubuntu 24.04 Desktop, ROS 2 Jazzy and Gazebo Harmonic. The simulator provides the robot, LiDAR, odometry and clock. Leave hardware bringup and other Gazebo worlds stopped. The course uses only local shapes.

## Prepare the Ubuntu VM

Follow the [Ubuntu and ROS setup](setup.md) once. Return to the repository root in each new terminal. The simulation uses Gazebo Harmonic and needs no physical devices or GPIO services.

## Check the VM before driving

From the workspace root, run this optional end-to-end test in a desktop terminal. It launches a separate Gazebo server and SLAM Toolbox on ROS domain 84, checks scans and transforms, commands a short forward and sideways move, checks the occupancy grid and shuts down. Keep domain 84 free during the check.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
python3 src/amir_simulation/test/smoke_slam.py
```

The simulated laser needs OpenGL even with Gazebo hidden. See [graphics troubleshooting](setup.md#graphics-and-vms) if scans are missing.

## Start mapping

In **each terminal**, enter the workspace and set up the same isolated ROS domain and Gazebo partition.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=42 GZ_PARTITION=amir_course
```

**Terminal 1** starts Gazebo, the simulation bridge, the laser transform, SLAM Toolbox and RViz.

```bash
ros2 launch amir_simulation slam_sim.launch.py
```

Use `headless:=true` to hide the Gazebo window or `use_rviz:=false` to skip RViz. To debug just the sensor and odometry, run `ros2 launch amir_simulation simulation.launch.py` instead. The standalone simulation omits SLAM and RViz.

**Terminal 2** drives the virtual robot. Keep the remapping so commands reach only the simulator.

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
  -r cmd_vel:=/sim/cmd_vel -p speed:=0.3 -p turn:=0.5
```

Focus the keyboard terminal. Press **k** to stop between legs. A command stays active after key release. Use only planar keys. The teleop tool's vertical commands can lift the model in zero gravity.

| Key | Motion |
| --- | --- |
| `i` / `,` | Forward / backward |
| `Shift+J` / `Shift+L` | Strafe left / right |
| `j` / `l` | Rotate left / right |
| `k` | Stop |

### First mapping loop

The orange stripe marks the front in Gazebo. In RViz the red axis points forward, the grid is in meters and orange points are live returns. Start at (0, 0) and keep the original heading. Press **k** at each corner. Use the grid or odometry to judge distance, since simulation speed depends on the VM.

| Leg | Key | Target (x, y) in meters |
| --- | --- | --- |
| Through the central doorway | `i` | (2.6, 0) |
| Left along the partition, past the shelf | `Shift+J` | (2.6, 4) |
| Back across the open end | `,` | (0, 4) |
| Right to the start | `Shift+L` | (0, 0) |

Look for newly visible walls to fill in as you round the partition. On returning, previously mapped walls should line up with live returns. Explore the two west doorways to uncover the remaining room. Returning to the start alone does not prove a loop closure was accepted.

**Terminal 3** checks the data. Stop streaming commands with Ctrl+C.

```bash
ros2 topic hz /scan
ros2 topic echo /odom --field pose.pose.position
ros2 run tf2_ros tf2_echo map laser_frame
ros2 topic echo /map --once --field info
```

If the map is blank, check `ros2 topic echo /clock --once`, then `ros2 topic echo /scan --once --field header --qos-reliability best_effort`, then `ros2 lifecycle get /slam_toolbox`. Expect advancing time, frame `laser_frame` and an active mapper. Drive a short distance to accumulate observations.

### Save and stop

Press **k** and wait for the map to update. Save a new occupancy grid in Terminal 3 while SLAM is running.

```bash
mkdir -p maps
ros2 run nav2_map_server map_saver_cli -f "maps/amir_obstacle_course_$(date +%Y%m%d_%H%M%S)" --fmt pgm \
  --ros-args -p use_sim_time:=true -p save_map_timeout:=10.0
```

Keep the YAML and image together in [maps/](../maps/README.md). The map guide also explains how to save the pose graph for continued mapping. Stop teleop and the simulation with Ctrl+C. If teleop disconnects mid-command, send a stop from a sourced terminal.

```bash
ros2 topic pub --once /sim/cmd_vel geometry_msgs/msg/Twist '{}'
```

## What this simulates

The 10 m square [course](../src/amir_simulation/worlds/obstacle_course.sdf) has walls, doorways, crates, a shelf and pillars with collision geometry. The A1 approximation uses 720 rays per revolution at 5.5 Hz of simulated time, a 0.15–12 m range and 1 cm Gaussian noise. Its origin is 12 cm above `base_link`. These are tunable assumptions.

The [bridge](../src/amir_simulation/config/bridge.yaml) forwards `/sim/cmd_vel` into Gazebo and brings back `/clock`, `/scan`, `/odom` and `/tf`. Gazebo supplies `odom → base_link`, a static publisher supplies `base_link → laser_frame`, and [SLAM Toolbox](../src/amir_simulation/config/slam_sim.yaml) supplies `map → odom` and a 5 cm occupancy grid. No ground-truth map is loaded.

Body velocity and pose-based odometry are idealized. This test exercises sensing and mapping. This manual launch omits path planning and obstacle avoidance. Use [Nav2 exploration](exploration.md) to test those features. Both modes omit wheel slip, encoder drift and motor response.

## Try planar motion in Gazebo

After [setup](setup.md), stop all other simulations. Run the following from the workspace root in two terminals.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=42 GZ_PARTITION=amir_course
```

In the first terminal, launch the demo.

```bash
ros2 launch amir_simulation demo.launch.py
```

In the second terminal, send a diagonal command and then stop. The orange stripe marks the front of the model. It should move forward and left without changing its heading.

```bash
ros2 topic pub --once /sim/cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.2, y: 0.2}}'
ros2 topic pub --once /sim/cmd_vel geometry_msgs/msg/Twist '{}'
```

Gazebo holds the last command. The [demo world](../src/amir_simulation/worlds/planar.sdf) uses a separate velocity topic and starts no hardware nodes. It applies velocity directly to a visual approximation of the chassis, bypassing the wheel controller. It cannot validate traction, motor output, mapping, or navigation.
