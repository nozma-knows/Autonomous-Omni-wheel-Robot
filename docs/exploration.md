# Navigate and explore with live SLAM

Use the Ubuntu 24.04 desktop VM with ROS 2 Jazzy and Gazebo Harmonic. The [manual simulation guide](simulation.md#prepare-the-ubuntu-vm) covers ROS installation. Use the workspace containing **both** `src/amir_exploration` and `src/amir_simulation`. The older `v0.2.0` tag contains only the manual simulation.

## Build in Ubuntu

Start at the root of a checkout containing both packages. To reproduce the v0.3.0 milestone in a fresh directory on the Ubuntu disk, run the following commands.

```bash
git clone --branch v0.3.0 https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot.git ~/amir_v030
cd ~/amir_v030
```

For a quick start in a fresh terminal in this workspace, run `bash tools/explore.sh`. It checks dependencies, builds both packages and launches both windows. It does not install software. If the check reports missing dependencies, follow its instructions and retry.

Alternatively, run the full sequence below. These commands assume rosdep is initialized. The dependency step installs missing packages, including Nav2's planner, MPPI controller and velocity smoother.

```bash
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths src/amir_simulation src/amir_exploration --ignore-src -y
colcon build --packages-up-to amir_exploration --symlink-install
source install/setup.bash
export ROS_DOMAIN_ID=43 GZ_PARTITION=amir_exploration
ros2 launch amir_exploration autonomous_exploration.launch.py
```

This launches the obstacle course, simulated A1, SLAM Toolbox, Nav2, frontier explorer and RViz. Keep hardware bringup, keyboard teleop and other simulation sessions stopped. No prebuilt map, physical sensor or motor driver is used.

Watch RViz for orange laser returns, a purple target arrow and a blue path. After each goal the explorer waits for an updated map before choosing another target. Press **Ctrl+C** in the launch terminal to stop the session. Launch again to start a fresh map.

## Choose your own goals

For phase 3 alone, use the following command **instead** of the autonomous launch. Wait until Nav2 is active. In RViz, use **2D Goal Pose** to click a clear spot in the white mapped area and drag to set the final heading. Try a short sideways move first. A goal in unknown space may be rejected.

```bash
ros2 launch amir_exploration autonomous_exploration.launch.py explore:=false
```

This mode omits the explorer and its status, target and pause service. Both modes accept `headless:=true` to hide Gazebo and `use_rviz:=false` to hide RViz. The simulated laser still needs graphics support. On the UTM Ubuntu ARM64 VM, use the desktop’s default graphics settings. Run `unset LIBGL_ALWAYS_SOFTWARE` if you previously forced software rendering. Forcing it can crash the simulated laser renderer on this VM.

## Pause and resume

In a second terminal at the same workspace root, use the same ROS domain. The status stream reports startup, navigation, cancellation and stopping. Press **Ctrl+C** to leave the stream.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=43 GZ_PARTITION=amir_exploration
ros2 topic echo /exploration/status --qos-durability transient_local
```

Pause by canceling the explorer's current goal. Wait for `paused` and verify the robot has stopped before [saving the map](../maps/README.md). SLAM stays active. If cancellation remains unconfirmed, stop the launch with **Ctrl+C**.

```bash
ros2 service call /exploration/set_enabled std_srvs/srv/SetBool '{data: false}'
```

Resume with the current map and a fresh target history. This also retries after a blocked or completed run.

```bash
ros2 service call /exploration/set_enabled std_srvs/srv/SetBool '{data: true}'
```

## How it works

- SLAM Toolbox uses the first scan to mark free space in this launch. The manual launch keeps its original settings.
- The [explorer](../src/amir_exploration/amir_exploration/frontiers.py) looks for groups of known free cells bordering unknown space. It ranks reachable viewpoints by nearby unknown area and travel distance. It filters out narrow passages, occupied cells, previously visited targets and failed approaches.
- [Nav2](../src/amir_exploration/config/nav2.yaml) plans through known space on the live map. An omnidirectional MPPI controller uses a local laser costmap and rectangular footprint. Both controller and recovery velocities pass through the smoother on the way to Gazebo's `/sim/cmd_vel`.
- [Exploration settings](../src/amir_exploration/config/exploration.yaml) control clearance, minimum frontier length, timeout and failure limit. A stale map or lost transform triggers a cancellation request. A blocked state means the robot lacks known clearance or could not execute the remaining goals. Inspect the scan and pose in RViz before resuming.
- `complete` means three successive map updates offered no new eligible viewpoint. Small pockets and inaccessible areas may remain unknown. This does not certify a coverage percentage. Return to start, automatic map saving and localization after restart are outside these phases.

If startup stalls, check `ros2 topic hz /scan`, `ros2 topic echo /map --once --field info`, `ros2 run tf2_ros tf2_echo map base_link` and `ros2 lifecycle get /bt_navigator`. The navigator must be active.

## Test

For offline tests without ROS, run from the workspace root.

```bash
(cd src/amir_exploration && python3 -m unittest discover -s test -v)
```

The course test casts ideal rays and moves directly to selected viewpoints. Its coverage check tests goal selection only. To exercise actual simulated driving, stop the interactive launch and run this command in the sourced Ubuntu desktop terminal with ROS domain 85 free.

```bash
python3 src/amir_exploration/test/smoke_exploration.py
```

The test launches an isolated session, observes a successful goal, a second target, motion and map growth, then requests a pause and checks for stationary odometry. It sends no velocity commands and closes the launch on exit.
