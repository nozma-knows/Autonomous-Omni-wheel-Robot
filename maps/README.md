# Obstacle course maps

The [SLAM simulation](../docs/simulation.md) builds a fresh occupancy grid from laser scans. It does not preload a map. Each saved grid consists of a YAML file with the origin, resolution and thresholds, and a PGM image with the same base name. Keep the pair together so the relative image path resolves.

To save a run, pause [autonomous exploration](../docs/exploration.md#pause-and-resume) or press `k` during keyboard driving. Wait for the robot to stop and leave SLAM running. In a terminal with the same ROS domain as the simulation, run these commands from the workspace root.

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
