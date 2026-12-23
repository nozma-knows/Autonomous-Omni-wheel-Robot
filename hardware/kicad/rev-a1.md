# AMIR Rev A.1 · 22 December 2026

[KiCad project](AMIR-Rev-A1/AMIR-Rev-A1.kicad_pro) · [Overview](AMIR-Rev-A1/AMIR-Rev-A1.kicad_sch) · [Population list](../rev-a1-pcba.csv) · [Signals](../rev-a1-pins.csv) · [A.0 findings and data sheets](engineering-review.md)

**Engineering hold.** Keep this draft unpowered. No layout, fabrication, ordering or battery connection. R803 is intentionally absent and both A1 UART enables are held inactive. A.1 supersedes the earlier electrical estimates for this circuit. A.0 remains a separate, reproducible baseline.

## Motion and sensing

- **Safety.** U703–U705 use [SN74HCS08PWR](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) Schmitt inputs for the slow reset and open-drain signals. Three identical quad gates retain the existing twelve conditions and separate fault visibility. JLCPCB listed [C2868022](https://jlcpcb.com/partdetail/C2868022). Assembly supply for the two-chip HCS21 option could not be confirmed. U706 still requires a fresh arm edge. Q701 uses raw VBUS independently of the charging logic. U305 provides motor-side disable bias even if the MCU rail is absent.
- **Feedback.** R508/509, R519/520, R530/531 and R541/542 use 47 kΩ pairs. Each ADC sees about 24.44 kΩ. The 3.90 kΩ sense load in parallel with 94 kΩ gives 3.745 kΩ, approximately 0.967 A nominal regulation and 1.133 A at the high static corner. Check ADC acquisition time, injection while unpowered, PWM phasing, startup torque and overshoot. The encoder timers still close the speed loops.
- **IMU.** Populate U602, C602/C603 and R602/R603. The [LSM6DSO](https://www.st.com/resource/en/datasheet/lsm6dso.pdf) measures angular velocity independently of wheel slip. Use I²C address 0x6A and INT1 on PA4. Verify axis signs against the chassis, timestamp samples and estimate stationary gyro bias before fusion. Compare wheel-only turns with gyro and LiDAR estimates. A six-axis IMU cannot give drift-free absolute yaw or reliably measure sideways displacement by itself. Check wheels independently first.
- **UARTs.** U603 isolates both UART3 directions when the Pi supply is absent. J601 pin 1 senses Pi 3.3 V through Q601. Never join the Pi and MCU 3.3 V rails. Measure off-state current in both directions. U601 remains disabled pending the actual scanner revision, pin order, logic levels, motor control polarity and keyed connector. Preserve the dedicated UART5 at 115200 baud. No USB adapter, dock or legacy Pi motor harness.

## Power margins

U301 now uses 75 kΩ + 499 Ω over 10 kΩ, with the 75 kΩ and 10 kΩ parts at 0.1%. C307 spans the upper chain. R311–315 set U304 rising OVLO using three precise 10 kΩ parts plus 4.7 kΩ over a precise 10 kΩ. Apply [TI's specified feedback conditions](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=5) as a screening model, and include ±100 nA [OVLO leakage](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=9). The nominal rail is 5.130 V.

| Calculated quantity | Initial resistor tolerances | Additional 60 °C drift scenario |
|---|---:|---:|
| V5 before ripple | 5.044–5.216 V | 5.030–5.230 V |
| Rising OVLO | 5.271–5.484 V | 5.257–5.499 V |
| Minimum at Pi pins | 4.879 V | 4.865 V |
| Minimum at A1 core | 4.972 V | 4.958 V |
| Minimum at A1 motor | 5.014 V | 5.0003 V |

Assume independent resistor drift of 25 ppm/°C for precision parts and 100 ppm/°C for 1% parts. Allow ±15 mV rail ripple, 45 mΩ eFuse and only 5 mΩ extra round-trip loss at 3 A for the Pi. Allow 45 mΩ for [FB601](https://jlcpcb.com/partdetail/C85840) and 50 mΩ wiring at 600 mA for the core, and 15 mV total harness loss on the separate motor feed. These are design budgets. The A1M8 v3 limits are conditional on identifying the unit. Check the motor starting current, dedicated returns and core ripple at the load, including bead resonance.

**Margins remain too thin for release.** Under drift, the Pi has about 4 mV above the upper warning threshold and the scanner motor has less than 1 mV. Converter dynamics, connector aging and unknown wiring could consume both. A 5.25 V normal-operation design ceiling does not guarantee safe fault voltage. U304 can trip much higher. Confirm absolute limits for every V5 load, including encoders. If measurements fail, revisit regulation accuracy, path loss and a separate scanner supply before layout.

U102 uses 157 kΩ over 10 kΩ, about 6.764 V nominal and 6.501–7.034 V including ±25 nA leakage. Only 117 mV of ideal drive headroom remains at the low threshold and 98% duty with high VM. Verify regulation, switch loss and loaded sag. A 7.2 V warning requires calibrated PC4 and measured shutdown reserve. The cutoff stops propulsion only. With 6.6 V loaded input, 85% efficiencies, 4.5 A logic load, four high static wheel currents and upper screened rails, demand is about 9.25 A before transient peaks. A nominal 10 A pack rating alone cannot clear this case.

## Braking and stability

U302 retains 4.7 µH, 100 pF feed-forward and 500 kHz. C308 and C316 now target a 4.7 ms external ramp. C310/311, C325–328 and the four local bridge ceramics make ten 22 µF parts. With smaller bypass capacitors the VM total is 221.4 µF nominal. This replaces the 470 µF electrolytic in A.0. The count is at the top of the [TI reference ceramic range](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=19). Check effective capacitance under bias, ESR, distribution inductance, startup, loop response and load release on both rails. The example values do not establish stability.

When a wheel returns energy, VM can rise. U306 compares divided VM against its reference and drives Q301 to connect a guarded external 1 Ω pulse resistor at J301. The nominal trigger is 6.64 V, roughly 44 W instantaneously. With J301 empty the shunt dissipates no load energy. Motor braking, coasting, DRVOFF and the physical cutoff are separate functions.

The [ngspice deck](brake-a1.cir) injects a hypothetical 400 µs pulse into isolated capacitors starting at 6.054 V. It uses an ideal delayed switch with 10 mΩ on-resistance. The assumed delays, pulse currents and 50% capacitance case are sensitivities. The model omits actual drivers, motor inertia, converter dynamics, comparator drive strength, MOSFET charge, parasitics and thermal effects.

| Model case | Peak VM |
|---|---:|
| 1 A, nominal C, no load at J301 | 7.865 V |
| 1 A, nominal C, 10 µs delay | 6.681 V |
| 1 A, half C, 10 µs delay | 6.726 V |
| 3 A, half C, 30 µs delay, earlier seven-ceramic trial | 7.794 V |
| 3 A, half C, 30 µs delay, ten ceramics | 7.448 V |

**This shunt is a bench experiment.** Using the [TLV3012](https://www.ti.com/lit/ds/symlink/tlv3012.pdf) 1.276 V reference corner, 15 mV offset allowance and adverse 1% resistors gives an illustrative 7.011 V late trip. Another 3 A for 30 µs at half capacitance adds 0.813 V. That reaches **7.824 V**, above the motor's 7.5 V operating limit. In that case the delay budget is under 18.1 µs before any wiring or ESR allowance. Measure energy and latency. A faster, tighter clamp or a different energy path may be necessary. Keep U305 regardless of the final shunt decision.

## Off-state USB-C charging

[Sheet 02](AMIR-Rev-A1/charging.kicad_sch) and [sheet 08](AMIR-Rev-A1/charge-enable.kicad_sch) run from USB with the robot off. **Leave R803 unpopulated.** R804 then holds KEY_OK low in the logic model. No jumper or software override. Prove absence of unintended current during supply ramps and faults on an independent fixture.

1. U204/U208 condition the [TUSB320LAI outputs](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12). U801 requires valid USB bias and both outputs low for about 0.57 s. Lower advertisements cannot grant permission.
2. J801 requires a new **voltage-free contact loop** through the master-off auxiliary and a pack-seated switch in series. Use break-before-make operation and ensure pack removal breaks the contact before power pins separate. Keep battery voltage off J801. Q801 also requires SYS_IN low. D801 and U802 check the raw input and share a low-going veto with U101. An energized battery bus can otherwise mimic a pack. Verify the actual switch and connector hardware, pass-FET overdrive, reverse pack, backfeed and recovery below UV lockout.
3. U803 grants USB_EN only after upstream qualification. U205 can then power U206. U806 waits for U205 power good, U206 active-low power good, U804's REGN threshold near 4.09 V, U207's temperature window and continuing upstream permission. Only then can Q802 pull nCE low. D802/D803 and R212 provide disable bias from USB or REGN. Check nCE during plug-in, source downgrade, brownout and unplug, including the charger's internal pull-down.
4. Amber follows STAT. U807/U808 record a low transition while permitted. U809 requires subsequent high STAT for about 5.7 s before green. A permission loss clears the memory. Test full, disabled, fault blinking, restarts and stale indications. Green is advisory. The [BQ25886](https://www.ti.com/lit/ds/symlink/bq25886.pdf) shares the high indication between disabled and complete. D+/D− detection may still limit an unknown adapter to 500 mA.

The protected 2S pack needs written supplier confirmation for common-port charging, balancing, 8.442 V upper charge voltage, 1 A target, termination, recovery and a factory cell-coupled NTC. Keep the near-pack fuse and independent physical switches. Prove fuse coordination and contact ratings. The BMS does not replace the fuse. U207 screens TS between about 0.5 and 0.667 times REGN. The offline test assumes ±5% NTC, interpolated 45 °C resistance, ±1% divider resistors, ±3 mV comparator offsets and 4 V bias. It checks open, short and three temperatures. Establish the actual thresholds, hysteresis, lag and safe behavior at both boundaries with a pack simulator. No real cells during qualification.

## Assembly and verification

The [22 December JLCPCB snapshot](../rev-a1-pcba.csv) contains 73 codes, 315 intended placements and one omitted resistor. This is 58 more fitted parts than the A.0 candidate count. The extra circuits implement hardware charge sequencing and indication, isolation and filtering. Protecting slow inputs reused the three-package gate topology. A future consolidation should preserve the tested vetoes.

The snapshot covered five boards before attrition. U306 had only 8 listed for 5 needed and U501–504 had 34 for 20 needed. U203 and U602 require Standard service. The estimated $81.61 per board covers fitted parts at the listed quantity tiers. It excludes reserve quantities, board, assembly, inspection, shipping and external hardware. Stock is unreserved. Confirm all 15 through-hole placements with the assembler, including the underside socket. J101 lacks a package description. Independently verify land patterns, exposed pads, orientation, thermal limits, mated heights, wiring and chassis clearance. No production BOM, CPL or layout has been released.

Run from the repository root with Python 3 and KiCad 10. The final command is optional and requires ngspice.

```sh
python3 hardware/kicad/check_rev_a1.py
ngspice -b hardware/kicad/brake-a1.cir
```

The checker invokes ERC and exports a fresh netlist. It checks all 46 planned pins, parts, interlocks, supply paths, ADC loads and charge hold. Ideal logic covers 4,096 drive states and 16,384 upstream/downstream charge cases, including hypothetical fitted and omitted R803. The temperature sweep covers 2,560 cases. None of these tests validates timing, physical pin numbering, switch behavior, thermal performance or operation under faults.

### Required measurements before layout

Record instrument settings, fixture revision, load, temperature, traces and results in the [verification record](../phase-7-checks.csv). All physical gates remain open.

1. **P1, C1, C4, C2.** Obtain the pack and harness specifications. Use current-limited sources and a battery simulator on a separate qualification fixture. Check both USB orientations, weak adapters, insertion order, disconnected pack, TS sweep, reverse leakage and every veto. Require zero unintended charge and verify disable during master transitions.
2. **P4, P5, L1.** Use electronic loads first. Measure V5, Pi pins, core and motor at simultaneous starts and source dropout. Scope sub-millisecond excursions and current with each domain off. Verify scanner cable and encoder supply limits before attaching devices.
3. **P3, P6, E2.** Characterize the buck with controlled load steps and injected energy before any motor test. Verify protection, hot SOA and resistor pulse limits. Reject excursions beyond load limits or unstable recovery. Only then test one guarded unloaded wheel, followed by controlled loading and reversal.
4. **P2, E4, C3, B1, B2.** With motors disconnected, verify each veto, independent cutoff, wake acknowledgement, watchdog timeout, stale commands and deliberate rearm. Check signed counts, temperature, coasting and stopping distance on a restrained fixture. Qualify all four channels before floor operation.
5. **M1–M5, J1, F1.** Resolve connector drawings, Pi clearance, service access, board area, contact loop fit and assembly review. Recheck supply and assembly data at release.
