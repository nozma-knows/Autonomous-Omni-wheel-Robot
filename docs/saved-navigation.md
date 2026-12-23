# Navigate a saved map in Gazebo

Phase 6 starts a fresh Gazebo session and loads the [map from AMIR’s Phase 5 run](../src/amir_exploration/maps/course/map.yaml). The map covers the same 10 m course. Nav2’s map server publishes it on `/map`. AMCL uses the simulated A1 scans and omnidirectional odometry to estimate the robot’s position and heading. SLAM Toolbox and the frontier explorer stay off. The original files remain unchanged.

![AMIR following a blue path through the west doorway on the saved map in RViz](images/amir-saved-navigation.png)

*The west preset in the Ubuntu VM. Orange laser returns line up with the saved walls. The white streaks beyond the outside walls are disconnected artifacts of the original SLAM run.*

## Watch the first trip

Use an Ubuntu 24.04 desktop with ROS 2 Jazzy and Gazebo Harmonic. Follow the [Ubuntu setup](setup.md) once, including after upgrading from Phase 5 to install `ros-jazzy-nav2-amcl`. The launcher checks dependencies without installing anything.

In a fresh Ubuntu terminal, start at the workspace root and run the following command.

```bash
bash tools/explore.sh --saved-map destination:=east
```

AMIR starts at the origin facing along positive X. Watch the orange scan points line up with the walls. The blue line shows the route through the east doorway. The terminal reports `Nav2 reached east` and the simulation stays open. Try **2D Goal Pose** in RViz next. Click a clear area of white floor and drag to set the final heading. Leave room for the chassis and avoid isolated white patches outside the walls. Press **Ctrl+C** in the launch terminal to end the session.

Omit `destination` to start stationary and select all goals in RViz. The other presets are `west` and `home`. They are fixed coordinates for this course. A preset triggers one trip, with no automatic return. Only the [exploration launch](exploration.md#return-home-and-save) automatically returns and saves at the end of a mission.

## Use your own Phase 5 map

After a [completed exploration](exploration.md#return-home-and-save), copy the YAML path reported by `/exploration/saved_map`. Stop the old session. Keep the PGM beside the YAML and substitute the absolute path below.

```bash
bash tools/explore.sh --saved-map map:="/absolute/path/to/map.yaml"
```

The launcher accepts AMIR’s axis-aligned trinary PGM and YAML pairs. It checks the image, thresholds, origin and resolution before starting Gazebo. Use a map made in the same course. The launch always spawns the same simulated world. Loading a different map does not change the world.

The initial estimate is the known Gazebo spawn, in map coordinates. If the map uses a different origin, supply `initial_x`, `initial_y` in meters and `initial_yaw` in radians. These values seed localization and do not move the robot. To initialize manually, pass `set_initial_pose:=false`. As soon as the map appears, use **2D Pose Estimate** to click the actual spawn and drag in the direction the robot faces. Aim to do this within a minute, before the global costmap times out. Check scan alignment before choosing a goal.

## Check a running session

The shortcut uses ROS domain 45 and Gazebo partition `amir_saved_map`. Keep other processes off that domain. From another terminal in the same workspace, check that AMCL and Nav2 are active.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=45 GZ_PARTITION=amir_saved_map
ros2 lifecycle get /amcl
ros2 lifecycle get /bt_navigator
ros2 topic echo /amcl_pose --once --qos-durability transient_local
```

If localization stalls, check `/scan`, `/odom` and the initial estimate. If RViz shows the wrong alignment, use **2D Pose Estimate** again while stationary. A bad pose can cause a wrong route. On a slow VM, `headless:=true` hides the Gazebo window while keeping RViz. The simulated laser still needs graphics support.

## Repeat the integration test

With the workspace built and sourced and ROS domain 89 free, run the following command.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
python3 src/amir_exploration/test/smoke_navigation.py
```

The test checks the map against the installed image, observes AMCL and TF, and verifies an east-room goal followed by a home goal sent on RViz’s `/goal_pose` topic. It compares the estimated pose to Gazebo odometry, checks that the robot stops at each goal and verifies the original files are unchanged. It does not test the physical encoders or motor controller.
