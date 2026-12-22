# From a joystick reading to four motor commands

[Workspace](../README.md) · [Hardware connections](hardware.md) · [Wheel tests](../src/amir_hardware/test/test_kinematics.py)

## Command path

```mermaid
flowchart LR
    J[Joystick driver] -->|/joy| T[Axis mapping]
    T -->|/cmd_vel| K[Inverse kinematics]
    E[External velocity source] -->|/cmd_vel| K
    K --> N[Scale four rates together]
    N --> P[GPIO PWM pairs]
    P --> D[Motor drivers]
```

Run one command source at a time. The motor controller subscribes directly to `/cmd_vel` and has no command arbitration. Set `use_joy:=false` when another node publishes velocity.

The [joystick mapper](../src/amir_teleop/amir_teleop/mapping.py) multiplies axis 1 by 0.5 for forward velocity and axis 0 by 1.0 for yaw. With the default settings, `[0.25, 1.0]` requests 0.5 m/s forward and 0.25 rad/s counterclockwise. A missing or nonfinite selected axis produces a zero command. The joystick does not currently command sideways motion.

## Wheel kinematics

The [controller](../src/amir_hardware/amir_hardware/kinematics.py) uses body coordinates. Positive x points forward, positive y points left, and positive yaw turns left. The four rows below follow the order of the GPIO pairs in [hardware.yaml](../src/amir_hardware/config/hardware.yaml). Confirm physical wheel placement and polarity on the chassis before assigning corners to channels.

```text
turn = (lx + ly) × yaw_rate

channel 1 = (vx − vy − turn) / radius
channel 2 = (vx + vy + turn) / radius
channel 3 = (vx + vy − turn) / radius
channel 4 = (vx − vy + turn) / radius
```

With distances in meters, linear velocities in m/s and yaw rate in rad/s, the results are wheel angular rates in rad/s. The signs assume the wheel arrangement encoded in the original controller. Different roller angles and orientations can require a different matrix.

| Requested body motion | 1 | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: |
| Forward | + | + | + | + |
| Left | − | + | + | − |
| Counterclockwise | − | + | − | + |
| Forward and left at equal speeds | 0 | + | + | 0 |

For example, a diagonal command of `vx = vy = 0.033 m/s` with zero yaw and a 0.033 m wheel radius produces `[0, 2, 2, 0]` rad/s. All rates are divided by the larger of 1 and the peak absolute rate. That gives `[0, 1, 1, 0]`, so channels 2 and 3 request full forward duty.

This is open-loop control. The original normalization preserves wheel ratios but saturates at a peak of 1 rad/s. Doubling an already saturated command produces the same PWM output. The requested speed cannot be interpreted as measured chassis speed.

## Sensing and navigation

| Component | Current behavior | What remains |
| --- | --- | --- |
| LiDAR | Bringup requests the RPLIDAR driver on `/dev/ttyUSB0`. RViz displays `/scan` in the sensor frame. | Measure the mounting pose and publish the transform from `base_link` to `laser_frame`. |
| Encoders | The publisher sends stationary `/wheel/odom` messages at 10 Hz. | Read actual ticks, estimate motion and publish a live `odom` to `base_link` transform. |
| Mapping | The SLAM launch file starts the synchronous SLAM Toolbox node. | Configure and activate it with real scans and transforms, then save a map. |
| Navigation | The Nav2 launch file starts the behavior tree navigator. | Configure planning, control, localization, costmaps and lifecycle management. |

## Simulation boundary

The [planar demo](../src/amir_simulation/worlds/planar.sdf) receives `/sim/cmd_vel` through a one-way ROS-to-Gazebo bridge. It uses ideal velocity control in zero gravity. The marker and fixed wheel visuals show orientation. The wheel radius and offsets come from the controller defaults, while deck size and wheel width are illustrative. No motor, contact, encoder or LiDAR model participates in this demo.

The [SLAM simulation](simulation.md) adds a separate obstacle course, a simulated laser, pose-based odometry and a complete simulation transform tree. It uses the same isolated command topic. Its mapping configuration is independent of the physical robot launch and preserves the hardware defaults.

[Autonomous exploration](exploration.md) adds Nav2 and a frontier selector to the simulated SLAM session. The explorer sends one `NavigateToPose` goal at a time. Nav2 plans on `/map`, checks obstacles against `/scan` and sends `/sim/nav_cmd_vel` to a velocity smoother. The smoother publishes unstamped Twist messages on `/sim/cmd_vel`. The hardware navigation package and wheel controller do not participate.

The [mission checks](../src/amir_exploration/amir_exploration/mission.py) use the starting map pose and simulated odometry. A successful return action alone cannot trigger a save. The explorer verifies the final pose, observes a stationary interval and waits for a new SLAM map. It publishes the snapshot path only after both files are in place. The physical encoder publisher currently reports zero motion even if the wheels turn, so this check is simulation-only.
