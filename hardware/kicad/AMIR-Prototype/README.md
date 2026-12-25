# AMIR P0.5 · Motion, navigation and power

[KiCad 10 project](AMIR-Prototype.kicad_pro) · [Root schematic](AMIR-Prototype.kicad_sch) · [Review PDF](AMIR-Prototype.pdf) · [Parts](../../controller-candidates.csv) · [System plan](../../controller-scope.md)

**Unpowered draft.** Open the root schematic in KiCad 10 and double-click a sheet. Keep the [symbol library](Motion.kicad_sym) and [library table](sym-lib-table) beside the project. No PCB or manufacturing files are included.

| Sheet | Drawn | Open checks |
|---|---|---|
| [01 Controller](controller.kicad_sch) | STM32F411RET6, TLV75533, bypass, boot, reset, SWD | Check input protection, VCAP capacitance under bias and reset timing. SWD pin 1 senses 3.3 V. TP101 is reset. |
| [02 Feedback](sensors.kicad_sch) | Four encoder plugs, 5 V tolerant octal receiver, LSM6DSO at 0x6A | Verify actual plug order, unplugged input bias and edges. Configure PB3 as TIM2 before enabling the buffer. SDx and SCx are mode 1 straps per [ST table 1](https://www.st.com/resource/en/datasheet/lsm6dso.pdf#page=8). |
| [03 Drive permission](interlock.kicad_sch) | Pair faults, reset and MCU permit clear an arm latch. Its inverted output disables both halves of U303. | R301 holds SAFE_OK low. The future watchdog, cutoff feedback, USB inhibit and supply monitors must qualify this net independently of firmware. Do not bypass it. |
| [04 Wheels](wheels.kicad_sch) | Two DRV8411APWPR drivers, four motor plugs and current outputs, VM-derived reference | Check ADC injection when logic is off, VREF on rapid VM collapse, startup torque, braking energy and shutdown through automatic retry. See [current estimates](../../battery-options.md#separate-charging-and-driving). |
| [05 Raspberry Pi](pi.kicad_sch) | J501 follows J8 numbering. U501 connects UART3 to USART6. UART5 goes to sheet 06. | Confirm socket side, mounting height, current per contact, Pi voltage drop and power sequencing. |
| [06 RPLIDAR A1M8](lidar.kicad_sch) | J601 crossover, filtered core branch, UART5 buffer and dedicated spin latch | Verify mating faces, voltage limits, control polarity, inhibit sources and current through the actual cable. |
| [07 Distribution](distribution.kicad_sch) | Master loop, separate propulsion cutoff loop and switched voltage measurement | Upstream battery path and cutoff feedback absent. Check ADC injection and both switch ratings. |
| [08 Pi and logic](logic-power.kicad_sch) | Common V5_PROT for Pi, encoders and U102 | Check full-load drop, fault cutoff and retry. |
| [09 Scanner](scanner-power.kicad_sch) | Separate A1_VCC for motor and filtered core | Check cable, spin-up, overvoltage and ripple. |
| [10 Wheels](wheel-power.kicad_sch) | Dedicated buck after J702 with WH_EN held low | Damped bulk storage. Check loop stability, pulse limits and cutoff. |
| [11 Voltage limits](rail-limits.kicad_sch) | Shared 5 V reference and two independent EN pull-downs | Verify trip spread, overshoot and retry with dummy loads. |

### Pi and scanner interfaces

**Board connections only.** J501 uses Pi physical pin numbers regardless of how the boards mount. J601 is the proposed controller-side JST PH, 2 mm pitch. It is **not** a pinout for the scanner's split plugs. Confirm the STC-A0278-R05 harness by unpowered continuity against the supplied adapter. Check both mating faces and pin 1. Never connect both the adapter and the controller. See the [Slamtec signal and power tables](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677814844000&version=1#page=10).

| Pi J8 | BCM | Route |
|---|---|---|
| 7 | 4 TXD3 | U501 channel 1 → STM32 PC7 RX |
| 29 | 5 RXD3 | U501 channel 2 ← STM32 PC6 TX |
| 32 | 12 TXD5 | U601 channel 1 → J601.6 scanner RX |
| 33 | 13 RXD5 | U601 channel 2 ← J601.5 scanner TX |
| 11 | 17 GPIO | PI_READY, default low via R501. Raise only after both ports are configured and TX is idle high. |

Reserve [ALT4 for both UARTs](https://datasheets.raspberrypi.com/bcm2711/bcm2711-peripherals.pdf#page=78). Disable legacy GPIO motor control and serial consoles on these pins. Use 115200 8N1 for the A1. Direct UART bypasses the USB adapter and its DTR spin control. BCM17 is a proposed handshake. It cannot detect a stalled Pi. The ROS bridge and STM32 firmware still need separate motion and scan timeouts.

- **Pi power** · J501.2 and .4 share V5_PROT from U802. Never power the Pi from USB-C at the same time. J501.1 is isolated from local 3V3 and biases Pi TX lines only. Probe TP501–508. Check backfeed, idle levels on disabled RX inputs, edge rates and all rail sequences with dummy loads. The [SN74LVC2G126](https://www.ti.com/lit/ds/symlink/sn74lvc2g126.pdf) enables high and has partial-power-down support. The earlier 125 has opposite enables.
- **A1 power** · J601.1 receives A1_VCC from U902. FB601 feeds the core on .4. Motor and core returns run separately to .3 and .7. Check the core at the cable end for 4.9–5.5 V and ≤50 mV ripple through spin-up, with up to 600 mA core startup demand. Verify the current-sensitive RX node under load, including 1.6–3.5 V high and −0.3–0.4 V low. Confirm the 3.3 V active-high CTRL assumption and any internal pull-up on .2 before mating.
- **Spin permission** · [U602](https://www.ti.com/lit/ds/symlink/sn74lvc08a.pdf) enables the scanner UART only when PI_READY, SCAN_OK and PC10 (A1_SESSION) are high. A1_LINK and SPIN_OK release the [U603 asynchronous clear](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf). With PWM low, give PC11 (A1_START) a new rising edge after clear recovery. PA2 then drives J601.2 through U602. No wheel arm is involved. On heartbeat expiry lower PC10 and PA2, discard old requests and require a new session. Verify on TP601–604 that a held start or PWM cannot restart the scanner after any inhibit releases.
- **Open interlocks** · R601 and R602 hold SCAN_OK and SPIN_OK low. Future hardware must qualify the scanner supplies including the filtered core, and independently clear spin permission on reset or watchdog failure. Confirm clearing and recovery timing, power-off pin limits and CTRL pull-down behavior before enabling either input. The digital model assumes valid logic rails and cannot verify those transitions.

### Wheel assignments

| Corner | Encoder | Motor | Counter | PWM / second input | Current | Fault |
|---|---|---|---|---|---|---|
| FL | J201 | J401 | TIM2 | PA8 / PB12 | PC0 | PC8 front |
| FR | J202 | J402 | TIM3 | PA9 / PB13 | PC1 | PC8 front |
| RL | J203 | J403 | TIM4 | PA10 / PB14 | PC2 | PC9 rear |
| RR | J204 | J404 | TIM5 | PA11 / PB15 | PC3 | PC9 rear |

The [TI input table](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=12) makes zero duty with IN2 high a full reverse command. For forward drive use PWM on IN1 with IN2 low. For reverse drive use inverted duty on IN1 with IN2 high. Explicitly command 00 for coast. Verify transitions with motors absent. The A.3 PH/EN firmware assumptions do not apply.

PC5 is MCU_PERMIT, PC12 is ARM_REQUEST and PA3 reads DRIVE_ENABLED. Hold PC5 low until all commands are initialized. A new edge on PC12 can arm only with CLEAR_N high. Either driver fault asynchronously clears the latch. Measure disable timing, disallow stale commands and verify no restart after power recovery. An external physical wheel cutoff is still required.

### Switched power and voltage margins

Start at [sheet 07](distribution.kicad_sch). J701 and J702 each carry two **positive** switch wires. Neither pin is ground. J701 switches the future protected source to SYS_IN. J702 disconnects only the wheel converter from SYS_IN. A separate contact still needs to clear drive permission even if MOT_IN stays charged. The power flags model the switch returns and inductor outputs for ERC. They provide no protection. TP701–704 are voltage probes, never power inputs. PC4 sees one third of SYS_IN through R701/R702 with a 66.7 µs nominal filter. Check power-off injection and ADC timing before relying on it for shutdown.

**One regulator circuit repeated three times.** [TI TPS56837RPAR, Fig. 7-1 and Table 7-2](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=17) · [C22428366](https://jlcpcb.com/partdetail/C22428366). Each 10 kΩ MODE strap selects the 500 kHz setting. TI directs unlisted outputs above 5 V to the 9 V row for the LC filter. Each stage uses 4.7 µH, two local 22 µF output capacitors, 100 pF across the upper feedback arm, 100 nF bootstrap and 47 nF soft start for logic and scanner (4.7 ms typical) or 220 nF on VM (22 ms typical). Place two 22 µF and 100 nF at VIN. Check actual bias, aggregate capacitance, loop response, ripple current, saturation and temperature. Switching frequency can drop at high duty. PG pads are open drain with no onboard pull-up. PG can float with VIN absent.

| Output | Nominal at buck | DC estimate before losses | Where to measure |
|---|---:|---:|---|
| Logic, U801 → U802 | 5.109 V | 5.025–5.193 V | TP803 / TP804, then TP501 at J501 |
| Scanner, U901 → U902 | 5.208 V | 5.106–5.311 V | TP903 / TP904, then TP605 / TP606 and both cable ends |
| Wheels, U1001 → VM | 5.898 V | 5.781–6.016 V | TP1003 / TP1004, then TP409 and TP407 at the bridges |

**Protection trial.** [TI TPS259481AYWPR, Table 5-1 and §§7.3, 8.3](https://www.ti.com/lit/ds/symlink/tps25948.pdf#page=5) · [C35020830](https://jlcpcb.com/partdetail/C35020830). One eFuse covers J501, U102 and all four encoders. A second isolates the scanner branch. Each uses a 1:1 enable divider, an independent OVLO divider, 10 nF slew control, local input and output capacitors and an ILM resistor. Nominal limits are 4.39 A and 2.01 A. RCBCTRL stays open for reverse blocking, ITIMER open for minimum blanking and nSPLYGD unused. These auto-retry parts do not isolate the Pi from other loads on V5_PROT. No simultaneous Pi USB-C power. Check startup into actual capacitance, output undershoot and reverse paths on a fixture before committing to the switches.

**Static estimates only.** Run `python3 -B hardware/check_power.py`. The model applies TI's 0.591–0.609 V CCM feedback range, opposing resistor tolerances and 60 K drift (10 ppm/K on 0.02% parts, 25 ppm/K on 0.1% parts, 100 ppm/K other), 15 mV one-sided ripple and 20 mΩ switch resistance as screening assumptions. Confirm the actual grades, resistance at load, frequency and operating range. The calculations do not establish safe operation.

### Voltage limits and motor stops

**P0.5.** The [power review](../reviews/p05-power/README.md) applies the compact backup dividers on sheets 08 and 09. R810/R811 are 34.8 kΩ and 10 kΩ. R910/R911/R913 are 75 kΩ, 20 kΩ and 1.1 kΩ. R812, R813 and R912 are removed. Fast faults can still exceed both output targets. Keep external loads disconnected.

**Primary protection.** [Sheet 11](rail-limits.kicad_sch) uses two ICs for both rails. A resistor-only adjustment cannot cover the thresholds. Even with perfect resistors, a divider that admits 5.208 V on the logic rail at the low eFuse threshold can trip as late as 5.208 × 1.23/1.18 = 5.429 V. The same calculation gives 5.552 V at 5.326 V for the scanner. Both exceed the respective targets.

- **Logic.** R804 and R806 use 0.02%, 10 ppm/K parts. R805 is 150 Ω. At 3.5 A through U802 and 3 A through a 10 mΩ Pi connection, the modeled minimum is 4.910 V. This leaves 10 mV for additional losses. Measure at the Pi header and account for common copper and ground drop.
- **Scanner.** At 1 A total, 100 mΩ per cable circuit and 45 mΩ core bead, estimates are 4.984 V at 600 mA core load and 5.031 V at 400 mA motor load. Verify both loads and the 50 mV core ripple limit during startup.
- **Cutoff.** [ADR4550BRZ-R7, application circuit and Table 11](https://www.analog.com/media/en/technical-documentation/data-sheets/adr4520_4525_4530_4533_4540_4550.pdf#page=35) ([C404005](https://jlcpcb.com/partdetail/C404005)) supplies a shared reference. C1101–1103 bypass it. R1101 limits current on power loss. [TLV1702AIDGKR, §§6–8](https://www.ti.com/lit/ds/symlink/tlv1702.pdf#page=5) ([C2870937](https://jlcpcb.com/partdetail/C2870937)) compares each divided raw rail to the reference and sinks its eFuse EN pin on overvoltage. C1104 bypasses the comparator. Both channels depend on SYS_IN and reference validity. The simplified eFuse OVLO dividers serve as coarse backups.

| Channel | High normal with ripple | Calculated EN trip | Target ceiling | Remaining rise after latest trip |
|---|---:|---:|---:|---:|
| Pi and logic | 5.208 V | 5.218–5.246 V | 5.25 V | 4 mV |
| A1 | 5.326 V | 5.396–5.431 V | 5.50 V | 69 mV |

The estimate assumes ±4 mV at the reference after assembly, ±5.5 mV comparator offset, 20 nA input bias per pin and opposing resistor tolerances plus 60 K drift. The ±4 mV is a budget to verify after reflow, across temperature and under load. The static estimates exclude ground offsets, noise, buck transient response and switch delay. The old 5.2199 V logic allowance in the pack-current calculation remains conservative.

**[Faster cutoff experiment](../reviews/p06-power/README.md).** A comparator driving OVLO improved gradual faults but lost the separate backup and missed a stuck regulator switch. The experiment stays outside the schematic and parts list. Keep layout and power-up on hold.

**Fast faults remain open.** EN shutdown takes time. At an illustrative 20 µs total delay, just 0.20 mV/µs of additional rise consumes the Pi margin. The eFuse OVLO input has different timing. Its possible backup thresholds are 5.535 V and 5.635 V. Neither the input trip estimate nor the backup guarantees peak voltage. There is no external hysteresis or latch on the precision cutoff. Check repeated opening and retry, power sequencing, comparator sink voltage under actual overdrive and common-mode validity as SYS_IN falls.

#### Stop behavior

Use [DRV8411A Tables 8-2 and 8-3](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=12) and [TI's brake versus coast discussion](https://www.ti.com/lit/an/slvaf66/slvaf66.pdf#page=20). No change to the STM32 timer allocation. With one timer output and one direction GPIO, forward PWM alternates 10/00 and reverse alternates 01/11. Account for different off-phase torque in the wheel controller. Both directions use the same stop policy.

1. **Normal stop or reversal.** Ramp duty toward zero without changing sign. Command 00 coast after the ramp, with no terminal 11 brake pulse. The 11 off-phase during reverse PWM remains part of the modulation. Use calibrated encoders to confirm rest before accepting fresh opposite motion. Never use reverse torque to stop.
2. **Fault, cutoff or stale input.** Abort any ramp. Drop drive permission immediately and discard queued motion. U303 releases the bridge inputs to 00. Opening J702 must also clear permission through independent contact feedback. Recovery needs a new zero command and arm edge. A coasting robot continues moving. Measure the stopping distance before floor operation.
3. **Before motors.** Scope both pins through zero and reversal in each direction. IN1 and IN2 use different GPIO ports. Do not assume an atomic 11↔00 change. Gate all outputs during unsafe transitions or prove the timing first. During coast the current mirror cannot confirm rest. The offline model checks command ordering only. No firmware is installed or implied.

#### Returned energy on VM

[Sheet 10](wheel-power.kicad_sch) uses three [Panasonic 16SVPF1000M](https://industrial.panasonic.com/ww/products/pt/OS-CON/models/16SVPF1000M) ([C236289](https://jlcpcb.com/partdetail/C236289)) behind a 50 mΩ series resistor. R1009 slowly discharges VM. This branch stays connected with J702 open and no logic power. It stores short pulses and cannot absorb sustained regeneration. The cans are 10 mm in diameter and 12.6 mm tall. Check fit and polarity before placement.

The [offline calculation](../../check_power.py) reuses the [earlier hypothetical pulse](../brake-a2.cir). It starts at 6.0312 V and uses ΔV = I × (R + t/C), minimum capacitance, parallel 12 mΩ ESR at 100 kHz, high R1008 and 10 mΩ common wiring. No credit for converter sinking or other loads. At 4.6 A for 400 µs two cans give 7.488 V and three give 7.095 V. The 7.2 V target is crossed near 455 µs. At 1 ms the estimate is 8.245 V. Inductance, frequency-dependent impedance, consecutive stops and moving inertia can make the real pulse worse. No motor pulse has been measured.

The [coast simulation](../reviews/p04-power/README.md#motor-supply) stayed below 7.2 V with one large capacitor in all sampled coast cases. The longer forced pulses exceeded that target. P0.5 keeps three provisional capacitors pending actual pulse data. The [TPS54620 study](../reviews/p05-power/README.md#motor-regulator) is a fallback only.

**Converter stability is a hold.** The extra 3 mF exceeds [TI Table 7-2](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=19). R1008 adds damping and C1005 slows startup to about 22 ms, with roughly 1 A of capacitor charging in the high-capacitance example. Neither proves stability. Verify compensation, inrush, hot restart, reverse current through U1001 and pulse duty. Bleed alone can take about 10 s to reach 0.5 V after removal of all sources. Measure VM before handling. Keep WH_EN and SAFE_OK low.

#### Two measurements that decide the design

- On an isolated, current-limited protection fixture with dummy loads, capture raw rail, EN and load voltage simultaneously through startup, load steps, slow and fast fault ramps, power loss and recovery. Use TP803/1102/804 then TP903/1103/904. Reject overshoot above 5.25 V at J501 or 5.5 V at the LDO or scanner. Do not inject faults into connected equipment.
- On a separate wheel fixture, verify loop stability and pulse response before motor tests. Then record VM at the drivers, TP1007 and returned current during controlled stops, cutoff and repeated stops in both directions. Start with one restrained low-speed wheel and progress only after checking current, voltage and temperature. Target ≤7.2 V including spikes. If measured energy is much smaller, reduce the bank. If the target is exceeded or the regulator is unstable, revise the circuit before driving. Use short ground springs at board GND, never at a motor terminal.

### Scope and checks

The 179 placements comprise 20 ICs, 13 connectors, 142 resistors and capacitors, three inductors and one ferrite bead. The 79 probe pads require no assembly. P0.5 removes three resistors from P0.4. Only eight U1102 parts and five dual drivers were listed. Confirm JLCPCB quantities and assembly at quote time. J701/J702 and the RPA and YWP packages await verified footprints. J501 awaits the mounting decision. The two DCT latches and two driver footprints await package drawing checks. All other assignments are provisional. Verify driver pad 17, connector orientation, quoted stock and assembly before layout.

PACK_PROT has no source. The pack fuse, cell protection, reverse-polarity stage, charging, external interlocks, watchdog and stop validation remain open. WDI still ends at a probe pad. No firmware or physical validation is implied.

From the repository root run `python3 -B hardware/kicad/check_prototype.py` with KiCad 10 for ERC and exported connectivity checks. Run `python3 -B hardware/check_power.py` for the separate load calculations. Regenerate the PDF after schematic edits with `kicad-cli sch export pdf --exclude-pdf-property-popups -o hardware/kicad/AMIR-Prototype/AMIR-Prototype.pdf hardware/kicad/AMIR-Prototype/AMIR-Prototype.kicad_sch`.
