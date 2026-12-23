# Set up the AMIR simulation

[First mission](../README.md#run-your-first-mission) · [Manual driving](simulation.md) · [Exploration](exploration.md) · [Saved maps](saved-navigation.md)

Use Ubuntu 24.04 Desktop with ROS 2 Jazzy and Gazebo Harmonic. Run the commands in Bash inside Ubuntu. Simulation needs no physical robot, USB passthrough, joystick or Pi software.

## Prepare Ubuntu

1. On Apple Silicon, use an ARM64 guest. A starting allocation for UTM is four CPU cores, 8 GB of RAM and a 50 GB disk. Log in to the Ubuntu desktop and connect to the internet.
2. Follow the [ROS 2 Jazzy Ubuntu instructions](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html) to set the locale, enable Ubuntu Universe and configure the ROS package repository. Apply the recommended system updates before installing ROS.
3. Install the desktop and developer tools.

```bash
sudo apt update
sudo apt install -y git ros-jazzy-desktop ros-dev-tools
```

## Build the simulation

The clone command selects the default branch. When reviewing a branch, add `--branch BRANCH_NAME` after `git clone` to use the corresponding scripts. Clone onto the Ubuntu disk so colcon can create symlinks. If you already have a checkout, open a fresh terminal at its root and skip the clone and directory change.

```bash
git clone https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot.git
cd Autonomous-Omni-wheel-Robot
bash tools/setup.sh
```

Run [setup](../tools/setup.sh) as your regular user. It sources Jazzy, initializes rosdep if necessary, updates its index and installs missing dependencies with automatic confirmation. It may prompt for sudo. Dependencies include the Gazebo bridge, SLAM Toolbox, Nav2 and AMCL. The build covers only `amir_simulation` and `amir_exploration`. It starts no nodes.

Run `bash tools/setup.sh --check` to check the tools and dependencies without installing or building. If packages cannot be found, check the ROS repository configuration, run `sudo apt update` and retry setup. After changing ROS releases, use a fresh terminal and checkout to avoid stale workspace overlays.

## Start a session

From the repository root, choose **one** mode at a time. The [launcher](../tools/explore.sh) checks dependencies, runs an incremental build and sources the workspace in its own shell. It never installs packages.

| Goal | Command | What to expect |
| --- | --- | --- |
| [Explore and save](exploration.md) | `bash tools/explore.sh` | A new map grows, AMIR returns home and prints the saved path. |
| [Choose goals on live SLAM](exploration.md#choose-your-own-goals) | `bash tools/explore.sh explore:=false` | AMIR waits for a goal in RViz. |
| [Navigate the bundled map](saved-navigation.md) | `bash tools/explore.sh --saved-map destination:=east` | AMIR localizes and drives to the east room. |
| [Drive with the keyboard](simulation.md#start-mapping) | Follow the two-terminal guide | You drive while SLAM fills in the map. |

Press **Ctrl+C** in the launch terminal to stop. During autonomous exploration, [request a return](exploration.md#return-home-and-save) and wait for the saved path first if you need the map. Leave hardware bringup stopped.

## Graphics and VMs

The simulated laser requires OpenGL even with `headless:=true`. In UTM on ARM64, use the desktop defaults. Run `unset LIBGL_ALWAYS_SOFTWARE` if you previously forced software rendering, which can crash the laser renderer on this VM. To reduce load while retaining RViz, use `bash tools/explore.sh headless:=true`.

On other Linux hosts, `glxinfo -B` from the optional `mesa-utils` package shows the renderer and OpenGL version. Aim for OpenGL 3.3 or newer. On a display-less test host with Mesa, Xvfb and xauth installed, prefix a smoke test with `LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a`.

## Verify the simulation

After setup, stop interactive sessions. In an Ubuntu desktop terminal at the workspace root, run these tests one at a time. Each starts its own simulated world and shuts it down. Keep ROS domains 84, 85 and 89 free.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
python3 src/amir_simulation/test/smoke_slam.py
python3 src/amir_exploration/test/smoke_exploration.py
python3 src/amir_exploration/test/smoke_navigation.py
```

Expect scans and map growth, an early return with a readable map, then localization and a round trip to the east room. These checks use simulated odometry. See the [ROS workflow](../.github/workflows/ros.yml) for the automated tests.

## Reproduce a specific revision

Use the [milestone history](../CHANGELOG.md) to choose a commit. For example, the original Phase 6 merge predates the setup helper. In a new terminal with the [Ubuntu prerequisites](#prepare-ubuntu), use a separate directory to keep your current workspace intact.

```bash
git clone https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot.git amir-phase6
cd amir-phase6
git switch --detach 25afe8343eadc477528da222be296cf9aa2f1dd1
source /opt/ros/jazzy/setup.bash
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
    sudo rosdep init
fi
rosdep update
rosdep install --from-paths src/amir_simulation src/amir_exploration --ignore-src -y
bash tools/explore.sh --saved-map destination:=east
```

This pins the robot source. Ubuntu and ROS package versions can still change. For earlier releases follow the documentation in that checkout. The `v0.2.0` tag supports manual mapping only, and `v0.3.0` predates automatic return and saved-map navigation.
