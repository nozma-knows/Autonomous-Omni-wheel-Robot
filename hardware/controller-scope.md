# AMIR simplified prototype architecture

[Requirements and harnesses](phase-7-requirements.md) · [Checks](phase-7-checks.csv) · [JLCPCB shortlist](controller-candidates.csv) · [Power review](kicad/power-review.md) · [Motion review](kicad/motion-review.md)

**Build one plug-in controller for one apartment robot.** JLCPCB assembles every component and connector. The first useful demonstration is a single wheel following a speed command and stopping when commands cease. That can be tested on a separate current-limited fixture without a battery, charger or finished chassis.

**[P1.0 schematic](kicad/AMIR-P1/README.md)** · Use one [TPS568215 main supply](#shared-buck-selection). Use STM32 firmware for wheel commands, fault handling and scanner spin. Evaluate a stock pack with internal protection and balancing first. The drawing includes the new interfaces. Firmware and pack verification remain open. See the [P1.0 parts snapshot](kicad/AMIR-P1/parts.csv).

**Previous drawing** · The [P0.9 KiCad project](kicad/AMIR-Prototype/README.md) covers motion, feedback, drive permission, the Pi and A1 interfaces and [three regulated supplies](kicad/AMIR-Prototype/README.md#switched-power-and-voltage-margins). Its 223 placements include the battery, balancing and charger trials. Both positive paths remain open pending protection and interlocks. Wheel and scanner permissions are held low. Keep [Rev A.3](kicad/rev-a3.md) unpowered with R803 and R814 absent and J901–J905 open. Hold layout, purchasing and fabrication.

## What belongs on the board

| Path | Decision | What stays outside |
|---|---|---|
| Motion | STM32 runs four speed loops, reads eight buffered encoder lines, current and battery voltage, and samples a fitted IMU. Evaluate two dual drivers with one fault signal per pair. | Four FIT0450 gearmotors with encoders and eight factory plugs |
| Navigation | Two separate serial interfaces with power-off protection. STM32 controls scanner spin via PWM. | Pi 4B runs ROS 2 Jazzy, SLAM and Nav2. A1M8 sends scans directly to the Pi. |
| Stop | A common hardware inhibit defaults off. Firmware owns arming, timeouts, pair faults and recovery. | Accessible master switch and independent propulsion cutoff |
| Power | One main buck feeds separate branches for logic, scanner and wheels. Retain Pi eFuse, local 3.3 V and encoder level shifting. | Prefer a protected retail 2S pack with balance management, a fuse near pack positive and premade leads |
| Charging | [BQ25886 and FUSB303B](battery-options.md#standalone-usb-c-charger-selection) on P1.0 sheet 10. Charge only with robot off. P0.9 remains disabled. | USB cable and supply. Leave the installed pack connected. |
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
- **Pi ↔ A1M8** · Reserve UART5 on BCM12/13 at 115200 8N1. Verify the STC-A0278-R05 split harness, both returns, current-sensitive RX, idle levels and spin polarity against the adapter. Use STM32 PA2/TIM9 for CTRL_MOTO with a default-off bias. Verify polarity, 3.3 V drive, internal pull-ups and power-off leakage first. The pin carries a control signal only. P1.0 removes U603 and U602. Keep U601 for UART electrical protection. Firmware can drive its enable after both ends are ready, with a hardware default of disabled. Check scanner power recovery for stale PWM. The [USB test](../src/amir_bringup/launch/rplidar_a1.launch.py) cannot control it by changing the device name.

## Four wheel channels

**First choice for evaluation** · Two [TI DRV8411APWPR](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=12) dual bridges, [C22428260](https://jlcpcb.com/partdetail/C22428260). Each wheel has its own PWM, direction, current sense and chopping resistor. Both ICs share a reference. TI Table 8-1 and the dual brushed motor example on page 28 cover the application. The [FIT0450](https://www.dfrobot.com/product-1457.html) has a 2.8 A maximum stall figure. A driver's 4 A peak rating does not establish sustained two-channel capability.

- Each IC needs a local 100 nF bypass, at least 10 µF effective bulk, two current-setting resistors and a fault pull-up. The CSV budgets 22 µF nominal per package. Check bias loss and motor transients separately.
- **Current setting** · Trial a [10 kΩ upper](https://jlcpcb.com/partdetail/C25804) and [2 kΩ lower](https://jlcpcb.com/partdetail/C22975) divider on switched wheel power (VM), with 100 nF and 8.2 kΩ per current output. At 5.1546 V this gives 0.859 V and approximately 0.524 A per wheel before wiring drop. [Check VREF during cutoff](battery-options.md#separate-charging-and-driving) before using motors.
- **Pair reporting** · Proposed mapping for the fixture is front (FL/FR) and rear (RL/RR). Give each nFAULT its own pull-up and MCU input. Capture each falling edge and report front, rear or both. If the source was missed, report an unknown drive fault. Keep the four measured currents and encoder counts separate. Confirm pairing against the harness before layout.
- **Common stop** · Keep one default-disabled output buffer (U303) across all eight inputs. Its disabled state lets the drivers pull all inputs to 00 even if PWM timers are running. Use the STM32 independent watchdog to force reset on stalled control work. Test the bias through reset and partial power. Keep an independent USB veto and physical wheel cutoff. P1.0 removes the latch and fault gates. U304 conditions the USB and switch signals. Check [rearming after brief interruptions](kicad/AMIR-P1/README.md#switches-and-motor-inhibit).
- **Commands** · Use 10 for forward and 01 for reverse. Ramp to 00 coast on a normal stop. The 11 state only occurs during the reverse PWM off-phase. Check actual wheel polarity. Verify both channels wake after all four inputs on a package have stayed low. Scope zero and direction changes for unintended pulses. The [A.3 pin plan](rev-a1-pins.csv) needs a new IN1/IN2 mapping and two fault inputs. Its PH/EN waveform can command motion at zero speed.

The extra command buffer reduces the driver-side saving to **one IC** before other support changes. Core plus Drive trial counts 24 + 18 = 42 placements, including seven ICs. This subtotal excludes power stages, protection, charging, interfaces and stop logic. Verify torque, simultaneous channel heating, stop timing and current margin before selection.

**Fallback only.** Revisit four [DRV8243HQRXYRQ1](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf) ([C3040833](https://jlcpcb.com/partdetail/C3040833)) if the dual path fails testing or sourcing. Each has nFAULT and DRVOFF. The [reference circuit](kicad/AMIR-Rev-A3/wheels.kicad_sch) uses PH/EN. EN low brakes while enabled. Assert DRVOFF for high impedance. Verify the 30 µs wake acknowledgement with outputs disabled before arming. Recalculate the current network. A.3's 0.967 A nominal limit gives a [high-load example of 9.07 A](kicad/rev-a2.md) at 6.6 V and 85% efficiency, over the proposed 8 A input budget.

## Stop and restart behavior

| Event | Required response | Evidence before driving |
|---|---|---|
| Stop or direction change | Ramp to zero without changing polarity, then command 00. Await verified rest and a fresh request before reversing. | Scope both directions and measure coast distance. |
| Reset, USB present or wheel cutoff open | Hardware disables outputs. The physical switch also removes wheel power independently of software. Firmware discards the arm state. | Verify default off at boot and through partial power, switch bounce and recovery. Detect brief cutoff events even with stored charge. |
| Control loop stalls | Independent watchdog resets STM32. A reset releases the permit pin to its disabled bias. | Stall with active PWM. Measure time to 00 including watchdog tolerance. Never refresh from an unrelated timer interrupt. |
| Either driver reports a fault | The driver protects itself. STM32 captures the falling edge, disables both pairs immediately and records the fault until rearmed. | Measure interrupt latency and scope all inputs through automatic retry. Test simultaneous MCU stall separately. |
| Pi loss, stale or corrupt command, invalid wheel feedback | MCU disables all drives and discards queued motion even while its watchdog is serviced. | Stop messages with the MCU running. Measure time to disable and coast distance before choosing speed and timeout limits. |
| Veto removed, Pi reconnects or power returns | Stay disarmed until faults clear, USB is unplugged, a fresh zero command is valid and a deliberate new arm edge arrives. | Hold the previous arm request high throughout recovery. No wheel may restart. |
| Scanner heartbeat lost, reset, watchdog trip or scanner rail loss | Withdraw spin permission independently of wheel state. Require a new scanner request after recovery. | Stall firmware with PWM running and interrupt scanner power separately. Confirm no restart over multiple watchdog cycles. |

An active STM32 can receive heartbeats while wheel commands go stale. Only fresh valid wheel commands renew the motion deadline. Only completed control work services the watchdog. Scanner sessions expire independently. Verify that releasing USB or the cutoff cannot restore stale PWM, including with firmware stalled. If an inhibit pulse can be missed, retain the minimum hardware needed to remember it.

**Trade-off** · DRV8411A can retry after about 1.6 ms. Firmware alone cannot guarantee all four channels stay off before retry during a concurrent MCU stall. Measure the worst watchdog interval and resulting motion before accepting that risk. The physical cutoff must operate independently. Keep the P0.9 latch in that drawing.

## Power and USB-C

Use the protected battery terminals for both the onboard charger and the switched robot supply. Leave the robot off the charger SYS pin. Prefer [pack-side cell management](battery-options.md) and keep charging disabled until the exact pack and charge path are verified.

**One main buck** · Run separate branches from its output. Never parallel the P0.9 converter outputs.

- **Logic** · Retain the Pi eFuse, encoders and local TLV75533 for the STM32 and IMU. Keep wheel and scanner current out of the Pi eFuse and header. At 3 A a 10 mΩ round trip drops 30 mV. The assumed 20 mΩ eFuse at 3.5 A drops another 70 mV.
- **Scanner** · Route spin and filtered core feeds and returns separately. [Slamtec](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677814844000&version=1#page=11) specifies 5–9 V for spin, 4.9–5.5 V for the core and at most 50 mV core ripple. Confirm scan quality with a shared upstream source.
- **Wheels** · Put the independent cutoff in this branch only, after the split. Keep VREF tied to switched VM through the divider. Check starting torque at the lower limit. Contain [returned energy](kicad/AMIR-Prototype/README.md#returned-energy-on-vm) both with the switch open and closed. Do not copy the oversized wheel capacitance onto the buck or rely on it to sink current.

### Shared buck selection

**Select [TI TPS568215RNNR](https://www.ti.com/lit/ds/symlink/tps568215.pdf) · [JLCPCB C473367](https://jlcpcb.com/partdetail/C473367) for P1.0 sheet 08.** This 8 A synchronous converter has integrated switches, internal compensation, adjustable soft start, current limiting and thermal shutdown. Its 4.5–17 V input and 0.6–5.5 V output ranges cover our target. The 6.6 V lower design point applies at the VIN pins under load. P0.9 remains unchanged. Use only the **Shared buck** rows in the [shortlist](controller-candidates.csv) for this converter. The three **Power trial** bucks belong to the old drawing.

The 25 December 2026 JLCPCB snapshot listed 734 ICs and sufficient stock for every support part, all eligible for Standard SMT assembly. The stage uses **21 placements** across 13 part numbers, including one IC, one inductor, five resistors and 14 capacitors. Branch protection and downstream decoupling are separate. Recheck stock and placement at quote time.

**Circuit** · Start from [TI Fig. 8-1](https://www.ti.com/lit/ds/symlink/tps568215.pdf#page=19). Adapt its 1.2 V example using Tables 7-3 and 8-2 and Eq. 6.

- Connect both VIN pins to the switched pack. Use the internal VREG5 with 4.7 µF, a 100 nF BOOT-to-SW capacitor and 47 nF on SS for about 4.7 ms nominal. Use EN's internal pull-up for automatic start on the switched input. Leave PGOOD unused. The integrated undervoltage lockout does not enforce the robot's low-battery stop.
- Use 200 kΩ from VREG5 to MODE and 10 kΩ to AGND for the 400 kHz forced continuous mode and full ILIM setting. This keeps ripple predictable at light load and allows more off-time than 800 kHz at low input. Check reverse energy during wheel stops. ILIM protects the converter and cannot enforce the pack's 4 A limit.
- Sense at the common output capacitor bank. Use 75 kΩ + 910 Ω in series to FB and 10 kΩ to AGND. Fit 100 pF across the entire upper arm. Nominal output is `0.6 × (1 + 75910/10000) = 5.1546 V`. Keep FB clear of SW. Follow TI Figs. 8-19 to 8-22 for the hot loops and ground connections.
- Use [Sunlord MWSA1205S-3R3MT](https://datasheet.lcsc.com/datasheet/pdf/f576767d5a8a26ea4b89333707d208c3.pdf#page=9), 3.3 µH, 7 mΩ maximum DCR. The lower listed saturation and heating figures are 17.6 A and 12 A. Check the body, pads and mated height. The smaller MWSA1004S has less margin during current limiting.
- Split four 22 µF input ceramics and two 100 nF bypasses symmetrically across both VIN pins. Start with four 47 µF output ceramics. Check ≥40 µF effective input and 88–500 µF effective output against TI's nearest 5.5 V row, including DC bias, temperature, tolerance, aging and connected branches. These banks need at least 45.5% and 46.8% retention respectively. Verify ripple current and stability with actual loads. Do not reuse the 3 mF wheel bank on this supply.

**Why change parts** · With the P0.9 path drops and ±15 mV ripple allowance, the DC window is 5.075–5.235 V. The [TPS56837](https://www.ti.com/lit/ds/symlink/tps56837.pdf) reference spread plus divider drift leaves no overlapping ratio. The TPS568215's 594–606 mV feedback range at 12 V input and opposing resistor errors over a 60 K change give 5.0950–5.2144 V DC. The modeled minima at the Pi, A1 core and spin motor are 4.980, 4.973 and 5.020 V. The high estimate is 5.2294 V. **Only about 20 mV remains in each direction** for additional regulation error, wiring uncertainty and load steps. Check the actual 2S operating range. The reference specification alone cannot guarantee delivered voltage.

**Bench checks** · Run [check_power.py](check_power.py) for the calculations. With doubled typical MOSFET resistances, 1.3× DCR, 8 A and 6.6 V input, the estimated duty is 84.4%. At an assumed 450 kHz this allows 348 ns off. TI specifies up to 310 ns of required off-time at its 25 °C test point. For ripple use 320 kHz and 56% of nominal inductance as a sensitivity case. TI Fig. 6-17 shows frequency varies with output. The estimated peak is 9.69 A at 8 A output and 14.19 A at the upper valley threshold. Ideal capacitive ripple at 88 µF is about 15 mV peak-to-peak before ESR and layout effects. These are estimates, not fault bounds.

The [operating budget](battery-options.md#operating-power-budget) gives 6.97 A output and 6.90 A input when all sizing allowances coincide. Qualify the converter separately from the pack on a current-limited fixture. Confirm hot operation, dropout, stability, startup and braking at 6.6–8.4 V. Scope the Pi and both scanner feeds at the load through starts, reversal and wheel cutoff. Verify >90% efficiency during typical driving. [TI Fig. 6-13](https://www.ti.com/lit/ds/symlink/tps568215.pdf#page=9) shows promising performance at 12 V in and 5.5 V out with a different inductor. Measure our conditions before relying on it. Stop driving before regulation is lost and allow Linux time to shut down.

## Assembly and next steps

The [catalog snapshot](controller-candidates.csv) records individual JLCPCB listings. Standard PCBA covers the IMU and [factory assembly](https://jlcpcb.com/help/article/pcb-assembly-faqs) of candidate connectors. The [P1.0 snapshot](kicad/AMIR-P1/parts.csv) on 26 December 2026 listed three dual drivers for two positions. Check repeated quantities, minimum lot, attrition, footprint and orientation at quote time. The shortlisted groups omit support parts and cannot be ordered as a complete board.

1. **Complete the interfaces and stop checks.** Check factory two- and four-pin wheel plugs against JST XH and the A1 crossover against seven-pin PH. Resolve Pi mounting and verify [active-high UART buffers](https://www.ti.com/lit/ds/symlink/sn74lvc2g126.pdf) and the default-off scanner control across power transitions. Provide top access to ground, rails, reset, PWM, A/B, fault, enable, current, spin and UART signals.
2. **Test motion independently.** On a separate suitable fixture, verify default-off states and recovery without motors. Then test one restrained wheel under load at a reduced current limit, followed by all four raised. Record current, direction, counts, torque and stops. Verify scans with propulsion cut.
3. **Close power and fit before layout.** Verify the pack, source and master-off contact, check protection and regulator margins, then reconcile the complete JLCPCB parts list and mated chassis model. Use the [verification record](phase-7-checks.csv) before proceeding to supervised floor tests and physical SLAM.

Run `python3 -B hardware/check_power.py` from the repository root for the shortlist and current estimates. The [reference checks](kicad/motion-review.md#reproduction-and-first-fixture-checks) apply only to A.3.
