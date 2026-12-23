#!/usr/bin/env bash
# Prepare only the Gazebo and exploration packages. Never start a ROS node.
set -eo pipefail
cd "$(dirname "$0")/.."

usage() {
    echo 'Usage: bash tools/setup.sh [--check]'
    echo 'Default: initialize rosdep if needed, install simulation dependencies and build.'
    echo '--check: check prerequisites and simulation dependencies without installing or building.'
    echo 'Requires Ubuntu 24.04 with ROS 2 Jazzy Desktop and ros-dev-tools. See docs/setup.md.'
}

case "$#:${1:-}" in
    0:|1:--check) ;;
    1:--help|1:-h) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac

fail() {
    echo "$1 See docs/setup.md." >&2
    exit 1
}

[[ -r /etc/os-release ]] || fail 'Run setup inside Ubuntu 24.04.'
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || fail 'Run setup inside Ubuntu 24.04.'
[[ -r /opt/ros/jazzy/setup.bash ]] || fail 'Install ROS 2 Jazzy Desktop first.'
[[ -z ${ROS_DISTRO:-} || $ROS_DISTRO == jazzy ]] || fail 'Open a fresh Bash terminal without another ROS distribution sourced.'
source /opt/ros/jazzy/setup.bash
for tool in rosdep colcon ros2; do
    command -v "$tool" >/dev/null || fail "Missing $tool. Install ROS 2 Jazzy Desktop and ros-dev-tools."
done

packages=(--from-paths src/amir_simulation src/amir_exploration --ignore-src)
if [[ ${1:-} == --check ]]; then
    rosdep check "${packages[@]}" || fail 'Run bash tools/setup.sh to resolve missing dependencies.'
    exit 0
fi

(( EUID != 0 )) || fail 'Run setup as a normal user. It requests sudo only when needed.'
if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
    sudo rosdep init
fi
rosdep update
rosdep install "${packages[@]}" -y
colcon build --packages-up-to amir_exploration --symlink-install
echo 'Simulation built. Run bash tools/explore.sh from the repository root.'
