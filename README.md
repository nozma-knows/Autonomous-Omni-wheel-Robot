# AMIR · Autonomous Omni-Wheel Robot

[![ROS 2 build and tests](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/actions/workflows/ros.yml/badge.svg)](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/actions/workflows/ros.yml)

AMIR is a ROS 2 project for a four-wheel omnidirectional robot. In Gazebo, AMIR can strafe through a doorway without turning. It explores an unknown course using simulated LiDAR, builds a map, returns home and saves the map for future trips.

![Gazebo obstacle course beside the live LiDAR scan and growing occupancy grid in RViz](docs/images/amir-slam.png)

*Mapping the 10 m × 10 m course in Ubuntu. Orange points are laser returns. White cells mark free space, black cells mark obstacles and gray-green cells are still unknown.*

## Run your first mission

Use **Ubuntu 24.04 Desktop, ROS 2 Jazzy Desktop, Git and ros-dev-tools**. For a fresh machine or an Apple Silicon VM, start with [Ubuntu setup](docs/setup.md). No robot, USB devices or prebuilt map are required. If you already have this checkout, run just the last two commands from its root.

```bash
git clone https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot.git
cd Autonomous-Omni-wheel-Robot
bash tools/setup.sh
bash tools/explore.sh
```

Setup installs missing simulation dependencies and builds the two simulation packages. Run it once. The launcher opens Gazebo and RViz. Look for the green home arrow, purple exploration goal and blue route. AMIR chooses new goals as the map grows.

**Wait for the saved map path before pressing Ctrl+C.** The mission writes a new `map.yaml` and `map.pgm` together under [maps/](maps/README.md). To finish early, [request a return home](docs/exploration.md#return-home-and-save). Interrupting the process skips the automatic save.

## Navigate a saved map

Stop the previous session first. This example uses the bundled course map, so you can try it immediately after setup.

```bash
bash tools/explore.sh --saved-map destination:=east
```

Watch for `Nav2 reached east`. Use **2D Goal Pose** in RViz to choose another destination, or [load your own map](docs/saved-navigation.md#use-your-own-phase-5-map) on the next launch.

![AMIR following the west route on a previously saved map in RViz](docs/images/amir-saved-navigation.png)

*The west preset on the bundled map. The blue path crosses the doorway and orange scans line up with the walls.*

## Project status

| Phase | Capability | Status |
| --- | --- | --- |
| 1–2 | [Planar motion and keyboard mapping](docs/simulation.md) | Working in Gazebo |
| 3–4 | [Nav2 goals and autonomous exploration](docs/exploration.md) | Working in Gazebo |
| 5 | [Return home and save a map](docs/exploration.md#return-home-and-save) | Working in Gazebo |
| 6 | [AMCL localization and saved-map navigation](docs/saved-navigation.md) | Working in Gazebo |
| 7 | [Controller PCB, chassis and encoder integration](hardware/README.md) | In progress |
| 8 | Autonomous exploration on the physical robot | Proposed |
| 9 | Automatic docking | Proposed |

**Physical hardware is still in development.** Gazebo uses ideal odometry. The physical encoder node reports zero motion and the legacy GPIO controller has no command timeout. Keep it disconnected from the Rev A board.

**Rev A.2 is on hold for layout, fabrication and power-up.** Review the [schematic PDF](hardware/kicad/reviews/AMIR-Rev-A2-review.pdf), [bench plan](hardware/kicad/rev-a2.md), [Phase 7 requirements](hardware/phase-7-requirements.md) and [verification checklist](hardware/phase-7-checks.csv).

## Guides and checks

- [Ubuntu setup and troubleshooting](docs/setup.md) · [Architecture and ROS packages](docs/architecture.md) · [Milestone history](CHANGELOG.md)
- [Pause or resume exploration](docs/exploration.md#pause-and-resume) · [Measure map coverage](docs/exploration.md#check-a-completed-run-against-the-course)
- [RPLIDAR A1 sensor-only test](docs/hardware.md#lidar-check) · [Joystick test without motors](docs/bench.md#try-the-joystick-mapping-without-hardware) · [Bench safety](docs/hardware.md#before-a-bench-test)

From the repository root, run the documentation check with Python 3 and the offline test suite with pytest 7 or later. ROS callback tests need a sourced ROS installation.

```bash
python3 tools/check_docs.py
python3 -m pytest -q
```

The [integration checks](docs/setup.md#verify-the-simulation) exercise Gazebo, SLAM and Nav2 on Ubuntu.

## License

[Apache License 2.0](LICENSE)
