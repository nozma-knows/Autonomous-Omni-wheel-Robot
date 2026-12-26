# Phase 7 | AMIR controller and chassis requirements

**Current work** · Use the [P1.0 schematic and holds](kicad/AMIR-P1/README.md), [simplified prototype architecture](controller-scope.md) and [stock component shortlist](controller-candidates.csv). JLCPCB must install every part, including connectors. The [A.3](kicad/rev-a3.md) circuit is a separate reference. Keep it on hold for layout, purchasing and powered tests.

**Charging requirement** · Provide a dedicated USB-C port accessible with the chassis closed. Charge with the robot off, the battery installed and all internal cables connected. Prefer a [standalone charging IC and USB-C port on the controller PCB](battery-options.md) with a standard retail 2S pack that includes cell protection and documented balance management. The [2s1pmj1 pairing is excluded](battery-options.md#charging-decision). Charging remains disabled.

**First milestone ·** Measure and control all four wheels on the bench, stop safely on a fault, then demonstrate measured forward, lateral and turning motion on the floor. Apartment exploration comes after these tests.

[A.2 engineering notes](kicad/rev-a2.md) · [A.3 JLCPCB snapshot](rev-a3-pcba.csv) · [Rev A component choices](rev-a-components.md) · [Pin plan](rev-a1-pins.csv) · [Hardware inventory](bom.csv) · [Verification record](phase-7-checks.csv) · [Existing wiring](../docs/hardware.md) · [Current wheel equations](../docs/architecture.md#wheel-kinematics)

## What we are keeping

Keep the Raspberry Pi 4 Model B, RPLIDAR A1, four DFRobot FIT0450 gearmotors with Encoder V2.0, and four wheels pending a geometry check. Keep Ubuntu 24.04 ARM64 and ROS 2 Jazzy as the software target. Prefer a removable, internally protected 2S LiPo or Li-ion pack. Charge it in place through the [controller’s USB-C port](#usb-c-charging). The Pi remains the onboard computer. The Mac and Ubuntu VM provide simulation and visualization.

**Controller** · One board integrates the four motor channels, encoder receiver, MCU, fitted IMU, direct A1M8 interface, charging and power. Keep the scanner USB adapter for bench tests only. Leave docking out. Target [one shared 5 V supply](controller-scope.md#power-and-usb-c) with a local 3.3 V regulator. Compare a stack and a cabled Pi using the actual connectors and cooling space.

**Still open.** Verify the proposed parts and pin assignments. Check [retail battery and charger compatibility](controller-scope.md#power-and-usb-c), measured motor limits, protection circuits, Pi power entry, connector fit and PCB outline. Fit the six-axis IMU and verify orientation, bias and vibration before fusing yaw rate. A Compute Module carrier remains outside the current draft.

**First three checks.** Use the real wheel and a factory harness against the latest chassis, characterize one protected encoder channel pair, then measure the logic and motor loads separately. These checks determine whether the assembly fits and which components can safely share it.

## Physical assembly

| Location | Assembly and service requirement |
|---|---|
| Upper deck | Center the A1 with a clear 360° scan plane. Route the harness down to an accessible keyed connector on the controller. Allow shelf removal without pulling on the sensor cable. |
| Electronics bay | Mount both boards securely. Check mated height and underside clearance in either arrangement. Allow room for the main buck, local 3.3 V regulator and charger. Provide access to USB, microSD, power controls, debug pads and connectors. Leave cooling space and keep switching currents away from the Pi antenna and IMU. |
| Chassis edge | Expose the controller’s USB-C port labeled **CHARGE** and a visible charge activity indication. Check both plug orientations, strain relief and wheel clearance with the decks installed. Distinguish the port from the Pi power input. |
| Underside | Retain the four motors. Hold the battery low and centered in a removable tray with positive retention. Allow removal without disturbing the wheels or pulling on leads. Check ground clearance, wheel sweep and cable abrasion. |

### Dimensions to reconcile in Fusion

All dimensions are in millimeters. The export predates the mostly screwless study. Select one current Fusion revision and mark the front, deck center and mounting datums before laying out the board.

| Evidence | Dimensions | Check before relying on them |
|---|---|---|
| Lower deck 3MF, `Prototype - lower chassis.3mf` | 160 × 180 deck, 4 plate thickness, 106 between motor supports | The supports extend 55 below the plate. Check the printed part and clips. |
| Lower deck and fit study | Four 4 × 12 through-slots centered at (±28, ±55) from deck center | Pass a real plug and latch through each slot. Widen, split or reroute any obstructed passage. |
| Existing mounting study | Pi hole spacing 58 × 49, post spacing 90 × 120, shelf 110 × 140, nominal bay height 40 | Measure usable height from deck top to lowest shelf obstruction, including fasteners and the A1 cable bend. |
| Earlier controller placeholder | 65 × 84 | Check mounting alignment, Pi port heights, plug removal, wire bends and airflow with a full-size mock-up. |
| Battery placeholder | 85 × 90 × 25 | Check the actual protected pack dimensions. The old GNB body is 53 × 81 × 20. Check lead exits, pouch clearance, retention and fuse. |

The height check must include standoffs, Pi PCB, actual board separation, controller PCB, tallest installed part or mated plug, bend clearance and assembly tolerance. Check components between boards for interference separately. A footprint that fits in plan view is insufficient.

## Electrical requirements

| ID | Requirement | Evidence or acceptance condition |
|---|---|---|
| P1 | Protect the pack with a suitable BMS, keyed connector, fuse close to pack positive, reverse-polarity protection and a DC-rated disconnect for the robot loads. Keep the onboard charger on the protected pack side of that switch. | Check installed charging instructions, cell limits, temperature protection and internal balance management. For any exposed midpoint, require safe shutdown on tap loss. Exclude the [direct MP2672 tap](battery-options.md#balance-connection). For P0.9 check [balance enable and open-tap voltages](battery-options.md#passive-cell-balancing) with both plug orders. Verify balancing with protection open and no alternate current path. Confirm pack limits, charger, balancing, connector, lead and fuse ratings against measured continuous and peak demand. |
| P2 | Give propulsion a separate, accessible hardware cutoff downstream of the master switch. Leave logic and LiDAR powered when propulsion is cut. | With the Pi unresponsive, the cutoff still removes drive power. A brief opening must clear permission even if the rail stays charged. Releasing it cannot restart motion. Measure coast distance before choosing floor speed limits. |
| P3 | Protect the 6 V motors across the usable pack range, including 8.4 V at the input. Allow for returned energy during stopping and loss of logic power. | [DFRobot](https://www.dfrobot.com/product-1457.html) specifies 3–7.5 V motor operation. Use a switched branch of the common 5 V supply. Reduced speed and torque are acceptable. Keep braking energy within all load limits. Do not apply raw full-pack voltage to the motors. Current limiting alone does not set the voltage. |
| P4 | Supply clean 5 V logic and encoder power plus regulated 3.3 V MCU power. Use a common reference with motor returns routed away from the Pi header. Include local decoupling, bulk capacitance and transient protection. | Protect every logic consumer including encoders and the LDO. Verify headroom, ripple, drop and temperature at full and low pack voltage with Pi load, A1 startup and simultaneous motor starts. No Pi undervoltage, resets or scan dropouts. |
| P5 | Select one protected Pi supply path and prevent backfeeding during normal operation, USB debugging and power sequencing. | Header power is provisional. Verify contact current, protection and voltage at the Pi. Do not power the Pi through its own USB-C port while feeding its 5 V header. Monitor battery voltage under load and allow a controlled stop and Linux shutdown before BMS cutoff. |
| P7 | Keep the Pi at 4.90–5.25 V and A1 spin at 5–9 V. Keep the A1 core at 4.90–5.50 V with ≤50 mV ripple through startup, load changes, motor transients and recovery. | The owner accepts possible Pi and LiDAR damage from a catastrophic internal buck failure on this prototype. This exception covers only that failure. Retain short and overcurrent protection, reverse blocking, polarity protection and all battery and charging safeguards. [Voltage review](kicad/AMIR-Prototype/README.md#voltage-limits-and-motor-stops) |
| E1 | Supply four encoders at 5 V. Receive eight A/B signals through inputs that safely accept the measured levels. | On the tested encoder, both channels ranged from about 4.7 mV to 5 V. Never route them directly to [Pi GPIO](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio). Keep the 3.3 V SN74LVC541A level shifter for all eight channels. |
| E2 | Independently control speed and direction, limit current and measure current and rotation for each wheel. Pair-level driver fault reporting is accepted. Either fault must stop all four drives until deliberately rearmed. Use a common default-off hardware inhibit and STM32 fault handling. | The vendor lists 2.8 A maximum stall current per motor. Four times that is 11.2 A at the motors, a fault estimate only. Size the battery side separately using rail voltages, converter losses, limits and measured transients. Verify thermal performance with all channels active. |
| E3 | Prove the MCU has enough simultaneous peripherals and safe pin states. | Check four quadrature counters, four independent drive PWM outputs, A1 motor control, direction, enable, fault inputs, four current measurements, battery sensing, UART, SWD and the IMU interface in one package. Include programming access and labeled rail, ground and signal test points. |

**Power budget.** Start with the [shared supply screen](controller-scope.md#power-and-usb-c). Estimate pack amps as total output watts divided by efficiency and loaded input volts. Include the scanner once. Measure inrush, idle, mapping, sustained driving and simultaneous starts. Record loaded voltage, peak duration, thermal limits and shutdown headroom. Use a controlled load for fault tests.

Evaluate [two DRV8411A dual drivers](controller-scope.md#four-wheel-channels) first. Keep separate fault inputs. Check automatic retries, watchdog reset time, cutoff recovery, IN1/IN2 mapping, current limits and thermal margins before layout.

## USB-C charging

**Rev A.2 and A.3 require R803 and R814 absent.** The [8.20 V / 1.024 A design target](battery-and-charging.md#usb-c-charge-profile) requires written pack compatibility and simulator tests. The following describes the intended commissioned behavior. See [charger release conditions](kicad/rev-a2.md#usb-c-charging).

Plug a compatible USB power supply into **CHARGE** with the battery installed. Charging and status indication must work with the robot switched off and the Pi and motion firmware stopped. The proposed design allows charging only with the robot power switch off so the loads are isolated. For service, unplug USB and disconnect the pack.

- **C1 · USB source.** With the robot off, detect the advertised current, limit input draw accordingly, block reverse current and suspend charging on an inadequate supply. Verify the actual source, cable and charge rate. A.3 assumed 5 V, 3 A CC and DCP detection. Recheck these against the selected charger.
- **C2/C4 · Pack safety.** Charge only through the protected terminals. Verify cell limits, termination, balancing, pack-contact temperature and fault lockout. Inhibit charging with the master on, missing pack, invalid exposed tap, unsafe cell or invalid temperature. Check chassis temperatures and both plug orders if a balance plug exists. Show charger activity directly if supported. A dark LED alone cannot establish full charge.
- **C3 · Drive interlock.** Hardware must inhibit propulsion whenever a USB source is detected, including at boot, full charge and charger fault. Keep the independent propulsion cutoff effective. Loss of USB power must leave the drives disarmed. Require cable removal and deliberate rearming before driving, since an unpowered cable may be electrically undetectable.

## Direct A1 interface

- **L1 · Electrical.** The photographed A1M8 board is marked STC-A0278-R05. Match that revision to the factory harness and data sheet. Confirm supply pins, returns, UART levels and motor-control polarity before assigning pins. Provide filtered, regulated power for the sensor and spin motor with startup margin. Protect the Pi UART and verify both directions are safe during power sequencing.
- **Data.** Reserve Pi UART5 (BCM12/13) for scans at 115200 8N1 and UART3 (BCM4/5) for the MCU. P1.0 uses BCM17 on J8.11 as PI_READY after both ports idle high. Verify [header mapping and restart behavior](kicad/AMIR-P1/README.md#reading-the-drawing) with the Pi serial console disabled on those ports.
- **L2 · Spin control.** The [Slamtec SDK](https://github.com/Slamtec/rplidar_sdk#start-spinning-motor) uses DTR on the USB adapter to control the A1 motor. Changing the ROS serial port alone cannot replace this function. Use STM32 PA2/TIM9 firmware to drive the verified motor-control input with a hardware default of off. Keep power separate from the control pin. Coordinate spin-up and shutdown with the ROS driver, independently of propulsion arming. Stop on heartbeat loss. Prevent automatic restart after watchdog release, reset or scanner supply recovery.

## Harness and connector inventory

Label both ends of every wheel bundle **FL, FR, RL, RR** relative to the robot’s marked front. Verify the mating face, pin 1, polarity, pitch, wire gauge, current rating, routed length and service slack before assigning footprints. Signal lists below do not specify pin order.

| Route | Quantity | Contents |
|---|---:|---|
| Controller to wheels | 4 pairs of plugs | Each wheel needs a two-wire motor pair and four encoder wires for 5 V, ground, A and B. Eight plugs, 24 conductors total. Retain factory JST cables where possible. |
| USB supply to controller | 1 detachable USB-C cable | External charging access with the chassis closed. |
| Pack to controller | Prefer one keyed power plug | Fused protected terminals. Verify the exact pack, temperature sensing and polarity. The [P0.9 GNB trial](battery-options.md#prototype-battery-choice) instead needs both main and balance leads and remains isolated. |
| Controls and sensing | Master and independent wheel cutoff | Switch loads downstream of protection. Include cutoff feedback, charging permission and a separate pack temperature probe as required. |
| Controller to Pi | Header or keyed cable | One protected feed, common ground and two 3.3 V serial links. Keep reserved pins free. |
| A1 to controller | 1 split harness and keyed crossover | Core and spin power, returns, UART TX/RX and motor control. Verify the [reference crossover](kicad/rev-a2.md#a1m8-cable) before reuse. |
| Service | As selected | Accessible isolation, SWD and top-side probe pads. Avoid driving shared serial lines or powering the board through debug pins. |

**A.3 only** · Keep its XT30/J101, J202 thermistor, J801 isolated master-off and pack-seated contacts, J901–J905 links and guarded 1 Ω J301 load requirements. See the [reference harnesses](battery-and-charging.md#harness-and-switches). Never plug the proposed LiPo into A.3.

Restrain every harness clear of rollers, encoder magnets and tray travel. Twist motor pairs and separate them from encoder and LiDAR wiring. A wheel must disconnect independently without desoldering.

## Motion and software contract

- **MCU.** Default to disabled in hardware at boot, during reset and after faults. Require fresh zero speed and a new arm edge after every inhibit. See the [restart rules](controller-scope.md#stop-and-restart-behavior). Enforce speed, acceleration and current limits. Use the STM32 independent watchdog for stalls and a separate firmware deadline on fresh wheel commands. On link loss, invalid commands or a latched drive fault, disable all drives and require deliberate rearming. Establish and record timeout and stopping-distance limits before floor tests.
- **Pi.** Run one ROS 2 hardware bridge in place of the current direct GPIO driver. Convert body commands to signed wheel rates in rad/s using the verified wheel arrangement. Exchange framed commands and feedback with sequence numbers and integrity checks. Report timestamped counts, speeds, current, battery voltage, drive state and faults. Reject stale feedback. Never run two motion command sources together.
- **Calibration.** [DFRobot](https://www.dfrobot.com/product-1457.html) lists 960 pulses per gearbox output revolution. Measure signed counts over multiple turns in both directions using the chosen decoding mode. The [current defaults](../src/amir_hardware/config/hardware.yaml) of 360 ticks, 33 mm radius and 180/140 mm offsets are unverified. Confirm roller angles and axle layout permit lateral motion before using the [existing equations](../docs/architecture.md#wheel-kinematics).
- **ROS integration.** Publish measured wheel odometry on `/wheel/odom`. Provide one authoritative `/odom` and `odom → base_link` transform, plus the measured `base_link → laser_frame` transform. SLAM or AMCL owns `map → odom`. Keep Gazebo’s `/sim/cmd_vel` isolated. The current placeholder odometry cannot verify a physical stop.

## Review sequence

Use the [verification record](phase-7-checks.csv) for measured values, component references, test conditions and results. Keep unknowns open until evidence is recorded.

1. **Before schematic approval ·** Confirm chassis revision and wheel geometry, identify connectors and encoder interfaces, match the USB-C charger to the protected pack, set power and fault limits, and validate the selected bridge interface. Complete the MCU and Pi pin allocations, including both serial links and A1 spin control.
2. **Before layout ·** Check power and fault limits, package escape, braking energy handling, cable mapping and all mated clearances with a physical mock-up. Reserve probe and service access. Use a fixture for unresolved power-stage risks where possible. Record tests that require the assembled prototype as explicit bring-up holds.
3. **Before fabrication ·** Fit the populated board STEP model into the current assembly. Check cable routes and access. Review schematic, power paths, thermal margins and PCB design rules.
4. **Prototype bench ·** Use a separate current-limited fixture without a battery. Check the disable and restart behavior first with no motors, then one restrained wheel before simultaneous loads. Keep the charger isolated until separately qualified.
5. **Before floor operation ·** Test with wheels raised and a reachable cutoff. Demonstrate safe boot, Pi reboot, link loss, MCU reset, encoder failure, low battery, cutoff and rearming. Then verify low-speed travel and stops under supervision in a clear, bounded area. Assess stairs, drops and obstacles below the LiDAR plane before apartment autonomy.
