# P0.5 power and stop decisions

[KiCad sheet guide](../../AMIR-Prototype/README.md) · [Schematic PDF](../../AMIR-Prototype/AMIR-Prototype.pdf) · [Reproduce the comparison](screen.py)

**Use the simpler dividers and ramp to coast. Keep the ICs and three bulk capacitors provisional.** The prototype remains unpowered. The latest simulated voltage peaks exceed the project targets in some fault cases. The hardware cutoff contact, watchdog and battery path remain incomplete.

## Implemented changes

- Sheet 08 now uses [34.8 kΩ](https://jlcpcb.com/partdetail/C855814) over [10 kΩ](https://jlcpcb.com/partdetail/C328421) on LG_OV. Sheet 09 uses [75 kΩ](https://jlcpcb.com/partdetail/C723587) over [20 kΩ](https://jlcpcb.com/partdetail/C723637) plus [1.1 kΩ](https://jlcpcb.com/partdetail/C22764) on LS_OV. R812, R813 and R912 are gone. R810 and R911 have new values and supplier fields. The [catalog](../../../controller-candidates.csv) and [netlist check](../../check_prototype.py) follow those connections. All five divider parts were available for JLCPCB SMT on 2026-12-24.
- The resulting 179 placements use 51 distinct supplier codes, one more code than before. The [compact simulation rows](../p04-power/results.txt) correspond to the revised circuit. Calculated backup trips are 5.262–5.535 V for logic and 5.343–5.635 V for the scanner. Primary cutoff timing is unchanged.
- Sheet 10 specifies a ramp to 00 coast for a normal stop. No terminal 11 brake pulse or reverse torque. Reverse PWM still uses 11 on its off-phase. Faults bypass the ramp and release all four drives immediately. The offline model tests each direction, both PWM phases, stop and reversal requests, loss of permission during the ramp, encoder-confirmed rest and a fresh request. The zero-command requirement belongs in control software. The latch alone cannot check a command. No deployed firmware or physical timing is implied.

## Protection ICs

A fast response helps only after the device detects a fault. For the Pi, the high normal estimate is 5.2081 V and the design ceiling is 5.25 V. The best possible late threshold with a fixed ideal divider is the high normal voltage multiplied by the ratio of maximum to minimum internal trip voltage. This optimistic screen ignores resistor tolerance, leakage, noise and delay.

| Switch | Adjustable threshold | Typical OVLO time | Best late trip, Pi / A1 | Decision |
|---|---|---|---|---|
| [TPS259481AYWPR](https://www.ti.com/lit/ds/symlink/tps25948.pdf#page=9) · [C35020830](https://jlcpcb.com/partdetail/C35020830) | 1.180–1.230 V | 1 µs | 5.429 / 5.552 V | Keep with external precision sensing only as a draft |
| [TPS259470LRPWR](https://www.ti.com/lit/ds/symlink/tps25947.pdf) · [C3662793](https://jlcpcb.com/partdetail/C3662793) | 1.183–1.223 V | 1.2 µs | 5.384 / 5.506 V | Both too high |
| [TPS25970ARPWR](https://www.ti.com/lit/ds/symlink/tps2597.pdf) · [C5219036](https://jlcpcb.com/partdetail/C5219036) | 1.183–1.228 V | 1.2 µs | 5.406 / 5.529 V | Both too high |
| [MAX14699EWC+T](https://www.analog.com/media/en/technical-documentation/data-sheets/max14699.pdf#page=2) | 1.193–1.215 V | 0.1 µs | 5.304 / 5.424 V | Misses Pi. JLCPCB assembly unverified |

The MAX14699 fits the scanner's static window in isolation. Its 38 mΩ typical switch resistance at 5 V, 1 A exceeds the Pi's entire 22.9 mΩ switch budget. It also lacks an equivalent programmable operating current limit. Adding a separate device on the scanner would leave both shared ICs needed on the Pi.

**Why this remains open.** The [existing precision comparator](https://www.ti.com/lit/ds/symlink/tlv1702.pdf) drives EN. The 1 µs OVLO figure does not apply to EN. With 4 mV of static Pi headroom, a 1 mV/µs fault leaves about 4 µs total. The [late-trip simulation](../p04-power/README.md#overvoltage-cutoff) reaches 5.266 V with a 20 µs switch delay. At 5 mV/µs both rails miss. Verify actual fault slopes, delays, switch pin limits and recovery on dummy loads. An 8.4 V pass-through would put both OVLO dividers above the recommended 1.5 V pin range even though below absolute maximum. Do not rely on behavior there. Do not connect expensive loads to investigate a fault.

## Motor regulator

[TI TPS54620RGYR](https://www.ti.com/lit/ds/symlink/tps54620.pdf#page=17) is a 6 A externally compensated alternative to U1001. Figures 20, 23 and 34 give the small-signal model, Type 2A compensation and application circuit. Adjustable compensation lets us account for the actual bank. TI's example does not validate this motor load.

| Trial function | Parts in the comparison |
|---|---|
| Converter, clock, soft start | [TPS54620RGYR](https://jlcpcb.com/partdetail/C29438), [100 kΩ](https://jlcpcb.com/partdetail/C25803) for 480 kHz typical, [47 nF](https://jlcpcb.com/partdetail/C1622) for about 16 ms |
| Compensation | [10 kΩ](https://jlcpcb.com/partdetail/C25804) in series with [1 µF](https://jlcpcb.com/partdetail/C15849), [10 nF](https://jlcpcb.com/partdetail/C57112) in parallel |
| Feedback | [75 kΩ](https://jlcpcb.com/partdetail/C723587) over [10 kΩ](https://jlcpcb.com/partdetail/C328421) plus [1.8 kΩ](https://jlcpcb.com/partdetail/C4177) for 5.885 V nominal |
| Power path | [4.7 µH](https://jlcpcb.com/partdetail/C408484), two [22 µF](https://jlcpcb.com/partdetail/C21397) each at input and output, [100 nF](https://jlcpcb.com/partdetail/C14663) for bypass and bootstrap. Retain the enable pull-down, bank, damping and bleed in the trial. |

JLCPCB listed these candidate parts for SMT on 2026-12-24, including 27,189 C29438. These are evaluation values. Quote quantities, footprint, derating, complete layout and assembly remain unverified.

Run `python3 -B hardware/kicad/reviews/p05-power/screen.py` from the repository root. The script evaluates the Figure 20 continuous linear model at 2, 3 and 30 Ω, 22/44/88.2 µF local capacitance, ±20% and nominal bank capacitance, and both 16 A/V (electrical table and Figure 20) and 12 A/V (Eq. 9 notes). It retains the [previous series impedance assumptions](../p04-power/README.md#motor-supply).

| 1000 µF cans | Modeled unity gain frequency | Modeled phase margin |
|---|---:|---:|
| 1 | 2.30–3.63 kHz | 69–86° |
| 2 | 1.78–2.90 kHz | 86–102° |
| 3 | 1.57–2.63 kHz | 95–111° |

**Keep as fallback.** The comparison adds a regulator family and compensation network. The linear model excludes switching, high-duty dynamics, capacitor bias, control saturation and motor regeneration. At 6.6 V the nominal ideal duty is already 89%. TI §7.3.14.2 turns off the low-side switch on excess sinking current. The 2.3 A typical sinking limit cannot be counted as an energy sink, particularly when power is cut. A regulator change alone cannot justify deleting the capacitors.

First determine the returned charge during real coasting and repeated stops. If a small bank suffices, prefer the existing common regulator within its supported filter range. If large storage is essential, validate closed-loop startup, dropout and load steps with the intended bank before choosing U1001. Even one 1000 µF can exceeds the [TPS56837 standard table](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=19).
