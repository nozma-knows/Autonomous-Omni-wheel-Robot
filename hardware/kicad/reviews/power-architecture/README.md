# AMIR power architecture review

[Rev A.3 schematic](../../AMIR-Rev-A3/AMIR-Rev-A3.kicad_sch) · [Population](../../../rev-a3-pcba.csv) · [Requirements](../../../phase-7-requirements.md) · [Reproduce the review](review.py)

**Decision for the first functional robot** — Keep one controller PCB, three independent buck converters and the onboard USB-C charger. Keep charging disabled pending pack qualification. Keep the motor energy clamp until measured return current supports a simpler alternative. None of the modules screened below is a qualified replacement. Do not start another schematic revision solely to reduce the count.

The largest opportunity is the **80 fitted parts on charging sheets 02 and 08**. An off-board charger shifts that work into a second assembly and adds another mechanical interface. The other obvious change, sharing the Pi and scanner supply, fails the present voltage budget. The development objective is four controlled wheels, reliable sensing and safe shutdown. The most useful simplification now is to commission those functions independently of charging.

## What can actually be separated?

| Function | Fitted parts in scope | Decision |
|---|---:|---|
| USB-C detection, charger and permission | 80 including 12 ICs | Keep in the full design. An optional motion-only assembly could omit 69. |
| Logic and scanner buck stages | 15 each | Keep separate. Protect and switch both loads independently. |
| Propulsion buck | 16 | Keep regulated and downstream of J103. |
| Clamp and load check | 20 | Retain pending measurements. This count excludes the shared motor-side bias supply. |

These are non-overlapping groups of A.3 placements, **not net savings**. For example, the three converters contain only three ICs. A power module with an integrated inductor still needs capacitors, feedback, mode selection, enable and power-good connections. Moving a board into the chassis also adds mounts, current-rated wiring and service access. The earlier 85 × 75 mm placement studies do not establish fit for A.3.

### Optional motion-only assembly on the same board

For a separate bench unit only, consider keeping J201, U201–203, C201–203 and R201–204 from the charging sheets. That retains the Type-C attach circuit, USB bias and ESD protection. Q701 and the entire drive interlock on sheet 07 remain unchanged. Removing the other 69 fitted charge positions would leave **302 fitted parts and 34 ICs**. The full build has **371 parts and 43 ICs**, already excluding R803 and R814.

This option cannot charge, saves no PCB area and would require a second assembly or difficult rework to restore charging. Mark its port as detection only. Prefer the full assembly with the existing two charge holds for a single JLCPCB batch. Use the optional variant only if a separate early motion build is worth that trade. No production BOM has been generated for it.

The netlist has ten non-ground signals crossing the proposed omission boundary. R223 would be absent so the charger battery connection is open. Removing D801 and Q801 drops the other pack and master observation paths. Removing R807 leaves U101's open-drain PATH_nFAULT without its pull-up, so TP103 cannot indicate a good path. DM and DP terminate at ESD protection. CC_OUT1/2 remain pulled up. VBUS still reaches Q701, and USB_3V3 still powers U203. Check the changed USB load and VBUS decay, C203 placement, attach in both orientations, no backfeed and the latch with a frozen controller before any such build. Never delete the whole USB sheet and assume the MOSFET gate is defined. Powered VBUS detection cannot guarantee detection of an unpowered cable.

### Charging alternatives

- [DFRobot DFR0564](https://wiki.dfrobot.com/dfr0564) offers a ready-made 1 A boost charger with 8.4 V ±1% termination. Its 8.316 V minimum is already above the provisional 8.241 V upper limit. The required 3 A Type-C check, factory thermistor and external inhibits would also need evidence.
- [Analog Devices MAX14748](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX14748.pdf#page=52) combines Type-C detection with 2S charging. The lowest BatReg option is 8.3 V and charging defaults disabled. Depending on an I²C host while the robot is off would change the requirement.
- [TI BQ25886EVM](https://www.ti.com/lit/ug/sluuc11/sluuc11.pdf#page=3) is useful for charger measurements. Its mini-USB interface and jumper configuration leave the Type-C and robot interlocks to us. A preassembled pack with built-in USB charging would also need independently accessible cable detection, master-off isolation and documented peak discharge capability.
- Keep the [BQ25886](https://www.ti.com/lit/ds/symlink/bq25886.pdf) for now. Type-C authorization and D+/D− detection are different. A source can advertise 3 A and still be classified as an unknown 500 mA adapter by the charger. Check a representative USB-C supply and cable on a sink-capable simulator before promising a charge time. Require written profile, termination, temperature, BMS and balancing compatibility before enabling charging.

**Can U207 go?** The charger's own TS limits span a wider temperature range than the proposed 0–45 °C window. For the present divider, REGN/TS = 1 + Rtop/Rbottom + Rtop/Rntc. Using TI's worst T1 and T5 ratios of 73.75% and 33.875% and the [planning NTC model](../../check_rev_a1.py) with ±5% resistance, cold rejection requires Rtop ≤ 9.224 kΩ even with Rbottom infinite. The span needed to also reject hot requires Rtop ≥ 10.491 kΩ. A parallel resistor cannot solve both. Keep U207 and its bias qualification. Revisit with the actual cell-mounted NTC curve. This calculation does not establish real temperature cutoffs.

## Can the Pi and LiDAR share 5 V?

The [A.2 budgets retained in A.3](../../rev-a2.md#pi-and-scanner-power) assume a 3.5 A logic load and 1 A scanner load. [Slamtec's A1M8 table](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677814844000&version=1#page=11) specifies separate core and motor feeds, a 4.9–5.5 V core with ≤50 mV ripple and a 5–9 V motor. Its motor maximum current is unspecified. The 400 mA motor and 600 mA core scenario is a screening assumption. Confirm the actual scanner revision.

A common source would need to stay within **5.1000–5.2283 V DC** before the assumed ±15 mV ripple. The low end covers the motor's 5.0 V plus 45 mV shared switch drop and 40 mV cable drop. The high end avoids the earliest Pi overvoltage trip at 5.2433 V. Even perfectly centered at 5.164 V, a ±1% total regulator leaves about 12.5 mV for additional disturbances. The limits exclude dynamic steps, connector aging and ground bounce.

**The existing scanner supply also needs validation.** A.3 feeds J906 pin 1 and the filtered core on pin 4 from the same U604 output. FB601 separates high-frequency noise but both loads still share a source. Check core ripple and data integrity during spin-up at the scanner. If the scanner revision requires independent regulation or fails that test, split these feeds further.

| Option | Screening result |
|---|---|
| Use U301 for both | Scanner motor can see 4.910 V. The Pi itself has about 5 mV reserve above the 4.90 V design goal. |
| Use U901 for both | Up to 5.419 V before load loss, exceeding the Pi budget and potentially tripping U304. |
| Retune one [TPS56837](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=6) | Even a perfect divider cannot fit the full 591–609 mV feedback range in the window. |
| [TI TPSM843620](https://www.ti.com/lit/ds/symlink/tpsm843620.pdf#page=5) integrated 6 A module | The feature list says ±0.5%. Section 5.5 specifies 495–505 mV, so use ±1%. With independent 0.1%, 25 ppm/°C resistors and 60 °C drift the divider cannot meet both bounds. |
| [Pololu D36V50F5](https://www.pololu.com/product/4091) | 5 V ±4% can start at 4.8 V before any cable loss. |

A future shared supply would need a verified tighter **total** error, measured harness drops and a combined Pi load-step and scanner-start test. Retain independent scanner enable through J904, overvoltage protection, the filtered core path, isolation and hardware spin controls. U904 consumes SCAN_PG from U901. The [existing U604](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=4) has a fault output, not an equivalent power-good signal. Resolve this before deleting U901. Keep propulsion isolated so J103 can remove wheel power while the scanner stays live.

## Can we simplify motor power?

The 2S pack can reach 8.4 V. The [FIT0450](https://www.dfrobot.com/product-1457.html) is specified to 7.5 V. Keep a regulated motor rail. The [Pololu D36V50F6](https://www.pololu.com/product/4092) specifies 6 V ±4% and a minimum input of 6.5 V subject to load-dependent dropout. A.3 allows battery veto down to 6.529 V at SYS_IN. That leaves only 29 mV above the module's minimum before switch and wiring losses. Its 5.5 A typical rating cannot establish low-pack regulation, power-good behavior or energy absorption. The existing buck also needs a measured low-pack stop threshold.

**Keep the brake provision.** The clamp limits returned energy on VM. It does not replace a physical cutoff or guarantee a stop distance. Using the [existing stress case](../../brake-a2.cir), a 400 µs rectangular return into an isolated bus starting at 5.898 V with 20 mΩ ESR needs C ≥ I × duration / (7.2 − 5.898 − I × ESR). At 1 A this is 312 µF effective. At 4.6 A it is 1,521 µF. The 110.7 µF derated case would allow about 0.358 A over that interval. These are hypothetical pulses, not measured wheel currents.

The [Pololu 3778 adjustable shunt](https://www.pololu.com/product/3778) can be set near 6.625 V. Its 1.5 Ω load sinks about 4.42 A there and ideally 4.8 A at 7.2 V. That is little margin against the 4.6 A stress case before lead losses, tolerance or switching delay. It is pulse-only and does not provide the J301 load check. U305 must still supply the R703 pull-up that disables all four bridges when logic is off. Do not remove it with the clamp or tie LOAD_OK high.

## Next decisions before layout

1. **Resolve sourcing and pack compatibility.** The JLCPCB public stock check on 23 December 2026 showed [U203](https://jlcpcb.com/partdetail/C132554) at zero and [U505](https://jlcpcb.com/partdetail/C6093) at two. Both builds still need them. [TUSB320IRWBR](https://jlcpcb.com/partdetail/C80170) and [SN74LVC541APWR](https://jlcpcb.com/partdetail/C113281) showed 2,959 and 15,338 respectively. Check detector enable polarity, pinout, dead-battery attach and current decoding. Check buffer edge rate, disabled outputs and unpowered behavior. These are candidates only. No inventory was reserved.
2. **Measure the actual loads.** Start with the original scanner adapter and a separate Pi supply. Record spin-up current, core ripple and harness drop under load. Characterize one protected wheel before extrapolating to four. Measure returned energy with a rated, protected fixture. Never disconnect a live dump load. Keep the external guarded 1 Ω pulse load requirement on A.3.
3. **Review fault limits before attaching valuable loads.** A.3's upper fault trip estimates of 5.531 V for the Pi and 5.736 V for the scanner exceed normal operating ceilings. Verify actual permissible transients, isolation, clocked rearm and reset behavior. Keep R803 and R814 absent and J901–J905 open. The [release checks](../../../phase-7-checks.csv) remain open.

Run `python3 -B hardware/kicad/reviews/power-architecture/review.py` from the repository root using KiCad 10. It exports both schematics with ERC, checks the A.3 changes against the A.2 baseline and reports the assembly boundary, voltage, temperature and capacitor screens. Run `python3 -B hardware/kicad/check_rev_a3.py` for the full logic checks. No hardware tests, assembly variants or PCB revisions are implied by these results.
