# Hardware connections

[Workspace](../README.md) · [Component list](../hardware/bom.csv) · [Controller configuration](../src/amir_hardware/config/hardware.yaml)

This reference describes the software defaults. The component list is a partial inventory inferred from the project and its interfaces. Verify it against the physical build before ordering parts or connecting power.

## Signal paths

```mermaid
flowchart LR
    L[2D LiDAR] -->|USB serial| R[ROS 2 host]
    J[Joystick] -->|joy_node| R
    R -->|pigpio| G[BCM GPIO]
    G -->|12 / 16| A[Driver channel 1]
    G -->|20 / 21| B[Driver channel 2]
    G -->|5 / 6| C[Driver channel 3]
    G -->|13 / 19| D[Driver channel 4]
```

The [motor node](../src/amir_hardware/amir_hardware/motor_controller_node.py) treats each consecutive pair of BCM GPIO numbers as forward and reverse PWM inputs. These are logic signals for a compatible motor driver. Never connect a motor directly to a GPIO pin.

| Channel | Forward BCM | Reverse BCM | Physical pins on a standard 40-pin Pi header |
| --- | ---: | ---: | --- |
| 1 | 12 | 16 | 32, 36 |
| 2 | 20 | 21 | 38, 40 |
| 3 | 5 | 6 | 29, 31 |
| 4 | 13 | 19 | 33, 35 |

Driver model, power supply, logic levels, grounding, enable lines, encoder wiring and wheel-to-channel assignments have not been verified. The diagram only covers signal routing. Consult the actual driver and board specifications for electrical connections.

## Before a bench test

1. Keep motor power disconnected. Verify the BCM numbers, driver input mode, polarity, and pin availability. Check that the Pi can connect to `pigpiod`.
2. Check the joystick output with the [hardware-free example](../README.md#try-the-joystick-mapping-without-hardware). Inspect `/cmd_vel` with the motor node stopped. Confirm neutral returns a zero twist.
3. Compare the configured 33 mm radius and 180 mm and 140 mm offsets with the chassis. Treat 360 ticks per revolution as an unverified setting. The current odometry node does not read the encoders.
4. Secure the chassis with all wheels clear. Provide an independent motor power cutoff. The controller has no command timeout, and even small commands can reach full duty. A lost publisher or stopped process does not guarantee a stop.
5. Check the [expected wheel signs](architecture.md#wheel-kinematics) against the actual wiring. Send a zero command and confirm the outputs have stopped before disconnecting control or lowering the robot.

## LiDAR check

The [bringup launch file](../src/amir_bringup/launch/bringup.launch.py) selects `/dev/ttyUSB0` and `laser_frame`. Verify both against the connected sensor. With its driver running, check the scan rate and open the installed RViz view.

```bash
ros2 topic hz /scan
# Stop the rate display with Ctrl+C, then open RViz.
rviz2 -d "$(ros2 pkg prefix --share amir_description)/rviz/view_config.rviz"
```

The grid is in meters. In the sensor frame, objects should move relative to the sensor as it turns. This check does not require odometry or a saved map.
