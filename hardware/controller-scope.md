# AMIR simplified prototype architecture

[Requirements and harnesses](phase-7-requirements.md) · [Checks](phase-7-checks.csv) · [JLCPCB shortlist](controller-candidates.csv) · [Power review](kicad/power-review.md) · [Motion review](kicad/motion-review.md)

**Build one plug-in controller for one apartment robot.** JLCPCB assembles every component and connector. The first useful demonstration is a single wheel following a speed command and stopping when commands cease. That can be tested on a separate current-limited fixture without a battery, charger or finished chassis.

**Design status** · The [P0.5 KiCad project](kicad/AMIR-Prototype/README.md) covers motion, feedback, drive permission, the Pi and A1 interfaces and [three regulated supplies](kicad/AMIR-Prototype/README.md#switched-power-and-voltage-margins). Its 179 placements exclude battery protection, charging and external interlocks. Wheel and scanner permissions are held low. Keep [Rev A.3](kicad/rev-a3.md) unpowered with R803 and R814 absent and J901–J905 open. Hold layout, purchasing and fabrication.

## What belongs on the board

| Path | Decision | What stays outside |
|---|---|---|
| Motion | STM32 runs four speed loops, reads eight buffered encoder lines, current and battery voltage, and samples a fitted IMU. Evaluate two dual drivers with one fault signal per pair. | Four FIT0450 gearmotors with encoders and eight factory plugs |
| Navigation | Two separate serial interfaces with power-off protection. The MCU also gates scanner speed. | Pi 4B runs ROS 2 Jazzy, SLAM and Nav2. A1M8 sends scans directly to the Pi. |
| Stop | Hardware holds all wheel outputs disabled until armed. Firmware rejects stale or invalid commands. | Accessible master switch and independent propulsion cutoff |
| Power | Per-cell protection feeds a switched robot branch and a separate charging branch. Budget for independent logic, scanner and wheel supplies pending measurements. | Retail 2S LiPo, fuse near pack positive and premade leads |
| Charging | Dedicated USB-C port and standalone charger on the controller. Charge only with robot off. Charger selection blocked. | USB cable and supply. Both internal battery plugs stay connected. |
| Test and fit | Top-side probe pads, SWD, accessible disconnects and keyed plugs. Allow components on both sides. | Choose stacked or cabled Pi after checking mated height, bends, cooling and probe access. |

Leave out the dock, Compute Module carrier, custom battery and separate charge-complete logic. Use the selected charger's status output for activity if available. Carry over the **ability** to isolate loads for testing. The old five links, probe count and chassis resistor are specific to the reference design.

## First choices for the motion and sensing core

These four ICs and their immediate support parts are the most reusable portion of the design. The **24 placements** in the CSV's Core group include four ICs, one SWD connector and 19 passives. This subtotal excludes the drives, power conversion from the pack, external interfaces, charging and stop circuitry.

| Function | Part and JLCPCB code | Why it fits and what to add |
|---|---|---|
| Motion MCU | [STM32F411RET6](https://www.st.com/resource/en/datasheet/stm32f411re.pdf#page=60) · [C94355](https://jlcpcb.com/partdetail/C94355) | TIM2–5 count four quadrature encoders. TIM1 supplies four PWM channels. Use internal clock, internal watchdog, SWD and UART. Follow Fig. 17 and the single-VCAP package notes. Budget local bypass, bulk, analog, reset and 4.7 µF VCAP1 capacitors plus BOOT0 pull-down. Verify effective capacitance and UART timing. |
| Encoder input | [SN74LVC541APWR](https://www.ti.com/lit/ds/symlink/sn74lvc541a.pdf) · [C113281](https://jlcpcb.com/partdetail/C113281) | One 3.3 V buffer takes all eight 5 V A/B lines. Add 100 nF and a disable pull-up at reset. Enable after PB3 leaves debug mode. Verify encoder output type before deciding on any pull-ups. |
| IMU | [LSM6DSOTR](https://www.st.com/resource/en/datasheet/lsm6dso.pdf#page=34) · [C2655100](https://jlcpcb.com/partdetail/C2655100) | Fit at 0x6A. Two 100 nF capacitors and two shared I²C pull-ups. Use the gyro to observe turns when wheels slip. Verify axes and bias. This part sets the Standard PCBA service choice. |
| 3.3 V supply | [TLV75533PDBVR](https://www.ti.com/lit/ds/symlink/tlv755p.pdf#page=3) · [C404027](https://jlcpcb.com/partdetail/C404027) | Conditional on protected IN and EN, 5.5 V operating ceiling and 6 V absolute maximum. One 1 µF capacitor at each side, maintain effective capacitance above 0.47 µF. Check heat at actual MCU load. Keep the Pi's 3.3 V separate. |

## Control and feedback

- **Pi → MCU** · Reserve UART3 on BCM4/5 for USART6. One ROS bridge sends sequenced, integrity-checked wheel commands and receives time-stamped counts, currents, IMU, battery and faults. Publish measured `/wheel/odom`. The [legacy GPIO node](../src/amir_hardware/amir_hardware/motor_controller_node.py) drives BCM5/12/13 and must stay off. The existing encoder node publishes zeros. Firmware and the bridge remain to be built.
- **MCU → wheels** · Retain the [timer study](rev-a1-pins.csv) as a starting point. TIM2–5 decode four A/B pairs, TIM1 provides four duty cycles, ADC1 reads current and pack voltage, I²C1 serves the IMU, SWD stays available. Disable SWO and configure PB3 before enabling the encoder buffer. Check disconnected input bias, signed counts, ADC settling and unpowered injection on the selected circuit.
- **Pi ↔ A1M8** · Reserve UART5 on BCM12/13 at 115200 8N1. Verify the STC-A0278-R05 split harness, both returns, current-sensitive RX, idle levels and spin polarity against the adapter. TIM9 drives an independently gated, default-off spin command. The [USB test](../src/amir_bringup/launch/rplidar_a1.launch.py) cannot control it by changing the device name.

## Four wheel channels

**First choice for evaluation** · Two [TI DRV8411APWPR](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=12) dual bridges, [C22428260](https://jlcpcb.com/partdetail/C22428260). Each wheel has its own PWM, direction, current sense and chopping resistor. Both ICs share a reference. TI Table 8-1 and the dual brushed motor example on page 28 cover the application. The [FIT0450](https://www.dfrobot.com/product-1457.html) has a 2.8 A maximum stall figure. A driver's 4 A peak rating does not establish sustained two-channel capability.

- Each IC needs a local 100 nF bypass, at least 10 µF effective bulk, two current-setting resistors and a fault pull-up. The CSV budgets 22 µF nominal per package. Check bias loss and motor transients separately.
- **Current setting** · Trial a [10 kΩ upper](https://jlcpcb.com/partdetail/C25804) and [2 kΩ lower](https://jlcpcb.com/partdetail/C22975) divider on switched wheel power (VM), with 100 nF and 8.2 kΩ per current output. At 5.898 V this gives 0.983 V and approximately 0.599 A per wheel. [Check VREF during cutoff](battery-options.md#separate-charging-and-driving) before using motors.
- **Pair reporting** · Proposed mapping for the fixture is front (FL/FR) and rear (RL/RR). Give each nFAULT its own pull-up and MCU input. Capture each falling edge and report front, rear or both. If the source was missed, report an unknown drive fault. Keep the four measured currents and encoder counts separate. Confirm pairing against the harness before layout.
- **Common stop** · Either active-low fault must asynchronously clear the drive latch. The latch disables the second SN74LVC541A buffer, letting the drivers' input pull-downs select 00 on all four channels. Verify with the MCU stalled through repeated automatic retries. TI lists a 1.6 ms overcurrent retry interval. Capture the trip and show disable precedes retry. Also clear on wheel supply loss since nFAULT may release near zero volts.
- **Commands** · Use 10 for forward and 01 for reverse. Ramp to 00 coast on a normal stop. The 11 state only occurs during the reverse PWM off-phase. Check actual wheel polarity. Verify both channels wake after all four inputs on a package have stayed low. Scope zero and direction changes for unintended pulses. The [A.3 pin plan](rev-a1-pins.csv) needs a new IN1/IN2 mapping and two fault inputs. Its PH/EN waveform can command motion at zero speed.

The extra command buffer reduces the driver-side saving to **one IC** before other support changes. Core plus Drive trial counts 24 + 18 = 42 placements, including seven ICs. This subtotal excludes power stages, protection, charging, interfaces and stop logic. Verify torque, simultaneous channel heating, stop timing and current margin before selection.

**Fallback only.** Revisit four [DRV8243HQRXYRQ1](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf) ([C3040833](https://jlcpcb.com/partdetail/C3040833)) if the dual path fails testing or sourcing. Each has nFAULT and DRVOFF. The [reference circuit](kicad/AMIR-Rev-A3/wheels.kicad_sch) uses PH/EN. EN low brakes while enabled. Assert DRVOFF for high impedance. Verify the 30 µs wake acknowledgement with outputs disabled before arming. Recalculate the current network. A.3's 0.967 A nominal limit gives a [high-load example of 9.07 A](kicad/rev-a2.md) at 6.6 V and 85% efficiency, over the proposed 8 A input budget.

## Stop and restart behavior

| Event | Required response | Evidence before driving |
|---|---|---|
| Stop or direction change | Ramp to zero without changing polarity, then command 00. Await verified rest and a fresh request before reversing. | Scope both directions and measure coast distance. |
| Boot, reset, power loss, USB power present, cutoff opened, watchdog or any driver fault | Clear drive permission in hardware even with the MCU stalled. Opening the cutoff also physically interrupts wheel power while the Pi and scanner stay powered. | Capture disable through contact bounce, retained rail charge, automatic retry and partial power recovery. Sense the contact directly if voltage alone can miss an opening. |
| Pi loss, stale or corrupt command, invalid wheel feedback | MCU disables all drives and discards queued motion even while its watchdog is serviced. | Stop messages with the MCU running. Measure time to disable and coast distance before choosing speed and timeout limits. |
| Veto removed, Pi reconnects or power returns | Stay disarmed until faults clear, USB is unplugged, a fresh zero command is valid and a deliberate new arm edge arrives. | Hold the previous arm request high throughout recovery. No wheel may restart. |
| Scanner heartbeat lost, reset, watchdog trip or scanner rail loss | Withdraw spin permission independently of wheel state. Require a new scanner request after recovery. | Stall firmware with PWM running and interrupt scanner power separately. Confirm no restart over multiple watchdog cycles. |

Evaluate [SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) asynchronous clear and [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) gating for drive permission. The [STWD100NX](https://www.st.com/resource/en/datasheet/stwd100.pdf) output periodically releases during a stall. Feed watchdogs only from completed control work. Prove the STM32 independent watchdog resets the MCU before the earliest external release across tolerances. If stale PWM can survive a stall or rail recovery, retain a separate scanner inhibit until a fresh request. Reset supervision, bias and gating parts remain open.

## Power and USB-C

**Battery → protected terminals → two paths.** Study the [GNB50002S5A and HY2120-CB](battery-options.md#prototype-battery-choice) with a fused XT60 main lead and three-pin XH balance lead. Keep cell sensing and balancing on the battery side of the low-side cutoff. Connect the charger and switched robot loads to the protected terminals. Keep the robot off the charger's SYS pin. Require reverse-polarity protection and lock out both functions on a missing or invalid tap.

1. **Robot branch** · The master feeds logic, scanner and a separately interruptible wheel branch. P0.5 uses three [TPS56837RPAR](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=17) ([C22428366](https://jlcpcb.com/partdetail/C22428366)) with two [TPS259481AYWPR](https://www.ti.com/lit/ds/symlink/tps25948.pdf) switches. Follow Fig. 7-1 and Table 7-2. Evaluate 4.7 µH for setpoints above 5 V. Recheck effective capacitance, saturation, input and output caps, bootstrap, feedback, mode, enable and startup at each load.
2. **Charging branch** · **No approved charger.** The [direct MP2672 midpoint path](battery-options.md#balance-connection) can bypass cutoff and violate its pin limit. HY2120-CB protects cells but does not balance them. Resolve balancing, USB source limits, charge current, cell limits, pack-contact temperature and permission for installed charging before buying a pack. Prove isolation with simulated cells able to sink current. Keep charging disabled. The old 8.2 V target applies only to Rev A.

| Planning rail | Carry forward from the review |
|---|---|
| Logic 5.109 V | U802 feeds all three loads together. The [precision cutoff](kicad/AMIR-Prototype/README.md#voltage-limits-and-motor-stops) has just 4 mV static margin at the latest trip. The [P0.5 review](kicad/reviews/p05-power/README.md) retains both cutoff channels. Check inrush, voltage drop, overvoltage trip and recovery with dummy loads first. |
| Scanner 5.208 V | Verify the [A1M8](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677814844000&version=1#page=11) core at 4.9–5.5 V, ≤50 mV ripple and up to 600 mA at startup. Check the 5–9 V spin supply separately. |
| Wheels ≈5.9 V | Place the physical cutoff before the wheel converter. Never feed the motors raw 8.4 V. Check [VM storage and braking](kicad/AMIR-Prototype/README.md#returned-energy-on-vm) through cutoff and logic loss. Measure coast, reversal and braking transients against 7.5 V. A.3 still requires its verified 1 Ω load. Its presence test can accept 47 Ω. |

**Can two converters suffice?** Try the core on filtered logic and spin on the regulated motor supply only if the wheel cutoff moves downstream of the split. Prove uninterrupted scans, no backfeed or exposure to braking spikes, safe energy absorption on the disconnected wheel side and adequate Pi voltage. The [shared Pi feed](kicad/AMIR-Prototype/README.md#switched-power-and-voltage-margins) leaves only 10.1 mV in the static example. Combine rails only if the complete circuit becomes simpler and passes those checks.

**Current is unresolved for both drive options.** Use [one load model](battery-options.md#separate-charging-and-driving) for both options at 6.6 V, 80% efficiency and the scanner counted once at the higher rail voltage. The old 1.133 A per-wheel case needs 9.76 A input. The dual trial at 0.709 A needs 7.83 A. The 8 A budget allows just 0.746 A per wheel before margin. Either driver choice needs a limit that preserves starting torque and leaves electrical margin. One hot protection example trips at 7.94 A. These are estimates. Measure simultaneous peaks, duration, wiring drop, heat and trip delay. Verify fuse and switch ratings. Stop driving before loaded converter inputs fall below 6.6 V or lose regulation, whichever comes first. Allow time for Linux shutdown.

## Assembly and next steps

The [catalog snapshot](controller-candidates.csv) records individual JLCPCB listings. Standard PCBA covers the IMU and [factory assembly](https://jlcpcb.com/help/article/pcb-assembly-faqs) of candidate connectors. Only five dual drivers were listed on 24 December 2026. Check repeated quantities, minimum lot, attrition, footprint and orientation at quote time. The shortlisted groups omit support parts and cannot be ordered as a complete board.

1. **Complete the interfaces and external inhibit.** Check factory two- and four-pin wheel plugs against JST XH and the A1 crossover against seven-pin PH. Resolve Pi mounting and verify [active-high UART buffers](https://www.ti.com/lit/ds/symlink/sn74lvc2g126.pdf) and the [scanner latch](kicad/AMIR-Prototype/README.md#pi-and-scanner-interfaces) across power transitions. Provide top access to ground, rails, reset, PWM, A/B, fault, enable, current, spin and UART signals.
2. **Test motion independently.** On a separate suitable fixture, verify default-off states and recovery without motors. Then test one restrained wheel under load at a reduced current limit, followed by all four raised. Record current, direction, counts, torque and stops. Verify scans with propulsion cut.
3. **Close power and fit before layout.** Resolve charging separately, verify protection and regulator margins, then reconcile the complete JLCPCB parts list and mated chassis model. Use the [verification record](phase-7-checks.csv) before proceeding to supervised floor tests and physical SLAM.

Run `python3 -B hardware/check_power.py` from the repository root for the shortlist and current estimates. The [reference checks](kicad/motion-review.md#reproduction-and-first-fixture-checks) apply only to A.3.
