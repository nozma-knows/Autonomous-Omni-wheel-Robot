# Obstacle course maps

The [SLAM simulation](../docs/simulation.md) builds a fresh occupancy grid from laser scans. It does not preload a map. Each saved grid consists of a YAML file with the origin, resolution and thresholds, and a PGM image with the same base name. Keep the pair together so the relative image path resolves.

[Phase 5](../docs/exploration.md#return-home-and-save) saves `map.yaml` and `map.pgm` in a new timestamped subdirectory here when AMIR returns home and stops. The `/exploration/saved_map` topic gives the YAML path.

[Saved-map navigation](../docs/saved-navigation.md) can load any complete Phase 5 map of this course by its YAML path. The default [YAML](../src/amir_exploration/maps/course/map.yaml) and [PGM](../src/amir_exploration/maps/course/map.pgm) are packaged with the ROS node so they also work from an installed workspace. That autonomous run reached 17 exploration goals and returned home. Its connected free floor coverage was 96.61%.

## Manual export

To save a run manually, pause [autonomous exploration](../docs/exploration.md#pause-and-resume) or press `k` during keyboard driving. Wait for the robot to stop and leave SLAM running. In a terminal with the same ROS domain as the simulation, run these commands from the workspace root.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
mkdir -p maps
cd maps
name="amir_obstacle_course_$(date +%Y%m%d_%H%M%S)"
ros2 run nav2_map_server map_saver_cli -f "$name" --fmt pgm \
  --ros-args -p use_sim_time:=true -p save_map_timeout:=10.0
ls -lh "$name.yaml" "$name.pgm"
```

The image records free, occupied and unknown cells. To continue the same SLAM session later, also save the pose graph while the mapper is still active.

```bash
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph \
  "{filename: '$PWD/$name'}"
```

## Autonomous obstacle course run

The [YAML](amir_autonomous_20261222_172953.yaml) and [PGM](amir_autonomous_20261222_172953.pgm) record a Gazebo run with the v0.3.0 exploration code on Ubuntu 24.04 ARM64. The run reached 15 of 16 selected goals. Nav2 aborted one goal after map-to-odom transform errors. The explorer continued, reached two more goals and reported no new reachable frontiers.

The [course check](../docs/exploration.md#check-a-completed-run-against-the-course) found 35,900 of 37,302 reference floor cells connected and free (96.24%). The map labeled 1,401 floor cells occupied and left one unknown. An occupied cell matched 99.22% of the reference boundary samples within 10 cm. The raw image also contains 4,504 free pixels outside the course, all disconnected from spawn. The image retains these artifacts for inspection. This is one run, and the launch always starts with a fresh map.
