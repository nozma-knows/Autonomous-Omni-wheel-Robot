# Phase 7 | AMIR controller and chassis requirements

**Status · [KiCad Rev A.2](kicad/rev-a2.md) under review. Hold layout, purchasing and powered tests. Hardware checks remain open.**

**First milestone ·** Measure and control all four wheels on the bench, stop safely on a fault, then demonstrate measured forward, lateral and turning motion on the floor. Apartment exploration comes after these tests.

[A.2 engineering notes](kicad/rev-a2.md) · [JLCPCB snapshot](rev-a2-pcba.csv) · [Rev A component choices](rev-a-components.md) · [Pin plan](rev-a1-pins.csv) · [Hardware inventory](bom.csv) · [Verification record](phase-7-checks.csv) · [Existing wiring](../docs/hardware.md) · [Current wheel equations](../docs/architecture.md#wheel-kinematics)

## What we are keeping

Keep the Raspberry Pi 4 Model B, RPLIDAR A1, four DFRobot FIT0450 gearmotors with Encoder V2.0, and four wheels pending a geometry check. Keep Ubuntu 24.04 ARM64 and ROS 2 Jazzy as the software target. Use a removable, protected 2S Li-ion pack. Charge it in place through the [controller’s USB-C port](#usb-c-charging). The Pi remains the onboard computer. The Mac and Ubuntu VM provide simulation and visualization.

**Rev A scope.** Connect the A1M8 split harness via a verified passive crossover to J906. Keep the USB adapter for bench tests only. Defer docking entirely. Rev A needs no dock input, charging contacts, reserved footprint or chassis cutout.

**Proposed controller Rev A.** Stack one motion controller on the Pi’s 40-pin header. An MCU handles the four encoders, speed control, current limits and fault handling. Aim to integrate four motor bridges to reclaim the space occupied by two L298N modules. Use the existing L298N boards for bench work. If the integrated power stage fails the space, heat or electrical checks, move it to a separate driver board and repeat the fit check. Plan separate onboard regulators for logic, scanner and drive. Keep the UBEC as a bench fallback only.

**Still open.** Verify the proposed parts and pin assignments. Confirm the customized pack, charge profile, measured motor limits, protection circuits, Pi power entry, connector fit and PCB outline. Fit the six-axis IMU and verify orientation, bias and vibration before fusing yaw rate. A Compute Module carrier remains outside the current draft.

**First three checks.** Use the real wheel and a factory harness against the latest chassis, characterize one protected encoder channel pair, then measure the logic and motor loads separately. These checks determine whether the proposed stack fits and which components can safely share it.

## Physical assembly

| Location | Assembly and service requirement |
|---|---|
| Upper deck | Center the A1 with a clear 360° scan plane. Route the harness down to an accessible keyed connector on the controller. Allow shelf removal without pulling on the sensor cable. |
| Electronics bay | Mount the Pi on standoffs, then stack the controller. Allow room for the onboard converters and charger. Provide access to USB, microSD, power controls, debug pads and connectors. Leave cooling space and keep switching currents away from the Pi antenna and IMU. |
| Chassis edge | Expose the controller’s USB-C port labeled **CHARGE** and visible charging, full and fault indicators. Check both plug orientations, strain relief and wheel clearance with the decks installed. Distinguish the port from the Pi power input. |
| Underside | Retain the four motors. Hold the battery low and centered in a removable tray with positive retention. Allow removal without disturbing the wheels or pulling on leads. Check ground clearance, wheel sweep and cable abrasion. |

### Dimensions to reconcile in Fusion

All dimensions are in millimeters. The export predates the mostly screwless study. Select one current Fusion revision and mark the front, deck center and mounting datums before laying out the board.

| Evidence | Dimensions | Check before relying on them |
|---|---|---|
| Lower deck 3MF, `Prototype - lower chassis.3mf` | 160 × 180 deck, 4 plate thickness, 106 between motor supports | The supports extend 55 below the plate. Check the printed part and clips. |
| Lower deck and fit study | Four 4 × 12 through-slots centered at (±28, ±55) from deck center | Pass a real plug and latch through each slot. Widen, split or reroute any obstructed passage. |
| Existing mounting study | Pi hole spacing 58 × 49, post spacing 90 × 120, shelf 110 × 140, nominal bay height 40 | Measure usable height from deck top to lowest shelf obstruction, including fasteners and the A1 cable bend. |
| Controller placeholder | 65 × 84 | Check mounting alignment, Pi port heights, plug removal, wire bends and airflow with a full-size mock-up. |
| Battery placeholder | 85 × 90 × 25 | The 73 × 70 × 20 reference pack leaves 36 total across the 106 gap when 70 wide. Check the actual wrapped pack including BMS and cable exit. |

The height check must include standoffs, Pi PCB, actual board separation, controller PCB, tallest installed part or mated plug, bend clearance and assembly tolerance. Check components between boards for interference separately. A footprint that fits in plan view is insufficient.

## Electrical requirements

| ID | Requirement | Evidence or acceptance condition |
|---|---|---|
| P1 | Protect the pack with a suitable BMS, keyed connector, fuse close to pack positive, reverse-polarity protection and a DC-rated disconnect for the robot loads. Keep the onboard charger on the protected pack side of that switch. | The flat 7 Ah Tenergy 31005-06 is the reference, subject to factory temperature sensing and balancing confirmation. Confirm pack limits, charger, balancing, connector, lead and fuse ratings against measured continuous and peak demand. |
| P2 | Give propulsion a separate, accessible hardware cutoff downstream of the master switch. Leave logic and LiDAR powered when propulsion is cut. | With the Pi unresponsive, the cutoff still removes drive power. Releasing it cannot restart motion. Measure coast distance before choosing floor speed limits. |
| P3 | Protect the 6 V motors across the usable pack range, including 8.4 V fully charged. | [DFRobot](https://www.dfrobot.com/product-1457.html) specifies 3–7.5 V motor operation. Prefer a regulated 6 V motor rail with a defined low-battery behavior and a path for braking energy. Do not apply raw full-pack voltage to the motors. Current limiting alone does not set the voltage. |
| P4 | Supply clean 5 V logic and encoder power plus regulated 3.3 V MCU power. Use a common reference with motor returns routed away from the Pi header. Include local decoupling, bulk capacitance and transient protection. | The 5 V/5 A UBEC produced 5 V with 9 V bench input. Verify headroom, ripple, drop and temperature at full and low pack voltage with Pi load, A1 startup and simultaneous motor starts. No Pi undervoltage, resets or scan dropouts. |
| P5 | Select one protected Pi supply path and prevent backfeeding during normal operation, USB debugging and power sequencing. | Header power is provisional. Verify contact current, protection and voltage at the Pi. Do not power the Pi through its own USB-C port while feeding its 5 V header. Monitor battery voltage under load and allow a controlled stop and Linux shutdown before BMS cutoff. |
| E1 | Supply four encoders at 5 V. Receive eight A/B signals through inputs that safely accept the measured levels. | On the tested encoder, both channels ranged from about 4.7 mV to 5 V. Never route them directly to [Pi GPIO](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio). Default to level translation. Omit it only after verifying the exact MCU pins, alternate functions, thresholds and unpowered behavior. |
| E2 | Independently drive, limit current, measure load and report faults for each motor. | The vendor lists 2.8 A maximum stall current per motor. Four times that is 11.2 A at the motors, a fault estimate only. Size the battery side separately using rail voltages, converter losses, limits and measured transients. Verify thermal performance with all channels active. |
| E3 | Prove the MCU has enough simultaneous peripherals and safe pin states. | Check four quadrature counters, four independent drive PWM outputs, A1 motor control, direction, enable, fault inputs, four current measurements, battery sensing, UART, SWD and the IMU interface in one package. Include programming access, status LEDs and labeled rail, ground and signal test points. |

**Power budget.** For each of idle, mapping, sustained driving and simultaneous starts, record the motor rail current, total 5 V load including peripherals, pack voltage under load and peak duration. For separate converters, estimate pack current as `(motor rail watts / motor converter efficiency + logic rail watts / logic converter efficiency + scanner watts / scanner efficiency) / loaded pack volts`, using converter efficiencies and counting each load once. Check the result against measurements at the lowest intended input voltage. The 2S pack can fall below the headroom needed for a 6 V buck converter. Choose a converter that regulates across the chosen range or define a higher low-battery stop threshold. Test current limiting with a controlled load instead of locking all four motors.

The [Rev A design](rev-a-components.md) pairs an STM32F411RET6 with four DRV8243HQRXYRQ1 bridges. Verify the [signal assignments](rev-a1-pins.csv), current limits and thermal budget before layout.

## USB-C charging

**Rev A.2 ships with R803 and R814 absent.** The 8.2 V candidate profile requires written pack compatibility and simulator tests. The following describes the intended commissioned behavior. See [charger release conditions](kicad/rev-a2.md#usb-c-charging).

Plug a compatible USB power supply into **CHARGE** with the battery installed. Charging and status indication must work with the robot switched off and the Pi and motion firmware stopped. The proposed design allows charging only with the robot power switch off so the loads are isolated. For service, unplug USB and disconnect the pack.

- **C1 · Input and charger selection.** Target a 5 V source advertising 3 A without requiring USB Power Delivery. Inhibit on lower advertisements for the first prototype. Detect the source’s advertised current, limit input draw accordingly and block reverse current into USB. Use an onboard charger capable of stepping 5 V up to the 2S charge voltage. Document minimum supply and cable ratings after measuring losses and charge time. If power is insufficient, limit or suspend charging safely.
- **C2 · Pack safety.** Charge through the pack’s protected terminals. Match the manufacturer’s constant-current and constant-voltage limits, termination and temperature range. Confirm cell balancing and pack temperature sensing. Inhibit charging on invalid temperature readings or an absent pack. Ensure system loads cannot mask charge termination. Validate temperatures inside the assembled chassis.
- **C3 · Drive interlock.** Hardware must inhibit propulsion whenever a USB source is detected, including at boot, full charge and charger fault. Keep the independent propulsion cutoff effective. Loss of USB power must leave the drives disarmed. Require cable removal and deliberate rearming before driving, since an unpowered cable may be electrically undetectable.

## Direct A1 interface

- **L1 · Electrical.** The photographed A1M8 board is marked STC-A0278-R05. Match that revision to the factory harness and data sheet. Confirm supply pins, returns, UART levels and motor-control polarity before assigning pins. Provide filtered, regulated power for the sensor and spin motor with startup margin. Protect the Pi UART and verify both directions are safe during power sequencing.
- **Data.** Route scans at 115200 baud to a dedicated Pi UART through the stacking header. Allocate a separate UART for the motion MCU. Verify both pin mappings work together with the Pi serial console disabled on those ports.
- **L2 · Spin control.** The [Slamtec SDK](https://github.com/Slamtec/rplidar_sdk#start-spinning-motor) uses DTR on the USB adapter to control the A1 motor. Changing the ROS serial port alone cannot replace this function. Have the MCU drive the verified motor-control input with a hardware default of off. Coordinate spin-up and shutdown with the ROS driver, independently of propulsion arming. Stop the scanner on loss of its control heartbeat.

## Harness and connector inventory

Label both ends of every wheel bundle **FL, FR, RL, RR** relative to the robot’s marked front. Verify the mating face, pin 1, polarity, pitch, wire gauge, current rating, routed length and service slack before assigning footprints. Signal lists below do not specify pin order.

| Route | Quantity | Contents |
|---|---:|---|
| Controller to wheels | 4 pairs of plugs | Each wheel needs a two-wire motor pair and four encoder wires for 5 V, ground, A and B. Eight plugs, 24 conductors total. Retain factory JST cables where possible. |
| USB supply to controller | 1 detachable USB-C cable | External charging access with the chassis closed. |
| Pack to controller | 1 harness | Keyed removable fused lead plus cell NTC and separate pack-seated contact. Confirm the pack’s charge and discharge connections before selecting the connector. |
| J801 charge permit | 1 isolated switch loop | Wire the master-off auxiliary and pack-seated dry contacts in series. Use a break-before-make master. Keep battery voltage off this loop. |
| Controller to robot loads | 1 switched branch | Feed the motor and logic supplies through the master switch. Leave the protected charging path live when switched off. |
| Switched branch to motor supply | On PCB | Route through the independent propulsion cutoff. Count any external cutoff wiring with the controls. |
| Switched branch to logic | On PCB | Add a dedicated Pi cable if power does not use the header. |
| Controller to Pi | 1 stacking header | Separate UARTs for the MCU and A1 with Pi-compatible 3.3 V signaling and common ground. Keep reserved header pins free. No loose GPIO jumpers. |
| A1 to controller | 1 split harness and keyed crossover | [J906 controller end](kicad/rev-a2.md#a1m8-cable), sensor and motor power, returns, UART TX/RX and motor control. |
| Controls and service | As selected | Include two switch loops, cutoff feedback, thermistor and debug access. Include clearance for J901–J905 shunts and SWD/UART access. |
| J301 brake load | 1 short twisted pair | Route to a guarded, heatsunk 1 Ω chassis resistor. Verify inductance, pulse rating and thermal clearance. |

Restrain every harness clear of rollers, encoder magnets and tray travel. Twist motor pairs and separate them from encoder and LiDAR wiring. A wheel must disconnect independently without desoldering.

## Motion and software contract

- **MCU.** Default to disabled in hardware at boot, during reset and after faults. Accept explicit arming and fresh commands only. Enforce speed, acceleration and current limits. Use a hardware watchdog and an independent stale-command timeout. On link loss, invalid commands or a latched drive fault, disable all drives and require deliberate rearming. Establish and record timeout and stopping-distance limits before floor tests.
- **Pi.** Run one ROS 2 hardware bridge in place of the current direct GPIO driver. Convert body commands to signed wheel rates in rad/s using the verified wheel arrangement. Exchange framed commands and feedback with sequence numbers and integrity checks. Report timestamped counts, speeds, current, battery voltage, drive state and faults. Reject stale feedback. Never run two motion command sources together.
- **Calibration.** [DFRobot](https://www.dfrobot.com/product-1457.html) lists 960 pulses per gearbox output revolution. Measure signed counts over multiple turns in both directions using the chosen decoding mode. The [current defaults](../src/amir_hardware/config/hardware.yaml) of 360 ticks, 33 mm radius and 180/140 mm offsets are unverified. Confirm roller angles and axle layout permit lateral motion before using the [existing equations](../docs/architecture.md#wheel-kinematics).
- **ROS integration.** Publish measured wheel odometry on `/wheel/odom`. Provide one authoritative `/odom` and `odom → base_link` transform, plus the measured `base_link → laser_frame` transform. SLAM or AMCL owns `map → odom`. Keep Gazebo’s `/sim/cmd_vel` isolated. The current placeholder odometry cannot verify a physical stop.

## Review sequence

Use the [verification record](phase-7-checks.csv) for measured values, component references, test conditions and results. Keep unknowns open until evidence is recorded.

1. **Before schematic approval ·** Confirm chassis revision and wheel geometry, identify connectors and encoder interfaces, match the USB-C charger to the protected pack, set power and fault limits, and resolve the controller versus separate driver decision. Complete the MCU and Pi pin allocations, including both serial links and A1 spin control.
2. **Before layout ·** Check power and fault limits, package escape, external brake mounting, cable mapping and all mated clearances with a physical mock-up. Reserve probe and service access. Use a fixture for unresolved power-stage risks where possible. Record tests that require the assembled prototype as explicit bring-up holds.
3. **Before fabrication ·** Fit the populated board STEP model into the current assembly. Check cable routes and access. Review schematic, power paths, thermal margins and PCB design rules.
4. **Prototype bench ·** Follow the [A.2 staged checks](kicad/rev-a2.md#bench-sequence-for-the-first-prototype). Verify one current-limited channel before simultaneous loads. Keep the charger isolated until separately qualified.
5. **Before floor operation ·** Test with wheels raised and a reachable cutoff. Demonstrate safe boot, Pi reboot, link loss, MCU reset, encoder failure, low battery, cutoff and rearming. Then verify low-speed travel and stops under supervision in a clear, bounded area. Assess stairs, drops and obstacles below the LiDAR plane before apartment autonomy.
