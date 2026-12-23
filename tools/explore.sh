#!/usr/bin/env bash
# Build and watch the obstacle course from a local ROS Jazzy workspace.
set -eo pipefail
cd "$(dirname "$0")/.."
if [[ ! -r /opt/ros/jazzy/setup.bash ]]; then
    echo 'Run this in the Ubuntu 24.04 guest with ROS 2 Jazzy installed.' >&2
    exit 1
fi
source /opt/ros/jazzy/setup.bash
if ! command -v colcon >/dev/null || ! command -v rosdep >/dev/null; then
    echo 'Install ros-dev-tools in Ubuntu and initialize rosdep. See docs/simulation.md.' >&2
    exit 1
fi
launch_file=autonomous_exploration.launch.py
export ROS_DOMAIN_ID=44 GZ_PARTITION=amir_mission
check_args=(--skip-keys nav2_amcl)
if [[ ${1:-} == --saved-map ]]; then
    shift
    launch_file=saved_map_navigation.launch.py
    export ROS_DOMAIN_ID=45 GZ_PARTITION=amir_saved_map
    check_args=()
fi
if ! rosdep check --from-paths src/amir_simulation src/amir_exploration --ignore-src "${check_args[@]}"; then
    echo 'Check the errors above. For missing dependencies, run in this workspace:' >&2
    echo 'source /opt/ros/jazzy/setup.bash' >&2
    echo 'rosdep update' >&2
    echo 'rosdep install --from-paths src/amir_simulation src/amir_exploration --ignore-src -y' >&2
    echo 'Then retry bash tools/explore.sh.' >&2
    exit 1
fi
colcon build --packages-up-to amir_exploration --symlink-install
source install/setup.bash
exec ros2 launch amir_exploration "$launch_file" "$@"
