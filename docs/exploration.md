# Navigate and explore with live SLAM

Use the Ubuntu 24.04 desktop VM with ROS 2 Jazzy and Gazebo Harmonic. The [manual simulation guide](simulation.md#prepare-the-ubuntu-vm) covers ROS installation. Use the workspace containing **both** `src/amir_exploration` and `src/amir_simulation`. The older `v0.2.0` tag contains only the manual simulation.

## Build in Ubuntu

Use the root of the workspace containing these changes on the Ubuntu disk. Check that `src/amir_exploration/amir_exploration/mission.py` is present. The `v0.3.0` release covers phases 3 and 4 only.

For a quick start in a fresh terminal in this workspace, run `bash tools/explore.sh`. It checks dependencies, builds both packages and launches both windows. It does not install software. If the check reports missing dependencies, follow its instructions and retry.

Alternatively, run the full sequence below. These commands assume rosdep is initialized. The dependency step installs missing packages, including Nav2's planner, MPPI controller and velocity smoother.

```bash
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths src/amir_simulation src/amir_exploration --ignore-src -y
colcon build --packages-up-to amir_exploration --symlink-install
source install/setup.bash
export ROS_DOMAIN_ID=44 GZ_PARTITION=amir_mission
ros2 launch amir_exploration autonomous_exploration.launch.py
```

This launches the obstacle course, simulated A1, SLAM Toolbox, Nav2, frontier explorer and RViz. Keep hardware bringup, keyboard teleop and other simulation sessions stopped. No prebuilt map, physical sensor or motor driver is used.

Watch RViz for orange laser returns, a green home arrow, a purple target arrow and a blue path. After each goal the explorer waits for an updated map before choosing another target. Wait for the saved path before pressing **Ctrl+C** in the launch terminal. Interrupting the session does not request a return or save. Launch again to start a fresh map.

## Choose your own goals

For phase 3 alone, use the following command **instead** of the autonomous launch. Wait until Nav2 is active. In RViz, use **2D Goal Pose** to click a clear spot in the white mapped area and drag to set the final heading. Try a short sideways move first. A goal in unknown space may be rejected.

```bash
ros2 launch amir_exploration autonomous_exploration.launch.py explore:=false
```

This mode omits the explorer, its services and automatic map saving. Use `finish_mission:=false` with exploration enabled to stop at the end of phase 4 without automatically returning or saving. Both modes accept `headless:=true` to hide Gazebo and `use_rviz:=false` to hide RViz. The simulated laser still needs graphics support. On the UTM Ubuntu ARM64 VM, use the desktop’s default graphics settings. Run `unset LIBGL_ALWAYS_SOFTWARE` if you previously forced software rendering. Forcing it can crash the simulated laser renderer on this VM.

## Pause and resume

In a second terminal at the same workspace root, use the same ROS domain. The status stream reports startup, navigation, cancellation and stopping. Press **Ctrl+C** to leave the stream.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=44 GZ_PARTITION=amir_mission
ros2 topic echo /exploration/status --qos-durability transient_local
```

Pause by canceling the explorer's current goal. Wait for `paused` and verify the robot has stopped before [saving the map](../maps/README.md). SLAM stays active. If cancellation remains unconfirmed, stop the launch with **Ctrl+C**.

```bash
ros2 service call /exploration/set_enabled std_srvs/srv/SetBool '{data: false}'
```

Resume the current phase after pausing or fixing a reported problem. During exploration this resets the target history. During return it retries the home goal. After a write failure it rechecks the pose, stop and map before retrying the save.

```bash
ros2 service call /exploration/set_enabled std_srvs/srv/SetBool '{data: true}'
```

## Return home and save

Phase 5 is enabled by default. The green arrow marks the first fresh `map` → `base_link` pose recorded before the first autonomous goal. After three map updates with no new eligible viewpoint, AMIR asks Nav2 to return to that position and heading. It waits for a successful action result, a pose within 20 cm and 0.35 rad of home, half a second of stationary odometry and an updated map. It then saves one Nav2 occupancy grid and stays idle. The simulation and SLAM remain running so you can inspect the result.

To end exploration early and save a **partial** map, use the second terminal set up above. This also works while paused after home has been recorded. The explorer waits for the current action to end before sending the home goal.

```bash
ros2 service call /exploration/return_home std_srvs/srv/Trigger '{}'
```

The service acknowledges the request. Wait for `complete: home and stopped` on `/exploration/status`. You can retrieve the recorded pose and saved YAML path even after completion.

```bash
ros2 topic echo /exploration/home --once --qos-durability transient_local
ros2 topic echo /exploration/saved_map --once --qos-durability transient_local
```

The default directory is `maps/amir_<UTC timestamp>_<id>/` under the launch working directory. Keep `map.yaml` and `map.pgm` together. To choose a different parent, launch with `bash tools/explore.sh map_directory:="$HOME/robot-maps"`. The saved grid can be loaded by Nav2. It excludes the [SLAM pose graph](../maps/README.md), and a new exploration session always starts from scratch. To drive on the map you just saved, switch to [Phase 6 saved-map navigation](saved-navigation.md#use-your-own-phase-5-map).

A `blocked` status indicates that the mission needs attention. Check the robot pose and clearance, the Nav2 action result or the directory permissions as indicated. No automatic save occurs on a failed return or unconfirmed stop. Once saving succeeds, relaunch for a new mission.

## How it works

- SLAM Toolbox uses the first scan to mark free space in this launch. The manual launch keeps its original settings.
- The [explorer](../src/amir_exploration/amir_exploration/frontiers.py) looks for groups of known free cells bordering unknown space. It ranks reachable viewpoints by nearby unknown area and travel distance. It filters out narrow passages, occupied cells, previously visited targets and failed approaches. Goals include an extra clearance margin for Nav2’s 14 cm position tolerance.
- [Nav2](../src/amir_exploration/config/nav2.yaml) plans through known space on the live map. An omnidirectional MPPI controller uses a local laser costmap and rectangular footprint. Both controller and recovery velocities pass through the smoother on the way to Gazebo's `/sim/cmd_vel`.
- [Exploration settings](../src/amir_exploration/config/exploration.yaml) control clearance, minimum frontier length, timeout and failure limit. A stale map or lost transform triggers a cancellation request. Inspect the scan and pose in RViz before resuming.
- Small pockets and inaccessible areas may remain unknown when exploration ends. Use the independent course check below to measure coverage.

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

The test launches an isolated session, observes a successful goal, a second target, motion and map growth, then pauses and checks for stationary odometry. It requests an early return, verifies the final pose against Gazebo odometry and reads the saved map. It sends no velocity commands and removes the temporary map after closing the launch.

## Check a completed run against the course

Keep the explorer running until the status reports `complete` or `blocked`. Record which one occurred. For a successful phase 5 run, use the path from `/exploration/saved_map`. For a blocked or explore-only run, check that odometry is stationary and [save manually](../maps/README.md) on domain 44. The score measures the exported map. It cannot tell whether a person drove the robot or why it stopped.

From the sourced workspace root, run the following command with the included example or substitute the YAML from your own run. The command uses Python 3 and PyYAML, included in the Jazzy desktop setup. Keep the PGM beside the YAML.

```bash
python3 src/amir_exploration/test/measure_course.py maps/amir_autonomous_20261222_172953.yaml
```

The evaluator assumes AMIR started at the origin with its original heading in the supplied 10 m course. It reads the Gazebo collision shapes **only after the run**. It samples the saved map at 5 cm reference cell centers using the map origin, rotation and resolution. Missing map area counts as unknown. It evaluates three conditions.

- At least 95% of true free floor samples must be free and connected to spawn by horizontal or vertical free cells. Change this threshold with `--min-coverage`. This measures map connectivity without accounting for robot width.
- At least 95% of obstacle cells bordering the reference floor must have an occupied map cell center within 10 cm. This guards against an empty map falsely marked entirely free.
- No free cells connected to spawn may extend beyond the outer wall faces. The report lists disconnected exterior pixels separately.

The command returns a nonzero exit code if any condition fails. These are test thresholds for this fixed course. They do not certify collision avoidance, localization accuracy or safety on a physical robot.
