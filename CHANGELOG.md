# AMIR milestones

[Project home](README.md) · [Reproduce a revision](docs/setup.md#reproduce-a-specific-revision)

## Unreleased

- Added an Ubuntu simulation setup script, a dependency-only check and a guide for first-time users.
- Separated the simulation tutorials from the legacy GPIO bench instructions and added simulation setup checks to CI.

## Phase 7 hardware draft · 2026-12-23

[Merge 4e7f190](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/commit/4e7f1907012c0c35f1f78ef0c8a6bf37aabcd8ee) added [controller schematics through Rev A.2](hardware/README.md), review PDFs and offline verification. Layout, fabrication and power-up remain on hold.

## Phase 6 · 2026-12-22

[Merge 25afe83](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/commit/25afe8343eadc477528da222be296cf9aa2f1dd1) added [saved-map navigation](docs/saved-navigation.md) with AMCL, a bundled course map, named destinations and RViz goals.

## Phase 5 · 2026-12-22

[Merge 1067ffa](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/commit/1067ffa676b8f1b56449c8707436aa003cca933e) added [automatic return and map export](docs/exploration.md#return-home-and-save) after confirming the robot has stopped at home.

## v0.3.0 · Phases 3–4

[Release source](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/tree/v0.3.0) added Nav2 on a live SLAM map, autonomous frontier exploration, pause and resume, and an offline frontier selection test.

## v0.2.0 · Phases 1–2

[Release source](https://github.com/nozma-knows/Autonomous-Omni-wheel-Robot/tree/v0.2.0) includes the planar motion demo, the Gazebo obstacle course, manual SLAM, map export instructions and a standalone RPLIDAR A1 launch.
