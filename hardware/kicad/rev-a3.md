# AMIR Rev A.3 · simplified power and charging

[KiCad 10 project](AMIR-Rev-A3/AMIR-Rev-A3.kicad_pro) · [Sheet index](AMIR-Rev-A3/AMIR-Rev-A3.kicad_sch) · [Candidate parts](../rev-a3-pcba.csv) · [Probe map](../rev-a3-probes.csv) · [Open checks](../phase-7-checks.csv)

**Schematic draft only. Hold layout, purchasing, fabrication and power-up.** Leave R803 and R814 absent and J901–J905 open. No charger, motor, pack or scanner has been exercised on this revision. The existing placement studies belong to A.2.

See the [power review](power-review.md) and [motion, sensors and interlock review](motion-review.md) before reusing these circuits. The later retail LiPo proposal is separate from this schematic.

## What changed

The robot still uses a protected 2S pack and has a USB-C charger that can operate with the Pi and motion controller switched off once qualified. The prototype gives up the separate green completion indication. It keeps the four motor channels, IMU, direct scanner connection, physical cutoff and all 118 probe pads.

| Circuit | A.3 implementation | Fewer fitted parts | Fewer ICs |
|---|---|---:|---:|
| Charge indication | Removed U807–809, Q803, D804, R812–813 and C808–811. D201 follows STAT. | 11 | 3 |
| Robot supply checks | U102 replaces four supervisors. Removed three bypasses and three divider resistors. | 9 | 3 |
| USB signal conditioning | U204 replaces U204, U208 and U805 with one local bypass. | 4 | 2 |
| Pi and scanner switch current limits | R318 is 1.10 kΩ and R610 is 1.65 kΩ. Same nominal sums, one resistor each. | 2 | 0 |
| **Total** | **371 fitted parts, including 43 ICs** | **26** | **8** |

The four sheets previously counted as power and charging (01, 02, 03 and 08) now contain 22 ICs. The eighth IC removed was U902 on sheet 09. Excluding resistors, capacitors, inductors and the ferrite bead leaves 85 fitted parts including 24 connectors. Bare probes and two omitted resistors are excluded. This is a different design from the earlier 372-part consolidation study. It retains separate encoder resistors and the existing drive logic. Fewer placements increased the variety of order codes from 84 to 88.

## Why the wheels stop

In the [drive circuit](AMIR-Rev-A3/safety.kicad_sch), powered USB pulls Q701's gate high. Q701 pulls USB_ABSENT low against R702. The existing gates clear U706 without waiting for Linux, the STM32 or any charge decision. Q702 releases DRVOFF, which R703 pulls high on the motor side. Removing USB restores eligibility only. U706 needs a fresh ARM_REQUEST edge with the load check satisfied. J103 still physically interrupts propulsion power. U701 remains the independent watchdog.

This detects voltage on VBUS. A dead cable can remain attached undetected. Require the operator to unplug before rearming. Check VBUS decay, switch thresholds, latch timing and stopping distance on the real hardware. Disabling torque does not guarantee an immediate mechanical stop.

## Charging with the robot off

Use the [battery and charging specification](../battery-and-charging.md) for the custom pack, harness, input supply and acceptance criteria. The [supplier request](../battery-supplier-request.md) remains unsent.

[Sheet 02](AMIR-Rev-A3/charging.kicad_sch) uses three sections of the USB-powered [SN74LVC14A](https://www.ti.com/lit/ds/symlink/sn74lvc14a.pdf) for the two [Type-C current signals](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf) and charger power-good. Unused inputs are grounded and unused outputs left open. Check weak-source rejection, attach and detach timing and shared U204 faults. Verify that the charger's separate D+/D− detection permits the planned input current.

[Sheet 08](AMIR-Rev-A3/charge-enable.kicad_sch) has five ICs. U801 waits for a stable 3 A advertisement. U802 checks the pack path. U803 combines those checks with the master-off and pack contacts before enabling the input switch. U804 verifies charger bias. U806 also requires input power-good and the temperature window before it permits charging. The charger cannot use its own bias to decide whether to apply input power in the first place. Keeping these two steps avoids a startup dependency. Neither step drives the wheels.

**Amber D201** is wired to [BQ25886 STAT, Table 6](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=22). Steady light reports charging. Blinking around 1 Hz can indicate a fault. A missing pack can also cause blinking. Dark can mean complete, disabled, asleep or unpowered. The indicator cannot establish pack health or balance. TP207 measures STAT. **TP805 now measures REGN_OK.** Verify termination with voltage and current at the simulator, including the 10 mΩ shunt across TP921 and TP922.

## Robot voltage checks

[U102 on sheet 01](AMIR-Rev-A3/battery.kicad_sch) is a [TPS386000RGPR](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=4) with separate open-drain outputs and pull-ups. CT1–4 are open for a typical 20 ms release. Tie MR high, SENSE4H, WDI, NC and pad 21 to ground. VREF and WDO are unused. Place C104 and all four dividers close to U102. Keep sense traces away from switch nodes.

| Input | Upper / lower | Falling range | Maximum rising | Purpose |
|---|---|---:|---:|---|
| SYS_IN | R111 / R114, 160 kΩ / 10 kΩ | 6.529–7.082 V | 7.257 V | Low battery drive veto |
| MOT_IN | R116 / R117, 100 kΩ / 10 kΩ | 4.229–4.578 V | 4.691 V | Physical cutoff feedback |
| BR_LOAD | R328 / R329, 1 kΩ / 100 Ω | 4.231–4.575 V | 4.689 V | Load voltage sampled at arming |
| A1_CORE | R914 / R916, 110 kΩ / 10 kΩ, 0.1% | 4.728–4.873 V | 4.994 V | Scanner startup sequencing |

The scanner release estimate now has about 112 mV margin to the planned 5.106 V minimum at the board. A.2 could require 5.261 V. The falling threshold can be below the scanner's operating minimum. Measure at both ends of the loaded cable. This circuit cannot guarantee continuous undervoltage protection. The estimates include 60 °C resistor drift, sense current, reference spread and rising hysteresis. They exclude noise, PCB leakage and dynamic drops.

One monitor failing can affect several signals. Test loss of its 3.3 V supply, open outputs, slow ramps, motor noise and cable dropout before relying on the shared chip. Keep U402 reset, the USB-powered supervisors and the independently powered brake circuit separate. A brake load voltage check cannot verify resistor value or continuous connection.

## Verification and release holds

Run `python3 -B hardware/kicad/check_rev_a3.py` from the repository root with KiCad 10. It runs the A.2 checks first, compares all A.3 pins and substitutions, checks the population, probes, battery interfaces and nominal charge settings, then evaluates the drive and charge logic and monitor limits. The USB trace assumes ideal gates, a working latch and a valid brake load. ERC and logic tests cannot validate timing, thermal behavior or charge safety.

- Keep both omissions until [the pack and simulator checks](rev-a2.md#usb-c-charging) pass. Obtain written 8.2 V / 1.024 A profile, balance, BMS and cell-mounted thermistor compatibility. Use a source/sink simulator before cells. A source-only bench supply cannot sink charge current.
- Carry forward the [A.2 staged checks](rev-a2.md#bench-sequence-for-the-first-prototype) with the A.3 probe map and thresholds above. Require a qualified external 1 Ω pulse load on J301, scanner cable verification and Pi/scanner fault-limit review. No extra links or bypasses.
- Confirm new package drawings, pin 1, exposed pad numbering, thermal design and clearance before assigning footprints. The December 23 JLCPCB snapshot lists zero U203 (C132554) and two U505 (C6093) for five builds. Recheck stock and qualify any replacements. No parts are reserved.
